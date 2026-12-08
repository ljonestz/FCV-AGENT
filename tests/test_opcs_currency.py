"""OPCS currency cross-check (2026-12-07 review).

Guards the procedural claims that the 7 December 2026 cross-check against the
live PPF library found stale. Every assertion here is tied to a catalogue
number and effective date verified on that date; see
Claude_Outputs/20261207_screener-opcs-crosscheck/20261207_opcs-crosscheck-report.md
"""
import re

import app
import background_docs


def _kb_text() -> str:
    """All knowledge-base prose in one string."""
    parts = []
    for name in dir(background_docs):
        if name.startswith("__"):
            continue
        val = getattr(background_docs, name)
        if isinstance(val, str):
            parts.append(val)
        elif isinstance(val, dict):
            parts.append(repr(val))
    return "\n".join(parts)


# --- findings 1 and 2: Paragraph 12 pathway -------------------------------

def test_paragraph_12_cites_the_live_procedure_not_proc_254():
    """OPS5.03-PROC.254 is superseded by OPS5.03-PROC.284 (eff 9 Oct 2025, rev 30 Apr 2026)."""
    kb = _kb_text()
    assert "OPS5.03-PROC.254" not in kb
    assert "OPS5.03-PROC.284" in kb


def test_paragraph_12_entry_distinguishes_legacy_from_new_model():
    """PROC.284 applies only to operations with OIS creation before 18 April 2026."""
    entry = background_docs.SECONDARY_KNOWLEDGE["ipf_policy_fcv"]["content"]
    assert "One Review" in entry, "new-model branch missing"
    assert re.search(r"before\s+18\s+April\s+2026", entry), "legacy boundary not stated"
    assert "OPS5.03-PROC.281" in entry, "new-model one-step route not cited"


# --- finding 3: the protection rule must not be contradicted --------------

def test_isr_entry_does_not_ask_for_ethnicity_disaggregation():
    """Contradicted app.py's Stage 3 protection rule; see report finding 3."""
    isr = repr(background_docs.WB_PROCESS_GUIDE["ISR"])
    assert "disaggregated by displacement status, ethnicity" not in isr


def _stage3_prompt() -> str:
    prompts = app.DEFAULT_PROMPTS
    return prompts["3"] if "3" in prompts else "".join(map(str, prompts.values()))


def test_security_forces_limb_preserves_the_ess4_review_duty():
    """ESS4 para 27: the borrower reviews all allegations and acts to prevent
    recurrence. 'Does not investigate' alone would suppress a required step.
    Report finding 3b."""
    prompt = _stage3_prompt()
    assert "does not investigate them" not in prompt, (
        "bare non-investigation wording conflates management review with "
        "criminal investigation"
    )
    assert re.search(r"review", prompt, re.IGNORECASE)
    assert "competent authorities" in prompt


def test_security_assessment_limb_carries_the_ess4_disclosure_direction():
    """ESS4 para 25: encourage disclosure of security arrangements, subject to
    overriding security concerns. Report finding 3c."""
    prompt = _stage3_prompt()
    assert "overriding security concerns" in prompt


def test_survivor_contact_bar_carves_out_the_gbv_specialist():
    """Good Practice Note on Security Personnel (First Edition, October 2018):
    a GBV expert is responsible for any discussion with survivors inside an
    investigation. The monitor-facing bar must not read as absolute.
    Report finding 3d."""
    prompt = _stage3_prompt()
    assert re.search(r"contact complainants or survivors", prompt), (
        "third-limb monitoring bar missing"
    )
    assert re.search(
        r"(gender-based violence|GBV|SEA)[^.]{0,120}(specialist|expert)", prompt, re.IGNORECASE
    ), "no carve-out naming the qualified specialist who may speak with survivors"


def _security_entry() -> str:
    return background_docs.SECONDARY_KNOWLEDGE["esf_security_personnel"]["content"]


def test_security_entry_states_who_investigates():
    """GPN section 3: an experienced and neutral party. Report finding 3e."""
    entry = _security_entry()
    assert "neutral" in entry.lower(), "neutral-party investigation rule missing"


def test_security_entry_cites_the_note_edition():
    """Report finding 3e: pin the edition so a reissue is detectable."""
    source = background_docs.SECONDARY_KNOWLEDGE["esf_security_personnel"]["source"]
    assert "2018" in source


def test_security_presence_claim_is_not_stated_as_a_requirement():
    """No provision in ESS4 paras 24-27 or the GPN supports a 'must not be
    present' rule. Report finding 3f."""
    entry = _security_entry()
    assert "must not be present" not in entry


