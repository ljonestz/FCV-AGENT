"""User-selected review stage and the due-diligence checklist (Render build).

The upload screen asks where the operation is in the review process. The
answer is optional: an empty answer, or "Not sure", leaves the run exactly as
it is today (document detection plus ``regime_router`` decide the route).

When the user picks a stage, it is treated as their assertion:
- ``apply_review_stage`` pins the preparation regime / processing model that
  drive the regime header, timing vocabulary and reference floors;
- ``review_stage_prompt_block`` adds a short framing block to Stage 2 and 3;
- ``stage_conflict_notice`` returns one neutral sentence when the documents
  look different from the choice.

The checklist question wording follows the FCV due-diligence proposal
(October 2026), Annex I and the seven key questions; cleared for the repo by
the owner on 2026-11-16. The model returns only ``question_id`` and a plain
note; the question text is held here so the model never rewrites it.
"""

from __future__ import annotations

import json
import re

AUTO = ""

# key -> (label, group, column, regime override, processing model override)
# column: which checklist question set applies ("td", "ir", "impl", "key");
# None means no checklist (legacy process).
REVIEW_STAGES: dict[str, dict] = {
    "td": {
        "label": "Technical Design review",
        "group": "new",
        "column": "td",
        "regime": "new_model",
        "processing_model": "two_step",
    },
    "ir": {
        "label": "Implementation Readiness review",
        "group": "new",
        "column": "ir",
        "regime": "new_model",
        "processing_model": "two_step",
    },
    "one_review": {
        "label": "One Review",
        "group": "new",
        "column": "key",
        "regime": "new_model",
        "processing_model": "one_step",
    },
    "concept": {
        "label": "Concept stage (PCN / PID, legacy process)",
        "group": "legacy",
        "column": "td",
        "regime": "legacy_transitional",
        "processing_model": None,
    },
    "appraisal": {
        "label": "Appraisal / Decision Review (PAD, legacy process)",
        "group": "legacy",
        "column": "key",
        "regime": "legacy_transitional",
        "processing_model": None,
    },
    "af_restructuring": {
        "label": "Additional Financing or Restructuring",
        "group": "either",
        "column": "impl",
        "regime": None,
        "processing_model": None,
    },
}

_ALIASES = {"auto": AUTO, "not_sure": AUTO, "detect": AUTO, "none": AUTO}

CHECKLIST_ELEMENTS: list[tuple[str, str]] = [
    ("context", "Country context and FCV risks"),
    ("design", "Operational design and targeting"),
    ("feasibility", "Implementation and operational feasibility"),
    ("engagement", "Stakeholder engagement and grievance redress"),
    ("risk", "Risk management and adaptation"),
    ("results", "Results framework and monitoring"),
    ("actors", "Security actors, elite structures and non-state actors"),
]

CHECKLIST_QUESTIONS: dict[str, dict[str, str]] = {
    "context": {
        "key": ("Does the operation respond to the country context, priority FCV drivers, risks, "
                "resilience factors, or trajectory-shifting opportunities identified through "
                "diagnostics and country engagement?"),
        "td": ("Do current diagnostics identify priority risks, drivers, resilience and political "
               "economy? Do the PDO, Theory of Change and components reflect FCV context and "
               "relevant opportunities?"),
        "ir": ("Have teams validated the FCV analysis and design assumptions against current "
               "conditions before implementation?"),
        "impl": "Have shifts in conflict, displacement, governance or politics changed relevance or assumptions?",
    },
    "design": {
        "key": ("Are project development objectives, Theory of Change, beneficiaries, geographic "
                "targeting, activities, institutional arrangements, and partnerships designed in a "
                "manner that will not exacerbate FCV risks?"),
        "td": ("Are objectives, components, beneficiaries, geography and delivery appropriate, "
               "inclusive, free of exclusion risks and designed to avoid tensions?"),
        "ir": ("Are targeting criteria and delivery arrangements ready to apply the agreed "
               "inclusive, context-appropriate design?"),
        "impl": "Do targeting and delivery remain appropriate for displaced or hard-to-reach groups?",
    },
    "feasibility": {
        "key": ("Can the operation be implemented effectively under FCV conditions, taking into "
                "account governance and institutional capacity, access constraints, security risks, "
                "implementation arrangements, and available FCV operational flexibilities?"),
        "td": ("Have capacity, access, security, data and delivery constraints informed design? Are "
               "Procurement/HEIS, FM and ESF flexibilities justified?"),
        "ir": "Are roles, partners, costs and delivery arrangements feasible and ready for implementation?",
        "impl": "Are capacity, partners, supervision and remote-delivery arrangements still adequate?",
    },
    "engagement": {
        "key": ("Who needs to participate, and what barriers could exclude affected groups? Are "
                "consultation, communication, citizen engagement and grievance mechanisms safe, "
                "accessible and ready to operate?"),
        "td": "Who needs to participate, and what barriers could exclude affected groups?",
        "ir": ("Are consultation, communication, citizen engagement and grievance mechanisms safe, "
               "accessible and ready to operate?"),
        "impl": "Do participation and grievance arrangements remain inclusive and effective?",
    },
    "risk": {
        "key": ("Have FCV-related risks and potential unintended consequences been identified and are "
                "there adequate mitigation and adaptive management measures throughout implementation?"),
        "td": ("What unintended effects and fiduciary, institutional or operational risks could arise? "
               "Do mitigation measures match identified risks and enable adaptation?"),
        "ir": "Are the proposed mitigation, safeguard and accountability arrangements ready to operate?",
        "impl": ("Have risks or unintended effects changed? What adjustments to sequencing or delivery "
                 "are needed?"),
    },
    "results": {
        "key": ("Will the operation be able to monitor, demonstrate, and learn from its contribution to "
                "development outcomes, resilience, and (where relevant) the reduction of FCV drivers or "
                "strengthening of resilience?"),
        "td": "Are results realistic? Is there a plausible opportunity to address FCV drivers or resilience?",
        "ir": ("Are monitoring arrangements ready to track development and relevant FCV outcomes, "
               "changing risks and early warnings?"),
        "impl": "Does timely evidence inform course correction and demonstrate relevant FCV contributions?",
    },
    "actors": {
        "key": ("Could security actors, elite capture or non-state actors affect the operation? Are "
                "partnerships, safeguards and accountability arrangements ready to address interfaces "
                "with these actors and associated risks?"),
        "td": "Could security actors, elite capture or non-state actors affect the operation?",
        "ir": ("Are partnerships, safeguards and accountability arrangements ready to address "
               "interfaces with these actors and associated risks?"),
        "impl": "Have these relationships changed, requiring revised partnerships or mitigation?",
    },
}

COLUMN_LABELS = {
    "td": "Concept / Technical Design - light upstream framing",
    "ir": "Implementation Readiness - full operational check",
    "impl": "Mid-cycle / Implementation - adaptation check",
    "key": "Appraisal / One Review - full operational check",
}

