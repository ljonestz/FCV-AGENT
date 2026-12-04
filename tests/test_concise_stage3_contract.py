"""Contract tests for the optional Stage 3 concise FCV readout bundle."""

import copy
import json
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app
from app import extract_priorities


CONCISE_READOUT = {
    "headline": "FCV risks are recognized, but key delivery choices remain unresolved.",
    "overview": " ".join(
        ["The operation faces material access, exclusion, and legitimacy risks."] * 18
    ),
    "strengths": [
        {"title": "Context awareness", "text": "The document identifies the main FCV pressures."},
        {"title": "Community feedback", "text": "The design includes beneficiary feedback channels."},
        {"title": "Adaptive delivery", "text": "Implementation arrangements allow bounded adjustment."},
    ],
    "strengths_transition": "These strengths provide a foundation for the actions below.",
    "priorities_transition": "The priorities move from immediate concept decisions to preparation actions.",
    "closing": "Taken together, these changes would turn contextual awareness into practical design choices. The first decisions belong in the PCN; later detail can follow during preparation.",
}

PROJECT_CYCLE = {
    "primary_label": "At concept stage",
    "primary_text": "Commit the design choice in the PCN.",
    "secondary_label": "During preparation",
    "secondary_text": "Translate the commitment into implementation arrangements.",
}

CONCISE_PRIORITY = {
    "title": "Define access triggers",
    "why": "The unresolved choice affects access, inclusion, and delivery.",
    "how": ["Define the access trigger.", "Document the access response in the implementation arrangements."],
    "suggested_wording": {
        "document_element": "Implementation arrangements",
        "text": "Review access conditions quarterly.",
    },
    "project_cycle": copy.deepcopy(PROJECT_CYCLE),
}

STANDARD_TRANSPORTED_CONCISE_PRIORITY = {
    **CONCISE_PRIORITY,
    "gap": CONCISE_PRIORITY["why"],
}


def _detailed_priority(number: int) -> dict:
    return {
        "number": number,
        "title": f"Priority {number} - access in Bentiu",
        "dimension": "Inclusion",
        "tag": "[S+R]",
        "risk_level": "High",
        "the_gap": "Access arrangements do not yet account for changing conditions in Bentiu.",
        "why_it_matters": "Unclear access decisions can exclude affected groups and weaken trust.",
        "recommendation": "Define an access trigger and document the response in the implementation arrangements.",
        "who_acts": "TTL",
        "when": "During implementation",
        "resources": "Minimal",
        "project_cycle": copy.deepcopy(PROJECT_CYCLE),
        "concise": copy.deepcopy(CONCISE_PRIORITY),
    }


def _payload() -> dict:
    return {
        "fcv_rating": "Adequate",
        "fcv_responsiveness_rating": "Emerging",
        "sensitivity_summary": "The operation recognizes material FCV delivery risks.",
        "responsiveness_summary": "The operation has several adaptive entry points.",
        "risk_exposure": {
            "risks_to": "Conflict conditions may disrupt delivery.",
            "risks_from": "Unequal access may reinforce exclusion.",
        },
        "concise_readout": copy.deepcopy(CONCISE_READOUT),
        "priorities": [_detailed_priority(1), _detailed_priority(2)],
    }


def _wrapped(payload: dict) -> str:
    return (
        "Narrative.\n%%%JSON_START%%%\n"
        + json.dumps(payload)
        + "\n%%%JSON_END%%%"
    )


def _assert_concise_disabled_but_detailed_preserved(result: dict) -> None:
    assert result["error"] is False
    assert len(result["priorities"]) == 2
    assert result["priorities"][0]["the_gap"]
    assert result["priorities"][1]["recommendation"]
    assert result["concise_readout"] is None
    assert all("concise" not in priority for priority in result["priorities"])


def test_complete_bundle_returns_normalized_readout_and_priority_cards():
    result = extract_priorities(_wrapped(_payload()))

    assert result["error"] is False
    assert result["concise_readout"] == CONCISE_READOUT
    assert result["priorities"][0]["concise"] == CONCISE_PRIORITY
    assert result["priorities"][1]["concise"] == CONCISE_PRIORITY
    assert result["priorities"][0]["project_cycle"] == PROJECT_CYCLE


def test_missing_one_priority_concise_uses_deterministic_detail_fallback():
    payload = _payload()
    payload["priorities"][1].pop("concise")
    payload["priorities"][1]["actions"] = [
        {
            "document_element": "PCN",
            "guidance": "Name the access trigger in the PCN.",
            "suggested_language": "The PCN will define the access trigger.",
        },
        {
            "document_element": "Implementation arrangements",
            "guidance": "Assign the response owner for Bentiu.",
            "suggested_language": "The TTL will record the response owner.",
        },
    ]

    result = extract_priorities(_wrapped(payload))

    assert result["error"] is False
    assert result["concise_readout"] == CONCISE_READOUT
    fallback = result["priorities"][1]["concise"]
    assert fallback["title"] == app._normalize_concise_title(payload["priorities"][1]["title"])
    assert fallback["why"] == payload["priorities"][1]["why_it_matters"]
    assert fallback["how"] == [
        "Name the access trigger in the PCN.",
        "Assign the response owner for Bentiu.",
    ]
    assert fallback["suggested_wording"] == {
        "document_element": "PCN",
        "text": "The PCN will define the access trigger.",
    }
    assert fallback["project_cycle"] == PROJECT_CYCLE


def test_concise_bundle_requires_grounded_narrative_bridges():
    for field in ("strengths_transition", "priorities_transition", "closing"):
        payload = _payload()
        payload["concise_readout"].pop(field)

        result = extract_priorities(_wrapped(payload))

        assert result["concise_readout"] is None
        assert all("concise" not in priority for priority in result["priorities"])


def _add_detailed_actions(priority: dict) -> None:
    priority["actions"] = [
        {
            "document_element": "PCN",
            "guidance": "Name the access trigger in the PCN.",
            "suggested_language": "The PCN will define the access trigger.",
        },
        {
            "document_element": "Implementation arrangements",
            "guidance": "Assign the response owner for Bentiu.",
            "suggested_language": "The TTL will record the response owner.",
        },
    ]