def test_independent_audit_is_tied_to_supervision_and_risk_not_the_mtr():
    """GPN: the SMP is reviewed during supervision missions and, depending on
    risk and where appropriate, that review may take the form of an independent
    security audit. Report finding 3g."""
    entry = _security_entry()
    assert "audit should be commissioned at mid-term review" not in entry
    assert re.search(r"audit", entry, re.IGNORECASE)
    assert re.search(r"supervision", entry, re.IGNORECASE)


def test_isr_security_reporting_covers_the_gpn_list():
    """Report finding 3g: incidents and credible allegations, follow-up on
    previous incidents, and meetings with public security providers."""
    entry = _security_entry().lower()
    for token in ("allegation", "follow-up", "public security"):
        assert token in entry, f"ISR supervision bullet omits {token!r}"


def test_esf_applicability_uses_the_concept_decision_date():
    """regime_router.classify_es_regime uses the Concept Decision (OPS5.03-DIR.123
    III.A para 1), with the OIS decision as the new-model equivalent. The
    knowledge base must not say Project Concept Note. Report finding 3h."""
    entry = _security_entry()
    assert "Project Concept Note (PCN) dated October 1, 2018" not in entry
    assert "Concept Decision" in entry


# --- finding 5 and 14: governing policy citations -------------------------

def test_governing_policies_use_the_14_july_2026_versions():
    kb = _kb_text()
    for retired, live in (
        ("OPS5.02-POL.120", "OPS5.02-POL.121"),
        ("OPS5.04-POL.125", "OPS5.04-POL.126"),
    ):
        assert retired not in kb, f"{retired} was retired on 13 July 2026"
        assert live in kb, f"{live} (eff 14 July 2026) not cited"


def test_countries_affected_by_conflict_paragraph_reference():
    """Moved from 3(p) to 3(r) in OPS5.02-POL.121."""
    guide = background_docs.DPF_MODULE_GUIDE
    assert "para 3p" not in guide
    assert "3(r)" in guide


# --- finding 8: OP 8.00 is retired ----------------------------------------

def test_op_8_00_is_not_presented_as_a_live_instrument():
    """Retired 24 June 2024, replaced by OPS5.08-POL.125."""
    kb = _kb_text()
    for line in kb.splitlines():
        if "OP 8.00" not in line:
            continue
        assert re.search(r"retired|replaced|former", line, re.IGNORECASE), (
            f"OP 8.00 used as a live instrument: {line.strip()[:120]}"
        )


# --- finding 6: DPF follow-up point ---------------------------------------

def test_dpf_mtr_is_replaced_with_the_isr_not_programme_supervision():
    """OPS5.02-PROC.113 gives DPF an ISR cycle; 'programme supervision' names nothing."""
    dpo = app._VOCABULARY_SCRUB_MAP["DPO"]
    assert "programme supervision" not in dpo.values()
    assert "ISR" in dpo["Mid-Term Review"]
    assert "ISR" in dpo["MTR"]


# --- finding 11: IPF-only tools still allowed -----------------------------

PFORR_MUST_BAN = ["ESRS", "ESIA", "ESMP", "ESMF", "RAP", "Resettlement Action Plan",
                  "Labor Management Procedures", "LMP", "ESRC", "CERC"]
DPO_MUST_BAN = PFORR_MUST_BAN + ["PAD", "Project Paper", "DLI"]


def test_pforr_bans_the_remaining_ipf_only_tools():
    banned = {t.lower() for t in app.INSTRUMENT_VOCABULARY_RULES["PFORR"]["banned"]}
    for term in PFORR_MUST_BAN:
        assert term.lower() in banned, f"PforR still allows {term!r}"


def test_dpf_bans_the_remaining_ipf_only_tools():
    banned = {t.lower() for t in app.INSTRUMENT_VOCABULARY_RULES["DPO"]["banned"]}
    for term in DPO_MUST_BAN:
        assert term.lower() in banned, f"DPF still allows {term!r}"


def test_every_banned_term_has_a_scrub_replacement():
    """Invariant stated at app.py: the scrub must fully clean output with no LLM call."""
    for key, rules in app.INSTRUMENT_VOCABULARY_RULES.items():
        scrub = app._VOCABULARY_SCRUB_MAP.get(key, {})
        missing = [t for t in rules["banned"] if t not in scrub]
        assert not missing, f"{key} banned terms with no replacement: {missing}"


# --- findings 12 and 13: stakeholder engagement is not a GRM --------------

