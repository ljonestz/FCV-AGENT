"""Unit tests for static/fcv_readout.js (Word-aligned Stage 3 readout)."""

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "static" / "fcv_readout.js"

STUBS = r"""
const esc = v => String(v ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const md = t => '<div data-md>' + esc(t) + '</div>';
const boldFirst = t => { const s = String(t || '').trim(); const m = s.match(/^([\s\S]*?[.!?])(\s[\s\S]*)?$/); return m ? '<strong>' + esc(m[1]) + '</strong>' + esc(m[2] || '') : '<strong>' + esc(s) + '</strong>'; };
const timingLabel = v => v === 'required-before-appraisal' ? 'Address before Decision Review (DM/ROC)' : (v || '');
"""


def run_js(body: str) -> str:
    script = (STUBS + f"const FR = require({json.dumps(str(MODULE))});\n"
              "const api = FR.create({esc, md, boldFirst, timingLabel});\n" + body)
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    return result.stdout


def parse(markdown: str) -> dict:
    return json.loads(run_js(f"process.stdout.write(JSON.stringify(FR.parseStage3Sections({json.dumps(markdown)})));"))


STANDARD_MD = """# FCV Support Note: Test Project

## Executive Summary

### Opening Assessment

**The project is FCV-aware but needs sharper adaptation.**

### Operational Context

**The corridor faces organised crime.** Poverty is high.

### Strengths

**Labour influx safeguards are strong.** The ESCP commits to plans.

### Gaps

**There are no conflict-sensitive indicators.** The RF lacks proxies.
"""


def test_parser_reads_standard_headings():
    s = parse(STANDARD_MD)
    assert s["found"] is True
    assert s["snapshot"] == "The project is FCV-aware but needs sharper adaptation."
    assert s["context"].startswith("**The corridor faces organised crime.**")
    assert "Labour influx" in s["strengths"]
    assert "conflict-sensitive indicators" in s["gaps"]
    assert s["other"] == []


def test_parser_falls_back_to_lead_paragraph_when_opening_assessment_missing():
    md = ("---\n**AI-Generated Output**\n\nDisclaimer.\n---\n\n# FCV Support Note\n\n"
          "## EXECUTIVE SUMMARY\n\n**The AF responds credibly but DRC access is untested.**\n\n"
          "### Operational Context\n\nContext here.\n\n%%%RISK_NARRATIVE_START%%%\n\n"
          "### FCV Risk Exposure\n\n**Risks to project:** Sites may close.\n\n"
          "### Collegial FCV Review for the Task Team\n\nExtra note.\n")
    s = parse(md)
    assert s["snapshot"] == "The AF responds credibly but DRC access is untested."
    assert s["context"] == "Context here."
    assert "Sites may close" in s["risk"]
    assert s["other"] == [{"heading": "Collegial FCV Review for the Task Team", "body": "Extra note."}]
    assert "RISK_NARRATIVE" not in json.dumps(s)
    assert "Disclaimer" not in json.dumps(s)


def test_parser_accepts_gap_heading_variants_and_skips_watch_list():
    s = parse("## Executive Summary\n\n### Potential gaps\n\nGap text.\n\n### Watch List for Supervision\n\nWatch.\n")
    assert s["gaps"] == "Gap text."
    assert "Watch." not in json.dumps(s)


def test_parser_reports_not_found_for_unstructured_text():
    s = parse("Just a paragraph with no headings.")
    assert s["found"] is False


def test_scorecard_meter_and_unknown_rating():
    html = run_js("process.stdout.write(api.scorecard(["
                  "{key:'sensitivity',label:'FCV Sensitivity',value:'Adequate',steps:6,level:4,lo:'Extremely Low',hi:'Very Well Embedded',def:'Fit?'},"
                  "{key:'responsiveness',label:'FCV Responsiveness',value:'Odd value',steps:6,level:0,lo:'a',hi:'b',def:'Drivers?'}],"
                  "{label:'Priority actions',number:3,def:'3 priority actions are identified by the FCV Screener.',pills:[{text:'2 High',cls:'fr-pill-high'}]}));")
    assert html.count('class="fr-ms fr-c') == 4
    assert html.count('class="fr-meter"') == 1
    assert "Odd value" in html and "Drivers?" in html
    assert 'class="fr-sc-count-num">3<' in html
    assert "Advisory judgments, not official WBG ratings." not in html
    assert html.index('class="fr-sc-lead"') < html.index('class="fr-scorecard"')
    assert "does not reflect" not in html and "do not reflect a formal WBG or FCV Department designation" in html
    assert 'class="fr-sc-count-def">3 priority actions are identified by the FCV Screener.<' in html


def test_priority_card_open_state_extras_and_escaping():
    html = run_js("process.stdout.write(api.priorityCard({id:'fr-priority-1',rank:1,open:true,supHtml:'Priority 1',"
                  "title:'<b>x</b>',zones:[{label:'The gap',html:'<p>g</p>'},{label:'Empty',html:''}],"
                  "drafts:[{label:'Suggested text',forText:'PAD',text:'Draft <i>'}],cycle:{label:'When to address',text:'Before Board'},"
                  "extraHtml:'<div id=\"deeper-details-0\"></div>'}) + '|' + api.priorityCard({id:'fr-priority-2',rank:2,open:false,supHtml:'',title:'t',zones:[],drafts:[]}));")
    first, second = html.split("|")
    assert '<details class="fr-pc" id="fr-priority-1" open>' in first
    assert "&lt;b&gt;x&lt;/b&gt;" in first and "Draft &lt;i&gt;" in first
    assert "Empty" not in first
    assert 'id="deeper-details-0"' in first
    assert "When to address:" in first
    assert '<details class="fr-pc" id="fr-priority-2">' in second


NORMAL_PRIORITY = {
    "title": "Priority 1 \u00b7 Embed early warning indicators",
    "risk_level": "High", "fcv_dimension": "Security", "tag": "[S]",
    "action_timing": "required-before-appraisal",
    "the_gap": "No leading indicators exist. More detail.",
    "why_it_matters": "Risks go undetected. Costs rise.",
    "actions": [{"document_element": "Results Framework", "guidance": "Add a GRM indicator.",
                 "suggested_language": "Indicator: GRM resolution rate."}],
    "implementation_note": "Before mobilisation.",
}


def normal(extra: dict) -> str:
    data = {"stage3Markdown": STANDARD_MD, "fcvRating": "Adequate", "fcvResponsivenessRating": "Low",
            "sensitivitySummary": "Sensitivity is Adequate. Detail.", "responsivenessSummary": "Responsiveness is Low.",
            "riskExposure": {"risks_to": "Crime threatens delivery.", "risks_from": "Influx raises SEA risk."},
            "priorities": [NORMAL_PRIORITY, dict(NORMAL_PRIORITY, title="Priority 2 \u00b7 Second", risk_level="Medium", tag="[S+R]")],
            "watchHtml": "<p>Watch item</p>", "noticesHtml": "<div id='n'></div>", "tailHtml": "<div id='tail'></div>"}
    data.update(extra)
    return run_js(f"process.stdout.write(api.renderNormal(Object.assign({json.dumps(data)}, "
                  "{priorityExtras:(p,i)=>'<div class=\"extra-'+i+'\"></div>'})));")


