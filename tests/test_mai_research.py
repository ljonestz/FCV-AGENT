"""mAI research pipeline: guarded public queries, mAI search, Claude synthesis.

All search and model calls are local fakes. No network.
"""
from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest

import app as app_module
import mai_research
from fcv_core_research import normalize_core_research_response
from mai_research import run_mai_research, text_to_blocks
from mai_search import SearchHit

HITS = [
    SearchHit(
        "https://www.crisisgroup.org/africa/chad-conflict",
        "Chad conflict update",
        "Armed clashes in eastern Chad displaced thousands of people in 2026.",
        "2026-10-01",
    ),
    SearchHit(
        "https://reliefweb.int/report/chad/displacement",
        "Chad displacement report",
        "Displacement in Chad rose sharply as refugees arrived from Sudan.",
        "2026-09-15",
    ),
]


class FakeSearch:
    def __init__(self, hits=HITS, per_query=None):
        self.hits = list(hits)
        self.per_query = per_query
        self.queries = []

    def search(self, query):
        self.queries.append(query)
        if self.per_query is not None:
            return list(self.per_query.pop(0)) if self.per_query else []
        return list(self.hits)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return None

    def close(self):
        return None


class FakeClient:
    def __init__(self, text="Displacement rose [2]."):
        self.text = text
        self.calls = []
        self.messages = SimpleNamespace(create=self._create)
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._beta))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=self.text)],
            stop_reason="end_turn",
        )

    def _beta(self, **kwargs):
        raise AssertionError("beta web_search must not be called under mai")


def _run(search, client, queries, **extra):
    return run_mai_research(
        queries=queries,
        synthesis_prompt="Base research prompt.",
        client=client,
        model="claude-sonnet-5-5",
        max_tokens=4000,
        document_text=extra.pop("document_text", ""),
        protected_terms=extra.pop("protected_terms", ()),
        assessment_id="a-1",
        search=search,
        **extra,
    )


def test_blocked_query_is_never_searched_and_is_logged(caplog):
    search = FakeSearch()
    client = FakeClient()
    with caplog.at_level(logging.INFO, logger="fcv.external_query"):
        _run(
            search, client,
            ["Chad conflict security situation 2026", "Lake Chad Resilience Project risks",
             "Chad humanitarian displacement situation 2026"],
            protected_terms=["Lake Chad Resilience Project"],
        )
    assert search.queries == [
        "Chad conflict security situation 2026",
        "Chad humanitarian displacement situation 2026",
    ]
    log = "\n".join(record.getMessage() for record in caplog.records)
    assert '"allowed": false' in log
    assert "protected_term" in log
    assert "Lake Chad Resilience" not in log


def test_document_overlap_query_is_blocked():
    search = FakeSearch()
    doc = "the project will rehabilitate rural water points in Ouaddai province"
    _run(
        search, FakeClient(),
        ["rehabilitate rural water points in Ouaddai province", "Chad conflict 2026"],
        document_text=doc,
    )
    assert search.queries == ["Chad conflict 2026"]


def test_synthesis_prompt_numbers_sources_and_markers_become_citations():
    client = FakeClient("Displacement rose [2].")
    blocks = _run(FakeSearch(), client, ["Chad conflict security situation 2026"])
    prompt = client.calls[0]["messages"][0]["content"]
    assert prompt.startswith("Base research prompt.")
    assert "[1] Chad conflict update - https://www.crisisgroup.org/africa/chad-conflict - " in prompt
    assert "[2] Chad displacement report - https://reliefweb.int/report/chad/displacement" in prompt
    assert "—" not in prompt
    assert "tools" not in client.calls[0]
    result_blocks = [b for b in blocks if b.type == "web_search_tool_result"]
    assert len(result_blocks) == 1
    assert [r.url for r in result_blocks[0].content] == [h.url for h in HITS]
    assert result_blocks[0].content[0].type == "web_search_result"
    assert result_blocks[0].content[0].page_age == "2026-10-01"
    text_blocks = [b for b in blocks if b.type == "text"]
    assert len(text_blocks) == 1
    assert text_blocks[0].text == "Displacement rose."
    (citation,) = text_blocks[0].citations
    assert citation.type == "web_search_result_location"
    assert citation.url == HITS[1].url
    assert citation.title == HITS[1].title
    assert citation.cited_text == HITS[1].snippet


