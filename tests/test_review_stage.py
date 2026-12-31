"""Review-stage selector and due-diligence checklist (2026-11-16)."""

import json
from io import BytesIO

from docx import Document

import review_stage as rs
from app import (
    app,
    append_review_stage_blocks,
    build_regime_header,
    extract_priorities,
    review_stage_done_fields,
)
from tests.test_climate_lens_frontend import _readout_harness, _run_node

NEW_TWO_STEP = {"preparation_regime": "new_model", "processing_model": "two_step"}
NEW_ONE_STEP = {"preparation_regime": "new_model", "processing_model": "one_step"}
LEGACY = {"preparation_regime": "legacy_transitional", "processing_model": "unknown"}
UNRESOLVED = {"preparation_regime": "unresolved_policy_source", "processing_model": "unknown"}

ROWS = [
    {"question_id": "results_ir", "note": "Partial: The Results Framework has no early-warning indicator; see Priority 2."},
    {"question_id": "context_ir", "note": "The risk section updates the conflict analysis to 2026; see Section II."},
    {"question_id": "design_td", "note": "Wrong column; should be dropped."},
    {"question_id": "made_up_ir", "note": "Unknown id."},
    {"question_id": "engagement_ir", "note": ""},
    {"question_id": "context_ir", "note": "Duplicate."},
]


def test_normalize_review_stage():
    assert rs.normalize_review_stage("") == rs.AUTO
    assert rs.normalize_review_stage("auto") == rs.AUTO
    assert rs.normalize_review_stage("Not sure") == rs.AUTO
    assert rs.normalize_review_stage("bogus") == rs.AUTO
    assert rs.normalize_review_stage("IR") == "ir"
    assert rs.normalize_review_stage("af-restructuring") == "af_restructuring"


def test_no_selection_leaves_regime_unchanged():
    assert rs.apply_review_stage(LEGACY, "") == LEGACY
    assert rs.apply_review_stage(None, "auto") == {}


def test_selected_stage_pins_regime_and_keeps_detection():
    pinned = rs.apply_review_stage(LEGACY, "ir")
    assert pinned["preparation_regime"] == "new_model"
    assert pinned["processing_model"] == "two_step"
    assert pinned["detected_preparation_regime"] == "legacy_transitional"
    legacy = rs.apply_review_stage(NEW_TWO_STEP, "appraisal")
    assert legacy["preparation_regime"] == "legacy_transitional"
    # Legacy selection suppresses the new-model regime header.
    assert build_regime_header(legacy["preparation_regime"], legacy["processing_model"], "", "IPF") == ""
    # AF / restructuring keeps the detected regime.
    assert rs.apply_review_stage(NEW_ONE_STEP, "af_restructuring")["preparation_regime"] == "new_model"


def test_conflict_notice_only_on_material_mismatch():
    assert rs.stage_conflict_notice(rs.apply_review_stage(NEW_TWO_STEP, "td"), "td") == ""
    assert rs.stage_conflict_notice(rs.apply_review_stage(UNRESOLVED, "td"), "td") == ""
    assert rs.stage_conflict_notice(rs.apply_review_stage(LEGACY, "", ), "") == ""
    notice = rs.stage_conflict_notice(rs.apply_review_stage(LEGACY, "ir"), "ir")
    assert notice == ("The documents look like a legacy-process operation; the note is framed for the "
                      "Implementation Readiness review as chosen.")
    assert "new operating model" in rs.stage_conflict_notice(rs.apply_review_stage(NEW_TWO_STEP, "concept"), "concept")
    assert "One Review" in rs.stage_conflict_notice(rs.apply_review_stage(NEW_ONE_STEP, "td"), "td")
    assert "two-step" in rs.stage_conflict_notice(rs.apply_review_stage(NEW_TWO_STEP, "one_review"), "one_review")


def test_prompt_block_frames_stage_and_timing():
    assert rs.review_stage_prompt_block("") == ""
    ir = rs.review_stage_prompt_block("ir")
    assert "Implementation Readiness review" in ir
    assert "do not use before-TD-review" in ir
    concept = rs.review_stage_prompt_block("concept")
    assert "legacy timing vocabulary" in concept
    assert "Additional Financing" in rs.review_stage_prompt_block("af_restructuring")