def test_normal_readout_section_order_and_content():
    html = normal({})
    # 2026-12-04 restructure: 01 Overall Assessment opens with the Opening Assessment; no snapshot box.
    order = ["id='n'", 'fr-h1-txt">Overall Assessment<', "The project is FCV-aware", 'fr-h1-txt">FCV Risk Exposure<',
             'fr-h1-txt">FCV Sensitivity and Responsiveness<', 'fr-h1-txt">Priority Actions for the Task Team<',
             'class="fr-pri-table"', 'id="fr-priority-1"', 'fr-h1-txt">Watch List for Supervision<', "id='tail'",
             'class="fr-note fr-basis"', "<span>Guidance and sources</span>"]
    positions = [html.index(marker) for marker in order]
    assert positions == sorted(positions)
    assert ">01<" in html and ">05<" in html and ">06<" not in html
    for gone in ("Relevant WBG Guidance", "Limitations", "Strategic Priorities", "fr-scorecard", "Smaller Points",
                 "priority actions have been identified"):
        assert gone not in html
    assert "fr-ptable" not in html
    # Timing is the same on every card, so it is not shown; the legacy S/R focus label stays hidden.
    assert "Address before Decision Review (DM/ROC)" not in html and "Required" not in html
    assert "Sensitivity + Responsiveness" not in html[html.index('id="fr-priority-1"'):]
    assert 'id="fr-priority-1" data-fr-src-index="0" open>' in html and 'id="fr-priority-2" data-fr-src-index="1">' in html
    assert 'class="extra-0"' in html and 'class="extra-1"' in html
    assert "Priority 1 \u00b7 Embed" not in html
    assert ">High priority</span>" in html and ">Medium priority</span>" in html
    assert ">Suggested actions<" in html and "Essential actions" not in html

def test_normal_readout_omits_missing_sections_and_renumbers():
    html = normal({"riskExposure": None, "watchHtml": "", "priorities": []})
    assert "FCV Risk Exposure" not in html and "Watch List" not in html and "Strategic Priorities" not in html
    assert ">02</span><h2 class=\"fr-h1-txt\">FCV Sensitivity" in html
    assert "fr-pri-table" not in html and "Priority Actions for the Task Team" not in html

def test_normal_readout_falls_back_to_full_markdown():
    html = normal({"stage3Markdown": "Plain text only, no headings."})
    assert "data-md" in html and "Plain text only" in html
    assert "Assessment snapshot" not in html


def test_normal_readout_escapes_model_text():
    html = normal({"priorities": [dict(NORMAL_PRIORITY, the_gap="<script>alert(1)</script>")]})
    assert "<script>" not in html


CLIMATE_READER = {
    "summary_overview": ["Snapshot sentence from overview.", "Second overview paragraph."],
    "summary_overview_status": "generated",
    "executive_readout": "Exec first sentence. Exec second sentence. Exec third.",
    "judgments": [
        {"dimension": "relevance", "value": "high", "rationale": "Floods intensify."},
        {"dimension": "sensitivity", "value": "moderate", "rationale": "Main hazards addressed."},
        {"dimension": "responsiveness", "value": "not_expected", "rationale": "Scope limited."},
        {"dimension": "operationalization", "value": "early", "rationale": "Criteria agreed."},
    ],
    "existing_responses": [{"description": f"Response {i}. Detail."} for i in range(6)],
    "summary_gaps": [{"text": "Gap one. Detail."}, {"text": "Gap two."}],
    "assessment_themes": [{"title": "Climate risks, design and delivery", "paragraphs": ["Theme para."], "priority_ranks": [1]}],
    "priorities": [
        {"rank": 2, "title": "Second", "confidence": "low", "narrative": "Why two.\n\nAct two.", "responsible_function": "Team"},
        {"rank": 1, "title": "First", "confidence": "medium", "narrative": "Why one.\n\nAct one.",
         "current_document_drafting": {"target_document": "PID", "target_section": "concept", "text": "Draft one."},
         "project_cycle": {"primary_label": "In the PID", "primary_text": "State the basis."}},
    ],
    "priority_summary": {"statement": "Two priorities follow."},
    "review_readiness_flags": [{"flag": "List unsettled", "why_it_matters": "Screening needs it.", "suggested_verification": "Confirm list."}],
    "minor_climate_points": [{"point": "Warnings reach", "why": "Last mile.", "how_to_check": "Review chain."}],
    "guidance_items": [{"title": "Good", "url": "https://example.org/a"}, {"title": "Bad", "url": "javascript:alert(1)"}],
    "evidence_trail": {"limitations": "Concept stage only."},
    "advisory_notice": "Supports judgment.",
}


def plain(html: str) -> str:
    """Visible text of a rendered fragment (tags dropped)."""
    return re.sub(r"<[^>]+>", "", html)


# Checklist-call payload for the Executive summary tab (Climate-FCV route, editorial rules 2026-12-04).
CLIMATE_DD = {"next_review_label": "Decision Review", "dd_checklist": [], "climate_readout": {
    "summary": ["Setting names one fact. The design gets siting right.", "Siting leaves access open."],
    "priorities": [{"rank": 1, "title": "First short title", "summary": "First gap. Add rules.", "where": "PID, concept"},
                   {"rank": 2, "title": "Second short title", "summary": "Second gap. Name owners.", "where": ""}],
    "before_review": {"for_review": "write the rules in.", "after_approval": "owners can follow."},
    "review_close": ["One aim links the priorities.", "The review should answer two questions.", "The rest can follow."]}}


def climate(reader: dict, opts: dict | None = None) -> str:
    return run_js(f"process.stdout.write(api.renderClimate({json.dumps(reader)}, {json.dumps(opts or {'draftingAllowed': True, 'noticesHtml': '<div id=cn></div>'})}));")


def test_climate_readout_structure():
    html = climate(CLIMATE_READER)
    order = ["id=cn", 'fr-h1-txt">Overall Assessment<', 'class="fr-sc-overview"', "Snapshot sentence from overview.", "Strengths",
             'fr-h1-txt">Assessment Findings<', 'fr-h1-txt">Climate and FCV Sensitivity and Responsiveness<',
             'fr-h1-txt">Ranked Operational Priorities<', 'id="fr-priority-1"', 'class="fr-note fr-basis"', "Guidance and sources"]
    positions = [html.index(marker) for marker in order]
    assert positions == sorted(positions)
    assert 'fr-sc-summary' not in html and "data-fr-tab" not in html
    for gone in ("Smaller Points", "Relevant WBG Guidance", "fr-limits-sec", "Limitations"):
        assert gone not in html, gone
    assert html.count('class="fr-ms fr-c') == 0
    assert "Not required for every project." in html
    assert html.count("Response ") == 4
    assert html.index('id="fr-priority-1"') < html.index('id="fr-priority-2"')
    assert "Draft one." in html
    assert "Operational readiness (Early):" in html and "Climate relevance (High):" in html
    assert 'href="https://example.org/a"' in html and "javascript:" not in html
    assert "Concept stage only." in html and "Supports judgment." not in html
    assert "Suggested lead: Team." in html and "Lead: Team" not in html and "fr-ptable" not in html


def test_climate_snapshot_uses_executive_readout_when_overview_is_fallback():
    reader = dict(CLIMATE_READER, summary_overview_status="fallback",
                  summary_overview=["The automated Summary could not be independently verified."])
    reader.pop("reader_contract", None)
    html = climate(reader)
    # Legacy readers (no final-reader contract) open 01 Overall Assessment with the executive readout.
    assert "Exec first sentence. Exec second sentence." in plain(html)
    assert "could not be independently verified" not in html


def test_climate_zero_priorities_and_withheld_drafting():
    reader = dict(CLIMATE_READER, priorities=[], recommendation_message="Recommendations were withheld.")
    html = climate(reader, {"draftingAllowed": False})
    assert "Recommendations were withheld." in html
    assert "fr-sc-count" not in html and "fr-pc" not in html and "fr-pri-table" not in html
    html = climate(CLIMATE_READER, {"draftingAllowed": False})
    assert "Draft one." not in html


def test_parser_prefers_executive_summary_block_for_snapshot():
    s = parse("# FCV Support Note\n\n## FCV Support Note: Road Project\n\n**Project:** P123 | **Stage:** PID\n\n"
              "## EXECUTIVE SUMMARY\n\n**Real verdict sentence.**\n\n### Strengths\n\nS.")
    assert s["snapshot"] == "Real verdict sentence."
    assert {"heading": "FCV Support Note: Road Project", "body": "**Project:** P123 | **Stage:** PID"} in s["other"]


def test_parser_strips_horizontal_rules():
    s = parse("## Executive Summary\n\n### Opening Assessment\n\nSnap.\n\n---\n\n### Strengths\n\nS.")
    assert s["snapshot"] == "Snap."
    assert "---" not in json.dumps(s)


