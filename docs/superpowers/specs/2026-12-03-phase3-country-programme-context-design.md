# Phase 3 Design Spec: Automatic World Bank Country Programme & Portfolio Context (Posit Connect)

**Date:** 2026-12-03
**Branch:** `feat/phase3-country-programme-context`
**Target deployment:** World Bank Posit Connect QA (`FCV_INTERNAL_CONTEXT_ENABLED=1`)

## 1. Purpose

On the internal Posit Connect deployment, supplement Stage 1 context with:
1. The country's current World Bank Group strategic engagement basis (latest Country Partnership Framework / Country Engagement Note and Performance & Learning Review).
2. Recent same-country portfolio operations (PADs and ICRs with lessons-learned abstracts), prioritizing matching sectors.
3. Cross-country FCV peer lessons in the same sector as illustrative operational ideas.

## 2. Scope & Architecture (Layer 1 + Pluggable Provider Interface)

Internal mAI search endpoints (`conversationalai/platform/api/dnr/`, `conversationalai/platform/chat`) require Application Client Credentials + an APIM subscription key that Posit's OAuth integration does not supply, and no Operations/CPF MCP server exists yet in the WBG MCP Registry. Phase 3 therefore ships **Layer 1** behind a clean Flask-agnostic `CountryContextProvider` protocol in `country_programme_context.py`:

- **Source A — Public World Bank Documents & Reports API (`https://search.worldbank.org/api/v2/wds`)**:
  - Uses **`count_exact=<Country>`** (never `cntry=`, which WDS silently ignores).
  - Explicitly uses public root CAs (`certifi.where()` / default `verify=True`), avoiding failures when `SSL_CERT_FILE` is pinned to an internal WBG-only root PEM for Posit/mAI.
  - Strict 10s connect / 15s read timeout, fail-open, 24h in-memory TTL cache.
  - **Query A (CPF/CEN + PLR):** skipped if the user already uploaded a CPF/CEN/PLR as a `CONTEXT DOCUMENT`. Selects latest non-dropped 1 CPF/CEN + 1 PLR.
  - **Query B (Portfolio PADs/ICRs):** fetches up to 20 recent PADs/ICRs, scores by allowlisted sector keyword match + non-empty ICR abstract, and selects up to 4 (preferring up to 2 ICRs + 2 PADs). Uses metadata + abstracts only (no `txturl` full-text scraping, no extra LLM distillation pass).
- **Source B — 2 Guarded `mai_search` Public Queries** (when `llm_provider() == "mai"`):
  1. `"{country} World Bank Country Partnership Framework FY pillars {year}"` (skipped if user uploaded a CPF/CEN) — summarizes pillars and detects whether public results reference a newer FY than WDS returned.
  2. `"World Bank {sector} project lessons learned fragile conflict affected ICR IEG"` — surfaces cross-country FCV peer lessons, explicitly labelled *"Cross-country FCV peer lessons — illustrative only, verify local fit."*
  - Both queries pass `fcv_external_query.check_external_query(...)` and emit `[ExternalQuery]` logs.

## 3. Edge Cases, Staleness & Privacy Invariants

- **Zero-leakage invariant:** Uploaded document text, P-numbers, project titles, and filenames NEVER enter any WDS parameter or `mai_search` query. Only canonical allowlisted country (`_resolve_country`), allowlisted sector (`SECTOR_ALLOWLIST`), and fixed WDS document types are permitted.
- **Uploaded document overlap:** When `detect_uploaded_cpf(doc_parts)` detects a CPF/CEN/PLR in `CONTEXT DOCUMENT` uploads, WDS CPF/PLR fetch and mAI CPF query are skipped (`cpf_basis = "Uploaded by user (context document)"`), while same-country PADs/ICRs and peer lessons still run. Uploaded documents always take precedence.
- **Multi-country & unknown scope:** Unknown/global skips retrieval. Multi-country projects cap to metadata-only summaries for up to 3 resolved allowlisted countries.
- **Staleness & freshness checks:**
  - CPFs/CENs/PLRs older than **8 years** are dropped.
  - CPFs/CENs/PLRs older than **5 years** or whose parsed `FY` end year precedes the current World Bank fiscal year are flagged `is_stale=True` with *"Historical/expired — verify current WBG engagement status."*
  - If the mAI CPF query references a newer `FY` end year than WDS's latest CPF, a freshness warning is attached.
- **Pluggable classification floor:** `ProgrammeRecord.classification_level` and `ProgrammeContextBundle.min_classification_level` default to `""` for public Layer 1 records and can raise the Stage 1 emitted `classification_level` floor when future internal providers return `official_use` or `confidential` records.

## 4. Pipeline Integration & Provenance

- **Concurrency & latency:** Runs concurrently inside `_iter_stage1_research(...)` (`ThreadPoolExecutor(max_workers=3)`), bounded by Stage 1's 150s budget. Failures are fail-open and logged via document-free `[CountryContext]` JSON telemetry.
- **Normal FCV (Design & Implementation):** Formatted into a dedicated `--- WORLD BANK COUNTRY PROGRAMME & PORTFOLIO CONTEXT ---` block in Stage 1 `content_parts` (both `/api/run-stage` and `/api/run-express`). Zero changes to Stage 3 priority JSON or delimiter schemas.
- **Climate-FCV verified pipeline:** Compact subset (<= 2,500 chars: CPF/CEN basis + top portfolio PAD/ICR & peer entries) adapted into `ContextEvidenceRef` records and passed into `run_verified_from_doc_parts(..., extra_context_evidence=...)`.
- **UI & Readout provenance:**
  - Gated by `FCV_INTERNAL_CONTEXT_ENABLED` (exposed on `/health` and `/api/sector-lenses` as `internal_context_enabled`).
  - On Posit (`internal_context_enabled: true`), renders a default-ON opt-out checkbox (`#programme-context-opt`) on the upload screen. Hidden elsewhere.
  - Explicit CPF/CEN basis citation and freshness note appear in Stage 3 **Limitations** and clickable links appear inside Stage 3 **"Background research and sources"** (no new top-level Executive Summary banner).
