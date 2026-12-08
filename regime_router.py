"""Pure, side-effect-free OPCS regime classifiers for the FCV screener.

Two INDEPENDENT axes (do not conflate — separate governing fields):
  * preparation regime  -> governed by the operation's OIS creation date vs
    the instrument-specific April 2026 boundary.
  * E&S regime          -> governed by the Concept Decision date vs 1 Oct 2018
    [OPS5.03-DIR.123, eff 15 Jan 2026, §III.A ¶1; ESF Policy ¶7/fn12/¶63/fn1].

Every function returns a safe fallback (unresolved/unknown/legacy) rather than
guessing when inputs are missing or contradictory, so a missing signal never
mis-asserts a regime. Sources: memory `project_opcs_july2026_process_change.md`;
spec `docs/superpowers/specs/2026-07-26-dual-regime-process-model-design.md`.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

# IPF/PforR and DPF use distinct preparation-model effective dates.
IPF_PFORR_PREPARATION_BOUNDARY = dt.date(2026, 4, 17)
DPF_PREPARATION_BOUNDARY = dt.date(2026, 4, 18)
# Compatibility alias for callers that do not yet pass the instrument family.
PREPARATION_BOUNDARY = IPF_PFORR_PREPARATION_BOUNDARY
# ESF applicability trigger: Concept Decision on/after 1 Oct 2018 -> ESF.
ES_REGIME_BOUNDARY = dt.date(2018, 10, 1)

PREPARATION_REGIMES = ("new_model", "legacy_transitional", "unresolved_policy_source")
PROCESSING_MODELS = ("one_step", "two_step", "one_review", "unknown")
ES_REGIMES = (
    "ESF_ESS1_TO_ESS10",
    "LEGACY_SAFEGUARDS",
    "PERFORMANCE_STANDARDS_OP_BP_4_03",
    "INSTRUMENT_SPECIFIC",
    "UNRESOLVED",
)

_HIGH = {"substantial", "high"}
_LOWMOD = {"low", "moderate"}


def _norm(value: Optional[str]) -> str:
    return str(value or "").strip().lower()


# --- Preparation regime ------------------------------------------------------

def classify_preparation_regime(
    ois_creation_date: Optional[dt.date],
    instrument: str = "IPF",
) -> str:
    """Classify the preparation regime from the operation's OWN OIS creation date."""
    if ois_creation_date is None:
        return "unresolved_policy_source"
    boundary = (
        DPF_PREPARATION_BOUNDARY
        if _norm(instrument) in {"dpf", "dpo"}
        else IPF_PFORR_PREPARATION_BOUNDARY
    )
    return "new_model" if ois_creation_date >= boundary else "legacy_transitional"


# --- Processing model (one/two-step) -----------------------------------------

def classify_processing_model(
    instrument: str,
    sort_overall: Optional[str] = None,
    es_risk: Optional[str] = None,
    *,
    is_af: bool = False,
    is_first_mpa_phase: bool = False,
    is_fmrf: bool = False,
    urgent_need_or_capacity: bool = False,
    small_tf_retf_le_5m: bool = False,
    series_position: Optional[str] = None,          # DPF: standalone|first|subsequent
    dpf_supplemental_or_scalable: bool = False,
    hybrid_ipf_component_esrc: Optional[str] = None,  # PforR hybrid
) -> str:
    """One-step vs two-step vs one-review, per OPS5.03-PROC.281/282 (IPF/PforR)
    and OPS5.02-PROC.113 (DPF). Returns 'unknown' when required risk data is absent.
    """
    inst = _norm(instrument)

    # --- DPF [OPS5.02-PROC.113, eff 22 May 2026] -------------------------------
    if inst in {"dpo", "dpf"}:
        pos = _norm(series_position)
        if dpf_supplemental_or_scalable:
            return "one_review"
        if pos == "subsequent":
            return "one_step"
        if pos in {"standalone", "first"}:
            return "two_step"
        return "unknown"

    # --- IPF / PforR [OPS5.03-PROC.281 one-step / .282 two-step] ----------------
    if is_first_mpa_phase:
        return "two_step"
    if is_fmrf and not is_af:
        return "two_step"
    if is_af:
        return "one_step"
    # Urgent-need and small-TF one-step triggers are IPF-family only. The PforR
    # one-step list (OPS5.04 PforR preparation procedures) is limited to the risk
    # rule plus AF, so these flags must not force a PforR operation to one-step.
    if inst != "pforr" and (urgent_need_or_capacity or small_tf_retf_le_5m):
        return "one_step"

    sort_n, es_n = _norm(sort_overall), _norm(es_risk)
    # PforR hybrid: one-step only if PforR ratings Low/Mod AND IPF-component ESRC Low/Mod.
    ratings = [sort_n, es_n]
    if inst == "pforr" and hybrid_ipf_component_esrc is not None:
        ratings.append(_norm(hybrid_ipf_component_esrc))

    if any(r in _HIGH for r in ratings if r):
        return "two_step"
    if sort_n in _LOWMOD and es_n in _LOWMOD and all((r in _LOWMOD) for r in ratings if r):
        return "one_step"
    return "unknown"


