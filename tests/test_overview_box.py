"""Opening assessment display: canonical blue Snapshot box at the top of both the Executive Summary
and 01 Overall Assessment in the Detailed Note (Normal and Climate-FCV, browser and Word)."""
from io import BytesIO
from pathlib import Path

from docx import Document

import app
from tests.test_fcv_priority_advisory_exports import _docx_text
from tests.test_fcv_readout import normal

VERDICT = "The project is FCV-aware but needs sharper adaptation."


SUMMARY = {"summary": ["The design suits local fragility constraints. Mapping and safeguards give a solid base.",
                       "Targeting gaps could exclude displaced groups. Secondary safeguards are missing. Before appraisal, the team can define targeting rules."],
           "before_review": {"for_review": "Commit in the ESCP to site plans.", "after_approval": "The manual can follow."},
           "review_close": ["One aim. Not all by this review.", "Questions. Commitments (Priority 1).", "Follow-up. Supervision."],
           "priorities_transition": "Each action edits an existing instrument."}


def test_browser_normal_route_shows_blue_snapshot_box_in_01_overall_assessment():
    html = normal({})
    assert "fr-sc-tile-summary" not in html and "fr-scorecard" not in html
    exec_sec = html[html.index('fr-h1-txt">Overall Assessment<'):html.index("fr-risk")]
    assert '<div class="fr-sc-overview" data-fr-rating="overview"><div class="fr-sc-label">Snapshot</div>' in exec_sec
    assert VERDICT in exec_sec and html.count(VERDICT) == 1
    assert exec_sec.index("fr-sc-overview") < exec_sec.index("Operational context")
    assert "Sensitivity is Adequate." in html[html.index("fr-ratings-sec"):]


def test_browser_exec_summary_and_detailed_share_canonical_snapshot_box():
    html = normal({"conciseReadout": SUMMARY, "ddChecklist": {"next_review_label": "Decision Review",
                                                              "after_review_label": "After approval"}})
    assert 'class="fr-view-tabs"' in html and 'data-fr-tab="summary" aria-selected="true"' in html
    summary = html[html.index('data-fr-view="summary"'):html.index('data-fr-view="detail"')]
    assert ('<p class="fr-sc-ov-text" dir="auto">The design suits local fragility constraints. <span class="fr-sc-ov-rest">'
            'Mapping and safeguards give a solid base.</span></p>') in summary
    assert summary.count('class="fr-sc-ov-text"') == 2 and '<div class="fr-sc-label">Snapshot</div>' in summary
    assert '<ol class="fr-sum-pri">' in summary and "fr-sc-count-link" not in summary and "fr-sc-lead" not in summary
    assert "<strong>Priorities for the current stage</strong><span class=\"fr-timing-sub\">Decision Review</span>" in summary
    assert "Commit in the ESCP to site plans." in summary
    assert "<strong>Subsequent actions and follow-up</strong><span class=\"fr-timing-sub\">After approval</span>" in summary
    assert "The manual can follow." in summary
    detail = html[html.index('data-fr-view="detail"'):]
    assert detail.startswith('data-fr-view="detail" role="tabpanel" hidden>')
    detail_exec = detail[detail.index('fr-h1-txt">Overall Assessment<'):detail.index("Operational context")]
    assert '<div class="fr-sc-overview" data-fr-rating="overview"><div class="fr-sc-label">Snapshot</div>' in detail_exec
    assert "The design suits local fragility constraints." in detail_exec
    assert "Targeting gaps could exclude displaced groups." in detail_exec
    assert VERDICT not in detail_exec
    assert ">Before the Decision Review<" in detail and "Commitments (Priority 1)." in detail
    assert '<p class="fr-intro">Each action edits an existing instrument.</p>' in detail
    assert '<table class="fr-pri-table">' in detail and "<td dir=\"auto\">Results Framework</td>" in detail


def test_browser_without_exec_summary_shows_the_detailed_note_only():
    html = normal({"conciseReadout": {"headline": "H."}})
    assert "fr-view-tabs" not in html and "data-fr-view" not in html


