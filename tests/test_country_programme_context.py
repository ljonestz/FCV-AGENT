"""Offline tests for Phase 3 country programme & portfolio context."""
from __future__ import annotations

import json
import logging
from datetime import date
from types import SimpleNamespace

import pytest

import app as app_module
import country_programme_context as cpc
from fcv_external_query import (
    build_public_brief,
    country_programme_queries,
    resolve_allowlisted_countries,
)
from tests.test_concise_stage3_contract import _decode_sse, _payload, _wrapped


def _wds_payload(rows: list[dict]) -> dict:
    return {"documents": {**{str(i): row for i, row in enumerate(rows)}, "facets": {}}}


class _FakeMaiSearch:
    def __init__(self, hits_by_query=None, *, fail: bool = False):
        self.queries: list[str] = []
        self._hits_by_query = hits_by_query or {}
        self._fail = fail

    def search(self, query: str):
        self.queries.append(query)
        if self._fail:
            raise RuntimeError("mAI down")
        for needle, hits in self._hits_by_query.items():
            if needle in query:
                return hits
        return []


def test_query_templates_and_country_resolution():
    brief = build_public_brief("Somalia", "Water", year=2026)
    queries = country_programme_queries(brief, include_cpf_query=True)
    assert queries == [
        ("cpf_summary", "Somalia World Bank Country Partnership Framework FY pillars 2026"),
        ("peer_lesson", "World Bank water project lessons learned fragile conflict affected ICR IEG"),
    ]
    no_cpf = country_programme_queries(brief, include_cpf_query=False)
    assert [k for k, _ in no_cpf] == ["peer_lesson"]

    unknown_brief = build_public_brief("Unknown", "Water", year=2026)
    assert country_programme_queries(unknown_brief) == []

    resolved = resolve_allowlisted_countries(
        ["Somalia", "somalia", "Unknown", "Kenya", "South Sudan", "Chad"],
        max_countries=3,
    )
    assert resolved == ("Somalia", "Kenya", "South Sudan")


