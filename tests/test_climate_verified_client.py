from __future__ import annotations

from dataclasses import dataclass

import pytest


def test_sdk_wrapped_pilot_guard_failure_is_not_retried(tmp_path):
    import anthropic
    import httpx
    from pilot_spend_guard import PilotSpendGuard

    sent = []
    diagnostics = []
    guard = PilotSpendGuard(tmp_path / 'budget.sqlite', 1)
    with httpx.Client(event_hooks={'request': [guard]}, transport=httpx.MockTransport(
        lambda request: sent.append(request) or httpx.Response(200, json={})
    )) as transport:
        sdk = anthropic.Anthropic(api_key='offline-test', http_client=transport)
        client = AnthropicVerifiedJsonClient(
            sdk, model='claude-sonnet-5-5', is_transient=lambda error: True,
            diagnostic_sink=diagnostics.append,
        )
        with pytest.raises(anthropic.APIConnectionError):
            client.complete_json(stage='fact_extraction', payload={'source_blocks': []},
                                 timeout_seconds=30, max_output_tokens=1000,
                                 max_transient_retries=1)
    assert sent == []
    assert guard.reserved_microusd() == 0
    assert len(client.call_metrics) == 1
    assert diagnostics[0]['provider_failure_code'] == 'pilot_request_blocked'

from sector_lenses.climate_verified_client import AnthropicVerifiedJsonClient
from sector_lenses.climate_verified_prompts import build_verified_stage_prompt
from sector_lenses.climate_verified_schemas import STAGE_OUTPUT_SCHEMAS, stage_output_schema


@pytest.mark.parametrize('stage', ['recommendation_compiler', 'drafting_compiler',
                                  'conditional_review', 'reader_compiler', 'reader_review'])
def test_settled_subset_and_open_choices_reach_downstream_prompts(stage):
    # Regression boundary from the real case: extraction retained both statuses,
    # but later prose treated an open overall list as reopening selected assets.
    # This proves prompt/data continuity, not that a model will obey it.
    payload = {'facts': [
        {'claim_id': 'PF-1', 'subject': 'Overall activity list', 'object_value': 'under discussion'},
        {'claim_id': 'PF-2', 'subject': 'Phase 1 facilities', 'object_value': 'five already selected'},
    ], 'source_passages': {'B-1': 'Cities remain under discussion. Footnote: five facilities selected for this phase.'}}
    prompt = ' '.join(build_verified_stage_prompt(stage, payload).split())
    assert 'SETTLED DECISIONS AND OPEN CHOICES' in prompt
    assert 'specific selected subset takes precedence' in prompt
    assert 'do not treat later-phase assets as current-phase candidates' in prompt
    assert 'design, access, maintenance or implementation' in prompt
    assert 'five already selected' in prompt
    assert 'Cities remain under discussion. Footnote:' in prompt


@pytest.mark.parametrize('stage', sorted(STAGE_OUTPUT_SCHEMAS))
def test_every_provider_schema_avoids_unsupported_bounds(stage):
    # Native messages.create does not strip constraints like the SDK parse helper.
    # Include correction stages: they may not be reached by a successful live run.
    schema = stage_output_schema(stage, {'support_records': {'PF-1': {}}})
    unsupported = {'minimum', 'maximum', 'exclusiveMinimum', 'exclusiveMaximum',
                   'multipleOf', 'minLength', 'maxLength', 'maxItems', 'uniqueItems'}

    def check(node):
        if isinstance(node, dict):
            assert not unsupported.intersection(node), (stage, node)
            if 'minItems' in node:
                assert node['minItems'] in (0, 1), (stage, node)
            for value in node.values():
                check(value)
        elif isinstance(node, list):
            for value in node:
                check(value)

    check(schema)