def test_parser_strips_disclaimer_at_end_of_input():
    s = parse("---\n**AI-Generated Output**\n---")
    assert "AI-Generated" not in json.dumps(s)


def test_parser_skips_watch_list_subheadings():
    s = parse("## Executive Summary\n\n### Strengths\n\nS.\n\n### Watch List for Supervision\n\nW.\n\n#### Sub watch\n\nLeak.\n\n### Gaps\n\nG.")
    assert "Leak" not in json.dumps(s) and "Sub watch" not in json.dumps(s)
    assert s["gaps"] == "G."


def test_climate_priority_ids_unique_and_dangling_links_dropped():
    reader = dict(CLIMATE_READER, priorities=[
        {"rank": 1, "title": "A", "confidence": "high", "narrative": "W.\n\nA."},
        {"rank": 1, "title": "B", "confidence": "high", "narrative": "W.\n\nA."}],
        assessment_themes=[{"title": "T", "paragraphs": ["p."], "priority_ranks": [7, 1]}])
    html = climate(reader)
    assert html.count('id="fr-priority-1"') == 1 and html.count('id="fr-priority-2"') == 1
    assert "fr-priority-7" not in html and ">7<" not in html
    # Links read "Related priorities: 1" (numbers only).
    assert "Related priorities: <a" in html and ">1</a>" in html and "Priority 1</a>" not in html


def test_climate_missing_confidence_shows_no_pill():
    reader = dict(CLIMATE_READER, priorities=[{"rank": 1, "title": "A", "narrative": "W.\n\nA."}])
    html = climate(reader)
    assert "Unclear" not in html


def test_climate_final_reader_contract_never_uses_executive_readout():
    reader = dict(CLIMATE_READER, reader_contract="final-reader-v1", summary_overview_status="fallback",
                  summary_overview=["The automated Summary could not be independently verified."])
    html = climate(reader)
    # The withheld overview is replaced by a note in the basis line, never by another text.
    basis = html[html.index('class="fr-note fr-basis"'):]
    assert "No overall assessment is shown for this run because it could not be checked against the project documents" in basis
    assert "could not be independently verified" not in html
    assert "Exec first sentence" not in html
    assert "Assessment snapshot" not in html


def test_climate_card_practical_considerations_dedup():
    reader = dict(CLIMATE_READER, priorities=[{
        "rank": 1, "title": "A", "narrative": "Why. Reason.\n\nDo this.", "limitation": "Do this.",
        "caution": "Beware <x>.", "enhanced_action": "Extra.", "enhanced_activation": "When ready."}])
    html = climate(reader)
    # One "Implementation note" line replaces the collapsed practical / optional-work disclosure.
    note = html[html.index("Implementation note:"):]
    note = note[:note.index("</p>")]
    assert "Beware &lt;x&gt;." in note and "Extra. When ready." in note
    assert html.count("Do this.") == 1
    for gone in ("Implementation notes and optional follow-up", "Practical considerations", "Optional further work"):
        assert gone not in html, gone


ADVISORY = "The following priorities are suggestions <to> strengthen the project's design."


def test_normal_advisory_sits_at_the_top_of_the_detailed_note_and_is_escaped():
    # 2026-12-04: the advisory sentence joins the caution area, before 01, not a box inside 04.
    html = normal({"advisoryText": ADVISORY})
    assert html.index('<p class="fr-advisory">The following priorities are suggestions &lt;to&gt; strengthen') < html.index('fr-h1-txt">Overall Assessment<')
    assert "<to>" not in html
    assert "fr-advisory" not in normal({"advisoryText": ADVISORY, "priorities": []})

def test_normal_advisory_is_optional_and_absent_without_priorities():
    assert "fr-advisory" not in normal({})
    assert "fr-advisory" not in normal({"advisoryText": ADVISORY, "priorities": []})


def test_normal_and_climate_drafting_labels_use_suggested_text():
    html = normal({})
    assert '<div class="fr-draft-lbl">Suggested Text</div>' in html
    reader = dict(CLIMATE_READER)
    reader["priorities"] = [dict(CLIMATE_READER["priorities"][1], operational_instrument_drafting={
        "target_document": "POM", "target_section": "Annex", "text": "Operational draft."})]
    chtml = climate(reader)
    assert '<div class="fr-draft-lbl">Suggested Text</div>' in chtml
    assert '<div class="fr-draft-lbl">Suggested Text for an operational instrument</div>' in chtml
    assert "Suggested drafting" not in chtml
    cautious = climate(dict(CLIMATE_READER, priorities=[dict(
        CLIMATE_READER["priorities"][1], caution="A separate practical caution.")]))
    assert "Implementation note:" in cautious and "A separate practical caution." in cautious
    assert "Practical considerations" not in cautious


def test_climate_advisory_follows_priority_statement_and_is_optional():
    html = climate(CLIMATE_READER, {"draftingAllowed": True, "advisoryText": ADVISORY})
    # 2026-12-04: the advisory sentence moved to the top of the detailed note, before 01, and is no longer
    # part of the priorities section. It still needs priorities and an advisory text.
    assert '<p class="fr-advisory">' in html and "&lt;to&gt;" in html
    assert html.index('<p class="fr-advisory">') < html.index('fr-h1-txt">Overall Assessment<')
    section = html[html.index('fr-h1-txt">Ranked Operational Priorities<'):html.index('class="fr-cards"')]
    assert "Two priorities follow." in section and "fr-advisory" not in section
    no_statement = climate(dict(CLIMATE_READER, priority_summary={}), {"draftingAllowed": True, "advisoryText": ADVISORY})
    assert '<p class="fr-advisory">' in no_statement
    assert "fr-advisory" not in climate(CLIMATE_READER)
    assert "fr-advisory" not in climate(dict(CLIMATE_READER, priorities=[]), {"draftingAllowed": True, "advisoryText": ADVISORY})


def test_climate_readout_omits_reader_review_notice():
    html = climate(dict(CLIMATE_READER, reader_review_notice="Verification notes identify unresolved claims."))
    assert "Verification notes identify unresolved claims." not in html


def test_climate_has_no_limitations_section():
    # 2026-12-04: the Limitations section is replaced by the grey basis line, which carries the same lines.
    html = climate(CLIMATE_READER)
    assert "fr-limits-sec" not in html and 'class="fr-limits"' not in html and "Limitations of this screening" not in html
    assert html.count('class="fr-note fr-basis"') == 1 and "Concept stage only." in html[html.index('class="fr-note fr-basis"'):]


def test_lead_rest_renders_after_snapshot_before_context():
    md_text = ("## Executive Summary\n\n**Verdict sentence.** Supporting lead detail.\n\n"
               "### Operational Context\n\nContext body.\n\n### Gaps\n\nGap body.")
    html = normal({"stage3Markdown": md_text})
    assert "fr-sc-overview" in html and "Assessment snapshot" not in html
    assert html.index("Verdict sentence.") < html.index("Supporting lead detail.") < html.index("Context body.")
    assert html.index("Supporting lead detail.") < html.index("Gap body.")

def test_dimension_definitions_identical_on_tile_and_row():
    html = normal({})
    for d in ["Does the design fit its FCV context and avoid harm?",
              "Does the project actively address FCV drivers?"]:
        assert html.count(d) == 1, d
    chtml = climate(CLIMATE_READER)
    for d in ["Does the design manage climate-FCV risks and avoid harm?",
              "Could the design generate wider peace and social dividends?"]:
        assert chtml.count(d) == 1, d
    # Section 03 eyebrows (the Sensitivity and Responsiveness tiles are gone on the climate route).
    assert ">Climate and FCV Sensitivity<" in chtml and "Climate and FCV Responsiveness" in chtml
    fallback = climate(dict(CLIMATE_READER, reader_contract="final-reader-v1", summary_overview_status="fallback"))
    assert ">Climate and FCV Sensitivity<" in fallback and "fr-sc-tile" not in fallback


def test_ratings_section_has_no_advisory_note_and_ops_note_is_labelled():
    assert "Advisory judgments" not in normal({})
    chtml = climate(CLIMATE_READER)
    assert "Advisory judgments" not in chtml
    assert chtml.index("Supporting dimensions: climate relevance and operational readiness") < chtml.index("Climate relevance (High):")


