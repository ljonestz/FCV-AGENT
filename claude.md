# claude.md — FCV-AGENT (Render build of the FCV Project Screener)

Project-level instructions for this repo. Supplements the global
`C:\Users\wb559324\.claude\CLAUDE.md`, which covers general working rules.

> **Filename is lowercase on purpose.** Tracked as `claude.md` in git; a staged
> `git add CLAUDE.md` silently matches nothing on this case-sensitive repo.

---

## Start here

1. Read `README.md` for current project scope and modes (Express vs Step-by-Step).
2. Check `git status`, current branch, and the latest commit — do not trust an
   earlier chat as the source of truth.
3. If about to change **prompts, delimiter schemas, Stage-3 priority JSON fields,
   routes, or the knowledge base**, read the parity contract first:
   `C:\Users\wb559324\.claude\FCV_BUILD_PARITY.md`. The ITS build at
   `C:\Users\wb559324\WBG\FCV-RISK-PYTHON-API` must stay compatible.

## Project goal

Flask web app that guides World Bank TTLs through a 3-stage FCV assessment of
project documents (PCN, PID, PAD, DPF, PforR, MPA). Stage 1 extracts context,
Stage 2 assesses FCV dimensions with Do No Harm traffic-lights, Stage 3 generates
a structured recommendations note. Stage 3 renders one Word-aligned browser readout
(`static/fcv_readout.js`) that the Copy control and Share .html export reuse; the
toolbar offers a single Download report menu (Word / HTML). Management-brief and
review-packet helpers remain in code but have no toolbar buttons (approved 2026-10-28).
Since the readout restructure (2026-12-04, `docs/20261204_readout-editorial-rules.md`), each
route shows an Executive summary tab (copy only) and a Detailed note tab, which is the Word
download (01 to 04 plus the basis line; Annex A checklist, B watch list, C guidance and sources).

## Commands

```powershell
# Test
C:/WBG/Python313/python.exe -m pytest -q

# Lint
C:/WBG/Python313/python.exe -m ruff check .

# Run locally
C:/WBG/Python313/python.exe -m flask --app app run
```

## Deployment

> **Default target (owner, 2026-12-04): Posit Connect is the default for all tests and deploys.**
> Deploy a branch under test with `scripts/20261202_deploy_posit.py --deploy` and validate there.
> Render (`fcv-agent.onrender.com`, test service `fcv-agent-1`) is kept as a legacy test only;
> use it only when the owner asks for a legacy check.

- **Service:** `fcv-agent.onrender.com` (Render).
- **Auto-deploy is OFF** on main after the 2026-10-18 climate incident. Production
  deploys are manual via Render dashboard trigger.
- **Current production baseline (2026-11-28):** `b66f1f73e91e` (PRs #102–#106 merged;
  `SECTOR_CARDS_ENABLED` off by default).
- **Rollback references:** `38e890eb7adc` (pre-sector-cards: #102/#103/#105),
  `f3acf548a7d4` (2026-11-18 release), `1168a8f` (pre-climate-pilot stable).
- Preview environments use the normal Render PR preview flow.

### Posit Connect QA build (internal, since 2026-12-02)

- **URL:** https://datanalytics-int.worldbank.org/fcv-screener/ (vanity `/fcv-screener/`
  on the internal Posit Connect server, Connect 2026.08). Content name `fcv-screener`,
  owner `ljones12`.
- **Access:** all signed-in WBG staff (`access_type=logged_in`). QA/testing build.
- **Runtime:** Python 3.11.9, `connect_app:app`, `FCV_LLM_PROVIDER=mai` (Claude via mAI
  Factory DEV, OAuth integration "mAI Factory - DEV"), web research via mAI search behind
  the external query guard. `/health` `build` reads `FCV_BUILD_COMMIT`.
- **Deploy:** `C:/WBG/Python313/python.exe scripts/20261202_deploy_posit.py --deploy`
  (API key from env or HKCU `POSIT_CONNECT_API_KEY`, never printed). The server URL
  (`POSIT_CONNECT_SERVER`) and the mAI settings (`MAI_BASE_URL`, `MAI_TEAM_NAME`,
  `MAI_OAUTH_INTEGRATION_GUID`) are set via env or HKCU too, never in tracked files. It refuses a dirty
  tree in bundled files and verifies live `/health` shows the new build before success.
  Connect returns 500 on environment PATCH and association PUT that succeed; the script
  confirms each by GET.
- **Rollback:** activate an earlier bundle in the Connect dashboard. Render is unaffected.

