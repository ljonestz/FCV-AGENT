"""One reader model for verified Climate-FCV web and DOCX outputs."""

from __future__ import annotations

import html
import re
import unicodedata
from urllib.parse import urlsplit
from pathlib import Path
from typing import Any

from fcv_docx_style import BE_AWARE, CONTENT_W, RESPONSIVENESS_INTRO, Report, clean_verify_note, split_verify_notes, take_sentences

from fcv_presentation import priority_advisory_text
from live_source_policy import PROVIDER_SUMMARY_CAUTION, safe_public_url

from sector_lenses.climate_final_reader import (
    reviewed_executive_sections,
    reviewed_final_reader,
    reader_review_notice,
    review_display_text,
)

from climate_question_bank import CLIMATE_LITERATURE_REFERENCES
from sector_lenses.climate_judgments import ALLOWED
from sector_lenses.climate_analysis import ALLOWED_GAP_TYPES

from sector_lenses.climate_verified_schemas import (
    validate_summary_fragment,
    validate_summary_overview,
)

# Saved assessments remain readable; generation is still checked against ALLOWED.
# The UI and exports label Emerging as legacy and never assign it a new score.
_READER_ALLOWED = {**ALLOWED, "responsiveness": ALLOWED["responsiveness"] | {"emerging"}}


DIMENSIONS = (
    (
        "relevance",
        "Climate-FCV relevance",
        "How strongly do climate and FCV pressures intersect in this "
        "project's context and objectives?",
    ),
    (
        "sensitivity",
        "Climate & FCV sensitivity",
        "How well does the project recognize and address interacting climate "
        "and FCV risks?",
    ),
    (
        "responsiveness",
        "Climate & FCV responsiveness",
        "How well does the project use relevant opportunities to generate wider "
        "peace and social dividends through its climate-related design and delivery?",
    ),
    (
        "operationalization",
        "Operationalizing climate and FCV",
        "Are these intentions turned into concrete requirements, roles, "
        "indicators, and triggers the team can act on?",
    ),
)
ROUTE_UNRESOLVED_NO_PRIORITY_MESSAGE = (
    "No priority actions were produced, and the financing instrument or document type could "
    "not be confirmed from the upload. Choose the financing instrument in the review panel, "
    "or check the document's datasheet, and re-run."
)
NO_RECOMMENDATION_MESSAGE = (
    "No operational priorities were identified in this assessment. Review the "
    "assessment findings and points to check below."
)
INCOMPLETE_RECOMMENDATION_MESSAGE = (
    "The recommendation stage could not be completed because every generated "
    "recommendation failed the automated checks. Do not treat this "
    "Recommendations Note as complete; rerun the analysis or contact support."
)
PARTIAL_RECOMMENDATION_MESSAGE = "Some proposed actions were withheld. This note needs further review before it is used."
INCONCLUSIVE_REVIEW_MESSAGE = (
    "Automated recommendation review was inconclusive. Check these recommendations "
    "against the source documents before sharing."
)
# Headline rating shown above the core-question cards: how sensitive the project
# is to interacting climate and FCV risks, on a five-point scale
# derived from the (retained) internal `sensitivity` judgment. Higher is better
# (more strongly designed to recognise and avoid worsening climate/FCV risk).
_SENSITIVITY_SCALE_LABELS = (
    "Very Limited", "Limited", "Moderate", "Strong", "Very Strong",
)
SENSITIVITY_RATING_QUESTION = (
    "How well does the project recognize and address interacting climate and FCV risks?"
)
SENSITIVITY_RATING_CAVEAT = (
    "This is a subjective judgement on the part of this AI tool and does not "
    "constitute an official WBG rating."
)
_SENSITIVITY_RATING = {
    "very_strong": {
        "label": "Very Strong", "level": 5, "tone": "good",
        "description": "The design provides comprehensive, well-supported "
        "treatment of material climate-FCV interactions and risks of harm.",
    },
    "strong": {
        "label": "Strong", "level": 4, "tone": "good",
        "description": "The design addresses material climate-FCV interactions "
        "convincingly, including risks of harm.",
    },
    "moderate": {
        "label": "Moderate", "level": 3, "tone": "mid",
        "description": "The design addresses the main climate-FCV interactions, "
        "but material gaps remain in its response.",
    },
    "limited": {
        "label": "Limited", "level": 2, "tone": "low",
        "description": "The design shows partial recognition of climate-FCV "
        "interactions, with a weak response to their risks.",
    },
    "very_limited": {
        "label": "Very Limited", "level": 1, "tone": "low",
        "description": "Little recognition of or response to climate-FCV "
        "interactions is evidenced in the design.",
    },
    "unclear": {
        "label": "Not yet clear", "level": 0, "tone": "unclear",
        "description": "There is not yet enough in the document to judge how well "
        "the project recognises climate and conflict risks and avoids harm.",
    },
}
HEADINGS = (
    "Executive readout",
    "Core climate-FCV questions",
    "Ranked operational priorities",
    "Points to check before the applicable review",
    "What to keep an eye on",
)
# Lay-comprehensible intro shared by the points-to-check section across all three
# render surfaces (server HTML, DOCX, and the frontend renderer).
POINTS_TO_CHECK_INTRO = (
    "These are smaller things for the team to confirm or consider at the applicable "
    "review. They are not the main recommendations above, and none is a "
    "reason to stop the project - think of them as a checklist."
)
SMOKE_RUNTIME_WARNING = (
    "Smoke test: validates workflow completion only; "
    "not a quality benchmark."
)
CANDIDATE_PREVIEW_WARNING = (
    "Candidate country evidence: preview; not approved."
)
ADVISORY_NOTICE = (
    "This automated screening supports task-team judgment and does not "
    "constitute an institutional adequacy or compliance decision."
)
# Placeholder cues: "[" + optional space + tbd/todo/insert/placeholder, up to the first "]" after it, or
# a bare tbd/todo/lorem ipsum word. Matched by _placeholder_spans (same matches as the old single regex
# with [^\]]*, but linear: CodeQL py/polynomial-redos flagged "[tbd" repeated with no closing bracket).
_PLACEHOLDER_HEAD = re.compile(
    r"\[\s*(?:tbd|todo|insert|placeholder)|\b(?:tbd|todo|lorem ipsum)\b",
    re.IGNORECASE,
)


def _placeholder_spans(text: str, *, first_only: bool = False) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    pos, closes_left = 0, True
    while True:
        match = _PLACEHOLDER_HEAD.search(text, pos)
        if not match:
            return spans
        if match.group(0).startswith("["):
            close = text.find("]", match.end()) if closes_left else -1
            if close < 0:
                # No "]" after this point, so no later bracket cue can close either.
                closes_left = False
                pos = match.start() + 1
                continue
            spans.append((match.start(), close + 1))
            pos = close + 1
        else:
            spans.append(match.span())
            pos = match.end()
        if first_only:
            return spans


def _remove_placeholders(text: str) -> str:
    out, last = [], 0
    for start, end in _placeholder_spans(text):
        out.append(text[last:start])
        last = end
    out.append(text[last:])
    return "".join(out)


_BARE_PLACEHOLDER = re.compile(
    r"^\s*placeholder(?:\s+text)?[.!]?\s*$",
    re.IGNORECASE,
)


def _drop_space_before_punctuation(text: str) -> str:
    """Remove runs of spaces or tabs directly before . , ; : ! ? (linear; CodeQL py/polynomial-redos)."""
    out, i, n = [], 0, len(text)
    while i < n:
        if text[i] in " \t":
            j = i
            while j < n and text[j] in " \t":
                j += 1
            if j == n or text[j] not in ".,;:!?":
                out.append(text[i:j])
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def _scrub_placeholder_text(text: str) -> str:
    """Strip model-emitted placeholder cues from a single reader string.

    A single stray '[insert ...]'/'[tbd]'/bare 'tbd'/'todo' from the model must
    not hard-fail an entire (paid) run at the reader-integrity gate. Remove the
    cue and keep the surrounding prose, mirroring the deterministic
    vocabulary-scrub pattern used elsewhere in the app. Genuinely structural
    problems (empty required fields, truncation) still surface downstream.
    """
    if not text:
        return text
    # Normalise em/en dashes (and any mis-decoded replacement char) to ASCII
    # hyphens. Model prose sometimes uses em dashes which (a) mojibake to a stray
    # replacement character in the exported HTML/DOCX and (b) violate house style;
    # doing this in the shared scrub fixes every reader surface at once.
    text = text.replace("—", " - ").replace("–", "-").replace("�", "-")
    cleaned = _remove_placeholders(text)
    if _BARE_PLACEHOLDER.fullmatch(cleaned.strip()):
        cleaned = ""
    cleaned = re.sub(r"\(\s*\)", "", cleaned)            # empty parens left behind
    cleaned = _drop_space_before_punctuation(cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)          # collapse space runs (keep newlines)
    return cleaned.strip()