def test_closing_line_is_last_element_on_both_routes():
    # Climate route (2026-12-04): the closing line is gone; the basis line carries the standard wording and the
    # contact line, followed only by the Guidance and sources disclosure.
    chtml = climate(CLIMATE_READER)
    assert "fr-closing" not in chtml and chtml.endswith("</details></section></article>")
    cbasis = chtml[chtml.index('class="fr-note fr-basis"'):]
    assert ("this note is not a compliance, eligibility, adequacy or clearance decision. Where the note says something "
            "is missing, it means it was not found in the documents supplied. For inquiries about the FCV Project "
            "Screener, contact Lindsey Jones, Senior Climate Change Specialist, WBG FCV Department.</p>") in cbasis
    already = climate(dict(CLIMATE_READER, advisory_notice="This note does not constitute a clearance."))
    assert "It is not a compliance" not in already and "does not constitute a clearance" not in already
    assert "contact Lindsey Jones, Senior Climate Change Specialist, WBG FCV Department." in already
    # Normal route (2026-12-04): the grey basis line carries the standard wording and the contact line,
    # followed only by the Guidance and sources disclosure.
    html = normal({})
    basis = html[html.index('class="fr-note fr-basis"'):]
    assert ("this note is not a compliance, eligibility, adequacy or clearance decision. Where the note says something "
            "is missing, it means it was not found in the documents supplied. For inquiries about the FCV Project "
            "Screener, contact Lindsey Jones, Senior Climate Change Specialist, WBG FCV Department.</p>") in basis
    assert "fr-closing" not in html and html.endswith("</details></section></article>")

def test_climate_fallback_overview_moves_to_limitations():
    reader = dict(CLIMATE_READER, reader_contract="final-reader-v1", summary_overview_status="fallback",
                  summary_overview=["A short summary is not shown for this run.", "Use the priorities."])
    html = climate(reader)
    overview = html[html.index('fr-h1-txt">Overall Assessment<'):html.index('fr-h1-txt">Assessment Findings<')]
    assert "A short summary" not in overview and "Assessment snapshot" not in overview
    assert "Strengths" in overview and "Potential gaps" in overview
    # The note about the withheld overview moves to the grey basis line, ahead of the evidence limits.
    basis = html[html.index('class="fr-note fr-basis"'):]
    note = "No overall assessment is shown for this run because it could not be checked against the project documents"
    assert basis.index(note) < basis.index("Concept stage only.")
    assert html.count(note) == 1 and "A short summary" not in html


def test_confidence_pill_title_and_climate_target_casing():
    reader = dict(CLIMATE_READER, priorities=[dict(CLIMATE_READER["priorities"][1], responsible_function="Task team.",
        current_document_drafting={"target_document": "pad", "target_section": "project description", "text": "Draft."})])
    html = climate(reader)
    assert 'title="How well the documents support this priority"' in html
    # Target in reader casing joined with a comma; the lead sits once in the implementation note.
    assert "PAD, Project Description" in html and "PAD - Project Description" not in html
    assert html.count("Suggested lead: Task team.") == 1 and "Task team.." not in html


def test_priority_card_header_two_rows_with_title_and_chevron():
    html = normal({})
    card = html[html.index('id="fr-priority-1"'):html.index('id="fr-priority-2"')]
    summary = card[card.index("<summary"):card.index("</summary>")]
    assert '<span class="fr-pc-meta"><span class="fr-meta-seg"><span class="fr-pill fr-pill-high">High priority</span></span>' in summary
    assert "Sensitivity" not in summary  # legacy S/R label hidden (2026-11-27)
    assert '<span dir="auto" class="fr-pc-title-txt">Embed early warning indicators</span>' in summary
    assert "<h3" not in summary
    assert "Priority 1" not in summary and "<svg" in summary
    assert summary.index("fr-pc-meta") < summary.index("fr-pc-title-txt")


def test_draft_copy_button_has_no_model_text_in_handler():
    html = normal({"priorities": [dict(NORMAL_PRIORITY, actions=[{"document_element": "RF", "guidance": "g",
                                                                  "suggested_language": "Quote ' and \" text"}])]})
    start = html.index('<button type="button" class="fr-copy"')
    button = html[start:html.index("</button>", start)]
    assert "data-copy-skip" in button and "Quote" not in button
    assert "querySelector('.fr-draft-text').innerText" in button
    assert '<p dir="auto" class="fr-draft-text">Quote' in html


def test_expand_all_control_only_with_several_cards():
    html = normal({})
    assert html.index('class="fr-expand"') < html.index('class="fr-cards"')
    assert ">Expand all</button>" in html and "details.fr-pc" in html
    single = normal({"priorities": [NORMAL_PRIORITY]})
    assert "fr-expand" not in single


def test_jump_nav_links_every_numbered_section():
    html = normal({})
    nav = html[html.index('<nav class="fr-toc"'):html.index("</nav>")]
    assert html.index('<nav class="fr-toc"') < html.index('fr-h1-txt">Overall Assessment<')
    for i, title in enumerate(["Overall Assessment", "FCV Risk Exposure", "FCV Sensitivity and Responsiveness",
                               "Priority Actions for the Task Team", "Watch List for Supervision"], start=1):
        assert f'<a href="#fr-s{i:02d}">{title}</a>' in nav
        assert f'<header class="fr-h1" id="fr-s{i:02d}">' in html
    assert "data-copy-skip" in nav

def test_prose_and_titles_carry_dir_auto_and_copy_skip_markers():
    html = climate(CLIMATE_READER)
    assert '<p dir="auto" class="fr-p">' in html and '<p class="fr-p">' not in html
    assert 'fr-sc-scale' not in html and 'data-copy-skip>' in html
    assert 'class="fr-pill fr-pill-conf fr-pill-conf-medium"' in html


STAGE2_MD = """## Do No Harm

Text.

## Supplementary FCV Dimensions
- **SORT adequacy:** Ratings look low. [S]
- **Gender and GBV**: Reporting channels are missing. [S+R]
- Not a bold bullet.
- **Empty label:**

### Nested note
- **Nested:** still inside.

## Synthesis

- **FCV Sensitivity:** Not a supplementary point.
"""


def test_supplementary_points_accept_short_heading_and_period_labels():
    # 2026-11-08 Guinea paid run: the other Stage 2 prompt variant writes "## Supplementary Dimensions"
    # with "- **Label.** text" bullets.
    md = ("## Supplementary Dimensions\n\n- **Gender and GBV.** No SEA/SH risk assessment.\n"
          "- **Political economy.** Who gains from rationing is not mapped.\n\n## Synthesis\n- **X:** y")
    out = json.loads(run_js(f"process.stdout.write(JSON.stringify(FR.parseSupplementaryPoints({json.dumps(md)})));"))
    assert out == [{"title": "Gender and GBV", "why": "No SEA/SH risk assessment."},
                   {"title": "Political economy", "why": "Who gains from rationing is not mapped."}]


def test_supplementary_points_parse_labels_and_strip_tags():
    out = json.loads(run_js(f"process.stdout.write(JSON.stringify(FR.parseSupplementaryPoints({json.dumps(STAGE2_MD)})));"))
    assert out == [{"title": "SORT adequacy", "why": "Ratings look low."},
                   {"title": "Gender and GBV", "why": "Reporting channels are missing."},
                   {"title": "Empty label", "why": ""},
                   {"title": "Nested", "why": "still inside."}]
    assert json.loads(run_js("process.stdout.write(JSON.stringify(FR.parseSupplementaryPoints('## Synthesis\\n- **A:** b')));")) == []


def test_normal_route_no_longer_shows_smaller_points():
    # 2026-12-04 restructure: the smaller-checks block is removed from the normal readout.
    html = normal({"smallerPoints": [{"title": "SORT adequacy", "why": "Ratings look low."}]})
    assert "Smaller Points" not in html and "SORT adequacy" not in html

