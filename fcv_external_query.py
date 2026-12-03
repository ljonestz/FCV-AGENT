"""Public research brief, external query guard and query log.

Any web search query that leaves the Bank must carry no document content.
Queries are built from templates filled only with allowlisted public fields
(country, sector, hazards, year) and checked before they are sent. All scans
are linear; there are no regexes with nested quantifiers.
"""
from __future__ import annotations

import functools
import json
import logging
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone

SECTOR_ALLOWLIST: tuple[str, ...] = (
    "Agriculture", "Education", "Energy", "Environment and natural resources",
    "Finance", "Governance", "Health", "Social protection", "Transport",
    "Urban development", "Water", "Digital development",
    "Early warning and hydromet", "Jobs and economic development", "Gender",
    "Nutrition",
)
HAZARD_ALLOWLIST: tuple[str, ...] = (
    "flood", "drought", "heat", "cyclone", "storm", "sea-level rise", "wildfire",
    "landslide", "erosion", "water scarcity", "extreme heat", "coastal flooding",
    "desertification",
)
MAX_HAZARDS = 3
_COUNTRY_SEPARATORS = (" - ", ",", "/", "(", ")", ";", ":")
_MIN_PROTECTED_CHARS = 3
_CLASSIFICATION_PHRASES = (
    "official use only", "strictly confidential", "internal use only",
    "restricted distribution", "confidential", "ouo",
)
_CURRENCY_TOKENS = {
    "usd", "us$", "eur", "gbp", "sdr", "dollar", "dollars", "euro", "euros",
    "xaf", "xof", "fcfa", "cfa", "cdf", "etb", "ngn", "kes", "ugx", "tzs", "sdg",
    "ssp", "afn", "yer", "syp", "lbp", "iqd", "hnl", "htg", "mzn", "mga", "bif",
    "rwf", "sos", "lyd", "pkr", "bdt", "mmk",
}
_MAGNITUDE_WORDS = {"million", "billion", "thousand", "mn", "bn"}
_MAGNITUDE_SUFFIXES = ("m", "mn", "b", "bn", "k")
_NGRAM = 5


@dataclass(frozen=True)
class PublicResearchBrief:
    country: str
    region: str
    sector: str
    hazards: tuple[str, ...]
    year: int


@dataclass(frozen=True)
class QueryVerdict:
    allowed: bool
    reasons: tuple[str, ...]


def _words(text: str) -> list[str]:
    """Lowercase alphanumeric words (apostrophes dropped), one linear pass."""
    words: list[str] = []
    current: list[str] = []
    for ch in str(text or "").lower():
        if ch.isalnum():
            current.append(ch)
        elif ch == "'":
            continue
        elif current:
            words.append("".join(current))
            current = []
    if current:
        words.append("".join(current))
    return words


def _norm(text: str) -> str:
    return " ".join(str(text or "").casefold().replace(".", " ").split())


def _display_country(name: str) -> str:
    """Readable short name for a World Bank inverted official name."""
    key = _norm(name)
    if "," in key:
        head, tail = (part.strip() for part in key.split(",", 1))
        if head == "congo":
            if tail.startswith("dem"):
                return "Democratic Republic of the Congo"
            return "Republic of the Congo"
        return str(name).split(",", 1)[0].strip()
    return str(name).strip()


@functools.lru_cache(maxsize=1)
def _country_allowlist() -> dict[str, str]:
    """Normalised name or alias -> display name, loaded once."""
    names: list[str] = []
    aliases: dict[str, str] = {}
    try:
        from background_docs import FCS_COUNTRIES_CURRENT, FCS_COUNTRY_ALIASES

        names.extend(FCS_COUNTRIES_CURRENT)
        aliases.update(FCS_COUNTRY_ALIASES)
    except ImportError:
        pass
    try:
        from sector_lenses.climate_bank import load_climate_bank

        countries = load_climate_bank().release.get("countries", {})
        for entry in countries.values() if isinstance(countries, dict) else ():
            if not isinstance(entry, dict) or not entry.get("name"):
                continue
            names.append(str(entry["name"]))
            for alias in entry.get("aliases", []):
                if isinstance(alias, str):
                    aliases[alias] = str(entry["name"])
    except (ImportError, OSError, ValueError):
        pass
    table: dict[str, str] = {}
    for name in names:
        shown = _display_country(name)
        table[_norm(name)] = shown
        table[_norm(shown)] = shown
    for alias, canonical in aliases.items():
        table[_norm(alias)] = _display_country(canonical)
    return table