CALIBRATION_NOTES = {
    "td": (
        "Light upstream check (Concept / Technical Design). Covers FCV context, theory of change, "
        "targeting and exclusion logic, draft E&S/PPSD signals, and PDO indicators; finished "
        "operational manuals, TPM/UN contracts, detailed triggers, and M&E baselines or targets "
        "are not expected at this stage."
    ),
    "ir": (
        "Full operational check (Implementation Readiness). Tests final targeting, SORT residual "
        "risks, approved E&S/PPSD packages (respecting Paragraph 12 deferrals where ESCP timelines "
        "apply), draft POM and CERC/reallocation triggers, and a full Results Framework."
    ),
    "key": (
        "Full operational check (Appraisal / One Review). Tests implementation readiness across "
        "targeting, SORT residual risks, E&S/PPSD packages (respecting Paragraph 12 deferrals), "
        "draft POM and CERC/reallocation triggers, and Results Framework baselines and monitoring."
    ),
    "impl": (
        "Mid-cycle adaptation check (AF / Restructuring / Implementation). Tests how shifting FCV, "
        "security, or displacement conditions are reflected in CPF/PDO alignment, E&S risk updates, "
        "adapted POM triggers, and third-party delivery performance; a full redo of the original "
        "FCV diagnostic is not expected."
    ),
}

LEGACY_CHECKLIST_NOTE = (
    "A due-diligence checklist is not needed for this operation: the checklist follows the "
    "new operating model reviews (Technical Design, Implementation Readiness or One Review), "
    "and this operation follows the legacy preparation process."
)

# 2026-12-30 readout update: every review shows all seven questions, collapsed by default and
# placed last, each with an indicative read and one flowing prose paragraph (legacy saved sessions
# with Shows / Missing / To check fields still render).
CHECKLIST_MIN_ROWS = 7
CHECKLIST_MAX_ROWS = 7
_NOTE_MAX_CHARS = 650
_FIELD_MAX_CHARS = 360

READS: dict[str, str] = {
    "largely": "Largely addressed",
    "partly": "Partly addressed",
    "not_evident": "Not evident in the documents reviewed",
    "not_material": "Not material for this operation",
}
READ_DEFINITIONS = (
    "Largely addressed: the documents cover the question, with minor gaps. "
    "Partly addressed: some elements are in place and material gaps remain. "
    "Not evident in the documents reviewed: nothing on this question was found in the documents supplied. "
    "Not material for this operation: the question does not apply, and the row says why."
)
CHECKLIST_INTRO = (
    "One row for each of the seven due-diligence questions: an indicative read and a short note "
    "answering the question directly, covering what the documents show, what was not found, and "
    "what the FCV reviewer could check, with related priorities in brackets. The indicative read "
    "is the tool's first pass for the reviewer to confirm, correct or override; it is not a rating "
    "of the project."
)

_REVIEW_FOCUS = {
    "td": ("whether the FCV context, key risks and relevant diagnostics have been identified; whether "
           "the intervention is appropriate given the political, institutional and security context; "
           "whether beneficiary selection and geographic targeting may create risks of exclusion or "
           "tensions; and whether opportunities exist to strengthen resilience or address FCV drivers"),
    "ir": ("whether components and implementation arrangements remain fit for purpose given FCV "
           "realities; whether stakeholder engagement, targeting and grievance mechanisms are adapted to "
           "the context and ready to operate; whether implementation, fiduciary, security, institutional "
           "and operational risks are adequately addressed; and whether results can reasonably be "
           "achieved without exacerbating FCV dynamics"),
    "one_review": ("both design questions (FCV context and diagnostics, appropriateness of the "
                   "intervention, targeting risks, resilience opportunities) and readiness questions "
                   "(arrangements, engagement and grievance mechanisms, and risk measures ready to "
                   "operate), since this single review covers both"),
    "af_restructuring": ("whether FCV risks have evolved since approval; whether geographic targeting, "
                         "implementation arrangements and mitigation measures remain appropriate; and "
                         "what adaptation the changes in conflict, insecurity, displacement, governance "
                         "or political conditions require"),
}

_REVIEW_TIMING = {
    "td": ("The current gate is the Technical Design review. Time actions as at-TD-review, "
           "between-TD-and-IR, before-IR, before-negotiations, before-Board or "
           "during-implementation-support; do not time actions for a gate already passed "
           "(shortly-after-OIS)."),
    "ir": ("The current gate is the Implementation Readiness review; the Technical Design review has "
           "passed. Time actions as at-IR, before-negotiations, before-Board or "
           "during-implementation-support; do not use before-TD-review, at-TD-review or "
           "between-TD-and-IR."),
    "one_review": ("The current gate is the One Review. Time actions as at-One-Review, "
                   "before-negotiations, before-Board or during-implementation-support; do not use "
                   "TD/IR timing."),
    "concept": ("This is the legacy process at concept stage. Use the legacy timing vocabulary (during "
                "preparation, before appraisal, at Decision Review, before negotiations, before Board, "
                "during implementation). Do not use Technical Design, Implementation Readiness or One "
                "Review timing."),
    "appraisal": ("This is the legacy process at appraisal / Decision Review. Use the legacy timing "
                  "vocabulary (before Decision Review, before negotiations, before Board, during "
                  "implementation). Do not use Technical Design, Implementation Readiness or One Review "
                  "timing."),
    "af_restructuring": ("Time actions as before approval of the Additional Financing or restructuring, "
                         "or during implementation support."),
}


def normalize_review_stage(value) -> str:
    """Return a known stage key, or AUTO ("") for empty / not sure / unknown."""
    key = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    key = _ALIASES.get(key, key)
    return key if key in REVIEW_STAGES else AUTO


def apply_review_stage(regime_context: dict | None, review_stage) -> dict:
    """Return the regime context the run should use.

    AUTO returns the input unchanged (same object contents) so runs without a
    selection are byte-for-byte as today. A selected stage pins the regime and,
    for new-model stages, the processing model. The detected values are kept
    under ``detected_*`` keys for the conflict notice.
    """
    regime = dict(regime_context or {})
    stage = normalize_review_stage(review_stage)
    if stage == AUTO:
        return regime
    spec = REVIEW_STAGES[stage]
    regime.setdefault("detected_preparation_regime", regime.get("preparation_regime", "unresolved_policy_source"))
    regime.setdefault("detected_processing_model", regime.get("processing_model", "unknown"))
    if spec["regime"]:
        regime["preparation_regime"] = spec["regime"]
    if spec["processing_model"]:
        regime["processing_model"] = spec["processing_model"]
    regime["review_stage"] = stage
    return regime


def stage_conflict_notice(regime_context: dict | None, review_stage) -> str:
    """One neutral sentence when the selection and detection materially disagree."""
    stage = normalize_review_stage(review_stage)
    if stage == AUTO:
        return ""
    spec = REVIEW_STAGES[stage]
    regime = regime_context or {}
    detected = str(regime.get("detected_preparation_regime", regime.get("preparation_regime", "")) or "").lower()
    detected_pm = str(regime.get("detected_processing_model", regime.get("processing_model", "")) or "").lower()
    looks = ""
    if spec["group"] == "new" and detected == "legacy_transitional":
        looks = "a legacy-process operation"
    elif spec["group"] == "legacy" and detected == "new_model":
        looks = "a new operating model operation"
    elif stage in {"td", "ir"} and detected == "new_model" and detected_pm in {"one_step", "one_review"}:
        looks = "a one-step (One Review) operation"
    elif stage == "one_review" and detected == "new_model" and detected_pm == "two_step":
        looks = "a two-step (Technical Design and Implementation Readiness) operation"
    if not looks:
        return ""
    return f"The documents look like {looks}; the note is framed for the {spec['label']} as chosen."