def test_normal_basis_line_carries_provenance_run_notices_and_contact():
    html = normal({"fileNames": ["PAD v3.docx", "RRA.docx"], "researchBrief": "x\nResearch run timestamp: 2026-11-07T08:20:40+00:00 (retrieval time).",
                   "partial": True})
    basis = html[html.index('class="fr-note fr-basis"'):]
    basis = basis[:basis.index("</p>")]
    assert "Documents uploaded for this run: PAD v3, RRA." in basis and "draws only on" not in basis
    assert "Background research was retrieved on 7 November 2026; events after that date are not reflected." in basis
    assert "This run is partial; some sections may be missing." in basis
    assert "not an official WBG classification" in basis and "not found in the documents supplied" in basis
    bare = normal({})
    basis = bare[bare.index('class="fr-note fr-basis"'):]
    basis = basis[:basis.index("</p>")]
    assert "uploaded for this run" not in basis and "retrieved on" not in basis and "partial" not in basis
    assert "\u2014" not in html

def test_guidance_and_sources_are_one_collapsed_disclosure_on_the_climate_route():
    # 2026-12-04: the Limitations disclosure is gone (limits sit in the basis line); the only disclosure at the
    # end of the note is the collapsed "Guidance and sources", which stays closed by default.
    chev = '<span class="fr-disc-chev" aria-hidden="true"><svg'
    html = climate(CLIMATE_READER)
    sec = html[html.index('<section class="fr-section fr-guidance">'):]
    sec = sec[:sec.index("</section>")]
    assert '<details class="fr-disc"><summary class="fr-disc-sum"><span>Guidance and sources</span>' + chev in sec
    assert '<details class="fr-disc" open' not in sec
    assert sec.index("</summary>") < sec.index('class="fr-guide"') < sec.index("</details>")
    assert html.index('class="fr-note fr-basis"') < html.index('<section class="fr-section fr-guidance">')
    assert "fr-limits-sec" not in html and "fr-limits-sec" not in normal({})

def test_normal_research_briefing_sits_in_guidance_and_sources():
    html = normal({"researchHtml": "<p>Brief body</p>"})
    sec = html[html.index('<section class="fr-section fr-guidance">'):]
    assert html.index('class="fr-note fr-basis"') < html.index("<span>Guidance and sources</span>")
    assert sec.index('class="fr-guide"') < sec.index("Brief body")
    assert "Brief body" not in normal({}) and "fr-research-body" not in normal({})

def test_normal_priorities_display_high_medium_low_stably():
    pri = [dict(NORMAL_PRIORITY, title="Low one", risk_level="Low"), dict(NORMAL_PRIORITY, title="Med one", risk_level="Medium"),
           dict(NORMAL_PRIORITY, title="High one", risk_level="High"), dict(NORMAL_PRIORITY, title="Med two", risk_level="medium"),
           dict(NORMAL_PRIORITY, title="High two", risk_level="High")]
    html = normal({"priorities": pri})
    titles = ["High one", "High two", "Med one", "Med two", "Low one"]
    positions = [html.index(f'class="fr-pc-title-txt">{t}<') for t in titles]
    assert positions == sorted(positions)
    card1 = html[html.index('id="fr-priority-1"'):html.index('id="fr-priority-2"')]
    assert ">High one<" in card1 and 'data-fr-src-index="2"' in card1 and '<span class="fr-pc-rank">1</span>' in card1
    card5 = html[html.index('id="fr-priority-5"'):]
    assert ">Low one<" in card5 and 'data-fr-src-index="0"' in card5
    assert 'id="fr-priority-1" data-fr-src-index="2" open>' in html
    # Extras keep the stored index (Go Deeper and warnings look up stageThreePriorities[idx]).
    assert card1.index('class="extra-2"') > 0 and 'class="extra-0"' in card5
    order = json.loads(run_js("process.stdout.write(JSON.stringify(FR.orderByLevel([{risk_level:'Low'},{risk_level:''},{risk_level:'High'}]).map(x=>x.index)));"))
    assert order == [2, 0, 1]


def test_normal_cycle_label_reads_implementation_note():
    html = normal({})
    assert "<strong>Implementation note:</strong> Before mobilisation." in html
    html = normal({"priorities": [dict(NORMAL_PRIORITY, implementation_note="", project_cycle={"primary_label": "Before Board", "primary_text": "Agree it."})]})
    assert "<strong>Before Board:</strong> Agree it." in html and "Implementation note" not in html


def test_tag_justification_sentences_are_stripped_from_card_prose():
    pri = dict(NORMAL_PRIORITY, the_gap="No indicators exist. Tagged [S] because it avoids harm. More detail.",
               why_it_matters="Risks go undetected. Tagged [S+R] since both apply.",
               actions=[{"document_element": "RF", "guidance": "Add one. Tagged [R] as it adapts.", "suggested_language": "Indicator."}])
    html = normal({"priorities": [pri]})
    assert "Tagged [" not in html
    assert "No indicators exist." in html and "More detail." in html and "Add one." in html
    reader = dict(CLIMATE_READER, priorities=[dict(CLIMATE_READER["priorities"][1], narrative="Why one. Tagged [S] for harm.\n\nAct one.")])
    assert "Tagged [" not in climate(reader)


def test_no_meter_caption_and_climate_confidence_pills():
    html = normal({})
    assert 'fr-sc-of' not in html
    # The priority-count tile now lives in the Executive summary tab (present when the checklist call wrote it).
    chtml = climate(CLIMATE_READER, {"draftingAllowed": True, "ddChecklist": CLIMATE_DD})
    assert 'fr-sc-of' not in chtml
    count = chtml[chtml.index('class="fr-sc-count'):chtml.index("</section>", chtml.index('class="fr-sc-count'))]
    assert ">1 medium confidence<" in count and ">1 low confidence<" in count and "Confidence:" not in count
    assert count.index(">1 medium confidence<") < count.index(">1 low confidence<")
    assert "fr-pill-sep" not in count


def test_climate_count_tile_reads_actions_and_confidence_when_uniform():
    reader = dict(CLIMATE_READER, priorities=[dict(p, confidence="medium") for p in CLIMATE_READER["priorities"]]
                  + [dict(CLIMATE_READER["priorities"][0], rank=3, confidence="medium")])
    opts = {"draftingAllowed": True, "ddChecklist": CLIMATE_DD}  # the count tile sits in the Executive summary tab
    html = climate(reader, opts)
    count = html[html.index('class="fr-sc-count'):html.index("</section>", html.index('class="fr-sc-count'))]
    assert '<span class="fr-pill fr-pill-conf fr-pill-conf-medium">3 actions · medium confidence</span>' in count
    assert "fr-pill-sep" not in count
    one = climate(dict(CLIMATE_READER, priorities=[dict(CLIMATE_READER["priorities"][1], confidence="high")]), opts)
    assert ">1 action · high confidence<" in one
    mixed = climate(dict(CLIMATE_READER, priorities=[dict(CLIMATE_READER["priorities"][0], confidence="medium"),
                                                     dict(CLIMATE_READER["priorities"][1], confidence="high"),
                                                     dict(CLIMATE_READER["priorities"][0], rank=3, confidence="medium")]), opts)
    assert ">1 high confidence<" in mixed and ">2 medium confidence<" in mixed


def test_card_meta_segments_mark_dimension_and_drop_timing():
    html = normal({})
    card = html[html.index('id="fr-priority-1"'):html.index('id="fr-priority-2"')]
    assert '<span class="fr-meta-seg fr-meta-dim"> &middot; Security</span>' in card
    assert "fr-meta-time" not in card

def test_climate_key_gaps_render_as_prose_in_executive_summary():
    html = climate(CLIMATE_READER)
    overview = html[html.index('fr-h1-txt">Overall Assessment<'):html.index('fr-h1-txt">Assessment Findings<')]
    assert "Potential gaps" in overview and "Gap one." in overview
    assert 'id="fr-s02"><span class="fr-h1-num">02</span><h2 class="fr-h1-txt">Assessment Findings<' in html
    plain = climate(dict(CLIMATE_READER, assessment_themes=[]))
    assert "Potential gaps" in plain and "Assessment Findings" not in plain
    assert "Gap one." in plain.replace("<strong>", "").replace("</strong>", "")