def _resolve_country(raw: str) -> str:
    """Exact allowlist match on the whole string, then on each segment."""
    text = str(raw or "").strip()
    if not text or len(text) > 200:
        return ""
    table = _country_allowlist()
    if _norm(text) in table:
        return table[_norm(text)]
    segments = [text]
    for sep in _COUNTRY_SEPARATORS:
        segments = [part for seg in segments for part in seg.split(sep)]
    for seg in segments:
        shown = table.get(_norm(seg))
        if shown:
            return shown
    return ""


def _match_allowlist(value: str, allowlist: tuple[str, ...]) -> str:
    folded = " ".join(str(value or "").casefold().split())
    for item in allowlist:
        if item.casefold() == folded:
            return item
    return ""


def build_public_brief(
    country: str, sector: str, *, hazards: Iterable[str] = (), year: int
) -> PublicResearchBrief:
    kept: list[str] = []
    for hazard in hazards or ():
        match = _match_allowlist(hazard, HAZARD_ALLOWLIST)
        if match and match not in kept:
            kept.append(match)
    # Neither the climate bank nor background_docs carries a region.
    return PublicResearchBrief(
        country=_resolve_country(country),
        region="",
        sector=_match_allowlist(sector, SECTOR_ALLOWLIST),
        hazards=tuple(kept[:MAX_HAZARDS]),
        year=int(year),
    )


def _join(*parts: object) -> str:
    return " ".join(" ".join(str(p) for p in parts if p).split())


def core_queries(brief: PublicResearchBrief) -> list[str]:
    if not brief.country:
        return []
    c, s, y = brief.country, brief.sector.lower(), brief.year
    return [
        _join(c, "conflict security situation", y),
        _join(c, "fragile state assessment ICG ACAPS"),
        _join(c, "humanitarian displacement situation", y),
        _join(c, s, "sector challenges fragile conflict affected"),
    ]


def resolve_allowlisted_countries(
    raw_countries: Iterable[str], *, max_countries: int = 3
) -> tuple[str, ...]:
    """Return deduplicated allowlisted canonical country names, capped at max_countries."""
    resolved: list[str] = []
    for raw in raw_countries or ():
        name = _resolve_country(str(raw or ""))
        if name and name not in resolved:
            resolved.append(name)
            if len(resolved) >= max(1, max_countries):
                break
    return tuple(resolved)


def climate_queries(brief: PublicResearchBrief) -> list[str]:
    if not brief.country:
        return []
    c, s, y = brief.country, brief.sector.lower(), brief.year
    return [
        _join(c, " ".join(brief.hazards), "climate risk hazards", y),
        _join(c, "climate change conflict security nexus"),
        _join(c, s, "sector climate vulnerability"),
    ]


def country_programme_queries(
    brief: PublicResearchBrief, *, include_cpf_query: bool = True
) -> list[tuple[str, str]]:
    """Build guarded public queries for CPF pillars/freshness and peer FCV lessons."""
    if not brief.country:
        return []
    c, s, y = brief.country, brief.sector.lower(), brief.year
    queries: list[tuple[str, str]] = []
    if include_cpf_query:
        queries.append((
            "cpf_summary",
            _join(c, "World Bank Country Partnership Framework FY pillars", y),
        ))
    queries.append((
        "peer_lesson",
        _join(
            "World Bank",
            s or "development",
            "project lessons learned fragile conflict affected ICR IEG",
        ),
    ))
    return queries


def _has_project_id(tokens: list[str]) -> bool:
    for i, tok in enumerate(tokens):
        if len(tok) == 7 and tok[0] == "p" and tok[1:].isdigit():
            return True
        if (
            tok == "p" and i + 1 < len(tokens)
            and len(tokens[i + 1]) == 6 and tokens[i + 1].isdigit()
        ):
            return True
    return False