def test_wds_uses_count_exact_and_prioritizes_sector_and_icr_lessons():
    calls: list[dict] = []

    def fake_wds_get(url: str, params: dict) -> dict:
        assert url == cpc.WDS_API_URL
        calls.append(dict(params))
        docty = params.get("docty_exact", "")
        if "Country Partnership Framework" in docty:
            return _wds_payload([
                {
                    "id": "cpf-new",
                    "display_title": "Somalia - Country Partnership\n            Framework FY24-28",
                    "docty": "Country Partnership Framework",
                    "docdt": "2024-01-31T00:00:00Z",
                    "url": "http://documents.worldbank.org/curated/en/123",
                    "abstracts": {"cdata!": "Focus on state-building and climate resilience."},
                },
                {
                    "id": "plr-1",
                    "display_title": "Somalia - Performance and Learning Review FY19-22",
                    "docty": "Performance and Learning Review",
                    "docdt": "2022-09-23T00:00:00Z",
                    "url": "https://documents.worldbank.org/curated/en/456",
                },
            ])
        return _wds_payload([
            {
                "id": "pad-other",
                "display_title": "Digital Connectivity Project",
                "docty": "Project Appraisal Document",
                "docdt": "2025-05-01T00:00:00Z",
                "projn": "P199001",
                "sector": [{"Name": "Digital"}],
                "url": "https://documents.worldbank.org/curated/en/pad-other",
            },
            {
                "id": "icr-water",
                "display_title": "Bioglech Rural Water Resilience\n            ICR",
                "docty": "Implementation Completion and Results Report",
                "docdt": "2024-06-15T00:00:00Z",
                "projectid": "P165497",
                "projn": "SO-Somali Electricity Access Project -- P165497",
                "sector": [{"Name": "Water Supply"}],
                "url": "https://documents.worldbank.org/curated/en/icr-water",
                "abstracts": {"cdata!": "Some of the lessons learned include: community water committees need conflict mediation."},
            },
            {
                "id": "pad-water",
                "display_title": "Somalia Urban Water Supply Project",
                "docty": "Project Appraisal Document",
                "docdt": "2025-01-10T00:00:00Z",
                "projn": "SO-Somali Urban Water -- P178032",
                "sector": [{"Name": "Water, Sanitation and Waste Management"}],
                "url": "https://documents.worldbank.org/curated/en/pad-water",
                "abstracts": "Constructs resilient water infrastructure in secondary towns.",
            },
            {
                "id": "icr-health",
                "display_title": "Somalia Health Emergency Response ICR",
                "docty": "Implementation Completion and Results Report",
                "docdt": "2025-03-01T00:00:00Z",
                "projn": "P173111",
                "sector": [{"Name": "Health"}],
                "url": "https://documents.worldbank.org/curated/en/icr-health",
                "abstracts": "Lessons: flexible NGO delivery worked best in contested districts.",
            },
            {
                "id": "pad-energy",
                "display_title": "Somalia Clean Energy Access",
                "docty": "Project Appraisal Document",
                "docdt": "2025-02-01T00:00:00Z",
                "projn": "P174000",
                "sector": [{"Name": "Energy"}],
                "url": "https://documents.worldbank.org/curated/en/pad-energy",
            },
        ])

    mai_search = _FakeMaiSearch({
        "Country Partnership Framework": [
            SimpleNamespace(
                url="https://www.worldbank.org/en/country/somalia/overview",
                title="World Bank Somalia CPF FY24-28 Overview",
                snippet="Supports federalism, institutions, and resilience.",
                page_age="2025-02-01",
            )
        ],
        "project lessons learned": [
            SimpleNamespace(
                url="https://ieg.worldbankgroup.org/evaluations/water-fcv",
                title="IEG Water Interventions in FCV Settings",
                snippet="Joint user committees reduce local resource tensions.",
                page_age="2024-11-01",
            )
        ],
    })

    bundle = cpc.fetch_country_programme_context(
        countries=["Somalia"],
        sector="Water",
        assessment_id="test-1",
        wds_get=fake_wds_get,
        mai_search_client=mai_search,
        today=date(2026, 12, 3),
        use_cache=False,
    )
    assert bundle is not None
    assert bundle.wds_status == "ok"
    assert bundle.mai_status == "ok"
    assert all("count_exact" in p and p["count_exact"] == "Somalia" for p in calls)
    assert all("cntry" not in p for p in calls)

    assert "Country Partnership Framework FY24-28" in bundle.cpf_basis
    assert bundle.cpf_url == "https://documents.worldbank.org/curated/en/123"
    assert bundle.cpf_is_stale is False

    portfolio = [r for r in bundle.records if r.kind in ("pad", "icr")]
    assert len(portfolio) == 4
    pids = [r.project_id for r in portfolio]
    assert "P165497" in pids and "P178032" in pids

    peer = [r for r in bundle.records if r.is_peer]
    assert len(peer) == 1
    assert "IEG Water Interventions" in peer[0].title

    block = cpc.format_stage1_programme_context(bundle)
    assert "WORLD BANK COUNTRY PROGRAMME & PORTFOLIO CONTEXT" in block
    assert "P165497" in block
    assert "Cross-country FCV peer lessons — illustrative only, verify local fit:" in block


def test_staleness_rules_drop_over_8y_flag_over_5y_and_expired_fy():
    today = date(2026, 12, 3)  # Current WB FY is FY27
    drop_old, stale_old, _ = cpc.evaluate_cpf_staleness(
        "2017-01-15", "Country Partnership Framework FY18-22", today=today
    )
    assert drop_old is True and stale_old is True

    drop_5y, stale_5y, note_5y = cpc.evaluate_cpf_staleness(
        "2021-06-01", "Country Partnership Framework FY21-28", today=today
    )
    assert drop_5y is False and stale_5y is True
    assert "Historical/expired" in note_5y

    drop_fy, stale_fy, note_fy = cpc.evaluate_cpf_staleness(
        "2022-09-01", "Country Engagement Note FY23-25", today=today
    )
    assert drop_fy is False and stale_fy is True
    assert "Historical/expired" in note_fy

    drop_ok, stale_ok, note_ok = cpc.evaluate_cpf_staleness(
        "2024-01-31", "Country Partnership Framework FY24-28", today=today
    )
    assert (drop_ok, stale_ok, note_ok) == (False, False, "")


