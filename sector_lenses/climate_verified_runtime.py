"""Runtime bridge from uploaded document parts to ``climate-verified-v2.1``.

Only project and package-instrument uploads can establish project facts.
Context uploads and the country bank cross the boundary as contextual evidence.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from datetime import datetime
from dataclasses import dataclass

import regime_router

from sector_lenses.climate_analysis import ContextEvidenceRef
from sector_lenses.climate_context_adapter import adapt_grounding_evidence
from sector_lenses.climate_source_blocks import (
    DocumentApplicability,
    SourceBlock,
    SourceDocument,
    normalize_block_text,
)
from sector_lenses.climate_verified_pipeline import (
    PipelineClients,
    run_verified_climate_pipeline,
)
from sector_lenses.climate_verified_render import (
    attach_provenance,
    build_reader_model,
    validate_reader_model,
)
from sector_lenses.pipeline import normalize_climate_assessment


DEFAULT_MAXIMUM_SOURCE_CHARS = 85_000
DEFAULT_MAXIMUM_CONTEXT_CHARS = 15_000
_BLOCK_CHARS = 1_800
_ALLOWED_LABELS = {"PROJECT DOCUMENT", "PACKAGE INSTRUMENT"}
_OPERATIONAL_TERMS = (
    "project operations manual",
    "operations manual",
    "escp",
    "esmf",
    "esrs",
    "results framework",
    "security risk management plan",
    "feasibility study",
    "procurement",
    "co-management",
    "indicator",
    "adaptive trigger",
    "site selection",
    "climate",
    "conflict",
    "fragility",
    "flood",
    "drought",
    "displacement",
    "cerc",
    "pastoral",
    "poverty",
    "irrigation",
    "subnational",
    "livelihood",
    "governance",
    "security",
    "institution",
    "province",
    "federal",
)


@dataclass(frozen=True)
class PreparedClimateSources:
    documents: tuple[SourceDocument, ...]
    blocks: tuple[SourceBlock, ...]
    warning_codes: tuple[str, ...]
    structured_fields: tuple[SourceBlock, ...] = ()
    beneficiary_countries: tuple[str, ...] = ()


def _corridor_start(value: str) -> int | None:
    """Start of a " XX - name" corridor tail, by linear scan, or None.

    Same match as the old regex \\s+[A-Z]{2,4}\\s+[-\u2013]\\s+[^\\d]+$ (CodeQL py/polynomial-redos): a
    whitespace run, 2-4 capitals, whitespace, a hyphen or en dash, whitespace, then at least one more
    character and no digit to the end."""
    n = len(value)
    last_digit = max((i for i, ch in enumerate(value) if ch.isdecimal()), default=-1)

    def run_end(i: int) -> int:
        while i < n and value[i].isspace():
            i += 1
        return i

    for i in range(n):
        if not value[i].isspace() or (i and value[i - 1].isspace()):
            continue
        j = run_end(i)
        k = j
        while k < n and "A" <= value[k] <= "Z":
            k += 1
        if not 2 <= k - j <= 4 or k >= n or not value[k].isspace():
            continue
        dash = run_end(k)
        if dash >= n or value[dash] not in "-\u2013":
            continue
        if dash + 2 < n and value[dash + 1].isspace() and last_digit < dash:
            return i
    return None


def extract_beneficiary_countries(text: str) -> tuple[str, ...]:
    """Read the explicit PID field before source normalization loses table lines.

    Only the first value line is authoritative here; the adjacent geographic
    identifier may name neighboring countries that are not beneficiaries.
    Ambiguous layouts fall back to the existing metadata extraction path.
    """
    match = re.search(
        r"(?im)^[ \t]*Beneficiary Country/Countries[ \t]*"
        r"(?:(?P<inline_geo>Geographical Identifier)[ \t]*)?\r?\n"
        r"\s*(?:Geographical Identifier[ \t]*\r?\n\s*)?(?P<value>[^\r\n]+)",
        str(text or "")[:8_000],
    )
    if not match:
        return ()
    value = match.group("value").strip()
    if match.group("inline_geo"):
        # PDF plain-text extraction can concatenate both columns. Recognize a
        # distinct upper-case corridor code; otherwise leave the layout unresolved.
        corridor = _corridor_start(value)
        if corridor is None:
            return ()
        value = value[:corridor].strip()
    if not value or len(value) > 250 or re.search(r"\d|[:/]|practice area|borrower", value, re.I):
        return ()
    # Preserve commas in inverted official names, e.g. Congo, Democratic Republic of.
    names = re.split(
        r";|,(?!\s*(?:Democratic Republic of|Republic of|Dem\.|Rep\.|Fed\.|RB\b|"
        r"(?:Arab|Islamic) (?:Rep\.|Republic of)|The(?=\s*(?:[,;]|$))))",
        value, flags=re.I,
    )
    return tuple(dict.fromkeys(name.strip() for name in names if name.strip()))


@dataclass(frozen=True)
class VerifiedOperationContext:
    document_type: str = "Unknown"
    instrument_type: str = "Unknown"
    country_scope: str = "single"
    is_mpa: bool = False
    has_ipf_component: bool = False
    preparation_regime: str = "unresolved_policy_source"
    processing_model: str = "unknown"
    es_regime: str = "UNRESOLVED"
    warning_codes: tuple[str, ...] = ()
    evidence_notes: tuple[str, ...] = ()

    def as_record(self) -> dict[str, object]:
        return {
            "document_type": self.document_type,
            "instrument_type": self.instrument_type,
            "country_scope": self.country_scope,
            "is_mpa": self.is_mpa,
            "has_ipf_component": self.has_ipf_component,
            "preparation_regime": self.preparation_regime,
            "processing_model": self.processing_model,
            "es_regime": self.es_regime,
            "warning_codes": list(self.warning_codes),
            "evidence_notes": list(self.evidence_notes),
        }


def _primary_context_text(
    prepared: PreparedClimateSources,
) -> tuple[str, str]:
    primary_ids = {
        item.document_id
        for item in prepared.documents
        if item.relationship == "primary"
    }
    filenames = " ".join(
        item.filename
        for item in prepared.documents
        if item.document_id in primary_ids
    ).casefold()
    source_text = " ".join(
        item.text
        for item in prepared.blocks
        if item.document_id in primary_ids
    ).casefold()
    return filenames, source_text


def _instrument_markers(value: str) -> tuple[str, ...]:
    patterns = (
        (
            "PforR",
            r"program(?:-| )for(?:-| )results|pforr|p4r|programme\s+pour\s+les\s+r[eé]sultats",
        ),
        (
            "DPF",
            r"development policy|dpf|dpo|financement\s+(?:des|de)\s+politiques\s+de\s+d[eé]veloppement",
        ),
        (
            "IPF",
            r"investment project financing|\bipf\b|financement\s+(?:de|des)\s+projets?\s+d['’]investissement",
        ),
    )
    return tuple(
        marker
        for marker, pattern in patterns
        if re.search(pattern, value.casefold())
    )


def _is_compatible_pforr_ipf_hybrid(value: str) -> bool:
    """Allow only an explicit PforR-with-IPF-component formulation."""
    lowered = value.casefold()
    if re.search(
        r"\b(?:without|does\s+not|doesn't|no|not)\s+"
        r"(?:include|includes?|contain|contains?|have|has)\s+"
        r"(?:an?\s+)?(?:investment project financing\s*\(\s*ipf\s*\)|ipf)\s+component\b",
        lowered,
    ):
        return False
    positive = re.search(
        r"\b(?:with|include|includes|including)\s+(?:an?\s+)?"
        r"(?:investment project financing\s*\(\s*ipf\s*\)|ipf)\s+component\b",
        lowered,
    )
    return bool(positive) and _instrument_markers(value) == (
        "PforR",
        "IPF",
    )


_DATASHEET_GRID_INSTRUMENT_RE = re.compile(
    r"\b(?:financing instrument|instrument de financement)\b"
    r"[^.]{0,160}?\bP\d{6}\b\s+"
    r"(Investment\s+Project\s+Financing|Program[- ]for[- ]Results(?:\s+Financing)?|"
    r"Development\s+Policy(?:\s+(?:Financing|Operation))?|IPF|PforR|DPF|"
    r"Financement\s+(?:de|des)\s+projets?\s+d['’]investissement|"
    r"Programme\s+pour\s+les\s+r[eé]sultats|"
    r"Financement\s+(?:des|de)\s+politiques\s+de\s+d[eé]veloppement)\b",
    re.IGNORECASE,
)


def _extract_datasheet_grid_instrument(text: str) -> str | None:
    """Return the explicit WBG instrument label from a PDF datasheet grid row, if present."""
    match = _DATASHEET_GRID_INSTRUMENT_RE.search(text)
    if not match:
        return None
    return re.sub(r"\s+", " ", match.group(1)).strip()


def _structured_financing_instruments(
    prepared: PreparedClimateSources,
) -> tuple[str, ...]:
    """Return supported markers from authoritative financing metadata."""

    primary_ids = {
        item.document_id
        for item in prepared.documents
        if item.relationship == "primary"
    }
    _FINANCING_FIELD_NAMES = {"financing instrument", "instrument de financement"}
    structured_blocks = [
        block
        for block in prepared.structured_fields
        if block.document_id in primary_ids
        and str(block.field_name or "").casefold() in _FINANCING_FIELD_NAMES
    ]
    metadata_blocks = structured_blocks or [
        block
        for block in prepared.blocks
        if block.document_id in primary_ids
        and str(block.field_name or "").casefold() in _FINANCING_FIELD_NAMES
    ]
    if metadata_blocks:
        if any(not str(block.field_value or "").strip() for block in metadata_blocks):
            return ("Unknown",)
        candidate_values = [str(block.field_value or "").strip() for block in metadata_blocks]
    else:
        candidate_values = []
        primary_seen_chars = 0
        for block in prepared.blocks:
            if block.document_id not in primary_ids:
                continue
            match = re.fullmatch(
                r"\s*(?:financing instrument|instrument de financement)\s*:\s*(.+?)\s*",
                block.text,
                re.IGNORECASE,
            )
            if match:
                candidate_values.append(match.group(1))
                continue
            if primary_seen_chars <= 25_000:
                grid_value = _extract_datasheet_grid_instrument(block.text)
                if grid_value:
                    candidate_values.append(grid_value)
            primary_seen_chars += len(block.text)

    selected: list[str] = []
    for raw_value in candidate_values:
        markers = (
            ("PforR",)
            if _is_compatible_pforr_ipf_hybrid(raw_value)
            else _instrument_markers(raw_value)
        )
        for marker in markers or ("Unknown",):
            if marker not in selected:
                selected.append(marker)
    return tuple(selected)


def _structured_instrument_is_blank(prepared: PreparedClimateSources) -> bool:
    """True when a primary-document Financing Instrument field exists with no value."""
    primary_ids = {
        item.document_id for item in prepared.documents if item.relationship == "primary"
    }
    return any(
        block.document_id in primary_ids
        and str(block.field_name or "").casefold() in {"financing instrument", "instrument de financement"}
        and not str(block.field_value or "").strip()
        for block in (*prepared.structured_fields, *prepared.blocks)
    )


def _sole_document_instrument(source_text: str) -> str:
    """Return the instrument when the full primary source names exactly one.

    Used only as a last resort when the bounded source_head window held no
    instrument marker - e.g. the datasheet Financing Instrument grid was
    chunked past it (or dropped) during source preparation. Requires global
    uniqueness across the whole primary document: any competing instrument
    leaves the route Unknown, so a narrative comparison cannot force a route.
    """

    present = set(_instrument_markers(source_text))
    return next(iter(present)) if len(present) == 1 else "Unknown"


_GLOSSARY_PAIR_RE = re.compile(
    r"(?<![A-Za-z])(?:ipf|pforr|p4r|dpf|dpo|dpl|fpi|fpd)\s*[-–—:\t ]+\s*"
    r"(?:investment project financing|program[- ]for[- ]results(?:\s+financing)?|"
    r"development policy(?:\s+(?:financing|operation|loan))?|"
    r"financement\s+(?:de|des)\s+projets?\s+d['’]investissement|"
    r"programme\s+pour\s+les\s+r[eé]sultats|"
    r"financement\s+(?:des|de)\s+politiques\s+de\s+d[eé]veloppement)\b",
    re.IGNORECASE,
)
_GLOSSARY_LINE_RE = re.compile(
    r"^\s*(?:ipf|pforr|p4r|dpf|dpo|dpl|fpi|fpd)\s*[-–—:\t ]+\s*"
    r"(?:investment project financing|program[- ]for[- ]results(?:\s+financing)?|"
    r"development policy(?:\s+(?:financing|operation|loan))?|"
    r"financement\s+(?:de|des)\s+projets?\s+d['’]investissement|"
    r"programme\s+pour\s+les\s+r[eé]sultats|"
    r"financement\s+(?:des|de)\s+politiques\s+de\s+d[eé]veloppement)\b",
    re.IGNORECASE,
)
_ABBREV_BLOCK_HEAD_RE = re.compile(
    r"^\s*(?:#{1,4}\s*)?(?:abbreviations(?:\s+and\s+acronyms)?|"
    r"acronyms(?:\s+and\s+abbreviations)?|list\s+of\s+acronyms|"
    r"abr[eé]viations(?:\s+et\s+(?:acronymes|sigles))?|"
    r"sigles\s+et\s+abr[eé]viations)\b",
    re.IGNORECASE,
)


def _strip_acronym_glossary_lines(text: str) -> str:
    """Drop abbreviation/glossary definition lines so incidental acronyms do not fake instrument ambiguity."""
    kept: list[str] = []
    in_abbrev_section = False
    for raw_line in str(text or "").splitlines():
        stripped = raw_line.strip()
        if re.match(
            r"^(?:#{1,4}\s*)?(?:abbreviations(?:\s+and\s+acronyms)?|acronyms(?:\s+and\s+abbreviations)?|list\s+of\s+acronyms|"
            r"abr[eé]viations(?:\s+et\s+(?:acronymes|sigles))?|sigles\s+et\s+abr[eé]viations)\s*:?\s*$",
            stripped,
            re.IGNORECASE,
        ):
            in_abbrev_section = True
            continue
        if _ABBREV_BLOCK_HEAD_RE.match(stripped) and len(_GLOSSARY_PAIR_RE.findall(stripped)) >= 1:
            # Prepared blocks collapse paragraph newlines into spaces; drop inline glossary pairs from that block.
            cleaned = _GLOSSARY_PAIR_RE.sub(" ", raw_line)
            if cleaned.strip():
                kept.append(cleaned)
            continue
        if in_abbrev_section:
            if not stripped:
                continue
            if re.match(r"^(?:#{1,4}\s+|(?:section|chapter|part)\s+[ivx0-9]+|executive\s+summary|i+\.\s+|1\.\s+)", stripped, re.IGNORECASE):
                in_abbrev_section = False
            elif len(stripped) < 120 and re.match(r"^[A-Z0-9&/\-]{2,14}\b", stripped):
                continue
        if _GLOSSARY_LINE_RE.match(stripped):
            continue
        if len(_GLOSSARY_PAIR_RE.findall(stripped)) >= 2:
            raw_line = _GLOSSARY_PAIR_RE.sub(" ", raw_line)
        kept.append(raw_line)
    return "\n".join(kept)


def _context_matches(pattern: str, filenames: str, source_head: str) -> bool:

    return bool(re.search(pattern, filenames) or re.search(pattern, source_head))


def _extract_ois_creation_date(source_head: str):
    match = re.search(
        r"\bois\b.{0,80}?\b(20\d{2}[-/]\d{1,2}[-/]\d{1,2})\b",
        source_head,
    )
    if not match:
        return None
    value = match.group(1).replace("/", "-")
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def resolve_verified_operation_context(
    prepared: PreparedClimateSources,
    *,
    doc_type: str = "Unknown",
    instrument_type: str = "Unknown",
    user_instrument: str = "",
) -> VerifiedOperationContext:
    """Resolve conservative routing from explicit primary-document markers.

    ``user_instrument`` (IPF/PforR/DPF) is the user's explicit choice; it fills an instrument
    the document leaves unresolved and never overrides unique document evidence."""

    filenames, source_text = _primary_context_text(prepared)
    primary_ids = {
        item.document_id
        for item in prepared.documents
        if item.relationship == "primary"
    }
    raw_source_text = "\n".join(
        item.text
        for item in prepared.blocks
        if item.document_id in primary_ids
    )
    cleaned_source_text = _strip_acronym_glossary_lines(raw_source_text).casefold()
    source_head = cleaned_source_text[:8_000]
    warnings: list[str] = []
    notes: list[str] = []
    document = str(doc_type or "Unknown").strip() or "Unknown"
    instrument = str(instrument_type or "Unknown").strip() or "Unknown"

    instrument = {"ipf-ddo": "IPF", "p4r": "PforR", "dpo": "DPF"}.get(
        instrument.casefold(), instrument,
    )
    if instrument.casefold() not in {"ipf", "pforr", "dpf", "unknown"}:
        instrument = "Unknown"
        warnings.append("INSTRUMENT_HINT_UNSUPPORTED")

    document_markers = (
        (r"\b(?:program document|document de programme)\b", "Program Document"),
        (r"\bprogram paper\b", "Program Paper"),
        (r"\bproject paper\b", "Project Paper"),
        (
            r"\b(?:project appraisal document|document d['’][eé]valuation de projet)\b|(?:^|[\W_])pad(?:[\W_]|$)",
            "PAD",
        ),
        (r"\b(?:project concept note|note conceptuelle de projet)\b|(?:^|[\W_])pcn(?:[\W_]|$)", "PCN"),
        (
            r"\b(?:project information document|document d['’]information sur le projet)\b|(?:^|[\W_])pid(?:[\W_]|$)",
            "PID",
        ),
    )
    filename_document_matches = [
        value for pattern, value in document_markers
        if re.search(pattern, filenames)
    ]
    source_document_matches = [
        value for pattern, value in document_markers
        if re.search(pattern, source_head)
    ]
    detected_document = "Unknown"
    if len(dict.fromkeys(filename_document_matches)) == 1:
        detected_document = filename_document_matches[0]
    elif not filename_document_matches and len(
        dict.fromkeys(source_document_matches)
    ) == 1:
        detected_document = source_document_matches[0]
    elif filename_document_matches or source_document_matches:
        document = "Unknown"
        warnings.append("DOCUMENT_ROUTE_AMBIGUOUS")
    if detected_document != "Unknown":
        if (
            document.casefold() != "unknown"
            and document.casefold() != detected_document.casefold()
        ):
            warnings.append("DOCUMENT_HINT_OVERRIDDEN")
        document = detected_document
        notes.append(f"document_marker:{document}")

    # Mid-cycle purpose takes precedence over the paper's generic cover title.
    mid_cycle = []
    for pattern, value in (
        (r"\b(?:additional financing|financement additionnel)\b|(?:^|[\W_])af(?:[\W_]|$)", "AF"),
        (r"\b(?:restructuring paper|document de restructuration|papier de restructuration)\b", "Restructuring"),
    ):
        if re.search(pattern, filenames) or re.search(pattern, source_head[:500]):
            mid_cycle.append(value)
    if len(mid_cycle) == 1:
        document = mid_cycle[0]
    elif len(mid_cycle) > 1:
        document = "Unknown"
        warnings.append("DOCUMENT_ROUTE_AMBIGUOUS")

    pforr = _context_matches(
        r"\bprogram(?:-| )for(?:-| )results(?: financing)?\b|\bpforr\b|\bp4r\b|\bprogramme\s+pour\s+les\s+r[eé]sultats\b",
        filenames,
        source_head,
    )
    dpf = _context_matches(
        r"\bdevelopment policy (?:financing|operation)\b|\bdpf\b|\bdpo\b|\bfinancement\s+(?:des|de)\s+politiques\s+de\s+d[eé]veloppement\b",
        filenames,
        source_head,
    )
    ipf = _context_matches(
        r"\binvestment project financing\b|\bipf\b|\bfinancement\s+(?:de|des)\s+projets?\s+d['’]investissement\b",
        filenames,
        source_head,
    )
    hybrid_ipf = _is_compatible_pforr_ipf_hybrid(source_head)
    structured_instruments = _structured_financing_instruments(prepared)
    detected_instrument = (
        structured_instruments[0]
        if len(structured_instruments) == 1
        and structured_instruments[0] != "Unknown"
        else "Unknown"
    )
    if len(structured_instruments) > 1:
        instrument = "Unknown"
        warnings.append("INSTRUMENT_STRUCTURED_CONFLICT")
    elif structured_instruments:
        instrument = "Unknown"
        if structured_instruments[0] == "Unknown":
            warnings.append("INSTRUMENT_STRUCTURED_UNRESOLVED")
            if not _structured_instrument_is_blank(prepared):
                # A filled but unrecognised datasheet value (e.g. a mis-read cell) is not
                # evidence against the document: accept only an instrument the whole primary
                # source names uniquely. A blank field stays fail-closed (2026-11-17).
                detected_instrument = _sole_document_instrument(source_text)
                if detected_instrument != "Unknown":
                    notes.append("instrument_structured_fallback")
    elif detected_instrument == "Unknown":
        if pforr and not dpf and (not ipf or hybrid_ipf):
            detected_instrument = "PforR"
        elif dpf and not pforr and not ipf:
            detected_instrument = "DPF"
        elif ipf and not pforr and not dpf:
            detected_instrument = "IPF"
        elif not (pforr or dpf or ipf):
            # No instrument marker within the bounded source_head window; the
            # datasheet Financing Instrument grid may have been chunked past it
            # (or dropped) during preparation. Fall back to the sole instrument
            # named across the whole primary source.
            detected_instrument = _sole_document_instrument(cleaned_source_text)
    if detected_instrument != "Unknown":
        if (
            instrument.casefold() != "unknown"
            and instrument.casefold() != detected_instrument.casefold()
        ):
            warnings.append("INSTRUMENT_HINT_OVERRIDDEN")
        instrument = detected_instrument
        notes.append(
            f"instrument_structured:{instrument}"
            if structured_instruments
            else f"instrument_marker:{instrument}"
        )
    elif not structured_instruments and sum((pforr, dpf, ipf)) > 1:
        sole_clean = _sole_document_instrument(cleaned_source_text)
        if sole_clean != "Unknown":
            instrument = sole_clean
            notes.append(f"instrument_sole_fallback:{instrument}")
        else:
            instrument = "Unknown"
            warnings.append("INSTRUMENT_ROUTE_AMBIGUOUS")

    # The user's instrument choice (review panel) resolves only what the document leaves open;
    # unique document evidence always wins (2026-11-17).
    chosen = {"ipf": "IPF", "pforr": "PforR", "dpf": "DPF"}.get(
        str(user_instrument or "").strip().casefold(), "")
    conflicting = [value for value in structured_instruments if value != "Unknown"]
    if (chosen and instrument.casefold() == "unknown" and len(conflicting) > 1
            and chosen not in conflicting):
        # A conflicting datasheet may only be settled with one of the instruments it names.
        warnings.append("INSTRUMENT_USER_CHOICE_NOT_IN_DATASHEET")
        chosen = ""
    if chosen and instrument.casefold() == "unknown":
        instrument = chosen
        warnings.append("INSTRUMENT_USER_DESIGNATED")
        notes.append(f"instrument_user_choice:{chosen}")
    elif chosen and instrument.casefold() != chosen.casefold():
        warnings.append("INSTRUMENT_USER_CHOICE_OVERRIDDEN_BY_DOCUMENT")

    # Datasheet templates list "[ ] Multiphase Programmatic Approach (MPA)" and
    # "[ ] Contingent Emergency Response Component (CERC)" on every operation; an
    # UNCHECKED box is a blank template label, not a positive signal. Drop
    # unchecked-checkbox items before the broad MPA match so a plain IPF PAD is
    # not misread as an MPA. Checked boxes ("[X] ...") and narrative current-
    # operation descriptions are preserved and still flag is_mpa below.
    deboxed_head = re.sub(r"\[\s*\]\s*[^\n\[]*", " ", source_head)
    is_mpa = _context_matches(
        r"\bmultiphase programmatic approach\b|\bmpa\b",
        filenames,
        deboxed_head,
    )
    # Concept descriptions can follow a long country context. Require a current-
    # operation statement in the body, not a reference to another project's MPA.
    if not is_mpa:
        is_mpa = bool(re.search(
            r"\b(?:the|this)\s+(?:proposed\s+)?"
            r"(?:project|operation|program|programme)\s+"
            r"(?:development\s+objective\s+of\s+|"
            r"(?:is|constitutes|forms|represents)\s+"
            r"(?:(?:the|a|an)\s+)?"
            r"(?:(?:(?:first|second|third|initial|next|\d+)\s+)?phase\s+of\s+|part\s+of\s+)?"
            r"(?:(?:the|a|an)\s+)?)"
            r"(?:mpa\b|multiphase\s+programmatic\s+approach\b)",
            source_text,
        ))
        if is_mpa:
            notes.append("mpa_marker:primary_operation_description")
    if is_mpa and instrument.casefold() == "dpf":
        warnings.append("MPA_INSTRUMENT_INCOMPATIBLE")
    if instrument.casefold() == "dpf" and document.casefold() == "pad":
        document = "Program Document"
        notes.append("document_normalized:DPF Program Document")

    country_scope = (
        "multi"
        if len(prepared.beneficiary_countries) > 1 or _context_matches(
            r"\bmulti(?:-| )country\b|\bregional (?:project|program|programme|operation|mpa)\b|"
            r"\bparticipating countries\b",
            filenames,
            source_head,
        ) or (
            is_mpa and _context_matches(
                r"\b(?:for|to|with)\s+(?:a\s+proposed\s+(?:grant|credit|loan)\s+to\s+)?"
                r"(?:the\s+)?(?:common market for eastern and southern africa|comesa|ecowas|"
                r"sadc|igad|eac|waemu|cemac)\b|"
                # Bare "regional" counts only when it is not a Bank staff title or unit
                # ("Regional Vice President", "Regional Director" sit on every PAD cover),
                # so a single-country MPA phase keeps its country bank (red-team 2026-12-31).
                r"\bregional\b(?!\s+(?:vice[- ]president|director|manager|integration|"
                r"practice|safeguards?|standards?|advisor|operations?\s+(?:manager|director)))",
                filenames,
                source_head,
            )
        )
        else "single"
    )
    if country_scope == "multi":
        warnings.append("MULTI_COUNTRY_BANK_WITHHELD")

    normalized_document = document.casefold()
    marker_preparation_regime = (
        "new_model"
        if normalized_document == "program paper"
        else "legacy_transitional"
        if normalized_document in {"pcn", "pad"}
        else "unresolved_policy_source"
    )
    preparation_regime = marker_preparation_regime
    ois_creation_date = _extract_ois_creation_date(source_head)
    if ois_creation_date is not None:
        preparation_regime = regime_router.classify_preparation_regime(
            ois_creation_date,
            instrument,
        )
        notes.append(f"ois_creation_date:{ois_creation_date.isoformat()}")
        if (
            marker_preparation_regime != "unresolved_policy_source"
            and marker_preparation_regime != preparation_regime
        ):
            warnings.append("PREPARATION_MARKER_DATE_CONFLICT")
    processing_models = set()
    if re.search(r"\bone[- ]step processing\b", source_head):
        processing_models.add("one_step")
    if re.search(r"\btwo[- ]step processing\b", source_head) or (
        re.search(r"\btechnical design\b", source_head)
        and re.search(r"\bimplementation readiness\b", source_head)
    ):
        processing_models.add("two_step")
    if re.search(r"\bone review\b", source_head) and not processing_models:
        processing_models.add("one_review")
    processing_model = (
        next(iter(processing_models)) if len(processing_models) == 1 else "unknown"
    )
    if len(processing_models) > 1:
        warnings.append("PROCESSING_MODEL_CONFLICT")
    if not processing_models and preparation_regime == "new_model":
        def rating(label: str) -> str | None:
            values = set(re.findall(
                label + r"\s*[:|]\s*(low|moderate|substantial|high)\b",
                source_head,
            ))
            return next(iter(values)) if len(values) == 1 else None

        # Only labelled project ratings are inputs; prose about risks is not a rating.
        processing_model = regime_router.classify_processing_model(
            instrument,
            rating(r"(?:overall sort(?: risk)?|sort overall(?: risk)?|overall risk)(?: rating)?"),
            rating(r"environmental and social risk(?: classification| rating)?"),
            is_af=normalized_document == "af",
            is_first_mpa_phase=bool(re.search(
                r"\bfirst (?:mpa )?phase\b|\bmpa phase (?:1|i)\b", source_head,
            )) if is_mpa else False,
            is_fmrf=bool(re.search(r"\bfmrf\b|full mutual reliance framework", source_head)),
            hybrid_ipf_component_esrc=(
                rating(r"ipf component (?:esrc|environmental and social risk)"
                       r"(?: classification| rating)?") or "unknown"
            ) if hybrid_ipf else None,
        ) if instrument.casefold() in {"ipf", "pforr", "dpf"} else "unknown"

    # Unknown MPA phase can conceal mandatory first-phase two-step processing.
    if is_mpa and not processing_models and processing_model == "one_step" and normalized_document != "af":
        if not re.search(r"\b(?:second|third|later|subsequent) phase\b|\bmpa phase [2-9]\b", source_head):
            processing_model = "unknown"

    normalized_instrument = instrument.casefold()
    if normalized_instrument in {"pforr", "p4r", "dpf", "dpo"}:
        es_regime = "INSTRUMENT_SPECIFIC"
    elif normalized_instrument == "ipf":
        if re.search(r"\b(?:op|bp)\s*4\.03\b", source_text):
            es_regime = "PERFORMANCE_STANDARDS_OP_BP_4_03"
        elif re.search(r"\b(?:safeguard policies|op 4\.01|bp 4\.01)\b", source_text):
            if re.search(r"\b(?:esf|esrs|escp|environmental and social framework)\b", source_text):
                es_regime = "UNRESOLVED"
                warnings.append("ES_REGIME_CONFLICT")
            else:
                es_regime = "LEGACY_SAFEGUARDS"
        elif re.search(
            r"\b(?:esf|esrs|escp|environmental and social framework)\b",
            source_text,
        ):
            es_regime = "ESF_ESS1_TO_ESS10"
        else:
            # AF can retain a parent's safeguards: require explicit E&S evidence.
            es_regime = regime_router.classify_es_regime(
                instrument, preparation_regime=preparation_regime,
                ois_creation_date=ois_creation_date,
            ) if normalized_document not in {"af", "restructuring"} else "UNRESOLVED"
    else:
        es_regime = "UNRESOLVED"

    if normalized_document == "unknown":
        warnings.append("DOCUMENT_ROUTE_UNRESOLVED")
    if normalized_instrument == "unknown":
        warnings.append("INSTRUMENT_ROUTE_UNRESOLVED")
    if is_mpa and normalized_instrument == "unknown":
        warnings.append("MPA_BASE_INSTRUMENT_UNRESOLVED")

    return VerifiedOperationContext(
        document_type=document,
        instrument_type="DPF" if normalized_instrument == "dpo" else instrument,
        country_scope=country_scope,
        is_mpa=is_mpa,
        has_ipf_component=hybrid_ipf,
        preparation_regime=preparation_regime,
        processing_model=processing_model,
        es_regime=es_regime,
        warning_codes=tuple(dict.fromkeys(warnings)),
        evidence_notes=tuple(dict.fromkeys(notes)),
    )


def resolve_verified_document_context(
    prepared: PreparedClimateSources,
    *,
    doc_type: str,
    instrument_type: str,
) -> tuple[str, str]:
    """Resolve missing routing context from explicit primary-source markers."""

    context = resolve_verified_operation_context(
        prepared,
        doc_type=doc_type,
        instrument_type=instrument_type,
    )
    return context.document_type, context.instrument_type


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _chunks(text: str, size: int) -> list[str]:
    """Keep logical paragraphs intact while bounding over-large blocks."""

    result: list[str] = []
    paragraphs = re.split(r"\n\s*\n", text)
    for raw in paragraphs:
        value = normalize_block_text(raw)
        while value:
            if len(value) <= size:
                result.append(value)
                break
            window = value[: size + 1]
            sentence_cuts = [
                match.end()
                for match in re.finditer(r"[.!?](?=\s)", window)
            ]
            cut = sentence_cuts[-1] if sentence_cuts else 0
            if cut < max(80, size // 3):
                cut = value.rfind(" ", 0, size + 1)
            if cut < max(80, size // 3):
                cut = size
            result.append(value[:cut].strip())
            value = value[cut:].strip()
    return [item for item in result if item]


def _priority(block: SourceBlock) -> tuple[int, int]:
    lowered = block.text.casefold()
    score = sum(1 for term in _OPERATIONAL_TERMS if term in lowered)
    index = block.paragraph_index if block.paragraph_index is not None else 10**9
    return (-score, index)


def _bounded_blocks(
    blocks: list[SourceBlock],
    maximum_chars: int,
) -> tuple[tuple[SourceBlock, ...], bool]:
    if sum(len(item.text) for item in blocks) <= maximum_chars:
        return tuple(blocks), False

    # Reserve ~15% of the character budget for early document blocks (Part I
    # Strategic / Country Context) so macro, conflict, climate-history, and
    # institutional baseline paragraphs are not evicted on large PADs.
    context_reserve = int(maximum_chars * 0.15)
    selected: list[SourceBlock] = []
    selected_ids: set[str] = set()
    remaining = maximum_chars
    context_used = 0
    for block in blocks:
        length = len(block.text)
        if context_used + length <= context_reserve and length <= remaining:
            selected.append(block)
            selected_ids.add(block.block_id)
            remaining -= length
            context_used += length
        elif context_used > 0:
            break

    for block in sorted(blocks, key=_priority):
        if block.block_id in selected_ids:
            continue
        length = len(block.text)
        if length <= remaining:
            selected.append(block)
            selected_ids.add(block.block_id)
            remaining -= length
    ordered = tuple(item for item in blocks if item.block_id in selected_ids)
    return ordered, True


def _structured_field_records(part: dict) -> list[dict[str, object]]:
    """Normalize the bounded app DOCX sidecar without trusting arbitrary shapes."""
    values = part.get("structured_fields")
    if not isinstance(values, list):
        return []
    records: list[dict[str, object]] = []
    for item in values[:256]:
        if not isinstance(item, dict):
            continue
        field_name = str(item.get("field_name") or "").strip()
        if not field_name:
            continue
        raw_value = item.get("field_value")
        field_value = "" if raw_value is None else str(raw_value)
        location = str(item.get("location") or "").strip()
        paragraph_index = item.get("paragraph_index")
        if not isinstance(paragraph_index, int) or isinstance(paragraph_index, bool):
            paragraph_index = None
        coordinates = item.get("table_coordinates")
        if isinstance(coordinates, (list, tuple)) and all(
            isinstance(value, int) and not isinstance(value, bool)
            for value in coordinates
        ):
            table_coordinates = tuple(coordinates)
        else:
            table_coordinates = None
        records.append({
            "field_name": field_name[:256],
            "field_value": field_value[:4000],
            "location": location[:256],
            "paragraph_index": paragraph_index,
            "table_coordinates": table_coordinates,
        })
    return records

def prepare_verified_sources(
    doc_parts: object,
    *,
    maximum_chars: int = DEFAULT_MAXIMUM_SOURCE_CHARS,
) -> PreparedClimateSources:
    """Create stable, bounded project-fact sources from extracted uploads."""

    if maximum_chars < 1:
        raise ValueError("maximum_chars must be positive")
    documents: list[SourceDocument] = []
    blocks: list[SourceBlock] = []
    structured_fields: list[SourceBlock] = []
    parts = doc_parts if isinstance(doc_parts, list) else []
    block_size = min(_BLOCK_CHARS, maximum_chars)
    primary_count = sum(
        1
        for item in parts
        if isinstance(item, dict)
        and str(item.get("label") or "").strip().upper() == "PROJECT DOCUMENT"
        and str(item.get("raw_text") or "").strip()
    )
    warnings: list[str] = []
    beneficiary_countries: tuple[str, ...] = ()
    if primary_count > 1:
        warnings.append("PRIMARY_DOCUMENT_PRECEDENCE_UNRESOLVED")
    elif primary_count == 1:
        warnings.append("PRIMARY_APPLICABILITY_USER_DESIGNATED")

    for position, part in enumerate(parts):
        if not isinstance(part, dict):
            continue
        label = str(part.get("label") or "").strip().upper()
        if label not in _ALLOWED_LABELS:
            continue
        raw_text = str(part.get("raw_text") or "")
        if not raw_text.strip():
            continue
        filename = str(part.get("name") or f"upload-{position + 1}").strip()
        digest = _sha256(raw_text)
        identity = _sha256(f"{position}|{label}|{filename}|{digest}")[:16]
        document_id = f"DOC-{identity}"
        is_primary = label == "PROJECT DOCUMENT"
        controls_facts = is_primary and primary_count == 1
        document = SourceDocument(
            document_id=document_id,
            filename=filename,
            sha256=digest,
            applicability=(
                DocumentApplicability.PARTIAL
                if controls_facts
                else DocumentApplicability.UNRESOLVED
            ),
            relationship="primary" if is_primary else "package",
            version_status=(
                "user_designated" if controls_facts else "unresolved"
            ),
            operation_match=(
                "user_designated" if controls_facts else "unresolved"
            ),
            document_type=(
                "project_document_upload" if controls_facts else "unresolved"
            ),
        )
        documents.append(document)
        if not controls_facts:
            if not is_primary:
                warnings.append("PACKAGE_FACT_AUTHORITY_WITHHELD")
            continue
        beneficiary_countries = extract_beneficiary_countries(raw_text)
        for paragraph_index, text in enumerate(_chunks(raw_text, block_size)):
            normalized_hash = _sha256(
                f"{document_id}|p:{paragraph_index}|{text}"
            )
            blocks.append(SourceBlock(
                block_id=f"{document_id}-B-{normalized_hash[:12]}",
                document_id=document_id,
                text=text,
                normalized_hash=normalized_hash,
                heading_path=(),
                paragraph_index=paragraph_index,
            ))
        records = _structured_field_records(part)
        if not any(
            str(field["field_name"]).casefold()
            in {"financing instrument", "instrument de financement"}
            for field in records
        ):
            grid_instrument = _extract_datasheet_grid_instrument(raw_text[:25_000])
            if grid_instrument:
                records.append({
                    "field_name": "Financing Instrument",
                    "field_value": grid_instrument,
                    "location": "datasheet:financing_instrument",
                    "paragraph_index": None,
                    "table_coordinates": None,
                })
        seen_structured_blocks: set[str] = set()
        for field_index, field in enumerate(records):
            field_name = str(field["field_name"])
            field_value = str(field["field_value"])
            field_text = (
                f"{field_name}: {field_value}"
                if field_value
                else field_name
            )
            location = str(field["location"] or f"structured:{field_index}")
            normalized_hash = _sha256(
                f"{document_id}|{location}|{field_name}|{field_value}"
            )
            block_id = f"{document_id}-B-{normalized_hash[:12]}"
            if block_id in seen_structured_blocks:
                continue
            seen_structured_blocks.add(block_id)
            structured_fields.append(SourceBlock(
                block_id=block_id,
                document_id=document_id,
                text=field_text,
                normalized_hash=normalized_hash,
                heading_path=(),
                paragraph_index=field["paragraph_index"],
                table_coordinates=field["table_coordinates"],
                field_name=field_name,
                field_value=field_value,
            ))
    bounded, was_bounded = _bounded_blocks(blocks, maximum_chars)
    if was_bounded:
        warnings.append("SOURCE_BLOCKS_BOUNDED")
    return PreparedClimateSources(
        documents=tuple(documents),
        blocks=bounded,
        warning_codes=tuple(dict.fromkeys(warnings)),
        structured_fields=tuple(structured_fields),
        beneficiary_countries=beneficiary_countries,
    )


def _uploaded_context_evidence(
    doc_parts: object,
    *,
    maximum_chars: int = DEFAULT_MAXIMUM_CONTEXT_CHARS,
) -> tuple[ContextEvidenceRef, ...]:
    """Keep uploaded context useful without granting project-fact authority."""

    candidates: list[tuple[int, int, ContextEvidenceRef]] = []
    parts = doc_parts if isinstance(doc_parts, list) else []
    for position, part in enumerate(parts):
        if not isinstance(part, dict):
            continue
        if str(part.get("label") or "").strip().upper() != "CONTEXT DOCUMENT":
            continue
        raw_text = str(part.get("raw_text") or "")
        if not raw_text.strip():
            continue
        filename = str(part.get("name") or f"context-{position + 1}").strip()
        document_id = _sha256(f"{position}|{filename}|{_sha256(raw_text)}")[:16]
        for block_index, text in enumerate(_chunks(raw_text, _BLOCK_CHARS)):
            lowered = text.casefold()
            score = sum(1 for term in _OPERATIONAL_TERMS if term in lowered)
            block_id = _sha256(
                f"{document_id}|context:{block_index}|{text}"
            )[:16]
            candidates.append((
                -score,
                block_index,
                ContextEvidenceRef(
                    evidence_id=f"CE-UPLOAD-{block_id}",
                    evidence_class="country",
                    scope="unresolved",
                    statement=text,
                    source_ref=(
                        f"upload-context:{document_id}:{block_index}:{filename}"
                    ),
                    confidence="low",
                    source_kind="uploaded_context",
                    context_class="uploaded_context",
                ),
            ))

    selected: list[ContextEvidenceRef] = []
    remaining = maximum_chars
    for _, _, evidence in sorted(candidates, key=lambda item: (item[0], item[1])):
        if len(evidence.statement) <= remaining:
            selected.append(evidence)
            remaining -= len(evidence.statement)
    return tuple(selected)



class ClimateReaderIntegrityError(ValueError):
    """Carry a completed result for caller-only inspection, never publication."""

    def __init__(self, message: str, *, assessment: dict[str, object],
                 reason_codes: tuple[str, ...]) -> None:
        # Keep raw project/review text out of exception messages and server logs.
        super().__init__(message)
        self.diagnostic_payload = {"diagnostic_only": True, "assessment": assessment,
                                   "reason_codes": list(reason_codes)}


def run_verified_from_doc_parts(
    *,
    doc_parts: object,
    climate_grounding: object,
    clients: PipelineClients,
    run_id: str,
    cancel_event: object | None = None,
    doc_type: str = "Unknown",
    instrument_type: str = "Unknown",
    operation_context: VerifiedOperationContext | None = None,
    wall_clock_seconds: int = 14 * 60,
    extra_context_evidence: Iterable[ContextEvidenceRef] = (),
) -> dict[str, object]:
    """Run verified-v2 from the final extraction and grounding contracts."""

    prepared = prepare_verified_sources(doc_parts)
    operation_context = operation_context or resolve_verified_operation_context(
        prepared,
        doc_type=doc_type,
        instrument_type=instrument_type,
    )
    doc_type = operation_context.document_type
    instrument_type = operation_context.instrument_type
    operation_record = operation_context.as_record()
    context = list(adapt_grounding_evidence(climate_grounding))
    context.extend(_uploaded_context_evidence(doc_parts))
    if extra_context_evidence:
        context.extend(extra_context_evidence)
    grounding = climate_grounding if isinstance(climate_grounding, dict) else {}
    assessment = run_verified_climate_pipeline(
        source_documents=list(prepared.documents),
        source_blocks=list(prepared.blocks),
        context_evidence=context,
        clients=clients,
        bank_release_id=str(grounding.get("content_version") or "") or None,
        run_id=run_id,
        cancel_event=cancel_event,
        wall_clock_seconds=wall_clock_seconds,
        doc_type=doc_type,
        instrument_type=instrument_type,
        operation_context=operation_record,
    )
    assessment.setdefault("operation_context", operation_record)
    # Build from the same JSON values that exports and saved sessions receive.
    assessment = json.loads(json.dumps(assessment, ensure_ascii=False, allow_nan=False))
    normalized = normalize_climate_assessment(assessment)
    reader = build_reader_model(normalized)
    reader_issues = validate_reader_model(reader)
    # Project the evidence trail from the raw verified assessment (the pipeline's
    # canonical output with facts/analysis/diagnostics), not `normalized`, so the
    # trail never depends on the general normalizer's shape. Attached AFTER
    # validation so it can never affect the reader-integrity gate.
    attach_provenance(reader, assessment)
    if reader_issues:
        detail_suffix = ""
        if "EXECUTIVE_LENGTH_INVALID" in reader_issues:
            executive_words = len(
                str(reader.get("executive_readout") or "").split()
            )
            detail_suffix = f"; executive_words={executive_words}"
        raise ClimateReaderIntegrityError(
            "READER_INTEGRITY: " + ", ".join(reader_issues) + detail_suffix,
            assessment=normalized, reason_codes=reader_issues,
        )
    return {
        "assessment": normalized,
        "reader": reader,
        "source_warnings": list(dict.fromkeys(
            prepared.warning_codes + operation_context.warning_codes
        )),
    }
