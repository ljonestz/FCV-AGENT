"""Regression tests for 2026-12-06 readiness hardening (Waves 1C & 2)."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from docx import Document

import app as app_module
from fcv_docx_style import Report, strip_xml_illegal
from fcv_management_brief import render_management_brief_docx
from live_source_policy import is_denied, publication_date, safe_public_url


ROOT = Path(__file__).resolve().parent.parent


def test_security_and_cache_headers_on_responses():
    client = app_module.app.test_client()
    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.headers["X-Content-Type-Options"] == "nosniff"
    assert health_resp.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert health_resp.headers["Referrer-Policy"] == "no-referrer"
    assert "geolocation=()" in health_resp.headers["Permissions-Policy"]

    api_resp = client.get("/api/sector-lenses")
    assert api_resp.status_code == 200
    assert "no-store" in api_resp.headers["Cache-Control"]


def test_malformed_json_returns_synchronous_400():
    client = app_module.app.test_client()
    for path in (
        "/api/detect-document-type",
        "/api/run-stage",
        "/api/run-express",
        "/api/run-deeper",
        "/api/run-followon",
        "/api/run-priority-questions",
        "/api/download-report",
        "/api/climate-report-snapshot",
        "/api/climate-review-packet",
    ):
        resp = client.post(path, data="{not-json", content_type="application/json")
        assert resp.status_code == 400, f"{path} returned {resp.status_code}"
        body = resp.get_json()
        assert body and "error" in body


def test_pregate_strictly_confidential_skips_llm_call(monkeypatch):
    called = []

    def boom(*_args, **_kwargs):
        called.append(True)
        raise AssertionError("LLM must not be called for STRICTLY CONFIDENTIAL documents")

    monkeypatch.setattr(app_module, "detect_document_type_from_text", boom)
    client = app_module.app.test_client()
    resp = client.post(
        "/api/detect-document-type",
        json={
            "doc_text": (
                "WORLD BANK GROUP\nSTRICTLY CONFIDENTIAL\n"
                + ("Project Appraisal Document text for internal review only. " * 10)
            )
        },
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["document_type"] == "Unknown"
    assert payload["classification"]["level"] == "strictly_confidential"
    assert payload["classification"]["allowed"] is False
    assert called == []


def test_strip_xml_illegal_and_docx_sanitization(tmp_path):
    raw = "Line 1\r\nLine\x00 2\x07\x1f\x7f"
    assert strip_xml_illegal(raw) == "Line 1\nLine 2"

    doc = Document()
    p = doc.add_paragraph()
    rep = Report(
        "fcv",
        {"title": "T\x00est", "running_label": "", "classification": "public"},
        document=doc,
    )
    rep.external_link(p, "javascript:alert(1)", "Unsafe")
    rep.external_link(p, "https://www.worldbank.org/test", "Safe\x00 Link\u2014Here")
    out_path = tmp_path / "test.docx"
    doc.save(out_path)

    reopened = Document(out_path)
    rels = [r.target_ref for r in reopened.part.rels.values() if "hyperlink" in r.reltype]
    assert "javascript:alert(1)" not in rels
    assert "https://www.worldbank.org/test" in rels
    texts = "\n".join(para.text for para in reopened.paragraphs)
    assert "Unsafe" in texts
    assert "\x00" not in texts
    assert "\u2014" not in texts

    brief_bytes = render_management_brief_docx(
        {"headline": "Head\x00line", "overview": "Overview\x07 sentence.", "strengths": [{"title": "S", "text": "Strong."}]},
        [{"concise": {"title": "P1\x0b", "gap": "Gap\r\n1.", "how": ["Action\x00 1."]}}],
    )
    assert brief_bytes[:2] == b"PK"


def test_url_and_publication_date_hardening():
    assert safe_public_url("https://[fe80::1%25eth0]/x") == ""
    assert safe_public_url("http://intranet.corp/secret") == ""
    assert safe_public_url("http://host.home.arpa/path") == ""
    assert safe_public_url("https://documents.worldbank.org/curated/en/2025/test.pdf") != ""
    assert is_denied("https://d1234.cloudfront.net/asset.js") is True
    assert is_denied("https://storage.googleapis.com/bucket/item") is True
    assert is_denied("https://thedocs.worldbank.org/en/doc/abc.pdf") is False

    assert publication_date({"url": "https://example.org/2025/04/report.pdf"}) == "2025-04"
    assert publication_date({"title": "2024 Fragility Brief"}) == "2024"
    assert publication_date({"date": "2099-01-01"}) == ""


def test_stream_stage_retries_empty_stop_reason_none(monkeypatch):
    attempts = {"n": 0}

    class FakeStream:
        def __init__(self, chunks, stop_reason):
            self._chunks = chunks
            self._stop = stop_reason

        @property
        def text_stream(self):
            return iter(self._chunks)

        def get_final_message(self):
            return SimpleNamespace(stop_reason=self._stop, usage=SimpleNamespace(output_tokens=10))

        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

    def fake_fallback(_client, **_kwargs):
        attempts["n"] += 1
        if attempts["n"] == 1:
            return FakeStream([], None), app_module.MODEL_STANDARD
        return FakeStream(["Recovered ", "output"], "end_turn"), app_module.MODEL_STANDARD

    monkeypatch.setattr(app_module, "get_client", lambda: object())
    monkeypatch.setattr(app_module, "stream_with_model_fallback", fake_fallback)
    state = app_module.StageRunState()
    events = list(app_module._stream_stage([{"role": "user", "content": "hi"}], 100, 1, run_state=state))
    assert attempts["n"] == 2
    assert state.result == "Recovered output"
    assert any(json.loads(ev[6:]).get("chunk") == "Recovered " for ev in events if ev.startswith("data: "))


def test_html_and_js_xss_and_sse_guards():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "replace(/'/g,'&#39;')" in html
    assert "${esc(msg)}" in html
    assert "chip-main" in html and "removeBtn.addEventListener('click'" in html
    assert "chip.innerHTML" not in html
    assert 'onclick="removeF' not in html
    assert "_stageDone" in html
    assert "==='[DONE]'" in html
    assert not (ROOT / "static" / "admin.html").exists()


def test_classification_gate_caches_extraction_and_skips_units_on_secondary(monkeypatch):
    calls = []

    def fake_extract(raw, name, file_type, *, need_structured=True):
        calls.append((name, need_structured))
        return ("Public document text for testing.", 1, [])

    monkeypatch.setattr(app_module, "_extract_uploaded_content", fake_extract)
    cache = {}
    docs = [
        {"name": "pad.docx", "type": "docx", "docRole": "primary", "content": ""},
        {"name": "rra.docx", "type": "docx", "docRole": "context", "content": ""},
    ]
    blocked, level = app_module._evaluate_classification_gate(
        docs, {}, "test-id", extracted_cache=cache,
    )
    assert blocked is None
    assert calls == [("pad.docx", True), ("rra.docx", False)]
    assert id(docs[0]) in cache and id(docs[1]) in cache


def test_distillation_extracts_text_skipping_non_text_blocks():
    from types import SimpleNamespace
    import fcv_distillation

    resp = SimpleNamespace(content=[
        SimpleNamespace(type="thinking", thinking="internal"),
        SimpleNamespace(type="text", text='  {"detected_type": "rra"}  '),
    ])
    assert fcv_distillation._extract_response_text(resp) == '{"detected_type": "rra"}'
    assert fcv_distillation._extract_response_text(
        SimpleNamespace(content=[{"text": '{"detected_type": "cpf"}'}])
    ) == '{"detected_type": "cpf"}'


def test_sse_loops_break_immediately_on_done():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "if(_stageDone){try{reader.cancel();}catch(e){}break;}" in html
    assert "if(followDone){try{reader.cancel();}catch(e){}break;}" in html
    assert "if (deeperDone) { try { reader.cancel(); } catch(e) {} break; }" in html
    assert "let _stageTimeoutId=null;" in html
    assert "const _stageTimeoutId=" not in html


def test_design_primary_allow_markers_covers_project_paper_and_two_step():
    for doc_type in ("Project Paper", "Program Paper", "Unknown"):
        for label in (
            "When to address",
            "Between TD and IR review",
            "Before Implementation Readiness Review",
            "Before Technical Decision",
            "Before One Review",
        ):
            res = app_module._normalize_project_cycle_for_document(
                {"primary_label": label, "primary_text": "Set rules before approval."},
                doc_type,
            )
            assert res is not None, f"{doc_type!r} rejected {label!r}"
    assert app_module._normalize_project_cycle_for_document(
        {"primary_label": "During implementation", "primary_text": "Track."},
        "Project Paper",
    ) is None


def test_clean_verify_note_strips_unparenthesized_doc_block_ids_and_remaps_refs():
    import subprocess
    js = r"""
    const FR = require('./static/fcv_readout.js');
    const esc = v => String(v ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
    const md = t => '<div>' + esc(t) + '</div>';
    const boldFirst = t => '<strong>' + esc(t) + '</strong>';
    const timingLabel = v => String(v || '');
    const k = FR.create({ esc, md, boldFirst, timingLabel });
    const data = {
      docType: 'PAD',
      stage3Markdown: '### Overall Assessment\nSnapshot.\n### Operational Context\nContext.',
      priorities: [
        { title: 'First', risk_level: 'High', fcv_dimension: 'a', the_gap: 'g', why_it_matters: 'w', actions: [] },
        { title: 'Second', risk_level: 'High', fcv_dimension: 'b', the_gap: 'g', why_it_matters: 'w', actions: [] },
        { title: 'Third', risk_level: 'Medium', fcv_dimension: 'c', the_gap: 'g', why_it_matters: 'w', actions: [{ guidance: 'G [Verify before sharing: Check source block DOC-6a49ca8a02372f4e-: confirm wording.]' }] },
        { title: 'Fourth', risk_level: 'High', fcv_dimension: 'd', the_gap: 'g', why_it_matters: 'w', actions: [] }
      ],
      conciseReadout: {
        summary: ['One sentence. Second sentence.', 'Gap sentence. Close.'],
        review_close: ['Confirm Fourth (Priority 4) and Third (Priority 3).'],
        before_review: { for_review: 'Lock Priority 4 and Priority 3.', after_approval: 'Follow Priorities 1 and 4.' }
      },
      ddChecklist: {
        dd_checklist: [{ element: '01', question: 'Q', shows: 's', missing: 'm (Priority 4)', check: 'c (Priority 3)', note: 'n' }]
      }
    };
    const html = k.renderNormal(data);
    console.log(JSON.stringify({
      hasDocToken: /DOC-6a49/.test(html),
      hasConfirm: /Confirm wording\./.test(html),
      hasSwappedForReview: html.includes('Lock Priority 3 and Priority 4.'),
      hasSortedBefore: html.includes('Follow Priorities 1 and 3.'),
      hasDdCheck: /m \(Priority 3\).*c \(Priority 4\)/.test(html)
    }));
    """
    proc = subprocess.run(["node", "-e", js], cwd=ROOT, capture_output=True, text=True, check=True)
    res = json.loads(proc.stdout.strip())
    assert res == {
        "hasDocToken": False,
        "hasConfirm": True,
        "hasSwappedForReview": True,
        "hasSortedBefore": True,
        "hasDdCheck": True,
    }