# --- E&S regime + separate operational-policy screens ------------------------

def classify_es_regime(
    instrument: str,
    concept_decision_date: Optional[dt.date] = None,
    *,
    op_bp_4_03_applies: bool = False,
    is_af: bool = False,
    parent_under_safeguard_policies: bool = False,
    af_exclusively_cost_overrun_or_gap: bool = False,
    preparation_regime: Optional[str] = None,
    ois_creation_date: Optional[dt.date] = None,
    phase_instrument: str | None = None,
) -> str:
    """E&S regime router [OPS5.03-DIR.123 §III.A ¶1; ESF Policy ¶7/fn12/¶63/fn1].

    Decision order A-F (spec §5.1). Governed by the Concept Decision date, NOT the
    OIS date. ESS1-10 apply to IPF only.

    New-model operations have no separate Concept Review step: the Initial ESRS sets
    the ESRC and is cleared before the OIS decision, so the OIS decision is the
    "Concept Decision, or equivalent". A new-model OIS (on/after the April 2026
    boundary) is well after the 1 Oct 2018 ESF trigger, so passing preparation_regime
    == new_model with the OIS date avoids a spurious UNRESOLVED for new-model IPF.
    [Confirmed via policy review; OIS-as-equivalent wording pending Help Desk.]
    """
    inst = _norm(instrument)
    if inst == "mpa":
        # Each MPA phase is itself an IPF, PforR or DPF, and the ESF risk classification applies
        # to a Project under an MPA Program (OPS5.03-POL.130 para 24): route on the phase's own
        # instrument when it is known, otherwise stay UNRESOLVED (2026-12-07 OPCS cross-check).
        phase = _norm(phase_instrument)
        if not phase or phase in {"mpa", "unknown"}:
            return "UNRESOLVED"
        return classify_es_regime(
            phase, concept_decision_date,
            op_bp_4_03_applies=op_bp_4_03_applies, is_af=is_af,
            parent_under_safeguard_policies=parent_under_safeguard_policies,
            af_exclusively_cost_overrun_or_gap=af_exclusively_cost_overrun_or_gap,
            preparation_regime=preparation_regime, ois_creation_date=ois_creation_date,
        )
    # (A) non-IPF -> route to the instrument's own E&S provisions.
    if inst not in {"ipf", "ipf-ddo", "ta", ""}:
        return "INSTRUMENT_SPECIFIC"
    # (B) Performance Standards.
    if op_bp_4_03_applies:
        return "PERFORMANCE_STANDARDS_OP_BP_4_03"
    # (C) AF addressing EXCLUSIVELY a cost overrun / financing gap, parent under
    #     Safeguard Policies -> legacy (does NOT apply if the AF adds/changes activities).
    if is_af and parent_under_safeguard_policies and af_exclusively_cost_overrun_or_gap:
        return "LEGACY_SAFEGUARDS"
    # (D)/(E) date rule. For a new-model IPF-family operation with no explicit
    # Concept Decision date, the OIS decision is the equivalent ESRC-confirmation
    # point, so fall back to the OIS creation date before returning UNRESOLVED.
    effective_concept = concept_decision_date
    if (
        effective_concept is None
        and _norm(preparation_regime) == "new_model"
        and ois_creation_date is not None
    ):
        effective_concept = ois_creation_date
    if effective_concept is None:
        return "UNRESOLVED"
    return "ESF_ESS1_TO_ESS10" if effective_concept >= ES_REGIME_BOUNDARY else "LEGACY_SAFEGUARDS"