def test_uploaded_cpf_skips_wds_cpf_and_mai_cpf_query():
    calls: list[dict] = []

    def fake_wds_get(_url: str, params: dict) -> dict:
        calls.append(dict(params))
        return _wds_payload([
            {
                "id": "pad-1",
                "display_title": "Sample Water PAD",
                "docty": "Project Appraisal Document",
                "docdt": "2025-04-01",
                "projn": "P179999",
                "url": "https://documents.worldbank.org/curated/en/pad-1",
            }
        ])

    mai_search = _FakeMaiSearch({
        "project lessons learned": [
            SimpleNamespace(url="https://example.org/peer", title="Peer Lesson", snippet="Useful.", page_age="")
        ]
    })
    doc_parts = [{"label": "CONTEXT DOCUMENT", "name": "Somalia_CPF_FY24-28.pdf", "raw_text": "Pillar 1"}]
    assert cpc.detect_uploaded_cpf(doc_parts) is True

    bundle = cpc.fetch_country_programme_context(
        countries=["Somalia"],
        sector="Water",
        doc_parts=doc_parts,
        wds_get=fake_wds_get,
        mai_search_client=mai_search,
        today=date(2026, 12, 3),
        use_cache=False,
    )
    assert bundle is not None
    assert bundle.cpf_uploaded_by_user is True
    assert bundle.cpf_basis == "Uploaded by user (context document)"
    assert all("Country Partnership Framework" not in c["docty_exact"] for c in calls)
    assert all("Country Partnership Framework" not in q for q in mai_search.queries)
    assert len([r for r in bundle.records if r.kind == "pad"]) == 1


def test_multi_country_cap_and_unknown_skip():
    seen_countries: list[str] = []

    def fake_wds_get(_url: str, params: dict) -> dict:
        seen_countries.append(params["count_exact"])
        return _wds_payload([
            {
                "id": f"pad-{params['count_exact']}",
                "display_title": f"{params['count_exact']} Regional Pad",
                "docty": "Project Appraisal Document",
                "docdt": "2025-01-01",
                "projn": "P180001",
                "abstracts": "Should be omitted in metadata-only multi-country mode.",
                "url": f"https://documents.worldbank.org/curated/en/{params['count_exact']}",
            }
        ])

    bundle = cpc.fetch_country_programme_context(
        countries=["Somalia", "Kenya", "South Sudan", "Chad"],
        sector="Water",
        wds_get=fake_wds_get,
        use_cache=False,
    )
    assert bundle is not None
    assert bundle.countries == ("Somalia", "Kenya", "South Sudan")
    assert set(seen_countries) == {"Somalia", "Kenya", "South Sudan"}
    # Metadata-only mode omits portfolio abstracts on multi-country runs.
    assert all(r.summary == "" for r in bundle.records if r.kind == "pad")

    unknown = cpc.fetch_country_programme_context(
        countries=["Unknown"], sector="Water", wds_get=fake_wds_get, use_cache=False
    )
    assert unknown is not None
    assert unknown.wds_status == "skipped"
    assert unknown.records == ()


