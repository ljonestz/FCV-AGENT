# FCV Project Screener Production Readiness Hardening (December 2026)

Date: 2026-12-06
Branch: `feat/readout-exec-summary-restructure`
Scope: Render/Posit pilot application (`FCV-AGENT`). The internal ITS API repository (`WBG\FCV-RISK-PYTHON-API`) was intentionally left untouched; contract and presentation parity notes for ITS adoption are logged separately.

---

## 1. Definition of Production-Ready for This Phase

For this pilot and stakeholder-testing milestone, production readiness covers application correctness, security hygiene, concurrency reliability, French-input support, and output polish on hosted pilot infrastructure:

- **Application-owned (completed in this branch):**
  - Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`) and `Cache-Control: no-store` on `/api/*`.
  - Classification pre-gate (`detect_classification`) on `/api/detect-document-type` prior to any LLM call, plus synchronous HTTP 400 validation via `_json_dict()` and sanitized error responses.
  - DOM XSS hardening (`'` escaped in `esc()`, DOM-safe chip rendering, `esc()` in error callouts, `https?://` enforcement on external links) and shared XML-control-character stripping (`strip_xml_illegal`) across document extractors and Word builders.
  - Lifecycle, processing-regime, and editorial polish across both Normal and Climate routes, plus French-language package intake producing English outputs and exports.
- **Enterprise-owned by ITS on target production infrastructure (out of scope for this branch):**
  - Azure Entra ID authentication, FastAPI service hosting, durable PostgreSQL/Redis session and feedback persistence, and VNet-enforced outbound egress controls.

---

## 2. Summary of Changes Delivered

### Wave 1A-1B: Output Polish, Grounding & Parity
- Moved model-fallback notices (`model_fallback_notice`) out of reader-facing HTML and Word exports into session/telemetry metadata (`stageDdState`, structured logs tagged with `assessment_id`, and feedback context).
- Restored single-occurrence `Implementation note` / grey-box labels, positioned the Retrospective banner at the top of Word exports with neutral wording, standardized the `Potential gaps` heading across routes, and removed redundant Annex C basis repetition.
- Updated `country_programme_context.py` so current search-backed CPF summaries supersede expired WDS baselines cleanly and date ranges use hyphens consistently.
- Fixed whole-fact PCU actor normalization, compound finding ID strip leftovers (`PF-037/038`), unsupported Subcomponent number stripping, acronym-glossary false ambiguities during instrument resolution, Why/What priority paragraph splitting, conditional rating bolding, checklist internal-name scrubbing, and aligned static HTML rendering.

### Wave 1C: Lifecycle Calibration, Chunked Distillation & French Intake
- Added `Project Paper` and `Program Paper` document-type detection, `approval_date_status` (`actual | planned | unknown`) inside `%%%TEMPORAL_CONTEXT_START/END%%%` (suppressing Retrospective banners on planned/new-model documents), and two-step regime tracking (`processing_route`, `td_review_held`, `ir_review_held`) distinguishing `Technical Design Review` vs `Implementation Readiness Review`.
- Replaced single-snippet 24k truncation in `fcv_distillation.py` with paragraph/heading chunking (`CHUNK_TARGET_CHARS=20_000`, `MAX_CHUNKS_PER_DOC=15` relevance-scored chunks), parallel Haiku map workers, Haiku/deterministic reduction, `DISTILL_TIMEOUT_SECONDS=90`, safe block-text extraction (`_extract_response_text`), and browser `partial_reads` / `overflow` coverage banners.
- Added French document/classification markings, French instrument/glossary detection, francophone demonyms and country-pair exclusions in `live_source_policy.py`, English-output instructions across Stages 1-3, distillation, and Climate prompts, and landing intake guidance.

### Wave 2 & Post-Validation Fixes
- Added pre-gate classification check on `/api/detect-document-type`, removed legacy `static/admin.html`, refreshed `README.md`, added thread-safe locks (`_research_cache_lock`, `_client_lock`), pruned rate-limit buckets, guarded streaming keepalives on auxiliary routes, and hardened SSE `[DONE]` / immediate-break handling (`runStage`, `doFollowOn`, `loadDeeperTab`).
- Fixed `_stageTimeoutId` block scoping outside `runStage`'s `try` block so Step-by-Step mode clears `busy=false` reliably behind reverse proxies.
- Extracted explicit PDF Datasheet `Financing Instrument` rows (`raw_text[:25_000]`) before `_bounded_blocks` prioritization drops low-keyword pages, resolved multi-line PDF grid headers, eliminated double DOCX extraction in `/api/detect-document-type`, and enabled multi-process scaling in `scripts/20261202_deploy_posit.py` (`max_processes=4`, `max_conns_per_process=2`, `load_factor=0.5`).
- Expanded `_DESIGN_PRIMARY_ALLOW_MARKERS` to preserve Executive Summaries on `Project Paper`, `Program Paper`, two-step new-model, and `"When to address"` outputs; added `remapPriorityRefs()` in `static/fcv_readout.js` so `Priority N` references stay synchronized with severity sorting; and stripped unparenthesized `DOC-...` block IDs from verify notes in the browser DOM.

---

## 3. Verification Summary

- **Offline automated checks:** Syntax checks (`ruff check --select E9 .`, `node --check static/fcv_readout.js`), targeted regression suites (`test_fcv_readout.py`, `test_readiness_hardening_20261206.py`, `test_review_stage.py`, `test_climate_verified_runtime.py`, `test_climate_workflow_contract.py`, `test_classification_gate.py`, `test_fcv_distillation.py`, `test_posit_bundle.py`), and saved-session Node/Python replays for executive summary retention, priority cross-reference remapping, and verify-note cleanup.
- **Live QA & two-reviewer gate:** End-to-end validation across 10 WBG packages (Climate-FCV IPFs, Standard IPFs including new-model `Project Paper` and planned PADs with secondary RRA/CPF distillation, DPO `Program Paper`, MPA `Program Paper`, `Restructuring`, `AF` in Step-by-Step + Follow-on mode, and pure French SEP -> English output), deterministic leak/cross-tab scanning, Word COM visual page inspection, and parallel independent FCV-domain and security red-team reviews before final branch push.