def review_stage_prompt_block(review_stage) -> str:
    """Stage 2/3 framing block for a selected stage; "" when nothing was selected."""
    stage = normalize_review_stage(review_stage)
    if stage == AUTO:
        return ""
    spec = REVIEW_STAGES[stage]
    nl = chr(10)
    lines = [
        "REVIEW STAGE (selected by the user)",
        (f"- The user has said this operation is at the {spec['label']}. Frame the advice for that "
         "review. Where the documents suggest a different stage, follow the user's choice and do not "
         "argue the point."),
    ]
    focus = _REVIEW_FOCUS.get(stage)
    if focus:
        lines.append(f"- At this review the advice concentrates on {focus}.")
    lines.append(f"- {_REVIEW_TIMING[stage]}")
    return nl.join(lines) + nl + nl


def checklist_column(review_stage, regime_context: dict | None, review_mode: str = "design", doc_type: str = ""):
    """Return ("td"|"ir"|"impl"|"key", "") for every screening, calibrated to appraisal stage.

    Every screening now generates a stage-tailored due-diligence checklist by default:
    - Implementation reviews (MTR/ISR) or AF/Restructuring -> "impl" (mid-cycle adaptation).
    - Selected review stage -> uses that stage's calibrated column ("td" for Concept/TD light
      upstream framing; "ir" for IR; "key" for One Review / Appraisal; "impl" for AF/Restructuring).
    - Auto-detect (blank) -> calibrates from doc_type / regime_context: Concept/PCN/PID get "td"
      (light upstream); AF/Restructuring/ISR/MTR get "impl"; PAD/Project Paper/DPF/PforR get "key".
    """
    if str(review_mode or "").strip().lower() == "implementation":
        return "impl", ""
    stage = normalize_review_stage(review_stage)
    if stage != AUTO:
        column = REVIEW_STAGES[stage]["column"] or "key"
        return column, ""
    dt = str(doc_type or (regime_context or {}).get("document_type", "") or "").strip().lower()
    if re.search(r"\b(?:pcn|concept|pid|td|technical\s+design)\b", dt):
        return "td", ""
    if re.search(r"\b(?:restructur\w*|additional\s+financing|af|isr|mtr)\b", dt):
        return "impl", ""
    if _is_new_model(regime_context):
        rc = regime_context or {}
        model = str(rc.get("processing_model", "") or "").strip().lower()
        if model == "two_step":
            td_held = str(rc.get("td_review_held", "") or "").strip().lower()
            ir_held = str(rc.get("ir_review_held", "") or "").strip().lower()
            if td_held == "true" and ir_held != "true":
                return "ir", ""
            if td_held == "false":
                return "td", ""
    return "key", ""


def _is_new_model(regime_context) -> bool:
    return str((regime_context or {}).get("preparation_regime", "") or "").strip().lower() == "new_model"


def checklist_column_label(column, regime_context=None, review_stage=None) -> str:
    """Short stage label for the checklist header, e.g. "Appraisal / Decision Review" for a legacy PAD."""
    column = str(column or "").strip().lower()
    if column == "td":
        return "Technical Design" if _is_new_model(regime_context) else "Concept / Technical Design"
    if column == "ir":
        return "Implementation Readiness"
    if column == "impl":
        return "Additional Financing / Restructuring / Implementation"
    if column == "key":
        stage = normalize_review_stage(review_stage)
        if stage == "one_review" or (stage == AUTO and _is_new_model(regime_context)):
            return "One Review"
        return "Appraisal / Decision Review"
    return ""


_AF_RE = re.compile(r"\b(?:additional\s+financing|af)\b", re.IGNORECASE)
_RESTRUCTURING_RE = re.compile(r"\brestructur\w*", re.IGNORECASE)
_CONCEPT_RE = re.compile(r"\b(?:pcn|concept|pid)\b", re.IGNORECASE)
_APPRAISAL_RE = re.compile(r"\b(?:pad|project\s+paper|program\s+(?:paper|document))\b|appraisal", re.IGNORECASE)


def next_review_label(review_stage, regime_context=None, doc_type: str = "",
                      review_mode: str = "design") -> str:
    """Name of the upcoming review for the "Before the ... review" close.

    A selected stage wins; otherwise the regime and document type decide. Two-step new-model
    documents with no selection cannot be told apart (TD or IR), so they get "next review".
    Implementation reviews never get a design-stage label: an approved PAD under implementation
    is heading to supervision, a restructuring or Additional Financing, not a Decision Review.
    """
    stage = normalize_review_stage(review_stage)
    dt = str(doc_type or (regime_context or {}).get("document_type", "") or "")
    implementation = str(review_mode or "").strip().lower() == "implementation"
    fixed = {"td": "Technical Design Review", "ir": "Implementation Readiness Review",
             "one_review": "One Review", "appraisal": "Decision Review", "concept": "Concept Review"}
    if stage in fixed and not implementation:
        return fixed[stage]
    is_af, is_rs = bool(_AF_RE.search(dt)), bool(_RESTRUCTURING_RE.search(dt))
    if stage == "af_restructuring" or is_af or is_rs:
        if is_af and not is_rs:
            return "Additional Financing review"
        if is_rs and not is_af:
            return "restructuring review"
        return "Additional Financing or restructuring review"
    if implementation:
        return "next review"
    if _is_new_model(regime_context):
        rc = regime_context or {}
        model = str(rc.get("processing_model", "") or "").strip().lower()
        if model in {"one_step", "one_review"}:
            return "One Review"
        if model == "two_step":
            td_held = str(rc.get("td_review_held", "") or "").strip().lower()
            ir_held = str(rc.get("ir_review_held", "") or "").strip().lower()
            if td_held == "true" and ir_held != "true":
                return "Implementation Readiness Review"
            if td_held == "false":
                return "Technical Design Review"
        return "next review"
    if _CONCEPT_RE.search(dt):
        return "Concept Review"
    if _APPRAISAL_RE.search(dt):
        return "Decision Review"
    return "next review"


# What the documents under review should settle, and what can follow, by upcoming review
# (editorial rules 2026-12-04; provisional until OPCS confirms the mapping).
def _h(settle: str, follow: str) -> dict:
    return {"settle": settle, "follow": follow}