def test_checklist_column_rules():
    assert rs.checklist_column("", LEGACY, "implementation") == ("impl", "")
    assert rs.checklist_column("td", UNRESOLVED) == ("td", "")
    assert rs.checklist_column("one_review", UNRESOLVED) == ("key", "")
    assert rs.checklist_column("af_restructuring", LEGACY) == ("impl", "")
    # 2026-11-29 (owner): every screening gets a stage-calibrated checklist by default.
    assert rs.checklist_column("concept", NEW_TWO_STEP) == ("td", "")
    assert rs.checklist_column("appraisal", LEGACY) == ("key", "")
    assert rs.checklist_column("", NEW_TWO_STEP) == ("key", "")
    assert rs.checklist_column("", LEGACY) == ("key", "")
    assert rs.checklist_column("", UNRESOLVED) == ("key", "")
    assert rs.checklist_column("", LEGACY, "design", doc_type="PCN") == ("td", "")
    assert rs.checklist_column("", LEGACY, "design", doc_type="Additional Financing") == ("impl", "")


def test_prompts_unchanged_in_stage2_and_calibrated_in_stage3_without_selection():
    base = "STAGE PROMPT"
    for regime in (LEGACY, UNRESOLVED):
        assert append_review_stage_blocks(base, 2, "", regime, "design") == base
        stage3 = append_review_stage_blocks(base, 3, "", regime, "design")
        assert '"dd_checklist"' in stage3


def test_checklist_prompt_lists_column_ids_and_forbids_labels():
    prompt = append_review_stage_blocks("X", 3, "ir", rs.apply_review_stage(LEGACY, "ir"), "design")
    assert "REVIEW STAGE (selected by the user)" in prompt
    assert '"dd_checklist"' in prompt
    for element, _ in rs.CHECKLIST_ELEMENTS:
        assert f'"{element}_ir"' in prompt
    assert "_td\"" not in prompt
    assert "Do not echo badge status phrases inside note." in prompt
    assert '"read": "largely" | "partly" | "not_evident" | "not_material"' in prompt
    assert "exactly 7 objects" in prompt
    # Stage 2 gets the framing but never the checklist instruction.
    assert '"dd_checklist"' not in append_review_stage_blocks("X", 2, "ir", NEW_TWO_STEP, "design")


def test_normalize_dd_checklist_filters_orders_and_strips_status():
    rows = rs.normalize_dd_checklist(ROWS, "ir")
    assert [r["question_id"] for r in rows] == ["context_ir", "results_ir"]
    assert rows[1]["note"].startswith("The Results Framework")
    assert rows[0]["element"] == "Country context and FCV risks"
    assert rows[0]["question"].startswith("Have teams validated the FCV analysis")
    many = [{"question_id": f"{e}_key", "note": "Note."} for e, _ in rs.CHECKLIST_ELEMENTS]
    assert len(rs.normalize_dd_checklist(many, "key")) == rs.CHECKLIST_MAX_ROWS
    assert rs.normalize_dd_checklist("not a list") == []


def test_extract_priorities_passes_checklist_and_done_fields():
    text = "%%%JSON_START%%%" + json.dumps({"priorities": [{"title": "T", "the_gap": "G", "actions": []}], "dd_checklist": ROWS}) + "%%%JSON_END%%%"
    parsed = extract_priorities(text)
    assert parsed["dd_checklist"] == ROWS
    regime = rs.apply_review_stage(LEGACY, "ir")
    done = review_stage_done_fields(parsed, "ir", regime, "design")
    assert [r["question_id"] for r in done["dd_checklist"]] == ["context_ir", "results_ir"]
    assert done["dd_checklist_column"] == "Implementation Readiness"
    assert done["next_review_label"] == "Implementation Readiness Review"
    assert done["dd_checklist_calibration"] == rs.CALIBRATION_NOTES["ir"]
    assert done["review_stage_label"] == "Implementation Readiness review"
    assert "legacy-process" in done["review_stage_notice"]
    legacy_done = review_stage_done_fields(parsed, "", LEGACY, "design")
    assert legacy_done["dd_checklist_column"] == "Appraisal / Decision Review"
    assert extract_priorities("no json")["dd_checklist"] == []