@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(
            lambda payload: payload["concise_readout"].update({"overview": "Too short."}),
            id="overview-below-150-words",
        ),
        pytest.param(
            lambda payload: payload["concise_readout"].update(
                {"overview": " ".join(["word"] * 201)}
            ),
            id="overview-above-200-words",
        ),
        pytest.param(
            lambda payload: payload["concise_readout"].update(
                {"strengths": copy.deepcopy(CONCISE_READOUT["strengths"][:2])}
            ),
            id="fewer-than-three-strengths",
        ),
        pytest.param(
            lambda payload: payload.update({"concise_readout": ["not", "an", "object"]}),
            id="readout-not-an-object",
        ),
    ],
)
def test_invalid_concise_bundle_is_disabled_atomically(mutate):
    payload = _payload()
    mutate(payload)

    result = extract_priorities(_wrapped(payload))

    _assert_concise_disabled_but_detailed_preserved(result)


@pytest.mark.parametrize("missing_rating", ["fcv_rating", "fcv_responsiveness_rating"])
def test_both_fcv_ratings_are_required_for_concise_bundle(missing_rating):
    payload = _payload()
    payload.pop(missing_rating)

    result = extract_priorities(_wrapped(payload))

    _assert_concise_disabled_but_detailed_preserved(result)


def test_optional_wording_and_secondary_lifecycle_fields_normalize_to_empty_strings():
    payload = _payload()
    for priority in payload["priorities"]:
        priority["project_cycle"].pop("secondary_label")
        priority["project_cycle"].pop("secondary_text")
        priority["concise"].pop("suggested_wording")
        priority["concise"]["project_cycle"].pop("secondary_label")
        priority["concise"]["project_cycle"].pop("secondary_text")

    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    for priority in result["priorities"]:
        concise = priority["concise"]
        assert concise["suggested_wording"] == {
            "document_element": "",
            "text": "",
        }
        assert concise["project_cycle"]["secondary_label"] == ""
        assert concise["project_cycle"]["secondary_text"] == ""


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("fcv_rating", None, id="null-sensitivity-rating"),
        pytest.param(
            "fcv_responsiveness_rating",
            ["Emerging"],
            id="list-responsiveness-rating",
        ),
    ],
)
def test_non_string_or_null_fcv_ratings_disable_concise_bundle(field, value):
    payload = _payload()
    payload[field] = value

    result = extract_priorities(_wrapped(payload))

    assert result["error"] is False
    assert len(result["priorities"]) == 2
    assert result[field] == str(value).strip()
    assert result["concise_readout"] is None
    assert all("concise" not in priority for priority in result["priorities"])


@pytest.mark.parametrize("include_valid", [False, True], ids=["only-invalid", "valid-plus-invalid"])
def test_non_object_raw_priority_disables_concise_bundle(include_valid):
    payload = _payload()
    valid_priority = payload["priorities"][0]
    payload["priorities"] = [valid_priority, None] if include_valid else [None]

    result = extract_priorities(_wrapped(payload))

    if not include_valid:
        # 2026-11-17: an all-malformed list is a recoverable failure, never a silent empty success.
        assert result["error"] is True and result["parse_failure"] == "malformed"
        assert result["priorities"] == [] and result["concise_readout"] is None
        return
    assert result["error"] is False
    assert len(result["priorities"]) == 1
    assert result["concise_readout"] is None
    assert all("concise" not in priority for priority in result["priorities"])

@pytest.mark.parametrize(
    ("doc_type", "temporal_context", "review_mode", "expected_label"),
    [
        ("PCN", {"processing_track": "standard"}, "design", "Commit in the PCN"),
        ("PCN", {"processing_track": "consolidated_condensed"}, "design", "Resolve by Decision Review"),
        ("PAD", {}, "design", "Resolve before the review gate"),
        ("PID", {}, "design", "Resolve before the review gate"),
        ("ISR", {}, "implementation", "Address during implementation"),
        ("Additional Financing", {}, "implementation", "Include in the current package"),
        ("Restructuring Paper", {}, "implementation", "Include in the current package"),
        ("Unknown", {}, "design", "When to address"),
    ],
)
def test_concise_lifecycle_context_matches_review_stage(
    doc_type, temporal_context, review_mode, expected_label
):
    text = app.build_concise_lifecycle_context(doc_type, temporal_context, review_mode)
    assert expected_label in text


@pytest.mark.parametrize("review_mode", ["design", "implementation"])
def test_core_stage3_prompt_gets_concise_contract_for_every_review(review_mode):
    prompt = app.append_core_concise_stage3_contract(
        "BASE", "PCN", {"processing_track": "standard"}, review_mode, []
    )
    assert prompt.startswith("BASE")
    assert '"concise_readout"' in prompt
    assert '"concise"' in prompt


def test_active_lens_default_stage3_prompt_does_not_gain_concise_schema():
    prompt = app.append_core_concise_stage3_contract(
        app.DEFAULT_PROMPTS["3"],
        "PID",
        {"processing_track": "standard"},
        "design",
        [{"id": "agriculture"}],
    )
    assert '"concise_readout"' not in prompt


def test_active_lens_stage3_prompt_is_unchanged():
    prompt = app.append_core_concise_stage3_contract(
        "BASE", "PCN", {"processing_track": "standard"}, "design", [{"id": "climate"}]
    )
    assert prompt == "BASE"


def test_concise_contract_preserves_detail_and_covers_overall_assessment():
    contract = app.CONCISE_STAGE3_OUTPUT_CONTRACT
    assert "same analysis and same json block" in contract.lower()
    assert "detailed findings" in contract.lower()
    assert "both FCV ratings" in contract
    assert "priority count, order, and actions" in contract
    assert "150-200 word" in contract
    for required in (
        "headline judgment",
        "review-stage context",
        "principal FCV exposure",
        "two-way risk",
        "sensitivity versus responsiveness",
        "strongest feature",
        "most consequential gap",
        "bottom-line implication",
        "exactly 3",
    ):
        assert required in contract
    assert "Do not generate advisory" in contract
    assert "OUTPUT ORDER OVERRIDE" in contract
    assert "Start the response with %%%JSON_START%%%" in contract
    assert "before any preamble or narrative" in contract
    assert "After %%%JSON_END%%%, write the full detailed Recommendations Note" in contract
    assert "overrides any earlier instruction" in contract
    assert "number of `concise` objects must equal the number of priority objects" in contract
    assert "Never attach `concise` only to the final priority" in contract
    assert (
        "If you emit `concise_readout`, all fields shown below are required"
        in contract
    )
    assert "Add these optional fields" not in contract