def test_unknown_markers_dropped_and_all_markers_stripped():
    blocks = text_to_blocks("Background only [7]. Both agree [1, 2][9]. Close.", HITS)
    texts = "".join(b.text for b in blocks)
    assert "[" not in texts
    cited = [b for b in blocks if b.citations]
    assert len(cited) == 1
    assert [c.url for c in cited[0].citations] == [HITS[0].url, HITS[1].url]


def test_zero_hits_skips_synthesis():
    client = FakeClient()
    assert _run(FakeSearch(hits=[]), client, ["Chad conflict 2026"]) == []
    assert client.calls == []


def test_dedupes_by_url_and_caps_sources():
    many = [SearchHit(f"https://example{i}.org/a", f"T{i}", f"s{i}") for i in range(30)]
    client = FakeClient("Note [1].")
    blocks = _run(
        FakeSearch(per_query=[many[:16], many[10:26] + [HITS[0]]]), client,
        ["Chad q1", "Chad q2"],
    )
    (result,) = [b for b in blocks if b.type == "web_search_tool_result"]
    urls = [r.url for r in result.content]
    assert len(urls) == len(set(urls)) == mai_research.CORE_MAX_SOURCES


def test_per_query_blocks_for_climate_shape():
    groups = [HITS[:1] + [SearchHit(f"https://e{i}.org", f"T{i}", "s") for i in range(10)],
              HITS[1:]]
    blocks = _run(
        FakeSearch(per_query=groups), FakeClient("x [1]."), ["Chad a", "Chad b"],
        max_sources=15, per_query_cap=8,
    )
    results = [b for b in blocks if b.type == "web_search_tool_result"]
    assert [len(b.content) for b in results] == [8, 1]


def test_deadline_passed_stops_search_and_synthesis():
    search, client = FakeSearch(), FakeClient()
    now = [100.0]
    assert _run(search, client, ["Chad a"], deadline=99.0, clock=lambda: now[0]) == []
    assert search.queries == [] and client.calls == []


def test_normalizer_end_to_end_keeps_hit_urls():
    client = FakeClient("Clashes displaced thousands [1]. Displacement rose [2].")
    blocks = _run(FakeSearch(), client, ["Chad conflict security situation 2026"])
    result = normalize_core_research_response(blocks, "Chad")
    assert {s["url"] for s in result["sources"]} == {h.url for h in HITS}


def test_protected_terms_from_profile_skips_public_only_names():
    terms = mai_research.protected_terms_from_profile(
        {"documents": ["Chad.pdf", "P512345_Lake-Chad PAD.docx"],
         "project_ids": ["P512345"], "project_elements": ["Component 1"]},
        public_words=["chad"],
    )
    assert "Chad" not in terms
    assert "P512345 Lake Chad PAD" in terms
    assert "P512345" in terms and "Component 1" in terms


def test_hazards_from_bank_context_are_allowlisted():
    ctx = {"selected_scope": [{"statement": "Recurrent floods and droughts; flooding; "
                                            "secret project name"}]}
    assert mai_research.hazards_from_bank_context(ctx)[:2] == ["flood", "drought"]


# ---- app integration -----------------------------------------------------

@pytest.fixture
def mai_env(monkeypatch):
    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")
    monkeypatch.delenv("FCV_RESEARCH_MODEL", raising=False)
    monkeypatch.delenv("CLIMATE_RESEARCH_MODE", raising=False)
    search = FakeSearch()
    monkeypatch.setattr(app_module, "_make_mai_search", lambda *a, **k: search)
    return search


