"""Server gate for document classification markings (phase 2)."""
from __future__ import annotations

import json
import logging

import pytest

import app
from tests.test_concise_stage3_contract import _decode_sse, _payload, _wrapped

BODY = "Context. " * 40 + "Component 2 finances water points in host communities. " * 5


def doc(marking: str = "", role: str = "primary", name: str = "PAD.txt") -> dict:
    return {"name": name, "type": "text", "docRole": role,
            "content": (marking + "\n" if marking else "") + BODY}


def stub_express(monkeypatch):
    """Stub the model and research so run-express completes without any call."""
    def fake_stream(_messages, _max_tokens, stage, **kwargs):
        kwargs["run_state"].result = "Stage output." if stage < 3 else _wrapped(_payload())
        kwargs["run_state"].stop_reason = "end_turn"
        yield 'data: {"chunk": "stage"}\n\n'

    def fake_research(*_args, **_kwargs):
        yield {"result": {"core_brief": "Brief.", "climate_research": {},
                          "lens_context_sources": [], "climate_grounding": {}}}

    monkeypatch.setattr(app, "_stream_stage", fake_stream)
    monkeypatch.setattr(app, "_iter_stage1_research", fake_research)
    monkeypatch.setattr(app, "extract_country_name", lambda *_a: "Exampleland")
    monkeypatch.setattr(app, "extract_sector_name", lambda *_a: "Water")
    monkeypatch.setattr(app, "get_fast_client", lambda: object())
    monkeypatch.setattr(app, "extract_instrument_type", lambda _t: "IPF")
    monkeypatch.setattr(app, "extract_temporal_context", lambda _t: {})
    monkeypatch.setattr(app, "extract_regime_context", lambda _t, _i: {})
    monkeypatch.setattr(app, "extract_country_classification",
                        lambda _t: {"category": "Conflict-Affected"})
    monkeypatch.setattr(app, "extract_lens_evidence", lambda *_a: {})


def express(documents, **extra):
    body = {"active_lenses": [], "review_mode": "design", "document_type": "PAD",
            "instrument_type": "IPF", "documents": documents, **extra}
    return app.app.test_client().post("/api/run-express", json=body)


@pytest.fixture
def posit(monkeypatch):
    monkeypatch.setenv("FCV_ALLOW_INTERNAL_DOCS", "1")


@pytest.fixture
def main_build(monkeypatch):
    monkeypatch.delenv("FCV_ALLOW_INTERNAL_DOCS", raising=False)


@pytest.mark.parametrize("value", ["1", "true", "YES", "on"])
def test_flag_values_on(monkeypatch, value):
    monkeypatch.setenv("FCV_ALLOW_INTERNAL_DOCS", value)
    assert app.internal_docs_allowed() is True


@pytest.mark.parametrize("value", ["", "0", "no", "off", "false"])
def test_flag_values_off(monkeypatch, value):
    monkeypatch.setenv("FCV_ALLOW_INTERNAL_DOCS", value)
    assert app.internal_docs_allowed() is False


def detect(text):
    return app.app.test_client().post("/api/detect-document-type", json={"doc_text": text}).get_json()


@pytest.mark.parametrize(("marking", "level", "allowed", "confirm"), [
    ("", "unknown", True, False),
    ("Public Disclosure Authorized", "public", True, False),
    ("FOR OFFICIAL USE ONLY", "official_use", True, False),
    ("CONFIDENTIAL", "confidential", True, False),
    ("STRICTLY CONFIDENTIAL", "strictly_confidential", False, True),
])
def test_detect_route_flag_on(monkeypatch, posit, marking, level, allowed, confirm):
    monkeypatch.setattr(app, "detect_document_type_from_text", lambda *_a: "PAD")
    body = detect((marking + "\n" if marking else "") + BODY)
    cls = body["classification"]
    assert (cls["level"], cls["allowed"], cls["needs_confirm"]) == (level, allowed, confirm)
    assert cls["label"] == app.classification_label(level)
    assert BODY[:30] not in json.dumps(cls)


@pytest.mark.parametrize(("marking", "allowed"), [
    ("", True), ("Public Disclosure Authorized", True),
    ("FOR OFFICIAL USE ONLY", False), ("CONFIDENTIAL", False),
    ("STRICTLY CONFIDENTIAL", False),
])
def test_detect_route_flag_off(monkeypatch, main_build, marking, allowed):
    monkeypatch.setattr(app, "detect_document_type_from_text", lambda *_a: "PAD")
    cls = detect((marking + "\n" if marking else "") + BODY)["classification"]
    assert cls["allowed"] is allowed and cls["needs_confirm"] is (not allowed)


def test_health_and_config_expose_flag(monkeypatch):
    monkeypatch.setenv("FCV_ALLOW_INTERNAL_DOCS", "1")
    client = app.app.test_client()
    assert client.get("/health").get_json()["allow_internal_docs"] is True
    cfg = client.get("/api/sector-lenses").get_json()
    assert cfg["allow_internal_docs"] is True
    assert cfg["upload_notice"] == (
        "You can upload documents classified up to Confidential. "
        "Do not upload Strictly Confidential documents. Documents are processed by "
        "the World Bank's internal AI service (mAI) and are not stored after your session.")
    monkeypatch.delenv("FCV_ALLOW_INTERNAL_DOCS")
    cfg = client.get("/api/sector-lenses").get_json()
    assert cfg["allow_internal_docs"] is False
    assert cfg["upload_notice"] == "Upload public documents only."