def test_split_opening_assessment():
    md = "# T\n\n## Executive Summary\n\n### **Opening assessment**\n\n**Verdict.** More.\n\n### Operational context\n\nCtx."
    text, rest = app.split_opening_assessment(md)
    assert text == "Verdict. More." and "Opening assessment" not in rest and "Operational context" in rest
    md_two = "## Executive Summary\n\n### Opening assessment\n\nFirst para.\n\nSecond para.\n\n### Operational context\n\nCtx."
    text_two, _ = app.split_opening_assessment(md_two)
    assert text_two == "First para.\n\nSecond para."
    assert app.split_opening_assessment("No headings.") == ("", "No headings.")


def test_word_normal_route_puts_blue_snapshot_box_in_01_overall_assessment():
    md = "## Executive Summary\n\n### Opening Assessment\n\n**" + VERDICT + "**\n\n### Operational Context\n\nCrime."
    priority = {"title": "Priority 1 · Act", "risk_level": "High", "the_gap": "Gap.", "why_it_matters": "Why.",
                "actions": []}
    resp = app.app.test_client().post("/api/download-report", json={
        "summary": md, "priorities": [priority], "concise_readout": SUMMARY, "metadata": {},
        "sensitivity_summary": "Sensitivity judgment.", "responsiveness_summary": "Responsiveness judgment."})
    assert resp.status_code == 200
    doc = Document(BytesIO(resp.data))
    snapshot_tables = [t for t in doc.tables if t.rows[0].cells[0].text.startswith("SNAPSHOT")]
    assert len(snapshot_tables) == 1
    snap_cell = snapshot_tables[0].rows[0].cells[0]
    snap_text = snap_cell.text
    assert "The design suits local fragility constraints." in snap_text
    assert "Targeting gaps could exclude displaced groups." in snap_text
    # Sentence 1 of each paragraph inside the Snapshot box is bold; the remainder is regular weight.
    assert snap_cell.paragraphs[1].runs[0].bold is True
    assert any(not r.bold for r in snap_cell.paragraphs[1].runs[1:])
    assert snap_cell.paragraphs[2].runs[0].bold is True
    text = _docx_text(doc)
    assert VERDICT not in text  # canonical concise_readout.summary replaces ### Opening Assessment without duplication
    # Walk body children directly so every table's text sits at its exact XML position.
    from docx.oxml.ns import qn
    ordered_text = []
    tbl_idx = 0
    for child in doc.element.body:
        if child.tag == qn("w:p"):
            ordered_text.append("".join(t.text or "" for t in child.iter(qn("w:t"))))
        elif child.tag == qn("w:tbl"):
            ordered_text.append(" ".join(c.text for r in doc.tables[tbl_idx].rows for c in r.cells))
            tbl_idx += 1
    body_flow = "\n".join(ordered_text)
    assert body_flow.index("Overall Assessment") < body_flow.index("SNAPSHOT") < body_flow.index("OPERATIONAL CONTEXT")
    assert "OPENING ASSESSMENT" not in text.upper()
    assert "Sensitivity judgment." in text


def test_climate_route_shows_blue_snapshot_box_in_01_overall_assessment():
    from tests.test_fcv_readout import CLIMATE_READER, climate
    html = climate(CLIMATE_READER)
    exec_sec = html[html.index('fr-h1-txt">Overall Assessment<'):html.index("Operational context")]
    assert '<div class="fr-sc-overview" data-fr-rating="overview"><div class="fr-sc-label">Snapshot</div>' in exec_sec
    assert "Snapshot sentence from overview." in exec_sec
    assert "This snapshot is a high-level AI reading" not in html


