"""Follow-ups from the independent OPCS review of 2026-12-08 (new-model timing, gate labels, horizons,
document labels and the protection-check scope)."""
import app
import regime_router
import review_stage as rs
from sector_lenses.climate_verified_render import where_label

NEW_ONE = {"preparation_regime": "new_model", "processing_model": "one_step"}
NEW_TWO = {"preparation_regime": "new_model", "processing_model": "two_step"}
LEGACY = {"preparation_regime": "legacy"}


def test_one_step_timing_maps_to_the_one_review():
    r = regime_router.resolve_action_timing
    assert r("required-before-appraisal", "new_model", "IPF", "one_step") == "before-One-Review"
    assert r("before-TD-review", "new_model", "IPF", "one_step") == "before-One-Review"
    assert r("required-before-appraisal", "new_model", "IPF", "two_step") == "before-TD-review"
    assert r("before-IR", "new_model", "IPF", "two_step") == "before-IR"
    assert r("next-series", "new_model", "DPF") == "next-series"
    assert r("next-series", "new_model", "IPF") == "before-negotiations"
    # Legacy is unchanged, with or without a processing model.
    assert r("required-before-appraisal", "legacy", "IPF", "one_step") == "required-before-appraisal"
    assert r("bogus", "legacy", "IPF") == "flag-for-preparation"


def test_new_model_prompt_drops_decision_review_timing_definitions():
    prompt = app.DEFAULT_PROMPTS["3"]
    assert all(text in prompt for text in app._LEGACY_TIMING_DEFINITIONS)
    one = app.new_model_timing_prompt(prompt, NEW_ONE, "IPF")
    assert not any(text in one for text in app._LEGACY_TIMING_DEFINITIONS)
    assert "settled by the One Review" in one and "in the Project Paper" in one
    two = app.new_model_timing_prompt(prompt, NEW_TWO, "PforR")
    assert "Technical Design Review" in two and "in the Program Paper" in two
    assert app.new_model_timing_prompt(prompt, LEGACY, "IPF") == prompt
    assert app.new_model_timing_options(LEGACY, "Preparation / Appraisal") == "Preparation / Appraisal"
    assert "Before the One Review" in app.new_model_timing_options(NEW_ONE, "x")


def test_regime_header_cites_the_procedure_for_each_instrument():
    assert "OPS5.03-PROC.281/.282" in app.build_regime_header("new_model", "two_step", "ESF", "IPF")
    assert "OPS5.04-PROC.126" in app.build_regime_header("new_model", "one_step", "ESF", "PforR")
    assert "OPS5.02-PROC.113" in app.build_regime_header("new_model", "two_step", "ESF", "DPF")
    assert app.build_regime_header("legacy", "two_step", "ESF", "IPF") == ""


def test_one_review_processing_model_names_the_one_review():
    assert rs.next_review_label(None, {"preparation_regime": "new_model", "processing_model": "one_review"},
                                "Program Document", "design") == "One Review"


def test_review_horizons_follow_the_instrument():
    ipf = rs.before_review_prompt_block("appraisal", LEGACY, "PAD", instrument="IPF")
    dpf = rs.before_review_prompt_block("appraisal", LEGACY, "Program Document", instrument="DPF")
    pforr = rs.before_review_prompt_block("appraisal", LEGACY, "PAD", instrument="PforR")
    assert "PAD, ESCP, PPSD" in ipf
    assert "prior actions" in dpf and "ESCP" not in dpf and "Mid-Term Review" not in dpf
    assert "Program Action Plan" in pforr and "PPSD" not in pforr
    ir_dpf = rs.before_review_prompt_block("ir", NEW_TWO, "Program Document", instrument="DPF")
    assert "Mid-Term Review" not in ir_dpf
    assert "Mid-Term Review" in rs.before_review_prompt_block("ir", NEW_TWO, "Project Paper", instrument="IPF")


def test_where_label_names_the_document_under_review():
    assert where_label({"document_type": "PAD", "instrument_type": "IPF"}) == "Where in the PAD"
    assert where_label({"document_type": "PID"}) == "Where in the PAD"
    assert where_label({"document_type": "Project Paper"}) == "Where in the Project Paper"
    assert where_label({"document_type": "Program Paper"}) == "Where in the Program Paper"
    assert where_label({"document_type": "Program Document", "instrument_type": "DPF"}) == "Where in the Program Document"
    assert where_label({"document_type": "Restructuring Paper"}) == "Where in the Restructuring Paper"
    assert where_label(None) == "Where in the PAD"


