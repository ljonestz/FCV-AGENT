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

CHECKLIST_MIN_ROWS = 4
CHECKLIST_MAX_ROWS = 6
_NOTE_MAX_CHARS = 420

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
    return "key", ""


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


def checklist_prompt_block(column, is_climate: bool = False) -> str:
    """Stage 3 instruction asking for the ``dd_checklist`` JSON field, calibrated by stage."""
    if not column:
        return ""
    nl = chr(10)
    rows = [
        f'- "{question_id(element, column)}" ({label}): {CHECKLIST_QUESTIONS[element][column]}'
        for element, label in CHECKLIST_ELEMENTS
    ]
    if column == "td":
        count_rule = "an array of 3 to 4 objects (light upstream check)"
        stage_rule = (
            "CALIBRATION (EARLY / UPSTREAM STAGE - TD / CONCEPT / PCN): Keep expectations light and "
            "proportionate to an early review. Check FCV context and risks, theory of change, "
            "beneficiary and geographic targeting/exclusion logic, draft E&S (ESRS/ESCP/SEP) and "
            "PPSD signals, preliminary implementation arrangements, and PDO indicators. Do NOT "
            "fault the document for lacking a finished Project Operations Manual (POM), full economic "
            "analysis, detailed operational triggers, TPM or UN agency contracts, or M&E baselines "
            "and targets that are not expected until IR/Appraisal." + nl
        )
    elif column in ("ir", "key"):
        count_rule = f"an array of {CHECKLIST_MIN_ROWS} to {CHECKLIST_MAX_ROWS} objects"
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
        count_rule = f"an array of {CHECKLIST_MIN_ROWS} to {CHECKLIST_MAX_ROWS} objects"
        stage_rule = (
            "CALIBRATION (MID-CYCLE - AF / RESTRUCTURING / IMPLEMENTATION): Focus on how FCV, "
            "security, displacement, or governance shifts affect CPF/PDO alignment, E&S risk "
            "classification, targeting, POM or Results Framework triggers, and TPM or third-party "
            "delivery performance. Do NOT expect a full redo of the original FCV diagnostic." + nl
        )
    else:
        count_rule = f"an array of {CHECKLIST_MIN_ROWS} to {CHECKLIST_MAX_ROWS} objects"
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
    return (
        nl + nl + "DUE-DILIGENCE CHECKLIST (one extra top-level field in the same JSON block)" + nl
        + f'Add "dd_checklist": {count_rule}, one for '
        + "each of the most relevant questions below, in the order listed. Leave out a question when the "
        + "analysis has nothing material to say on it (for example, no interface with security or "
        + 'non-state actors). Each object is {"question_id": "<id below>", "note": "<one or two plain '
        + 'sentences>"}.' + nl
        + stage_rule
        + climate_rule
        + "The note says what the package shows on that question and where to look (a section of this "
        + "note, a priority, or a named section of the project document). Do not restate the analysis; "
        + "point to it. Where the question repeats one of the FCV Operational Manual's key questions, say "
        + "so in a few words. Write plain notes only: no ratings, scores, yes/no answers, status words "
        + "(such as met, partial, gap, adequate) or labels. Do not copy the question text; the interface "
        + "shows it." + nl
        + "Questions:" + nl + nl.join(rows) + nl
    )


def _reader_digest(reader, limit=14000) -> str:
    """Compact, source-grounded view of a verified Climate-FCV reader for the checklist call."""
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
            themes.append({"title": theme.get("title"), "question": theme.get("question"),
                           "text": " ".join(str(p) for p in paras if p)[:1800]})
    digest = {
        "operation_context": reader.get("operation_context"),
        "assessment_findings": themes,
        "core_questions": records("core_questions", ("theme", "question", "summary")),
        "what_the_design_provides": records("existing_responses", ("description", "limitation")),
        "gaps": records("summary_gaps", ("gap_type", "text")),
        "document_points_to_confirm": records("review_readiness_flags", ("flag", "why_it_matters")),
        "priorities": records("priorities", ("rank", "title")),
        "smaller_points": records("minor_climate_points", ("point",)),
    }
    return json.dumps(digest, ensure_ascii=False)[:limit]


def climate_checklist_prompt(column, reader) -> str:
    """Single-call prompt for the Climate-FCV route's due-diligence checklist.

    The verified climate pipeline has no free-form Stage 3 JSON block, so the checklist is
    a separate call over the finished reader. It uses the same questions and note rules as
    the normal route and returns {"dd_checklist": [...]} only."""
    if not column:
        return ""
    nl = chr(10)
    return (
        "You are preparing the due-diligence checklist for a completed Climate-FCV review of a "
        "World Bank operation. Use only the assessment below; do not add facts, figures or sources."
        + checklist_prompt_block(column, is_climate=True)
        + nl + "In each note, point to the Executive Summary, an assessment finding, a priority or a "
        "document point by its title where possible." + nl
        + 'Return only a JSON object: {"dd_checklist": [...]}. No other text.' + nl + nl
        + "ASSESSMENT (JSON):" + nl + _reader_digest(reader)
    )


_STATUS_PREFIX = re.compile(
    r"^\s*(?:\*\*)?(?:yes|no|partly|partially|partial|met|not met|gap|adequate|inadequate|"
    r"strong|weak|n/?a)(?:\*\*)?\s*[:.\-–]\s*",
    re.IGNORECASE,
)


def normalize_dd_checklist(raw, column=None) -> list[dict]:
    """Validate the model's ``dd_checklist`` rows.

    Keeps only known question ids (the column's ids when ``column`` is given),
    drops duplicates and empty notes, strips a leading status word, caps the
    note length and the row count, and returns rows in the bank's order with
    the question text attached.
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
        note = _STATUS_PREFIX.sub("", str(item.get("note", "") or "").strip()).strip()
        if not question or not note or qid in seen:
            continue
        if len(note) > _NOTE_MAX_CHARS:
            cut = note[:_NOTE_MAX_CHARS]
            stop = cut.rfind(". ")
            note = cut[: stop + 1] if stop > 80 else cut.rstrip() + "..."
        seen.add(qid)
        rows.append({"question_id": qid, "element": label, "question": question, "note": note,
                     "_order": order.get(element, 99)})
    rows.sort(key=lambda r: r["_order"])
    for row in rows:
        row.pop("_order", None)
    return rows[:CHECKLIST_MAX_ROWS]