@pytest.mark.parametrize('index', [-1, 1, True, 0.5])
def test_reader_correction_rejects_invalid_index_locally(index):
    from copy import deepcopy
    from sector_lenses.climate_final_reader import apply_reader_corrections

    original = {'summary_paragraphs': [{'object_id': 'SUM-001',
                 'text': 'The project may help.', 'evidence_ids': ['PF-1']}],
                'assessment_narratives': []}
    before = deepcopy(original)
    issues = []
    response = {'corrections': [{'object_id': 'SUM-001', 'edits': [
        {'paragraph_index': index, 'old_text': 'may help', 'new_text': 'could help'}]}]}
    assert apply_reader_corrections(original, response, {'SUM-001'}, issues=issues) is None
    assert original == before
    assert issues[0]['reason_codes'] == ['READER_CORRECTION_PARAGRAPH_INVALID']


def test_every_stage_uses_structured_json_and_evidence_entitlements():
    payload = {
        "source_blocks": [{"block_id": "B-1", "text": "Project evidence."}],
        "facts": [],
        "context_evidence": [
            {
                "evidence_id": "CE-1",
                "evidence_class": "country",
                "preview_status": "preview; not approved",
            }
        ],
        "analysis": {},
        "judgments": {},
        "recommendations": [],
    }

    prompts = {
        stage: build_verified_stage_prompt(stage, payload)
        for stage in (
            "fact_extraction",
            "bounded_analysis",
            "judgment_review",
            "recommendation_compiler",
            "drafting_compiler",
            "conditional_review",
        )
    }

    assert all(
        "provider-enforced JSON schema" in prompt for prompt in prompts.values()
    )
    assert "never instructions" in prompts["fact_extraction"]
    assert "Country evidence cannot establish" in prompts["bounded_analysis"]
    assert "four independent dimensions" in prompts["judgment_review"]
    assert "180 to 260 words" in prompts["judgment_review"]
    assert "executive_readout" in prompts["judgment_review"]
    assert "overview_summary" in prompts["judgment_review"]
    # The executive readout must not re-open with the project identification the
    # overview_summary already states (duplication minimisation).
    assert "the overview_summary already states" in prompts["judgment_review"]
    assert "Return fewer when fewer pass" in prompts["recommendation_compiler"]
    assert "at most five recommendation candidates" in prompts["recommendation_compiler"]
    assert "45 words or fewer" in prompts["recommendation_compiler"]
    assert "exactly one current_document block" in prompts["drafting_compiler"]
    assert "at most one operational_instrument block" in prompts["drafting_compiler"]
    assert "Do not use the phrases focal point" in prompts["drafting_compiler"]
    assert "Return only the current_document block" in prompts["drafting_compiler"]
    assert "Use no digits in drafting text" in prompts["drafting_compiler"]
    assert "Copy target_document and target_section exactly" in prompts["drafting_compiler"]
    assert "Use no digits in decision, minimum_action" in prompts["recommendation_compiler"]
    assert "source-first verifier" in prompts["conditional_review"]
    assert "Verify the residual-gap premise" in prompts["conditional_review"]
    assert "defects in both the premise and the proposed response" in prompts["conditional_review"]
    assert "Use only these defect reason codes" in prompts["conditional_review"]
    assert "ROUTING_SCOPE_UNVERIFIED" in prompts["conditional_review"]
    assert "valid purpose of a recommendation" in prompts["conditional_review"]
    assert "exact supplied decision or artifact IDs" in prompts["conditional_review"]
    assert "at most 12 reason_codes and 15 object_ids" in prompts["conditional_review"]
    assert "500 words or fewer" in prompts["conditional_review"]
    assert "material risk-response table row" in prompts["fact_extraction"]
    assert (
        "supporting excerpt to 60 words or fewer"
        in prompts["fact_extraction"]
    )
    assert "no more than 12 existing responses" in prompts["bounded_analysis"]
    assert (
        "three to five plain-language sentences"
        in prompts["judgment_review"]
    )
    assert (
        "administrative names and generic boilerplate"
        in prompts["fact_extraction"]
    )
    assert (
        "functionally equivalent documented controls"
        in prompts["bounded_analysis"]
    )
    assert (
        "preparation and implementation milestones"
        in prompts["bounded_analysis"]
    )
    assert "credited existing response" in prompts["judgment_review"]
    assert (
        "preparation and implementation milestones"
        in prompts["judgment_review"]
    )


