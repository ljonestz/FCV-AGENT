"""Validation of user feedback payloads (problem reports and usefulness ratings)."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

RATING_LABELS: dict[int, str] = {
    1: "Not useful",
    2: "Slightly",
    3: "Moderately",
    4: "Very",
    5: "Extremely",
}
PROBLEM_TYPES: tuple[str, ...] = (
    "Error or crash",
    "Output looks wrong",
    "Slow or stuck",
    "Download / export",
    "Other",
)
KINDS = ("problem", "rating")
SOURCES = ("button", "results_strip")
PAGES = ("home", "output")
RUN_CONTEXT_KEYS = ("mode", "stage", "doc_type", "instrument", "run_id", "model_fallback")
TEXT_LIMIT = 2000
CONTEXT_VALUE_LIMIT = 120


# C0 control characters other than tab, newline and carriage return. They have
# no place in feedback text and break spreadsheet exports.
_CONTROL_CHARS = re.compile("[" + "".join(map(chr, [*range(0x09), 0x0B, 0x0C, *range(0x0E, 0x20), 0x7F])) + "]")


# Every message FeedbackError can carry. Routes return only these constants.
PUBLIC_ERRORS = (
    "A problem report cannot include a rating",
    "A rating cannot include problem details",
    "Describe the problem or choose a problem type",
    "Invalid feedback payload",
    "Rating must be a whole number from 1 to 5",
    "Unknown feedback kind",
    "Unknown feedback source",
    "Unknown page",
    "Unknown problem type",
    "description must be text",
    "problem_types must be a list",
    "suggestion must be text",
)


class FeedbackError(ValueError):
    """The payload is not an acceptable feedback submission."""


def _text(value: object, field: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise FeedbackError(f"{field} must be text")
    return _CONTROL_CHARS.sub("", value).strip()[:TEXT_LIMIT]


def _run_context(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {
        key: value[key][:CONTEXT_VALUE_LIMIT]
        for key in RUN_CONTEXT_KEYS
        if isinstance(value.get(key), str)
    }


def build_record(
    payload: object,
    *,
    user: str | None,
    build: str,
    now: datetime | None = None,
) -> dict:
    """Validate a request payload and return the record to store."""
    if not isinstance(payload, dict):
        raise FeedbackError("Invalid feedback payload")
    kind = payload.get("kind")
    if kind not in KINDS:
        raise FeedbackError("Unknown feedback kind")
    source = payload.get("source")
    if source not in SOURCES:
        raise FeedbackError("Unknown feedback source")
    page = payload.get("page")
    if page not in PAGES:
        raise FeedbackError("Unknown page")

    description = _text(payload.get("description"), "description")
    suggestion = _text(payload.get("suggestion"), "suggestion")
    raw_types = payload.get("problem_types")
    if raw_types is None:
        raw_types = []
    if not isinstance(raw_types, list) or not all(isinstance(t, str) for t in raw_types):
        raise FeedbackError("problem_types must be a list")
    if any(t not in PROBLEM_TYPES for t in raw_types):
        raise FeedbackError("Unknown problem type")
    problem_types = list(dict.fromkeys(raw_types))

    rating = payload.get("rating")
    rating_label = None
    if kind == "rating":
        if isinstance(rating, bool) or not isinstance(rating, int) or rating not in RATING_LABELS:
            raise FeedbackError("Rating must be a whole number from 1 to 5")
        if problem_types or description:
            raise FeedbackError("A rating cannot include problem details")
        rating_label = RATING_LABELS[rating]
    else:
        if rating is not None:
            raise FeedbackError("A problem report cannot include a rating")
        if not problem_types and not description:
            raise FeedbackError("Describe the problem or choose a problem type")

    contact = payload.get("contact") is True
    moment = now or datetime.now(timezone.utc)
    return {
        "id": str(uuid.uuid4()),
        "timestamp": moment.astimezone(timezone.utc).isoformat(),
        "build": build,
        "kind": kind,
        "source": source,
        "page": page,
        "rating": rating,
        "rating_label": rating_label,
        "problem_types": problem_types,
        "description": description,
        "suggestion": suggestion,
        "contact": contact,
        "user": user if contact and user else None,
        "run_context": _run_context(payload.get("run_context")),
    }