def op_7_50_screen(*, mentions_international_waterway: bool) -> bool:
    """OP/BP 7.50 International Waterways — a separate screen alongside the E&S regime."""
    return bool(mentions_international_waterway)


def op_7_60_screen(*, mentions_disputed_territory: bool) -> bool:
    """OP/BP 7.60 Disputed Territories — a separate screen alongside the E&S regime."""
    return bool(mentions_disputed_territory)


# --- Regime-aware action_timing vocabulary -----------------------------------

_LEGACY_TIMING = (
    "flag-for-preparation", "required-before-appraisal",
    "required-before-board", "next-series", "supervision",
)
_NEW_IPF_TIMING = (
    "shortly-after-OIS", "before-TD-review", "at-TD-review", "between-TD-and-IR",
    "before-IR", "at-IR", "before-One-Review", "at-One-Review",
    "before-negotiations", "before-Board", "during-implementation-support",
)


def action_timing_vocab(preparation_regime: str, instrument: str) -> tuple:
    """Allowed action_timing values for this regime. Legacy is unchanged from the
    current app enum; new-model IPF/PforR use the OIS/TD/IR/One-Review vocabulary
    (spec §5.3). DPF/PforR extensions layer on the new-model set at the call site.
    """
    if _norm(preparation_regime) == "new_model":
        return _NEW_IPF_TIMING
    return _LEGACY_TIMING


# Best-effort remap of a legacy timing string onto the new-model vocabulary so a
# model that emits the old value in new-model mode is corrected, never "appraisal".
_TIMING_REMAP_TO_NEW = {
    "flag-for-preparation": "shortly-after-OIS",
    "required-before-appraisal": "before-TD-review",
    "required-before-board": "before-Board",
    "next-series": "before-negotiations",
    "supervision": "during-implementation-support",
}


_ONE_STEP_MODELS = {"one_step", "one_review"}
_TWO_STEP_ONLY = {"before-TD-review", "at-TD-review", "between-TD-and-IR", "before-IR", "at-IR"}


_TD_PASSED_REMAP = {"before-TD-review": "before-IR", "at-TD-review": "before-IR"}


def resolve_action_timing(raw_timing: str, preparation_regime: str, instrument: str,
                          processing_model: str = "unknown", td_review_held: str = "unknown") -> str:
    """See _resolve_action_timing; once the Technical Design Review has been held (two-step), a
    TD-review deadline has passed, so it moves to the Implementation Readiness Review (Chad live
    run, 2026-12-08)."""
    value = _resolve_action_timing(raw_timing, preparation_regime, instrument, processing_model)
    if (_norm(preparation_regime) == "new_model" and _norm(td_review_held) == "true"
            and _norm(processing_model) not in _ONE_STEP_MODELS):
        return _TD_PASSED_REMAP.get(value, value)
    return value


def _resolve_action_timing(raw_timing: str, preparation_regime: str, instrument: str,
                           processing_model: str = "unknown") -> str:
    """Validate/normalise a timing string against the regime vocabulary.

    - new-model: if raw is already valid, keep it; else remap a known legacy value;
      else fall back to 'shortly-after-OIS' (never 'before appraisal'). A one-step operation has
      no TD or IR review, so the design deadline is the One Review and two-step values are mapped
      to it; a DPF keeps 'next-series' (its follow-up is the next operation in the series).
    - legacy: keep valid legacy values; unknown -> 'flag-for-preparation'.
    """
    raw = str(raw_timing or "").strip()
    if _norm(preparation_regime) == "new_model":
        one_step = _norm(processing_model) in _ONE_STEP_MODELS
        if raw == "next-series" and _norm(instrument) in {"dpf", "dpo"}:
            return raw
        if raw in _NEW_IPF_TIMING:
            if one_step and raw in _TWO_STEP_ONLY:
                return "before-One-Review"
            return raw
        if raw == "required-before-appraisal" and one_step:
            return "before-One-Review"
        return _TIMING_REMAP_TO_NEW.get(raw, "shortly-after-OIS")
    vocab = action_timing_vocab(preparation_regime, instrument)
    if raw in vocab:
        return raw
    return raw if raw in _LEGACY_TIMING else "flag-for-preparation"
