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
    from app import CLIMATE_NO_FACTS_CHECKLIST_NOTE, CLIMATE_NO_FACTS_NOTICE, climate_review_stage_done_fields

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