def test_climate_practical_considerations_in_the_implementation_note_line():
    pri = dict(CLIMATE_READER["priorities"][1], limitation="Rules are not shown.", caution="Test with partners.")
    html = climate(dict(CLIMATE_READER, priorities=[pri]))
    # 2026-12-04: no collapsed disclosure; the caution and limitation sit in one Implementation note line.
    assert "Implementation notes and optional follow-up" not in html and "Practical considerations" not in html
    assert "<strong>Implementation note:</strong> Test with partners. Rules are not shown." in html


PINNED = ["Maximizing the Peace and Social Dividends of Climate Action", "FCV-Sensitive Climate Action Framework", "Defueling Conflict"]


def guidance_block(html: str) -> str:
    if 'fr-h1-txt">Relevant WBG Guidance<' not in html:
        # Normal route (2026-12-04): guidance sits in the closing "Guidance and sources" disclosure.
        return html[html.index('<section class="fr-section fr-guidance">'):]
    start = html.index('fr-h1-txt">Relevant WBG Guidance<')
    return html[start:html.index('fr-h1-txt">Limitations<')]


def test_pinned_climate_reports_on_climate_route_only_in_order():
    block = guidance_block(climate(CLIMATE_READER))
    positions = [block.index(f">{t}</a>") for t in PINNED]
    assert positions == sorted(positions)
    assert positions[-1] < block.index(">Good</a>")
    assert 'Guidance and sources' in block and 'Selected WBG resources for the team' not in block
    normal_block = guidance_block(normal({}))
    assert all(t not in normal_block for t in PINNED)
    assert normal_block.count('class="fr-guide"') == 7
    assert "Relevant to this project" not in normal_block
    assert normal_block.index("Strategy for Engaging in FCV Settings (2026-2030)") < normal_block.index(">Forced Displacement</a>")


def test_climate_pinned_report_from_server_is_not_duplicated_and_blurb_renders():
    item = {"title": "fcv-sensitive  climate action framework", "url": "https://example.org/f",
            "practical_value": "Server blurb for the framework.", "project_use": "Project use text."}
    other = {"title": "Other", "url": "https://example.org/o", "project_use": "Only project use."}
    block = guidance_block(climate(dict(CLIMATE_READER, guidance_items=[other, item])))
    assert block.count("limate action framework</a>") == 1 and 'href="https://example.org/f"' in block
    assert "Server blurb for the framework." in block and "Project use text." not in block
    assert "Only project use." in block
    assert block.index("Defueling Conflict") < block.index(">Other</a>")


def test_climate_guidance_matched_question_line_and_unmatched_items():
    reader = dict(CLIMATE_READER, core_questions=[
        {"question_id": "cq1", "theme": "cq1_interaction", "source": "Defueling  conflict"},
        {"question_id": "cq3-shared-benefit", "theme": "cq3_dividends", "source": "Defueling Conflict"},
        {"question_id": "cq9", "theme": "cq3_dividends", "source": "Unknown Source"}],
        assessment_themes=[{"title": "Climate risks, design and delivery", "paragraphs": ["P."], "priority_ranks": []},
                           {"title": "Access, inclusion and potential harm", "question": "Shown inclusion question?", "paragraphs": ["Q."], "priority_ranks": []}])
    block = guidance_block(climate(reader))
    item = block[block.index(">Defueling Conflict</a>"):]
    item = item[:item.index("</div>")]
    assert ('<p class="fr-guide-rel">Relevant to this project: informs the Assessment Findings on <a href="#fr-s02">climate risks, design and delivery</a>'
            ' and on <a href="#fr-s02">access, inclusion and potential harm</a>.</p>') in item
    assert block.count("Relevant to this project") == 1
    framework = block[block.index(">FCV-Sensitive Climate Action Framework</a>"):]
    assert "Relevant to this project" not in framework[:framework.index("</div>")]
    no_themes = guidance_block(climate(dict(reader, assessment_themes=[])))
    assert "Relevant to this project" not in no_themes


VERIFY_A = "[Verify before sharing: Check PF-012 (block 46ab9ca6aba6) and PF-021: the displacement statement is general. Confirm the wording.]"
VERIFY_B = ("[Verify before sharing: Check PF-020 and PF-012 and source blocks 28ef88b92d85 and 46ab9ca6aba6: drainage is expected. "
            "Confirm the link.]")


def test_verify_notes_leave_prose_and_list_once_after_the_basis_line():
    reader = dict(CLIMATE_READER, summary_overview=[f"Snapshot sentence. {VERIFY_A}", "Second overview paragraph."],
                  assessment_themes=[{"title": "Climate risks, design and delivery", "paragraphs": [f"Theme para. {VERIFY_B}", f"More. {VERIFY_A}"],
                                      "priority_ranks": [1]}])
    html = climate(reader)
    assert "Verify before sharing:" not in html and "PF-0" not in html and "46ab9ca6aba6" not in html and "28ef88b92d85" not in html
    opening = html[html.index('fr-h1-txt">Overall Assessment<'):html.index('fr-h1-txt">Assessment Findings<')]
    assert "Snapshot sentence." in plain(opening) and "Verify" not in plain(opening)
    # The notes are listed once, right after the grey basis line (the Limitations section is gone).
    limits = html[html.index('class="fr-note fr-basis"'):]
    assert ">Points to verify before sharing<" in limits
    items = limits[limits.index("<ul"):limits.index("</ul>")]
    assert items.count("<li") == 2
    assert '<li dir="auto">The displacement statement is general. Confirm the wording.</li>' in items
    assert '<li dir="auto">Drainage is expected. Confirm the link.</li>' in items
    assert "Points to verify" not in climate(CLIMATE_READER)
    # The stored reader is not modified.
    assert VERIFY_A in json.dumps(reader)


def test_verify_notes_are_scrubbed_on_the_normal_route():
    html = normal({"sensitivitySummary": f"Sensitivity is Adequate. {VERIFY_A}"})
    assert "Verify before sharing:" not in html and "PF-012" not in html
    assert "Points to verify before sharing" in html[html.index('class="fr-note fr-basis"'):]

def test_clean_verify_note_keeps_meaningful_lead_clause():
    out = json.loads(run_js("process.stdout.write(JSON.stringify([FR.cleanVerifyNote('Check the PAD annex (source block 0123456789ab): dates differ.'),"
                            "FR.cleanVerifyNote('Check PF-1: x.')]));"))
    assert out == ["Check the PAD annex: dates differ.", "X."]


def test_clean_verify_note_strips_prefixed_block_ids():
    # Seen in the 2026-11-08 Honduras paid run: "B-" prefixed block ids, plural and mid-parenthesis.
    out = json.loads(run_js(
        "process.stdout.write(JSON.stringify(["
        "FR.cleanVerifyNote('Check PAD paras 20, 22 and Annex climate text (blocks B-401385acc7e8, B-40a886547f32, B-01f9d078f642): qualify wording.'),"
        "FR.cleanVerifyNote('Check PAD para 22 (Component 2 text, block B-40a886547f32): revise actors.')]));"))
    assert out == ["Check PAD paras 20, 22 and Annex climate text: qualify wording.",
                   "Check PAD para 22 (Component 2 text): revise actors."]


def test_legacy_climate_fallback_sentences_are_replaced():
    legacy = ["The automated Summary could not be independently verified. The operational context and assessment findings provide the available analysis.",
              "Use the ranked operational priorities and points to check as the basis for review. Confirm the stated evidence limitations before relying on the brief."]
    html = climate(dict(CLIMATE_READER, reader_contract="final-reader-v1", summary_overview_status="fallback", summary_overview=legacy))
    assert "could not be independently verified" not in html and "Use the ranked operational priorities" not in html
    assert html.count("No overall assessment is shown for this run because it could not be checked against the project documents") == 1


