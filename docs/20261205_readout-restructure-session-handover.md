# Session handover: readout restructure (2026-12-05, end of session 3)

**Purpose of this note.** It gives the next session what it needs to finish the readout restructure without the earlier chat. It supersedes `docs/20261204_readout-restructure-session-handover.md`; that note stays as the record of sessions 1 and 2.

## 1. State at handover

- **Branch:** `feat/readout-exec-summary-restructure`, pushed. Last code commit `6b6786e` (the build on Posit); later commits are docs only. Never commit to `main`.
- **Commits from session 3:**
  - `9f110e0`: research country check accepts adjective and plural forms (demonyms).
  - `94a9b69`: climate readout gets the Executive summary and Detailed note views, plus lettered Word annexes (Phase 4).
  - `c106583`: handover update after the climate phase.
  - `aae3d2e`: code-review fixes (section 3).
  - `6b6786e`: journal entry `2026-12-04 Readout restructure` in `docs/claude-journal.md`, `claude.md` updates, Posit as the default target.
  - `16a509a`, `cb75c99` and the commit holding this version: handover notes only.
- **PR:** not opened. The plan is to open it to `main` after the Posit validation runs pass review. Merge only when the owner asks.
- **Posit:** build `6b6786ecc1d1` is live on `fcv-screener` (content guid `3933e9a5-1464-430d-ad77-07319a49ab86`), confirmed on `/health` by the deploy script.
- **Render:** untouched this session. Production stays on `b66f1f73e91e`. The test service `fcv-agent-1` still points at `main`; I made no setting changes on it.
- **Validation runs:** none sent yet and no slot consumed. They are blocked on the owner finishing the Posit sign-in (section 5).

## 2. Read first

- `docs/20261204_readout-editorial-rules.md`: the agreed rules for both routes.
- `docs/20261203_readout-restructure-handoff.md`: the decisions, the progress list and the phase details.
- `docs/claude-journal.md`, entry `2026-12-04 Readout restructure`: summary of all four phases and the review.
- `claude.md`: the readout paragraph, the climate `readout` gotcha, the advisory placement, the bold rule, and the new Posit default and standing approvals.
- Parity log `~/.claude/FCV_BUILD_PARITY.md`: entries for Phases 1 to 4, the demonym change and the code-review fixes. ITS is untouched; never edit it.

## 3. What session 3 did

### Phase 4, the climate readout (`94a9b69`)
- **Done field:** the climate checklist call now also returns `readout` (`summary`, `priorities[{rank, title, summary, where}]`, `before_review`, `review_close`). The rules are `fcv_snapshot_rules.CLIMATE_SUMMARY_RULES` plus `before_review_prompt_block(..., field_prefix="readout.")`. The result is normalised by `review_stage.normalize_climate_readout` into the done field `climate_readout`.
- **Reader unchanged:** the verified reader stays byte-identical to its canonical rebuild. Wording fixes to reader text are display-only (`withoutRemovedSections` in JS, `_without_removed_sections` in Python).
- **Browser:** `static/fcv_readout.js` `renderClimate` now shows tabs (shared `summaryView`), then 01 to 06, the basis line, and Guidance and sources.
- **Word:** `sector_lenses/climate_verified_render.write_reader_docx` gives 01 to 04, the basis line, verify notes after it, then Annex A (checklist), B (watch list) and C (guidance with hyperlinks, mirroring the browser).
- **Removed:**
  - the snapshot box and Smaller Points;
  - the Limitations section;
  - the subjective-judgement line;
  - the review-snapshot hash;
  - timing rows and the drafting-target column.
- **Drafting voice:** the climate prose layer (`sector_lenses/climate_prose_layer.py`, `drafting_compiler`) now asks for the PAD's own voice. It bans "The project proposes to" and "It is proposed that"; unevidenced actors and timing stay provisional. The base `_drafting_prompt` is unchanged.

### Research country check (`9f110e0`)
- **Demonyms:** `live_source_policy.py` now has a curated `COUNTRY_DEMONYMS` table, still guarded against neighbouring countries (Nigerian vs Nigerien, Sudanese vs South Sudanese, Guinean vs Bissau-Guinean, the Somali Region exclusion).
- **Source cap:** the CPF screener's three-source cap issue does not apply to this repo.

### Code-review fixes (`aae3d2e`)
- **Implementation mode:** `review_mode` is threaded into `next_review_label`, `before_review_prompt_block` and `climate_readout_prompt_block`. Implementation runs get "next review" unless they are AF or restructuring, never a design-stage label.
- **Summary grounding:** a priority's `concise.summary` must pass `_concise_gap_is_aligned`; an off-topic line is dropped (`app.py`, near line 7630).
- **Download payload:** `index.html` now sends `concise_readout` (data only) so the Word close can use it.
- **Climate call:** no call is made when there is neither a checklist column nor any priority (`LookupError` path). The readout digest puts priorities first and trims text fields instead of slicing the JSON.
- **Print:** printing shows both views (print CSS in `index.html`).
- **Country check:** demonyms inside displaced-people phrases ("Somali refugees") no longer count as evidence about that country. "Kyrgyz Republic" and "Lao People's Democratic Republic" are keyed.
- **Two review points kept by design:** the advisory sentence at the top of the detailed note, and the bold opening only for paragraphs of two or more sentences. Both follow the editorial rules, so `claude.md` was updated instead of the code.
- **Two stale tests updated:**
  - the download-payload guard now expects `concise_readout`;
  - a fixture summary that did not match its priority was corrected, and an off-topic case was added.

