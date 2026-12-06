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

_ORG_PREFIXES = (
    "world bank group", "world bank", "wbg", "information", "document", "security",
    "groupe de la banque mondiale", "banque mondiale", "informations", "donnees", "données",
    "diffusion",
)
_PURE_LEVEL = {
    "strictly confidential": "strictly_confidential",
    "strictement confidentiel": "strictly_confidential",
    "confidential": "confidential",
    "confidentiel": "confidential",
    "official use only": "official_use",
    "ouo": "official_use",
    "usage officiel uniquement": "official_use",
    "usage officiel": "official_use",
    "diffusion officielle": "official_use",
    "public": "public",
    "diffusion publique autorisee": "public",
    "diffusion publique autorisée": "public",
}
# An all-caps marking inside a header or footer line (case sensitive).
_EMBEDDED_RE = re.compile(
    r"(?<![A-Za-z])("
    r"STRICTLY CONFIDENTIAL|STRICTEMENT CONFIDENTIEL|"
    r"CONFIDENTIAL|CONFIDENTIEL|"
    r"OFFICIAL USE ONLY|USAGE OFFICIEL UNIQUEMENT|USAGE OFFICIEL"
    r")(?![A-Za-z])"
)
_EMBEDDED_LEVEL = {
    "STRICTLY CONFIDENTIAL": "strictly_confidential",
    "STRICTEMENT CONFIDENTIEL": "strictly_confidential",
    "CONFIDENTIAL": "confidential",
    "CONFIDENTIEL": "confidential",
    "OFFICIAL USE ONLY": "official_use",
    "USAGE OFFICIEL UNIQUEMENT": "official_use",
    "USAGE OFFICIEL": "official_use",
}
_CONFIDENTIAL_HEADING_WORDS = frozenset({
    "INFORMATION", "DATA", "RECORDS", "MATERIALS", "SOURCES",
    "GRIEVANCE", "REPORTING", "CONSULTATIONS", "DISCLOSURE",
    "INFORMATIONS", "DONNÉES", "DONNEES", "DOCUMENTS",
    "PLAINTES", "DIVULGATION",
})
_DISCLOSURE_RE = re.compile(r"public disclosure (?:authorized|copy)|diffusion publique autoris[eé]e")
_STRIP_CHARS = " \t\r\n*_#|[](){}<>\"'.,;:-" + chr(0x2013) + chr(0x2014) + chr(0x2022)
_PREFIX_SEPS = (" ", ":", "-", chr(0x2013), chr(0x2014))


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


def _match_pure_marking(norm: str) -> tuple[str, bool]:
    """Match a normalised line against pure marking forms without backtracking.

    Returns (level, has_org_or_classification_prefix).
    """
    rest = norm
    has_prefix = False
    while rest:
        matched_prefix = False
        for prefix in _ORG_PREFIXES:
            if rest.startswith(prefix):
                tail = rest[len(prefix):]
                if tail and tail[0] in _PREFIX_SEPS:
                    rest = tail.lstrip(" :-\u2013\u2014")
                    has_prefix = True
                    matched_prefix = True
                    break
        if not matched_prefix:
            break
    if rest.startswith("classification"):
        tail = rest[len("classification"):]
        if tail and tail[0] in _PREFIX_SEPS:
            rest = tail.lstrip(" :-\u2013\u2014")
            has_prefix = True
    if rest.startswith("for "):
        rest = rest[len("for "):].lstrip()
    for suffix in (" (ouo)", " (fouo)", " (ouo", " (fouo"):
        if rest.endswith(suffix):
            rest = rest[:-len(suffix)].rstrip()
            break
    level = _PURE_LEVEL.get(rest, UNKNOWN)
    return (level, has_prefix) if level != UNKNOWN else (UNKNOWN, False)


def _followed_by_heading_word(text: str, pos: int) -> bool:
    """True when text[pos:] begins with whitespace followed by a policy-heading word."""
    tail = text[pos:]
    if not tail or not tail[0].isspace():
        return False
    rest = tail.lstrip()
    letters: list[str] = []
    for ch in rest:
        if ch.isalpha():
            letters.append(ch)
        else:
            break
    return "".join(letters) in _CONFIDENTIAL_HEADING_WORDS


def _line_marking(line: str) -> tuple[str, str, bool]:
    """(level, kind, has_prefix) for one line; kind is 'pure' or 'embedded'."""
    stripped = line.strip()
    if not stripped or len(stripped) > _MAX_MARKING_LINE:
        return UNKNOWN, "", False
    pure_level, has_prefix = _match_pure_marking(_normalise(stripped))
    if pure_level != UNKNOWN:
        return pure_level, "pure", has_prefix
    if _DISCLOSURE_RE.search(stripped.lower()) and len(stripped) <= 60:
        return "public", "pure", True
    best = UNKNOWN
    for match in _EMBEDDED_RE.finditer(stripped):
        phrase = match.group(1)
        if phrase in {"CONFIDENTIAL", "CONFIDENTIEL"} and _followed_by_heading_word(stripped, match.end()):
            continue  # an all-caps heading such as CONFIDENTIAL INFORMATION
        best = highest([best, _EMBEDDED_LEVEL[phrase]])
    return (best, "embedded", False) if best != UNKNOWN else (UNKNOWN, "", False)


def detect_classification(text: str, *, header_footer_text: str = "") -> dict:
    """Highest marking found in body or header/footer text: {"level": ..., "evidence": label}."""
    found = UNKNOWN
    evidence = ""
    seen = 0
    for raw in str(text or "").splitlines():
        if not raw.strip():
            continue
        seen += 1
        level, kind, has_prefix = _line_marking(raw)
        if level == UNKNOWN:
            continue
        # Bare "Public" deep in document body (e.g. a table cell) is not a cover/classification marking.
        if level == "public" and kind == "pure" and not has_prefix and seen > _COVER_LINES:
            continue
        if found == UNKNOWN or _RANK[level] > _RANK[found]:
            found = level
            if kind == "embedded":
                evidence = "header or footer text"
            elif seen <= _COVER_LINES:
                evidence = "cover line"
            else:
                evidence = "marking line"
    for raw in str(header_footer_text or "").splitlines():
        if not raw.strip():
            continue
        level, _kind, _has_prefix = _line_marking(raw)
        if level == UNKNOWN:
            continue
        if found == UNKNOWN or _RANK[level] > _RANK[found]:
            found = level
            evidence = "header or footer text"
    return {"level": found, "evidence": evidence}