def test_climate_drafts_follow_what_the_team_could_do():
    pri = dict(CLIMATE_READER["priorities"][1], caution="A separate caution.", enhanced_action="Extra step.")
    html = climate(dict(CLIMATE_READER, priorities=[pri]))
    card = html[html.index('id="fr-priority-1"'):]
    # Why this matters, What the team could do, the suggested text, then one Implementation note line.
    assert card.index(">What the team could do<") < card.index('class="fr-draft"') < card.index("Implementation note:")
    assert "A separate caution. Extra step." in card[card.index("Implementation note:"):]


def test_research_briefing_lists_sources_from_paid_session():
    session_path = ROOT / "output" / "20261106_readout-paid-runs" / "20261107_normal-afghanistan-hcj-pad-session.json"
    session = json.loads(session_path.read_text(encoding="utf-8")) if session_path.exists() else {}

    def find(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "researchBrief":
                    return v
                r = find(v)
                if r:
                    return r
        return None

    brief = find(session)
    if brief is None:
        brief = ("Research run timestamp: 2026-11-07T08:20:40+00:00 (retrieval time).\n\n#### Provider-cited source-backed excerpts\n"
                 "- [Report one](https://news.un.org/a) - 0 days ago\n  > Excerpt one.\n- [Report one](https://news.un.org/a) - 0 days ago\n  > Other.\n")
    out = run_js(f"process.stdout.write(api.researchBriefing({json.dumps(brief)}));")
    assert out.startswith('<p class="fr-p fr-research-intro">Public sources retrieved on 7 November 2026 to supplement the project documents. '
                          "These are in addition to the model's wider background knowledge.</p><ul class=\"fr-research-list\">")
    for bad in ["####", "](", "&gt;", "days ago", "\\", "**"]:
        assert bad not in out, bad
    hrefs = [part.split('"')[0] for part in out.split('href="')[1:]]
    assert hrefs and len(hrefs) == len(set(hrefs)) and all(h.startswith("https://") for h in hrefs)


def test_research_briefing_rejects_unsafe_urls_and_handles_unstructured_text():
    brief = ("#### Provider-cited source-backed excerpts\n- [Bad](javascript:alert(1)) - 3 days ago\n  > Evil.\n"
             "- [Good](https://example.org/x) - 1 day ago\n  >\n  > Kept **excerpt**.\n")
    out = run_js(f"process.stdout.write(api.researchBriefing({json.dumps(brief)}));")
    assert "javascript:" not in out and "Evil." not in out
    assert '<a href="https://example.org/x" target="_blank" rel="noopener noreferrer">Good</a><span class="fr-research-ex" dir="auto">Kept excerpt.</span>' in out
    assert ('<p class="fr-p fr-research-intro">Public sources retrieved to supplement the project documents. '
            "These are in addition to the model's wider background knowledge.</p>") in out
    plain_brief = "I'll search first.\n\n\\#\\# Security\n\nViolence rose.\n\n> Quote."
    plain = run_js(f"process.stdout.write(api.researchBriefing({json.dumps(plain_brief)}));")
    assert plain == '<p dir="auto" class="fr-p">Violence rose.</p><p dir="auto" class="fr-p">Quote.</p>'


def test_parenthetical_internal_ids_are_dropped_from_prose():
    out = json.loads(run_js("process.stdout.write(JSON.stringify(FR.extractVerifyNotes('Standards apply (PF-008, PF-010). Not found (RG-001). Keep (PAD, 2024).', [])));"))
    assert out == "Standards apply. Not found. Keep (PAD, 2024)."
    reader = dict(CLIMATE_READER, existing_responses=[{"description": "Airstrips were screened (PF-011)."}])
    html = climate(reader)
    assert "PF-011" not in html and "Airstrips were screened." in html


def test_withheld_climate_summary_leaves_overview_without_a_substitute():
    # User decision 2026-11-07: no summary is better than a weak one, so nothing stands in for it.
    reader = dict(CLIMATE_READER, reader_contract="final-reader-v1", summary_overview_status="fallback",
                  summary_overview=["x"])
    html = climate(reader)
    overview = html[html.index('fr-h1-txt">Overall Assessment<'):html.index('fr-h1-txt">Assessment Findings<')]
    assert "Assessment snapshot" not in overview and "No verified summary" not in overview
    assert "No overall assessment is shown for this run" in html[html.index('class="fr-note fr-basis"'):]
    # 02 has no intro sentence any more: the questions follow the heading directly.
    findings = html[html.index('fr-h1-txt">Assessment Findings<'):html.index('fr-h1-txt">Climate and FCV Sensitivity and Responsiveness<')]
    assert "cross-cutting question" not in findings and "Where relevant, each lists the priority actions" not in findings
    assert "fr-intro" not in findings and findings.count('class="fr-theme"') == html.count('class="fr-theme"') >= 1


def test_climate_overall_assessment_holds_first_paragraph_with_bold_opening():
    reader = dict(CLIMATE_READER, summary_overview_status="generated",
                  summary_overview=["First point. Second point. Third point. Fourth point."])
    html = climate(reader)
    section = html[html.index('fr-h1-txt">Overall Assessment<'):]
    box = section[section.index('<div class="fr-sc-overview"'):section.index("</div><h3")]
    assert '<div class="fr-sc-label">Snapshot</div>' in box
    assert '<p class="fr-sc-ov-text" dir="auto">First point. <span class="fr-sc-ov-rest">Second point. Third point. Fourth point.</span></p>' in box
    assert html.count("Third point.") == 1


def test_count_tile_links_to_rendered_priorities_section():
    # 2026-12-04: the count tile no longer sits in the detailed note; the contents list links the section.
    html = climate(CLIMATE_READER)
    assert "fr-sc-count" not in html
    href = re.search(r'<a href="#(fr-s0\d)">Ranked Operational Priorities</a>', html).group(1)
    assert f'id="{href}"' in html
    assert html[html.index(f'id="{href}"'):].split("</h2>")[0].endswith("Ranked Operational Priorities")
    assert "__fr_priorities__" not in html


def test_partial_climate_limitations_explain_withheld_items():
    reader = dict(CLIMATE_READER, analysis_status="partial", analysis_message="Two findings lacked validated evidence.",
                  recommendation_status="partial", recommendation_message="One action was withheld.")
    limits = climate(reader)
    limits = limits[limits.index('class="fr-note fr-basis"'):]  # the basis line replaces the Limitations section
    assert "Withheld findings: Two findings lacked validated evidence." in limits
    assert "Withheld actions: One action was withheld." in limits


# Real cpf_alignment value from a saved Honduras session (2026-09-23 readiness QA).
CPF_PROSE = ("This recommendation supports CPF Outcome 2 (Sustainable, Inclusive Growth and Competitiveness) by reducing "
             "the criminal violence risk that could disrupt infrastructure delivery in the northern corridor, a priority "
             "connectivity investment for Honduras's trade and growth agenda.")


def test_normal_card_never_shows_cpf_or_rra_alignment():
    rra_prose = ("This recommendation directly addresses RRA Driver 2 (competition over land and water) by embedding "
                 "conflict-sensitive site selection and a local grievance mechanism.")
    p = dict(NORMAL_PRIORITY, cpf_alignment=CPF_PROSE, rra_driver_alignment=rra_prose, refresh_shift="Shift B: Differentiate")
    html = normal({"priorities": [p]})
    assert "Strategic fit" not in html
    assert "CPF Outcome 2" not in html and "RRA Driver 2" not in html
    assert "Shift B" not in html and "Differentiate" not in html
    assert "Context and strategic alignment" not in html and "<details class=\"priority-context" not in html
    card = html[html.index('id="fr-priority-1"'):]
    assert card.index('<h4 class="fr-lbl">Why it matters</h4>') < card.index('<h4 class="fr-lbl">Suggested actions</h4>')


def test_climate_limitations_start_with_shared_provenance_lines():
    opts = {"draftingAllowed": True, "fileNames": ["PAD v3.docx", "RRA.docx"],
            "researchBrief": "x\nResearch run timestamp: 2026-11-07T08:20:40+00:00 (retrieval time)."}
    limits = climate(CLIMATE_READER, opts)
    limits = limits[limits.index('class="fr-note fr-basis"'):]  # the basis line replaces the Limitations section
    uploaded = limits.index("Documents uploaded for this run: PAD v3, RRA.")
    assert "Where a document could not be read, its content was not used in this screening." in limits
    retrieved = limits.index("Background research was retrieved on 7 November 2026; events after that date are not reflected.")
    assert uploaded < retrieved < limits.index("Concept stage only.")
    assert "Executive Summary" not in limits
    bare = climate(CLIMATE_READER)
    bare = bare[bare.index('class="fr-note fr-basis"'):]
    assert "uploaded for this run" not in bare and "retrieved on" not in bare
    shared = json.loads(run_js("process.stdout.write(JSON.stringify(FR.provenanceLimits(['a/PAD.pdf'], '', '')));"))
    assert shared == ["Documents uploaded for this run: PAD. Where the Executive Summary notes that a document could not be read, its content was not used in this screening."]


def test_collapsed_disclosures_show_item_counts_on_both_routes():
    html = normal({})
    assert "<span>Points to follow during supervision (1)</span>" in html
    html = climate(CLIMATE_READER)
    # 2026-12-04: the smaller-checks disclosure is gone on the climate route; the closing Guidance and sources
    # disclosure is one collapsed block without an item count.
    assert "Smaller checks for the project team to confirm" not in html
    guides = html[html.index('<section class="fr-section fr-guidance">'):]
    assert guides.count('class="fr-guide"') >= 3 and "<span>Guidance and sources</span>" in guides
    assert "(0)" not in run_js("process.stdout.write(api.disclosure('Empty', '<p></p>', 0));")


def test_climate_lead_meta_is_not_duplicated_and_full_lead_sits_in_card_top_strip():
    long_lead = "Task Team Leader with the implementing agency safeguards and M&E specialists."
    reader = dict(CLIMATE_READER, priorities=[dict(CLIMATE_READER["priorities"][1], responsible_function=long_lead)])
    html = climate(reader)
    summary = html[html.index('id="fr-priority-1"'):]
    body = summary[summary.index("</summary>"):]
    summary = summary[:summary.index("</summary>")]
    assert "Lead:" not in summary
    # The full lead sits in the card's Implementation note line (no top strip any more).
    assert "Suggested lead: Task Team Leader with the implementing agency safeguards and M&amp;E specialists" in body
    shorten = lambda t: json.loads(run_js(f"process.stdout.write(JSON.stringify(FR.shortenAtWord({json.dumps(t)}, 40)));"))
    assert shorten("Task team") == "Task team"
    assert shorten("Implementing agency, with the ministry of water resources") == "Implementing agency, with the ministry\u2026"
    out = shorten(long_lead)
    assert len(out) <= 41 and out.endswith("\u2026") and not out[:-1].endswith(" ")


def test_normal_card_hides_legacy_tag_and_authority_basis():
    # 2026-11-27 (owner): the S/R focus tag and the authority basis stay in the JSON but are not shown.
    html = normal({"priorities": [{"title": "Priority 1 - Define triggers", "risk_level": "High", "tag": "[S]",
                                   "the_gap": "Gap.", "why_it_matters": "Why.", "actions": [],
                                   "authority_basis": "reviewer_judgment"}]})
    card = html[html.index('id="fr-priority-1"'):]
    assert "Source basis" not in card and "Screener judgment" not in card
    assert ">Sensitivity<" not in card


def test_verify_notes_drop_document_ids_and_dangling_connectors():
    reader = dict(CLIMATE_READER, executive_readout=(
        "Context. [Verify before sharing: Check PF-012 and the climate risk paragraph (DOC-ab8bd9d95c49cd4e-B-efa7487efb15): "
        "relocation is 'whenever possible'.] [Verify before sharing: Check PF-003 / against Annex 3 (DOC-ab8b-B-7b58) and the MCBP "
        "description (DOC-ab8b-B-4858): confirm the instruments match.]"))
    html = climate(reader)
    assert "Check the climate risk paragraph: relocation" in html
    assert "Check against Annex 3 and the MCBP description: confirm" in html
    assert "DOC-" not in html and "Check and" not in html and "Check /" not in html
    nigeria1 = json.loads(run_js("process.stdout.write(JSON.stringify(FR.cleanVerifyNote('Check against PF-030, PF-037/038, PF-043, PF-049 and PF-023 that sites match.')));"))
    nigeria2 = json.loads(run_js("process.stdout.write(JSON.stringify(FR.cleanVerifyNote('Check PF-053 (watershed) and PF-048/PF-049/PF-054; confirm overlap.')));"))
    assert "/038" not in nigeria1 and "/ /" not in nigeria2
    assert nigeria1 == "Check that sites match."
    assert nigeria2 == "Check (watershed); confirm overlap."
    split_reader = dict(CLIMATE_READER, priorities=[dict(
        CLIMATE_READER["priorities"][1],
        narrative="Context paragraph.\n\nThis matters because access breaks down.\n\nThe task team should add triggers.\n\nFollow up in the POM.",
    )])
    split_html = climate(split_reader)
    why_sec = split_html[split_html.index("Why this matters"):split_html.index("What the team could do")]
    assert "Context paragraph." in why_sec and "This matters because access breaks down." in why_sec


def test_failed_web_research_is_a_plain_limitation_not_a_sources_box():
    # 2026-11-08 Guinea paid run: the brief was only the app.py failure notice in markdown italics.
    brief = "*Web research for Republic of Guinea could not be completed \u2014 proceeding without supplemental research.*"
    html = normal({"researchBrief": brief, "researchHtml": "<p><em>Web research for Republic of Guinea could not be completed</em></p>"})
    assert "Background research and sources" not in html
    assert "Live web research could not be completed for this run" in html
    assert "*Web research" not in html


def test_successful_web_research_keeps_the_sources_box():
    html = normal({"researchBrief": "### Core public research: Guinea\nResearch run timestamp: 2026-11-08T07:43:48+00:00",
                   "researchHtml": "<p>Sources</p>"})
    assert "<p>Sources</p>" in html[html.index("fr-guidance"):]
    assert "Live web research could not be completed" not in html


def test_note_preamble_opens_the_detailed_note():
    # 2026-11-08 Guinea paid run: a framing paragraph sits before "## EXECUTIVE SUMMARY". Since 2026-12-04 it is
    # the detailed note's one introduction, ahead of 01 and outside the assessment text.
    md = ("# FCV Support Note: Guinea Water\n\n"
          "**This note offers peer input on how to strengthen the FCV integration of the PAD.** Every suggestion is framed as an adjustment to the POM.\n\n"
          "## EXECUTIVE SUMMARY\n\n### Opening Assessment\n\n**The project handles fiduciary risk well but not the political risks it creates.**\n\n"
          "### Operational Context\n\nGuinea context paragraph.\n\n### Strengths\n\nStrength prose.\n\n### Gaps\n\nGap prose.\n")
    html = normal({"stage3Markdown": md})
    assert html.index("This note offers peer input") < html.index('fr-h1-txt">Overall Assessment<')
    assert "This note offers peer input" not in html[html.index('fr-exec'):]


def test_due_diligence_and_stage2_annex_stay_in_detailed_view_only():
    html = normal({
        "conciseReadout": {"summary": ["Lead sentence. Rest.", "Gap. More. Close."]},
        "ddChecklist": {
            "dd_checklist_column": "Appraisal",
            "dd_checklist": [{"element": "Context", "question": "Q1?", "note": "Covered.", "read_label": "Covered", "shows": "Yes."}],
        },
        "detailAnnexHtml": "<h1>Annex: Stage 2 Assessment Tables</h1><h2>Do No Harm Checklist (9 Principles)</h2><h2>Diagnostic Questions Assessment</h2>",
    })
    summary_start = html.index('<section class="fr-view fr-view-summary"')
    detail_start = html.index('<section class="fr-view fr-view-detail"')
    summary_sec = html[summary_start:detail_start]
    detail_sec = html[detail_start:]
    for marker in ("Due-Diligence Checklist", "Annex: Stage 2 Assessment Tables", "Do No Harm Checklist", "Diagnostic Questions Assessment"):
        assert marker not in summary_sec
        assert marker in detail_sec