@pytest.mark.parametrize(
    "prompt_key,review_mode,doc_type",
    [("3", "design", "PID"), ("impl_3", "implementation", "ISR")],
)
def test_rendered_core_stage3_schema_contains_concise_fields(
    prompt_key, review_mode, doc_type
):
    rendered = app.DEFAULT_PROMPTS[prompt_key].format(
        doc_type=doc_type,
        instrument_guidance="Instrument guidance",
        minimum_reference_set="Minimum references",
        playbook_guidance="Playbook guidance",
        process_guidance="Process guidance",
        regime_header="Regime header",
        seash_gender_card_guidance="SEA/SH guidance",
        temporal_guardrail="Temporal guardrail",
        timing_emphasis="Timing",
    )
    prompt = app.append_core_concise_stage3_contract(
        rendered,
        doc_type,
        {"processing_track": "standard"},
        review_mode,
        [],
    )

    assert '  "concise_readout": {' in prompt
    assert '      "concise": {' in prompt
    assert '"project_cycle": {' in prompt
    assert '"strengths_transition"' in prompt
    assert "must come AFTER all narrative text" not in prompt
    assert "present at the end" not in prompt
def test_default_stage3_json_schema_embeds_concise_fields():
    prompt = app.append_core_concise_stage3_contract(
        app.DEFAULT_PROMPTS["3"],
        "PID",
        {"processing_track": "standard"},
        "design",
        [],
    )
    schema = next(
        segment.split("%%%JSON_END%%%", 1)[0]
        for segment in prompt.split("%%%JSON_START%%%")[1:]
        if '"priorities"' in segment
    )

    assert '"concise_readout"' in schema
    assert '"concise":' in schema
    assert '"project_cycle":' in schema
    assert '"priority_scope": "Not identified"' in schema
    assert schema.index('"concise_readout"') < schema.index('"priorities"')
    assert "must come AFTER all narrative text" not in prompt
    assert "present at the end" not in prompt
    assert (
        '"secondary_text": "Optional follow-on step"\n        }\n'
        '      }\n    }}}}'
    ) in schema


def test_stage3_prompt_contract_is_wired_to_both_workflows():
    source = open(app.__file__, encoding="utf-8").read()
    assert source.count("append_core_concise_stage3_contract(") == 3


def _decode_sse(response):
    return [
        json.loads(chunk[6:])
        for chunk in response.get_data(as_text=True).split("\n\n")
        if chunk.startswith("data: ")
    ]


def test_step_by_step_completion_payload_transports_concise_bundle(monkeypatch):
    raw = _wrapped(_payload())

    def fake_stream(_messages, _max_tokens, _stage, **_kwargs):
        _kwargs["run_state"].result = raw
        _kwargs["run_state"].stop_reason = "end_turn"
        yield 'data: {"chunk": "stage3"}\n\n'

    monkeypatch.setattr(app, "_stream_stage", fake_stream)
    response = app.app.test_client().post("/api/run-stage", json={
        "stage": 3,
        "active_lenses": [],
        "review_mode": "design",
        "history": [{"role": "assistant", "content": "Stage 2 analysis."}],
        "document_type": "PAD",
        "doc_type": "PAD",
        "instrument_type": "IPF",
        "temporal_context": {},
        "regime_context": {},
    })

    done = next(event for event in _decode_sse(response) if event.get("done"))
    assert done["concise_readout"] == CONCISE_READOUT
    assert done["priorities"][0]["concise"] == STANDARD_TRANSPORTED_CONCISE_PRIORITY


def test_step_by_step_uses_effective_doc_type_for_priority_scope(monkeypatch):
    payload = _payload()
    payload["priorities"][0]["priority_scope"] = "mid-cycle"
    raw = _wrapped(payload)

    def fake_stream(_messages, _max_tokens, _stage, **_kwargs):
        _kwargs["run_state"].result = raw
        _kwargs["run_state"].stop_reason = "end_turn"
        yield 'data: {"chunk": "stage3"}\n\n'

    monkeypatch.setattr(app, "_stream_stage", fake_stream)
    response = app.app.test_client().post("/api/run-stage", json={
        "stage": 3,
        "active_lenses": [],
        "review_mode": "design",
        "history": [{"role": "assistant", "content": "Stage 2 analysis."}],
        "doc_type": "AF",
        "instrument_type": "IPF",
        "temporal_context": {},
        "regime_context": {},
    })

    done = next(event for event in _decode_sse(response) if event.get("done"))
    assert done["priorities"][0]["priority_scope"] == "mid-cycle"


def test_step_by_step_completion_payload_preserves_detail_on_invalid_bundle(monkeypatch):
    payload = _payload()
    payload["concise_readout"]["overview"] = "Too short."
    raw = _wrapped(payload)

    def fake_stream(_messages, _max_tokens, _stage, **_kwargs):
        _kwargs["run_state"].result = raw
        _kwargs["run_state"].stop_reason = "end_turn"
        yield 'data: {"chunk": "stage3"}\n\n'

    monkeypatch.setattr(app, "_stream_stage", fake_stream)
    response = app.app.test_client().post("/api/run-stage", json={
        "stage": 3,
        "active_lenses": [],
        "review_mode": "design",
        "history": [{"role": "assistant", "content": "Stage 2 analysis."}],
        "document_type": "PAD",
        "doc_type": "PAD",
        "instrument_type": "IPF",
        "temporal_context": {},
        "regime_context": {},
    })

    done = next(event for event in _decode_sse(response) if event.get("done"))
    assert done["concise_readout"] is None
    assert done["priorities"][0]["the_gap"]
    assert done["fcv_rating"] == payload["fcv_rating"]
    assert done["fcv_responsiveness_rating"] == payload["fcv_responsiveness_rating"]


