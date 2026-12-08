"""Opening assessment display. Climate route: the snapshot box at the top (2026-11-27). Normal route
(2026-12-04 restructure): no box; the two-paragraph Opening Assessment opens 01 Overall Assessment and the
Executive summary tab carries the two-paragraph summary from concise_readout."""
from io import BytesIO
from pathlib import Path

from docx import Document

import app
from tests.test_fcv_priority_advisory_exports import _docx_text
from tests.test_fcv_readout import normal

VERDICT = "The project is FCV-aware but needs sharper adaptation."


SUMMARY = {"summary": ["The corridor sees organised crime. The design pairs safeguards with labour plans.",
                       "Those plans do not yet cover new sites. Works there could raise harassment risks."],
           "before_review": {"for_review": "Commit in the ESCP to site plans.", "after_approval": "The manual can follow."},
           "review_close": ["One aim. Not all by this review.", "Questions. Commitments (Priority 1).", "Follow-up. Supervision."],
           "priorities_transition": "Each action edits an existing instrument."}


def test_browser_normal_route_has_no_snapshot_box_and_opens_with_the_overall_assessment():
    # 2026-12-04 restructure: the Opening Assessment opens 01 Overall Assessment; no box, no S/R tiles.
    html = normal({})
    assert "fr-sc-overview" not in html and "fr-sc-tile-summary" not in html and "fr-scorecard" not in html
    exec_sec = html[html.index('fr-h1-txt">Overall Assessment<'):html.index("fr-risk")]
    assert VERDICT in exec_sec and html.count(VERDICT) == 1
    assert "Sensitivity is Adequate." in html[html.index("fr-ratings-sec"):]


def test_browser_exec_summary_view_shows_two_paragraphs_priorities_and_the_close():
    html = normal({"conciseReadout": SUMMARY, "ddChecklist": {"next_review_label": "Decision Review",
                                                              "after_review_label": "After approval"}})
    assert 'class="fr-view-tabs"' in html and 'data-fr-tab="summary" aria-selected="true"' in html
    summary = html[html.index('data-fr-view="summary"'):html.index('data-fr-view="detail"')]
    assert ('<p class="fr-sc-ov-text" dir="auto">The corridor sees organised crime. <span class="fr-sc-ov-rest">'
            'The design pairs safeguards with labour plans.</span></p>') in summary
    assert summary.count('class="fr-sc-ov-text"') == 2 and '<div class="fr-sc-label">Summary</div>' in summary
    assert '<ol class="fr-sum-pri">' in summary and "fr-sc-count-link" not in summary and "fr-sc-lead" not in summary
    assert "<strong>For the Decision Review:</strong> Commit in the ESCP to site plans." in summary
    assert "<strong>After approval:</strong> The manual can follow." in summary
    detail = html[html.index('data-fr-view="detail"'):]
    assert detail.startswith('data-fr-view="detail" role="tabpanel" hidden>')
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
    assert app.split_opening_assessment("No headings.") == ("", "No headings.")


def test_word_normal_route_has_no_snapshot_box_and_keeps_the_opening_in_01():
    md = "## Executive Summary\n\n### Opening Assessment\n\n**" + VERDICT + "**\n\n### Operational Context\n\nCrime."
    priority = {"title": "Priority 1 · Act", "risk_level": "High", "the_gap": "Gap.", "why_it_matters": "Why.",
                "actions": []}
    resp = app.app.test_client().post("/api/download-report", json={
        "summary": md, "priorities": [priority], "metadata": {},
        "sensitivity_summary": "Sensitivity judgment.", "responsiveness_summary": "Responsiveness judgment."})
    assert resp.status_code == 200
    doc = Document(BytesIO(resp.data))
    assert not any(t.rows[0].cells[0].text.startswith("SNAPSHOT") for t in doc.tables)
    text = _docx_text(doc)
    assert text.count(VERDICT) == 1 and "OPENING ASSESSMENT" not in text.upper() and "Overall Assessment" in text
    assert "Sensitivity judgment." in text