def test_core_research_under_mai_uses_guarded_queries(mai_env):
    client = FakeClient("Clashes displaced thousands [1]. Displacement rose [2].")
    result = app_module.run_fcv_web_research(
        "Chad", "Health", client, project_profile={
            "documents": ["Chad Health PAD.docx"], "project_ids": ["P512345"],
            "document_excerpt": "Confidential excerpt text about the project",
        },
    )
    assert len(mai_env.queries) == 4
    assert all("P512345" not in q for q in mai_env.queries)
    assert client.calls[0]["model"] == "claude-sonnet-5-5"
    assert client.calls[0]["max_tokens"] == 5500
    assert result["status"] != "unavailable"
    assert {s["url"] for s in result["sources"]} == {h.url for h in HITS}
    assert result["ccdr_context"] == {}


def test_core_research_zero_hits_returns_unavailable(mai_env):
    mai_env.hits = []
    client = FakeClient()
    result = app_module.run_fcv_web_research("Chad", "Health", client)
    assert result["status"] == "unavailable"
    assert result["sources"] == []
    assert client.calls == []


def test_core_research_unknown_country_sends_nothing(mai_env):
    result = app_module.run_fcv_web_research("Atlantis", "Health", FakeClient())
    assert mai_env.queries == []
    assert result["status"] == "unavailable"


def test_core_research_mai_unavailable_degrades(monkeypatch, capsys):
    from mai_client import MaiUnavailable

    monkeypatch.setenv("FCV_LLM_PROVIDER", "mai")

    def boom(*a, **k):
        raise MaiUnavailable("mAI credentials are unavailable.")

    monkeypatch.setattr(app_module, "_make_mai_search", boom)
    result = app_module.run_fcv_web_research("Chad", "Health", FakeClient())
    assert result["status"] == "unavailable"
    assert "MaiUnavailable" in capsys.readouterr().out


def test_core_research_anthropic_still_uses_web_search_tool(monkeypatch):
    monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("FCV_RESEARCH_MODEL", raising=False)
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(content=[], stop_reason="end_turn")

    client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))
    monkeypatch.setattr(app_module, "_make_mai_search",
                        lambda *a, **k: pytest.fail("mai search under anthropic"))
    app_module.run_fcv_web_research("Chad", "Health", client)
    assert calls[0]["tools"][0]["type"] == "web_search_20250305"


def test_climate_research_under_mai_feeds_blocks_to_structuring(mai_env, monkeypatch):
    mai_env.per_query = [HITS[:1], HITS[1:], []]
    client = FakeClient("Floods displaced herders [1]. Displacement rose [2].")
    seen = {}

    def fake_packet(content, profile):
        seen["content"] = content
        return {"sources": [], "notes": "", "passage_diagnostics": {}}

    monkeypatch.setattr(app_module, "build_climate_evidence_packet", fake_packet)
    monkeypatch.setattr(app_module, "build_climate_passage_selection_prompt", lambda p: "select")
    structuring = []

    def beta_create(**kwargs):
        structuring.append(kwargs)
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text="no block")],
            stop_reason="end_turn", usage=None,
        )

    client.beta = SimpleNamespace(messages=SimpleNamespace(create=beta_create))
    app_module.run_climate_web_research(
        "Chad", "Water", {"bank_context": {"note": "drought and flood risk"}},
        client, "a-2",
    )
    assert mai_env.queries[0].startswith("Chad flood drought climate risk hazards")
    assert client.calls[0]["max_tokens"] == 3000
    types_ = [getattr(b, "type", "") for b in seen["content"]]
    assert types_.count("web_search_tool_result") == 2
    assert structuring and structuring[0]["model"] == app_module.MODEL_LIGHT
    assert all("tools" not in call for call in structuring)


def test_climate_bank_only_under_mai_sends_no_query(mai_env, monkeypatch):
    monkeypatch.setenv("CLIMATE_RESEARCH_MODE", "bank_only")
    client = FakeClient()
    bundle = app_module.run_climate_web_research("Chad", "Water", {}, client, "a-3")
    assert mai_env.queries == [] and client.calls == []
    assert bundle["attempts"] == 0