@pytest.mark.parametrize("route", ["/api/run-stage", "/api/run-express"])
def test_run_routes_refuse_strictly_confidential(posit, route):
    body = {"stage": 1, "active_lenses": [], "review_mode": "design",
            "documents": [doc(), doc("STRICTLY CONFIDENTIAL", "context", "ctx.txt")]}
    response = app.app.test_client().post(route, json=body)
    assert response.status_code == 400
    payload = response.get_json()
    assert "marking" in payload["error"]
    assert payload["classification"]["level"] == "strictly_confidential"
    assert payload["classification"]["needs_confirm"] is True


def test_main_build_refuses_ouo(main_build):
    response = express([doc("FOR OFFICIAL USE ONLY")])
    assert response.status_code == 400
    assert response.get_json()["classification"]["level"] == "official_use"


def test_posit_accepts_ouo_and_confidential(monkeypatch, posit, caplog):
    stub_express(monkeypatch)
    for marking in ("FOR OFFICIAL USE ONLY", "CONFIDENTIAL"):
        with caplog.at_level(logging.INFO):
            response = express([doc(marking)])
        assert response.status_code == 200
        assert any(e.get("stage_done") == 3 for e in _decode_sse(response))
    assert "[ClassificationOverride]" not in caplog.text


def test_override_proceeds_and_logs_label_only(monkeypatch, posit, caplog):
    stub_express(monkeypatch)
    with caplog.at_level(logging.INFO):
        response = express([doc("STRICTLY CONFIDENTIAL")], classification_override=True,
                           assessment_id="assess-1")
    assert response.status_code == 200
    lines = [r.getMessage() for r in caplog.records if "[ClassificationOverride]" in r.getMessage()]
    assert len(lines) == 1
    record = json.loads(lines[0].split("] ", 1)[1])
    assert record == {"assessment_id": "assess-1", "level": "strictly_confidential",
                      "evidence": "cover line"}
    assert BODY[:30] not in caplog.text


def test_override_must_be_literal_true(posit):
    response = express([doc("STRICTLY CONFIDENTIAL")], classification_override="true")
    assert response.status_code == 400


def test_context_document_marking_counts(posit):
    response = express([doc(), doc("STRICTLY CONFIDENTIAL", "context", "ctx.txt")])
    assert response.status_code == 400


def _docx_b64(*, header: str = "", footer: str = "") -> str:
    import base64
    from io import BytesIO
    from docx import Document

    document = Document()
    document.add_paragraph(BODY)
    section = document.sections[0]
    if header:
        section.header.paragraphs[0].text = header
    if footer:
        section.footer.paragraphs[0].text = footer
    buf = BytesIO()
    document.save(buf)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def test_docx_header_and_footer_markings_detected_and_gated(monkeypatch, posit):
    monkeypatch.setattr(app, "detect_document_type_from_text", lambda *_a: "PAD")
    client = app.app.test_client()
    strict_b64 = _docx_b64(footer="STRICTLY CONFIDENTIAL")
    det = client.post(
        "/api/detect-document-type",
        json={"doc_b64": strict_b64, "doc_name": "strict.docx", "file_type": "docx"},
    ).get_json()
    assert det["classification"]["level"] == "strictly_confidential"
    assert det["classification"]["needs_confirm"] is True
    assert det["classification"]["evidence"] == "header or footer text"

    blocked_express = express([{"name": "strict.docx", "type": "docx", "docRole": "primary", "content": strict_b64}])
    assert blocked_express.status_code == 400

    blocked_stage = client.post(
        "/api/run-stage",
        json={"stage": 1, "active_lenses": [], "review_mode": "design",
              "documents": [{"name": "strict.docx", "type": "docx", "docRole": "primary", "content": strict_b64}]},
    )
    assert blocked_stage.status_code == 400

    stub_express(monkeypatch)
    conf_b64 = _docx_b64(header="CONFIDENTIAL DRAFT")
    ok_express = express([{"name": "conf.docx", "type": "docx", "docRole": "primary", "content": conf_b64}])
    assert ok_express.status_code == 200
    events = _decode_sse(ok_express)
    s1 = next(e for e in events if e.get("stage_done") == 1)
    assert s1["classification_level"] == "confidential"


def test_detect_route_never_leaks_exception_text(monkeypatch, posit):
    def boom(*_a, **_kw):
        raise RuntimeError("SECRET_DOC_TOKEN_12345")

    monkeypatch.setattr(app, "extract_pdf_text", boom)
    resp = app.app.test_client().post(
        "/api/detect-document-type",
        json={"doc_b64": "AAAA", "doc_name": "x.pdf", "file_type": "pdf"},
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert "SECRET_DOC_TOKEN_12345" not in json.dumps(body)
    assert body["error"] == "Could not inspect this document."


def test_classification_gate_handles_malformed_inputs(posit):
    assert app.classification_gate("not-a-list", {}, "a-1") is None
    assert app.classification_gate([{"name": "x.txt", "type": "text", "content": None}], {}, "a-1") is None