def test_climate_route_has_no_snapshot_box_and_opens_with_overall_assessment():
    # Restructure 2026-12-04: the Climate-FCV detailed note drops the Snapshot box and S/R tiles.
    from tests.test_fcv_readout import CLIMATE_READER, climate
    html = climate(CLIMATE_READER)
    assert 'class="fr-sc-overview"' not in html and ">Snapshot<" not in html
    assert "This snapshot is a high-level AI reading" not in html
    assert "Overall Assessment" in html


def test_snapshot_rules_in_climate_prompt_and_summary_rules_in_normal_prompt():
    from fcv_snapshot_rules import NORMAL_SUMMARY_RULES, SNAPSHOT_RULES
    from sector_lenses.climate_verified_prompts import build_verified_stage_prompt
    normal_prompt = app._stage3_apply_section_specs(app.DEFAULT_PROMPTS["3"]) + app._stage3_contract_text()
    climate_prompt = build_verified_stage_prompt("reader_compiler", {})
    assert "SNAPSHOT AND OPENING RULES" in climate_prompt and "Write fresh wording for this project." in climate_prompt
    assert "overall assessment verdict, never as a plain-language project brochure" in climate_prompt
    assert "about 80 to 100 words in total" in climate_prompt
    # Normal route (2026-12-04 restructure): two-paragraph Overall Assessment, no snapshot or segue.
    assert "SNAPSHOT AND OPENING RULES" not in normal_prompt and "bold segue sentence" not in normal_prompt
    assert "OVERALL ASSESSMENT AND SUMMARY RULES" in normal_prompt
    assert "about 110-150 words, two paragraphs" in normal_prompt and "180-260 words, two paragraphs" in normal_prompt
    assert "do not restate its size, financing, dates" in normal_prompt
    assert "100-115 words each" not in climate_prompt
    assert "about 290-355 words overall" in climate_prompt and "about 320 combined summary words" in climate_prompt
    for rules in (SNAPSHOT_RULES, NORMAL_SUMMARY_RULES):
        assert "least settled" not in rules.lower()
        assert "{" not in rules and "}" not in rules
        assert "\u2014" not in rules and "\u2013" not in rules
    assert "least settled" not in climate_prompt.lower()


def test_word_and_browser_agree_when_no_opening_assessment_heading():
    md = "## Executive Summary\n\n**Verdict sentence.** Supporting lead detail.\n\n### Operational Context\n\nContext body."
    assert "fr-sc-overview" not in normal({"stage3Markdown": md})
    resp = app.app.test_client().post("/api/download-report", json={
        "summary": md, "priorities": [], "metadata": {},
        "sensitivity_summary": "Sens.", "responsiveness_summary": "Resp."})
    doc = Document(BytesIO(resp.data))
    assert not any(t.rows[0].cells[0].text.startswith("SNAPSHOT") for t in doc.tables)


def test_opening_assessment_heading_with_suffix_is_dropped_from_the_word_narrative():
    md = "## Executive Summary\n\n### Opening Assessment (snapshot)\n\nShort verdict here.\n\n### Operational Context\n\nCtx."
    assert app.split_opening_assessment(md)[0] == "Short verdict here."
    out = app.normal_word_narrative(md)
    assert out.startswith("## Overall Assessment\n\nShort verdict here.") and "Opening Assessment" not in out


def test_word_keeps_note_only_opening_in_body():
    md = "## Executive Summary\n\n### Opening Assessment\n\n[Verify before sharing: confirm dates.]\n\n### Operational Context\n\nCtx."
    resp = app.app.test_client().post("/api/download-report", json={
        "summary": md, "priorities": [], "metadata": {}, "sensitivity_summary": "S.", "responsiveness_summary": "R."})
    doc = Document(BytesIO(resp.data))
    assert not any(t.rows[0].cells[0].text.startswith("SNAPSHOT") for t in doc.tables)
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
