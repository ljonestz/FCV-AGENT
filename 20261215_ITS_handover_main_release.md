# FCV Project Screener: main release handover to the ITS team (15 December 2026)

**Target release:** [`main`](https://github.com/ljonestz/FCV-AGENT) at merge commit `b1808d6` ([PR #122](https://github.com/ljonestz/FCV-AGENT/pull/122)), which consolidates PRs #120, #121, and #122 and matches the live internal Posit Connect build `0f8757b83626` (`https://datanalytics-int.worldbank.org/fcv-screener/`).

**This note supersedes `20261028_ITS_handover_main_release.md` and builds directly on the 8 December 2026 handover (`5d15a96`), adding the Snapshot 2+3 redesign, Priority Points Annex D, and two-box landing intake now merged onto `main`.** Nothing was changed in the ITS repository (`FCV-RISK-PYTHON-API`); only the ITS team edits it.

## 1. Baselines and port range

- **`main` (`b1808d6`, 15 December 2026):** Now includes the readout restructure (PR #120), OPCS currency cross-check and CodeQL linear-scan fixes (PR #121), and the Snapshot 2+3 redesign plus intake split (PR #122, branch head `0f8757b`).
- **Prior `main` baseline (`a83ed0c`):** Held PRs #102 to #119 (through the 18 November release, Posit Connect migration, official-use gate, feedback pill, and `country_programme_context.py`). The delta since 8 December is `a83ed0c..b1808d6`; if ITS is still behind 28 October (`0a2ae95` / PR #90), also review `20261028_ITS_handover_main_release.md` and the 18 November handover.
- **Hosting:** Posit Connect (`https://datanalytics-int.worldbank.org/fcv-screener/`) is the active internal reference deployment. Render (`fcv-agent.onrender.com`) is kept only as a legacy test service.

## 2. Summary of changes on `main` (`a83ed0c..b1808d6`)

**Five groups of change matter to ITS:**

1. **July 2026 OPCS operating model throughout:** New-model operations (OIS created on or after 18 April 2026) get Project Paper or Program Paper wording, one-step or two-step gates, and the One Review, Technical Design Review, or Implementation Readiness Review in every place the note names a gate or deadline. Legacy operations keep PAD, Concept Review, and Decision Review. Policy and procedure citations match the live OPCS library as of 7 December 2026 (DPF Policy OPS5.02-POL.121, PforR Policy OPS5.04-POL.126, Paragraph 12 under OPS5.03-PROC.284 for legacy operations only).
2. **Stage 3 do-no-harm rules and applicability ban:** Two new prompt blocks govern suggested text (beneficiary lists, survivor contact, displacement and affiliation data, security assessments, allegations against security personnel) and forbid claiming that a policy applies. A deterministic post-check adds a `[Verify before sharing: ...]` note wherever generated prose still trips one of those rules, on both routes.
3. **Readout restructure and 2+3 Snapshot redesign:** Each route renders an Executive summary tab and a Detailed note tab, a canonical blue `Snapshot` box (`2+3` sentences, ~120-145 words) shared across Executive summary and `01 Overall Assessment`, a seven-row due-diligence checklist, a three-item watch list, and a close naming the upcoming review. Word exports follow the same order with Annexes A-D (`Annex D. Responses to Your Priority Points` when review comments are supplied).
4. **Two-box landing intake split (frontend-only):** The intake splits optional context into `#user-context` (framing) and `#review-comments` (comments/questions to address), collapses optional settings by default, and preserves existing backend `priority_questions` contracts.
5. **Silent failures, parallel distillation, and CodeQL fixes:** Fixed lifecycle label validation that dropped the executive summary, raised Stage 1 `STAGE_MAX_TOKENS[1]` from 8,000 to 16,000, replaced 28 polynomial-time regular expressions with linear scans (CodeQL green), and added chunked parallel distillation (`fcv_distillation.py`) with French-input to English-output support.

**Stage 3 JSON backward compatibility:** All existing Stage 3 JSON fields remain intact. New fields are optional and additive (`concise_readout.summary`, `before_review`, `review_close`, seven-row `dd_checklist`, and climate done fields `climate_readout`, `watch_list`, and `protection_notes`). One delimiter block gains an optional line (`mpa_phase_instrument` in the regime block).

## 3. What ITS should mirror vs keep ITS-specific

"Shared" means prompt text, delimiter schemas, Stage 3 JSON, routes, or the knowledge base as defined in `FCV_BUILD_PARITY.md`. Items marked "Climate" apply only if ITS runs the Climate-FCV verified pipeline (`sector_lenses/climate_verified_*`).

| # | Change | Surface | Priority for ITS |
|---|---|---|---|
| 1 | Do-no-harm and policy-applicability rules in Stage 3 prompt | Shared prompt | High |
| 2 | Protection and applicability post-check (`_PROTECTION_CHECKS`) | Shared logic | High |
| 3 | New-model gate labels, `td_review_held` timing map, and procedure citations | Shared prompt and logic | High |
| 4 | Knowledge-base currency (policy citations, PforR/DPF wording, security entry) | Shared knowledge base | High |
| 5 | Instrument vocabulary bans and scrub targets (DPF, PforR) | Shared logic | High |
| 6 | Lifecycle label check (`_DESIGN_PRIMARY_ALLOW_MARKERS` linear match) | Shared validation | High |
| 7 | Stage 1 output cap 8k to 16k (`STAGE_MAX_TOKENS[1]`) | Shared budget | High if ITS uses 8k with thinking on |
| 8 | MPA phase routing for the E&S regime (`mpa_phase_instrument`) | Delimiter line and logic | Medium |
| 9 | Executive summary fields, before-review block, and readout restructure | Optional JSON fields, prompt, display | Optional product feature |
| 10 | Seven-row due-diligence checklist and three-item watch list | Shared schema and prompt | Medium if ITS shows the checklist |
| 11 | Document-type and approval-status parsing (`Project Paper`, `Program Paper`) | Shared prompt and parser | Medium |
| 12 | Sector context parsing and secondary-knowledge selection | Shared extractor | Medium |
| 13 | Regular expressions rewritten for linear time (28 patterns) | Shared logic | Medium if ITS shares the helpers |
| 14 | Climate-FCV verified pipeline: protection notes, readout fields, drafting voice | Climate | High if ITS runs Climate pipeline |
| 15 | Sector mechanism cards (`SECTOR_CARDS_ENABLED`) | New package, optional | Optional feature |
| 16 | Posit-only features (feedback, classification gate, `country_programme_context.py`, mAI) | Hosting | Do not copy (ITS has own equivalents) |
| 17 | Snapshot 2+3 editorial rules, canonical `Snapshot` box, Priority Points Annex D, two-box intake | Shared prompt + presentation | High on `fcv_snapshot_rules.py` / prompt text; optional on UI |

## 4. Technical details for Items 1 to 17

### 1. Do-no-harm and policy-applicability rules (shared prompt)
Stage 3 (`DEFAULT_PROMPTS["3"]` and the express Stage 3 template) adds two blocks after `EXISTING-CONTROL RECONCILIATION`, grounded in the ESF and the Good Practice Note on security personnel (October 2018):
- **`PROTECTION AND DO-NO-HARM IN SUGGESTED TEXT`:** Forbids publishing beneficiary name lists in conflict-affected areas (use criteria and aggregate numbers); keeps SEA/SH monitoring focused on system functioning without reviewing cases or contacting survivors (only a qualified GBV/SEA specialist speaks with survivors); restricts recording displacement, return, ethnic, religious, clan, or political status without data-protection safeguards; avoids disclosing full security assessments; ensures borrower-led review/reporting of allegations against security personnel with neutral investigation; and requires anonymous grievance intake.
- **`POLICY APPLICABILITY IS NOT YOURS TO DECIDE`:** Notes may state that a policy, exception, or flexibility appears relevant and who confirms it (OPCS, Legal, or country team), never that it applies, is triggered, or that the project is eligible.
- **Stage 2:** Each Do No Harm block (design and implementation) adds one do-no-harm sentence.

### 2. Protection and applicability post-check (shared logic)
`_PROTECTION_CHECKS` and `_add_protection_notes` in `app.py` append `[Verify before sharing: ...]` notes using linear substring matching (six protection checks plus `_APPLICABILITY_POLICIES` / `_APPLICABILITY_VERBS`). Notes attach to `suggested_language` when present, otherwise to `recommendation` (idempotent across reruns). Browser views group them under "Points to verify before sharing"; normal-route Word keeps them inline and highlighted. Tests: `tests/test_protection_rules.py`, `tests/test_opcs_review_followups.py`.

### 3. New-model gate labels, timing, and procedure citations
Every gate and deadline reference is regime-aware while preserving legacy output:
- `build_concise_lifecycle_context` uses "Resolve before the One Review / Technical Design Review / Implementation Readiness Review" and "Do not defer" for new-model operations (never Decision Review).
- `regime_router.resolve_action_timing(raw, regime, instrument, processing_model)` maps `required-before-appraisal` and TD/IR values to `before-One-Review` on one-step operations (DPF keeps `next-series`). When `td_review_held: true` on a two-step operation, TD-review deadlines move to `before-IR` (`extract_priorities` takes `td_review_held`).
- `build_regime_header` cites procedures by instrument (`OPS5.03-PROC.281/.282` IPF, `OPS5.04-PROC.126/.125` PforR, `OPS5.02-PROC.113` DPF).
- `review_stage.py` `next_review_label` and `_HORIZON_VARIANTS` / `_DEFERRAL_HOLDERS` keep horizons instrument-aware (DPFs exclude MTR/ESCP; PforRs name Program Action Plan, DLIs, ESSA, and Fiduciary Systems Assessment).

### 4 to 8. Knowledge base, vocabulary, lifecycle allow-list, Stage 1 cap, MPA routing
- **Knowledge base (`background_docs.py`):** Updated 7 December 2026 against the live OPCS library (`tests/test_opcs_currency.py`, `docs/20261207_opcs-currency-implementation-handover.md`). ITS holds the PPF corpus and should verify each citation against it directly.
- **Instrument vocabulary:** PforR and DPO ban ESRS, ESIA, ESMP, ESMF, RAP, LMP, ESRC, and CERC; DPO also bans PAD, Project Paper, DLI, "Mid-Term Review", and "MTR". Scrubbing maps DPF Mid-Term Review to "the next Implementation Status and Results Report (ISR)" and SEP to ESSA/Program Document consultation arrangements; `_scrub_with_determiner` avoids doubled articles.
- **Lifecycle allow-list:** `_DESIGN_PRIMARY_ALLOW_MARKERS` accepts new-model gate labels and prompt design labels using linear `_lifecycle_label_key` matching.
- **Stage 1 cap:** `STAGE_MAX_TOKENS[1]` raised from `8,000` to `16,000` to avoid cutting off `%%%CONTEXT_FLAGS%%%` when thinking is enabled.
- **MPA phase routing:** Regime block adds optional `mpa_phase_instrument`, passed to `regime_router.classify_es_regime(phase_instrument=...)`.

### 9 to 16. Readout restructure, checklist, parsing, CodeQL, Climate, and hosting boundaries
- **Readout restructure (`docs/20261204_readout-editorial-rules.md`):** Adds optional `concise_readout.summary`, `before_review`, `review_close`, and `concise.summary`; Word orders sections `01` to `04` plus `Annex A` (checklist), `Annex B` (watch list), `Annex C` (guidance and sources), and `Annex D` (Priority Points). Priorities sort High, Medium, Low (`order_priorities_by_level`, `remap_priority_refs`).
- **Checklist & watch list:** Seven checklist rows (`{question_id, read, shows, missing, check}`, legacy `{question_id, note}` still accepted) and three dated watch-list items.
- **Parsing & extraction:** Legacy AF/restructuring papers titled "Project Paper on a Proposed Additional ..." no longer misclassify as new-model Project Paper; `extract_sector_context()` reads each field from its own line; `fcv_distillation.py` chunks long context documents (`CHUNK_TARGET_CHARS=20_000`) with parallel map/reduce and French-input to English-output rules.
- **CodeQL linear scans:** Replaced 28 polynomial-time regexes (`em_dash_to_hyphen`, `split_verify_parts`, `_find_from_citations`, masthead/heading/marker scans) with linear string helpers.
- **Climate-FCV verified pipeline:** Adds `climate_protection_notes`, `readout` fields (`max_tokens=9,000`), project-voice drafting rules, and `[Sentence withheld. Verify before sharing: ...]` handling.
- **Posit-only features (do not port verbatim):** `mai_client.py`, `mai_research.py`, `fcv_external_query.py`, `fcv_classification.py`, `fcv_feedback.py`, and `country_programme_context.py` belong to the Posit Connect deployment; ITS retains its own FastAPI router, Azure AI Search `ppf_indexer.py`, portal frontend, and `/feedback` SQL table.

### 17. Snapshot 2+3 editorial redesign, Snapshot box, Annex D, and two-box intake (`f6bde70..0f8757b`)
- **Shared `2+3` Snapshot rules (`fcv_snapshot_rules.py`, `app.py`):** Updates `NORMAL_SUMMARY_RULES`, `CLIMATE_SUMMARY_RULES`, and `SNAPSHOT_RULES` (`SUM-001`) to a canonical 2-paragraph, ~120-145 word Snapshot shared identically by `### Opening Assessment` and `concise_readout.summary`. Paragraph 1 (2 sentences, ~45-60 words) opens with a high-level FCV verdict anchored in country and focus without macro statistics or `"X, but Y"` templates, followed by evaluative strengths; Paragraph 2 (3 sentences, ~70-85 words) states the decisive operational gap and causal stakes, secondary gaps, and concrete action levers with `"can"`/`"could"` framing.
- **Canonical blue `Snapshot` box (`static/fcv_readout.js`, `fcv_docx_style.py`, `app.py`, `sector_lenses/climate_verified_render.py`):** Labels the Executive Summary overview box `Snapshot` and places the same blue `Snapshot` box (`snapshotBox()` / `Report.snapshot_box()`) at the top of `01 Overall Assessment` on both routes across browser, HTML, and Word.
- **Priority Points & HTML scoping:** Styles Priority Points responses with bold opening sentences (`12.5px` / `9.5pt`) and moves them into Word `Annex D. Responses to Your Priority Points`; scopes standalone HTML Stage 2 / Do No Harm / Diagnostics annex inside `fr-view-detail` (`stage2DetailAnnexHtml()`).
- **Two-box landing intake (`index.html`, presentation-only):** Splits `#context-box-body` into `#user-context` (*Additional context or framing*) and `#review-comments` (*Review comments or questions to respond to*), collapses optional settings drawer by default, and uses `parseReviewComments()` without altering backend `priority_questions` API contracts.

## 5. Verification and open items

- **CI on `main` (`b1808d6`):** Both `pytest and ruff (Python 3.11)` GitHub Actions checks passed on PR #122 (`feat/snapshot-redesign-and-intake-split`), following the 3,021-test production-readiness sweep and 13 live Posit Connect runs in December (`docs/20261208_production-readiness-session-handover.md`). Live Posit Connect runs `0f8757b83626` via WBG SSO (`FCV_LLM_PROVIDER=mai`).
- **Open items for internal / ITS verification:**
  1. **OPCS blocks needing full re-read:** 15 knowledge-base blocks still carry `"Last verified: 2026-04"`; verify against the live PPF corpus alongside unread Good Practice Notes (SEA/SH, labour influx, third-party monitoring, disability) and Borrower Guidance Notes, MPA phase-approval wording (`GUID.160`), DPF gate names (`OPS5.02-PROC.113`), and Personal Data Privacy policy version.
  2. **Two-step `td_review_held: true` Word download test:** Confirm live Word export in the ITS environment on a two-step new-model case with `td_review_held: true`.
  3. **Known limits:** Additional Financing papers lacking a parent Concept Decision date intentionally resolve E&S regime to `UNRESOLVED` (unless parent lookup is added); protection substring checks have no measured precision/recall set, so occasional over-flagging in `[Verify before sharing: ...]` notes can occur.

## 6. Suggested port order for ITS

1. Port Items 1 and 2 (protection rules + `_PROTECTION_CHECKS` post-check) with `tests/test_protection_rules.py` and `tests/test_opcs_review_followups.py`.
2. Port Items 3, 4, and 6 together (gate labels, `td_review_held` timing map, OPCS citations, `_DESIGN_PRIMARY_ALLOW_MARKERS`) with `tests/test_opcs_currency.py` and `tests/test_regime_timing.py`.
3. Port Items 5, 7, 11, and 12 (vocabulary bans, Stage 1 `16,000` cap, document/sector parsing) and Item 17 (`fcv_snapshot_rules.py` + `Snapshot` box wording/Annex D).
4. Port Items 8 and 13 if shared, Item 14 if running the Climate pipeline, and Items 9, 10, and 15 as product/UI alignment choices. Log adopted changes in `FCV_BUILD_PARITY.md`.