@pytest.mark.parametrize("valid_bundle", [True, False], ids=["valid", "invalid"])
def test_express_completion_payload_transports_concise_bundle(monkeypatch, valid_bundle):
    payload = _payload()
    if not valid_bundle:
        payload["concise_readout"]["overview"] = "Too short."
    raw = _wrapped(payload)

    def fake_stream(_messages, _max_tokens, stage, **_kwargs):
        _kwargs["run_state"].result = (
            "Stage 1 project extraction."
            if stage == 1
            else "Stage 2 assessment."
            if stage == 2
            else raw
        )
        _kwargs["run_state"].stop_reason = "end_turn"
        yield 'data: {"chunk": "stage"}\n\n'

    def fake_research(*_args, **_kwargs):
        yield {"result": {
            "core_brief": "Compact FCV research.",
            "climate_research": {},
            "lens_context_sources": [],
            "climate_grounding": {},
        }}

    monkeypatch.setattr(app, "_stream_stage", fake_stream)
    monkeypatch.setattr(app, "_iter_stage1_research", fake_research)
    monkeypatch.setattr(app, "extract_country_name", lambda *_args: "Exampleland")
    monkeypatch.setattr(app, "extract_sector_name", lambda *_args: "Transport")
    monkeypatch.setattr(app, "get_fast_client", lambda: object())
    monkeypatch.setattr(app, "extract_instrument_type", lambda _text: "IPF")
    monkeypatch.setattr(app, "extract_temporal_context", lambda _text: {})
    monkeypatch.setattr(app, "extract_regime_context", lambda _text, _instrument: {})
    monkeypatch.setattr(app, "extract_country_classification", lambda _text: {"category": "General"})
    monkeypatch.setattr(app, "extract_context_flags", lambda _text: {})
    monkeypatch.setattr(app, "extract_sector_context", lambda _text: {"primary_sector": "Transport"})
    monkeypatch.setattr(app, "extract_change_types", lambda _text: [])
    monkeypatch.setattr(app, "extract_prior_actions", lambda _text: [])
    monkeypatch.setattr(app, "extract_dlis", lambda _text: [])
    monkeypatch.setattr(app, "extract_country_set", lambda _text: {"is_multi_country": False})
    monkeypatch.setattr(app, "extract_mpa_context", lambda _text: {"is_mpa": False})
    monkeypatch.setattr(app, "extract_lens_evidence", lambda *_args: {})

    response = app.app.test_client().post("/api/run-express", json={
        "active_lenses": [],
        "review_mode": "design",
        "document_type": "PAD",
        "instrument_type": "IPF",
        "documents": [{
            "name": "PAD.txt",
            "type": "text",
            "docRole": "primary",
            "content": "Named transport project activities. " * 10,
        }],
    })

    done = next(
        event for event in _decode_sse(response) if event.get("stage_done") == 3
    )
    if valid_bundle:
        assert done["concise_readout"] == CONCISE_READOUT
        assert done["priorities"][0]["concise"] == STANDARD_TRANSPORTED_CONCISE_PRIORITY
    else:
        assert done["concise_readout"] is None
        assert done["priorities"][0]["the_gap"]
        assert done["fcv_rating"] == payload["fcv_rating"]
        assert done["fcv_responsiveness_rating"] == payload["fcv_responsiveness_rating"]


def _extract_js_function(source: str, name: str) -> str:
    marker = f"function {name}("
    start = source.find(marker)
    assert start >= 0, f"Missing JS helper {name}()"
    brace = source.find("{", start)
    depth = 0
    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise AssertionError(f"Unterminated JS helper {name}()")


def test_frontend_declares_concise_state_and_capability_gate():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()

    for expected in (
        "let stageConciseReadout",
        "function supportsConciseStage3View(",
    ):
        assert expected in source