def test_climate_research_mai_deadline_passed_sends_nothing(mai_env):
    client = FakeClient()
    app_module.run_climate_web_research(
        "Chad", "Water", {}, client, "a-4", deadline=10.0, clock=lambda: 20.0,
    )
    assert mai_env.queries == [] and client.calls == []


# ---- provenance and bank_only (review fixes) -------------------------------

PROVIDER_CAUTION = "(caution: search-provider summary, not a verbatim quote from the source)"


def test_citations_are_flagged_and_core_brief_shows_caution():
    client = FakeClient("Clashes displaced thousands [1]. Displacement rose [2].")
    blocks = _run(FakeSearch(), client, ["Chad conflict security situation 2026"])
    cited = [c for b in blocks if b.type == "text" for c in b.citations]
    assert cited and all(c.provider_summary is True for c in cited)
    result = normalize_core_research_response(blocks, "Chad")
    assert all(s.get("provider_summary") is True for s in result["sources"])
    assert result["brief"].count(PROVIDER_CAUTION) == len(result["sources"])


def test_anthropic_citations_get_no_provider_caution():
    blocks = [SimpleNamespace(type="text", text="Displacement rose.", citations=[
        SimpleNamespace(type="web_search_result_location", url=HITS[1].url,
                        title=HITS[1].title, cited_text=HITS[1].snippet)])]
    result = normalize_core_research_response(blocks, "Chad")
    assert result["sources"] and "provider_summary" not in result["sources"][0]
    assert "search-provider summary" not in result["brief"]


def test_overlong_snippet_is_dropped_not_cut():
    long_hit = SearchHit("https://www.crisisgroup.org/long", "Long", "z" * 1600)
    client = FakeClient("Point [1].")
    blocks = _run(FakeSearch(hits=[long_hit]), client, ["Chad conflict 2026"])
    prompt = client.calls[0]["messages"][0]["content"]
    assert "z" * 100 not in prompt and "(no snippet)" in prompt
    (citation,) = [c for b in blocks if b.type == "text" for c in b.citations]
    assert citation.cited_text == ""


def test_core_bank_only_under_mai_sends_no_query(mai_env, monkeypatch):
    monkeypatch.setenv("CLIMATE_RESEARCH_MODE", "bank_only")
    client = FakeClient()
    result = app_module.run_fcv_web_research("Chad", "Health", client)
    assert mai_env.queries == [] and client.calls == []
    assert result["status"] == "unavailable"
    assert "turned off by configuration" in result["brief"]
    assert "could not be completed" not in result["brief"]
    assert chr(0x2014) not in result["brief"]


def test_stage1_bank_only_climate_off_under_mai_never_searches(mai_env, monkeypatch):
    monkeypatch.setenv("CLIMATE_RESEARCH_MODE", "bank_only")
    monkeypatch.setattr(app_module, "get_research_client", lambda: FakeClient())
    app_module._research_cache.clear()
    plan = {"country": "Chad", "sector": "Health",
            "core": {"max_tokens": 5500, "max_uses": 4},
            "climate": {"enabled": False}, "project_profile": {}}
    list(app_module._iter_stage1_research(plan, "a-9", budget_seconds=30))
    assert mai_env.queries == []


def test_core_bank_only_under_anthropic_unchanged(monkeypatch):
    monkeypatch.delenv("FCV_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("FCV_RESEARCH_MODEL", raising=False)
    monkeypatch.setenv("CLIMATE_RESEARCH_MODE", "bank_only")
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(content=[], stop_reason="end_turn")

    client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))
    app_module.run_fcv_web_research("Chad", "Health", client)
    assert calls and calls[0]["tools"][0]["type"] == "web_search_20250305"