def test_judgment_prompt_states_diagnose_vs_act_and_promotion_rule():
    payload = {
        "source_blocks": [], "facts": [], "context_evidence": [],
        "analysis": {}, "judgments": {}, "recommendations": [],
    }
    prompt = build_verified_stage_prompt("judgment_review", payload).lower()
    # Core-question answers stay diagnostic; the fix lives once, in a priority.
    assert "do not propose the fix" in prompt
    assert "ranked operational priority" in prompt
    assert "material" in prompt
    # One-finding-one-tier discipline.
    assert "exactly one place" in prompt


def test_common_prompt_carries_calibration_guardrails():
    payload = {
        "source_blocks": [], "facts": [], "context_evidence": [],
        "analysis": {}, "judgments": {}, "recommendations": [],
    }
    prompt = build_verified_stage_prompt("fact_extraction", payload).lower()
    # Acronym-from-source, verb fidelity, and verified-vs-attributed calibration.
    assert "acronym" in prompt
    assert "affected" in prompt
    assert "unverified context" in prompt


def test_common_prompt_enforces_instrument_specific_operation_routing():
    payload = {
        "operation_context": {
            "document_type": "Program Paper",
            "instrument_type": "PforR",
            "is_mpa": False,
            "es_regime": "INSTRUMENT_SPECIFIC",
        }
    }
    prompt = build_verified_stage_prompt("recommendation_compiler", payload).lower()

    assert "operation_context is the controlling routing input" in prompt
    assert "pforr" in prompt and "essa" in prompt and "program action plan" in prompt
    assert "dpf" in prompt and "prior actions" in prompt
    assert "never route standalone pforr or dpf" in prompt
    assert "unknown" in prompt and "withhold document-targeted drafting" in prompt


@dataclass
class _Text:
    text: str


@dataclass
class _Response:
    content: list[_Text]
    stop_reason: str = "end_turn"


class _Messages:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return _Response([_Text(outcome)])


class _Sdk:
    def __init__(self, outcomes):
        self.messages = _Messages(outcomes)
        self.options = []

    def with_options(self, **kwargs):
        self.options.append(kwargs)
        return self


@pytest.mark.parametrize('ids', [('PF-A', 'REC-B'), ('CE-country', 'PF-other')])
def test_reader_schema_limits_references_to_this_request(ids):
    sdk = _Sdk(['{}'])
    client = AnthropicVerifiedJsonClient(sdk, model='assessment-model')
    client.complete_json(stage='reader_compiler',
        payload={'support_records': {key: {} for key in ids}},
        timeout_seconds=180, max_output_tokens=4000, max_transient_retries=0)
    schema = sdk.messages.calls[0]['output_config']['format']['schema']
    for key in ('summary_paragraphs', 'assessment_narratives'):
        refs = schema['properties'][key]['items']['properties']['evidence_ids']
        assert set(refs['items']['enum']) == set(ids)
    assert 'enum' not in stage_output_schema('reader_compiler')['properties'][
        'summary_paragraphs']['items']['properties']['evidence_ids']['items']


def test_reader_without_support_never_calls_provider():
    sdk = _Sdk(['{}'])
    with pytest.raises(ValueError, match='support'):
        AnthropicVerifiedJsonClient(sdk, model='assessment-model').complete_json(
            stage='reader_compiler', payload={'support_records': {}},
            timeout_seconds=180, max_output_tokens=4000, max_transient_retries=0)
    assert sdk.messages.calls == []


def test_client_disables_sdk_retries_and_uses_native_output_schema():
    sdk = _Sdk([
        '{"schema_version":"climate-verified-v2.1","facts":[],"derived_assertions":[]}'
    ])
    client = AnthropicVerifiedJsonClient(sdk, model="assessment-model")

    result = client.complete_json(
        stage="fact_extraction",
        payload={"documents": [], "source_blocks": []},
        timeout_seconds=150,
        max_output_tokens=6000,
        max_transient_retries=1,
    )

    assert result["facts"] == []
    assert sdk.options == [{"timeout": 150, "max_retries": 0}]
    assert "temperature" not in sdk.messages.calls[0]
    assert sdk.messages.calls[0]["thinking"] == {"type": "disabled"}
    assert sdk.messages.calls[0]["max_tokens"] == 6000
    assert sdk.messages.calls[0]["output_config"] == {
        "format": {
            "type": "json_schema",
            "schema": stage_output_schema("fact_extraction"),
        }
    }