def _scrub_placeholders(value: object) -> object:
    """Recursively scrub placeholder cues from every string leaf in a reader."""
    if isinstance(value, str):
        return _scrub_placeholder_text(value)
    if isinstance(value, dict):
        return {key: _scrub_placeholders(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_scrub_placeholders(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_scrub_placeholders(item) for item in value)
    return value


def _mapping(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _records(value: object) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(
        value, list
    ) else []


def _text(value: object) -> str:
    return str(value or "").strip()


def _normalized_source_title(value: object) -> str:
    """Return a stable, punctuation-insensitive key for source matching."""

    normalized = unicodedata.normalize("NFKD", _text(value)).casefold()
    normalized = normalized.replace("&", " and ")
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", ascii_text).strip()


def _is_public_world_bank_url(value: object) -> bool:
    """Accept only a fail-closed HTTPS authority on World Bank's DNS domain."""

    if not isinstance(value, str):
        return False
    try:
        parsed = urlsplit(value)
    except ValueError:
        return False
    authority = parsed.netloc
    if (
        parsed.scheme.casefold() != "https"
        or not authority
        or not authority.isascii()
        or any(character in authority for character in ("%", "@", ":", "[", "]"))
        or parsed.username is not None
        or parsed.password is not None
    ):
        return False
    hostname = authority.casefold()
    labels = hostname.split(".")
    if (
        len(hostname) > 253
        or any(
            not label
            or len(label) > 63
            or label.startswith("-")
            or label.endswith("-")
            or label.startswith("xn--")
            or not re.fullmatch(r"[a-z0-9-]+", label)
            for label in labels
        )
    ):
        return False
    return hostname == "worldbank.org" or hostname.endswith(".worldbank.org")


_SENTENCE_CLOSING_MARKS = "\"')]}\u201d\u2019"


def _reader_route_value(value: object) -> str:
    """Map internal routing sentinels to plain reader-facing language."""

    text = _text(value).replace("_", " ").strip()
    normalized = text.casefold()
    if normalized == "legacy transitional":
        return "Earlier policy framework"
    if normalized in {
        "",
        "unknown",
        "unresolved",
        "unresolved policy source",
        "unresolved route",
        "could not be confirmed",
    }:
        return "Could not be confirmed"
    return text


def _route_value_confirmed(value: object) -> bool:
    """Return whether a document/instrument route value is confirmed."""

    normalized = re.sub(r"\s+", " ", _text(value).replace("_", " ")).strip().casefold()
    return bool(normalized) and normalized not in {
        "unknown",
        "unresolved",
        "unresolved policy source",
        "unresolved route",
        "could not be confirmed",
    }


def _drafting_route_gate(
    operation_context: dict[str, object],
    priority: dict[str, Any] | None = None,
) -> dict[str, object]:
    """Share the route and canonical-drafting gate across reader outputs."""

    route_confirmed = (
        _route_value_confirmed(operation_context.get("document_type"))
        and _route_value_confirmed(operation_context.get("instrument_type"))
    )
    route_confirmed = route_confirmed and "MPA_INSTRUMENT_INCOMPATIBLE" not in (
        operation_context.get("warning_codes") or []
    )
    has_canonical_drafting = (
        priority is None
        or bool(_mapping(priority.get("current_document_drafting")))
    )
    return {
        "confirmed": route_confirmed,
        "can_render": route_confirmed and has_canonical_drafting,
        "status": (
            "available" if route_confirmed else "withheld_unresolved_route"
        ),
    }


def _complete_sentence(value: object) -> str:
    """Normalize a verified prose fragment into one complete sentence."""

    text = re.sub(r"\s+", " ", _text(value)).strip()
    if not text:
        return ""
    terminal_text = text.rstrip(_SENTENCE_CLOSING_MARKS)
    return text if terminal_text and terminal_text[-1] in ".!?" else f"{text}."


def _distinct_texts(values: list[object], limit: int) -> list[str]:
    """Keep non-empty strings in first-seen order, ignoring case/space repeats."""

    selected: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = _text(value)
        key = re.sub(r"\s+", " ", text).casefold()
        if not text or key in seen:
            continue
        seen.add(key)
        selected.append(text)
        if len(selected) >= limit:
            break
    return selected


def _deduplicated_questions(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate by stable ID, otherwise by normalized verified source content."""

    selected: list[dict[str, Any]] = []
    seen: set[tuple[str, ...]] = set()
    for question in matches:
        question_id = _text(question.get("question_id")).casefold()
        identity = (
            ("question_id", question_id)
            if question_id
            else (
                "content",
                _normalized_source_title(question.get("source")),
                re.sub(r"\s+", " ", _text(question.get("summary"))).casefold(),
                re.sub(r"\s+", " ", _text(question.get("watch"))).casefold(),
            )
        )
        if identity in seen:
            continue
        seen.add(identity)
        selected.append(question)
    return selected


def build_climate_guidance_items(
    core_questions: object,
    sources: object,
) -> list[dict[str, str]]:
    """Build ranked, matched-only project guidance from verified reader fields."""

    matched_by_source: dict[str, list[dict[str, Any]]] = {}
    for question in _records(core_questions):
        source_key = _normalized_source_title(question.get("source"))
        if source_key:
            matched_by_source.setdefault(source_key, []).append(question)

    ranked: list[tuple[int, int, dict[str, str]]] = []
    emitted_source_keys: set[str] = set()
    for catalog_order, source in enumerate(_records(sources)):
        title = _text(source.get("title"))
        source_key = _normalized_source_title(title)
        matches = _deduplicated_questions(matched_by_source.get(source_key, []))
        url = source.get("url")
        if (
            not title
            or source_key in emitted_source_keys
            or not matches
            or not _is_public_world_bank_url(url)
        ):
            continue
        # Purpose text is a curated source field. Never synthesize a
        # project-specific second sentence from model-authored watches.
        project_use = _text(source.get("practical_value"))
        if not project_use:
            continue
        practical_value = (
            _text(source.get("practical_value"))
            or _text(source.get("description"))
        )
        ranked.append((
            -len(matches),
            catalog_order,
            {
                "title": title,
                "url": str(url),
                "practical_value": practical_value,
                "project_use": project_use,
            },
        ))
        emitted_source_keys.add(source_key)
    return [item for _, _, item in sorted(ranked)[:4]]


def _field_text(value: object) -> str:
    if isinstance(value, (list, tuple)):
        return ", ".join(_text(item) for item in value if _text(item))
    return _text(value)


def _rank(value: object) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 999


def _no_priority_message(model: dict[str, object]) -> str:
    """Return a bounded reader explanation without internal run diagnostics."""

    return _text(model.get("recommendation_message")) or NO_RECOMMENDATION_MESSAGE



_PRIORITY_TITLE_PREFIX = re.compile(
    r"^\s*Priority\s+\d+\s*(?:[-:.\u00b7\u2013\u2014\u2022]\s*)?",
    re.IGNORECASE,
)


def _normalize_priority_title(value: object) -> str:
    original = _text(value)
    normalized = _PRIORITY_TITLE_PREFIX.sub("", original).strip()
    return normalized or original


def _first_reader_text(*values: object) -> str:
    for value in values:
        text = _scrub_placeholder_text(_text(value))
        if text:
            return text
    return ""


def _project_cycle_for_operation(
    operation_context: dict[str, object], priority: dict[str, Any]
) -> dict[str, str]:
    document_type = _text(operation_context.get("document_type")).casefold()
    if document_type in {"pcn", "pid", "concept note", "project concept note"}:
        primary_label, secondary_label = "At concept stage", "During preparation"
    elif document_type in {"additional financing", "af"}:
        primary_label = "In the Additional Financing package"
        secondary_label = "At the applicable Additional Financing review"
    elif document_type == "restructuring":
        primary_label = "In the restructuring package"
        secondary_label = "During implementation"
    elif document_type in {
        "pad",
        "project appraisal document",
        "project paper",
        "program paper",
        "program document",
    }:
        primary_label = "In the current project document"
        secondary_label = "Before approval"
    else:
        primary_label = "At the current review stage"
        secondary_label = "Before the next decision point"
    if (
        operation_context.get("preparation_regime") == "new_model"
        and document_type not in {"af", "additional financing", "restructuring"}
    ):
        processing = operation_context.get("processing_model")
        if processing == "two_step":
            primary_label = "For Technical Design review, if still pending"
            secondary_label = "For Implementation Readiness review, if still pending"
        elif processing in {"one_step", "one_review"}:
            primary_label = "For One Review, if still pending"
            secondary_label = "Before the next applicable decision"
        else:
            primary_label = "In the current preparation document"
            secondary_label = "At the applicable review; confirm the processing route"
    elif document_type == "pid":
        primary_label = "In the current information document"
        secondary_label = "At the applicable preparation stage"
    return {
        "primary_label": primary_label,
        "primary_text": _first_reader_text(
            priority.get("minimum_action"), priority.get("decision")
        ),
        "secondary_label": secondary_label,
        "secondary_text": _first_reader_text(
            priority.get("completion_evidence"),
            priority.get("enhanced_action"),
            priority.get("limitation"),
        ),
    }

def _priority_summary(
    priorities: list[dict[str, Any]],
    diagnostics: dict[str, Any] | None = None,
) -> dict[str, object]:
    titles = [_text(item.get("title")) for item in priorities]
    count = len(titles)
    if count == 0:
        # Distinguish "the model generated nothing" (raw_candidate_count == 0)
        # from "candidates were generated but none passed review" so the reader
        # is not told priorities were rejected when none ever existed. When
        # diagnostics are absent, keep the conservative validation wording.
        raw_candidate_count = (diagnostics or {}).get("raw_candidate_count")
        if raw_candidate_count == 0:
            statement = (
                "No operational priority was generated for this assessment. "
                "This does not establish an absence of risks or gaps; review the "
                "assessment findings and points to check below."
            )
        else:
            statement = (
                "No operational priority was admitted after validation and "
                "semantic review. Review the assessment findings and points to "
                "check below."
            )
    else:
        noun = "priority" if count == 1 else "priorities"
        statement = (
            "Drawing on the assessment findings, the analysis "
            f"identifies {count} main operational {noun} for strengthening climate "
            "resilience, conflict sensitivity and implementation readiness in this "
            "project. Smaller points to check follow these priorities."
        )
    return {"count": count, "titles": titles, "statement": statement}


def _summary_gap_items(assessment: dict[str, object], priorities: list[dict], limit: int = 5) -> list[dict]:
    """Select complete project-linked findings independently of action admission."""
    analysis = _mapping(assessment.get("analysis"))
    fact_ids = {_text(item.get("claim_id")) for item in _records(assessment.get("facts"))}
    context_ids = {_text(item.get("evidence_id")) for item in _records(assessment.get("context_evidence"))}
    response_ids = {_text(item.get("response_id")) for item in _records(analysis.get("existing_responses"))}
    pathway_ids = {_text(item.get("pathway_id")) for item in _records(analysis.get("pathways"))}
    linked = {}
    for priority in priorities:
        gap_ids = priority.get("residual_gap_ids", [])
        for gap_id in gap_ids if isinstance(gap_ids, (list, tuple)) else []:
            linked.setdefault(_text(gap_id), len(linked))
    gaps = sorted(_records(analysis.get("residual_gaps")), key=lambda item: (
        linked.get(_text(item.get("gap_id")), 99), item.get("gap_type") == "evidence_gap",
    ))
    confirmed_absences = {_text(item.get("claim_id")) for item in _records(assessment.get("facts"))
                          if item.get("epistemic_status") == "confirmed_absence"}
    items, seen, seen_ids = [], set(), set()
    for gap in gaps:
        text = " ".join(_text(gap.get("statement")).split())
        gap_id = _text(gap.get("gap_id"))
        anchors = gap.get("project_anchor_ids", [])
        references = ((anchors, fact_ids), (gap.get("pathway_ids", []), pathway_ids),
                      (gap.get("existing_response_ids", []), response_ids),
                      (gap.get("evidence_ids", []), fact_ids | context_ids))
        if not gap_id or not anchors or not text or len(text.split()) > 75:
            continue
        if any(not isinstance(values, (list, tuple))
               or any(not isinstance(value, str) for value in values)
               or set(values) - known
               for values, known in references):
            continue
        if gap.get("gap_type") not in ALLOWED_GAP_TYPES:
            continue
        if gap["gap_type"] == "confirmed_omission" and not (
            set(gap.get("evidence_ids", [])) & confirmed_absences
        ):
            continue
        if not validate_summary_fragment(text, canonical_text=text):
            continue
        key = text.casefold().rstrip(".!?")
        if key in seen or gap_id in seen_ids:
            continue
        seen.add(key)
        seen_ids.add(gap_id)
        items.append({"gap_id": gap_id, "gap_type": gap["gap_type"], "text": text})
        if len(items) == limit:
            break
    return items


_ASSESSMENT_THEMES = {
    "design": ("Climate risks, design and delivery", "Does the project address interacting climate and FCV risks in design and delivery?"),
    "dividends": ("Wider peace and social dividends", "Could the project generate wider peace and social benefits, and how could these be strengthened?"),
    "inclusion": ("Access, inclusion and potential harm", "Will people benefit fairly, and could delivery create exclusion or harm?"),
}


def _assessment_themes(gaps: list[dict], questions: list[dict], priorities: list[dict], minor_points: list[dict], *, assessment: dict | None = None) -> list[dict]:
    """Group complete canonical findings; links never depend on keyword guessing."""
    titles = {
        "cq1_interaction": "Climate risks, design and delivery",
        "cq2_maladaptation": "Climate risks, design and delivery",
        "cq6_adaptive": "Climate risks, design and delivery",
        "cq4_inclusion": "Access, inclusion and potential harm",
        "cq5_institutions": "Access, inclusion and potential harm",
        "cq3_dividends": "Wider peace and social dividends",
        "driver_tenure": "Access, inclusion and potential harm",
        "driver_representation": "Access, inclusion and potential harm",
        "driver_rents": "Access, inclusion and potential harm",
        "driver_value_chain": "Access, inclusion and potential harm",
    }
    groups = {}
    for gap in gaps:
        gap_id = gap["gap_id"]
        question = next((q for q in questions if gap_id in q.get("evidence_ids", [])), {})
        title = titles.get(question.get("theme"), "Climate risks, design and delivery")
        if question.get("question_id") in {"cq2-access-path-dependence", "cq3-shared-benefit"}:
            title = "Access, inclusion and potential harm"
        ranks = [p["rank"] for p in priorities
                 if isinstance(p.get("residual_gap_ids"), (list, tuple))
                 and gap_id in p["residual_gap_ids"]]
        checks = [p["how_to_check"] for p in minor_points
                  if gap_id in p.get("residual_gap_ids", []) and p.get("how_to_check")]
        follow_up = "" if ranks else " ".join(checks) or (
            "Confirm the evidence and whether a project change is warranted."
        )
        groups.setdefault(title, []).append({**gap, "priority_ranks": ranks, "follow_up": follow_up})
    definitions = _ASSESSMENT_THEMES
    assessment = assessment or {}
    final_contract = assessment.get('reader_contract') == 'final-reader-v1'
    known_ids = _summary_known_evidence_ids(assessment)
    fact_ids = {_text(item.get("claim_id")) for item in _records(assessment.get("facts"))}
    canonical = {key: assessment.get(key) for key in ("facts", "analysis", "derived_assertions", "context_evidence")}
    narratives = _records(assessment.get("assessment_narratives"))
    if final_contract:
        known_ids |= {_text(item.get('recommendation_id')) for item in _records(assessment.get('priorities'))}
        canonical['priorities'] = assessment.get('priorities', [])
    accepted = {}
    accepted_refs = {}
    for item in narratives:
        theme = _text(item.get("theme"))
        paragraphs = item.get("paragraphs")
        refs = item.get("evidence_ids")
        if (theme not in definitions or sum(record.get("theme") == theme for record in narratives) != 1
                or not isinstance(paragraphs, list) or not 1 <= len(paragraphs) <= 3
                or not all(isinstance(paragraph, str) and paragraph.strip() for paragraph in paragraphs)
                or not isinstance(refs, list) or not refs or not all(isinstance(ref, str) for ref in refs)
                or set(refs) - known_ids or (not final_contract and not set(refs) & fact_ids)):
            continue
        if not final_contract and not 40 <= len(" ".join(paragraphs).split()) <= 180:
            continue
        if not final_contract and not all(validate_summary_fragment(paragraph, canonical_text=canonical, allow_paraphrase=True) for paragraph in paragraphs):
            continue
        accepted[theme] = [paragraph.strip() for paragraph in paragraphs]
        accepted_refs[theme] = set(refs)
    result = []
    for key, (title, question) in definitions.items():
        findings = groups.get(title, [])
        if not findings and key not in accepted:
            continue
        # Older saves keep complete canonical prose; never synthesize new claims here.
        paragraphs = accepted.get(key) or [" ".join(item["text"] for item in findings)]
        result.append({"title": title, "question": question, "paragraphs": paragraphs,
                       "narrative_status": "generated" if key in accepted else "fallback",
                       "findings": findings,
                       "priority_ranks": sorted({rank for item in findings for rank in item["priority_ranks"]}
                           | {p["rank"] for p in priorities
                              if p.get('recommendation_id') in accepted_refs.get(key, set())
                              or (isinstance(p.get("residual_gap_ids"), (list, tuple))
                                  and set(p["residual_gap_ids"]) & accepted_refs.get(key, set()))})})
    return result


def _rating_cards(model: dict[str, object]) -> list[dict]:
    """Share paired five-point ratings across server HTML and Word."""
    scale = ("very_limited", "limited", "moderate", "strong", "very_strong")
    judgments = {j.get("dimension"): j for j in _records(model.get("judgments"))}
    cards = []
    for key, title, question in (DIMENSIONS[1], DIMENSIONS[2]):
        judgment = judgments.get(key, {})
        rating = _mapping(model.get("climate_sensitivity_rating")) if key == "sensitivity" else {}
        value = _text(judgment.get("value") or rating.get("value")) or "unclear"
        if value == "unclear" and isinstance(rating.get("level"), int) and 1 <= rating["level"] <= 5:
            value = scale[rating["level"] - 1]
        label = value.replace("_", " ").capitalize()
        level = scale.index(value) + 1 if value in scale else 0
        if key == "responsiveness":
            label = label + " contribution" if level else {
                "not_expected": "Not expected for this project", "emerging": "Emerging (legacy scale)"
            }.get(value, label)
        cards.append({"key": key, "title": title, "question": question, "label": label,
                      "level": level, "rationale": _text(judgment.get("rationale"))})
    return cards


def _paired_ratings_html(model: dict[str, object]) -> str:
    parts = ['<div class="climate-paired-ratings" style="display:flex;flex-wrap:wrap;gap:16px">']
    for card in _rating_cards(model):
        parts.append('<section class="stage3-rating-card" style="flex:1;min-width:220px" '
                     'data-rating-key="climate-' + card["key"] + '"><h3>' + html.escape(card["title"]) + '</h3>')
        parts.append('<p><strong>' + html.escape(card["label"]) + '</strong></p>')
        if card["level"]:
            parts.append('<p aria-label="' + html.escape(card["title"]) + '">' + str(card["level"]) + ' of 5</p>')
            parts.append('<progress max="5" value="' + str(card["level"]) + '" aria-label="' + html.escape(card["title"]) + '"></progress>')
        if card["key"] == "responsiveness":
            parts.append("<p>Contributing to responsiveness is often a sign of going above and beyond. "
                         "The expected contribution depends on the project's scope.</p>")
        parts.append('<details><summary>Why this rating</summary><p>' + html.escape(card["question"]) +
                     '</p><p>' + html.escape(card["rationale"]) + '</p><p>Scale: Very limited / Limited / Moderate / Strong / Very strong. '
                     'Not expected, Unclear and legacy Emerging are unscored.</p></details></section>')
    parts.append('</div><p><em>' + html.escape(SENSITIVITY_RATING_CAVEAT) + '</em></p>')
    return ''.join(parts)


def _theme_readout(theme: dict) -> tuple[str, list[str], list[int]]:
    """Keep older saved reader objects readable across both export writers."""
    title = _text(theme.get("title"))
    question = _text(theme.get("question")) or next(
        (question for label, question in _ASSESSMENT_THEMES.values() if label == title), title
    )
    findings = _records(theme.get("findings"))
    raw_paragraphs = theme.get("paragraphs")
    paragraphs = [p.strip() for p in raw_paragraphs if isinstance(p, str) and p.strip()] if isinstance(raw_paragraphs, list) else []
    if not paragraphs:
        paragraphs = [" ".join(_text(item.get("text")) for item in findings)]
    ranks = theme.get("priority_ranks")
    if not isinstance(ranks, list):
        ranks = sorted({rank for item in findings if isinstance(item.get("priority_ranks"), list)
                        for rank in item["priority_ranks"] if isinstance(rank, int)})
    return question, [p for p in paragraphs if p], [rank for rank in ranks if isinstance(rank, int)]


def _themes_html(model: dict[str, object]) -> str:
    parts = []
    for theme in _records(model.get("assessment_themes")):
        parts.append('<section class="climate-assessment-answer">')
        question, paragraphs, ranks = _theme_readout(theme)
        parts.append(_heading(3, question))
        for paragraph in paragraphs:
            parts.append('<p>' + html.escape(_text(paragraph)) + '</p>')
        links = ' · '.join('<a href="#climate-priority-' + str(rank) + '">Priority ' + str(rank) + '</a>'
                           for rank in ranks if isinstance(rank, int))
        if links:
            parts.append('<p class="climate-assessment-links">Related operational priorities: ' + links + '</p>')
        parts.append('</section>')
    return ''.join(parts)


FALLBACK_SUMMARY_OVERVIEW = (
    'A short summary is not shown for this run because it could not be checked against the project documents. The findings and priorities below remain available; read them alongside the limitations at the end of this note.',
)
# Earlier boilerplate for the same fallback. Sessions saved before the wording change
# still carry it; export treats it as equivalent so those sessions stay exportable.
LEGACY_FALLBACK_SUMMARY_OVERVIEWS = (
    [
        'The automated Summary could not be independently verified. The operational context and assessment findings provide the available analysis.',
        'Use the ranked operational priorities and points to check as the basis for review. Confirm the stated evidence limitations before relying on the brief.',
    ],
)


def build_reader_model(assessment: dict[str, object]) -> dict[str, object]:
    """Project a verified assessment into the only reader-facing structure."""

    executive_sections = {"strengths": [], "gaps": []}
    if assessment.get('reader_contract') == 'final-reader-v1':
        _, reviewed_narratives = reviewed_final_reader(
            assessment.get('final_reader'), assessment.get('reader_review'), assessment)
        executive_sections = reviewed_executive_sections(
            assessment.get('final_reader'), assessment.get('reader_review'), assessment)
        assessment = {**assessment, 'assessment_narratives': reviewed_narratives}
    analysis = _mapping(assessment.get("analysis"))
    existing_responses = [
        {
            "response_id": _text(response.get("response_id")),
            "project_fact_ids": [
                _text(item)
                for item in response.get("project_fact_ids", [])
                if _text(item)
            ] if isinstance(response.get("project_fact_ids"), (list, tuple)) else [],
            "pathway_ids": [
                _text(item)
                for item in response.get("pathway_ids", [])
                if _text(item)
            ] if isinstance(response.get("pathway_ids"), (list, tuple)) else [],
            "description": _text(response.get("description")),
            "limitation": _text(response.get("limitation")),
        }
        for response in _records(analysis.get("existing_responses"))[:12]
    ]
    raw_judgments = _mapping(assessment.get("judgments"))
    judgments = []
    for key, title, description in DIMENSIONS:
        judgment = _mapping(raw_judgments.get(key))
        judgments.append({
            "dimension": key,
            "title": title,
            "description": description,
            "value": _text(judgment.get("value")),
            "rationale": _text(judgment.get("rationale")),
            "evidence_ids": [
                _text(item)
                for item in judgment.get("evidence_ids", [])
                if _text(item)
            ] if isinstance(judgment.get("evidence_ids"), (list, tuple)) else [],
        })

    core_questions = [
        {
            "question_id": _text(q.get("question_id")),
            "theme": _text(q.get("theme")),
            "question": _text(q.get("question")),
            "source": _text(q.get("source")),
            "summary": _text(q.get("summary")),
            "evidence_ids": [
                _text(e) for e in q.get("evidence_ids", []) if _text(e)
            ] if isinstance(q.get("evidence_ids"), (list, tuple)) else [],
            "watch": _text(q.get("watch")),
        }
        for q in _records(assessment.get("core_questions"))
    ]
    by_dimension = {item["dimension"]: item for item in judgments}
    sensitivity_judgment = by_dimension.get("sensitivity", {})
    sensitivity_value = _text(sensitivity_judgment.get("value")).lower() or "unclear"
    rating = _SENSITIVITY_RATING.get(
        sensitivity_value, _SENSITIVITY_RATING["unclear"]
    )
    overview_summary = _text(assessment.get("overview_summary"))
    canonical_summary_text = {
        key: assessment.get(key)
        for key in (
            "facts", "derived_assertions", "analysis",
            "overview_summary", "core_questions", "context_evidence", "sources",
        )
    }
    # Use the normalized four-dimension reader records as canonical judgment
    # support, rather than trusting an unprojected saved-result mapping.
    canonical_summary_text["judgments"] = judgments
    fallback_canonical_text = {
        key: assessment.get(key)
        for key in (
            "facts", "derived_assertions", "analysis", "overview_summary",
            "core_questions", "context_evidence", "sources",
        )
    }
    summary_overview = _summary_overview_paragraphs(
        _mapping(assessment.get("summary_overview")),
        executive_readout=assessment.get("executive_readout"),
        canonical_text=canonical_summary_text,
    )
    if assessment.get('reader_contract') == 'final-reader-v1':
        summary_overview, _ = reviewed_final_reader(
            assessment.get('final_reader'), assessment.get('reader_review'), assessment)
    summary_overview_generated = bool(summary_overview)
    if not summary_overview and assessment.get('reader_contract') == 'final-reader-v1':
        summary_overview = list(FALLBACK_SUMMARY_OVERVIEW)
    elif not summary_overview:
        summary_overview = _legacy_summary_overview(
            overview_summary,
            judgments,
            _mapping(assessment.get("validation")).get("reason_codes", ()),
            canonical_text=fallback_canonical_text,
            known_evidence_ids=_summary_known_evidence_ids(assessment),
        )
    summary_overview_status = _text(assessment.get("summary_overview_status"))
    if not summary_overview_generated:
        summary_overview_status = "fallback"
    elif assessment.get('reader_contract') == 'final-reader-v1':
        # Admission is recomputed from the saved reader and review, so a session
        # saved under older admission rules shows the Summary those rules withheld.
        summary_overview_status = "generated"
    elif summary_overview_status not in {"generated", "fallback"}:
        summary_overview_status = "generated" if summary_overview else "fallback"
    climate_sensitivity_rating = {
        "value": sensitivity_value,
        "label": rating["label"],
        "level": rating["level"],
        "tone": rating["tone"],
        "scale": list(_SENSITIVITY_SCALE_LABELS),
        "question": SENSITIVITY_RATING_QUESTION,
        # 3-4 sentence plain-language overall summary embedded in the top overview
        # block; empty for older/blank runs, in which case the card shows only the
        # level gloss (graceful degradation).
        "overview_summary": overview_summary,
        "description": rating["description"],
        "caveat": SENSITIVITY_RATING_CAVEAT,
        "evidence_ids": [
            _text(e) for e in sensitivity_judgment.get("evidence_ids", []) if _text(e)
        ] if isinstance(sensitivity_judgment.get("evidence_ids"), (list, tuple)) else [],
    }

    priorities = sorted(
        _records(assessment.get("priorities")),
        key=lambda item: (_rank(item.get("rank")), _text(item.get("title"))),
    )[:5]
    flags = _records(assessment.get("review_readiness_flags"))[:4]
    minor_climate_points = [
        {
            "point": _text(item.get("point")),
            "why": _text(item.get("why")),
            "how_to_check": _text(item.get("how_to_check")),
            "residual_gap_ids": [
                _text(g) for g in item.get("residual_gap_ids", []) if _text(g)
            ] if isinstance(item.get("residual_gap_ids"), (list, tuple)) else [],
        }
        for item in _records(assessment.get("minor_climate_points"))
    ][:3]
    validation = _mapping(assessment.get("validation"))
    diagnostics = _mapping(assessment.get("recommendation_diagnostics"))
    diagnostic_reasons = diagnostics.get("reason_codes", [])
    all_suppressed = (
        diagnostics.get("parsed_candidate_count", 0) > 0
        and diagnostics.get("final_priority_count", 0) == 0
        and isinstance(diagnostic_reasons, (list, tuple))
        and "RECOMMENDATIONS_ALL_SUPPRESSED" in diagnostic_reasons
    )
    admitted_count = diagnostics.get("admitted_count", 0)
    inconclusive_review = bool(priorities) and (
        diagnostics.get("reviewer_verdict") in {"revise", "block"}
        and isinstance(diagnostic_reasons, (list, tuple))
        and any(code in diagnostic_reasons for code in (
            "SEMANTIC_REVIEW_VERDICT_INVALID",
            "SEMANTIC_REVIEW_UNTARGETED_REVISE",
            "SEMANTIC_REVIEW_UNTARGETED_BLOCK",
        ))
    )
    partially_reviewed = bool(priorities) and (
        diagnostics.get("reviewer_verdict") in {"revise", "block"}
        and isinstance(admitted_count, int) and admitted_count > len(priorities)
    ) or inconclusive_review or bool(diagnostics.get("verification_issues"))
    recommendation_status = "incomplete" if all_suppressed else "partial" if partially_reviewed else "complete"
    recommendation_message = (
        INCOMPLETE_RECOMMENDATION_MESSAGE
        if all_suppressed
        else "Some recommendations contain verification notes. Resolve the identified source questions before using the affected advice." if diagnostics.get('verification_issues')
        else INCONCLUSIVE_REVIEW_MESSAGE if inconclusive_review
        else PARTIAL_RECOMMENDATION_MESSAGE if partially_reviewed
        else NO_RECOMMENDATION_MESSAGE if not priorities else ""
    )
    codes = _mapping(assessment.get("validation")).get("reason_codes", [])
    codes = codes if isinstance(codes, (list, tuple)) else []
    analysis_partial = any(
        isinstance(code, str) and (code.startswith(("PATHWAY_", "GAP_", "RESPONSE_"))
                                  or code in {"FACT_SOURCE_UNRESOLVED", "DERIVATION_INPUT_MISSING"})
        for code in codes
    )
    analysis_message = (
        "Some analysis findings were withheld because their supporting evidence could not be validated. "
        "Fewer findings or actions do not establish an absence of risks or gaps. "
        "Review the source documents and evidence limitations before relying on this assessment."
        if analysis_partial else ""
    )
    executive = _text(assessment.get("executive_readout")) or _text(
        assessment.get("judgment_summary")
    )
    raw_operation_context = _mapping(assessment.get("operation_context"))
    operation_context = {
        key: raw_operation_context.get(key)
        for key in (
            "document_type",
            "instrument_type",
            "country_scope",
            "is_mpa",
            "has_ipf_component",
            "preparation_regime",
            "processing_model",
            "es_regime",
            "warning_codes",
        )
    } if raw_operation_context else {}
    drafting_route = _drafting_route_gate(operation_context)
    reader_priorities = []
    withheld_narrative_count = 0
    for position, priority in enumerate(priorities, start=1):
        reader_priority = dict(priority)
        issue = _mapping(diagnostics.get('verification_issues')).get(priority.get('recommendation_id'))
        if isinstance(issue, dict):
            fields = {key: reader_priority[key] for key in ('title', 'decision', 'minimum_action',
                      'enhanced_action', 'enhanced_activation', 'narrative', 'limitation', 'caution')
                      if isinstance(reader_priority.get(key), str)}
            displayed = review_display_text(list(fields.values()), issue)
            if displayed is not None:
                reader_priority.update(zip(fields, displayed))
                note = 'Verify before sharing: ' + issue['verification_note'].strip()
                # The action and narrative are separate visible views of the same decision.
                for key in ('minimum_action', 'narrative'):
                    if note not in _text(reader_priority.get(key)):
                        reader_priority[key] = '[' + note + '] ' + _text(reader_priority.get(key))
        narrative = _text(priority.get("narrative"))
        action_text = " ".join(_text(priority.get(key)) for key in
                               ("decision", "minimum_action", "enhanced_action"))
        # A narrative may not introduce a contribution classification absent from
        # the reviewed action. Retain every field/qualification through the fallback.
        # Explicitly negated classifications are not added contribution claims.
        contribution_text = re.sub(
            r"\b(?:not|rather than)\s+(?:(?:a|an)\s+)?responsiveness\b",
            "", narrative, flags=re.IGNORECASE,
        )
        if re.search(r"\bresponsiveness\b", contribution_text, re.IGNORECASE) and not re.search(
            r"\bresponsiveness\b", action_text, re.IGNORECASE
        ):
            reader_priority["narrative"] = ""
            withheld_narrative_count += 1
        # Renumber rank to a clean 1..N sequence in the already rank-sorted order.
        # The Claude 5.5 models sometimes emit non-sequential rank integers
        # (e.g. 1, 3, 5) or duplicates, which the reader-integrity validator
        # (PRIORITY_RANK_ORDER_INVALID, which requires ranks == [1..N]) rejects.
        # Normalising here preserves the model's intended ordering while
        # satisfying the invariant; priority_summary is derived from these, so it
        # stays consistent.
        reader_priority["rank"] = position
        reader_priority["title"] = _normalize_priority_title(priority.get("title"))
        # Display-only acronym casing. Keep assessment routing values, source
        # excerpts and evidence IDs unchanged; all surfaces consume this reader.
        for key in ("title", "narrative", "decision", "minimum_action",
                    "enhanced_action", "enhanced_activation", "responsible_function",
                    "completion_evidence", "limitation", "caution"):
            if isinstance(reader_priority.get(key), str):
                reader_priority[key] = re.sub(r"\bpid\b", "PID", reader_priority[key])
        for key in ("current_document_drafting", "operational_instrument_drafting"):
            block = reader_priority.get(key)
            if isinstance(block, dict):
                block = dict(block)
                if block.get("target_document") == "pid":
                    block["target_document"] = "PID"
                role = 'current_document' if key == 'current_document_drafting' else 'operational_instrument'
                issue = _mapping(diagnostics.get('verification_issues')).get(priority.get('recommendation_id', '') + '::' + role)
                if isinstance(issue, dict):
                    displayed = review_display_text([_text(block.get('text'))], issue)
                    if displayed is not None:
                        block['text'] = displayed[0]
                        note = 'Verify before sharing: ' + issue['verification_note'].strip()
                        reader_priority['minimum_action'] = '[' + note + '] ' + _text(reader_priority.get('minimum_action'))
                        reader_priority['narrative'] = '[' + note + '] ' + _text(reader_priority.get('narrative'))
                if isinstance(block.get("text"), str):
                    block["text"] = re.sub(r"\bpid\b", "PID", block["text"])
                reader_priority[key] = block
        if not drafting_route["confirmed"]:
            reader_priority.pop("current_document_drafting", None)
            reader_priority.pop("operational_instrument_drafting", None)
        reader_priority["project_cycle"] = _project_cycle_for_operation(
            operation_context, reader_priority
        )
        reader_priorities.append(reader_priority)
    summary_gaps = _summary_gap_items(assessment, reader_priorities)
    if (len(summary_gaps) >= 3 and len(reader_priorities) < 3
            and recommendation_status != "incomplete" and not inconclusive_review):
        recommendation_status = "partial"
        recommendation_message = (
            "Fewer than three priorities were validated despite several material findings. "
            "Review the uncovered findings before relying on this note; do not add actions just to meet a count."
        )
    if (not reader_priorities and recommendation_status != "incomplete"
            and "OPERATIONAL_GUIDANCE_WITHHELD" in codes):
        # 2026-11-17: say why, and point to the fix, instead of a neutral "none identified".
        recommendation_status = "partial"
        recommendation_message = ROUTE_UNRESOLVED_NO_PRIORITY_MESSAGE
    return _scrub_placeholders({
        "assessment_themes": _assessment_themes(_summary_gap_items(assessment, reader_priorities, limit=12), core_questions, reader_priorities, minor_climate_points, assessment=assessment),
        "executive_readout": executive,
        "operation_context": operation_context,
        "reader_contract": "final-reader-v1" if assessment.get("reader_contract") == "final-reader-v1" else "legacy",
        "drafting_route_status": drafting_route["status"],
        "overview_summary": overview_summary,
        "judgments": judgments,
        "summary_overview": summary_overview,
        "summary_overview_status": summary_overview_status,
        "executive_strengths": executive_sections["strengths"],
        "executive_gaps": executive_sections["gaps"],
        "reader_review_notice": reader_review_notice(assessment.get("final_reader"), assessment.get("reader_review"), assessment) if assessment.get("reader_contract") == "final-reader-v1" else "",
        "climate_sensitivity_rating": climate_sensitivity_rating,
        "core_questions": core_questions,
        "existing_responses": existing_responses,
        "summary_gaps": summary_gaps,
        "analysis_status": "partial" if analysis_partial else "complete",
        "analysis_message": analysis_message,
        "priorities": reader_priorities,
        "recommendation_status": recommendation_status,
        "recommendation_message": recommendation_message,
        "review_readiness_flags": [dict(item) for item in flags],
        "minor_climate_points": minor_climate_points,
        "priority_summary": _priority_summary(reader_priorities, diagnostics),
        "evidence_status": _text(assessment.get("evidence_status")) or "approved",
        "technical_annex": {
            "run_id": _text(assessment.get("run_id")),
            "schema_version": _text(assessment.get("schema_version")),
            "bank_release_id": _text(assessment.get("bank_release_id")),
            "validation_status": _text(validation.get("status")),
            "summary_overview_status": summary_overview_status,
            "recommendation_candidate_count": diagnostics.get(
                "raw_candidate_count", 0
            ),
            "recommendation_admitted_count": diagnostics.get(
                "admitted_count", 0
            ),
            "withheld_narrative_count": withheld_narrative_count,
            "recommendation_final_count": diagnostics.get(
                "final_priority_count", 0
            ),
            "semantic_reviewer_invoked": diagnostics.get(
                "reviewer_invoked", False
            ),
            "live_research_count": _mapping(
                assessment.get("manifest")
            ).get("live_research_count", 0),
            "semantic_reviewer_verdict": _text(
                diagnostics.get("reviewer_verdict")
            ) or "not_invoked",
            "recommendation_reason_codes": diagnostics.get("reason_codes", []),
            "unsupported_numeric_tokens": diagnostics.get(
                "unsupported_numeric_tokens", []
            ),
            "semantic_review_object_ids": [
                _text(item)
                for item in diagnostics.get("semantic_review_object_ids", [])
                if _text(item)
            ][:12] if isinstance(
                diagnostics.get("semantic_review_object_ids"), list
            ) else [],
            "candidate_suppressions": _records(
                diagnostics.get("candidate_suppressions")
            )[:3],
            # Support-only fields: present only when the reviewer format retry
            # ran or every recommendation was withheld. Not rendered to readers.
            **({"semantic_review_retry": _mapping(diagnostics.get("semantic_review_retry"))}
               if _mapping(diagnostics.get("semantic_review_retry")) else {}),
            **({"semantic_review_excerpt": _text(diagnostics.get("semantic_review_excerpt"))[:6000]}
               if _text(diagnostics.get("semantic_review_excerpt")) else {}),
        },
        "advisory_notice": ADVISORY_NOTICE,
    })


_DEFAULT_LIMITATIONS = (
    "This automated screening is advisory and is limited by the coverage and detail "
    "of the uploaded documents. The team should confirm material findings through "
    "project and country expertise."
)


_METHODOLOGY_NOTE = (
    "Here is how this analysis was put together, in plain terms. The tool first "
    "reads your document and pulls out the concrete facts it can find - what the "
    "project will do, where, for whom, and what safeguards it already includes. "
    "It then looks at how climate pressures and conflict or fragility affect each "
    "other in this setting, and checks every finding against those facts. It only "
    "offers a recommendation when the evidence clearly supports one, and a second "
    "automated check screens for over-reach. Each point is linked to recorded "
    "evidence so its basis can be reviewed. Interpretations remain advisory: "
    "confirm material findings against source documents and specialist judgment."
)

_ID_TYPE_LABELS = {
    "PF": "Project fact", "RG": "Residual gap", "ER": "Existing response",
    "PW": "Climate-FCV pathway", "CE-LIVE": "Live research", "CE": "Context evidence",
}


def _id_type(identifier: str) -> str:
    if identifier.upper().startswith("CE-LIVE"):
        return "CE-LIVE"
    prefix = identifier.split("-", 1)[0].upper()
    return prefix


def _chain_prose(chain: list) -> str:
    parts = [_text(c) for c in chain if _text(c)]
    if len(parts) >= 3:
        middle = ", ".join(parts[1:-1])
        return f"{parts[0]}, leading through {middle}, to {parts[-1]}."
    return "; ".join(parts) + ("." if parts else "")


_LIVE_STUB = "Accepted live-research evidence for this run."
_LIVE_CAUTION_SUFFIX = " (caution: outside the standard trusted list)"
_LIVE_CAUTION_SENTENCE = ("Some live web sources are outside the standard trusted list; "
                          "check them before relying on them.")
_LIVE_PROVIDER_SUMMARY_SENTENCE = ("Some live web excerpts are search-provider summaries, "
                                   "not verbatim quotes from the source; check the originals.")


def _live_source_details(record: object) -> list[dict]:
    details = _mapping(record).get("source_details")
    if not isinstance(details, (list, tuple)):
        return []
    return [d for d in details if isinstance(d, dict)]


def _live_has_caution(record: object) -> bool:
    return any(_text(d.get("trust_tier")) == "caution"
               for d in _live_source_details(record))


def _live_has_provider_summary(record: object) -> bool:
    return any(_text(d.get("provider_summary")) == "yes"
               for d in _live_source_details(record))


def _live_evidence_text(record: object) -> str:
    statement = _text(_mapping(record).get("statement"))
    if not statement:
        return _LIVE_STUB
    details = _live_source_details(record)
    title = next((_text(d.get("title")) for d in details[:1] if _text(d.get("title"))), "")
    text = statement + (f" (Source: {title})" if title else "")
    notes = []
    if _live_has_caution(record):
        notes.append("outside the standard trusted list")
    if _live_has_provider_summary(record):
        notes.append(PROVIDER_SUMMARY_CAUTION)
    if notes == ["outside the standard trusted list"]:
        text += _LIVE_CAUTION_SUFFIX
    elif notes:
        text += f" (caution: {'; '.join(notes)})"
    return text


def build_evidence_trail(assessment: dict[str, object]) -> dict[str, object]:
    """Project a plain-language evidence trail from the raw verified assessment.

    Deterministic; resolves only IDs actually cited in judgments/priorities.
    Resolution priority for a cited ID: facts > residual gaps > existing
    responses > pathways, then CE-LIVE / CE stubs, then "reference not resolved".
    """
    analysis = _mapping(assessment.get("analysis"))
    facts = {_text(f.get("claim_id")): f for f in _records(assessment.get("facts"))}
    responses = {_text(r.get("response_id")): r
                 for r in _records(analysis.get("existing_responses"))}
    gaps = {_text(g.get("gap_id")): g
            for g in _records(analysis.get("residual_gaps"))}
    pathways_raw = _records(analysis.get("pathways"))
    pathways_by_id = {_text(p.get("pathway_id")): p for p in pathways_raw}

    live_by_id = {_text(r.get("evidence_id")): r
                  for r in _records(assessment.get("context_evidence"))
                  if _text(r.get("evidence_id")).startswith("CE-LIVE-")}

    pathways = []
    for p in pathways_raw:
        chain_prose = _chain_prose(
            p.get("chain") if isinstance(p.get("chain"), list) else []
        )
        if not chain_prose:
            # A pathway with no chain prose (e.g. a thin model run) would render
            # as a naked "Climate -> FCV:" label; drop it rather than show a stub.
            continue
        direction = _text(p.get("direction"))
        label = ("Climate -> FCV" if direction == "climate_to_fcv"
                 else "FCV -> Climate" if direction == "fcv_to_climate"
                 else direction or "Pathway")
        pathways.append({
            "direction_label": label,
            "chain_prose": chain_prose,
            "anchor_ids": [_text(a) for a in p.get("project_anchor_ids", []) if _text(a)]
            if isinstance(p.get("project_anchor_ids"), (list, tuple)) else [],
        })

    cited: list[str] = []
    judgments = _mapping(assessment.get("judgments"))
    # JSON object key order must not change the exported evidence sequence.
    for key in sorted(judgments):
        jm = _mapping(judgments[key])
        eids = jm.get("evidence_ids")
        if isinstance(eids, (list, tuple)):
            for eid in eids:
                if _text(eid):
                    cited.append(_text(eid))
    for pr in _records(assessment.get("priorities")):
        for field in ("project_anchor_ids", "pathway_ids", "existing_response_ids",
                      "residual_gap_ids", "instrument_claim_ids"):
            vals = pr.get(field)
            if isinstance(vals, (list, tuple)):
                cited.extend(_text(v) for v in vals if _text(v))

    cited.extend(item["gap_id"] for item in _summary_gap_items(
        assessment, _records(assessment.get("priorities"))
    ))
    seen: set[str] = set()
    evidence_key = []
    for cid in cited:
        if cid in seen:
            continue
        seen.add(cid)
        t = _id_type(cid)
        label = _ID_TYPE_LABELS.get(t, "Reference")
        if cid in facts:
            f = facts[cid]
            text = " ".join(
                x for x in (_text(f.get("subject")), _text(f.get("predicate")),
                             _text(f.get("object"))) if x
            ) or _text(f.get("supporting_excerpt"))
        elif cid in gaps:
            text = _text(gaps[cid].get("statement"))
        elif cid in responses:
            text = _text(responses[cid].get("description"))
        elif cid in pathways_by_id:
            text = _chain_prose(
                pathways_by_id[cid].get("chain")
                if isinstance(pathways_by_id[cid].get("chain"), list) else []
            )
        elif t == "CE-LIVE":
            text = _live_evidence_text(live_by_id.get(cid))
        elif t == "CE":
            text = "Context evidence cited for this run (summary not stored)."
        else:
            text = "Reference not resolved."
        if not _text(text):
            # Skip entries that resolve to nothing (e.g. a cited pathway whose
            # chain came back empty) rather than showing a bare code with no text.
            continue
        evidence_key.append({"id": cid, "type_label": label, "text": text})

    diag = _mapping(assessment.get("recommendation_diagnostics"))
    manifest = _mapping(assessment.get("manifest"))
    diagnostics = {
        "candidate_count": diag.get("raw_candidate_count", 0),
        "admitted_count": diag.get("admitted_count", 0),
        "final_count": diag.get("final_priority_count", 0),
        "reviewer_verdict": _text(diag.get("reviewer_verdict")) or "not_invoked",
        "live_research_count": manifest.get("live_research_count", 0),
        "bank_release": _text(assessment.get("bank_release_id")),
        "evidence_status": _text(assessment.get("evidence_status")),
    }
    limitations_raw = analysis.get("evidence_limitations")
    if isinstance(limitations_raw, (list, tuple)):
        limitations = " ".join(
            _text(item) for item in limitations_raw if _text(item)
        )
    else:
        limitations = _text(limitations_raw)

    if any(_live_has_caution(r) for r in live_by_id.values()):
        limitations = (limitations + " " + _LIVE_CAUTION_SENTENCE).strip()
    if any(_live_has_provider_summary(r) for r in live_by_id.values()):
        limitations = (limitations + " " + _LIVE_PROVIDER_SUMMARY_SENTENCE).strip()

    if not manifest.get('live_research_count', 0):
        limitations = ('No live web evidence was included. Check current-context claims against current sources before sharing. '
                       + limitations).strip()

    return {
        "methodology_note": _METHODOLOGY_NOTE,
        "pathways": pathways,
        "limitations": limitations,
        "evidence_key": evidence_key,
        "diagnostics": diagnostics,
    }


def attach_provenance(reader: dict[str, object], assessment: dict[str, object]) -> dict[str, object]:
    """Attach the evidence trail and static literature references to a reader.

    Called after build_reader_model/validate_reader_model so it is additive and
    never affects reader-integrity validation.
    """
    # Scrub dashes/placeholders here too: attach_provenance runs AFTER
    # build_reader_model's _scrub_placeholders pass, so model-generated
    # evidence-trail text and source descriptions would otherwise keep em/en
    # dashes (house style is ASCII hyphens) and any stray placeholder cue.
    reader["evidence_trail"] = _scrub_placeholders(build_evidence_trail(assessment))
    reader["sources"] = _scrub_placeholders(
        [dict(entry) for entry in CLIMATE_LITERATURE_REFERENCES]
    )
    reader["guidance_items"] = build_climate_guidance_items(reader.get("core_questions"), reader.get("sources"))
    return reader


def _all_strings(value: object):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _all_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _all_strings(item)


def drafting_text_complete(text: str) -> bool:
    """A draft is complete when its own prose ends a sentence.

    A trailing bracketed reviewer marker ("[Verify before sharing: ...]") is
    display annotation, not part of the draft, so it is ignored here. Plain
    string operations keep this linear on untrusted model text.
    """
    core = (text or "").rstrip()
    if core.endswith("]"):
        start = core.rfind("[")
        if start >= 0 and "]" not in core[start + 1:-1]:
            core = core[:start].rstrip()
    return bool(core) and core[-1:] in ".?!"


def validate_reader_model(model: dict[str, object]) -> tuple[str, ...]:
    """Return deterministic reader-integrity reason codes."""

    issues: list[str] = []
    executive = _text(model.get("executive_readout"))
    if executive:
        words = len(executive.split())
        if not 160 <= words <= 900:
            issues.append("EXECUTIVE_LENGTH_INVALID")
        if executive[-1:] not in ".?!":
            issues.append("EXECUTIVE_SENTENCE_INCOMPLETE")

    judgments = _records(model.get("judgments"))
    if [item.get("dimension") for item in judgments] != [
        key for key, _, _ in DIMENSIONS
    ]:
        issues.append("JUDGMENT_DIMENSIONS_INCOMPLETE")
    for judgment in judgments:
        dimension = _text(judgment.get("dimension"))
        if _text(judgment.get("value")) not in _READER_ALLOWED.get(dimension, set()):
            issues.append("JUDGMENT_VALUE_INVALID")
        rationale = _text(judgment.get("rationale"))
        if not rationale or rationale[-1:] not in ".?!":
            issues.append("JUDGMENT_RATIONALE_INCOMPLETE")

    priorities = _records(model.get("priorities"))
    ranks = [_rank(item.get("rank")) for item in priorities]
    if ranks != list(range(1, len(priorities) + 1)):
        issues.append("PRIORITY_RANK_ORDER_INVALID")
    titles = [_text(item.get("title")).casefold() for item in priorities]
    if len(titles) != len(set(titles)):
        issues.append("DUPLICATE_PRIORITY_TITLE")
    required = (
        "recommendation_id",
        "title",
        "decision",
        "minimum_action",
        "confidence",
    )
    operation_context = _mapping(model.get("operation_context"))
    drafting_withheld = (
        _text(model.get("drafting_route_status"))
        == "withheld_unresolved_route"
    )
    drafting_required = (
        "target_document",
        "target_section",
        "drafting_status",
        "text",
        "project_basis_ids",
        "gap_basis_ids",
        "guidance_ids",
    )
    for priority in priorities:
        current_value = priority.get("current_document_drafting")
        current = _mapping(current_value)
        # Native decisions survive absent/rejected optional wording. A supplied
        # malformed artifact still fails; legacy readers keep their old contract.
        optional_absent = current_value is None and model.get("reader_contract") == "final-reader-v1"
        if (
            not current or any(key not in current for key in drafting_required)
        ) and not drafting_withheld and not optional_absent:
            issues.append("CURRENT_DRAFTING_INCOMPLETE")
        optional_value = priority.get("operational_instrument_drafting")
        if optional_value is not None and not isinstance(optional_value, dict):
            issues.append("OPERATIONAL_DRAFTING_MALFORMED")
        for block in (current, _mapping(optional_value)):
            if not block:
                continue
            if not drafting_text_complete(_text(block.get("text"))):
                issues.append("DRAFTING_TEXT_INCOMPLETE")

    if any(not all(_text(item.get(key)) for key in required) for item in priorities):
        issues.append("PRIORITY_FIELD_INCOMPLETE")
    summary = _mapping(model.get("priority_summary"))
    summary_titles = summary.get("titles")
    if (
        summary.get("count") != len(priorities)
        or summary_titles != [_text(item.get("title")) for item in priorities]
        or not _text(summary.get("statement"))
    ):
        issues.append("PRIORITY_SUMMARY_MISMATCH")


    if any(
        _placeholder_spans(value, first_only=True) or _BARE_PLACEHOLDER.fullmatch(value)
        for value in _all_strings(model)
    ):
        issues.append("UNRESOLVED_PLACEHOLDER")
    if any(
        value.rstrip().endswith(("[", "{", "…"))
        for value in _all_strings(model)
        if value.strip()
    ):
        issues.append("TRUNCATED_READER_FIELD")
    return tuple(dict.fromkeys(issues))


def _heading(level: int, text: str) -> str:
    return f"<h{level}>{html.escape(text)}</h{level}>"


def _drafting_html(label: str, value: object) -> str:
    block = _mapping(value)
    if not block:
        return ""
    parts = ['<section class="climate-drafting-block">']
    parts.append(_heading(4, label))
    destination = " - ".join(_text(block.get(key)) for key in
                              ("target_document", "target_section") if _text(block.get(key)))
    if destination:
        parts.append('<p class="climate-drafting-destination">For: '
                     + html.escape(destination) + '</p>')
    parts.append(
        '<div class="climate-drafting-text">'
        + html.escape(_text(block.get("text")))
        + "</div>"
    )
    parts.append("</section>")
    return "".join(parts)



def _purpose_band_html(class_name: str, label: str, text: str, icon: str) -> str:
    """Render a labelled purpose band whose meaning does not depend on colour."""

    return (
        f'<div class="climate-purpose-band {html.escape(class_name)}">'
        f'<span class="climate-purpose-icon" aria-hidden="true">'
        f'{html.escape(icon)}</span><div><strong>{html.escape(label)}</strong>'
        f'<p>{html.escape(text)}</p></div></div>'
    )


def _reference_panel(number: int, title: str, description: str) -> str:
    return ('<section class="climate-report-section climate-reference-panel">'
            '<div class="climate-section-heading"><span class="climate-section-number">'
            + f'{number:02d}' + '</span><h2>' + html.escape(title) + '</h2></div>'
            '<p class="climate-section-description">' + html.escape(description) + '</p>')


_ACTION_CUE_RE = re.compile(
    r"^(?:(?:In the|The)\s+(?:PAD|PID|PCN|Project Paper|Program Paper|task team|team)\b|"
    r"(?:Embed|Establish|Add|Include|Strengthen|Ensure|Update|Develop|Build|Require|Screen|Integrate|Clarify|Define|Revise)\b)"
    r"|\b(?:task team|team)\s+(?:should|could|can)\b",
    re.IGNORECASE,
)


def _priority_sections(priority: dict[str, object]) -> list[tuple[str, list[str]]]:
    """Use generated paragraphs, splitting at the first action-cue paragraph (>=1 per zone)."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", _text(priority.get("narrative"))) if p.strip()]
    split_at = 1 if len(paragraphs) > 1 else len(paragraphs)
    if len(paragraphs) > 2:
        for idx in range(1, len(paragraphs)):
            if _ACTION_CUE_RE.search(paragraphs[idx]):
                split_at = idx
                break
    why = paragraphs[:split_at] or [_text(priority.get("limitation"))]
    action = paragraphs[split_at:] or (paragraphs[1:] if len(paragraphs) > 1 else [_text(priority.get("minimum_action") or priority.get("decision"))])
    return [("Why this matters", [p for p in why if p]),
            ("What the team could do", [p for p in action if p])]


def _priority_detail_content(priority: dict[str, object]) -> tuple[list[str], str, list[tuple[str, str]]]:
    """Show authored qualifications, retaining conditional work absent from the body."""
    def normalize(text: str) -> str:
        return " ".join(text.split()).lower()
    visible = [normalize(p) for _, paragraphs in _priority_sections(priority) for p in paragraphs]
    body = " ".join(visible)
    paragraphs = []
    seen = set()
    for key in ("limitation", "caution"):
        text = _text(priority.get(key))
        normalized = normalize(text)
        if text and normalized not in visible and normalized not in seen:
            paragraphs.append(text)
            seen.add(normalized)
    further = [_text(priority.get(key)) for key in ("enhanced_action", "enhanced_activation")]
    followup = " ".join(text for text in further if text) if further[0] and any(
        text and normalize(text) not in body for text in further) else ""
    notes = [(label, _text(priority.get(key))) for label, key in
             (("Suggested lead", "responsible_function"), ("Confidence", "confidence"))
             if _text(priority.get(key))]
    return paragraphs, followup, notes


def _priority_detail_timing(priority: dict[str, object]) -> list[tuple[str, str]]:
    """Keep distinct timing advice, without repeating action/completion rows."""
    cycle = _mapping(priority.get("project_cycle"))
    known = " ".join([p for _, paragraphs in _priority_sections(priority) for p in paragraphs]
                     + [_text(priority.get(key)) for key in ("minimum_action", "completion_evidence")])
    known = " ".join(known.split()).lower()
    return [(label, text) for prefix in ("primary", "secondary")
            if (label := _text(cycle.get(prefix + "_label")))
            and (text := _text(cycle.get(prefix + "_text")))
            and " ".join(text.split()).lower() not in known]


def render_reader_html(
    model: dict[str, object],
    *,
    snapshot_sha256: str | None = None,
    report_meta: dict[str, object] | None = None,
    dd: dict[str, object] | None = None,
) -> str:
    """Render escaped HTML from the canonical reader dictionary aligned with 2026-12-04 editorial rules."""
    import review_stage as review_stage_mod

    del snapshot_sha256  # run telemetry is never printed in reader outputs
    dd = dd if isinstance(dd, dict) else {}
    meta = report_meta if isinstance(report_meta, dict) else {}
    priorities = _records(model.get("priorities"))
    readout = review_stage_mod.normalize_climate_readout(
        dd.get("climate_readout"), [_rank(p.get("rank")) for p in priorities]
    )

    parts = ['<article class="climate-verified-assessment">']
    if model.get("analysis_status") == "partial" and _text(model.get("analysis_message")):
        parts.append("<p><strong>Assessment evidence is incomplete</strong>: "
                     + html.escape(_text(model["analysis_message"])) + "</p>")
    if model.get("recommendation_status") == "partial":
        parts.append("<p><strong>Recommendations need review</strong>: "
                     + html.escape(_text(model.get("recommendation_message")) or PARTIAL_RECOMMENDATION_MESSAGE) + "</p>")
    if model.get("recommendation_status") == "incomplete":
        parts.append("<p><strong>Recommendations stage incomplete</strong>: "
                     + html.escape(INCOMPLETE_RECOMMENDATION_MESSAGE) + "</p>")
    if _text(model.get("runtime_mode")) == "smoke":
        parts.append(
            '<p class="climate-smoke-warning">'
            + html.escape(SMOKE_RUNTIME_WARNING)
            + "</p>"
        )
    if _text(model.get("evidence_status")) == "preview; not approved":
        parts.append(
            '<p class="climate-preview-warning">'
            + html.escape(CANDIDATE_PREVIEW_WARNING)
            + "</p>"
        )
    operation_context = _mapping(model.get("operation_context"))
    drafting_route = _drafting_route_gate(operation_context)
    if operation_context and not drafting_route["confirmed"]:
        parts.append(
            "<p>Suggested document wording is not shown because the "
            "document type or financing route could not be confirmed reliably.</p>"
        )
    summary_paras = [p for p in (readout.get("summary") or []) if _text(p)]
    if summary_paras:
        parts.append('<section class="climate-exec-summary">')
        parts.append(_heading(2, "Executive summary"))
        for paragraph in summary_paras:
            parts.append('<p>' + html.escape(_text(paragraph)) + '</p>')
        parts.append('</section>')
    parts.append(_paired_ratings_html(model))
    for paragraph in model.get("summary_overview", []) or [model.get("overview_summary", "")]:
        if _text(paragraph):
            parts.append('<p class="climate-overview-summary">' + html.escape(_text(paragraph)) + '</p>')
    # Native reports use the independently reviewed opening, not its unreviewed precursor.
    if model.get('reader_contract') != 'final-reader-v1':
        parts.append(_heading(2, HEADINGS[0]))
        for _exec_para in re.split(r"\n\s*\n+", _text(model.get("executive_readout")).strip()):
            _exec_para = _exec_para.strip()
            if not _exec_para:
                continue
            _m = re.match(r"^(.*?[.!?])(\s+)([\s\S]*)$", _exec_para)
            if _m:
                parts.append(
                    f"<p><strong>{html.escape(_m.group(1))}</strong>"
                    f"{html.escape(_m.group(2) + _m.group(3))}</p>"
                )
            else:
                parts.append(f"<p><strong>{html.escape(_exec_para)}</strong></p>")

    parts.append(_heading(2, "Assessment findings"))
    parts.append(_themes_html(model))
    gaps = [_text(item.get("text")) for item in _records(model.get("summary_gaps"))[:5]
            if _text(item.get("text"))]
    if gaps and not model.get("assessment_themes"):
        parts.append(_heading(2, "Supporting gap findings"))
        parts.append("<ul>" + "".join("<li>" + html.escape(text) + "</li>" for text in gaps) + "</ul>")
        if re.search(r"\b(?:peace|social|dividends?)\b", " ".join(gaps), re.IGNORECASE):
            parts.append("<p>Optional wider dividends depend on the project's scope; "
                         "they are not required in every project.</p>")

    parts.append(_heading(2, HEADINGS[2]))
    priority_summary = _mapping(model.get("priority_summary"))
    advisory = priority_advisory_text("climate")
    if priorities:
        statement = _without_removed_sections(_text(priority_summary.get("statement")))
        parts.append('<div class="climate-priority-summary">')
        if statement:
            parts.append("<p>" + html.escape(statement) + "</p>")
        if advisory not in statement:
            parts.append("<p>" + html.escape(advisory) + "</p>")
        parts.append("</div>")
    if not priorities:
        parts.append(f"<p>{html.escape(_without_removed_sections(_no_priority_message(model)))}</p>")
    for priority in priorities:
        rank = _rank(priority.get("rank"))
        parts.append(
            f'<details id="climate-priority-{rank}" class="climate-priority-card" open>'
        )
        parts.append(
            '<summary><h3 class="pc-title"><span class="pc-rank">'
            + str(rank) + '</span><span class="pc-title-text">'
            + html.escape(_text(priority.get('title'))) + "</span></h3></summary>"
        )
        parts.append('<div class="climate-priority-body">')
        for label, paragraphs in _priority_sections(priority):
            if paragraphs:
                zone = "zone-why" if label == "Why this matters" else "zone-act"
                parts.append('<section class="pc-zone ' + zone + '"><h4 class="pc-zone-title">' + label + '</h4>')
                for paragraph in paragraphs:
                    parts.append('<p class="pc-narr">' + html.escape(paragraph) + '</p>')
                parts.append('</section>')
        parts.append('<details class="climate-priority-detail"><summary>Practical considerations and Suggested Text</summary>')
        detail_paragraphs, followup, notes = _priority_detail_content(priority)
        for paragraph in detail_paragraphs:
            parts.append('<p class="climate-priority-detail-prose">' + html.escape(paragraph) + '</p>')
        if followup:
            parts.append('<p class="climate-priority-detail-followup"><strong>Optional further work:</strong> '
                         + html.escape(followup) + '</p>')
        if notes:
            parts.append('<p class="climate-priority-detail-note"><small>'
                         + ' | '.join(html.escape(label + ': ' + value) for label, value in notes)
                         + '</small></p>')
        timing = _priority_detail_timing(priority)
        if timing:
            parts.append('<div class="climate-priority-detail-timing">')
            for label, value in timing:
                parts.append(
                    '<p><strong>' + html.escape(label) + ':</strong> '
                    + html.escape(value) + '</p>'
                )
            parts.append('</div>')
        current_drafting = priority.get("current_document_drafting") if _drafting_route_gate(
            operation_context, priority)["can_render"] else None
        parts.append(_drafting_html("Suggested Text", current_drafting))
        operational_drafting = priority.get("operational_instrument_drafting") if drafting_route["confirmed"] else None
        parts.append(_drafting_html("Suggested Text for an operational instrument", operational_drafting))
        parts.append("</details></div></details>")

    guidance_items = [
        item for item in _records(model.get("guidance_items"))
        if _is_public_world_bank_url(item.get("url"))
    ]
    if guidance_items:
        parts.append(_reference_panel(5, "Guidance and sources", "Selected WBG resources to help the team take the findings forward."))
        parts.append(
            '<details class="climate-guidance-disclosure"><summary>'
            "Where the team can go for more detailed follow-up</summary>"
            '<div class="climate-guidance-body">'
            "<p>These sources are selected because they speak directly to the "
            "current findings. This is not a standard reading list.</p>"
        )
        for item in guidance_items:
            title = html.escape(_text(item.get("title")))
            url = html.escape(_text(item.get("url")))
            parts.append('<article class="climate-guidance-item">')
            parts.append(
                f'<h3><a href="{url}" target="_blank" rel="noopener">'
                f"{title}</a></h3>"
            )
            practical_value = _text(item.get("practical_value"))
            if practical_value:
                parts.append(
                    '<p class="climate-guidance-value">'
                    + html.escape(practical_value)
                    + "</p>"
                )
            parts.append("</article>")
        parts.append("</div></details></section>")

    basis = climate_basis_text(model, meta, dd)
    if basis:
        parts.append(f'<p class="climate-basis">{html.escape(basis)}</p>')

    parts.append(
        '<p class="climate-advisory">'
        + html.escape(_text(model.get("advisory_notice")))
        + "</p></article>"
    )
    return "".join(parts)


def _docx_drafting(report: Report, label: str, value: object) -> None:
    block = _mapping(value)
    text = _text(block.get("text"))
    if not text:
        return
    destination = " - ".join(_text(block.get(key)) for key in
                              ("target_document", "target_section") if _text(block.get(key)))
    report.drafting_box(text, destination, label=label, note="")


def _docx_priority_target(
    priority: dict[str, Any], operation_context: dict[str, object]
) -> str:
    """Show only targets for drafting blocks that pass the reader route gate."""
    route = _drafting_route_gate(operation_context, priority)
    blocks = []
    if route["can_render"]:
        blocks.append(_mapping(priority.get("current_document_drafting")))
    if _drafting_route_gate(operation_context)["confirmed"]:
        blocks.append(_mapping(priority.get("operational_instrument_drafting")))
    targets = []
    for block in blocks:
        target = " - ".join(
            _text(block.get(key))
            for key in ("target_document", "target_section")
            if _text(block.get(key))
        )
        if target and target not in targets:
            targets.append(target)
    return "; ".join(targets)


def _docx_status_notices(report: Report, model: dict[str, object]) -> None:
    """Keep genuine evidence/runtime warnings ahead of the assessment."""
    if model.get("analysis_status") == "partial" and _text(model.get("analysis_message")):
        report.caution("Assessment evidence is incomplete", [_text(model["analysis_message"])])
    if model.get("recommendation_status") == "partial":
        report.caution(
            "Recommendations need review",
            [_text(model.get("recommendation_message")) or PARTIAL_RECOMMENDATION_MESSAGE],
        )
    if model.get("recommendation_status") == "incomplete":
        report.caution("Recommendations stage incomplete", [INCOMPLETE_RECOMMENDATION_MESSAGE])
    if _text(model.get("runtime_mode")) == "smoke":
        report.caution(SMOKE_RUNTIME_WARNING)
    if _text(model.get("evidence_status")) == "preview; not approved":
        report.caution(CANDIDATE_PREVIEW_WARNING)


# Readout restructure (editorial rules 2026-12-04): shared basis-line wording, the pinned climate reports
# (mirrors PINNED_CLIMATE_GUIDANCE in static/fcv_readout.js) and reader casing for document keys.
BASIS_JUDGMENT = (
    "Sensitivity and responsiveness judgments are the tool's own, not an official WBG classification, and "
    "this note is not a compliance, eligibility, adequacy or clearance decision."
)
BASIS_ABSENCE = "Where the note says something is missing, it means it was not found in the documents supplied."
FALLBACK_BASIS_NOTE = (
    "No overall assessment is shown for this run because it could not be checked against the project "
    "documents; the findings and priorities are unaffected."
)
PINNED_CLIMATE_GUIDANCE = (
    {"title": "Maximizing the Peace and Social Dividends of Climate Action",
     "url": "https://www.worldbank.org/en/topic/fragilityconflictviolence/publication/maximizing-the-peace-and-social-dividends-of-climate-action",
     "use": "Use this source to identify how climate action can strengthen peace and social outcomes, and where project design can maximize those dividends."},
    {"title": "FCV-Sensitive Climate Action Framework",
     "url": "https://www.worldbank.org/en/topic/fragilityconflictviolence/publication/framework-for-promoting-fcv-sensitive-climate-action",
     "use": "Use this source to stress-test whether climate action is conflict-sensitive, avoids harm and remains deliverable in fragile settings."},
    {"title": "Defueling Conflict",
     "url": "https://www.worldbank.org/en/topic/environment/publication/defueling-conflict-environment-and-natural-resource-management-as-a-pathway-to-peace",
     "use": "Use this source to assess how environmental and natural-resource governance can reduce conflict risks and create incentives for cooperation."},
)
# Run telemetry and generic disclaimers never reach the reader (defect 3; caveats are stated once).
_TELEMETRY = re.compile(r"review snapshot|preview-[0-9a-f]{6,}|\bsnapshot sha|does not constitute", re.IGNORECASE)
_DOC_ACRONYMS = frozenset([
    "pad", "pid", "pcn", "pom", "esmf", "escp", "esrs", "sep", "rpf", "rap", "lmp", "grm", "pdo", "ois", "dpf",
    "mpa", "cerc", "piu", "pmu", "esf", "td", "ir", "pp", "ppsd", "m&e", "gbv", "sea", "sh", "ipf", "fcv", "cpf",
    "rra", "aar", "isr", "icr", "ppa", "ida", "ibrd"])
_SMALL_WORDS = frozenset(["and", "or", "of", "the", "for", "in", "to", "a", "an", "on", "at", "by", "with"])


def title_key(value: object) -> str:
    """Reader casing for lower-case document keys ("pad - project description"); mirrors titleKey in JS."""
    text = _text(value).replace("_", " ").strip()
    if not text or re.search(r"[A-Z]", text):
        return text
    words = iter(range(10_000))

    def fix(match: re.Match) -> str:
        word = match.group(0)
        first = next(words) == 0
        if word == "pforr":
            return "PforR"
        if word in _DOC_ACRONYMS:
            return word.upper()
        if not first and word in _SMALL_WORDS:
            return word
        return word[:1].upper() + word[1:]

    return re.sub(r"[a-z0-9&]+", fix, text)


def _without_removed_sections(text: str) -> str:
    """Drop reader sentences that point at sections the detailed note no longer has ("points to check
    below"). Display only: the stored reader is unchanged, so saved runs still match their rebuild."""
    text = re.sub(r"\s*Smaller points to check follow these priorities\.", "", text)
    text = re.sub(r";\s*review the assessment findings and points to\s+check below\.", ".", text)
    return re.sub(r"\s*Review the assessment findings and points to\s+check below\.", "", text).strip()


def climate_where(entry: dict, priority: dict, can_render: bool) -> str:
    """"Where in the PAD": the readout location, else the drafting target section in reader casing."""
    where = _text((entry or {}).get("where"))
    if where:
        return where
    block = _mapping(priority.get("current_document_drafting")) if can_render else {}
    return title_key(block.get("target_section")) or title_key(block.get("target_document"))


def _programme_context_basis(ctx: object) -> str:
    ctx = _mapping(ctx)
    cpf_basis = _text(ctx.get("cpf_basis"))
    freshness = _text(ctx.get("freshness_note"))
    if not cpf_basis and not freshness:
        return ""
    parts = [f"Country strategy basis: {cpf_basis.rstrip('.')}."] if cpf_basis else []
    if freshness:
        parts.append(freshness.rstrip(".") + ".")
    parts.append("Uploaded documents take precedence over automatically retrieved country programme context.")
    return " ".join(parts)


def _programme_context_link_items(ctx: object) -> list[dict[str, str]]:
    from country_programme_context import (
        normalize_programme_source_title,
        programme_source_kind_label,
    )

    ctx = _mapping(ctx)
    raw = ctx.get("sources")
    if not isinstance(raw, list):
        return []
    seen: set[str] = set()
    items: list[dict[str, str]] = []
    for src in raw:
        if not isinstance(src, dict):
            continue
        url = safe_public_url(src.get("url"))
        if not url or url in seen:
            continue
        seen.add(url)
        title = normalize_programme_source_title(_text(src.get("title")), url)
        kind = programme_source_kind_label(_text(src.get("kind")))
        pid = _text(src.get("project_id"))
        dt = _text(src.get("date"))
        tag = "Peer FCV lesson (illustrative only)" if src.get("is_peer") else " · ".join(
            p for p in (kind, pid, dt) if p
        )
        items.append({"title": title, "url": url, "use": tag})
    return items


def climate_basis_text(model: dict, meta: dict, dd: dict, fallback_note: str = "") -> str:
    """Grey basis line closing the climate main body (the contact line is added by Report.closing)."""
    files = (meta or {}).get("project_file_names")
    if isinstance(files, dict):
        files = files.get("project") or files.get("files") or []
    if isinstance(files, str):
        files = [files]
    names = [_text(name) for name in (files or []) if _text(name)]
    prog_basis = _programme_context_basis((meta or {}).get("country_programme_context"))
    withheld = []
    if model.get("analysis_status") == "partial" and _text(model.get("analysis_message")):
        withheld.append("Withheld findings: " + _text(model.get("analysis_message")))
    if model.get("recommendation_status") in ("partial", "incomplete"):
        withheld.append("Withheld actions: " + (_text(model.get("recommendation_message")) or (
            "Some proposed actions were withheld because their evidence could not be validated; "
            "the number is not recorded for this run.")))
    trail = _mapping(model.get("evidence_trail"))
    limits = trail.get("limitations")
    limits = [_text(x) for x in limits] if isinstance(limits, (list, tuple)) else [_field_text(limits)]
    dd_note = _text(dd.get("dd_checklist_note")) if not dd.get("dd_checklist") else ""
    parts = ([f"Documents reviewed: {', '.join(names)}."] if names else []) + (
        [prog_basis] if prog_basis else []
    ) + [fallback_note] + withheld + [
        x for x in limits if x and not _TELEMETRY.search(x)] + [dd_note, BASIS_JUDGMENT, BASIS_ABSENCE]
    return " ".join(part for part in parts if part)


def where_label(operation_context: object) -> str:
    """Column label for a priority's location, named for the document under review (OPCS review,
    2026-12-08): a new-model Project Paper, a PforR Program Paper, a DPF Program Document or a
    Restructuring Paper is not a PAD. Concept notes and PADs keep "Where in the PAD"."""
    ctx = _mapping(operation_context)
    doc = _text(ctx.get("document_type")).casefold()
    inst = _text(ctx.get("instrument_type")).casefold()
    if "program paper" in doc:
        return "Where in the Program Paper"
    if "program document" in doc or inst in {"dpf", "dpo"}:
        return "Where in the Program Document"
    if "restructuring" in doc:
        return "Where in the Restructuring Paper"
    if "project paper" in doc or "additional financing" in doc or doc in {"af", "af paper"}:
        return "Where in the Project Paper"
    return "Where in the PAD"


def write_reader_docx(
    model: dict[str, object],
    path: str | Path,
    *,
    snapshot_sha256: str | None = None,
    report_meta: dict[str, object] | None = None,
    dd: dict[str, object] | None = None,
    focus_questions: Any = None,
) -> Path:
    """Write the canonical reader as the Climate-FCV detailed note (readout restructure, 2026-12-04).

    Main body: banner, caution box, 01 Overall Assessment, 02 Assessment Findings, 03 Climate and FCV
    Sensitivity and Responsiveness, 04 Ranked Operational Priorities with the before-review close, then
    the basis line. Annex A is the checklist, B the watch list and C the guidance and sources.

    ``dd`` carries the review-stage notice, checklist, watch list and ``climate_readout`` fields, which
    travel alongside the reader (the reader must match its canonical rebuild exactly). ``snapshot_sha256``
    is accepted for compatibility but no longer printed (run telemetry)."""
    import review_stage as review_stage_mod

    output = path if hasattr(path, "write") else Path(path)
    defaults: dict[str, object] = {
        "title": "FCV Recommendations Note",
        "project_line": "",
        "running_label": "",
        "classification": "",
        "generator": "",
        "disclaimer": "",
    }
    meta = {**defaults, **(report_meta or {})}
    for key, fallback in defaults.items():
        if meta.get(key) is None:
            meta[key] = fallback
    dd = dd if isinstance(dd, dict) else {}
    priorities = _records(model.get("priorities"))
    readout = review_stage_mod.normalize_climate_readout(
        dd.get("climate_readout"), [_rank(p.get("rank")) for p in priorities])
    by_rank = {entry["rank"]: entry for entry in readout.get("priorities", [])}
    cards = _rating_cards(model)
    operation_context = _mapping(model.get("operation_context"))
    drafting_route = _drafting_route_gate(operation_context)

    report = Report("climate", meta)
    report.banner()
    report.be_aware(BE_AWARE)
    _docx_status_notices(report, model)
    if _text(dd.get("review_stage_notice")):
        report.small(_text(dd.get("review_stage_notice")))

    # Reviewer notes are lifted out of the body (defect 1) and listed after the basis line.
    verify_notes: list[str] = []
    # Do-no-harm notes computed alongside the reader (never written into it); listed with the rest.
    for note in dd.get("protection_notes") or [] if isinstance(dd.get("protection_notes"), list) else []:
        if isinstance(note, str) and note.strip() and note.strip() not in verify_notes:
            verify_notes.append(note.strip())

    def lift(value: object) -> str:
        clean, notes = split_verify_notes(_text(value))
        verify_notes.extend(note for note in notes if note not in verify_notes)
        return clean

    def para(value: object) -> None:
        text = lift(value)
        if text:
            report.body(text, bold_lead=bool(take_sentences(text, 1)[1]))

    if priorities:
        implementation = _text(meta.get("review_mode")).casefold() == "implementation"
        report.body(priority_advisory_text("climate", implementation=implementation),
                    size=9.5, color="5F6B7A", bold_lead=False)

    # 01 Overall Assessment: the generated overview's first paragraph, then Operational context.
    overview = model.get("summary_overview")
    overview = [overview] if isinstance(overview, str) else list(overview or [])
    overview = [_text(paragraph) for paragraph in overview if _text(paragraph)]
    fallback_note = ""
    opening: list[str] = []
    context: list[str] = []
    if model.get("summary_overview_status") == "generated" and overview:
        opening, context = overview[:1], overview[1:3]
    elif model.get("reader_contract") == "final-reader-v1":
        fallback_note = FALLBACK_BASIS_NOTE if overview else ""
    else:
        legacy = [part.strip() for part in re.split(r"\n\s*\n+", _text(model.get("executive_readout"))) if part.strip()]
        opening, context = legacy[:1], legacy[1:2]
    report.h1("Overall Assessment")
    lifted_opening = [p for p in (lift(item) for item in opening) if p]
    readout_summary = [_text(p) for p in (readout.get("summary") or []) if _text(p)]
    snapshot_paras = [p for p in (lift(item) for item in readout_summary) if p] if readout_summary else lifted_opening
    if snapshot_paras:
        report.snapshot_box(snapshot_paras)
    if context:
        report.h2_caps("Operational context")
        for paragraph in context:
            para(paragraph)
    strengths = [_text(p) for p in (model.get("executive_strengths") or []) if _text(p)] or [
        _text(item.get("description")) for item in _records(model.get("existing_responses"))
        if _text(item.get("description"))][:4]
    if strengths:
        report.h2_caps("Strengths")
        for paragraph in strengths:
            para(paragraph)
    gap_texts = [_text(item.get("text")) for item in _records(model.get("summary_gaps")) if _text(item.get("text"))]
    gaps = [_text(p) for p in (model.get("executive_gaps") or []) if _text(p)] or gap_texts[:5]
    if gaps:
        report.h2_caps("Potential gaps")
        for paragraph in gaps:
            para(paragraph)

    # 02 Assessment Findings: the core questions word for word, each closing with its related priorities.
    themes = _records(model.get("assessment_themes"))
    if themes or gap_texts:
        report.h1("Assessment Findings")
    for theme in themes:
        question, paragraphs, ranks = _theme_readout(theme)
        if question:
            report.h2_question(question)
        for paragraph in paragraphs:
            para(paragraph)
        if ranks:
            report.related_line("Related priorities:", [(str(rank), f"priority_{rank}") for rank in ranks])
    if gap_texts and not themes:
        for text in gap_texts:
            para(text)

    # 03 Climate and FCV Sensitivity and Responsiveness.
    report.h1("Climate and FCV Sensitivity and Responsiveness")
    sensitivity = _mapping(model.get("climate_sensitivity_rating"))
    for index, card in enumerate(cards):
        meaning = []
        if card["key"] == "sensitivity" and _text(sensitivity.get("description")):
            meaning.append(lift(sensitivity.get("description")))
        rationale = [lift(card.get("rationale"))] if _text(card.get("rationale")) else []
        report.rating_segment(
            card["title"], "", meaning=meaning, why=rationale, question=card["question"],
            first=index == 0,
            intro=RESPONSIVENESS_INTRO if card["key"] == "responsiveness" else "",
        )

    # 04 Ranked Operational Priorities: lead, summary table, cards, then the before-review close.
    report.h1("Ranked Operational Priorities")
    if operation_context and not drafting_route["confirmed"]:
        report.caution(
            "Suggested wording is withheld until the route is confirmed",
            [("Suggested document wording is not shown because the document type "
              "or financing route could not be confirmed reliably.")],
        )
    if priorities:
        statement = _without_removed_sections(lift(_mapping(model.get("priority_summary")).get("statement")))
        if statement:
            report.body(statement, bold_lead=False)
        rows = []
        for priority in priorities:
            rank = _rank(priority.get("rank"))
            entry = by_rank.get(rank, {})
            can_render = _drafting_route_gate(operation_context, priority)["can_render"]
            rows.append([
                str(rank),
                (entry.get("title") or _text(priority.get("title")), f"priority_{rank}"),
                climate_where(entry, priority, can_render),
                _text(priority.get("confidence")),
            ])
        report.data_table(
            ["#", "Operational priority", where_label(operation_context), "Confidence"],
            [0.35, 3.6, 1.9, CONTENT_W - 5.85],
            rows,
            center=(0, 3),
            pill_cols=(3,),
            link_col=1,
        )
        for priority in priorities:
            rank = _rank(priority.get("rank"))
            entry = by_rank.get(rank, {})
            can_render = _drafting_route_gate(operation_context, priority)["can_render"]
            header_meta = [(where_label(operation_context), climate_where(entry, priority, can_render)),
                           ("Confidence", _text(priority.get("confidence")))]
            report.priority_header(
                rank,
                entry.get("title") or _text(priority.get("title")),
                [(label, value) for label, value in header_meta if value],
                anchor=f"priority_{rank}",
            )
            for label, paragraphs in _priority_sections(priority):
                if paragraphs:
                    report.label(label)
                    for paragraph in paragraphs:
                        para(paragraph)
            for label, block, allowed in (
                ("Suggested Text", priority.get("current_document_drafting"), can_render),
                ("Suggested Text for an operational instrument", priority.get("operational_instrument_drafting"),
                 drafting_route["confirmed"]),
            ):
                block = _mapping(block) if allowed else {}
                text = lift(block.get("text"))
                if text:
                    target = ", ".join(title_key(block.get(key)) for key in ("target_document", "target_section")
                                       if _text(block.get(key)))
                    report.drafting_box(text, target, label=label, note="")
            # One implementation note: practical points, any optional follow-up and the suggested lead.
            detail_paragraphs, followup, _notes = _priority_detail_content(priority)
            lead = _text(priority.get("responsible_function")).rstrip(".")
            note = " ".join(part for part in [*(lift(x) for x in detail_paragraphs), lift(followup),
                                              f"Suggested lead: {lead}." if lead else ""] if part)
            if note:
                report.grey_box("Implementation note", [note])
        close = readout.get("review_close") or []
        if close:
            label = _text(dd.get("next_review_label")) or "next review"
            report.h2_caps(f"Before the {label}")
            for paragraph in close:
                para(paragraph)
    else:
        report.body(_without_removed_sections(_no_priority_message(model)) or NO_RECOMMENDATION_MESSAGE.split(". ")[0] + ".")

    # Basis line, then any statements flagged for a human check.
    report.closing(climate_basis_text(model, meta, dd, fallback_note))
    if verify_notes:
        report.label("Points to verify before sharing")
        for note in verify_notes:
            body = note[len("[Verify before sharing:"):] if note.startswith("[Verify before sharing:") else note
            cleaned = clean_verify_note(body.rstrip("]").strip())
            if cleaned:
                report.bullet(cleaned)

    # Annex A: Due-Diligence Checklist.
    dd_rows = review_stage_mod.normalize_dd_checklist(dd.get("dd_checklist"))
    if dd_rows:
        column_label = _text(dd.get("dd_checklist_column"))
        report.doc.add_page_break()
        report.h1("Annex A. Due-Diligence Checklist" + (f" ({column_label})" if column_label else ""), numbered=False)
        report.info_box(review_stage_mod.checklist_word_intro(dd), size=9.5, keep=True)
        report.data_table(
            ["#", "Question", "Indicative read and notes"],
            [0.35, 2.45, CONTENT_W - 2.8],
            review_stage_mod.checklist_word_rows(dd_rows),
            keep_together=False,
        )
    # Annex B: Watch List for Supervision.
    watch_items = review_stage_mod.normalize_watch_list(dd.get("watch_list"))
    if watch_items:
        report.h1("Annex B. Watch List for Supervision", numbered=False)
        for item in watch_items:
            report.body(f"{item['label']}. {item['text']}")
    # Annex C: Guidance and sources. Mirrors the browser: a run item with a pinned title replaces the pinned
    # wording, then the run's other public WBG items follow (at most four run items).
    server = [{"title": _text(item.get("title")), "url": _text(item.get("url")),
               "use": _text(item.get("practical_value"))}
              for item in _records(model.get("guidance_items"))
              if _text(item.get("title")) and _is_public_world_bank_url(item.get("url"))][:4]
    pinned_keys = {_normalized_source_title(item["title"]) for item in PINNED_CLIMATE_GUIDANCE}
    guides = [next((g for g in server if _normalized_source_title(g["title"]) == _normalized_source_title(c["title"])),
                   dict(c)) for c in PINNED_CLIMATE_GUIDANCE]
    guides += [g for g in server if _normalized_source_title(g["title"]) not in pinned_keys]
    report.h1("Annex C. Guidance and sources", numbered=False)
    report.link_items(guides)
    prog_ctx = _mapping(meta.get("country_programme_context"))
    prog_items = _programme_context_link_items(prog_ctx)
    if prog_items:
        report.h2_caps("World Bank country programme and portfolio context")
        report.link_items(prog_items)

    report.priority_points_annex(focus_questions, title="Annex D. Responses to Your Priority Points")

    report.save(output)
    return output


_summary_overview_paragraphs = validate_summary_overview


def _summary_known_evidence_ids(assessment: dict[str, object]) -> set[str]:
    """Collect only authoritative assessment-register IDs for fallback."""
    known: set[str] = set()

    def add_records(records: object, identifier_key: str) -> None:
        for record in _records(records):
            identifier = _text(record.get(identifier_key))
            if identifier:
                known.add(identifier)

    add_records(assessment.get("facts"), "claim_id")
    add_records(assessment.get("derived_assertions"), "assertion_id")
    analysis = _mapping(assessment.get("analysis"))
    register_names = (
        ("existing_responses", "response_id"),
        ("pathways", "pathway_id"),
        ("residual_gaps", "gap_id"),
    )
    for register_name, identifier_key in register_names:
        add_records(analysis.get(register_name), identifier_key)
        add_records(assessment.get(register_name), identifier_key)
    add_records(assessment.get("responses"), "response_id")
    add_records(assessment.get("gaps"), "gap_id")
    add_records(assessment.get("context_evidence"), "evidence_id")
    return known


def _summary_sentences(value: object) -> list[str]:
    text = _scrub_placeholder_text(_text(value))
    if not text:
        return []
    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text))
        if sentence.strip() and sentence.strip()[-1:] in ".?!"
    ]


