from dataclasses import replace

from sector_lenses.climate_recommendations import (
    CandidateRecommendation,
    DraftingBlock,
    DraftingValidationContext,
    RecommendationScore,
    normalize_drafting_blocks,
    normalize_unverified_completion_actor,
    normalize_unverified_drafting_actor,
    normalize_unsupported_drafting_precision,
    validate_recommendation,
)


KNOWN_IDS = {"PW-001", "ER-001", "RG-001", "PF-001", "PF-010"}


def _draft(
    *,
    document: str = "PCN",
    section: str = "Project Description",
    guidance_id: str = "GUIDE-PCN-DESIGN",
    project_basis_id: str = "PF-001",
    text: str | None = None,
) -> DraftingBlock:
    return DraftingBlock(
        target_document=document,
        target_section=section,
        drafting_status="advisory_proposal",
        text=text or (("Draft language " * 50) + "complete."),
        project_basis_ids=(project_basis_id,),
        gap_basis_ids=("RG-001",),
        guidance_ids=(guidance_id,),
    )


def _candidate() -> CandidateRecommendation:
    return CandidateRecommendation(
        recommendation_id="REC-001",
        title="Protect continuity under compound climate and access disruption",
        pathway_ids=("PW-001",),
        existing_response_ids=("ER-001",),
        residual_gap_ids=("RG-001",),
        project_anchor_ids=("PF-001",),
        decision="Add a proportionate continuity provision.",
        minimum_action="Update the current project document.",
        enhanced_action=None,
        enhanced_activation=None,
        routing_status="standard_document_advisory",
        instrument_claim_ids=(),
        responsible_function="Task team",
        authority_basis="none_verified",
        recommendation_basis="analytical_judgment",
        completion_evidence="Updated project section",
        completion_evidence_status="updated_section",
        confidence="medium",
        limitation="Parameters remain bounded by available evidence.",
        caution="Avoid creating an unsupported formal condition.",
        current_document_drafting=_draft(),
        operational_instrument_drafting=None,
        score=RecommendationScore(3, 2, 2, 2, 1),
        gate_results={
            "connection": True,
            "residuality": True,
            "materiality": True,
            "actionability": True,
            "timing": True,
            "distinctiveness": True,
        },
    )


def _context() -> DraftingValidationContext:
    return DraftingValidationContext(
        known_ids=frozenset(KNOWN_IDS),
        guidance_ids=frozenset({"GUIDE-PCN-DESIGN", "GUIDE-FCV-CONTINUITY"}),
        current_document="PCN",
        standard_targets=frozenset(
            {
                ("pcn", "project description"),
                ("pcn", "concept note risk section"),
            }
        ),
        project_fact_text={
            "PF-001": "The task team prepares the PCN.",
            "PF-010": "The Security Risk Management Plan covers continuity.",
        },
        project_fact_types={"PF-001": "activity", "PF-010": "named_instrument"},
    )


def test_current_document_drafting_is_required() -> None:
    candidate = replace(_candidate(), current_document_drafting=None)
    issues = validate_recommendation(
        candidate,
        KNOWN_IDS,
        drafting_context=_context(),
    )
    assert "DRAFTING_CURRENT_MISSING" in {issue.code for issue in issues}


def test_one_block_is_valid_and_second_block_is_optional() -> None:
    issues = validate_recommendation(
        _candidate(),
        KNOWN_IDS,
        drafting_context=_context(),
    )
    assert issues == ()


def test_repetitive_second_block_is_dropped_without_suppressing_candidate() -> None:
    candidate = replace(_candidate(), operational_instrument_drafting=_draft())
    normalized, repairs = normalize_drafting_blocks(candidate)
    assert normalized.operational_instrument_drafting is None
    assert repairs == ("DRAFTING_SECOND_BLOCK_REDUNDANT",)


def test_drafting_normalization_canonicalizes_current_target_and_drops_unverified_optional():
    optional = _draft(
        document="Project Operations Manual",
        section="Implementation arrangements",
        text=("Use separate operational language for delivery arrangements. " * 16),
    )
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(document="Project Concept Note (PCN)"),
        operational_instrument_drafting=optional,
    )

    normalized, repairs = normalize_drafting_blocks(
        candidate,
        current_document="PCN",
    )

    assert normalized.current_document_drafting.target_document == "PCN"
    assert normalized.operational_instrument_drafting is None
    assert set(repairs) == {"DRAFTING_CURRENT_TARGET_CANONICALIZED", "DRAFTING_OPTIONAL_UNVERIFIED_DROPPED"}