def _digit_runs(query: str) -> list[str]:
    """Numbers not glued to a letter, joined across thousands separators."""
    runs: list[str] = []
    n, i = len(query), 0
    while i < n:
        if not query[i].isdigit() or (i and query[i - 1].isalpha()):
            i += 1
            continue
        j = i
        while j < n and query[j].isdigit():
            j += 1
        digits = query[i:j]
        while (
            j + 4 <= n and query[j] in " ,."
            and query[j + 1:j + 4].isdigit()
            and (j + 4 == n or not query[j + 4].isdigit())
        ):
            digits += query[j + 1:j + 4]
            j += 4
        runs.append(digits)
        i = j
    return runs


def _has_money(query: str, tokens: list[str]) -> bool:
    if not any(ch.isdigit() for ch in query):
        return False
    if any(sym in query for sym in ("$", "€", "£")):
        return True
    if any(t in _CURRENCY_TOKENS for t in tokens):
        return True
    for run in _digit_runs(query):
        if len(run) >= 4 and not (len(run) == 4 and 1900 <= int(run) <= 2100):
            return True
    for i, tok in enumerate(tokens):
        if tok.isdigit() and i + 1 < len(tokens) and tokens[i + 1] in _MAGNITUDE_WORDS:
            return True
        for suffix in _MAGNITUDE_SUFFIXES:
            if tok.endswith(suffix) and tok[: -len(suffix)].isdigit():
                return True
    return False


def document_grams(document_text: str) -> frozenset:
    """Word 5-grams of a document; compute once and reuse across queries."""
    doc = _words(document_text)
    return frozenset(
        tuple(doc[i:i + _NGRAM]) for i in range(len(doc) - _NGRAM + 1)
    )


def _has_overlap(tokens: list[str], grams: frozenset) -> bool:
    return bool(grams) and any(
        tuple(tokens[i:i + _NGRAM]) in grams
        for i in range(len(tokens) - _NGRAM + 1)
    )


def _contains_run(tokens: list[str], needle: list[str]) -> bool:
    k = len(needle)
    return any(tokens[i:i + k] == needle for i in range(len(tokens) - k + 1))


def check_external_query(
    query: str,
    *,
    document_text: str = "",
    protected_terms: Iterable[str] = (),
    doc_grams: frozenset | None = None,
) -> QueryVerdict:
    text = str(query or "")
    tokens = _words(text)
    reasons: list[str] = []
    if _has_project_id(tokens):
        reasons.append("project_id")
    if _has_money(text, tokens):
        reasons.append("money_amount")
    grams = doc_grams if doc_grams is not None else document_grams(document_text)
    if _has_overlap(tokens, grams):
        reasons.append("document_overlap")
    for term in protected_terms or ():
        needle = _words(term)
        if (
            len("".join(needle)) >= _MIN_PROTECTED_CHARS
            and _contains_run(tokens, needle)
        ):
            reasons.append("protected_term")
            break
    padded = f" {' '.join(tokens)} "
    if any(f" {phrase} " in padded for phrase in _CLASSIFICATION_PHRASES):
        reasons.append("classification_marking")
    return QueryVerdict(allowed=not reasons, reasons=tuple(reasons))


def _logger() -> logging.Logger:
    try:
        from flask import current_app

        return current_app.logger
    except (ImportError, RuntimeError):  # no Flask or no app context
        return logging.getLogger("fcv.external_query")


def log_external_query(
    query: str, verdict: QueryVerdict, *, provider: str, assessment_id: str
) -> None:
    """Write one JSON line. Blocked queries are redacted; no document text."""
    record: dict[str, object] = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "assessment_id": assessment_id,
        "provider": provider,
        "allowed": verdict.allowed,
        "reasons": list(verdict.reasons),
    }
    if verdict.allowed:
        record["query"] = query
    else:
        record["query"] = "[redacted]"
        record["query_chars"] = len(query)
    _logger().info("[ExternalQuery] %s", json.dumps(record, ensure_ascii=False))
