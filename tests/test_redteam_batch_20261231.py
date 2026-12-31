"""Regression tests for the 2026-12-31 red-team batch (Copilot + mAI review of the ITS QA runs)."""

import json

import review_stage as rs

READER = {
    "priorities": [{"rank": 1, "title": "Set transparent site criteria"}],
    "assessment_themes": [{"question": "Who benefits?", "paragraphs": ["Country context only."]}],
}
FACTS = [
    {
        "claim_id": "f1", "subject": "The project", "predicate": "finances",
        "object_value": "airstrip upgrades in four cities",
        "supporting_excerpt": "Component 1 finances airstrip upgrades in four cities.",
    }
]


def _capture():
    prompts = []

    def fake(prompt):
        prompts.append(prompt)
        rows = [{"question_id": q, "read": "partly", "note": "A note."} for q in range(7)]
        return json.dumps({"dd_checklist": rows, "watch_list": [], "readout": {}})

    return prompts, fake


def test_climate_zero_facts_gate_withholds_reads_and_adds_top_notice():
    from app import (
        CLIMATE_NO_FACTS_CHECKLIST_NOTE,
        CLIMATE_NO_FACTS_NOTICE,
        climate_review_stage_done_fields,
    )

    prompts, fake = _capture()
    done = climate_review_stage_done_fields(READER, "ir", {}, "design", call=fake, facts=[])
    assert all('"dd_checklist"' not in p for p in prompts)
    assert done["dd_checklist"] == [] and done["watch_list"] == []
    assert done["dd_checklist_note"] == CLIMATE_NO_FACTS_CHECKLIST_NOTE
    assert done["review_stage_notice"].startswith(CLIMATE_NO_FACTS_NOTICE)


def test_climate_gate_stays_off_when_facts_key_absent():
    from app import climate_review_stage_done_fields

    prompts, fake = _capture()
    climate_review_stage_done_fields(READER, "ir", {}, "design", call=fake, facts=None)
    assert any('"dd_checklist"' in p for p in prompts)


def test_climate_checklist_prompt_grounds_reads_in_verified_facts_not_own_sections():
    prompt = rs.climate_checklist_prompt("key", READER, facts=FACTS)
    assert "VERIFIED PROJECT FACTS" in prompt
    assert "airstrip upgrades in four cities" in prompt
    assert "Never use the assessment's own sections as evidence" in prompt
    assert "cite ONLY visible section headings" not in prompt


def test_climate_done_fields_pass_facts_into_the_checklist_call():
    from app import climate_review_stage_done_fields

    prompts, fake = _capture()
    climate_review_stage_done_fields(READER, "ir", {}, "design", call=fake, facts=FACTS)
    assert prompts and "airstrip upgrades in four cities" in prompts[0]


def test_facts_digest_caps_size_and_skips_empty_rows():
    many = [dict(FACTS[0], object_value=f"item {i} " + "x" * 250) for i in range(200)] + [{}, "bad"]
    digest = rs._facts_digest(many, limit=2000)
    assert len(digest) <= 2000 and json.loads(digest)
    assert rs._facts_digest([]) == "[]"


# --- Checklist read reconciliation (R01 rows 3/4/7, R05 security row, v3 Somalia row 1) ---

def test_structured_not_evident_with_evidence_becomes_partly():
    shows = "The PID mentions geospatial analytics and building on the SURP II management information system."
    assert rs.reconcile_read("not_evident", shows=shows, structured=True) == "partly"
    assert rs.reconcile_read("not_evident", shows="No grievance mechanism is described.", structured=True) == "not_evident"


def test_prose_largely_naming_a_material_gap_becomes_partly():
    note = ("Somalia's conflict, climate and displacement cycle is accurately read (Priorities 1 and 2). "
            "The conflict sensitivity asserted in the design is not yet backed by a Risk and Resilience "
            "Assessment, and political economy is named but not analysed. Confirm whether one is planned.")
    assert rs.reconcile_read("largely", note=note) == "partly"
    assert rs.reconcile_read("largely", note="Context is well covered, with no major gaps. Confirm the update date.") == "largely"


def test_prose_not_evident_guards_negated_evidence():
    assert rs.reconcile_read("not_evident", note="Geospatial analytics are mentioned, but no TPM is described.") == "partly"
    assert rs.reconcile_read("not_evident", note="The PID describes no grievance mechanism. Ask for the SEP.") == "not_evident"
    assert rs.reconcile_read("not_evident", note="No grievance mechanism appears. Ask for the SEP.") == "not_evident"


def test_reconcile_never_upgrades():
    assert rs.reconcile_read("partly", note="Everything is covered.") == "partly"
    assert rs.reconcile_read("not_material", note="Lacks nothing.") == "not_material"


def test_normalize_records_adjusted_reads():
    qid = rs.question_id("context", "key") if hasattr(rs, "question_id") else None
    rows = rs.normalize_dd_checklist([{"question_id": qid, "read": "not_evident",
                                       "shows": "Security personnel are mentioned.",
                                       "missing": "No vetting.", "check": "Ask about vetting."}], "key")
    assert rows and rows[0]["read"] == "partly" and rows[0]["read_adjusted_from"] == "not_evident"


def test_checklist_style_issues_counts_v3_style_breaks():
    long = ("Inclusive hiring from the SURP II model gives a tested route to IDP, youth and women's benefits, "
            "yet site selection carries no clan, Federal Member State balance, or security screen at all here. "
            "Confirm whether tenure screening is added.")
    rows = [{"note": long}, {"note": "Short note. Confirm whether it holds."},
            {"note": "Another, leaving gaps. Confirm whether so."}]
    issues = rs.checklist_style_issues(rows)
    assert issues["long_sentences"] >= 1 and issues["ing_riders"] == 1
    assert issues["max_repeated_check_opener"] == 3


def test_prompt_requires_actionable_varied_checks():
    prompt = rs.checklist_prompt_block("td")
    assert "End every note (except not_material)" in prompt
    assert "no more than two of the 7" in prompt