def test_drafting_normalization_canonicalizes_guidance_backed_section() -> None:
    context = replace(
        _context(),
        guidance_targets={
            "GUIDE-PCN-DESIGN": (
                ("pcn", "project description"),
                ("pcn", "implementation arrangements"),
            ),
        },
    )
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(
            section="Project Description and Components",
        ),
    )

    normalized, repairs = normalize_drafting_blocks(
        candidate,
        current_document="PCN",
        drafting_context=context,
    )

    assert normalized.current_document_drafting.target_section == (
        "project description"
    )
    assert "DRAFTING_CURRENT_SECTION_CANONICALIZED" in repairs
    assert validate_recommendation(
        normalized,
        KNOWN_IDS,
        drafting_context=context,
    ) == ()


def test_unknown_guidance_does_not_authorize_section_repair() -> None:
    context = replace(
        _context(),
        guidance_targets={
            "GUIDE-PCN-DESIGN": (("pcn", "project description"),),
        },
    )
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(
            section="Project Description and Components",
            guidance_id="GUIDE-INVENTED",
        ),
    )

    normalized, repairs = normalize_drafting_blocks(
        candidate,
        current_document="PCN",
        drafting_context=context,
    )

    assert normalized.current_document_drafting.target_section == (
        "Project Description and Components"
    )
    assert "DRAFTING_CURRENT_SECTION_CANONICALIZED" not in repairs
    codes = {
        issue.code
        for issue in validate_recommendation(
            normalized,
            KNOWN_IDS,
            drafting_context=context,
        )
    }
    assert {"DRAFTING_CURRENT_TARGET_INVALID", "DRAFTING_GUIDANCE_INVALID"} <= codes


def test_unrelated_section_is_not_repaired_by_known_guidance() -> None:
    context = replace(
        _context(),
        guidance_targets={
            "GUIDE-PCN-DESIGN": (
                ("pcn", "project description"),
                ("pcn", "implementation arrangements"),
            ),
        },
    )
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(section="Procurement Strategy"),
    )

    normalized, repairs = normalize_drafting_blocks(
        candidate,
        current_document="PCN",
        drafting_context=context,
    )

    assert normalized.current_document_drafting.target_section == (
        "Procurement Strategy"
    )
    assert "DRAFTING_CURRENT_SECTION_CANONICALIZED" not in repairs

def test_unknown_guidance_reference_blocks_drafting() -> None:
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(guidance_id="GUIDE-INVENTED"),
    )
    issues = validate_recommendation(
        candidate,
        KNOWN_IDS,
        drafting_context=_context(),
    )
    assert "DRAFTING_GUIDANCE_INVALID" in {issue.code for issue in issues}


def test_distinct_named_instrument_block_is_valid() -> None:
    second = _draft(
        document="Security Risk Management Plan",
        section="Continuity arrangements",
        guidance_id="GUIDE-FCV-CONTINUITY",
        project_basis_id="PF-010",
        text=("Add distinct operational continuity language here. " * 18).strip(),
    )
    candidate = replace(
        _candidate(),
        instrument_claim_ids=("PF-010",),
        operational_instrument_drafting=second,
    )
    assert validate_recommendation(
        candidate,
        KNOWN_IDS,
        drafting_context=_context(),
    ) == ()


def test_unverified_named_instrument_target_is_blocking() -> None:
    second = _draft(
        document="Project Operations Manual",
        section="Continuity arrangements",
        guidance_id="GUIDE-FCV-CONTINUITY",
        project_basis_id="PF-001",
        text=("Add distinct operational continuity language here. " * 18).strip(),
    )
    candidate = replace(
        _candidate(),
        operational_instrument_drafting=second,
    )
    issues = validate_recommendation(
        candidate,
        KNOWN_IDS,
        drafting_context=_context(),
    )
    assert "DRAFTING_INSTRUMENT_UNVERIFIED" in {
        issue.code for issue in issues
    }