_REVIEW_HORIZONS = {
    "Technical Design Review": _h(
        "the context and diagnostics, the PDO and theory of change, targeting, the delivery model "
        "given access and security, whether procurement, FM and ESF flexibilities are needed, and "
        "whether FCV opportunities exist",
        "Implementation Readiness can take the final Operations Manual, detailed triggers, "
        "baselines and readiness to operate"),
    "Implementation Readiness Review": _h(
        "arrangements, accountabilities, risk measures, grievance mechanisms and monitoring, ready "
        "to operate",
        "only items held by a dated ESCP commitment or an effectiveness or disbursement condition "
        "can follow, then first sites and Mid-Term Review checks"),
    "One Review": _h(
        "design and readiness together, since there is no later design review",
        "only dated commitments and effectiveness or disbursement conditions can follow; open "
        "design choices never wait"),
    "Decision Review": _h(
        "the commitments in the PAD, ESCP, PPSD and Results Framework",
        "after approval, Operations Manual detail, state or local plans and first sites can "
        "follow only where a condition or dated commitment holds them"),
    "Concept Review": _h(
        "the diagnosis, the theory of change, targeting and the delivery model given access and "
        "security",
        "appraisal can take the detailed instruments and commitments"),
    "Additional Financing review": _h(
        "what is needed to approve the added or scaled activities: performance so far and "
        "fiduciary and E&S readiness for the new scope",
        "rollout of the added activities under dated commitments, then the next ISR"),
    "restructuring review": _h(
        "the proposed changes, revised risks, theory of change and results, and any legal or "
        "implementation amendments",
        "rollout of the changed parts, then the next ISR and Mid-Term Review"),
    "Additional Financing or restructuring review": _h(
        "what is needed to approve the added activities or the proposed changes, with revised "
        "risks and results",
        "rollout under dated commitments, then the next ISR"),
}


def after_review_label(label: str) -> str:
    """Lead-in for the second line of the close: what can follow the named review."""
    return {"Technical Design Review": "At Implementation Readiness",
            "Concept Review": "At appraisal", "next review": "Later"}.get(label, "After approval")


def _instrument_family(instrument: str, doc_type: str) -> str:
    text = f"{instrument or ''} {doc_type or ''}".casefold()
    if any(k in text for k in ("dpf", "dpo", "development policy", "program document")):
        return "dpf"
    if any(k in text for k in ("pforr", "p4r", "program-for-results", "program for results", "program paper")):
        return "pforr"
    return "ipf"


# Instrument variants of the horizons (OPCS review, 2026-12-08): the IPF wording names the PAD, ESCP
# and PPSD and a Mid-Term Review, which a DPF does not have (OPS5.02-PROC.113 follows up through the ISR
# and the next operation in a series) and which a PforR expresses through its own instruments.
_HORIZON_VARIANTS = {
    ("dpf", "Decision Review"): _h(
        "the prior actions, the policy and results matrix, and the Program Document's analysis of "
        "poverty, social, environmental and fiduciary effects",
        "after approval, follow-up runs through the ISR and, in a series, the indicative triggers for "
        "the next operation"),
    ("dpf", "Implementation Readiness Review"): _h(
        "the prior actions, the results matrix and the monitoring arrangements, ready for approval",
        "only items the next operation's triggers or the ISR will track can follow"),
    ("pforr", "Decision Review"): _h(
        "the Program Action Plan, the DLIs and their verification, the ESSA and Fiduciary Systems "
        "Assessment actions, and the Results Framework",
        "after approval, Program Operations Manual detail can follow only where a dated Program Action "
        "Plan item or a DLI holds it"),
    ("pforr", "Implementation Readiness Review"): _h(
        "the Program Action Plan, DLI verification protocols, grievance arrangements and monitoring, "
        "ready to operate",
        "only items held by a dated Program Action Plan action or a DLI can follow, then the first "
        "verification and the next ISR"),
}


_DEFERRAL_HOLDERS = {
    "ipf": "a dated ESCP commitment, an effectiveness or disbursement condition",
    "dpf": "an indicative trigger for the next operation in the series or an ISR follow-up",
    "pforr": "a dated Program Action Plan action, a DLI or a disbursement condition",
}


def before_review_prompt_block(review_stage, regime_context=None, doc_type: str = "",
                               field_prefix: str = "concise_readout.", review_mode: str = "design",
                               instrument: str = "") -> str:
    """Stage 3 instruction for the concise before_review and review_close fields.

    ``field_prefix`` names the JSON object that holds them ("readout." on the Climate-FCV call)."""
    label = next_review_label(review_stage, regime_context, doc_type, review_mode)
    family = _instrument_family(instrument, doc_type)
    horizon = (_HORIZON_VARIANTS.get((family, label)) or _REVIEW_HORIZONS.get(label) or _h(
        "the commitments in the documents under review", "implementation and supervision"))
    settle, follow = horizon["settle"], horizon["follow"]
    after = after_review_label(label)
    nl = "\n"
    return (
        nl + nl + f"BEFORE THE {label.upper()} ({field_prefix}before_review and {field_prefix}review_close)" + nl
        + f"- The upcoming review is the {label}. Before it, the documents under review should settle "
        + f"{settle}. What can follow: {follow}." + nl
        + f"- An item can wait only if {_DEFERRAL_HOLDERS[family]}, or a later review already holds it; "
        + "otherwise the documents under review should "
        + "commit to it now. Say which of these holds each deferred item." + nl
        + f"- ONE MILESTONE: wherever this JSON names the next review (summary, snapshot, priorities, "
        + f"checklist notes, timing labels), call it the {label}. Do not name a different gate (such "
        + "as appraisal, approval, negotiations or the Decision Review) as the next one; a later gate "
        + f"may appear only as later, after the {label}." + nl
        + "- Keep deferrals consistent: an item the summary calls the decisive or main gap cannot be "
        + "treated here as safely deferred; if a deferral is acceptable, say so in both places." + nl
        + "- before_review.for_review: one or two plain sentences, 35 to 70 words, saying what the "
        + "documents under review need to commit to, naming the document for each item. Tie it to the "
        + "summary's main message. No housekeeping and no pointer to the detailed note." + nl
        + "- before_review.after_approval: one or two plain sentences, 25 to 55 words, saying what "
        + f"can follow and what holds it (the display labels it \"{after}:\")." + nl
        + "- review_close: exactly three paragraphs, about 150 to 220 words in total, closing the "
        + "priority actions in the detailed note. Paragraph 1 states the one aim the priorities share "
        + "and that not all of them need to be finished by this review. Paragraph 2 says what the "
        + "review should be able to answer, phrased as questions, then the commitments each document "
        + "under review can carry with priority numbers in brackets, then any document checks (such "
        + "as an inconsistent rating or status). Paragraph 3 says what can follow, what holds it, and "
        + "where supervision takes over. Never write \"reviewers are likely to ask\" or predict what "
        + "reviewers will do." + nl
    )


def checklist_calibration_note(column: str) -> str:
    return CALIBRATION_NOTES.get(str(column or "").strip().lower(), "")


def question_id(element: str, column: str) -> str:
    return f"{element}_{column}"


def question_text(qid: str) -> tuple[str, str]:
    """Return (element label, question) for a known id, else ("", "")."""
    element, _, column = str(qid or "").rpartition("_")
    labels = dict(CHECKLIST_ELEMENTS)
    if element in CHECKLIST_QUESTIONS and column in CHECKLIST_QUESTIONS[element]:
        return labels[element], CHECKLIST_QUESTIONS[element][column]
    return "", ""