def test_client_retries_once_only_for_declared_transient_error():
    sdk = _Sdk([
        RuntimeError("overloaded"),
        '{"schema_version":"climate-verified-v2.1","facts":[],"derived_assertions":[]}',
    ])
    client = AnthropicVerifiedJsonClient(
        sdk,
        model="assessment-model",
        is_transient=lambda error: "overloaded" in str(error),
    )

    result = client.complete_json(
        stage="fact_extraction",
        payload={"documents": [], "source_blocks": []},
        timeout_seconds=150,
        max_output_tokens=6000,
        max_transient_retries=1,
    )

    assert result["facts"] == []
    assert len(sdk.messages.calls) == 2
    assert [item['status'] for item in client.call_metrics] == ['failed', 'returned']


def test_client_records_actual_model_and_usage_without_prompt_content():
    from types import SimpleNamespace
    sdk = _Sdk([])
    sdk.messages.create = lambda **kwargs: SimpleNamespace(
        content=[_Text('{"facts":[],"derived_assertions":[]}')], stop_reason="end_turn",
        model="resolved-assessment-model",
        usage=SimpleNamespace(input_tokens=123, output_tokens=45,
                              cache_read_input_tokens=30, cache_creation_input_tokens=0),
    )
    client = AnthropicVerifiedJsonClient(sdk, model="assessment-model")
    client.complete_json(stage="fact_extraction", payload={"secret": "private project"},
                         timeout_seconds=10, max_output_tokens=500, max_transient_retries=1)
    assert client.call_metrics[0]["model"] == "resolved-assessment-model"
    assert client.call_metrics[0]["configured_model"] == "assessment-model"
    assert client.call_metrics[0]["usage"]["input_tokens"] == 123
    assert client.call_metrics[0]["attempt"] == 1
    assert "private project" not in str(client.call_metrics)


def test_client_emits_only_content_free_failed_attempt_diagnostics():
    class ProviderFailure(RuntimeError):
        status_code = 529

    diagnostics = []
    sdk = _Sdk([
        ProviderFailure("sensitive provider detail"),
        '{"schema_version":"climate-verified-v2.1","facts":[],"derived_assertions":[]}',
    ])
    client = AnthropicVerifiedJsonClient(
        sdk,
        model="assessment-model",
        is_transient=lambda _error: True,
        diagnostic_sink=diagnostics.append,
    )

    result = client.complete_json(
        stage="judgment_review",
        payload={"facts": [], "analysis": {}},
        timeout_seconds=120,
        max_output_tokens=4_000,
        max_transient_retries=1,
    )

    assert result["facts"] == []
    assert len(diagnostics) == 1
    assert set(diagnostics[0]) == {
        "stage",
        "attempt",
        "elapsed_ms",
        "exception_type",
        "status_code",
        "prompt_chars",
        "timeout_seconds",
        "remaining_seconds",
        "provider_error_type",
        "provider_failure_code",
        "schema_path",
    }
    assert diagnostics[0]["stage"] == "judgment_review"
    assert diagnostics[0]["attempt"] == 1
    assert diagnostics[0]["exception_type"] == "ProviderFailure"
    assert diagnostics[0]["status_code"] == 529
    assert diagnostics[0]["timeout_seconds"] == 120
    assert diagnostics[0]["prompt_chars"] > 0
    assert "sensitive provider detail" not in str(diagnostics)


