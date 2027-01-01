"""Climate-FCV readout restructure (phase 4, editorial rules 2026-12-04).

The verified reader stays byte-identical; the executive summary, short titles, "Where in the PAD"
and the before-review close travel alongside it as ``climate_readout`` from the checklist call."""

import json

import docx

import review_stage as rs
from tests.test_fcv_readout import CLIMATE_READER, climate

READOUT = {
    "summary": ["The setting paragraph names one fact. The design gets siting right.",
                "That siting leaves access open. Herders could lose dry-season water."],
    "priorities": [{"rank": 1, "title": "Protect dry-season access at new water points",
                    "summary": "Access rules are missing. Add them to the Project Description.",
                    "where": "Project Description (Component 2)"},
                   {"rank": 2, "title": "Link monitoring to siting decisions",
                    "summary": "Nobody acts on the signals. Name them in the Results Framework.", "where": "Results Framework"}],
    "before_review": {"for_review": "write access rules into the Project Description.",
                      "after_approval": "community plans can name upkeep owners."},
    "review_close": ["One aim links the priorities. Not all are needed now.",
                     "The review should be able to answer two questions. The PAD can carry Priority 1.",
                     "The rest can follow. Supervision takes over in section 06."],
}


def _dd(readout=None):
    return {"next_review_label": "Decision Review", "after_review_label": "After approval",
            "dd_checklist": [], "watch_list": [{"label": "Enclosure (ISR risk flag)", "text": "Watch fencing. Check access."}],
            "climate_readout": READOUT if readout is None else readout}


def test_normalize_climate_readout_keeps_known_ranks_and_drops_empty_parts():
    raw = dict(READOUT, priorities=READOUT["priorities"] + [{"rank": 9, "title": "Ghost"}],
               summary=["Para with **bold** — and a dash.", "  ", "Second."])
    out = rs.normalize_climate_readout(raw, [1, 2])
    assert [p["rank"] for p in out["priorities"]] == [1, 2]
    assert out["summary"] == ["Para with bold, and a dash.", "Second."]
    assert out["review_close"] == READOUT["review_close"]
    assert rs.normalize_climate_readout({"summary": "not a list"}, [1]) == {}
    assert rs.normalize_climate_readout(None) == {}


def test_climate_prompt_asks_for_readout_even_without_a_checklist_column():
    block = rs.climate_readout_prompt_block("", {})
    assert "readout.summary" in block and "BEFORE THE" in block and "readout.before_review" in block
    prompt = rs.climate_checklist_prompt(None, CLIMATE_READER, block)
    assert '"readout"' in prompt and '"dd_checklist"' not in prompt and "executive summary" in prompt
    with_checklist = rs.climate_checklist_prompt("key", CLIMATE_READER, block)
    assert '"dd_checklist"' in with_checklist and '"readout"' in with_checklist
    assert '"narrative"' in with_checklist  # the readout digest carries priority narratives
    assert rs.climate_checklist_prompt(None, CLIMATE_READER) == ""


def test_climate_done_fields_carry_the_normalised_readout():
    from app import climate_review_stage_done_fields

    def fake(prompt):
        return json.dumps({"dd_checklist": [], "watch_list": [], "readout": READOUT})

    done = climate_review_stage_done_fields(CLIMATE_READER, "ir", {}, "design", call=fake)
    assert done["climate_readout"]["summary"] == READOUT["summary"]
    assert [p["rank"] for p in done["climate_readout"]["priorities"]] == [1, 2]

    def broken(prompt):
        raise RuntimeError("provider down")

    assert climate_review_stage_done_fields(CLIMATE_READER, "ir", {}, "design", call=broken)["climate_readout"] == {}