def test_current_drafting_target_must_match_current_document() -> None:
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(document="PAD"),
    )
    issues = validate_recommendation(
        candidate,
        KNOWN_IDS,
        drafting_context=_context(),
    )
    assert "DRAFTING_CURRENT_TARGET_INVALID" in {issue.code for issue in issues}


def test_team_confirmation_is_not_an_admissible_route() -> None:
    candidate = replace(_candidate(), routing_status="team_to_confirm")
    issues = validate_recommendation(
        candidate,
        KNOWN_IDS,
        drafting_context=_context(),
    )
    assert "ROUTING_STATUS_INVALID" in {issue.code for issue in issues}


def _drafting_issue_codes(text: str) -> set[str]:
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(text=text),
    )
    return {
        issue.code
        for issue in validate_recommendation(
            candidate,
            KNOWN_IDS,
            drafting_context=_context(),
        )
    }


def test_invented_psc_security_plan_focal_point_is_blocked() -> None:
    codes = _drafting_issue_codes(
        "The PSC Security Risk Management Plan focal point will coordinate "
        "continuity decisions and report implementation constraints through "
        "the project governance structure."
    )
    assert "DRAFTING_ACTOR_UNVERIFIED" in codes


def test_unsupported_before_effectiveness_timing_is_blocked() -> None:
    codes = _drafting_issue_codes(
        "The task team will complete and approve the continuity arrangements "
        "before effectiveness, with implementation following the documented "
        "decision."
    )
    assert "DRAFTING_TIMING_UNVERIFIED" in codes


def test_invented_project_operations_manual_is_blocked() -> None:
    codes = _drafting_issue_codes(
        "The Project Operations Manual will establish the continuity process "
        "and assign responsibilities for disrupted access."
    )
    assert "DRAFTING_INSTRUMENT_UNVERIFIED" in codes


def test_unsupported_hydrometeorological_system_is_blocked() -> None:
    codes = _drafting_issue_codes(
        "The project will establish a hydrometeorological system to support "
        "site-level early warning and continuity decisions."
    )
    assert "DRAFTING_SYSTEM_UNVERIFIED" in codes


def test_linked_named_instrument_can_be_used_in_drafting_text() -> None:
    candidate = replace(
        _candidate(),
        instrument_claim_ids=("PF-010",),
        current_document_drafting=_draft(
            project_basis_id="PF-010",
            text=(
                "The Security Risk Management Plan covers continuity and the "
                "project description will explain how that existing measure "
                "addresses the supported access disruption pathway."
            ),
        ),
    )
    codes = {
        issue.code
        for issue in validate_recommendation(
            candidate,
            KNOWN_IDS,
            drafting_context=_context(),
        )
    }
    assert "DRAFTING_INSTRUMENT_UNVERIFIED" not in codes


def test_implausibly_short_drafting_is_blocked() -> None:
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(text="Add continuity language."),
    )
    issues = validate_recommendation(
        candidate,
        KNOWN_IDS,
        drafting_context=_context(),
    )
    assert "DRAFTING_LENGTH_INVALID" in {issue.code for issue in issues}


def test_normalization_drops_optional_block_with_mismatched_instrument_target():
    optional = _draft(
        document="Project Operations Manual",
        section="Implementation arrangements",
        project_basis_id="PF-010",
        text=("Use distinct operational language for delivery arrangements. " * 16),
    )
    candidate = replace(
        _candidate(),
        instrument_claim_ids=("PF-010",),
        operational_instrument_drafting=optional,
    )

    normalized, repairs = normalize_drafting_blocks(
        candidate,
        current_document="PCN",
        drafting_context=_context(),
    )

    assert normalized.operational_instrument_drafting is None
    assert "DRAFTING_OPTIONAL_UNVERIFIED_DROPPED" in repairs


