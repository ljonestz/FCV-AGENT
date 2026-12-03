"""Document classification markings: detection, ordering and labels.

Detection reads only the marking lines a document carries (cover lines,
running headers and footers). It never returns document text: evidence is a
short fixed label. All scans are linear and use anchored, non-nested patterns.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

UNKNOWN = "unknown"
LEVELS: tuple[str, ...] = (
    "public", "official_use", "confidential", "strictly_confidential",
)
_RANK = {level: index for index, level in enumerate(LEVELS)}
_LABELS = {
    "public": "Public",
    "official_use": "Official Use Only",
    "confidential": "Confidential",
    "strictly_confidential": "Strictly Confidential",
}
LABELS: tuple[str, ...] = tuple(_LABELS.values())

_COVER_LINES = 15  # non-empty lines that count as the cover page
_MAX_MARKING_LINE = 140

# A line made only of a marking, with optional bank or classification prefixes.
_PURE_RE = re.compile(
    r"^(?:(?:world bank group|world bank|wbg|information|document|security)\s+)*"
    r"(?:classification\s*[:\-]?\s*)?"
    r"(?:for\s+)?"
    r"(strictly confidential|confidential|official use only|ouo|public)$"
)
_PURE_LEVEL = {
    "strictly confidential": "strictly_confidential",
    "confidential": "confidential",
    "official use only": "official_use",
    "ouo": "official_use",
    "public": "public",
}
# An all-caps marking inside a header or footer line (case sensitive).
_EMBEDDED_RE = re.compile(
    r"(?<![A-Za-z])(STRICTLY CONFIDENTIAL|CONFIDENTIAL|OFFICIAL USE ONLY)(?![A-Za-z])"
)
_EMBEDDED_LEVEL = {
    "STRICTLY CONFIDENTIAL": "strictly_confidential",
    "CONFIDENTIAL": "confidential",
    "OFFICIAL USE ONLY": "official_use",
}
_NEXT_CAPS_WORD_RE = re.compile(r"\s+[A-Z]{4,}(?![a-z])")
_DISCLOSURE_RE = re.compile(r"public disclosure (?:authorized|copy)")
_STRIP_CHARS = " \t\r\n*_#|[](){}<>\"'.,;:-" + chr(0x2013) + chr(0x2014) + chr(0x2022)


def allowed_levels(allow_internal: bool) -> frozenset[str]:
    """Levels that can be uploaded without a confirm step."""
    if allow_internal:
        return frozenset({"public", "official_use", "confidential", UNKNOWN})
    return frozenset({"public", UNKNOWN})


def highest(levels: Iterable[str]) -> str:
    """The highest marking in the list; unknown when none is recognised."""
    best = UNKNOWN
    for level in levels or ():
        if level in _RANK and (best == UNKNOWN or _RANK[level] > _RANK[best]):
            best = level
    return best


def label_for(level: str) -> str:
    """Display label for a level; empty for unknown."""
    return _LABELS.get(level, "")


def _normalise(line: str) -> str:
    return " ".join(line.strip(_STRIP_CHARS).lower().split())


def _line_marking(line: str) -> tuple[str, str]:
    """(level, kind) for one line; kind is 'pure' or 'embedded'."""
    stripped = line.strip()
    if not stripped or len(stripped) > _MAX_MARKING_LINE:
        return UNKNOWN, ""
    pure = _PURE_RE.match(_normalise(stripped))
    if pure:
        return _PURE_LEVEL[pure.group(1)], "pure"
    if _DISCLOSURE_RE.search(stripped.lower()) and len(stripped) <= 60:
        return "public", "pure"
    best = UNKNOWN
    for match in _EMBEDDED_RE.finditer(stripped):
        phrase = match.group(1)
        if phrase == "CONFIDENTIAL" and _NEXT_CAPS_WORD_RE.match(stripped, match.end()):
            continue  # an all-caps heading such as CONFIDENTIAL INFORMATION
        best = highest([best, _EMBEDDED_LEVEL[phrase]])
    return (best, "embedded") if best != UNKNOWN else (UNKNOWN, "")


def detect_classification(text: str) -> dict:
    """Highest marking found in the text: {"level": ..., "evidence": label}."""
    found = UNKNOWN
    evidence = ""
    seen = 0
    for raw in str(text or "").splitlines():
        if not raw.strip():
            continue
        seen += 1
        level, kind = _line_marking(raw)
        if level == UNKNOWN:
            continue
        if found == UNKNOWN or _RANK[level] > _RANK[found]:
            found = level
            if kind == "embedded":
                evidence = "header or footer text"
            elif seen <= _COVER_LINES:
                evidence = "cover line"
            else:
                evidence = "marking line"
    return {"level": found, "evidence": evidence}