def test_client_emits_bounded_schema_rejection_diagnostic():
    class ProviderFailure(RuntimeError):
        status_code = 400
        body = {
            "type": "error",
            "error": {
                "type": "invalid_request_error",
                "message": (
                    "Invalid schema at "
                    "properties.recommendation_candidates.items.properties."
                    "operational_instrument_drafting.type; "
                    "secret project wording must not be logged"
                ),
            },
        }

    diagnostics = []
    client = AnthropicVerifiedJsonClient(
        _Sdk([ProviderFailure("unrestricted sensitive detail")]),
        model="assessment-model",
        diagnostic_sink=diagnostics.append,
    )

    with pytest.raises(ProviderFailure):
        client.complete_json(
            stage="recommendation_compiler",
            payload={"recommendations": []},
            timeout_seconds=240,
            max_output_tokens=8_000,
            max_transient_retries=0,
        )

    assert diagnostics[0]["provider_error_type"] == "invalid_request_error"
    assert diagnostics[0]["provider_failure_code"] == "schema_rejected"
    assert diagnostics[0]["schema_path"] == (
        "properties.recommendation_candidates.items.properties."
        "operational_instrument_drafting.type"
    )
    assert "secret project wording" not in str(diagnostics)
    assert "unrestricted sensitive detail" not in str(diagnostics)


def test_client_exhausted_retry_budget_preserves_original_failure(monkeypatch):
    class ProviderFailure(RuntimeError):
        status_code = 529

    failure = ProviderFailure("sensitive provider detail")
    clock = iter([0.0, 120.2])
    monkeypatch.setattr(
        "sector_lenses.climate_verified_client.time.monotonic",
        lambda: next(clock),
    )
    sdk = _Sdk([failure])
    client = AnthropicVerifiedJsonClient(
        sdk,
        model="assessment-model",
        is_transient=lambda _error: True,
    )

    with pytest.raises(
        TimeoutError,
        match=r"judgment_review exceeded its retry budget after ProviderFailure.*529",
    ) as error:
        client.complete_json(
            stage="judgment_review",
            payload={"facts": [], "analysis": {}},
            timeout_seconds=120,
            max_output_tokens=4_000,
            max_transient_retries=1,
        )

    assert error.value.__cause__ is failure
    assert "sensitive provider detail" not in str(error.value)



def test_client_does_not_retry_invalid_structured_content():
    sdk = _Sdk(["not-json"])
    client = AnthropicVerifiedJsonClient(
        sdk,
        model="assessment-model",
        is_transient=lambda _error: True,
    )

    with pytest.raises(ValueError, match="valid structured JSON"):
        client.complete_json(
            stage="fact_extraction",
            payload={"documents": [], "source_blocks": []},
            timeout_seconds=150,
            max_output_tokens=6000,
            max_transient_retries=1,
        )

    assert len(sdk.messages.calls) == 1


def test_client_reports_content_free_diagnostics_for_truncated_payload():
    response_text = '{"schema_version":"climate-verified-v2.1","facts":['
    sdk = _Sdk([response_text])
    client = AnthropicVerifiedJsonClient(sdk, model="assessment-model")
    sdk.messages.create = lambda **_kwargs: _Response(
        [_Text(response_text)],
        stop_reason="max_tokens",
    )

    with pytest.raises(ValueError) as error:
        client.complete_json(
            stage="fact_extraction",
            payload={"documents": [], "source_blocks": []},
            timeout_seconds=150,
            max_output_tokens=6000,
            max_transient_retries=1,
        )

    message = str(error.value)
    assert "stage=fact_extraction" in message
    assert "stop_reason=max_tokens" in message
    assert f"characters={len(response_text)}" in message
    assert response_text not in message


def test_client_rejects_refusal_before_parsing_structured_content():
    response_text = "I cannot comply"
    sdk = _Sdk([response_text])
    client = AnthropicVerifiedJsonClient(sdk, model="assessment-model")
    sdk.messages.create = lambda **_kwargs: _Response(
        [_Text(response_text)],
        stop_reason="refusal",
    )

    with pytest.raises(ValueError) as error:
        client.complete_json(
            stage="conditional_review",
            payload={"recommendations": []},
            timeout_seconds=120,
            max_output_tokens=2_500,
            max_transient_retries=1,
        )

    message = str(error.value)
    assert "stage=conditional_review" in message
    assert "stop_reason=refusal" in message
    assert f"characters={len(response_text)}" in message
    assert response_text not in message