def test_standard_nomenclature_is_advisory_not_blocking() -> None:
    # Referencing standard WBG instruments, process milestones, and mandatory
    # phrasing is recorded for the annex but must NOT suppress an otherwise
    # grounded recommendation (only blocking issues suppress).
    candidate = replace(
        _candidate(),
        minimum_action="Update the Security Risk Management Plan before appraisal.",
        current_document_drafting=_draft(
            text=(
                "The borrower must maintain continuity. "
                + ("Draft language " * 40)
                + "complete."
            ),
        ),
    )

    issues = validate_recommendation(
        candidate, KNOWN_IDS, drafting_context=_context()
    )
    by_code = {issue.code: issue for issue in issues}
    for code in (
        "DRAFTING_INSTRUMENT_UNVERIFIED",
        "DRAFTING_TIMING_UNVERIFIED",
        "MANDATORY_AUTHORITY_UNVERIFIED",
    ):
        assert code in by_code, f"{code} should still be emitted for the annex"
        assert by_code[code].blocking is False, f"{code} must be advisory"
    # With only advisory issues, there are no blocking issues -> admitted.
    assert [issue for issue in issues if issue.blocking] == []


def test_pforr_blocks_ipf_esf_terminology_even_with_valid_program_target() -> None:
    context = replace(_context(), instrument_type="PforR")
    candidate = replace(
        _candidate(),
        minimum_action="Update the ESS and ESRS for the supported pathway.",
    )

    issues = validate_recommendation(
        candidate,
        KNOWN_IDS,
        drafting_context=context,
    )

    assert "INSTRUMENT_TERMINOLOGY_MISMATCH" in {
        issue.code for issue in issues if issue.blocking
    }


def test_dpf_blocks_ipf_and_pforr_instrument_terminology() -> None:
    context = replace(_context(), instrument_type="DPF")
    candidate = replace(
        _candidate(),
        decision="Route the action through the ESSA and an ESS standard.",
    )

    issues = validate_recommendation(
        candidate,
        KNOWN_IDS,
        drafting_context=context,
    )

    assert "INSTRUMENT_TERMINOLOGY_MISMATCH" in {
        issue.code for issue in issues if issue.blocking
    }


def test_unverified_drafting_actor_is_generalized_before_validation() -> None:
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(
            text=("Establish a focal point to record the agreed update. " * 6),
        ),
    )

    normalized, repairs = normalize_unverified_drafting_actor(candidate, _context())

    assert repairs == ("DRAFTING_ACTOR_GENERALIZED",)
    text = normalized.current_document_drafting.text.casefold()
    assert "focal point" not in text
    assert "responsible project function" in text
    assert "DRAFTING_ACTOR_UNVERIFIED" not in {
        issue.code
        for issue in validate_recommendation(
            normalized, KNOWN_IDS, drafting_context=_context()
        )
    }


def test_drafting_actor_generalized_in_action_prose() -> None:
    candidate = replace(
        _candidate(),
        minimum_action="Task a steering committee to update the document.",
    )
    normalized, repairs = normalize_unverified_drafting_actor(candidate, _context())
    assert repairs == ("DRAFTING_ACTOR_GENERALIZED",)
    assert "steering committee" not in normalized.minimum_action.casefold()


def test_drafting_actor_noop_when_absent() -> None:
    candidate = _candidate()
    normalized, repairs = normalize_unverified_drafting_actor(candidate, _context())
    assert repairs == ()
    assert normalized is candidate


def test_actor_normalization_covers_title_narrative_and_responsible_function():
    candidate = replace(_candidate(),
                        title="Ask the focal point to record the update",
                        narrative="The coordination unit records the update.",
                        responsible_function="Steering committee")
    normalized, repairs = normalize_unverified_drafting_actor(candidate, _context())
    assert repairs == ("DRAFTING_ACTOR_GENERALIZED",)
    assert "focal point" not in normalized.title.casefold()
    assert "coordination unit" not in normalized.narrative.casefold()
    assert normalized.responsible_function == "Responsible project function"
    assert "DRAFTING_ACTOR_UNVERIFIED" not in {
        issue.code for issue in validate_recommendation(
            normalized, KNOWN_IDS, drafting_context=_context())}