def _legacy_summary_overview(
    overview_summary: object,
    judgments: list[dict[str, Any]],
    validation_reason_codes: object = (),
    canonical_text: object = (),
    known_evidence_ids: set[str] | None = None,
) -> list[str]:
    """Build a bounded legacy display from overview plus valid rating rationales."""
    sentences = _summary_sentences(overview_summary)
    valid_dimensions = {key for key, _, _ in DIMENSIONS}
    known_evidence_ids = set(known_evidence_ids or ())
    reason_codes = {
        _text(item) for item in validation_reason_codes
        if _text(item)
    } if isinstance(validation_reason_codes, (list, tuple, set)) else set()
    for judgment in judgments:
        dimension = _text(judgment.get("dimension"))
        value = _text(judgment.get("value"))
        rationale = _text(judgment.get("rationale"))
        evidence_ids = judgment.get("evidence_ids")
        dimension_issue = any(
            code.startswith(f"{dimension.upper()}_")
            or code.startswith("JUDGMENT_")
            for code in reason_codes
        )
        if (
            dimension in valid_dimensions
            and value in _READER_ALLOWED.get(dimension, set())
            and rationale
            and rationale[-1:] in ".?!"
            and validate_summary_fragment(rationale, canonical_text=canonical_text)
            and isinstance(evidence_ids, (list, tuple))
            and any(_text(item) in known_evidence_ids for item in evidence_ids)
            and not dimension_issue
        ):
            sentences.extend(_summary_sentences(rationale))
    bounded: list[str] = []
    word_count = 0
    for sentence in sentences:
        sentence_words = len(sentence.split())
        if not sentence_words or word_count + sentence_words > 220:
            break
        bounded.append(sentence)
        word_count += sentence_words
    if len(bounded) < 2:
        return bounded
    split_at = max(1, min(len(bounded) - 1, len(bounded) // 2))
    return [" ".join(bounded[:split_at]), " ".join(bounded[split_at:])]