def test_snapshot_rules_in_climate_prompt_and_summary_rules_in_normal_prompt():
    from fcv_snapshot_rules import (
        CLIMATE_SUMMARY_RULES,
        NORMAL_SUMMARY_RULES,
        SNAPSHOT_RULES,
    )
    from sector_lenses.climate_verified_prompts import build_verified_stage_prompt
    normal_prompt = app._stage3_apply_section_specs(app.DEFAULT_PROMPTS["3"]) + app._stage3_contract_text()
    climate_prompt = build_verified_stage_prompt("reader_compiler", {})
    assert "SNAPSHOT AND OPENING RULES" in climate_prompt and "Write fresh wording for this project." in climate_prompt
    assert "overall assessment verdict, never as a plain-language project brochure" in climate_prompt
    assert "2 + 3 sentences" in climate_prompt and "about 120 to 145 words in total" in climate_prompt
    assert "external contextual macro statistics" in climate_prompt
    assert "SNAPSHOT AND OPENING RULES" not in normal_prompt and "bold segue sentence" not in normal_prompt
    assert "OVERALL ASSESSMENT AND SUMMARY RULES" in normal_prompt
    assert "about 120-145 words, two paragraphs (2 + 3 sentences, canonical Snapshot)" in normal_prompt
    assert "180-260 words, two paragraphs" in normal_prompt
    assert "do not restate its size, financing, dates" in normal_prompt
    assert "exact same two-paragraph Snapshot" in normal_prompt
    assert "100-115 words each" not in climate_prompt
    assert "about 290-355 words overall" in climate_prompt and "about 320 combined summary words" in climate_prompt
    assert "2 + 3 sentences" in CLIMATE_SUMMARY_RULES and "about 120 to 145 words in total" in CLIMATE_SUMMARY_RULES
    for rules in (SNAPSHOT_RULES, NORMAL_SUMMARY_RULES, CLIMATE_SUMMARY_RULES):
        assert "least settled" not in rules.lower()
        assert "\u2014" not in rules and "\u2013" not in rules
    for rules in (SNAPSHOT_RULES, NORMAL_SUMMARY_RULES):
        assert "{" not in rules and "}" not in rules
    assert "least settled" not in climate_prompt.lower()
    # Confirm Stage 3 design and implementation prompt assembly passes .format() cleanly.
    for mode in ("design", "implementation"):
        rendered = app.append_core_concise_stage3_contract(
            app.get_prompt_for_stage(3),
            "PAD",
            {},
            mode,
            [],
        )
        assert "OVERALL ASSESSMENT AND SUMMARY RULES" in rendered
        assert "about 120-145 words" in rendered


def test_word_and_browser_agree_when_no_opening_assessment_heading():
    md = "## Executive Summary\n\n**Verdict sentence.** Supporting lead detail.\n\n### Operational Context\n\nContext body."
    html = normal({"stage3Markdown": md})
    assert "fr-sc-overview" in html and "Verdict sentence." in html and "Supporting lead detail." in html
    resp = app.app.test_client().post("/api/download-report", json={
        "summary": md, "priorities": [], "metadata": {},
        "sensitivity_summary": "Sens.", "responsiveness_summary": "Resp."})
    doc = Document(BytesIO(resp.data))
    assert not any(t.rows[0].cells[0].text.startswith("SNAPSHOT") for t in doc.tables)
    assert "Verdict sentence." in _docx_text(doc)


def test_opening_assessment_heading_with_suffix_is_dropped_from_the_word_narrative():
    md = "## Executive Summary\n\n### Opening Assessment (snapshot)\n\nShort verdict here.\n\n### Operational Context\n\nCtx."
    assert app.split_opening_assessment(md)[0] == "Short verdict here."
    out = app.normal_word_narrative(md)
    assert out.startswith("## Overall Assessment\n\nShort verdict here.") and "Opening Assessment" not in out


def test_word_keeps_note_only_opening_in_snapshot_box():
    md = "## Executive Summary\n\n### Opening Assessment\n\n[Verify before sharing: confirm dates.]\n\n### Operational Context\n\nCtx."
    resp = app.app.test_client().post("/api/download-report", json={
        "summary": md, "priorities": [], "metadata": {}, "sensitivity_summary": "S.", "responsiveness_summary": "R."})
    doc = Document(BytesIO(resp.data))
    assert any(t.rows[0].cells[0].text.startswith("SNAPSHOT") for t in doc.tables)
    assert "confirm dates" in _docx_text(doc)