def test_frontend_rejects_incomplete_saved_readout():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    supports = _extract_js_function(source, "supportsConciseStage3View")
    script = f"""
let activeLenses=[];
let stageThreePriorities={json.dumps(_payload()["priorities"])};
let stageConciseReadout={json.dumps(CONCISE_READOUT)};
{supports}
if(!supportsConciseStage3View())throw new Error('rejected a complete saved readout');
for(const field of ['strengths_transition','priorities_transition','closing']){{
  const missing={{...stageConciseReadout}};
  delete missing[field];
  stageConciseReadout=missing;
  if(supportsConciseStage3View())throw new Error('accepted saved readout missing '+field);
  stageConciseReadout={{...missing,[field]:'   '}};
  if(supportsConciseStage3View())throw new Error('accepted saved readout blank '+field);
  stageConciseReadout={json.dumps(CONCISE_READOUT)};
}}
stageConciseReadout=null;
if(supportsConciseStage3View())throw new Error('accepted a missing readout');
"""
    result = subprocess.run(
        ["node", "-e", script], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


def test_concise_readout_persists_with_priorities_and_restores():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    express_store = _extract_js_function(source, "epSafeStore")
    save_session = _extract_js_function(source, "saveSession")
    load_session = _extract_js_function(source, "loadSession")

    for block in (express_store, save_session):
        assert "stageConciseReadout" in block
        assert "stageThreePriorities" in block
        assert "fcvRating" in block
        assert "fcvResponsivenessRating" in block

    express_restore = source[source.index("const savedLensState="):source.index("// Partial state:")]
    assert "stageConciseReadout=savedLensState.stageConciseReadout||null" in express_restore
    assert "stageThreePriorities=Array.isArray(savedLensState.stageThreePriorities)" in express_restore
    assert "fcvRating=savedLensState.fcvRating||''" in express_restore
    assert "fcvResponsivenessRating=savedLensState.fcvResponsivenessRating||''" in express_restore
    assert "if(hasSavedStage3Output&&isRestorableExpressStage3Output(outputs[3]))" in express_restore
    assert "if(outputs[3]&&climateVerifiedAssessment&&climateVerifiedReader)" not in express_restore

    assert "stageConciseReadout = state.stageConciseReadout || null" in load_session
    assert "stageThreePriorities = Array.isArray(state.stageThreePriorities)" in load_session
    assert "fcvRating = state.fcvRating || ''" in load_session
    assert "fcvResponsivenessRating = state.fcvResponsivenessRating || ''" in load_session

    reset = _extract_js_function(source, "reset")
    for expected in (
        "stageThreePriorities=[]",
        "stageConciseReadout=null",
        "fcvRating=''",
        "fcvResponsivenessRating=''",
    ):
        assert expected in reset


def test_downloads_remain_detailed_only():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    exports = "\n".join(
        _extract_js_function(source, name)
        for name in ("downloadReport", "downloadHTML")
    )
    for forbidden in (
        "renderNormalFcvSummary",
        "renderClimateVerifiedSummary",
        "renderSummaryPriorityAccordion",
    ):
        assert forbidden not in exports
    # 2026-12-04 review: the Word close reads the concise readout, so the payload carries it as data only.
    assert "concise_readout: (stageConciseReadout && typeof stageConciseReadout === 'object')" in exports
    assert "buildNormalReadout(stageOutputs[3]||'',true,_briefHtml)" in exports  # readout carries the advisory
    assert "review_mode: reviewMode || 'design'" in exports


def test_concise_cycle_mismatch_uses_canonical_priority_fallback():
    payload = _payload()
    priority = payload["priorities"][1]
    _add_detailed_actions(priority)
    priority["concise"]["project_cycle"]["primary_text"] = "Different timing."
    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    assert result["priorities"][1]["concise"]["project_cycle"] == PROJECT_CYCLE


def test_malformed_one_priority_concise_uses_deterministic_detail_fallback():
    payload = _payload()
    priority = payload["priorities"][1]
    _add_detailed_actions(priority)
    priority["concise"]["how"] = ["Only one action"]
    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    assert result["priorities"][1]["concise"]["how"] == [
        "Name the access trigger in the PCN.", "Assign the response owner for Bentiu."
    ]


def test_fallback_uses_first_guidance_bearing_action_for_suggested_wording():
    payload = _payload()
    priority = payload["priorities"][1]
    priority["actions"] = [
        {"document_element": "", "guidance": "", "suggested_language": ""},
        {
            "document_element": "PCN",
            "guidance": "Name the access trigger in the PCN.",
            "suggested_language": "The PCN will define the access trigger.",
        },
        {
            "document_element": "Implementation arrangements",
            "guidance": "Assign the response owner for Bentiu.",
            "suggested_language": "The TTL will record the response owner.",
        },
    ]
    priority["concise"]["how"] = ["Only one action"]

    result = extract_priorities(_wrapped(payload))

    fallback = result["priorities"][1]["concise"]
    assert fallback["how"] == [
        "Name the access trigger in the PCN.",
        "Assign the response owner for Bentiu.",
    ]
    assert fallback["suggested_wording"] == {
        "document_element": "PCN",
        "text": "The PCN will define the access trigger.",
    }


def test_invalid_canonical_project_cycle_keeps_detailed_but_disables_summary():
    payload = _payload()
    payload["priorities"][0]["project_cycle"]["primary_text"] = ""
    result = extract_priorities(_wrapped(payload))

    _assert_concise_disabled_but_detailed_preserved(result)
    assert result["priorities"][0]["project_cycle"] is None


def test_semantically_ungrounded_concise_card_uses_deterministic_detail_fallback():
    payload = _payload()
    priority = payload["priorities"][1]
    _add_detailed_actions(priority)
    priority["concise"] = {
        "title": "Create a procurement safeguard in Juba",
        "why": "The unrelated procurement arrangement needs a new control.",
        "how": [
            "Create a procurement committee.",
            "Approve the unrelated safeguard before implementation.",
        ],
        "suggested_wording": {
            "document_element": "Procurement section",
            "text": "The procurement committee will approve all purchases.",
        },
        "project_cycle": copy.deepcopy(PROJECT_CYCLE),
    }

    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    fallback = result["priorities"][1]["concise"]
    assert fallback["title"] == app._normalize_concise_title(priority["title"])
    assert fallback["how"] == [
        "Name the access trigger in the PCN.",
        "Assign the response owner for Bentiu.",
    ]


def test_semantically_contradictory_concise_card_uses_deterministic_detail_fallback():
    payload = _payload()
    priority = payload["priorities"][1]
    _add_detailed_actions(priority)
    priority["concise"] = {
        "title": "Access is already covered",
        "why": "Access in Bentiu is already fully addressed and needs no further action.",
        "how": [
            "Proceed without changing the access arrangements.",
            "Close the issue as resolved.",
        ],
        "suggested_wording": {"document_element": "", "text": ""},
        "project_cycle": copy.deepcopy(PROJECT_CYCLE),
    }

    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    assert result["priorities"][1]["concise"]["title"] == app._normalize_concise_title(priority["title"])


def test_legitimate_concise_paraphrase_is_preserved():
    payload = _payload()
    priority = payload["priorities"][1]
    _add_detailed_actions(priority)
    priority["concise"] = {
        "title": "Protect access in Bentiu",
        "why": "Clear access decisions help keep delivery inclusive in Bentiu.",
        "how": [
            "Set an access trigger for Bentiu.",
            "Record the response owner in the implementation arrangements.",
        ],
        "suggested_wording": {
            "document_element": "Implementation arrangements",
            "text": "The project will record an access trigger for Bentiu.",
        },
        "project_cycle": copy.deepcopy(PROJECT_CYCLE),
    }

    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    assert result["priorities"][1]["concise"]["title"] == "Protect access in Bentiu"


def test_one_action_concise_fallback_preserves_summary_when_detail_is_valid():
    payload = _payload()
    priority = payload["priorities"][1]
    priority.pop("concise")
    priority["actions"] = [{
        "document_element": "PCN",
        "guidance": "Name the access trigger in the PCN.",
        "suggested_language": "The PCN will define the access trigger.",
    }]

    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    assert result["priorities"][1]["concise"]["how"] == [
        "Name the access trigger in the PCN."
    ]


def test_pcn_cannot_carry_mid_cycle_project_cycle_semantics():
    payload = _payload()
    cycle = {
        "primary_label": "Mid-cycle review",
        "primary_text": "Revise the approved financing package.",
        "secondary_label": "Restructuring paper",
        "secondary_text": "Track the approved change through implementation.",
    }
    for priority in payload["priorities"]:
        priority["project_cycle"] = copy.deepcopy(cycle)
        priority["concise"]["project_cycle"] = copy.deepcopy(cycle)

    result = extract_priorities(_wrapped(payload), document_type="PCN")

    assert all(priority["project_cycle"] is None for priority in result["priorities"])
    assert result["concise_readout"] is None


def test_mid_cycle_watch_is_cleared_for_non_mid_cycle_document_type():
    payload = _payload()
    payload["mid_cycle_watch"] = ["Review the change package during implementation."]

    result = extract_priorities(_wrapped(payload), document_type="PAD")

    assert result["mid_cycle_watch"] == []


def test_generic_delivery_overlap_does_not_align_concise_card():
    payload = _payload()
    priority = payload["priorities"][1]
    _add_detailed_actions(priority)
    priority["the_gap"] = "Delivery remains inconsistent for affected groups."
    priority["concise"] = {
        "title": "Improve delivery",
        "why": "Delivery needs attention.",
        "how": ["Improve delivery.", "Monitor delivery."],
        "suggested_wording": {
            "document_element": "Delivery section",
            "text": "Delivery will improve.",
        },
        "project_cycle": copy.deepcopy(PROJECT_CYCLE),
    }

    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    assert result["priorities"][1]["concise"]["title"] == app._normalize_concise_title(priority["title"])


def test_empty_detailed_evidence_cannot_align_concise_card():
    payload = _payload()
    priority = payload["priorities"][1]
    for field in (
        "title",
        "the_gap",
        "why_it_matters",
        "recommendation",
        "who_acts",
        "when",
        "resources",
    ):
        priority[field] = ""
    priority["actions"] = []

    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] is None
    assert all("concise" not in item for item in result["priorities"])


def test_pcn_rejects_primary_implementation_and_next_review_lifecycle():
    payload = _payload()
    cycle = {
        "primary_label": "During implementation",
        "primary_text": "Monitor delivery during implementation.",
        "secondary_label": "Next review",
        "secondary_text": "Reassess the operation at the next review.",
    }
    for priority in payload["priorities"]:
        priority["project_cycle"] = copy.deepcopy(cycle)
        priority["concise"]["project_cycle"] = copy.deepcopy(cycle)

    result = extract_priorities(_wrapped(payload), document_type="PCN")

    assert all(priority["project_cycle"] is None for priority in result["priorities"])
    assert result["concise_readout"] is None