def test_zero_leakage_from_uploaded_documents_to_queries_and_logs(caplog):
    secret_pid = "P519999"
    secret_title = "Xylarion TopSecretOperationTitle Corridor"
    secret_phrase = "z9qsecretphrase unusual hydrofacility alpha"
    doc_text = f"CONFIDENTIAL. {secret_pid}. {secret_title}. {secret_phrase} in Somalia."

    wds_params_seen: list[dict] = []

    def fake_wds_get(_url: str, params: dict) -> dict:
        wds_params_seen.append(dict(params))
        return _wds_payload([])

    mai_search = _FakeMaiSearch()

    with caplog.at_level(logging.INFO):
        cpc.fetch_country_programme_context(
            countries=[f"{secret_title} - Somalia ({secret_pid})"],
            sector="Water",
            assessment_id="leak-check",
            document_text=doc_text,
            protected_terms=[secret_pid, secret_title, "z9qsecretphrase"],
            wds_get=fake_wds_get,
            mai_search_client=mai_search,
            use_cache=False,
        )

    serialized_wds = json.dumps(wds_params_seen).casefold()
    serialized_mai = json.dumps(mai_search.queries).casefold()
    serialized_logs = "\n".join(rec.getMessage() for rec in caplog.records).casefold()

    for secret in (secret_pid.casefold(), "xylarion", "topsecretoperationtitle", "z9qsecretphrase"):
        assert secret not in serialized_wds
        assert secret not in serialized_mai
        assert secret not in serialized_logs

    assert any("[CountryContext]" in rec.getMessage() for rec in caplog.records)


def test_fail_open_when_wds_or_mai_fails():
    def broken_wds(_url: str, _params: dict) -> dict:
        raise TimeoutError("WDS egress blocked")

    mai_ok = _FakeMaiSearch({
        "project lessons learned": [
            SimpleNamespace(
                url="https://ieg.worldbankgroup.org/eval",
                title="Peer FCV Synthesis",
                snippet="Strengthen community grievances early.",
                page_age="2025-01-01",
            )
        ]
    })
    b1 = cpc.fetch_country_programme_context(
        countries=["Somalia"], sector="Water", wds_get=broken_wds, mai_search_client=mai_ok, use_cache=False
    )
    assert b1 is not None
    assert b1.wds_status == "error"
    assert b1.mai_status == "ok"
    assert len(b1.records) == 1

    b2 = cpc.fetch_country_programme_context(
        countries=["Somalia"],
        sector="Water",
        wds_get=broken_wds,
        mai_search_client=_FakeMaiSearch(fail=True),
        use_cache=False,
    )
    assert b2 is not None
    assert b2.wds_status == "error"
    assert b2.mai_status == "error"
    assert b2.records == ()


def test_climate_context_evidence_cap_and_runtime_acceptance():
    records = tuple(
        cpc.ProgrammeRecord(
            record_id=f"rec-{i}",
            kind="icr" if i % 2 == 0 else "pad",
            title=f"Somalia Resilient Water Phase {i}",
            country="Somalia",
            sector="Water",
            doc_date="2025-01-10",
            fy_period="",
            project_id=f"P17000{i}",
            url=f"https://documents.worldbank.org/curated/en/{i}",
            summary="Lesson summary " * 40,
            source="wds",
            is_peer=(i == 4),
        )
        for i in range(6)
    )
    bundle = cpc.ProgrammeContextBundle(
        countries=("Somalia",),
        sector="Water",
        cpf_basis="Somalia CPF FY24-28 (2024-01-31)",
        cpf_url="https://documents.worldbank.org/curated/en/cpf",
        cpf_is_stale=False,
        freshness_note="",
        cpf_uploaded_by_user=False,
        records=records,
        sources=(),
        wds_status="ok",
        mai_status="ok",
        elapsed_ms=10,
    )
    evidence = cpc.to_climate_context_evidence(bundle, max_chars=900)
    assert evidence
    assert sum(len(item.statement) for item in evidence) <= 900
    assert all(item.source_kind == "programme_context" for item in evidence)
    assert any(item.evidence_id.startswith("CE-WDS-") for item in evidence)

    # Verify runtime bridge forwards extra_context_evidence without dropping it.
    import sector_lenses.climate_verified_runtime as cvr

    captured_context: list = []

    def fake_pipeline(**kwargs):
        captured_context.extend(kwargs["context_evidence"])
        raise RuntimeError("stop after capturing context")

    orig = cvr.run_verified_climate_pipeline
    cvr.run_verified_climate_pipeline = fake_pipeline
    try:
        with pytest.raises(RuntimeError, match="stop after capturing"):
            cvr.run_verified_from_doc_parts(
                doc_parts=[{"label": "PROJECT DOCUMENT", "name": "PAD.txt", "raw_text": "Somalia water project. " * 20}],
                climate_grounding={},
                clients=SimpleNamespace(),
                run_id="r-1",
                extra_context_evidence=evidence,
            )
    finally:
        cvr.run_verified_climate_pipeline = orig
    assert all(ev in captured_context for ev in evidence)