def test_actor_normalization_preserves_a_verified_actor_and_other_guards():
    candidate = replace(_candidate(), narrative="The steering committee records the update.")
    context = replace(_context(), project_fact_text={"PF-001": "The steering committee records updates."})
    normalized, repairs = normalize_unverified_drafting_actor(candidate, context)
    assert normalized is candidate and repairs == ()
    unsupported = replace(candidate, operational_instrument_drafting=_draft(
        document="Emergency Operations Manual", section="Activation"))
    normalized, _ = normalize_unverified_drafting_actor(unsupported, context)
    assert "DRAFTING_INSTRUMENT_UNVERIFIED" in {
        issue.code for issue in validate_recommendation(
            normalized, KNOWN_IDS, drafting_context=context) if issue.blocking}


def test_af_advisory_destination_can_be_proposed_but_invented_instrument_is_blocked():
    from sector_lenses.climate_operational_guidance import select_operational_guidance
    guidance = select_operational_guidance(doc_type="AF", instrument_type="IPF")
    route = next(item for item in guidance if ("af", "results framework") in item.permitted_targets)
    context = replace(_context(), current_document="AF", instrument_type="IPF",
                      guidance_ids=frozenset(item.guidance_id for item in guidance),
                      standard_targets=frozenset(target for item in guidance for target in item.permitted_targets),
                      guidance_targets={item.guidance_id: item.permitted_targets for item in guidance})
    candidate = replace(_candidate(), current_document_drafting=_draft(
        document="af", section="results framework", guidance_id=route.guidance_id))
    assert not [issue for issue in validate_recommendation(
        candidate, KNOWN_IDS, drafting_context=context) if issue.blocking]
    unsafe = replace(candidate, current_document_drafting=replace(
        candidate.current_document_drafting, target_section="Emergency approval authority"))
    assert "DRAFTING_CURRENT_TARGET_INVALID" in {
        issue.code for issue in validate_recommendation(
            unsafe, KNOWN_IDS, drafting_context=context) if issue.blocking}
    unsafe = replace(candidate, operational_instrument_drafting=_draft(
        document="Emergency Operations Manual", section="Activation", guidance_id=route.guidance_id))
    assert "DRAFTING_INSTRUMENT_UNVERIFIED" in {
        issue.code for issue in validate_recommendation(
            unsafe, KNOWN_IDS, drafting_context=context) if issue.blocking}


def test_unverified_completion_actor_is_generalized_before_validation() -> None:
    candidate = replace(
        _candidate(),
        completion_evidence="Coordination unit records the agreed update.",
    )

    normalized, repairs = normalize_unverified_completion_actor(
        candidate,
        _context(),
    )

    assert normalized.completion_evidence == (
        "Responsible project function records the agreed update."
    )
    assert repairs == ("COMPLETION_EVIDENCE_ACTOR_GENERALIZED",)
    assert "DRAFTING_ACTOR_UNVERIFIED" not in {
        issue.code
        for issue in validate_recommendation(
            normalized,
            KNOWN_IDS,
            drafting_context=_context(),
        )

    }

def test_unsupported_drafting_number_is_removed_without_suppressing_candidate():
    text = (
        "Update Component 1.2 language with a proportionate description of "
        "the supported continuity action and its implementation approach. " * 8
    )
    candidate = replace(
        _candidate(),
        current_document_drafting=_draft(text=text),
        supported_numeric_tokens=(),
    )

    normalized, repairs = normalize_unsupported_drafting_precision(candidate)

    assert "1.2" not in normalized.current_document_drafting.text
    assert repairs == ("DRAFTING_UNSUPPORTED_PRECISION_REMOVED",)
    assert "RECOMMENDATION_NUMBER_UNSUPPORTED" not in {
        issue.code
        for issue in validate_recommendation(
            normalized,
            KNOWN_IDS,
            drafting_context=_context(),
        )
    }


def test_unresolved_route_drops_unsafe_current_drafting_without_blocking():
    context = replace(
        _context(),
        instrument_type="Unknown",
        standard_targets=frozenset(),
        guidance_targets={},
    )

    normalized, repairs = normalize_drafting_blocks(
        _candidate(),
        current_document="PCN",
        drafting_context=context,
    )

    assert normalized.current_document_drafting is None
    assert "DRAFTING_CURRENT_UNRESOLVED_ROUTE_DROPPED" in repairs
    issues = validate_recommendation(
        normalized,
        KNOWN_IDS,
        drafting_context=context,
    )
    missing = [
        issue for issue in issues
        if issue.code == "DRAFTING_CURRENT_MISSING"
    ]
    assert len(missing) == 1
    assert missing[0].blocking is False