def test_pcn_accepts_concept_stage_project_approval_wording():
    payload = _payload()
    cycle = {
        "primary_label": "Before appraisal",
        "primary_text": "Confirm the approved project approach before project approval in the PCN.",
        "secondary_label": "During preparation",
        "secondary_text": "Translate the choice into current design arrangements.",
    }
    for priority in payload["priorities"]:
        priority["project_cycle"] = copy.deepcopy(cycle)
        priority["concise"]["project_cycle"] = copy.deepcopy(cycle)

    result = extract_priorities(_wrapped(payload), document_type="PCN")

    assert all(priority["project_cycle"] == cycle for priority in result["priorities"])
    assert result["concise_readout"] == CONCISE_READOUT


def test_pcn_rejects_unclassified_post_design_primary_phase():
    payload = _payload()
    cycle = {
        "primary_label": "At completion",
        "primary_text": "Confirm the final results after completion.",
        "secondary_label": "After launch",
        "secondary_text": "Review the operation after launch.",
    }
    for priority in payload["priorities"]:
        priority["project_cycle"] = copy.deepcopy(cycle)
        priority["concise"]["project_cycle"] = copy.deepcopy(cycle)

    result = extract_priorities(_wrapped(payload), document_type="PCN")

    assert all(priority["project_cycle"] is None for priority in result["priorities"])
    assert result["concise_readout"] is None


@pytest.mark.parametrize(
    ("primary_label", "primary_text", "secondary_label", "expected_valid"),
    [
        (
            "At concept stage",
            "Later supervision and the next review are mentioned only as follow-on context.",
            "",
            True,
        ),
        (
            "At completion",
            "Use the current document framing for the design decision.",
            "",
            False,
        ),
        (
            "After board approval",
            "The concept-stage record is still the current design.",
            "",
            False,
        ),
        (
            "At concept stage",
            "Keep the primary concept decision in view.",
            "After launch",
            True,
        ),
        (
            "Project preparation",
            "The project preparation phase records the design choice.",
            "",
            True,
        ),
        (
            "Unclassified phase",
            "At concept stage, confirm the design choice.",
            "",
            False,
        ),
    ],
)
def test_primary_lifecycle_classification_uses_label_only(
    primary_label, primary_text, secondary_label, expected_valid
):
    payload = _payload()
    cycle = {
        "primary_label": primary_label,
        "primary_text": primary_text,
        "secondary_label": secondary_label,
        "secondary_text": "Follow-on implementation detail." if secondary_label else "",
    }
    for priority in payload["priorities"]:
        priority["project_cycle"] = copy.deepcopy(cycle)
        priority["concise"]["project_cycle"] = copy.deepcopy(cycle)

    result = extract_priorities(_wrapped(payload), document_type="PCN")

    if expected_valid:
        assert all(priority["project_cycle"] == cycle for priority in result["priorities"])
        assert result["concise_readout"] == CONCISE_READOUT
    else:
        assert all(priority["project_cycle"] is None for priority in result["priorities"])
        assert result["concise_readout"] is None


@pytest.mark.parametrize(
    ("doc_type", "processing_track", "primary_label", "prompt_label"),
    [
        ("PCN", "standard", "Commit in the PCN", "Commit in the PCN"),
        (
            "PCN",
            "consolidated_condensed",
            "Resolve by Decision Review",
            "Resolve by Decision Review",
        ),
        (
            "PID",
            "standard",
            "Resolve before the review gate",
            "Resolve before the review gate",
        ),
        (
            "PAD",
            "standard",
            "Resolve before the review gate",
            "Resolve before the review gate",
        ),
        (
            "PID",
            "standard",
            "Before the review gate",
            "Resolve before the review gate",
        ),
        (
            "PAD",
            "standard",
            "Before the review gate",
            "Resolve before the review gate",
        ),
    ],
)
def test_production_lifecycle_primary_labels_align_with_contract(
    doc_type, processing_track, primary_label, prompt_label
):
    prompt = app.build_concise_lifecycle_context(
        doc_type, {"processing_track": processing_track}, "design"
    )
    assert prompt_label in prompt

    payload = _payload()
    cycle = {
        "primary_label": primary_label,
        "primary_text": "Record the design commitment in the current document.",
        "secondary_label": "",
        "secondary_text": "",
    }
    for priority in payload["priorities"]:
        priority["project_cycle"] = copy.deepcopy(cycle)
        priority["concise"]["project_cycle"] = copy.deepcopy(cycle)

    result = extract_priorities(_wrapped(payload), document_type=doc_type)

    assert all(priority["project_cycle"] == cycle for priority in result["priorities"])
    assert result["concise_readout"] == CONCISE_READOUT

CONCISE_RANK_SEPARATORS = [
    pytest.param("-", id="hyphen"),
    pytest.param(":", id="colon"),
    pytest.param(".", id="period"),
    pytest.param("\u00b7", id="middle-dot"),
    pytest.param("\u2013", id="en-dash"),
    pytest.param("\u2014", id="em-dash"),
    pytest.param("\u2022", id="bullet"),
]


@pytest.mark.parametrize("separator", CONCISE_RANK_SEPARATORS)
def test_model_concise_title_strips_rank_prefix_without_touching_detailed_title(
    separator,
):
    payload = _payload()
    detailed_title = payload["priorities"][0]["title"]
    payload["priorities"][0]["concise"]["title"] = (
        f"Priority 3 {separator} Define access triggers"
    )

    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    assert result["priorities"][0]["concise"]["title"] == "Define access triggers"
    assert result["priorities"][0]["title"] == detailed_title
    assert app._normalize_concise_title(f"Priority 3 {separator}") == (
        f"Priority 3 {separator}"
    )


@pytest.mark.parametrize("separator", CONCISE_RANK_SEPARATORS)
def test_fallback_concise_title_strips_rank_prefix_without_touching_detailed_title(
    separator,
):
    payload = _payload()
    priority = payload["priorities"][1]
    _add_detailed_actions(priority)
    priority.pop("concise")
    priority["title"] = f"Priority 3 {separator} Access in Bentiu"

    result = extract_priorities(_wrapped(payload))

    assert result["concise_readout"] == CONCISE_READOUT
    assert result["priorities"][1]["concise"]["title"] == "Access in Bentiu"
    assert result["priorities"][1]["title"] == priority["title"]