def test_browser_climate_readout_has_views_and_the_agreed_order():
    html = climate(CLIMATE_READER, {"draftingAllowed": True, "advisoryText": "Suggestions only.", "ddChecklist": _dd(),
                                    "fileNames": ["PAD.pdf"]})
    assert 'data-fr-tab="summary"' in html and 'data-fr-view="detail"' in html
    summary = html.split('data-fr-view="detail"')[0]
    assert "Protect dry-season access at new water points" in summary and "Access rules are missing." in summary
    assert "Priorities for the current stage" in summary and "Decision Review" in summary and "Subsequent actions and follow-up" in summary and "After approval" in summary
    detail = html.split('data-fr-view="detail"')[1]
    detail = detail[detail.find('<section class="fr-section'):]  # skip the contents list
    order = ["Overall Assessment", "Assessment Findings", "Climate and FCV Sensitivity and Responsiveness",
             "Ranked Operational Priorities", "Where in the PAD", "Before the Decision Review",
             "Watch List for Supervision", "Guidance and sources"]
    positions = [detail.find(label) for label in order]
    assert all(p >= 0 for p in positions) and positions == sorted(positions), positions
    assert "Project Description (Component 2)" in detail and "Related priorities:" in detail
    for gone in ("Limitations", "Smaller Points", "Relevant WBG Guidance", "fr-limits-sec", "When to address"):
        assert gone not in html, gone
    assert '<div class="fr-sc-label">Snapshot</div>' in summary
    assert '<div class="fr-sc-label">Snapshot</div>' in detail
    assert "The setting paragraph names one fact." in detail and "Herders could lose dry-season water." in detail
    assert "Concept stage only." in detail and "not an official WBG classification" in detail
    assert "Supports judgment." not in html  # generic advisory notice is stated once, in the basis line wording


def test_browser_climate_without_readout_shows_detailed_note_only_with_reader_titles():
    html = climate(CLIMATE_READER, {"draftingAllowed": True, "ddChecklist": _dd(readout={})})
    assert "data-fr-tab" not in html and "Ranked Operational Priorities" in html
    assert ">First<" in html and "Concept" in html  # slug target in reader casing as the Where fallback


def test_word_climate_note_uses_annexes_basis_line_and_short_titles(tmp_path):
    from sector_lenses.climate_verified_render import title_key, write_reader_docx

    reader = dict(CLIMATE_READER, operation_context={"document_type": "PID", "instrument_type": "IPF"},
                  summary_overview=["Opening paragraph. Second sentence. [Verify before sharing: check the IOM figure.]",
                                    "Context paragraph."],
                  evidence_trail={"limitations": ["Concept stage only.", "Review snapshot: preview-c1202ee"]})
    path = tmp_path / "climate.docx"
    ctx = {
        "cpf_basis": "Syria - Country Engagement Note FY25-FY26 (2025-06-01)",
        "freshness_note": "Current strategy — verify.",
        "sources": [{"kind": "cen", "title": "Syria CEN", "url": "https://documents.worldbank.org/curated/en/2/test", "date": "2025-06-01"}],
    }
    write_reader_docx(reader, path, snapshot_sha256="abc123", report_meta={"project_file_names": ["PID.pdf"], "country_programme_context": ctx}, dd=_dd())
    document = docx.Document(str(path))
    text = "\n".join(p.text for p in document.paragraphs)
    cells = "\n".join(c.text for t in document.tables for row in t.rows for c in row.cells)
    for label in ("Overall Assessment", "Assessment Findings", "Ranked Operational Priorities", "Before the Decision Review",
                  "Annex B. Watch List for Supervision", "Annex C. Guidance and sources", "Documents reviewed: PID.pdf.",
                  "Country strategy basis: Syria - Country Engagement Note FY25-FY26 (2025-06-01)."):
        assert label.casefold() in (text + cells).casefold(), label
    assert "Syria CEN" in cells and "\u2014" not in (text + cells)
    assert "Protect dry-season access at new water points" in cells and "Where in the PAD" in cells
    for gone in ("Review snapshot", "abc123", "Limitations", "subjective judgement", "Drafting target", "Points to check"):
        assert gone not in text + cells, gone
    assert "[Verify before sharing" not in text.split("POINTS TO VERIFY BEFORE SHARING")[0]
    assert "POINTS TO VERIFY BEFORE SHARING" in text
    assert "Check the IOM figure." in text
    assert title_key("pad - project description") == "PAD - Project Description"
    assert title_key("results framework and m&e") == "Results Framework and M&E"