### Tests
- **Result:** green. Five of six chunks passed outright (2,496 tests). The sixth chunk (climate files, browser-heavy) hung twice on this machine. Its files were rerun to completion: 330 passed in the rerun, the stalled file passed alone (23 tests), and the remaining seven files gave 75 passed and 2 skipped.
- **Flake:** one unidentified failure in the first chunk-01 attempt did not reproduce.
- **Lint:** the CI lint rule (`ruff check --select E9`) passes. Plain `ruff check` reports the same baseline findings as before (96 in `app.py`).

## 4. Standing rules changed this session (owner, 2026-12-04)

- **Posit is the default for all tests and deploys.** Render (`fcv-agent.onrender.com`, `fcv-agent-1`) is a legacy test only, used when the owner asks.
- **Standing approval to deploy to Posit** on the owner's behalf, without asking each time: `C:/WBG/Python313/python.exe scripts/20261202_deploy_posit.py --deploy`. Report the bundle, build hash and `/health`.
- **Recorded in:**
  - the global `~/.claude/CLAUDE.md`;
  - the project `claude.md` (Deployment and Standing authorisations);
  - a new `C:\Users\wb559324\OneDrive - WBG\fcv-project-screener\CLAUDE.md`;
  - memory `feedback_posit_default_target.md`, with the Render memories marked superseded.
- **Not mirrored in `autoMode.allow`:** the owner would need to extend `~/.claude/tools/20261118_add-standing-authorisations.py`. The deploy this session was not blocked.
- **Validation cap:** up to 15 runs in total on Posit, ideally fewer ("go until production happy"). There is no in-app spend ledger on Posit, so the cap is the run count, with one exclusive lock file per slot that is never reused.

## 5. Validation runs: ready, blocked on sign-in

- **Folder:** `output/20261204_paid-validation-runs/` (untracked).
  - `20261204_authorization.json`: the run record, written before any run. Append each run (start, finish, outcome) as it happens.
  - `run_posit_cdp.py`: **the driver to use.** `python run_posit_cdp.py <build> <slot> <climate|normal> <primary> [context ...]`.
    - It talks raw CDP (the `websockets` package) to the signed-in Edge on `127.0.0.1:9222`, because Playwright `connect_over_cdp` hangs on that browser.
    - It opens its own tab, sets the download folder (`downloads-<route>-<slot>/`), and reads `/health` inside the signed-in page. If the build does not match, or the page is not signed in, it stops before sending anything.
    - It creates `<route>-<slot>.started.lock` just before submitting, so a slot is never reused.
    - It saves the setup, final and Detailed-note screenshots, the session JSON and the Word report as `20261204_<route>-<slot>-*`, and logs to `<route>-<slot>.log`.
    - Not yet exercised end to end: watch the first run's log closely (file upload, lens click, downloads).
  - `cdp_page.py`: helper for one tab (`text`, `shot`, `eval`, `click x y`), matched by a URL substring.
  - `run_posit.py`: Playwright version. Superseded; it hangs on attach.
  - `run_validation.py`, `render_ui.py`: Render-era helpers. Legacy; use only if the owner asks for a Render check.
  - `deploy.log`: the Posit deploy output.
- **First batch (4 slots, none consumed):**

  | Slot | Route | Document | Also checks |
  |---|---|---|---|
  | `syria` | climate | `OneDrive - WBG\Attachments\P515346 Syria STAR PAD ROC.docx` | climate benchmark |
  | `nigeria` | climate | `FCV_Screener_test_cases\Sector_ENRM_EWS_2026-11\ENRM_Nigeria_ACReSAL_P175237_PAD_2021.pdf` | Nigerian vs Nigerien demonym guard |
  | `chad` | normal | `FCV_Screener_test_cases\20260727_SYNTHETIC_new-model_project-paper_chad-lac-health.docx` | new-model regime and its labels |
  | `honduras` | normal | `FCV_Screener_test_cases\Honduras\Project Appraisal Document (PAD) clean.pdf` + RRA `.docx` as context | legacy PAD, "Decision Review" label |

  `FCV_Screener_test_cases` is under `C:\Users\wb559324\OneDrive - WBG\fcv-project-screener\`. Example, run in the background with output to a file: `cd output/20261204_paid-validation-runs && C:/WBG/Python313/python.exe run_posit_cdp.py 6b6786ecc1d1 syria climate "C:/Users/wb559324/OneDrive - WBG/Attachments/P515346 Syria STAR PAD ROC.docx" > climate-syria.out 2>&1`.
- **Blocker: the Posit sign-in.** The owner wants a browser already signed in to their profile; never enter credentials.
  - On 2026-12-05 the Edge on `127.0.0.1:9222` was signed in to the owner's profile (WBG Intranet and mAI open). Posit still sent it to Microsoft "Pick an account".
  - Selecting the existing `ljones12@` account (a mouse click through `cdp_page.py login.microsoftonline click 940 460`, no password) highlighted it, but sign-in went no further. It is most likely waiting on a Windows Hello, passkey or Authenticator prompt that only the owner can answer. Do not keep clicking; ask the owner to finish it.
  - Check readiness with `curl -s http://127.0.0.1:9222/json/list`: a `datanalytics-int.worldbank.org` page whose title is not "Unauthorized" or "Sign in" means signed in.
  - An earlier separate debug profile (`C:/Users/wb559324/.claude/tools/edge-cdp-profile-20261202`) also stalled at sign-in; the owner prefers their own signed-in browser.
  - **Chrome fallback:** the Claude Chrome extension refused to connect because it is signed in to a different claude.ai account than Claude Code. The owner can fix this by signing the extension in with the same account, or by running `/logout` and `/login`.