def test_normal_fcv_watch_groups_are_applicable_stable_deduplicated_and_escaped():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    helpers = "\n".join(_extract_js_function(source, name) for name in ("normalFcvWatchGroups", "renderNormalFcvWatchBody"))
    script = f"""
const esc=value=>String(value??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const md=value=>esc(value);
const stripWatchHeading=value=>value;
{helpers}
const groups=normalFcvWatchGroups({{
  doc_type:'AF', instrument_type:'IPF', country_scope:'multi',
  mid_cycle_watch:['  Access <script>alert(1)</script>.  ', 'access <script>alert(1)</script>'],
  regional_watch:['Regional coordination matters', 'Regional coordination matters!'],
  dpf_watch:['Must not appear'], p4r_watch:['Must not appear'],
  horizon_considerations:'Longer-term resilience should stay in view.'
}});
if(groups.length!==3)throw new Error('expected three applicable groups: '+JSON.stringify(groups));
if(groups[0].label!=='Mid-cycle changes')throw new Error('wrong AF label');
if(groups[1].label!=='Regional or multi-country delivery')throw new Error('wrong regional label');
if(groups[2].label!=='Longer-term considerations')throw new Error('wrong horizon label');
if(groups[0].items.length!==1||groups[1].items.length!==1)throw new Error('stable dedup failed: '+JSON.stringify(groups));
const html=renderNormalFcvWatchBody({{doc_type:'AF',country_scope:'multi',mid_cycle_watch:['Access <b>risk</b>'],regional_watch:['Regional coordination']}});
if(!html.includes('Mid-cycle changes')||!html.includes('Regional or multi-country delivery'))throw new Error('missing group labels: '+html);
if(html.includes('<b>risk</b>')||!html.includes('Access &lt;b&gt;risk&lt;/b&gt;'))throw new Error('watch HTML was not escaped: '+html);
"""
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    ("context", "expected_label", "forbidden_label"),
    [
        ({"doc_type": "PAD", "instrument_type": "IPF", "mid_cycle_watch": ["AF only"]}, "", "Mid-cycle changes"),
        ({"doc_type": "PAD", "instrument_type": "DPO", "dpf_watch": ["Policy action"]}, "DPF policy actions", "PforR delivery"),
        ({"doc_type": "PAD", "instrument_type": "P4R", "p4r_watch": ["DLI delivery"]}, "PforR delivery", "DPF policy actions"),
        ({"doc_type": "PAD", "instrument_type": "IPF", "country_scope": "regional", "regional_watch": ["Spillover"]}, "Regional or multi-country delivery", "Mid-cycle changes"),
    ],
)
def test_normal_fcv_watch_groups_apply_only_to_the_matching_route(context, expected_label, forbidden_label):
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    helper = _extract_js_function(source, "normalFcvWatchGroups")
    script = f"""
{helper}
const groups=normalFcvWatchGroups({json.dumps(context)});
const labels=groups.map(group=>group.label);
if({json.dumps(expected_label)} && !labels.includes({json.dumps(expected_label)}))throw new Error('missing '+{json.dumps(expected_label)}+': '+labels);
if(labels.includes({json.dumps(forbidden_label)}))throw new Error('inapplicable '+{json.dumps(forbidden_label)}+': '+labels);
"""
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr


def test_normal_fcv_watch_section_follows_priorities_without_guidance_or_deeper_refs():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    module = open(os.path.join(os.path.dirname(app.__file__), "static", "fcv_readout.js"), encoding="utf-8").read()
    helpers = "\n".join(_extract_js_function(source, name) for name in ("normalFcvWatchGroups", "renderNormalFcvWatchBody"))
    script = f"""
const window={{}};
{module}
const esc=value=>String(value??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const md=value=>esc(value);
const stripWatchHeading=value=>value;
let docType='AF',instrumentType='IPF',countryScope='single';
let midCycleWatch=['Check access <i>triggers</i>.']; let dpfWatch=[]; let p4rWatch=[]; let regionalWatch=[]; let horizonConsiderations='';
{helpers}
const api=window.FcvReadout.create({{esc,md,boldFirst:esc}});
const html=api.renderNormal({{
  stage3Markdown:'', fcvRating:'Adequate', fcvResponsivenessRating:'Low',
  priorities:{json.dumps(_payload()["priorities"])}, watchHtml:renderNormalFcvWatchBody()
}});
const order=['Priority Actions for the Task Team','Watch List for Supervision'];
if(html.indexOf(order[0])<0||html.indexOf(order[1])<0)throw new Error('missing order marker: '+html);
if(!(html.indexOf(order[0])<html.indexOf(order[1])))throw new Error('watch section order changed: '+html);
const watch=html.slice(html.indexOf(order[1]));
if(!watch.includes('Check access &lt;i&gt;triggers&lt;/i&gt;.'))throw new Error('watch item missing or unescaped');
if(watch.includes('Relevant WBG guidance')||watch.includes('Go Deeper')||watch.includes('go deeper'))throw new Error('watch section aggregated forbidden content');
if(/<details class="fr-disc" open/.test(watch))throw new Error('watch disclosure should be closed initially');
"""
    result = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, encoding="utf-8", check=False)
    assert result.returncode == 0, result.stderr


def test_normal_fcv_watch_state_persists_restores_and_resets():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    express_store = _extract_js_function(source, "epSafeStore"); save_session = _extract_js_function(source, "saveSession"); load_session = _extract_js_function(source, "loadSession"); reset = _extract_js_function(source, "reset")
    for block in (express_store, save_session):
        for expected in ("midCycleWatch", "dpfWatch", "p4rWatch", "regionalWatch", "horizonConsiderations"):
            assert expected in block
    for expected in ("savedLensState.midCycleWatch", "savedLensState.dpfWatch", "savedLensState.p4rWatch", "savedLensState.regionalWatch", "savedLensState.horizonConsiderations"):
        assert expected in source
    for expected in ("state.midCycleWatch", "state.dpfWatch", "state.p4rWatch", "state.regionalWatch", "state.horizonConsiderations"):
        assert expected in load_session
    for expected in ("midCycleWatch=[]", "dpfWatch=[]", "p4rWatch=[]", "regionalWatch=[]", "horizonConsiderations=''"):
        assert expected in reset


def test_reset_removes_all_express_checkpoint_keys():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    reset = _extract_js_function(source, "reset")
    for key in ("fcv_express_stageOutputs", "fcv_express_stageHists", "fcv_express_curS", "fcv_express_lensState"):
        assert f"localStorage.removeItem('{key}')" in reset