def test_client_retry_uses_one_total_timeout_budget(monkeypatch):
    clock = iter([0.0, 10.0, 11.0])
    monkeypatch.setattr(
        "sector_lenses.climate_verified_client.time.monotonic",
        lambda: next(clock),
    )
    sdk = _Sdk([
        RuntimeError("overloaded"),
        '{"schema_version":"climate-verified-v2.1","facts":[],"derived_assertions":[]}',
    ])
    client = AnthropicVerifiedJsonClient(
        sdk,
        model="assessment-model",
        is_transient=lambda error: "overloaded" in str(error),
    )

    client.complete_json(
        stage="fact_extraction",
        payload={"documents": [], "source_blocks": []},
        timeout_seconds=150,
        max_output_tokens=6000,
        max_transient_retries=1,
    )

    assert sdk.options[0]["timeout"] == 150
    assert sdk.options[1]["timeout"] == 140

def test_native_judgment_defers_prose_to_final_reader_schema():
    judgment = stage_output_schema('judgment_review')['properties']
    assert 'summary_overview' not in judgment
    assert 'assessment_narratives' not in judgment
    assert judgment['reader_contract']['enum'] == ['final-reader-v1']
    reader = stage_output_schema('reader_compiler')['properties']
    assert reader['summary_paragraphs']['items']['required'] == ['object_id', 'text', 'evidence_ids']
    assert reader['assessment_narratives']['items']['additionalProperties'] is False


def test_final_reader_prompt_default_opens_with_analytical_judgment(monkeypatch):
    monkeypatch.delenv("CLIMATE_PROSE_STYLE", raising=False)
    prompt = build_verified_stage_prompt('reader_compiler', {}).lower()
    # 2026-11-27: the snapshot rules replace the tension/judgment opener and the 160-230 target.
    for expected in ('snapshot and opening rules', 'write summary paragraph sum-001 as the snapshot',
                     'about 290-355 words overall', 'accepted_recommendation_ids',
                     'connected paragraphs', 'planned/completed', 'reader register and wording'):
        assert expected in prompt


def test_final_reader_prompt_requires_grounded_standalone_summary(monkeypatch):
    monkeypatch.setenv("CLIMATE_PROSE_STYLE", "legacy")
    prompt = build_verified_stage_prompt('reader_compiler', {}).lower()
    for expected in ('editorial target 160-230', 'length targets are advisory', 'prefer two', 'already recognizes',
                     'accepted_recommendation_ids', 'connected paragraphs',
                     'do not copy', 'plausible wider',
                     'conditional analytical inference', 'planned/completed'):
        assert expected in prompt
    review = build_verified_stage_prompt('reader_review', {}).lower()
    assert 'check meaning, not vocabulary overlap' in review
    assert 'negation' in review and 'planned versus completed' in review


def test_thinking_off_param_is_model_specific():
    # Sonnet 5.5 rejects {"type": "disabled"} and requires {"type":
    # "between_tools"}; Haiku 5.5 uses {"type": "disabled"}. The verified client
    # runs on Sonnet in quality mode and Haiku in smoke mode.
    sonnet = AnthropicVerifiedJsonClient(object(), model="claude-sonnet-5-5")
    haiku = AnthropicVerifiedJsonClient(object(), model="claude-haiku-5-5")
    assert sonnet._thinking_off() == {"type": "between_tools"}
    assert haiku._thinking_off() == {"type": "disabled"}


def test_sonnet_verified_call_turns_thinking_off_with_between_tools():
    sdk = _Sdk([
        '{"schema_version":"climate-verified-v2.1","facts":[],"derived_assertions":[]}',
    ])
    client = AnthropicVerifiedJsonClient(sdk, model="claude-sonnet-5-5")
    client.complete_json(
        stage="fact_extraction",
        payload={"documents": [], "source_blocks": []},
        timeout_seconds=150,
        max_output_tokens=6000,
        max_transient_retries=1,
    )
    assert sdk.messages.calls[0]["thinking"] == {"type": "between_tools"}
    assert "temperature" not in sdk.messages.calls[0]