def _dd_state():
    return {"review_stage": "ir", "review_stage_notice": "The documents look like a legacy-process operation.",
            "dd_checklist": rs.normalize_dd_checklist(ROWS, "ir"),
            "dd_checklist_column": "Implementation Readiness review", "dd_checklist_note": ""}


def test_readout_renders_collapsed_checklist_without_labels():
    state = json.dumps(_dd_state())
    script = _readout_harness() + f"""
const html = frApi().renderNormal({{stage3Markdown:'', sensitivitySummary:'S.', responsivenessSummary:'R.',
  priorities:[], riskExposure:{{}}, ddChecklist:{state}}});
if (!html.includes('Due-Diligence Checklist')) throw new Error('section missing');
if (!html.includes('<details class="fr-disc">') || html.match(/<details class="fr-disc" open>/)) throw new Error('checklist should be collapsed by default');
if (!html.includes('Have teams validated the FCV analysis')) throw new Error('question missing');
if (!html.includes('see Section II')) throw new Error('note missing');
if (html.includes('Partial:')) throw new Error('status label leaked');
if (!html.includes('fr-stage-notice')) throw new Error('conflict notice missing');
const legacy = frApi().renderNormal({{stage3Markdown:'', priorities:[], riskExposure:{{}},
  ddChecklist:{{dd_checklist:[], dd_checklist_note:{json.dumps(rs.LEGACY_CHECKLIST_NOTE)}}}}});
if (legacy.includes('Due-Diligence Checklist')) throw new Error('legacy run should have no checklist');
if (!legacy.includes('not needed for this operation')) throw new Error('legacy note missing');
const none = frApi().renderNormal({{stage3Markdown:'', priorities:[], riskExposure:{{}}}});
if (none.includes('Due-Diligence Checklist') || none.includes('not needed for this operation')) throw new Error('saved sessions without the field should be unchanged');
"""
    result = _run_node(script)
    assert result.returncode == 0, result.stderr


def _download(extra):
    response = app.test_client().post("/api/download-report", json={
        "summary": "", "metadata": {},
        "priorities": [{"title": "Keep the route", "the_gap": "Gap.", "why_it_matters": "Why.", "actions": []}],
        **extra,
    })
    assert response.status_code == 200, response.get_data(as_text=True)
    document = Document(BytesIO(response.data))
    return "\n".join([p.text for p in document.paragraphs]
                     + [c.text for t in document.tables for r in t.rows for c in r.cells])


def test_word_export_carries_checklist_rows_in_annex():
    body = _download(_dd_state())
    assert "Annex A. Due-Diligence Checklist" in body
    assert "Have teams validated the FCV analysis" in body
    assert "see Section II" in body
    assert "Partial:" not in body
    assert "legacy-process operation" in body
    assert "Lindsey Jones" in body
    plain = _download({})
    assert "Due-Diligence Checklist" not in plain


def test_selector_has_no_default_and_offers_legacy_and_af_or_restructuring():
    from tests.test_climate_lens_frontend import INDEX
    html = INDEX.read_text(encoding="utf-8")
    start = html.index('id="review-stage"')
    select = html[start:html.index("</select>", start)]
    assert '<option value="" selected>' in select
    assert select.count(" selected") == 1
    for value in ("td", "ir", "one_review", "concept", "appraisal", "af_restructuring", "auto"):
        assert f'value="{value}"' in select
    assert "Additional Financing OR Restructuring" in select
    assert "review_stage:reviewStage" in html


# ── 2026-11-17: climate-route checklist, Snapshot label, responsiveness note ──

def test_climate_checklist_prompt_lists_column_ids_and_reader_digest():
    reader = {"assessment_themes": [{"title": "Fair benefits", "paragraphs": ["Hub selection is needs-based."]}],
              "priorities": [{"rank": 1, "title": "Screen facility siting"}]}
    prompt = rs.climate_checklist_prompt("td", reader)
    assert '"dd_checklist"' in prompt and '"context_td"' in prompt and "_ir\"" not in prompt
    assert "Screen facility siting" in prompt and "Hub selection is needs-based." in prompt
    assert rs.climate_checklist_prompt(None, reader) == ""