def checklist_prompt_block(column, is_climate: bool = False, has_priorities: bool = True) -> str:
    """Stage 3 instruction asking for the ``dd_checklist`` JSON field, calibrated by stage."""
    if not column:
        return ""
    nl = chr(10)
    rows = [
        f'- "{question_id(element, column)}" ({label}): {CHECKLIST_QUESTIONS[element][column]}'
        for element, label in CHECKLIST_ELEMENTS
    ]
    count_rule = "an array of exactly 7 objects, one for each question below, in the order listed"
    if column == "td":
        stage_rule = (
            "CALIBRATION (EARLY / UPSTREAM STAGE - TD / CONCEPT / PCN): Keep expectations light and "
            "proportionate to an early review. Check FCV context and risks, theory of change, "
            "beneficiary and geographic targeting/exclusion logic, draft E&S (ESRS/ESCP/SEP) and "
            "PPSD signals, preliminary implementation arrangements, and PDO indicators. Do NOT "
            "fault the document for lacking a finished Project Operations Manual (POM), full economic "
            "analysis, detailed operational triggers or phase-transition triggers, TPM or UN agency contracts, or M&E baselines "
            "and targets that are not expected until IR/Appraisal." + nl
        )
    elif column in ("ir", "key"):
        stage_rule = (
            "CALIBRATION (PRE-APPROVAL READINESS - IR / ONE REVIEW / APPRAISAL / PAD): Test "
            "implementation readiness across final targeting/exclusion logic, SORT residual risks, "
            "approved E&S and PPSD packages, draft POM and CERC/reallocation triggers, and a full "
            "Results Framework with baselines, targets, and verification arrangements. Respect "
            "legitimate Paragraph 12 E&S deferrals (where the ESCP sets timelines and field works "
            "wait until instruments and the GRM are operational), simplified PPSDs, unidentified "
            "subproject site instruments, and unsigned TPM contracts; do not penalize those as gaps." + nl
        )
    elif column == "impl":
        stage_rule = (
            "CALIBRATION (MID-CYCLE - AF / RESTRUCTURING / IMPLEMENTATION): Focus on how FCV, "
            "security, displacement, or governance shifts affect CPF/PDO alignment, E&S risk "
            "classification, targeting, POM or Results Framework triggers, and TPM or third-party "
            "delivery performance. Do NOT expect a full redo of the original FCV diagnostic." + nl
        )
    else:
        stage_rule = ""
    climate_rule = ""
    if is_climate:
        if column == "td":
            climate_rule = (
                "CLIMATE-FCV EMPHASIS (UPSTREAM): Within these elements, note climate-hazard-to-conflict "
                "compounding pathways, early climate screening signals, and pastoralist/land/water "
                "exclusion risks where present in the assessment. Do not frame FCV responsiveness as "
                "a mandatory policy requirement." + nl
            )
        else:
            climate_rule = (
                "CLIMATE-FCV EMPHASIS: Within these elements, note climate-hazard-to-conflict "
                "compounding pathways, maladaptation or land/water/resource-capture mitigation, "
                "pastoralist or mobility inclusion, residual climate risk in Key Risks, climate or "
                "resilience indicators, and CERC/Rapid Response Option coordination where present in "
                "the assessment. Do not frame FCV responsiveness as a mandatory policy requirement." + nl
            )
    note_field_rule = (
        '"note": "<2 or 3 crisp plain sentences, 45 to 75 words total, opening with a natural '
        'indicative verdict and citing relevant priorities in brackets, e.g. (Priorities 1 and 3)>"}'
        if has_priorities
        else '"note": "<2 or 3 crisp plain sentences, 45 to 75 words total, opening with a natural '
        'indicative verdict; do NOT cite priority numbers because no ranked priorities were produced>"}'
    )
    return (
        nl + nl + "DUE-DILIGENCE CHECKLIST (one extra top-level field in the same JSON block)" + nl
        + f'Add "dd_checklist": {count_rule}. Each object is {{"question_id": "<id below>", '
        + '"read": "largely" | "partly" | "not_evident" | "not_material", ' + note_field_rule + "." + nl
        + "STYLE FOR note: Write 2 or 3 crisp, separate plain sentences (45 to 75 words total, "
        + "each under 24 words). Select the 1 or 2 most material points for this question instead "
        + "of cataloging every risk, group, or safeguard. Limit each sentence to 1 or 2 commas "
        + "(excluding commas inside priority brackets) and avoid lists of 3 or more items, "
        + "trailing -ing riders (such as 'leaving...', 'giving...', 'naming...'), and passive "
        + "chains. Open each note with a clear, natural indicative verdict tailored to this "
        + "element (what holds up, what lags, or what is missing from view). Never repeat the "
        + "read badge wording ('largely addressed', 'partly addressed', 'not evident', 'not "
        + "material'). Vary openings across the 7 rows: lead with the aspect, risk, or gap "
        + "rather than starting rows with 'The PID', 'The PAD', 'The PDO', or 'The design', and "
        + "never repeat the same opening verb. Do not use self-referential filler ('The "
        + "assessment notes...'). Where a material gap appears, scope it to what is visible in "
        + "this draft or the text without repeating 'not found in the documents supplied' word "
        + "for word in every row. End every note (except not_material) with one short, actionable "
        + "reviewer check naming what to confirm, ask or review next; a statement that something "
        + "is not visible is not a check. Vary how the checks open: no more than two of the 7 "
        + "notes may open their check with the same words (such as 'Confirm whether'). Do not "
        + "say what the results framework, indicators or monitoring contain unless the "
        + "assessment states it. Do NOT use 'Shows:', 'Missing:', or 'To check:' labels, headings, "
        + "bullet points, or em dashes." + nl
        + stage_rule
        + climate_rule
        + "READS (an indicative first pass for the FCV reviewer to confirm, correct or override; not a "
        + "rating of the project): largely = the documents cover the question, with minor gaps; partly = "
        + "some elements are in place and material gaps remain (a partial safeguard is partly, not "
        + "not_evident); not_evident = nothing on this question was found in the documents supplied; "
        + "not_material = the question does not apply to this operation (say why plainly in note). "
        + "If note names a material gap, do not use read='largely' (use 'partly'). "
        + "Use not_material rarely." + nl
        + "RULES: Point to a priority or named section rather than restating the analysis. "
        + "Frame unverified gaps as not visible in the documents reviewed, not as established "
        + "project facts. On implementation feasibility, include one short sentence asking "
        + "whether Procurement/HEIS, FM, and ESF flexibilities for FCV settings have been "
        + "considered; do not assert they are absent unless the text says so. Name political "
        + "economy analysis under country context or security and elite actors where it "
        + "matters. Where humanitarian or peacebuilding actors work in the project area, say in "
        + "the implementation or stakeholder row whether coordination with them is visible in "
        + "the document (humanitarian-development-peace coordination). Fixed WBG/FCV acronyms (never invent other expansions): RRA = Risk and "
        + "Resilience Assessment, SORT = Systematic Operations Risk-Rating Tool, ESCP = "
        + "Environmental and Social Commitment Plan, HEIS = Hands-on Expanded Implementation "
        + "Support, TPMA = Third-Party Monitoring Agent. Do not echo badge status phrases inside "
        + "note. Do not copy the question text; the interface shows it." + nl
        + "Questions:" + nl + nl.join(rows) + nl
    )


