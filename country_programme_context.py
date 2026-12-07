"""Country programme & portfolio context retrieval (Phase 3, Posit Connect).

Flask-agnostic provider layer that supplements Stage 1 analysis with:
1. Latest World Bank CPF/CEN + PLR metadata from the public WDS API.
2. Recent same-country World Bank portfolio operations (PADs + ICR lessons).
3. Two guarded public mAI search queries (CPF pillars/freshness + peer FCV lessons).

Zero-leakage invariant: uploaded document text, project titles, P-numbers, and
filenames NEVER enter any WDS parameter or mAI search query. Queries are built
exclusively from allowlisted canonical country names, allowlisted sectors, and
fixed World Bank document types.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Protocol, runtime_checkable

import httpx

from fcv_external_query import (
    build_public_brief,
    check_external_query,
    country_programme_queries,
    document_grams,
    log_external_query,
    resolve_allowlisted_countries,
)
from live_source_policy import safe_public_url
from mai_search import SNIPPET_MAX_CHARS
from sector_lenses.climate_analysis import ContextEvidenceRef

WDS_API_URL = "https://search.worldbank.org/api/v2/wds"
WDS_FIELDS = "id,display_title,docty,docdt,url,projectid,projn,majtheme,sector,abstracts"
WDS_CPF_DOCTYPES = (
    "Country Partnership Framework^Country Engagement Note^Performance and Learning Review"
)
WDS_PORTFOLIO_DOCTYPES = "Implementation Completion and Results Report^Project Appraisal Document"
WDS_TIMEOUT = httpx.Timeout(15.0, connect=10.0)
CACHE_TTL_SECONDS = 24 * 3600
MAX_CACHE_ENTRIES = 128
MAX_PORTFOLIO_RECORDS = 4
MAX_MULTI_COUNTRY_RECORDS = 6
MAX_COUNTRIES = 3
CPF_STALE_YEARS = 5
CPF_DROP_YEARS = 8
CLIMATE_CONTEXT_MAX_CHARS = 2500

# Bounded FY parser: single optional space or hyphen/slash, no nested quantifiers (CodeQL-safe).
_FY_RANGE_RE = re.compile(
    r"\bFY\s?(\d{2,4})(?:\s?(?:[-–/]\s?|\s+)(?:FY\s?)?(\d{2,4}))?\b",
    re.IGNORECASE,
)

PROGRAMME_SOURCE_KIND_LABELS: dict[str, str] = {
    "cpf": "Country strategy",
    "cen": "Country Engagement Note",
    "cpf_summary": "Country strategy (web)",
    "plr": "Performance and Learning Review",
    "pad": "Project document",
    "icr": "Implementation Completion Report",
    "peer_lesson": "Peer lesson",
}

_HEX_TITLE_RE = re.compile(r"^[0-9A-Fa-f]{16,}$")
_GENERIC_TITLES = frozenset({
    "world bank document", "document", "pdf", "untitled", "overview", "home", "index",
})
# Search-hit titles that are storage identifiers, not names: "BOSIB 0d129d49 0953 ...",
# "P16892605ab7f206f0bb...", "BOSIB0298648c80740a0b...".
_ID_TITLE_RE = re.compile(r"^(?:BOSIB|P)?\s?[0-9A-Fa-f]{6,}(?:[\s-]+[0-9A-Fa-f]{3,})*$")
_TITLE_TAIL_RE = re.compile(
    r"\s+(?:Supporting Documents?|Table of Contents|Annex(?:es)?\b.*|Clean \d{6,}.*)$",
    re.IGNORECASE,
)
_ZERO_FILL_RE = re.compile(r"[A-Za-z]0{1,3}[A-Za-z]{2,}0")
# Titles that may serve as a country strategy basis (not news or speeches).
_STRATEGY_TITLE_RE = re.compile(
    r"country partnership framework|country engagement note|\bCPF\b|\bCEN\b|"
    r"performance and learning review|country strategy",
    re.IGNORECASE,
)


def is_presentable_source_title(title: object) -> bool:
    """False for titles that are storage IDs or generic labels after normalisation."""
    text = " ".join(str(title or "").split())
    if not text or text.casefold() in _GENERIC_TITLES:
        return False
    if text.startswith("World Bank source ("):
        return False
    # URL slugs and file names ("content", "download", "SoRP_ICD_03Mar26_EN_Clean"), all-lowercase
    # slugs, and zero-filled storage names ("Sri0Lanka000Co0fected0Areas0Project") are not titles.
    if " " not in text:
        return False
    letters = [ch for ch in text if ch.isalpha()]
    if letters and all(ch.islower() for ch in letters):
        return False
    if _ZERO_FILL_RE.search(text):
        return False
    return not _ID_TITLE_RE.fullmatch(text)


def is_strategy_title(title: object) -> bool:
    return bool(_STRATEGY_TITLE_RE.search(str(title or "")))


def programme_source_kind_label(kind: object) -> str:
    """Return a reader-friendly label for a programme-context source kind."""
    raw = str(kind or "").strip()
    if not raw:
        return ""
    return PROGRAMME_SOURCE_KIND_LABELS.get(raw.casefold(), raw.replace("_", " ").capitalize())


def normalize_programme_source_title(title: object, url: object = "") -> str:
    """Decode hex-encoded search titles and clean bare URLs / hostnames / generic labels."""
    text = " ".join(str(title or "").split())
    if text and len(text) % 2 == 0 and _HEX_TITLE_RE.fullmatch(text):
        try:
            decoded = bytes.fromhex(text).decode("utf-8", errors="strict")
            decoded_clean = " ".join(decoded.split())
            if decoded_clean and all(ch.isprintable() for ch in decoded_clean):
                text = decoded_clean
        except ValueError:
            pass
    url_str = str(url or "").strip()
    lower = text.casefold()
    is_url_or_host = bool(
        not text
        or lower in _GENERIC_TITLES
        or lower.startswith(("http://", "https://"))
        or (url_str and lower == url_str.casefold())
        or (" " not in text and "." in text and not any(c in text for c in "()[]"))
    )
    if is_url_or_host and url_str:
        from urllib.parse import unquote, urlparse

        parsed = urlparse(url_str)
        seg = unquote((parsed.path or "").rstrip("/").rsplit("/", 1)[-1])
        seg = re.sub(r"\.(pdf|docx?|html?)$", "", seg, flags=re.IGNORECASE)
        seg = re.sub(r"[-_]+", " ", seg).strip()
        if seg and not seg.isdigit() and len(seg) >= 4:
            return _tidy_title(seg)[:140]
        if parsed.netloc:
            return f"World Bank source ({parsed.netloc})"
    return _tidy_title(text) or url_str


def _strip_title_tail(text: str) -> str:
    """Drop trailing "Supporting Documents", "Table of Contents", "Annex..." and "Clean <digits>..." (word scan)."""
    words = text.split()
    while len(words) > 1:
        low = [w.casefold() for w in words]
        if low[-2:] in (["supporting", "document"], ["supporting", "documents"]):
            words = words[:-2]
            continue
        if len(words) > 3 and low[-3:] == ["table", "of", "contents"]:
            words = words[:-3]
            continue
        cut = next((i for i in range(1, len(words)) if _is_annex_word(words[i])
                    or (low[i] == "clean" and i + 1 < len(words) and words[i + 1][:6].isdigit()
                        and len(words[i + 1]) >= 6 and words[i + 1][:6].isascii())), None)
        if cut is None:
            break
        words = words[:cut]
    return " ".join(words)


def _is_annex_word(word: str) -> bool:
    low = word.casefold()
    for stem in ("annexes", "annex"):
        if low.startswith(stem):
            rest = word[len(stem):]
            return not rest or not (rest[0].isalnum() or rest[0] == "_")
    return False


def _tidy_title(text: str) -> str:
    """Drop file extensions and trailing table-of-contents noise; soften ALL CAPS."""
    text = re.sub(r"\.(txt|pdf|docx?|html?)$", "", text.strip(), flags=re.IGNORECASE)
    text = _strip_title_tail(text)
    letters = [c for c in text if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8 and len(text) > 12:
        small = {"for", "of", "the", "and", "to", "in", "on", "a", "an"}
        words = text.lower().split()
        text = " ".join(
            w if (i and w in small) else (w.upper() if w in {"cpf", "cen", "plr"} or w.startswith("fy") else w.capitalize())
            for i, w in enumerate(words)
        )
    return text

_CPF_TEXT_MARKERS = (
    "country partnership framework",
    "country engagement note",
    "performance and learning review",
)
_CPF_FILENAME_TOKENS = frozenset({"cpf", "cen", "plr"})

_SECTOR_KEYWORDS: dict[str, tuple[str, ...]] = {
    "agriculture": ("agriculture", "rural", "livestock", "irrigation", "food security", "agribusiness"),
    "education": ("education", "school", "learning", "skills", "university", "teacher"),
    "energy": ("energy", "power", "electricity", "grid", "renewable", "solar"),
    "environment and natural resources": ("environment", "forest", "landscape", "biodiversity", "natural resource"),
    "finance": ("finance", "financial", "banking", "microfinance", "credit", "payment"),
    "governance": ("governance", "public sector", "fiscal", "tax", "anti-corruption", "decentralization"),
    "health": ("health", "hospital", "clinic", "immunization", "pandemic", "disease"),
    "social protection": ("social protection", "safety net", "cash transfer", "social assistance"),
    "transport": ("transport", "road", "highway", "corridor", "bridge", "port", "aviation"),
    "urban development": ("urban", "municipal", "city", "cities", "housing", "slum"),
    "water": ("water", "sanitation", "wash", "watershed", "sewerage"),
    "digital development": ("digital", "broadband", "telecom", "connectivity", "e-government"),
    "early warning and hydromet": ("hydromet", "early warning", "meteorological", "weather", "disaster risk"),
    "jobs and economic development": ("jobs", "employment", "private sector", "msme", "enterprise", "trade"),
    "gender": ("gender", "women", "girls", "gbv"),
    "nutrition": ("nutrition", "stunting", "malnutrition"),
}

_CACHE_LOCK = threading.Lock()
_WDS_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}


def _logger() -> logging.Logger:
    try:
        from flask import current_app

        return current_app.logger
    except (ImportError, RuntimeError):
        return logging.getLogger("fcv_screener.country_context")


@dataclass(frozen=True)
class ProgrammeRecord:
    """Single strategy, portfolio operation, or peer lesson record."""

    record_id: str
    kind: str
    title: str
    country: str
    sector: str
    doc_date: str
    fy_period: str
    project_id: str
    url: str
    summary: str
    source: str
    is_stale: bool = False
    staleness_note: str = ""
    is_peer: bool = False
    classification_level: str = ""


@dataclass(frozen=True)
class ProgrammeContextBundle:
    """Normalized country programme and portfolio context for one screening."""

    countries: tuple[str, ...]
    sector: str
    cpf_basis: str
    cpf_url: str
    cpf_is_stale: bool
    freshness_note: str
    cpf_uploaded_by_user: bool
    records: tuple[ProgrammeRecord, ...]
    sources: tuple[dict[str, str], ...]
    wds_status: str
    mai_status: str
    elapsed_ms: int
    min_classification_level: str = ""

    def to_client_summary(self) -> dict[str, Any]:
        """Compact JSON-safe summary exposed on SSE stage events & saved sessions."""
        return {
            "countries": list(self.countries),
            "sector": self.sector,
            "cpf_basis": self.cpf_basis,
            "cpf_url": self.cpf_url,
            "cpf_is_stale": self.cpf_is_stale,
            "freshness_note": self.freshness_note,
            "cpf_uploaded_by_user": self.cpf_uploaded_by_user,
            "wds_status": self.wds_status,
            "mai_status": self.mai_status,
            "sources": [dict(item) for item in self.sources],
        }


@runtime_checkable
class CountryContextProvider(Protocol):
    """Pluggable provider contract for WDS/mAI and future internal knowledge stores."""

    def fetch(
        self,
        *,
        countries: tuple[str, ...],
        sector: str,
        uploaded_has_cpf: bool,
        assessment_id: str,
        document_text: str = "",
        protected_terms: Iterable[str] = (),
        deadline: float | None = None,
    ) -> ProgrammeContextBundle:
        ...


def _tokenize_alnum(text: str) -> list[str]:
    tokens: list[str] = []
    cur: list[str] = []
    for ch in str(text or "").casefold():
        if ch.isalnum():
            cur.append(ch)
        elif cur:
            tokens.append("".join(cur))
            cur = []
    if cur:
        tokens.append("".join(cur))
    return tokens


def detect_uploaded_cpf(doc_parts: Iterable[dict[str, Any]] | None) -> bool:
    """True when an uploaded CONTEXT DOCUMENT is already a CPF, CEN, or PLR."""
    for part in doc_parts or ():
        if not isinstance(part, dict):
            continue
        if str(part.get("label") or "").strip().upper() != "CONTEXT DOCUMENT":
            continue
        name = str(part.get("name") or "")
        head = str(part.get("raw_text") or "")[:2500].casefold()
        if any(tok in _CPF_FILENAME_TOKENS for tok in _tokenize_alnum(name)):
            return True
        if any(marker in name.casefold() or marker in head for marker in _CPF_TEXT_MARKERS):
            return True
    return False


def _expand_fy_year(raw: str) -> int | None:
    if not raw or not raw.isdigit():
        return None
    val = int(raw)
    if len(raw) == 4:
        return val if 1990 <= val <= 2100 else None
    if len(raw) == 2:
        return (2000 + val) if val < 80 else (1900 + val)
    return None


def extract_fy_range(title: str) -> tuple[str, int | None]:
    """Return ('FYxx-yy', end_year) from a WBG strategy title or snippet."""
    match = _FY_RANGE_RE.search(str(title or ""))
    if not match:
        return "", None
    start_year = _expand_fy_year(match.group(1))
    end_year = _expand_fy_year(match.group(2)) if match.group(2) else start_year
    if start_year is None and end_year is None:
        return "", None
    raw_lbl = " ".join(match.group(0).split()).upper()
    if match.group(2) and "-" not in raw_lbl and "\u2013" not in raw_lbl and "/" not in raw_lbl:
        label = f"FY{match.group(1)}-FY{match.group(2)}"
    else:
        label = raw_lbl.replace(" ", "")
    return label, end_year or start_year


def _parse_iso_date(raw: str) -> date | None:
    text = str(raw or "").strip()[:10]
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None
    if len(text) >= 4 and text[:4].isdigit():
        try:
            return date(int(text[:4]), 6, 30)
        except ValueError:
            return None
    return None


def evaluate_cpf_staleness(
    doc_date: str, title: str, *, today: date | None = None
) -> tuple[bool, bool, str]:
    """Return (should_drop, is_stale, staleness_note) per >8y drop / >5y or expired FY."""
    ref = today or datetime.now(timezone.utc).date()
    parsed = _parse_iso_date(doc_date)
    if parsed is not None and (ref - parsed).days > CPF_DROP_YEARS * 365:
        return True, True, "Dropped (older than 8 years)."
    is_old = parsed is not None and (ref - parsed).days > CPF_STALE_YEARS * 365
    _, end_fy = extract_fy_range(title)
    current_wb_fy = ref.year + (1 if ref.month >= 7 else 0)
    fy_expired = end_fy is not None and end_fy < current_wb_fy
    if is_old or fy_expired:
        return False, True, "Historical/expired — verify current WBG engagement status."
    return False, False, ""


def _trim_cleanly(text: object, limit: int = 500) -> str:
    cleaned = " ".join(str(text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    cut = cleaned[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return (cut or cleaned[:limit]) + "..."


def _normalize_wds_url(url: object) -> str:
    safe = safe_public_url(url)
    if not safe:
        return ""
    if safe.startswith("http://documents.worldbank.org/"):
        return "https://" + safe[len("http://"):]
    if safe.startswith("http://documents1.worldbank.org/"):
        return "https://" + safe[len("http://"):]
    return safe


def _extract_wds_abstract(raw: object) -> str:
    if isinstance(raw, dict):
        return _trim_cleanly(raw.get("cdata!") or raw.get("text") or "")
    if isinstance(raw, str):
        return _trim_cleanly(raw)
    return ""


def _extract_wds_tags(raw: object) -> str:
    if isinstance(raw, list):
        parts = []
        for item in raw:
            if isinstance(item, dict):
                val = item.get("Name") or item.get("name") or ""
            else:
                val = str(item or "")
            if str(val).strip():
                parts.append(str(val).strip())
        return "; ".join(parts)
    if isinstance(raw, dict):
        parts = [
            str(v.get("Name") or v.get("name") or "").strip() if isinstance(v, dict) else str(v or "").strip()
            for v in raw.values()
        ]
        return "; ".join(p for p in parts if p)
    return str(raw or "").strip()


def _extract_project_id(raw: object) -> str:
    for tok in _tokenize_alnum(str(raw or "")):
        if len(tok) == 7 and tok.startswith("p") and tok[1:].isdigit():
            return tok.upper()
    return ""


def _default_wds_get(url: str, params: dict[str, Any]) -> dict[str, Any]:
    """Fetch public WDS JSON using public root CAs (independent of WBG SSL_CERT_FILE)."""
    try:
        import certifi
        verify: bool | str = certifi.where()
    except ImportError:
        verify = True
    with httpx.Client(timeout=WDS_TIMEOUT, follow_redirects=True, verify=verify) as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
        payload = resp.json()
        return payload if isinstance(payload, dict) else {}


def _wds_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    docs = payload.get("documents")
    if not isinstance(docs, dict):
        return []
    rows: list[dict[str, Any]] = []
    for key, val in docs.items():
        if key == "facets" or not isinstance(val, dict):
            continue
        if val.get("display_title") or val.get("id"):
            rows.append(val)
    rows.sort(key=lambda row: str(row.get("docdt") or ""), reverse=True)
    return rows


def _sector_match_score(row: dict[str, Any], sector: str) -> int:
    key = " ".join(str(sector or "").casefold().split())
    if not key:
        return 0
    keywords = _SECTOR_KEYWORDS.get(key, (key,))
    haystack = " ".join([
        str(row.get("display_title") or ""),
        _extract_wds_tags(row.get("sector")),
        _extract_wds_tags(row.get("majtheme")),
    ]).casefold()
    return sum(1 for kw in keywords if kw in haystack)


def _cached_wds_fetch(
    key: tuple[Any, ...],
    fetcher: Callable[[], list[dict[str, Any]]],
    *,
    now: float | None = None,
) -> list[dict[str, Any]]:
    ts = time.time() if now is None else now
    with _CACHE_LOCK:
        entry = _WDS_CACHE.get(key)
        if entry and 0 <= ts - entry["ts"] < CACHE_TTL_SECONDS:
            return list(entry["rows"])
    rows = fetcher()
    with _CACHE_LOCK:
        if len(_WDS_CACHE) >= MAX_CACHE_ENTRIES:
            oldest = next(iter(_WDS_CACHE), None)
            if oldest is not None:
                _WDS_CACHE.pop(oldest, None)
        _WDS_CACHE[key] = {"ts": ts, "rows": list(rows)}
    return rows


class WdsAndMaiContextProvider:
    """Layer-1 provider: public WDS JSON metadata/abstracts + 2 guarded mAI search queries."""

    def __init__(
        self,
        *,
        wds_get: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
        mai_search_client: Any = None,
        today: date | None = None,
        use_cache: bool = True,
    ) -> None:
        self._wds_get = wds_get or _default_wds_get
        self._mai_search = mai_search_client
        self._today = today
        self._use_cache = use_cache

    def _query_wds(self, country: str, docty_exact: str, rows: int) -> list[dict[str, Any]]:
        # CRITICAL: WDS requires `count_exact=<Country>` (`cntry` is silently ignored).
        params = {
            "format": "json",
            "count_exact": country,
            "docty_exact": docty_exact,
            "fl": WDS_FIELDS,
            "rows": rows,
            "srt": "docdt",
            "order": "desc",
        }
        if not self._use_cache:
            return _wds_rows(self._wds_get(WDS_API_URL, params))
        return _cached_wds_fetch(
            ("wds", country, docty_exact, rows),
            lambda: _wds_rows(self._wds_get(WDS_API_URL, params)),
        )

    def _select_cpf_records(
        self, country: str, rows: list[dict[str, Any]]
    ) -> list[ProgrammeRecord]:
        cpf_candidates: list[ProgrammeRecord] = []
        plr_candidates: list[ProgrammeRecord] = []
        for row in rows:
            docty = str(row.get("docty") or "").strip()
            lowered = docty.casefold()
            is_plr = "performance and learning review" in lowered
            is_cpf = "country partnership framework" in lowered or "country engagement note" in lowered
            if not is_plr and not is_cpf:
                continue
            title = " ".join(str(row.get("display_title") or docty or "Country Strategy").split())
            doc_date = str(row.get("docdt") or "").strip()[:10]
            drop, is_stale, note = evaluate_cpf_staleness(doc_date, title, today=self._today)
            if drop:
                continue
            fy_label, _ = extract_fy_range(title)
            rec = ProgrammeRecord(
                record_id=f"wds-{row.get('id') or (len(cpf_candidates) + len(plr_candidates))}",
                kind="plr" if is_plr else "cpf",
                title=title,
                country=country,
                sector="",
                doc_date=doc_date,
                fy_period=fy_label,
                project_id="",
                url=_normalize_wds_url(row.get("url")),
                summary=_extract_wds_abstract(row.get("abstracts")),
                source="wds",
                is_stale=is_stale,
                staleness_note=note,
            )
            if is_plr:
                plr_candidates.append(rec)
            else:
                cpf_candidates.append(rec)
        picked: list[ProgrammeRecord] = []
        if cpf_candidates:
            non_stale_cpf = [r for r in cpf_candidates if not r.is_stale]
            picked.append(non_stale_cpf[0] if non_stale_cpf else cpf_candidates[0])
        if plr_candidates:
            non_stale_plr = [r for r in plr_candidates if not r.is_stale]
            picked.append(non_stale_plr[0] if non_stale_plr else plr_candidates[0])
        return picked

    def _select_portfolio_records(
        self,
        country: str,
        sector: str,
        rows: list[dict[str, Any]],
        *,
        limit: int,
        metadata_only: bool = False,
    ) -> list[ProgrammeRecord]:
        scored: list[tuple[tuple[int, int, str], dict[str, Any], str]] = []
        for row in rows:
            docty = str(row.get("docty") or "").strip()
            lowered = docty.casefold()
            kind = "icr" if "implementation completion" in lowered else "pad"
            abstract = "" if metadata_only else _extract_wds_abstract(row.get("abstracts"))
            sector_hits = _sector_match_score(row, sector)
            has_icr_lessons = 1 if (kind == "icr" and abstract) else 0
            doc_date = str(row.get("docdt") or "").strip()[:10]
            scored.append(((sector_hits, has_icr_lessons, doc_date), row, kind))

        scored.sort(key=lambda item: (item[0][0], item[0][1], item[0][2]), reverse=True)
        selected: list[ProgrammeRecord] = []
        icr_count = 0
        pad_count = 0
        cap_each = max(1, limit // 2) if limit >= 2 else 1

        for _, row, kind in scored:
            if len(selected) >= limit:
                break
            if kind == "icr" and icr_count >= cap_each and len(scored) > limit:
                continue
            if kind == "pad" and pad_count >= cap_each and len(scored) > limit:
                continue
            selected.append(self._portfolio_record_from_row(country, sector, row, kind, metadata_only))
            if kind == "icr":
                icr_count += 1
            else:
                pad_count += 1

        if len(selected) < limit:
            used_ids = {r.record_id for r in selected}
            for _, row, kind in scored:
                if len(selected) >= limit:
                    break
                rid = f"wds-{row.get('id') or row.get('projn') or len(selected)}"
                if rid in used_ids:
                    continue
                selected.append(self._portfolio_record_from_row(country, sector, row, kind, metadata_only))
                used_ids.add(rid)
        return selected

    @staticmethod
    def _portfolio_record_from_row(
        country: str, sector: str, row: dict[str, Any], kind: str, metadata_only: bool
    ) -> ProgrammeRecord:
        pid = _extract_project_id(row.get("projectid")) or _extract_project_id(row.get("projn"))
        rid = f"wds-{row.get('id') or pid or 'op'}"
        doc_date = str(row.get("docdt") or "").strip()[:10]
        summary = "" if metadata_only else _extract_wds_abstract(row.get("abstracts"))
        return ProgrammeRecord(
            record_id=rid,
            kind=kind,
            title=" ".join(str(row.get("display_title") or pid or kind.upper()).split()),
            country=country,
            sector=_extract_wds_tags(row.get("sector")) or sector,
            doc_date=doc_date,
            fy_period="",
            project_id=pid,
            url=_normalize_wds_url(row.get("url")),
            summary=summary,
            source="wds",
        )

    def _run_mai_queries(
        self,
        *,
        country: str,
        sector: str,
        uploaded_has_cpf: bool,
        assessment_id: str,
        document_text: str,
        protected_terms: Iterable[str],
        deadline: float | None,
    ) -> tuple[str, list[ProgrammeRecord]]:
        if self._mai_search is None or not country:
            return "skipped", []
        brief = build_public_brief(
            country, sector, year=datetime.now(timezone.utc).year
        )
        if not brief.country:
            return "skipped", []
        queries = country_programme_queries(brief, include_cpf_query=not uploaded_has_cpf)
        if not queries:
            return "skipped", []
        grams = document_grams(document_text) if document_text else frozenset()
        terms = tuple(protected_terms or ())
        records: list[ProgrammeRecord] = []
        seen_urls: set[str] = set()
        any_ran = False
        try:
            for kind, query in queries:
                if deadline is not None and time.monotonic() >= deadline:
                    break
                verdict = check_external_query(
                    query, protected_terms=terms, doc_grams=grams
                )
                log_external_query(
                    query, verdict, provider="mai_search", assessment_id=assessment_id
                )
                if not verdict.allowed:
                    continue
                any_ran = True
                hits = self._mai_search.search(query) or []
                for idx, hit in enumerate(hits[:3]):
                    url = safe_public_url(getattr(hit, "url", ""))
                    if not url or url.casefold() in seen_urls:
                        continue
                    seen_urls.add(url.casefold())
                    title = str(getattr(hit, "title", "") or url).strip()
                    snippet = " ".join(str(getattr(hit, "snippet", "") or "").split())
                    if len(snippet) > SNIPPET_MAX_CHARS:
                        snippet = ""
                    fy_label, _ = extract_fy_range(f"{title} {snippet}")
                    records.append(
                        ProgrammeRecord(
                            record_id=f"cpg-{kind}-{idx + 1}",
                            kind=kind,
                            title=title,
                            country=country if kind == "cpf_summary" else "",
                            sector=sector,
                            doc_date=str(getattr(hit, "page_age", "") or "")[:10],
                            fy_period=fy_label if kind == "cpf_summary" else "",
                            project_id="",
                            url=url,
                            summary=_trim_cleanly(snippet, 450),
                            source="mai_search",
                            is_peer=(kind == "peer_lesson"),
                        )
                    )
        except Exception:
            return ("error" if not records else "ok"), records
        if not any_ran:
            return "skipped", records
        return ("ok" if records else "empty"), records

    def fetch(
        self,
        *,
        countries: tuple[str, ...],
        sector: str,
        uploaded_has_cpf: bool,
        assessment_id: str,
        document_text: str = "",
        protected_terms: Iterable[str] = (),
        deadline: float | None = None,
    ) -> ProgrammeContextBundle:
        started = time.monotonic()
        if not countries:
            return ProgrammeContextBundle(
                countries=(),
                sector=sector,
                cpf_basis="Uploaded by user (context document)" if uploaded_has_cpf else "",
                cpf_url="",
                cpf_is_stale=False,
                freshness_note="",
                cpf_uploaded_by_user=uploaded_has_cpf,
                records=(),
                sources=(),
                wds_status="skipped",
                mai_status="skipped",
                elapsed_ms=int((time.monotonic() - started) * 1000),
            )

        is_multi = len(countries) > 1
        wds_records: list[ProgrammeRecord] = []
        wds_status = "empty"
        try:
            if is_multi:
                per_country_port = max(1, MAX_MULTI_COUNTRY_RECORDS // len(countries))
                for c in countries:
                    if deadline is not None and time.monotonic() >= deadline:
                        break
                    if not uploaded_has_cpf:
                        cpf_rows = self._query_wds(c, WDS_CPF_DOCTYPES, 6)
                        wds_records.extend(self._select_cpf_records(c, cpf_rows)[:1])
                    port_rows = self._query_wds(c, WDS_PORTFOLIO_DOCTYPES, 8)
                    wds_records.extend(
                        self._select_portfolio_records(
                            c, sector, port_rows, limit=per_country_port, metadata_only=True
                        )
                    )
            else:
                primary = countries[0]
                if not uploaded_has_cpf:
                    cpf_rows = self._query_wds(primary, WDS_CPF_DOCTYPES, 10)
                    wds_records.extend(self._select_cpf_records(primary, cpf_rows))
                port_rows = self._query_wds(primary, WDS_PORTFOLIO_DOCTYPES, 20)
                wds_records.extend(
                    self._select_portfolio_records(
                        primary, sector, port_rows, limit=MAX_PORTFOLIO_RECORDS, metadata_only=False
                    )
                )
            wds_status = "ok" if wds_records else "empty"
        except Exception:
            wds_status = "error"

        mai_status, mai_records = self._run_mai_queries(
            country=countries[0],
            sector=sector,
            uploaded_has_cpf=uploaded_has_cpf,
            assessment_id=assessment_id,
            document_text=document_text,
            protected_terms=protected_terms,
            deadline=deadline,
        )

        all_records = tuple(wds_records + mai_records)
        cpf_records = [r for r in wds_records if r.kind == "cpf"]
        plr_records = [r for r in wds_records if r.kind == "plr"]

        cpf_basis = ""
        cpf_url = ""
        cpf_is_stale = False
        freshness_parts: list[str] = []

        if uploaded_has_cpf:
            cpf_basis = "Uploaded by user (context document)"
        elif cpf_records:
            top_cpf = cpf_records[0]
            _, wds_end_fy = extract_fy_range(top_cpf.title)
            ref_date = self._today or datetime.now(timezone.utc).date()
            current_wb_fy = ref_date.year + (1 if ref_date.month >= 7 else 0)
            promoted_mai = None
            if top_cpf.is_stale:
                for rec in mai_records:
                    if rec.kind != "cpf_summary" or not rec.fy_period or not is_strategy_title(rec.title):
                        continue
                    _, mai_end_fy = extract_fy_range(rec.fy_period)
                    if mai_end_fy is not None and mai_end_fy >= current_wb_fy and (
                        wds_end_fy is None or mai_end_fy > wds_end_fy
                    ):
                        promoted_mai = rec
                        break
            if promoted_mai is not None:
                clean_title = normalize_programme_source_title(promoted_mai.title, promoted_mai.url)
                fy_part = f" [{promoted_mai.fy_period}]" if promoted_mai.fy_period else ""
                cpf_basis = f"{clean_title}{fy_part} (per web search, verify)"
                cpf_url = promoted_mai.url
                cpf_is_stale = False
                freshness_parts.append(
                    f"Latest WDS record ({top_cpf.title}) is historical/expired; verify the newer strategy via web search."
                )
            else:
                date_part = f" ({top_cpf.doc_date})" if top_cpf.doc_date else ""
                fy_part = f" [{top_cpf.fy_period}]" if top_cpf.fy_period else ""
                cpf_basis = f"{top_cpf.title}{fy_part}{date_part}"
                cpf_url = top_cpf.url
                cpf_is_stale = top_cpf.is_stale
                if top_cpf.staleness_note:
                    freshness_parts.append(top_cpf.staleness_note)
        elif plr_records:
            top_plr = plr_records[0]
            cpf_basis = f"{top_plr.title} ({top_plr.doc_date or 'undated'})"
            cpf_url = top_plr.url
            cpf_is_stale = top_plr.is_stale
            if top_plr.staleness_note:
                freshness_parts.append(top_plr.staleness_note)
        elif any(r.kind == "cpf_summary" and is_strategy_title(r.title) for r in mai_records):
            first_hit = next(r for r in mai_records if r.kind == "cpf_summary" and is_strategy_title(r.title))
            clean_title = normalize_programme_source_title(first_hit.title, first_hit.url)
            cpf_basis = f"Public web search reference: {clean_title} (per web search, verify)"
            cpf_url = first_hit.url
            freshness_parts.append(
                "No CPF/CEN record was retrieved from WDS; verify exact strategy document and dates."
            )

        # Freshness cross-check: flag if mAI CPF hits mention a newer FY than WDS CPF.
        if not uploaded_has_cpf and cpf_records and "(per web search, verify)" not in cpf_basis:
            _, wds_end_fy = extract_fy_range(cpf_records[0].title)
            newer_fys = [
                (r.fy_period, extract_fy_range(r.fy_period)[1])
                for r in mai_records
                if r.kind == "cpf_summary" and r.fy_period
            ]
            for fy_label, end_fy in newer_fys:
                if end_fy is not None and (wds_end_fy is None or end_fy > wds_end_fy):
                    freshness_parts.append(
                        f"Public search references a potentially newer CPF/CEN ({fy_label}); verify latest approved strategy."
                    )
                    break

        sources = _build_source_links(all_records)
        min_cls = _highest_record_classification(all_records)
        elapsed_ms = int((time.monotonic() - started) * 1000)

        return ProgrammeContextBundle(
            countries=countries,
            sector=sector,
            cpf_basis=cpf_basis,
            cpf_url=cpf_url,
            cpf_is_stale=cpf_is_stale,
            freshness_note=" ".join(freshness_parts),
            cpf_uploaded_by_user=uploaded_has_cpf,
            records=all_records,
            sources=sources,
            wds_status=wds_status,
            mai_status=mai_status,
            elapsed_ms=elapsed_ms,
            min_classification_level=min_cls,
        )


def _highest_record_classification(records: Iterable[ProgrammeRecord]) -> str:
    rank = {"": 0, "public": 1, "official_use": 2, "confidential": 3}
    best = ""
    for rec in records:
        lvl = str(rec.classification_level or "").strip().lower()
        if rank.get(lvl, 0) > rank.get(best, 0):
            best = lvl
    return best


def _build_source_links(records: Iterable[ProgrammeRecord]) -> tuple[dict[str, str], ...]:
    items: list[dict[str, str]] = []
    seen: set[str] = set()
    for rec in records:
        if not rec.url:
            continue
        key = rec.url.casefold()
        if key in seen:
            continue
        seen.add(key)
        title = normalize_programme_source_title(rec.title, rec.url)
        if not is_presentable_source_title(title):
            continue
        # A web hit listed as a country strategy must name one (not news or a speech) in a full title.
        if rec.kind == "cpf_summary" and not (is_strategy_title(title) and len(title.split()) >= 3):
            continue
        items.append({
            "kind": rec.kind,
            "title": title,
            "url": rec.url,
            "date": rec.doc_date,
            "project_id": rec.project_id,
            "source": rec.source,
            "is_peer": "1" if rec.is_peer else "",
        })
    return tuple(items)


def fetch_country_programme_context(
    *,
    countries: Iterable[str],
    sector: str,
    doc_parts: Iterable[dict[str, Any]] | None = None,
    uploaded_has_cpf: bool | None = None,
    assessment_id: str = "",
    document_text: str = "",
    protected_terms: Iterable[str] = (),
    deadline: float | None = None,
    provider: CountryContextProvider | None = None,
    wds_get: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
    mai_search_client: Any = None,
    today: date | None = None,
    use_cache: bool = True,
) -> ProgrammeContextBundle | None:
    """Fail-open entry point returning a ProgrammeContextBundle or None on error."""
    resolved_countries = resolve_allowlisted_countries(countries, max_countries=MAX_COUNTRIES)
    has_cpf = detect_uploaded_cpf(doc_parts) if uploaded_has_cpf is None else bool(uploaded_has_cpf)
    clean_sector = build_public_brief(
        resolved_countries[0] if resolved_countries else "",
        sector,
        year=datetime.now(timezone.utc).year,
    ).sector or str(sector or "").strip()

    try:
        active_provider = provider or WdsAndMaiContextProvider(
            wds_get=wds_get,
            mai_search_client=mai_search_client,
            today=today,
            use_cache=use_cache,
        )
        bundle = active_provider.fetch(
            countries=resolved_countries,
            sector=clean_sector,
            uploaded_has_cpf=has_cpf,
            assessment_id=assessment_id,
            document_text=document_text,
            protected_terms=protected_terms,
            deadline=deadline,
        )
    except Exception as exc:
        _logger().info(
            "[CountryContext] %s",
            json.dumps({
                "assessment_id": assessment_id,
                "countries": list(resolved_countries),
                "wds_status": "error",
                "mai_status": "error",
                "error_type": type(exc).__name__,
            }),
        )
        return None

    portfolio_count = sum(1 for r in bundle.records if r.kind in ("pad", "icr"))
    peer_hits = sum(1 for r in bundle.records if r.is_peer)
    _logger().info(
        "[CountryContext] %s",
        json.dumps({
            "assessment_id": assessment_id,
            "countries": list(bundle.countries),
            "wds_status": bundle.wds_status,
            "mai_status": bundle.mai_status,
            "cpf_found": bool(bundle.cpf_basis),
            "cpf_stale": bundle.cpf_is_stale,
            "portfolio_count": portfolio_count,
            "mai_peer_hits": peer_hits,
            "elapsed_ms": bundle.elapsed_ms,
        }),
    )
    return bundle


def format_stage1_programme_context(bundle: ProgrammeContextBundle | None) -> str:
    """Format Stage 1 country programme and portfolio context block (empty if unused)."""
    if bundle is None or (not bundle.cpf_basis and not bundle.records):
        return ""
    lines = [
        "\n\n--- WORLD BANK COUNTRY PROGRAMME & PORTFOLIO CONTEXT (retrieved automatically — uploaded documents take precedence) ---"
    ]
    if bundle.cpf_basis:
        url_part = f" ({bundle.cpf_url})" if bundle.cpf_url else ""
        lines.append(f"CPF/CEN basis: {bundle.cpf_basis}{url_part}")
    if bundle.freshness_note:
        lines.append(f"Freshness check: {bundle.freshness_note}")

    strategy_recs = [r for r in bundle.records if r.kind in ("cpf", "plr", "cpf_summary")]
    portfolio_recs = [r for r in bundle.records if r.kind in ("pad", "icr")]
    peer_recs = [r for r in bundle.records if r.is_peer]

    if strategy_recs:
        lines.append("\nCountry Strategy (CPF / CEN / PLR):")
        for rec in strategy_recs:
            meta = ", ".join(p for p in (rec.kind.upper(), rec.country, rec.doc_date, rec.url) if p)
            lines.append(f"- {rec.title} [{meta}]")
            if rec.summary:
                lines.append(f"  Summary: {rec.summary}")

    if portfolio_recs:
        lines.append("\nSame-Country World Bank Portfolio (PADs & ICR Lessons):")
        for rec in portfolio_recs:
            meta = ", ".join(p for p in (rec.kind.upper(), rec.project_id, rec.doc_date, rec.url) if p)
            lines.append(f"- {rec.title} [{meta}]")
            if rec.summary:
                lines.append(f"  Abstract / Lessons: {rec.summary}")

    if peer_recs:
        lines.append("\nCross-country FCV peer lessons — illustrative only, verify local fit:")
        for rec in peer_recs:
            meta = ", ".join(p for p in (rec.doc_date, rec.url) if p)
            lines.append(f"- {rec.title} [{meta}]")
            if rec.summary:
                lines.append(f"  Excerpt: {rec.summary}")

    lines.append(
        "\nGrounding rules: Uploaded documents take precedence over all items above. "
        "Cite the CPF/CEN title and disclosure date when referencing country strategy. "
        "Preserve project P-IDs and URLs when referencing same-country portfolio lessons. "
        "Treat cross-country peer lessons as illustrative operational ideas only, not verified facts about this country or project.\n"
        "--- END WORLD BANK COUNTRY PROGRAMME & PORTFOLIO CONTEXT ---\n"
    )
    return "\n".join(lines)


def _evidence_id(prefix: str, rec: ProgrammeRecord) -> str:
    digest = hashlib.sha256(f"{rec.record_id}|{rec.url}|{rec.title}".encode("utf-8")).hexdigest()[:12]
    return f"{prefix}-{digest}"


def to_climate_context_evidence(
    bundle: ProgrammeContextBundle | None,
    *,
    max_chars: int = CLIMATE_CONTEXT_MAX_CHARS,
) -> tuple[ContextEvidenceRef, ...]:
    """Build compact ContextEvidenceRef records (capped <= max_chars) for Climate-FCV."""
    if bundle is None or not bundle.records or max_chars <= 0:
        return ()

    # Order: 1. CPF/CEN/PLR strategy, 2. Same-country portfolio, 3. Peer lessons / search summaries.
    ordered = (
        [r for r in bundle.records if r.kind in ("cpf", "plr")]
        + [r for r in bundle.records if r.kind in ("icr", "pad")]
        + [r for r in bundle.records if r.kind == "cpf_summary"]
        + [r for r in bundle.records if r.is_peer]
    )

    selected: list[ContextEvidenceRef] = []
    remaining = max_chars
    for rec in ordered:
        prefix = "CE-CPG" if rec.source == "mai_search" else "CE-WDS"
        context_class = (
            "peer_lesson" if rec.is_peer
            else ("portfolio_lesson" if rec.kind in ("pad", "icr") else "country_programme")
        )
        lead = f"{rec.title}"
        if rec.project_id:
            lead = f"{rec.project_id}: {lead}"
        if rec.is_peer:
            lead = f"Cross-country FCV peer lesson (illustrative only): {lead}"
        body = f"{lead}. {rec.summary}".strip() if rec.summary else lead
        statement = _trim_cleanly(body, min(550, remaining))
        if not statement or len(statement) > remaining:
            continue
        remaining -= len(statement)

        gap_parts = []
        if rec.staleness_note:
            gap_parts.append(rec.staleness_note)
        if rec.is_peer:
            gap_parts.append("Cross-country FCV peer lesson — illustrative only, verify local fit.")

        source_details = ()
        if rec.url:
            source_details = ({
                "id": rec.record_id,
                "title": rec.title,
                "url": rec.url,
                "publication_date": rec.doc_date,
                "source_type": "wds" if rec.source == "wds" else "web_search",
            },)

        selected.append(
            ContextEvidenceRef(
                evidence_id=_evidence_id(prefix, rec),
                evidence_class="country",
                scope=rec.country or "cross-country",
                statement=statement,
                source_ref=f"{rec.source}:{rec.record_id}:{rec.url or rec.title}",
                confidence="low" if rec.is_peer else "medium",
                source_kind="programme_context",
                context_class=context_class,
                source_details=source_details,
                evidence_gap=" ".join(gap_parts) or None,
            )
        )
        if remaining < 80:
            break
    return tuple(selected)