def test_normal_route_checks_the_priority_narrative_once():
    pr = {"the_gap": "The registry records displacement status for each household.", "why_it_matters": "",
          "actions": [{"suggested_language": "Strengthen targeting."}, {"suggested_language": "Train staff."}]}
    app._add_protection_notes(pr)
    first, second = (a["suggested_language"] for a in pr["actions"])
    assert "Recording displacement or return status" in first
    assert "Verify before sharing" not in second
    app._add_protection_notes(pr)  # idempotent
    assert pr["actions"][0]["suggested_language"].count("Verify before sharing") == 1


def test_protective_wording_is_not_flagged():
    pr = {"actions": [
        {"suggested_language": "Monitors will not review individual case files or contact complainants or survivors."},
        {"suggested_language": "Data will be aggregated without recording ethnicity."},
        {"suggested_language": "The monitor will phone each complainant to follow up."},
    ]}
    app._add_protection_notes(pr)
    texts = [a["suggested_language"] for a in pr["actions"]]
    assert "Verify before sharing" not in texts[0]
    assert "Verify before sharing" not in texts[1]
    assert "SEA/SH monitoring should" in texts[2]


def test_specialist_handling_wording_is_not_flagged():
    # Seychelles PforR live run, 2026-12-08: the recommendation already carried the safeguard.
    pr = {"actions": [{
        "recommendation": ("Complaints from survivors should be handled by a qualified specialist, and no "
                           "monitor or verifier should review individual case files."),
        "suggested_language": "ASP will establish a confidential grievance channel accepting anonymous complaints.",
    }]}
    app._add_protection_notes(pr)
    assert "Verify before sharing" not in pr["actions"][0]["suggested_language"]


def test_regex_replacements_keep_behaviour():
    assert app._strip_leading_rule_block("---\nheader\n---\n\nBody") == "Body"
    assert app._strip_leading_rule_block("No header") == "No header"
    assert app._leading_h1_text("# Title here\nBody") == "Title here"
    assert app._leading_h1_text("#NoSpace") == ""
    key = app._lifecycle_label_key("  Resolve   before the One Review ")
    assert app._DESIGN_PRIMARY_ALLOW_MARKERS.fullmatch(key)
    assert app._DESIGN_PRIMARY_REJECT_MARKERS.fullmatch(app._lifecycle_label_key("During  supervision"))


def test_find_from_citations_matches_old_pattern_and_is_linear():
    import time

    from app import _find_from_citations
    assert _find_from_citations("a [From: PAD p.3] b [From:] c [From: RRA]") == [" PAD p.3", " RRA"]
    assert _find_from_citations("[From: open") == []
    start = time.time()
    _find_from_citations("[From:" * 100000)
    assert time.time() - start < 1.0


def test_held_td_review_moves_td_deadlines_to_the_ir_review():
    # Chad new-model Project Paper live run, 2026-12-08: TD Review held, actions still timed before it.
    from regime_router import resolve_action_timing as rt
    assert rt("before-TD-review", "new_model", "IPF", "two_step", "true") == "before-IR"
    assert rt("required-before-appraisal", "new_model", "IPF", "two_step", "true") == "before-IR"
    assert rt("before-TD-review", "new_model", "IPF", "two_step", "unknown") == "before-TD-review"
    assert rt("before-TD-review", "new_model", "IPF", "one_step", "true") == "before-One-Review"
    assert rt("required-before-appraisal", "legacy_transitional", "IPF", "two_step", "true") == \
        "required-before-appraisal"
    rc = {"preparation_regime": "new_model", "processing_model": "two_step", "td_review_held": "true"}
    opts = app.new_model_timing_options(rc, "legacy")
    assert "Before the Technical Design Review" not in opts and "Implementation Readiness" in opts
    prompt = app.new_model_timing_prompt(app._LEGACY_TIMING_DEFINITIONS[0], rc, "IPF")
    assert "settled by the Implementation Readiness Review" in prompt