def test_implementation_reviews_never_get_a_design_review_label():
    """2026-12-04 review: an approved PAD under implementation is not heading to a Decision Review."""
    assert rs.next_review_label("", {"document_type": "PAD"}, "PAD") == "Decision Review"
    assert rs.next_review_label("", {"document_type": "PAD"}, "PAD", "implementation") == "next review"
    assert rs.next_review_label("appraisal", {}, "", "implementation") == "next review"
    assert rs.next_review_label("", {}, "Restructuring Paper", "implementation") == "restructuring review"
    assert "BEFORE THE NEXT REVIEW" in rs.before_review_prompt_block("", {"document_type": "PAD"}, "PAD",
                                                                     review_mode="implementation")


def test_readout_digest_keeps_every_priority_when_the_reader_is_long():
    long = "x" * 1700
    reader = dict(CLIMATE_READER,
                  assessment_themes=[{"title": f"T{i}", "paragraphs": [long]} for i in range(5)],
                  priorities=[{"rank": n, "title": f"P{n}", "narrative": long * 2} for n in range(1, 6)])
    digest = json.loads(rs._reader_digest(reader, 24000, readout=True))
    assert [p["rank"] for p in digest["priorities"]] == [1, 2, 3, 4, 5]
    assert len(json.dumps(digest, ensure_ascii=False)) <= 24000


def test_climate_call_is_skipped_when_there_is_nothing_to_ask_for(monkeypatch):
    from app import climate_review_stage_done_fields
    calls = []
    monkeypatch.setattr(rs, "checklist_column", lambda *a, **k: (None, ""))
    done = climate_review_stage_done_fields(dict(CLIMATE_READER, priorities=[]), "", {}, "design",
                                            call=lambda prompt: calls.append(prompt) or "{}")
    assert calls == [] and done["climate_readout"] == {}


def test_climate_done_fields_default_client_disables_sonnet55_thinking(monkeypatch):
    import types
    import app as app_mod

    seen = []
    payload = {
        "dd_checklist": [
            {"question_id": f"{el}_ir", "read": "partly", "shows": "S.", "missing": "M.", "check": "C."}
            for el, _ in rs.CHECKLIST_ELEMENTS
        ],
        "watch_list": [{"label": "Access risk (ISR)", "text": "Watch access. Check monthly."}],
        "readout": READOUT,
    }

    class FakeMessages:
        def create(self, **kwargs):
            seen.append(kwargs)
            return types.SimpleNamespace(content=[types.SimpleNamespace(text=json.dumps(payload))])

    monkeypatch.setattr(app_mod, "MODEL_STANDARD", "claude-sonnet-5-5")
    monkeypatch.setattr(app_mod, "get_client", lambda: types.SimpleNamespace(messages=FakeMessages()))

    done = app_mod.climate_review_stage_done_fields(CLIMATE_READER, "ir", {}, "design")
    assert len(seen) == 1
    assert seen[0]["thinking"] == {"type": "between_tools"}
    assert len(done["dd_checklist"]) == 7
    assert len(done["watch_list"]) == 1
    assert done["climate_readout"]["summary"] == READOUT["summary"]


def test_climate_done_fields_logs_warning_on_non_json_reply(caplog):
    import logging
    from app import climate_review_stage_done_fields

    with caplog.at_level(logging.WARNING, logger="app"):
        done = climate_review_stage_done_fields(
            CLIMATE_READER, "ir", {}, "design", call=lambda prompt: "Thinking only, no braces"
        )
    assert done["climate_readout"] == {}
    assert any("no JSON object in response" in r.message for r in caplog.records)