def _reader_digest(reader, limit=14000, *, readout: bool = False) -> str:
    """Compact, source-grounded view of a verified Climate-FCV reader for the checklist call.

    With ``readout`` the digest also carries the overview, strengths, gaps, judgments and each
    priority's narrative and drafting target, which the executive summary and the short priority
    titles need (2026-12-04)."""
    reader = reader if isinstance(reader, dict) else {}

    def records(key, fields):
        out = []
        for item in reader.get(key) or []:
            if isinstance(item, dict):
                out.append({f: item.get(f) for f in fields if item.get(f)})
        return out

    themes = []
    for theme in reader.get("assessment_themes") or []:
        if isinstance(theme, dict):
            paras = theme.get("paragraphs") or []
            themes.append({
                "section": "02 Assessment Findings",
                "question": theme.get("question"),
                "text": " ".join(str(p) for p in paras if p)[:1800],
            })
    digest = {
        "operation_context": reader.get("operation_context"),
        "assessment_findings": themes,
        "core_questions": records("core_questions", ("theme", "question", "summary")),
        "strengths_in_01_overall_assessment": records("existing_responses", ("description", "limitation")),
        "potential_gaps_in_01_overall_assessment": records("summary_gaps", ("gap_type", "text")),
        "priorities": records("priorities", ("rank", "title")),
    }
    if readout:
        priorities = []
        for item in reader.get("priorities") or []:
            if not isinstance(item, dict):
                continue
            drafting = item.get("current_document_drafting") if isinstance(
                item.get("current_document_drafting"), dict) else {}
            priorities.append({
                "rank": item.get("rank"), "title": item.get("title"), "confidence": item.get("confidence"),
                "narrative": str(item.get("narrative") or "")[:1400],
                "drafting_target": " - ".join(str(drafting.get(k) or "") for k in (
                    "target_document", "target_section") if drafting.get(k)),
                "suggested_lead": item.get("responsible_function"),
            })
        overview = reader.get("summary_overview")
        rest = {key: value for key, value in digest.items() if key != "priorities"}
        digest = {
            # Priorities first, so a long reader never loses its later priorities (2026-12-04 review).
            "priorities": priorities,
            "overview": overview if reader.get("summary_overview_status") == "generated" else [],
            "strengths": reader.get("executive_strengths") or [],
            "potential_gaps": reader.get("executive_gaps") or [],
            "judgments": [{"dimension": j.get("dimension"), "rationale": j.get("rationale")}
                          for j in reader.get("judgments") or [] if isinstance(j, dict)],
            **rest,
        }
        # Shrink the longest free text before serialising; never slice the JSON itself.
        for cap in (1000, 700, 450, 300):
            if len(json.dumps(digest, ensure_ascii=False)) <= limit:
                break
            for item in digest["priorities"]:
                item["narrative"] = item["narrative"][:cap]
            for theme in digest["assessment_findings"]:
                theme["text"] = str(theme.get("text") or "")[:cap]
        while len(json.dumps(digest, ensure_ascii=False)) > limit and any(
                digest.get(k) for k in ("core_questions", "assessment_findings")):
            for key in ("core_questions", "assessment_findings"):
                if digest.get(key):
                    digest[key] = digest[key][:-1]
                    break
        return json.dumps(digest, ensure_ascii=False)
    return json.dumps(digest, ensure_ascii=False)[:limit]


def climate_readout_prompt_block(review_stage, regime_context=None, doc_type: str = "",
                                 review_mode: str = "design", instrument: str = "") -> str:
    """Instruction for the Climate-FCV ``readout`` object: executive summary, short priority
    titles, summaries and locations, and the before-review close (readout restructure, 2026-12-04)."""
    from fcv_snapshot_rules import CLIMATE_SUMMARY_RULES

    return (CLIMATE_SUMMARY_RULES
            + before_review_prompt_block(review_stage, regime_context, doc_type, field_prefix="readout.",
                                         review_mode=review_mode, instrument=instrument))


def climate_checklist_prompt(column, reader, readout_block: str = "", has_priorities: bool = True,
                             facts=None) -> str:
    """Single-call prompt for the Climate-FCV route's due-diligence checklist.

    The verified climate pipeline has no free-form Stage 3 JSON block, so the checklist is
    a separate call over the finished reader. It uses the same questions and row rules as
    the normal route and also returns the three-item watch list (2026-12-04). With
    ``readout_block`` the same call also returns the ``readout`` object; without a checklist
    column it returns the readout alone."""
    if not column and not readout_block:
        return ""
    nl = chr(10)
    keys = (['"dd_checklist": [...]', '"watch_list": [...]'] if column else []) + (
        [('"readout": {"summary": [...], "priorities": [...], "before_review": {"for_review": "...", '
          '"after_approval": "..."}, "review_close": [...]}')] if readout_block else [])
    checklist = (
        checklist_prompt_block(column, is_climate=True, has_priorities=has_priorities)
        + nl + "EVIDENCE FOR EACH READ: base the read and note on what the uploaded project "
        "document says, using the VERIFIED PROJECT FACTS below (and the assessment where it "
        "quotes the document). Name what the document shows or omits in plain words. Never "
        "use the assessment's own sections as evidence: do not write that '01 Overall "
        "Assessment' or '02 Assessment Findings' shows, describes, notes or sets out "
        "something. If a point rests only on country context and no verified project fact "
        "covers it, say it is not visible in the document. You may point to a Priority N "
        "title or Annex B as the place to act, after the document evidence. "
        "NEVER cite internal field names or internal finding titles such as "
        "'what_the_design_provides', 'What the design provides', 'Climate risks, design and delivery', "
        "or 'Access, inclusion and potential harm'." + nl
        + nl + "WATCH LIST: also return \"watch_list\": an array of 3 objects (fewer only if fewer specific "
        "items exist), each {\"label\": \"<short name of the risk> (<tracking vehicle: ISR risk flag, "
        "Mid-Term Review, RRA update, restructuring trigger or month-18 readiness check>)\", \"text\": "
        "\"<two plain sentences: what to watch during supervision, and what the team would check or do>\"}. "
        "Each item is an FCV or climate-FCV risk that is beyond the current preparation scope but relevant to "
        "implementation. Use only facts in the assessment; keep any figure in the assessment's own wording." + nl
    ) if column else ""
    return (
        ("You are preparing the due-diligence checklist for a completed Climate-FCV review of a "
         if column else "You are preparing the executive summary for a completed Climate-FCV review of a ")
        + "World Bank operation. Use only the assessment below; do not add facts, figures or sources."
        + checklist
        + (nl + readout_block + nl if readout_block else "")
        + "Return only a JSON object: {" + ", ".join(keys) + "}. No other text." + nl + nl
        + ((nl + "VERIFIED PROJECT FACTS (from the uploaded project document; JSON):" + nl
            + _facts_digest(facts) + nl + nl) if column else "")
        + "ASSESSMENT (JSON):" + nl + _reader_digest(
            reader, 24000 if readout_block else 14000, readout=bool(readout_block))
    )