def test_pluggable_provider_classification_floor():
    class InternalProvider:
        def fetch(self, **_kwargs):
            return cpc.ProgrammeContextBundle(
                countries=("Somalia",),
                sector="Water",
                cpf_basis="Internal RRA Brief (Official Use)",
                cpf_url="",
                cpf_is_stale=False,
                freshness_note="",
                cpf_uploaded_by_user=False,
                records=(
                    cpc.ProgrammeRecord(
                        record_id="rra-1", kind="cpf_summary", title="Internal RRA Brief",
                        country="Somalia", sector="Water", doc_date="2026-01-01",
                        fy_period="", project_id="", url="", summary="Drivers summary.",
                        source="internal", classification_level="official_use",
                    ),
                ),
                sources=(),
                wds_status="ok",
                mai_status="skipped",
                elapsed_ms=5,
                min_classification_level="official_use",
            )

    bundle = cpc.fetch_country_programme_context(
        countries=["Somalia"], sector="Water", provider=InternalProvider()
    )
    assert bundle is not None and bundle.min_classification_level == "official_use"
    assert app_module._effective_stage1_classification("public", bundle) == "official_use"


def test_route_gating_and_stage1_injection(monkeypatch):
    client = app_module.app.test_client()

    monkeypatch.delenv("FCV_INTERNAL_CONTEXT_ENABLED", raising=False)
    assert client.get("/api/sector-lenses").get_json()["internal_context_enabled"] is False

    monkeypatch.setenv("FCV_INTERNAL_CONTEXT_ENABLED", "1")
    monkeypatch.setenv("FCV_ALLOW_INTERNAL_DOCS", "1")
    assert client.get("/api/sector-lenses").get_json()["internal_context_enabled"] is True

    captured_calls: list[dict] = []
    captured_messages: list = []

    def fake_research(plan, assessment_id="", **kwargs):
        captured_calls.append(dict(kwargs))
        yield {"result": {
            "core_brief": "Brief.",
            "climate_research": {},
            "lens_context_sources": [],
            "climate_grounding": {},
            "country_programme_context": cpc.ProgrammeContextBundle(
                countries=("Somalia",),
                sector="Water",
                cpf_basis="Somalia CPF FY24-28 [FY24-28] (2024-01-31)",
                cpf_url="https://documents.worldbank.org/curated/en/123",
                cpf_is_stale=False,
                freshness_note="",
                cpf_uploaded_by_user=False,
                records=(),
                sources=({"kind": "cpf", "title": "Somalia CPF", "url": "https://documents.worldbank.org/curated/en/123", "date": "2024-01-31", "project_id": "", "source": "wds", "is_peer": ""},),
                wds_status="ok",
                mai_status="skipped",
                elapsed_ms=5,
            ) if kwargs.get("include_programme_context") else None,
        }}

    def fake_stream(messages, _max_tokens, stage, **kwargs):
        if stage == 1:
            captured_messages.extend(messages)
        kwargs["run_state"].result = "Stage 1 ok." if stage < 3 else _wrapped(_payload())
        kwargs["run_state"].stop_reason = "end_turn"
        yield 'data: {"chunk": "ok"}\n\n'

    monkeypatch.setattr(app_module, "_iter_stage1_research", fake_research)
    monkeypatch.setattr(app_module, "_stream_stage", fake_stream)
    monkeypatch.setattr(app_module, "extract_country_name", lambda *_a: "Somalia")
    monkeypatch.setattr(app_module, "extract_sector_name", lambda *_a: "Water")
    monkeypatch.setattr(app_module, "get_fast_client", lambda: object())
    monkeypatch.setattr(app_module, "extract_instrument_type", lambda _t: "IPF")
    monkeypatch.setattr(app_module, "extract_temporal_context", lambda _t: {})
    monkeypatch.setattr(app_module, "extract_regime_context", lambda _t, _i: {})
    monkeypatch.setattr(app_module, "extract_country_classification", lambda _t: {"category": "Conflict-Affected"})
    monkeypatch.setattr(app_module, "extract_lens_evidence", lambda *_a: {})

    doc = {"name": "PAD.txt", "type": "text", "docRole": "primary", "content": "Water project in Somalia. " * 20}

    # Opt-out skips programme context kwargs.
    resp_off = client.post("/api/run-express", json={
        "active_lenses": [], "review_mode": "design", "document_type": "PAD",
        "instrument_type": "IPF", "documents": [doc], "include_programme_context": False,
    })
    assert resp_off.status_code == 200
    events_off = _decode_sse(resp_off)
    assert captured_calls[-1] == {}
    s1_off = next(e for e in events_off if e.get("stage_done") == 1)
    assert "country_programme_context" not in s1_off

    # Default (enabled) runs programme context, injects Stage 1 block, emits summary.
    captured_messages.clear()
    resp_on = client.post("/api/run-express", json={
        "active_lenses": [], "review_mode": "design", "document_type": "PAD",
        "instrument_type": "IPF", "documents": [doc],
    })
    assert resp_on.status_code == 200
    events_on = _decode_sse(resp_on)
    assert captured_calls[-1].get("include_programme_context") is True
    s1_on = next(e for e in events_on if e.get("stage_done") == 1)
    assert s1_on["country_programme_context"]["cpf_basis"].startswith("Somalia CPF FY24-28")
    joined_prompt = json.dumps(captured_messages)
    assert "WORLD BANK COUNTRY PROGRAMME & PORTFOLIO CONTEXT" in joined_prompt
    assert "Somalia CPF FY24-28" in joined_prompt