- **User feedback (Posit only, since 2026-12-03):**
  - **What:** a Feedback pill on every page (report a problem, or rate usefulness 1 to 5) and a
    one-line rating strip under each final readout. Problem reports never carry a rating.
    Anonymous unless the person ticks "You can contact me". Render does not get it.
  - **Flag:** `FCV_FEEDBACK_ENABLED` (off unless `1`/`true`/`yes`); the deploy script sets it to `1`.
    `/health` reports `feedback_enabled`.
  - **Storage:** JSONL under `instance/feedback/` (or `FCV_FEEDBACK_DIR`), git-ignored, plus a
    `[Feedback]` log line without the user name. Connect may not keep the file across bundles.
  - **Export:** `GET api/feedback/export?format=jsonl|csv`, only on Connect and only for the user
    names in `FCV_FEEDBACK_ADMINS` (comma-separated, from env or HKCU, pushed by the deploy script).
  - **Harvest:** `--deploy` downloads the export to `%USERPROFILE%\OneDrive - WBG\fcv-project-screener\feedback\`
    (`YYYYMMDD-HHMMSS_feedback.jsonl`) before uploading, and aborts if that fails. Override with
    `--feedback-archive PATH`, or skip with `--skip-feedback-harvest`. The API key owner must be in the admin list.
  - **Report:** `C:/WBG/Python313/python.exe scripts/20261203_feedback_report.py` merges the archive
    (deduplicated on id) into a dated `.xlsx` with Responses, Ratings and Problems sheets.

- **Document classification (Posit only, since 2026-12-03):**
  - **Rule:** Public, Official Use Only and Confidential uploads are accepted; Strictly Confidential
    is blocked unless the person confirms "The marking does not apply" (logged as `[ClassificationOverride]`
    with assessment id, level and evidence label only). Detection is `fcv_classification.py`.
  - **Flag:** `FCV_ALLOW_INTERNAL_DOCS` (on for `1`/`true`/`yes`/`on`); the deploy script sets it to `1`.
    Off (Render, local default): public-only notice and any internal marking needs the confirm step.
    `/health` reports `allow_internal_docs`; `GET api/sector-lenses` carries it with the notice text.
  - **Gate:** `/api/detect-document-type` returns `classification`; `/api/run-stage` (stage 1) and
    `/api/run-express` re-detect on every uploaded document and answer 400 without `classification_override: true`.
  - **Labels:** exports carry the highest marking (Word footer, HTML top line, Copy prefix); no marking on
    Posit defaults to "Official Use Only". Proof tests: `tests/test_official_use_guard.py`.
- **Country programme & portfolio context (Posit only, since 2026-12-03):**
  - **Module:** `country_programme_context.py` behind a pluggable `CountryContextProvider` protocol
    (`WdsAndMaiContextProvider`: public WDS API `count_exact=<Country>` for latest CPF/CEN + PLR and up to
    4 sector-prioritized PADs/ICRs, plus 2 guarded public `mai_search` queries from `fcv_external_query.py`
    for CPF pillars/freshness and cross-country FCV peer lessons). Zero uploaded text, titles, or P-numbers
    leave the Bank.
  - **Flag:** `FCV_INTERNAL_CONTEXT_ENABLED` (on for `1`/`true`/`yes`/`on`); the deploy script sets it to `1`.
    Exposed as `internal_context_enabled` on `/health` and `/api/sector-lenses` with a default-ON opt-out toggle.
    Feeds Stage 1 `content_parts` (Normal FCV) and capped `ContextEvidenceRef` (<=2,500 chars, Climate-FCV),
    recording the CPF/CEN basis and links in Limitations / Background research and sources.

## Hard constraints

- **Advisory only.** No policy, compliance, eligibility, endorsement, or clearance
  determinations. Recommendations are suggestions for professional review.
- **No OPCS source material in this repo.** OPCS PPF corpus / ESF Manual lives in
  the ITS build's `ppf_indexer.py` only. Work from written summaries here.
- **Cost ceilings bind.** Paid runs require explicit per-run authorization with a
  reservation record and exclusive lock file. Never reuse a consumed allowance.
- **Humanize reader-facing prose** (five-minute readout, detailed note, briefs)
  with the `humanizer` skill as a final pass. Preserve every finding, figure,
  citation and caution exactly. Skip for code, tests, config, logs.

## Word output conventions

Arial throughout, bold opening sentence per body paragraph of two or more sentences
(one-sentence paragraphs, list items, suggested text and the basis line are not bolded;
editorial rules 2026-12-04), no em dashes,
editable headings. Strengths use green accents, potential gaps use light orange.
Full-width navy running banner is a single header paragraph (shading, negative
horizontal indents, zero header distance, 42.5 pt exact line height, white text,
teal border). Default header only — do not create a separate even-page header.

## Standing authorisations (given by the project owner, 2026-11-18)

Act on these without asking again; report what was done.

- **Posit Connect (default since 2026-12-04; deploy approval given 2026-12-04):** deploy to the
  `fcv-screener` content on the owner's behalf with `scripts/20261202_deploy_posit.py --deploy`,
  without asking each time, for any branch under test or merged work, and run validation
  there. Report the bundle, build hash and `/health`; roll back by activating an earlier bundle. The owner signs in to Posit (WBG SSO) in the browser; never enter credentials.
  Keep the run-count discipline (a stated count or cap, one record per run, no reused slot).
  The Render items below are now legacy and apply only when the owner asks for a Render check.

- **GitHub (`ljonestz/FCV-AGENT` only):** push feature branches, open and edit PRs,
  mark them ready, and merge a PR into `main` (merge commit) once its checks pass and
  the owner has asked for that work to be merged, shipped or made production ready.
  Still never commit directly to `main`, force-push or rewrite history.
- **Production deploy (`fcv-agent.onrender.com`, `srv-d6de99jh46gs73d0jjrg`):** trigger
  Manual Deploy of the latest `main` commit, and roll back on request, once the work is
  merged and the owner has asked to ship it. Verify `/health` shows the new build.
  Production env vars, secrets, plans and billing remain the owner's.
- **Test service (`fcv-agent-1.onrender.com`, `srv-d6gsivcr85hc73a2833g`):** change
  branch, deploy, set `CLIMATE_RESEARCH_MODE` and the spend-guard variables, and restore
  the blocker (`FCV_PILOT_BUDGET_MICROUSD=1`) after paid runs.
- **Paid runs:** a chat authorisation naming a run count or cost cap covers that batch.
  Record each run in the ledger before it starts, never reuse a consumed slot, keep to
  the cap, prefer `bank_only` research, and run only against `fcv-agent-1`.

These are mirrored in Claude Code's auto-mode rules by
`~/.claude/tools/20261118_add-standing-authorisations.py`. If the auto-mode check
still blocks an action, stop, name it and give the owner the one-line `!` command.

## Test documents (owner's folders, outside the repo)

Real project documents for offline replay, parser checks and paid validation batches:

- `C:\Users\wb559324\OneDrive - WBG\fcv-project-screener\FCV_Screener_test_cases\`:
  - **Country cases:** AFG HCJ (PID), AFG Private (PCN), Guinea Gov and Guinea Water (BOSIB PDFs), Honduras (PCN + PAD), each with its CPF/PLR and RRA.
  - **Moz Resil:** a climate and FCV assessment.
  - **Synthetic Project Paper:** `20260727_SYNTHETIC_new-model_project-paper_chad-lac-health.docx`.
  - **`Sector_ENRM_EWS_2026-11\`:** early-warning, ENRM and water/agriculture PADs fetched from the public WDS API, with a README.
- `C:\Users\wb559324\OneDrive - WBG\Documents\Cowork\Tasks\wbg-project-documents-access-through-2026-06-22\output\WBG_Appraisal_TestCases\`:
  - Organised by instrument: DPF, IPF, MPA, multi-country MPA, PforR and closed projects.
  - Each folder has a README.
- **Syria STAR PAD (climate benchmark):** `C:\Users\wb559324\OneDrive - WBG\Attachments\P515346 Syria STAR PAD ROC.docx`.
- **Finding more documents:** use the public WDS API (`search.worldbank.org/api/v2/wds?format=json&proid=P...`). Internal Databricks `pdf_urls` redirect to SSO.

## Known gotchas

- **Climate route (instrument routing).** Instrument routing feeds
  `operational_guidance`; an unresolved route silently empties the recommendation
  compiler. See `docs/claude-journal.md` 2026-10-18 entry for the four
  deterministic fixes landed on PR84 (main `6f3d5e6`).
- **Datasheet checkbox parsing.** Unchecked `[  ] MPA` template labels used to
  flag `is_mpa=true`; deboxed in `resolve_verified_operation_context`.
- **Readout wording (approved 2026-10-28).** No generic "Draft - human review
  required", reader-review or "Preparation route" preambles in browser or Word;
  specific notices (incomplete/partial, smoke, preview evidence, unresolved-route
  drafting gate) stay. Drafting labels are "Suggested Text" / "Suggested Text for an
  operational instrument". Since the readout restructure (2026-12-04, editorial rules), the
  optional-priorities advisory sentence sits at the top of the detailed note with the caution
  box, on every route, rather than inside the priorities section.
- **Climate readout fields travel alongside the reader (2026-12-04).** The executive summary,
  short titles, "Where in the PAD" and the before-review close come from the climate checklist
  call (`climate_readout` done field). Never write them into the verified reader: export checks
  it byte-for-byte against its canonical rebuild (`READER_SNAPSHOT_MISMATCH`). Wording fixes for
  reader text that points at removed sections are display-only for the same reason.
- **Climate country bank.** The app pins the qualified 146-country bank (pin
  recorded in the latest journal entry). Approval is permission to use, not
  certification; search results never update the bank.
  `CLIMATE_RESEARCH_MODE=bank_only` suppresses both live research providers.
- **Test-service spending is blocked by default** (web flag 0, budget 1 microUSD).
  A paid run needs fresh explicit authorization; see the journal for the ledger.
- **Large PADs + USD6 ceiling.** Final `reader_review` can be budget-blocked on
  large documents; distinguish budget withhold from genuine reviewer withhold
  before diagnosing output quality.

## Historical context

For the running incident and decision journal (61 dated entries from 2026-10
onward), see `docs/claude-journal.md`. Treat it as reference, not a load-every-
session document.