def _facts_digest(facts, limit: int = 9000) -> str:
    """Compact list of admitted project facts for the Climate checklist call (red-team 2026-12-31).

    The checklist used to see only the finished reader, so its rows could cite nothing but the
    screener's own sections. Each fact keeps its plain statement and supporting excerpt."""
    rows = []
    for item in facts or []:
        if not isinstance(item, dict):
            continue
        statement = " ".join(
            str(item.get(key) or "").strip() for key in ("subject", "predicate", "object_value")
        ).strip()
        if not statement:
            continue
        row = {"fact": statement[:300]}
        excerpt = str(item.get("supporting_excerpt") or "").strip()
        if excerpt:
            row["excerpt"] = excerpt[:300]
        rows.append(row)
    text = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    while len(text) > limit and rows:
        rows.pop()
        text = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    return text if rows else "[]"


_STATUS_PREFIX = re.compile(
    r"^\s*(?:\*\*)?(?:yes|no|partly|partially|partial|met|not met|gap|adequate|inadequate|"
    r"strong|weak|n/?a)(?:\*\*)?\s*[:.\-–]\s*",
    re.IGNORECASE,
)


def _clip(text, limit: int) -> str:
    text = _STATUS_PREFIX.sub("", str(text or "").strip()).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stop = cut.rfind(". ")
    return cut[: stop + 1] if stop > 80 else cut.rstrip() + "..."


def normalize_read(value) -> str:
    """Map a model read (key or label text) to a READS key, else ""."""
    v = re.sub(r"[\s\-]+", "_", str(value or "").strip().lower())
    if not v:
        return ""
    if v in READS:
        return v
    if v.startswith(("not_evident", "not_yet", "not_addressed")):
        return "not_evident"
    if v.startswith("not_material") or v in ("n/a", "na", "not_applicable"):
        return "not_material"
    if v.startswith(("largely", "mostly")):
        return "largely"
    if v.startswith("part"):
        return "partly"
    return ""


_INTERNAL_CHECKLIST_REFS = (
    (re.compile(r"\bwhat_the_design_provides\b|\bWhat the design provides\b", re.IGNORECASE), "Strengths (01 Overall Assessment)"),
    (re.compile(r"\bClimate risks,?\s+design and delivery(?:\s+finding)?\b", re.IGNORECASE), "02 Assessment Findings"),
    (re.compile(r"\bAccess,?\s+inclusion and potential harm(?:\s+finding)?\b", re.IGNORECASE), "02 Assessment Findings"),
    (re.compile(r"\bsummary_gaps\b|\bpotential_gaps_in_01_overall_assessment\b", re.IGNORECASE), "Potential gaps (01 Overall Assessment)"),
    (re.compile(r"\bstrengths_in_01_overall_assessment\b", re.IGNORECASE), "Strengths (01 Overall Assessment)"),
)


def _clean_checklist_text(value: object, limit: int) -> str:
    text = _clip(value, limit)
    for pattern, repl in _INTERNAL_CHECKLIST_REFS:
        text = pattern.sub(repl, text)
    return text


_PHANTOM_PRIORITY_REF = re.compile(
    r"\s*\(\s*priorit(?:y|ies)\s+\d+(?:\s*(?:,|and|&|to|-|\u2013)\s*\d+)*\s*\)",
    re.IGNORECASE,
)