def test_implementation_review_prompt_has_no_conflicting_opening_spec():
    src = Path(app.__file__).read_text(encoding="utf-8")
    assert "### Opening Assessment (ONE BOLD SENTENCE, 25\u201335 words)\nSummarise the project's current FCV integration status during implementation." in src
    sample = ("### Opening Assessment (ONE BOLD SENTENCE, 25\u201335 words)\nSummarise the project's current FCV integration "
              "status during implementation.\n\n### Implementation Context (150\u2013200 words, ONE PARAGRAPH)\nSynthesise the "
              "3\u20134 key FCV dynamics that have shaped implementation to date and that the remaining period must navigate.")
    out = app._stage3_apply_section_specs(sample)
    assert "ONE BOLD SENTENCE" not in out and "OVERALL ASSESSMENT AND SUMMARY RULES" in out
    assert "no segue back to the Opening Assessment" in out


def test_verify_and_heading_helpers_are_linear_and_correct():
    import time

    from fcv_docx_style import split_verify_notes
    assert split_verify_notes("A. [Verify before sharing: x.] B.") == ("A. B.", ["[Verify before sharing: x.]"])
    hostile = "[Verify before sharing:" * 20000
    started = time.perf_counter()
    assert split_verify_notes(hostile)[1] == []
    assert time.perf_counter() - started < 1.0
    assert app._is_opening_heading("### **Opening Assessment** (snapshot)")
    assert not app._is_opening_heading("## Opening assessments")
    assert not app._is_opening_heading("# Opening Assessment")
    started = time.perf_counter()
    app.split_opening_assessment("##" + " " * 50000 + "x")
    assert time.perf_counter() - started < 1.0


def test_normal_word_strips_sr_tag_removes_em_dashes_and_includes_programme_context():
    md = ("## Executive Summary\n\n### Opening Assessment\n\n**Verdict.** Next.\n\n"
          "### Operational Context\n\nCtx — here.\n\n"
          "### Strengths\n\n**Good design.** Detail.\n\n"
          "### Gaps\n\n**Missing indicator.** Detail.")
    priority = {
        "title": "Priority 1 · Fix GRM",
        "fcv_dimension": "Inclusion",
        "risk_level": "High",
        "the_gap": "Gap text — detail.",
        "why_it_matters": "Risk matters. Tagged [S+R] because it avoids harm (S) and builds trust (R).",
        "implementation_note": "Note here. Tagged [S] because it prevents exclusion.",
        "actions": [{
            "document_element": "Annex — Grievance Redress Mechanism",
            "guidance": "Update Annex — Grievance Redress Mechanism.",
            "suggested_language": "Add mechanism — now.",
        }],
    }
    ctx = {
        "cpf_basis": "Honduras - Country Partnership Framework FY23-FY27 (2022-12-12)",
        "freshness_note": "Active strategy — verify.",
        "sources": [
            {"kind": "cpf", "title": "Honduras CPF", "url": "https://documents.worldbank.org/curated/en/1/test", "date": "2022-12-12"},
            {"kind": "cpf_summary", "title": "496D706C656D656E746174696F6E205265706F7274", "url": "https://documents.worldbank.org/curated/en/2/test", "date": "2024-01-01"},
        ],
    }
    resp = app.app.test_client().post("/api/download-report", json={
        "summary": md,
        "priorities": [priority],
        "metadata": {
            "project_file_names": ["PAD.pdf"],
            "document_type": "PAD",
            "finalized_pad": True,
            "finalized_pad_approval_date": "June 2023",
        },
        "country_programme_context": ctx,
        "sensitivity_summary": "Sens.",
        "responsiveness_summary": "Resp.",
    })
    assert resp.status_code == 200
    doc = Document(BytesIO(resp.data))
    txt = _docx_text(doc)
    assert "\u2014" not in txt
    assert "Tagged [S+R]" not in txt and "Tagged [S]" not in txt
    assert "Retrospective screening - closed project / approved PAD" in txt
    assert txt.index("Retrospective screening") < txt.index("Overall Assessment")
    assert "Implementation note Implementation note" not in txt
    assert "potential gaps" in txt.casefold()
    assert "CPF_SUMMARY" not in txt and "496D706C656D" not in txt
    assert "Implementation Report" in txt
    assert "Country strategy basis: Honduras - Country Partnership Framework FY23-FY27 (2022-12-12)." in txt
    assert "Honduras CPF" in txt