def test_expired_wds_cen_promotes_newer_mai_cpf_and_normalizes_hex_titles():
    assert cpc.extract_fy_range("COUNTRY PARTNERSHIP FRAMEWORK FOR THE REPUBLIC OF CHAD FY26 FY31") == (
        "FY26-FY31",
        2031,
    )
    assert (
        cpc.normalize_programme_source_title(
            "496D706C656D656E746174696F6E205265706F7274",
            "https://documents.worldbank.org/curated/en/999",
        )
        == "Implementation Report"
    )
    assert cpc.programme_source_kind_label("cpf_summary") == "Country strategy (web)"

    def fake_wds_get(_url: str, params: dict) -> dict:
        if "Country Partnership Framework" in params.get("docty_exact", ""):
            return _wds_payload([
                {
                    "id": "cen-old",
                    "display_title": "Chad - Country Engagement Note FY23-FY24",
                    "docty": "Country Engagement Note",
                    "docdt": "2022-11-29T00:00:00Z",
                    "url": "https://documents.worldbank.org/curated/en/cen-old",
                },
            ])
        return _wds_payload([])

    mai_search = _FakeMaiSearch({
        "Country Partnership Framework": [
            SimpleNamespace(
                url="https://www.worldbank.org/en/country/chad/overview",
                title="Country Partnership Framework for the Republic of Chad FY26 FY31",
                snippet="Supports resilience and inclusion across FY26 FY31.",
                page_age="2025-10-01",
            )
        ],
    })
    bundle = cpc.fetch_country_programme_context(
        countries=["Chad"],
        sector="Health",
        assessment_id="chad-test",
        wds_get=fake_wds_get,
        mai_search_client=mai_search,
        today=date(2026, 12, 6),
        use_cache=False,
    )
    assert bundle is not None
    assert "FY26 FY31" in bundle.cpf_basis
    assert "(per web search, verify)" in bundle.cpf_basis
    assert bundle.cpf_url == "https://www.worldbank.org/en/country/chad/overview"
    assert bundle.cpf_is_stale is False