def test_climate_done_fields_call_for_td_and_concept_light_check():
    from app import climate_review_stage_done_fields
    calls = []

    def fake(prompt):
        calls.append(prompt)
        return 'Sure: {"dd_checklist": [{"question_id": "context_td", "note": "Partial: The Overview flags no RRA."}]}'

    done = climate_review_stage_done_fields({}, "td", {"preparation_regime": "unresolved_policy_source"}, "design", call=fake)
    assert len(calls) == 1
    assert [r["question_id"] for r in done["dd_checklist"]] == ["context_td"]
    assert done["dd_checklist"][0]["note"] == "The Overview flags no RRA."
    assert done["dd_checklist_column"] == "Technical Design"  # a TD selection pins the new model
    assert "Light upstream check" in done["dd_checklist_calibration"]

    concept = climate_review_stage_done_fields({}, "concept", {}, "design", call=fake)
    assert len(calls) == 2 and [r["question_id"] for r in concept["dd_checklist"]] == ["context_td"]
    assert concept["dd_checklist_column"] == "Concept / Technical Design"


def test_climate_done_fields_omit_checklist_when_the_call_fails():
    from app import climate_review_stage_done_fields

    def broken(prompt):
        raise RuntimeError("provider down")

    done = climate_review_stage_done_fields({}, "ir", {}, "design", call=broken)
    assert done["dd_checklist"] == [] and done["dd_checklist_note"] == ""


def test_climate_readout_renders_checklist_snapshot_and_responsiveness_note():
    from tests.test_fcv_readout import CLIMATE_READER, climate
    state = _dd_state()
    html = climate(CLIMATE_READER, {"draftingAllowed": True, "noticesHtml": "", "ddChecklist": state})
    assert "Due-Diligence Checklist" in html and "Have teams validated the FCV analysis" in html
    # Blue Snapshot box opens 01 Overall Assessment; S/R rating tiles stay removed.
    assert 'class="fr-sc-overview"' in html and "fr-sc-tile-summary" not in html and "Overall Assessment" in html
    assert "Not required for every project." in html
    plain = climate(CLIMATE_READER)
    assert "Due-Diligence Checklist" not in plain


def test_climate_word_carries_checklist_and_responsiveness_intro():
    from sector_lenses.climate_verified_render import (
        build_reader_model,
        write_reader_docx,
    )
    reader = build_reader_model({"judgments": {"sensitivity": {"value": "moderate", "rationale": "Design fits. More detail."},
                                               "responsiveness": {"value": "moderate", "rationale": "Some dividends. Detail."}}})
    stream = BytesIO()
    write_reader_docx(reader, stream, dd=_dd_state())
    stream.seek(0)
    document = Document(stream)
    text = "\n".join([p.text for p in document.paragraphs]
                     + [c.text for t in document.tables for r in t.rows for c in r.cells])
    assert "Due-Diligence Checklist" in text and "see Section II" in text
    assert "Responsiveness is not required of every project." in text
    assert "Snapshot: " not in text and "Design fits." in text  # no snapshot box in the 2026-12-04 Word note


def test_normal_word_has_no_scorecard_and_keeps_the_responsiveness_intro():
    body = _download({"sensitivity_summary": "Design fits the context. More detail.",
                      "responsiveness_summary": "It engages two drivers. More detail."})
    assert "Snapshot:" not in body and "Design fits the context. More detail." in body
    assert "Responsiveness is not required of every project." in body


def test_checklist_column_auto_handles_draft_pad_and_td_labels():
    assert rs.checklist_column("", {}, doc_type="PAD")[0] == "key"
    assert rs.checklist_column("", {}, doc_type="Draft PAD")[0] == "key"
    assert rs.checklist_column("", {}, doc_type="TD")[0] == "td"
    assert rs.checklist_column("", {}, doc_type="Technical Design")[0] == "td"
    assert rs.checklist_column("", {}, doc_type="PCN")[0] == "td"
    assert rs.checklist_column("", {}, doc_type="PID")[0] == "td"
    assert rs.checklist_column("", {}, doc_type="AF")[0] == "impl"
    assert rs.checklist_column("", {}, doc_type="Additional Financing")[0] == "impl"
    assert rs.checklist_column("", {}, doc_type="Restructuring Paper")[0] == "impl"


FALLBACK = "This stage ran on Claude Sonnet 5.5 because Claude Opus 5.5 was at its rate limit."