def test_pforr_sep_maps_to_essa_not_the_grm():
    scrub = app._VOCABULARY_SCRUB_MAP["PFORR"]
    assert "ESSA" in scrub["SEP"]
    assert "ESSA" in scrub["Stakeholder Engagement Plan"]
    assert scrub["ESS10"] == "the borrower's GRM", "ESS10 should still map to the GRM"


def test_dpf_sep_maps_to_consultation_arrangements():
    scrub = app._VOCABULARY_SCRUB_MAP["DPO"]
    assert "consultation" in scrub["SEP"].lower()


# --- findings 16, 17, 18, 23: superseded names ----------------------------

def test_track_1_and_track_2_are_replaced_by_one_step_and_two_step():
    kb = _kb_text()
    assert not re.search(r"\bTrack 1\b", kb), "Track 1/2 superseded by one-step/two-step"


def test_program_systems_assessment_is_not_claimed():
    """PforR rests on the Technical Assessment, ESSA and Fiduciary Systems Assessment."""
    pforr = repr(background_docs.WB_INSTRUMENT_GUIDE["PforR"])
    assert "Program Systems Assessment" not in pforr
    assert "Technical Assessment" in pforr


def test_streamlined_country_diagnostic_is_known():
    """OPS5.01-GUID.121, effective 5 August 2026."""
    assert "Streamlined Country Diagnostic" in _kb_text()


# --- finding 10: new-model PforR appraisal document -----------------------

def test_pforr_module_uses_program_paper_terminology():
    """OPS5.04-GUID.128, Preparing the Program Paper (PP), eff 28 June 2026."""
    guide = background_docs.P4R_MODULE_GUIDE
    assert "Program Paper" in guide


# --- finding 7: regime-aware lifecycle labels -----------------------------

def test_new_model_lifecycle_labels_never_name_the_decision_review():
    """OPS5.03-PROC.281/282: the new model has no Decision Review."""
    for track in ("consolidated_condensed", "standard", "Unknown"):
        for model in ("one_step", "two_step", ""):
            for doc_type in ("Project Paper", "PID", "PAD"):
                text = app.build_concise_lifecycle_context(
                    doc_type, {"processing_track": track}, "design",
                    {"preparation_regime": "new_model", "processing_model": model},
                )
                assert "Decision Review" not in text, (track, model, doc_type)
    one = app.build_concise_lifecycle_context(
        "Project Paper", {}, "design",
        {"preparation_regime": "new_model", "processing_model": "one_step"},
    )
    assert '"Resolve before the One Review"' in one


def test_new_model_gate_labels_pass_the_cycle_validator():
    """The concise bundle is all-or-nothing, so the prompt's own labels must validate."""
    for gate in ("One Review", "Technical Design Review", "Implementation Readiness Review"):
        cycle = {"primary_label": f"Resolve before the {gate}", "primary_text": "x",
                 "secondary_label": "Do not defer", "secondary_text": "y"}
        assert app._normalize_project_cycle_for_document(cycle, "Project Paper") is not None


def test_legacy_condensed_track_keeps_the_decision_review():
    text = app.build_concise_lifecycle_context(
        "PAD", {"processing_track": "consolidated_condensed"}, "design",
        {"preparation_regime": "legacy"},
    )
    assert "Resolve by Decision Review" in text


# --- finding 25: MPA phases route on their own instrument -----------------

def test_mpa_phase_routes_on_its_own_instrument():
    """OPS5.03-POL.130 para 24: ESF classification applies to a Project under an MPA Program."""
    import datetime as dt

    import regime_router
    later = dt.date(2025, 1, 10)
    assert regime_router.classify_es_regime("MPA", later) == "UNRESOLVED"
    assert regime_router.classify_es_regime("MPA", later, phase_instrument="Unknown") == "UNRESOLVED"
    assert regime_router.classify_es_regime("MPA", later, phase_instrument="IPF") == "ESF_ESS1_TO_ESS10"
    assert regime_router.classify_es_regime("MPA", later, phase_instrument="PforR") == "INSTRUMENT_SPECIFIC"


def test_regime_block_reads_the_mpa_phase_instrument():
    block = ("%%%REGIME_CONTEXT_START%%%\nconcept_decision_or_equivalent_date: 2024-05-01\n"
             "mpa_phase_instrument: IPF\n%%%REGIME_CONTEXT_END%%%")
    assert app.extract_regime_context(block, "MPA")["es_regime"] == "ESF_ESS1_TO_ESS10"