def test_horizon_restore_and_api_fallbacks_are_type_safe_and_api_watch_fields_are_single_assignments():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    assert "horizonConsiderations=typeof savedLensState.horizonConsiderations==='string'?savedLensState.horizonConsiderations:(typeof savedLensState.horizon_considerations==='string'?savedLensState.horizon_considerations:'')" in source
    load_session = _extract_js_function(source, "loadSession")
    assert "horizonConsiderations = typeof state.horizonConsiderations === 'string' ? state.horizonConsiderations : (typeof state.horizon_considerations === 'string' ? state.horizon_considerations : '')" in load_session
    api_start = source.index("if(p.wider_fcv_context!==undefined)")
    api_end = source.index("if(p.applied_snippets)", api_start)
    api_stage3 = source[api_start:api_end]
    assert api_stage3.count("midCycleWatch=") == 1
    assert api_stage3.count("dpfWatch=") == 1
    assert api_stage3.count("p4rWatch=") == 1
    assert api_stage3.count("regionalWatch=") == 1
    assert "if(p.horizon_considerations)" not in api_stage3
    assert "horizonConsiderations=typeof p.horizon_considerations==='string'?p.horizon_considerations:''" in api_stage3


def test_malformed_horizon_context_is_ignored_without_trim_or_stringification_errors():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    helper = _extract_js_function(source, "normalFcvWatchGroups")
    script = f"""
{helper}
const groups=normalFcvWatchGroups({{doc_type:'AF',horizon_considerations:{{trim:()=>{{throw new Error('trim called')}}}}}});
if(groups.length)throw new Error('malformed horizon should be omitted');
console.log('ok');
"""
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr


def test_step_stage3_path_has_one_normalized_watch_assignment_block():
    source = open(os.path.join(os.path.dirname(app.__file__), "index.html"), encoding="utf-8").read()
    handler_start = source.index("if(stage===3){", source.index("async function runStage"))
    handler_end = source.index("// Clear Go Deeper caches", handler_start)
    stage3_path = source[handler_start:handler_end]
    assert stage3_path.count("midCycleWatch=Array.isArray(p.mid_cycle_watch)?p.mid_cycle_watch:[]") == 1
    assert stage3_path.count("dpfWatch=Array.isArray(p.dpf_watch)?p.dpf_watch:[]") == 1
    assert stage3_path.count("p4rWatch=Array.isArray(p.p4r_watch)?p.p4r_watch:[]") == 1
    assert stage3_path.count("regionalWatch=Array.isArray(p.regional_watch)?p.regional_watch:[]") == 1
    assert stage3_path.count("horizonConsiderations=typeof p.horizon_considerations==='string'?p.horizon_considerations:''") == 1




# --- Executive summary and stage-aware close (readout restructure, 2026-12-04) ---

def test_standard_route_keeps_exec_summary_close_and_priority_summary():
    payload = _payload()
    payload["concise_readout"]["summary"] = ["First paragraph.", " Second paragraph. ", "extra"]
    payload["concise_readout"]["before_review"] = {"for_review": "Commit in the ESCP.", "after_approval": "The manual can follow."}
    payload["concise_readout"]["review_close"] = ["Aim.", "Questions.", "Follow."]
    for p in payload["priorities"]:
        p["concise"]["summary"] = ("Access arrangements in Bentiu do not track changing conditions. "
                                   "Add an access trigger to the implementation arrangements.")
    payload["priorities"][1]["concise"]["summary"] = "No rule ties mapping to siting in Lagos."  # off-topic
    result = extract_priorities(_wrapped(payload), active_lens_ids=[])
    readout = result["concise_readout"]
    assert readout["summary"] == ["First paragraph.", "Second paragraph."]
    assert readout["before_review"] == {"for_review": "Commit in the ESCP.", "after_approval": "The manual can follow."}
    assert readout["review_close"] == ["Aim.", "Questions.", "Follow."]
    assert result["priorities"][0]["concise"]["summary"].startswith("Access arrangements in Bentiu")
    assert "summary" not in result["priorities"][1]["concise"]  # 2026-12-04 review: ungrounded line dropped


def test_standard_route_without_new_fields_still_validates():
    result = extract_priorities(_wrapped(_payload()), active_lens_ids=[])
    assert result["concise_readout"] is not None
    assert "summary" not in result["concise_readout"] and "before_review" not in result["concise_readout"]


def test_before_review_block_follows_the_stage_and_needs_the_concise_schema():
    base = app._embed_core_concise_stage3_schema(app.DEFAULT_PROMPTS["3"], standard=True)
    assert '"before_review"' in base and '"review_close"' in base and '"summary": "Exactly two plain sentences' in base
    td = app.append_review_stage_blocks(base, 3, "td", {"preparation_regime": "new_model"}, "design")
    assert "BEFORE THE TECHNICAL DESIGN REVIEW" in td and '"At Implementation Readiness:"' in td
    one = app.append_review_stage_blocks(base, 3, "one_review", {}, "design")
    assert "BEFORE THE ONE REVIEW" in one and "open design choices never wait" in one
    legacy = app.append_review_stage_blocks(base, 3, "AUTO", {}, "design", doc_type="PAD")
    assert "BEFORE THE DECISION REVIEW" in legacy and "reviewers are likely to ask\" or predict" in legacy
    # No concise schema (sector lenses active): no instruction for fields that do not exist.
    plain = app.append_review_stage_blocks(app.DEFAULT_PROMPTS["3"], 3, "td", {}, "design")
    assert "concise_readout.before_review" not in plain


def test_done_fields_carry_the_after_review_label():
    fields = app.review_stage_done_fields({}, "td", {"preparation_regime": "new_model"}, "design")
    assert fields["next_review_label"] == "Technical Design Review"
    assert fields["after_review_label"] == "At Implementation Readiness"
    assert app.review_stage_done_fields({}, "appraisal", {}, "design")["after_review_label"] == "After approval"


def test_ungrounded_priority_summary_is_dropped_but_grounded_one_kept():
    """2026-12-04 review: the executive-summary line passes the same anchor check as the gap."""
    import app as app_module
    priority = {"title": "Set conflict-sensitive siting rules for rangeland water points",
                "the_gap": "No rule ties the conflict mapping to where water points and stock routes go.",
                "why_it_matters": "Water points sited without the mapping could block herder routes.",
                "actions": [{"document_element": "Operations Manual", "guidance": "Add a siting step."}]}
    assert app_module._concise_gap_is_aligned(priority, "No rule ties the conflict mapping to where water points go.")
    assert not app_module._concise_gap_is_aligned(priority, "Budget execution in Lagos lags behind schedule.")