def test_readout_hides_model_fallback_notice_from_reader_output():
    state = json.dumps({"model_fallback_notice": FALLBACK, "dd_checklist": []})
    script = _readout_harness() + f"""
const on = frApi().renderNormal({{stage3Markdown:'', priorities:[], riskExposure:{{}}, ddChecklist:{state}}});
if (on.includes({json.dumps(FALLBACK)}) || on.includes('rate limit')) throw new Error('fallback notice leaked to browser readout');
const off = frApi().renderNormal({{stage3Markdown:'', priorities:[], riskExposure:{{}}, ddChecklist:{{dd_checklist:[]}}}});
if (off.includes('rate limit')) throw new Error('notice should be absent');
"""
    result = _run_node(script)
    assert result.returncode == 0, result.stderr


def test_word_export_hides_model_fallback_notice_from_reader_output():
    assert FALLBACK not in _download({"model_fallback_notice": FALLBACK})
    assert "rate limit" not in _download({"model_fallback_notice": FALLBACK})
    assert "rate limit" not in _download({})
    assert "rate limit" not in _download({"model_fallback_notice": "  "})


# ── 2026-12-04: structured rows with an indicative read (readout restructure) ──

STRUCTURED = [
    {"question_id": f"{e}_key", "read": r, "shows": f"Shows {e}.", "missing": f"Missing {e}.",
     "check": f"Check {e} (Priority 1)."}
    for (e, _), r in zip(rs.CHECKLIST_ELEMENTS,
                         ["partly", "Largely addressed", "not evident", "partly", "partly", "largely", "not_material"])
]


def test_structured_rows_keep_all_seven_with_read_labels_and_composed_note():
    rows = rs.normalize_dd_checklist(STRUCTURED, "key")
    assert len(rows) == 7
    # Row 3 says "not evident" while listing evidence under Shows, so reconcile_read corrects it
    # to partly (red-team 2026-12-31) and records the model's original read.
    assert [r["read"] for r in rows] == ["partly", "largely", "partly", "partly", "partly", "largely", "not_material"]
    assert rows[2]["read_adjusted_from"] == "not_evident"
    assert rows[1]["read_label"] == "Largely addressed"
    assert rows[0]["note"] == "Shows: Shows context. Missing: Missing context. To check: Check context (Priority 1)."
    assert rs.normalize_dd_checklist(rows, "key") == rows  # idempotent (Word re-normalises stored rows)
    assert rs.normalize_read("Not yet addressed") == "not_evident" and rs.normalize_read("") == ""


def test_structured_rows_render_read_and_fields_in_browser_and_word():
    state = {"dd_checklist": rs.normalize_dd_checklist(STRUCTURED, "key"),
             "dd_checklist_column": "Appraisal / Decision Review",
             "dd_checklist_intro": rs.CHECKLIST_INTRO, "dd_checklist_read_definitions": rs.READ_DEFINITIONS}
    script = _readout_harness() + f"""
const html = frApi().renderNormal({{stage3Markdown:'', priorities:[], riskExposure:{{}}, ddChecklist:{json.dumps(state)}}});
for (const want of ['Indicative read: Partly addressed', '<strong>Shows:</strong>', '<strong>To check:</strong>',
  'FCV due-diligence questions · Appraisal / Decision Review · ', '1 not material (7)', 'Not evident in the documents reviewed:']) {{
  if (!html.includes(want)) throw new Error('missing ' + want);
}}
if ((html.match(/fr-dd-row/g) || []).length !== 7) throw new Error('expected seven rows');
"""
    result = _run_node(script)
    assert result.returncode == 0, result.stderr
    body = _download(state)
    assert "Indicative read: Not material for this operation" in body
    assert "To check: Check actors (Priority 1)." in body
    assert "Largely addressed: the documents cover the question" in body