def test_climate_real_packet_keeps_url_title_and_caution():
    from live_source_policy import PROVIDER_SUMMARY_NOTE
    from sector_lenses.research import (
        build_climate_evidence_packet,
        normalize_climate_research_bundle,
        resolve_climate_passage_selections,
    )

    client = FakeClient("Displacement in Chad rose [2]. Clashes in eastern Chad [1].")
    blocks = _run(FakeSearch(per_query=[HITS[:1], HITS[1:]]), client,
                  ["Chad a", "Chad b"], max_sources=15, per_query_cap=8)
    packet = build_climate_evidence_packet(blocks, {"country": "Chad"})
    by_url = {p["url"]: p for p in packet["passages"]}
    assert set(by_url) == {h.url for h in HITS}
    for hit in HITS:
        assert by_url[hit.url]["title"] == hit.title
        assert by_url[hit.url]["excerpt"] == hit.snippet
        assert by_url[hit.url]["provider_summary"] is True
    selections = {"selections": [{
        "passage_id": p["id"], "geographies": ["Chad"],
        "time_horizons": ["current-near-term"], "evidence_status": "observed",
        "confidence": "medium", "evidence_gap": "Check scope."}
        for p in packet["passages"]]}
    bundle = resolve_climate_passage_selections(selections, packet)
    assert bundle["claims"]
    assert all(PROVIDER_SUMMARY_NOTE in c["evidence_gap"] for c in bundle["claims"])
    assert all(s.get("provider_summary") is True for s in bundle["sources"])
    again = normalize_climate_research_bundle(bundle)
    assert all(s.get("provider_summary") is True for s in again["sources"])


def test_climate_readout_live_evidence_shows_provider_caution():
    from sector_lenses.climate_verified_render import _live_evidence_text

    record = {"statement": "Displacement rose.", "source_details": [
        {"title": "Chad displacement report", "trust_tier": "standard",
         "provider_summary": "yes"}]}
    assert _live_evidence_text(record).endswith(PROVIDER_CAUTION)
    plain = {"statement": "Displacement rose.", "source_details": [
        {"title": "T", "trust_tier": "caution"}]}
    assert _live_evidence_text(plain).endswith("(caution: outside the standard trusted list)")


def test_climate_adapter_carries_provider_summary_only_when_flagged():
    from sector_lenses.climate_context_adapter import adapt_grounding_evidence

    def grounding(flag):
        source = {"id": "climate-source-1", "url": HITS[1].url, "title": HITS[1].title,
                  "trust_tier": "standard", "source_type": "humanitarian",
                  "publication_date": "2026-09-15"}
        if flag:
            source["provider_summary"] = True
        return {"live_sources": [source], "live_claims": [{
            "id": "climate-claim-1", "claim": HITS[1].snippet,
            "source_ids": ["climate-source-1"]}]}

    (flagged,) = adapt_grounding_evidence(grounding(True))
    assert flagged.source_details[0]["provider_summary"] == "yes"
    (plain,) = adapt_grounding_evidence(grounding(False))
    assert "provider_summary" not in plain.source_details[0]


@pytest.mark.parametrize(
    ("research_model", "expected"),
    [(None, {"type": "between_tools"}), ("claude-haiku-5-5", {"type": "disabled"})],
)
def test_climate_synthesis_thinking_off_matches_model(mai_env, monkeypatch, research_model, expected):
    # Sonnet 5.5 rejects thinking {"type": "disabled"} with a 400 (seen live on
    # Posit for Syria, 2026-12-02); its "off" setting is between_tools.
    if research_model:
        monkeypatch.setenv("FCV_RESEARCH_MODEL", research_model)
    mai_env.per_query = [HITS[:1], HITS[1:], []]
    client = FakeClient("Floods displaced herders [1].")
    monkeypatch.setattr(
        app_module, "build_climate_evidence_packet",
        lambda content, profile: {"sources": [], "notes": "", "passage_diagnostics": {}},
    )
    monkeypatch.setattr(app_module, "build_climate_passage_selection_prompt", lambda p: "select")
    client.beta = SimpleNamespace(messages=SimpleNamespace(create=lambda **k: SimpleNamespace(
        content=[SimpleNamespace(type="text", text="no block")], stop_reason="end_turn", usage=None,
    )))
    app_module.run_climate_web_research("Chad", "Water", {}, client, "a-9")
    assert client.calls[0]["thinking"] == expected