def _strip_priority_refs(text: str) -> str:
    cleaned = _PHANTOM_PRIORITY_REF.sub("", text)
    cleaned = re.sub(r"\s+([.,;:])", r"\1", cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


_NEGATED_SHOWS = re.compile(
    r"^\s*(?:no|none|nothing|not\b|neither|there (?:is|are) no)\b", re.IGNORECASE)
# A named material gap inside a prose note (v3 Somalia row 1: "not yet backed by ...",
# "named but not analysed").
_MATERIAL_GAP = re.compile(
    r"\b(?:lacks?|lacking|absent|no\s+(?:\w+\s+){0,2}(?:mechanism|plan|analysis|assessment|"
    r"framework|safeguards?|approach|strategy|arrangements?|system|measures?|mitigation)|"
    r"not\s+(?:yet\s+)?(?:backed|analy[sz]ed|addressed|described))\b",
    re.IGNORECASE)
# The note itself reports something relevant in the document.
_POSITIVE_EVIDENCE = re.compile(
    r"\b(?:is|are|was|were)\s+(?:mentioned|named|described|cited|listed|identified|referenced|"
    r"outlined|noted)\b|\b(?:mentions|describes|cites|lists|identifies|includes|outlines|"
    r"references)\b",
    re.IGNORECASE)


def _reports_evidence(note: str) -> bool:
    """True when the note says the document mentions something, not "describes no ..."."""
    for match in _POSITIVE_EVIDENCE.finditer(note):
        before = note[max(0, match.start() - 12):match.start()].lower()
        after = note[match.end():match.end() + 12].lower()
        if re.search(r"\bnot?\s*$|\bnever\s*$", before):
            continue
        if re.match(r"\s+(?:no|not|neither|nothing|none)\b", after):
            continue
        return True
    return False


def reconcile_read(read: str, *, shows: str = "", note: str = "", structured: bool = False) -> str:
    """Deterministic check that an indicative read matches its own evidence (red-team 2026-12-31).

    The prompt already says a partial safeguard is ``partly``, not ``not_evident``; the runs show
    the model breaking it (R01 rows 3, 4, 7; R05 security row) and rating ``largely`` while naming
    material gaps (v3 Somalia row 1). Both are corrected to ``partly``; nothing is ever upgraded."""
    if read == "not_evident":
        if structured and shows and not _NEGATED_SHOWS.search(shows):
            return "partly"
        if not structured and note and _reports_evidence(note):
            return "partly"
    if read == "largely" and not structured and note and _MATERIAL_GAP.search(note):
        return "partly"
    return read


def checklist_style_issues(rows) -> dict:
    """Counts of prose-rule breaks in prose checklist rows, for logging (red-team 2026-12-31).

    The prompt's caps (45-75 words, sentences under 24 words, varied checks) are not reliably met
    (v3 Somalia: 7 of 21 sentences over the cap, 6 of 7 checks open "Confirm whether"). These counts
    make drift visible in run logs; they never change the text."""
    long_notes = long_sentences = ing_riders = 0
    openers: dict[str, int] = {}
    for row in rows or []:
        if not isinstance(row, dict) or row.get("shows") or row.get("missing") or row.get("check"):
            continue
        note = str(row.get("note") or "")
        if len(note.split()) > 75:
            long_notes += 1
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", note) if s.strip()]
        long_sentences += sum(1 for s in sentences if len(s.split()) > 24)
        ing_riders += len(re.findall(r",\s+(?:leaving|giving|naming|making)\b", note))
        if sentences:
            opener = " ".join(sentences[-1].split()[:2]).lower()
            openers[opener] = openers.get(opener, 0) + 1
    return {
        "long_notes": long_notes,
        "long_sentences": long_sentences,
        "ing_riders": ing_riders,
        "max_repeated_check_opener": max(openers.values(), default=0),
    }


def normalize_dd_checklist(raw, column=None, priority_count: int | None = None) -> list[dict]:
    """Validate the model's ``dd_checklist`` rows.

    Keeps only known question ids (the column's ids when ``column`` is given), drops
    duplicates and empty rows, maps ``read`` to a READS key, strips leading status words
    from the text fields, caps field lengths and the row count, and returns rows in the
    bank's order with the question text attached. Structured rows (read / shows / missing /
    check) also carry a composed ``note`` so older renderers keep working; legacy rows with
    only ``note`` (saved sessions) are kept as they were.
    """
    if not isinstance(raw, list):
        return []
    order = {element: i for i, (element, _) in enumerate(CHECKLIST_ELEMENTS)}
    seen: set[str] = set()
    rows: list[dict] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        qid = str(item.get("question_id", "") or "").strip()
        element, _, col = qid.rpartition("_")
        if column and col != column:
            continue
        label, question = question_text(qid)
        if not question or qid in seen:
            continue
        shows = _clean_checklist_text(item.get("shows"), _FIELD_MAX_CHARS)
        missing = _clean_checklist_text(item.get("missing"), _FIELD_MAX_CHARS)
        check = _clean_checklist_text(item.get("check"), _FIELD_MAX_CHARS)
        if priority_count == 0:
            shows = _strip_priority_refs(shows)
            missing = _strip_priority_refs(missing)
            check = _strip_priority_refs(check)
        structured = bool(shows or missing or check)
        if structured:
            note = " ".join(part for part in (
                f"Shows: {shows}" if shows else "",
                f"Missing: {missing}" if missing else "",
                f"To check: {check}" if check else "",
            ) if part)
        else:
            note = _clean_checklist_text(item.get("note"), _NOTE_MAX_CHARS)
            if priority_count == 0:
                note = _strip_priority_refs(note)
        if not note:
            continue
        seen.add(qid)
        row = {"question_id": qid, "element": label, "question": question, "note": note,
               "_order": order.get(element, 99)}
        raw_read = normalize_read(item.get("read"))
        read = reconcile_read(raw_read, shows=shows, note=note, structured=structured)
        if read and read != raw_read:
            row["read_adjusted_from"] = raw_read
        elif normalize_read(item.get("read_adjusted_from")):
            # Stored rows are re-normalised for Word; keep the original read on record.
            row["read_adjusted_from"] = normalize_read(item.get("read_adjusted_from"))
        if read:
            row["read"] = read
            row["read_label"] = READS[read]
        if structured:
            row.update({"shows": shows, "missing": missing, "check": check})
        rows.append(row)
    rows.sort(key=lambda r: r["_order"])
    for row in rows:
        row.pop("_order", None)
    return rows[:CHECKLIST_MAX_ROWS]


def checklist_word_intro(dd: dict) -> str:
    """Intro text above the Word checklist annex (both routes)."""
    dd = dd if isinstance(dd, dict) else {}
    intro = str(dd.get("dd_checklist_intro") or "").strip() or CHECKLIST_INTRO
    defs = str(dd.get("dd_checklist_read_definitions") or "").strip() or READ_DEFINITIONS
    return intro + " " + defs


def checklist_word_rows(rows) -> list[list[str]]:
    """[#, question, notes] cells for the Word checklist table; structured rows get a read line
    and Shows / Missing / To check lines, legacy rows keep their single note."""
    out = []
    for i, row in enumerate(rows or [], start=1):
        if row.get("shows") or row.get("missing") or row.get("check"):
            lines = []
            if row.get("read_label"):
                lines.append(f"Indicative read: {row['read_label']}")
            for label, key in (("Shows", "shows"), ("Missing", "missing"), ("To check", "check")):
                if row.get(key):
                    lines.append(f"{label}: {row[key]}")
            notes = "\n".join(lines)
        else:
            notes = (f"Indicative read: {row['read_label']}\n" if row.get("read_label") else "") + row["note"]
        out.append([str(i), f"{row['element']}: {row['question']}", notes])
    return out


WATCH_LIST_MAX_ITEMS = 3
_WATCH_LABEL_MAX = 120
_WATCH_TEXT_MAX = 480


def normalize_watch_list(raw) -> list[dict]:
    """Validate ``watch_list`` items ({label, text}) from the climate checklist call."""
    if not isinstance(raw, list):
        return []
    out: list[dict] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        label = _clip(item.get("label"), _WATCH_LABEL_MAX).rstrip(".:")
        text = _clip(item.get("text"), _WATCH_TEXT_MAX)
        key = (label + " " + text).lower()
        if not label or not text or key in seen:
            continue
        seen.add(key)
        out.append({"label": label, "text": text})
    return out[:WATCH_LIST_MAX_ITEMS]


_READOUT_PARA_MAX = 900
_READOUT_TITLE_MAX = 110
_READOUT_SUMMARY_MAX = 460
_READOUT_WHERE_MAX = 120
_READOUT_LINE_MAX = 640


def _plain(text, limit: int) -> str:
    """Plain display text: no Markdown emphasis, no em dashes, capped at a sentence end."""
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    text = re.sub(r"\s*\u2014\s*", ", ", text.replace("**", "").replace("__", "")).replace("\u2013", "-")
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stop = cut.rfind(". ")
    return cut[: stop + 1] if stop > limit // 3 else cut.rstrip() + "..."


def normalize_climate_readout(raw, ranks=None) -> dict:
    """Validate the Climate-FCV ``readout`` object from the checklist call.

    Returns {} when there is nothing usable. Priority entries are kept only for ranks the reader
    has (when ``ranks`` is given). Missing pieces are omitted, never replaced with weaker text."""
    if not isinstance(raw, dict):
        return {}
    allowed = {int(r) for r in (ranks or []) if str(r).strip().isdigit()}
    out: dict = {}
    summary = [_plain(t, _READOUT_PARA_MAX) for t in (raw.get("summary") or [])
               if isinstance(t, str) and t.strip()] if isinstance(raw.get("summary"), list) else []
    if summary:
        out["summary"] = summary[:2]
    priorities = []
    seen: set[int] = set()
    for item in raw.get("priorities") or []:
        if not isinstance(item, dict):
            continue
        try:
            rank = int(item.get("rank"))
        except (TypeError, ValueError):
            continue
        if rank in seen or (allowed and rank not in allowed):
            continue
        entry = {"rank": rank}
        for key, limit in (("title", _READOUT_TITLE_MAX), ("summary", _READOUT_SUMMARY_MAX),
                           ("where", _READOUT_WHERE_MAX)):
            value = _plain(item.get(key), limit)
            if key in ("title", "where"):
                value = value.rstrip(".")
            if value:
                entry[key] = value
        if len(entry) > 1:
            seen.add(rank)
            priorities.append(entry)
    if priorities:
        out["priorities"] = sorted(priorities, key=lambda e: e["rank"])
    br = raw.get("before_review") if isinstance(raw.get("before_review"), dict) else {}
    for_review = _plain(br.get("for_review"), _READOUT_LINE_MAX)
    if for_review:
        out["before_review"] = {"for_review": for_review,
                                "after_approval": _plain(br.get("after_approval"), _READOUT_LINE_MAX)}
    close = [_plain(t, _READOUT_PARA_MAX) for t in (raw.get("review_close") or [])
             if isinstance(t, str) and t.strip()] if isinstance(raw.get("review_close"), list) else []
    if close:
        out["review_close"] = close[:3]
    return out