def test_climate_checklist_prompt_forbids_internal_names_and_normalizer_cleans_leaks():
    prompt = rs.climate_checklist_prompt("key", {"assessment_themes": [{"title": "Climate risks, design and delivery", "question": "Q1?", "paragraphs": ["P1."]}]})
    assert "what_the_design_provides" in prompt and "NEVER cite internal field names" in prompt
    leaked = [{
        "question_id": "context_key",
        "read": "partly",
        "shows": "See what_the_design_provides and Climate risks, design and delivery.",
        "missing": "Missing detail.",
        "check": "Verify Access, inclusion and potential harm.",
    }]
    rows = rs.normalize_dd_checklist(leaked, "key")
    assert len(rows) == 1
    assert "what_the_design_provides" not in rows[0]["shows"]
    assert "Climate risks, design and delivery" not in rows[0]["shows"]
    assert "Access, inclusion and potential harm" not in rows[0]["check"]
    assert "Strengths (01 Overall Assessment)" in rows[0]["shows"]


def test_checklist_and_next_review_labels_follow_the_stage():
    new = {"preparation_regime": "new_model", "processing_model": "two_step"}
    legacy = {"preparation_regime": "legacy_transitional"}
    assert rs.checklist_column_label("key", legacy) == "Appraisal / Decision Review"
    assert rs.checklist_column_label("key", new) == "One Review"
    assert rs.next_review_label("td", new) == "Technical Design Review"
    assert rs.next_review_label("ir", new) == "Implementation Readiness Review"
    assert rs.next_review_label("one_review", new) == "One Review"
    assert rs.next_review_label("", legacy, "PAD") == "Decision Review"
    assert rs.next_review_label("", legacy, "PCN") == "Concept Review"
    assert rs.next_review_label("", new) == "next review"
    assert rs.next_review_label("", {**new, "processing_model": "one_step"}) == "One Review"
    assert rs.next_review_label("af_restructuring", legacy, "Additional Financing paper") == "Additional Financing review"
    assert rs.next_review_label("af_restructuring", legacy, "Restructuring paper") == "restructuring review"
    assert rs.next_review_label("", {}, "") == "next review"


def test_climate_call_returns_watch_list_and_renders_it():
    from app import climate_review_stage_done_fields
    from tests.test_fcv_readout import CLIMATE_READER, climate

    def fake(prompt):
        assert '"watch_list"' in prompt
        return json.dumps({"dd_checklist": STRUCTURED[:1] and [{**STRUCTURED[0], "question_id": "context_ir"}],
                           "watch_list": [{"label": "Enclosure around new points (ISR risk flag)", "text": "Check fencing. Ask herders."},
                                          {"label": "", "text": "dropped"},
                                          {"label": "Two", "text": "B."}, {"label": "Three", "text": "C."}, {"label": "Four", "text": "D."}]})

    done = climate_review_stage_done_fields({}, "ir", {}, "design", call=fake)
    assert [w["label"] for w in done["watch_list"]] == ["Enclosure around new points (ISR risk flag)", "Two", "Three"]
    html = climate(CLIMATE_READER, {"draftingAllowed": True, "noticesHtml": "", "ddChecklist": done})
    assert "Watch List for Supervision" in html and "Points to follow during supervision (3)" in html
    assert "<strong>Enclosure around new points (ISR risk flag).</strong> Check fencing." in html


def test_normal_watch_prompt_asks_for_three_labelled_items_with_source_rule():
    from app import DEFAULT_PROMPTS
    text = "\n".join(str(v) for v in DEFAULT_PROMPTS.values())
    assert text.count("List 3 risks or dynamics to track during implementation") >= 1
    assert "prefer ACLED, OCHA, IOM, UNHCR, World Bank or UN sources" in text
    assert "They do not affect the FCV ratings above" not in text


def test_next_review_label_uses_two_step_gate_flags():
    from review_stage import checklist_column, next_review_label

    td_pending = {
        "preparation_regime": "new_model",
        "processing_model": "two_step",
        "td_review_held": "false",
        "ir_review_held": "false",
    }
    assert next_review_label("", td_pending, "Project Paper") == "Technical Design Review"
    assert checklist_column("", td_pending, doc_type="Project Paper")[0] == "td"

    ir_pending = {
        "preparation_regime": "new_model",
        "processing_model": "two_step",
        "td_review_held": "true",
        "ir_review_held": "false",
    }
    assert next_review_label("", ir_pending, "Program Paper") == "Implementation Readiness Review"
    assert checklist_column("", ir_pending, doc_type="Program Paper")[0] == "ir"

    unknown_gates = {"preparation_regime": "new_model", "processing_model": "two_step"}
    assert next_review_label("", unknown_gates, "Project Paper") == "next review"