def test_known_instrument_without_a_valid_target_still_blocks_current_drafting():
    context = replace(
        _context(),
        instrument_type="IPF",
        standard_targets=frozenset(),
        guidance_targets={},
    )

    normalized, repairs = normalize_drafting_blocks(
        _candidate(),
        current_document="PCN",
        drafting_context=context,
    )

    assert normalized.current_document_drafting is not None
    assert "DRAFTING_CURRENT_UNRESOLVED_ROUTE_DROPPED" not in repairs
    issues = validate_recommendation(
        normalized,
        KNOWN_IDS,
        drafting_context=context,
    )
    assert any(
        issue.code == "DRAFTING_CURRENT_TARGET_INVALID" and issue.blocking
        for issue in issues
    )


def test_hybrid_ipf_terms_need_component_scope_and_matching_evidence():
    candidate = replace(_candidate(), decision="Update the IPF component ESCP.")
    ctx = replace(
        _context(), instrument_type="PforR", has_ipf_component=True,
        project_fact_text={"PF-001": "The IPF component has an ESCP."},
    )
    def codes(item, scope):
        return {issue.code for issue in validate_recommendation(item, KNOWN_IDS, drafting_context=scope)}
    assert "INSTRUMENT_TERMINOLOGY_MISMATCH" not in codes(candidate, ctx)
    assert "INSTRUMENT_TERMINOLOGY_MISMATCH" in codes(candidate, replace(ctx, has_ipf_component=False))
    assert "INSTRUMENT_TERMINOLOGY_MISMATCH" in codes(candidate, replace(ctx, project_fact_text={}))
    assert "INSTRUMENT_TERMINOLOGY_MISMATCH" in codes(replace(candidate, decision="Apply the ESCP to the whole program."), ctx)
    assert "INSTRUMENT_TERMINOLOGY_MISMATCH" in codes(replace(candidate, decision="Update the IPF component ESCP. Apply ESS1 to the program."), ctx)
    assert "INSTRUMENT_TERMINOLOGY_MISMATCH" in codes(candidate, replace(ctx, instrument_type="DPF"))


def test_pcu_fact_preserves_project_coordination_unit_and_modifier_phrase_is_grammatical():
    pcu_ctx = replace(_context(), project_fact_text={"PF-099": "The central PCU in Damascus coordinates implementation."})
    cand = replace(
        _candidate(),
        current_document_drafting=_draft(text="The Project Coordination Unit will monitor delivery. " * 12),
    )
    normalized, repairs = normalize_unverified_drafting_actor(cand, pcu_ctx)
    assert repairs == ()
    assert "Project Coordination Unit" in normalized.current_document_drafting.text

    no_pcu_ctx = _context()
    cand_unbacked = replace(
        _candidate(),
        narrative="Ministry project coordination unit oversees sites.",
        current_document_drafting=_draft(text="The Project Coordination Unit will monitor delivery. " * 12),
    )
    norm_unbacked, repairs_unbacked = normalize_unverified_drafting_actor(cand_unbacked, no_pcu_ctx)
    assert repairs_unbacked == ("DRAFTING_ACTOR_GENERALIZED",)
    assert "Project Responsible" not in norm_unbacked.current_document_drafting.text
    assert "Ministry responsible" not in norm_unbacked.narrative
    assert "the responsible unit" in norm_unbacked.current_document_drafting.text.lower()


def test_unsupported_subcomponent_number_replaces_whole_label_cleanly():
    text = (
        "Carry out safeguards screening under Subcomponent 3.2 across all target districts "
        "to protect local communities and maintain fair access during construction. " * 3
    )
    cand = replace(_candidate(), current_document_drafting=_draft(text=text), supported_numeric_tokens=())
    normalized, repairs = normalize_unsupported_drafting_precision(cand)
    assert repairs == ("DRAFTING_UNSUPPORTED_PRECISION_REMOVED",)
    assert "under Subcomponent across" not in normalized.current_document_drafting.text
    assert "under the relevant subcomponent" in normalized.current_document_drafting.text