- **What to check in each run:**
  - **Executive summary:** two plain paragraphs, without the project size or dates restated, and paragraph 2 links back to paragraph 1. Per-priority summary lines that are on topic. Climate: short action-led titles and "Where in the PAD".
  - **Before-the-review close:** the label matches the regime (Decision Review for the Honduras PAD; the new-model label for Chad), and the "can follow" rule is respected.
  - **Detailed note:** 01 is two paragraphs. Order is 01 to 06, then the basis line, then Guidance and sources. No leaked "[Verify before sharing", slugs or snapshot telemetry.
  - **Suggested text:** in the PAD's own voice, with no "The project proposes to".
  - **Word:** main body 01 to 04, the basis line, then Annexes A, B and C; Arial, bold rule, no em dashes.
  - **Posit-only features** behave: classification label in the exports, country-programme context recorded in the basis and sources.
- **After the batch:** fix what the outputs show, then rerun only the affected route. Stop when both routes are production-ready, within 15 runs in total.

## 6. Open choices for the owner (made by default; confirm or reverse)

1. Older saved runs get no Executive summary tab (no-weak-fallback rule).
2. "Points to check in the document" sits just before the basis line.
3. The follow-on project-cycle step is dropped from Word; there is one implementation note, matching the browser.
4. The advisory sentence sits at the top of the detailed note on every route.
5. The after-label depends on the stage: "After approval", "At Implementation Readiness" (TD), "At appraisal" (Concept), or "Later" (unknown).
6. Climate suggested text has no [placeholders], because the verified pipeline bans brackets.
7. The static climate .html export (`render_reader_html`) keeps its older layout.
8. Word omits 02 when a reader has no findings.

## 7. Next steps, in order

1. **Sign-in:** the owner finishes the Posit sign-in in their signed-in Edge (or fixes the Chrome extension account). Confirm with `/json/list` before running.
2. **First batch:** run the four slots one at a time with `run_posit_cdp.py` (Syria, Nigeria, Chad, Honduras), recording each in the run record. Review the screenshots and Word files against the section 5 checklist.
3. **Fixes:** apply fixes on the branch, run the affected tests, commit, push, redeploy to Posit (standing approval), and rerun only the affected route. Keep within 15 runs.
4. **Docs:** add a journal entry with the run outcomes, and update the parity log if prompts or schemas change.
5. **PR:** open the PR to `main` (no PR template in the repo; no AI attribution in the body). Merge, and any Render production deploy, only when the owner asks.

## 8. Gotchas from this session

- **Background task output is permission-denied.** Files under `AppData\Local\Temp\claude\...\tasks\` cannot be read, so always redirect command output to a file under `output/` and read that.
- **The test suite stalls on this machine.** Chunk 01 (climate and browser files) hung twice with no output. Run chunks with output redirected, and if a chunk stops progressing for 10 minutes or more, run the stalled file alone and then the remaining files. Some climate browser tests each take 90 s or more.
- **Grep over the whole `tests/` tree times out.** Use `grep -ln ... tests/*.py`, or a single file.
- **Edge over CDP:**
  - this session the debug Edge listened on IPv4 `127.0.0.1:9222`, not `[::1]` as in `WINDOWS_ENV_NOTES.md`;
  - Playwright `connect_over_cdp` hangs on this Edge (it connects, then never finishes attaching), so use raw CDP (`run_posit_cdp.py`, `cdp_page.py`);
  - closing every tab through `/json/close` quits that Edge entirely;
  - check tabs with `curl -s http://127.0.0.1:9222/json/list` first.
- **Python string escapes in patch scripts:** a plain string `"WBG\fcv"` writes a form-feed character. Use raw strings or forward slashes for Windows paths, and scan edited files for control characters.
- **No AI attribution** in commits or PR bodies (the owner's global rule overrides any harness attribution reminder).
- **`git commit` prints "failed to delete .git/worktrees/...: Permission denied".** This is harmless; the commit still lands.
