# Session handover: production-readiness pass and OPCS compliance, 2026-12-08

**Branch:** `fix/opcs-currency-crosscheck`, pushed and level with origin. HEAD before this handover was `dadd61e` (journal entry). The branch is stacked on `feat/readout-exec-summary-restructure` (PR #120) and sits 57 commits ahead of `main`.

**Live build:** Posit `5d15a962852a` at https://datanalytics-int.worldbank.org/fcv-screener/ (content `3933e9a5-1464-430d-ad77-07319a49ab86`). Posit is the production target; Render is legacy. Deploy with `C:/WBG/Python313/python.exe scripts/20261202_deploy_posit.py --deploy` (standing approval; it checks `/health` itself, which returns 401 without SSO in a plain curl).

**PRs:** #120 (`feat/readout-exec-summary-restructure`) is waiting on the owner's eight display decisions. #121 (`fix/opcs-currency-crosscheck`) is marked ready for review with an up-to-date description and is stacked on #120. Nothing is merged. Do not merge without the owner's go on #120.

**Tooling:** the GitHub MCP connector works as `ljonestz`. The `gh` CLI is not authenticated (401). CodeQL annotations can be read without auth: `curl https://api.github.com/repos/ljonestz/FCV-AGENT/check-runs/<id>/annotations`.

## What the owner asked for

Run the Syria climate case, carry on overnight to make the app as close to production ready as possible (more live tests on other documents were allowed), check the new OPCS guideline compliance, and if it is production ready, update the ITS handover in full. All of that is done, with one evidence gap (see open item 1).

## What was done (all committed and pushed)

| Commit | Change |
|---|---|
| `3a7fce8` | CodeQL `py/polynomial-redos` regexes in presentation and climate runtime replaced with linear scans. |
| `e94aa90` | OPCS review follow-ups: new-model timing (one-step maps to the One Review; two-step to TD/IR), new-model prompts drop the legacy decision-review timing definitions, regime header cites the procedure per instrument (OPS5.03-PROC.281/.282 IPF, OPS5.04-PROC.126 PforR, OPS5.02-PROC.113 DPF), instrument-aware review horizons (no ESCP/PPSD/MTR for DPF; Program Action Plan for PforR), "Where in the <document>" label, protection check run once on the priority narrative and idempotent. |
| `7cbb3c2` | Last CodeQL alert (`[From: ...]` regex in `_check_citations`): new `_find_from_citations` linear scan. Fuzzed 200k cases, 0 mismatches. CodeQL is green. |
| `5d15a96` | Two fixes from the confirmation runs. (a) Once the TD Review has been held (`td_review_held == "true"`, new model, two-step), `regime_router.resolve_action_timing` moves `before-TD-review`/`at-TD-review` to `before-IR`; `_new_model_gate_phrase` and `new_model_timing_options` name only the Implementation Readiness Review. `extract_priorities` takes `td_review_held` and all three callers pass it. (b) `_PROTECTION_CHECKS` survivor exclusions widened ("never review", "nor review", "nor contact", "no monitor", "no verifier", "qualified specialist", "qualified gbv"). |
| `dadd61e` | Journal entry "2026-12-08 Production-readiness pass on Posit". |

Tests added in `tests/test_opcs_review_followups.py`: `test_find_from_citations_matches_old_pattern_and_is_linear`, `test_specialist_handling_wording_is_not_flagged`, `test_held_td_review_moves_td_deadlines_to_the_ir_review`.

Parity log: `C:\Users\wb559324\.claude\FCV_BUILD_PARITY.md` has the entry "Posit confirmation-run fixes (2026-12-08, ...)". ITS was not touched.

## Evidence

- **Tests:** full suite 3,021 passed (one load-related flake, `test_distillation_yields_completed_doc_before_all_docs_finish`, passes alone): `output/20261208_production-check/full_suite.txt`. Related subsets: `output/20261208_confirm-e94aa90/tests_protection.txt` (22), `tests_td.txt` (48), `tests_related.txt` (476). Ruff clean.
- **Live Posit runs on 8 December: 13.** Syria climate, Somalia DPF PID, Seychelles PforR, Ethiopia WEDP AF, AFG HCJ PID, Kenya BREHS, Nigeria climate (`output/20261208_production-check/`), the confirmation batch on `e94aa90` (`output/20261208_confirm-e94aa90/`), and Chad plus Seychelles reruns on `5d15a96` (`output/20261208_confirm-5d15a96/`). Five Copilot-case reruns were on 7 December.
- **OPCS scans** (`opcs_scan.py` per folder, `20261208_opcs-scan.md`): clean on every run. Remaining hits are known false positives (checklist definition text "does not apply", "undefined" read as a placeholder, a glossary tooltip).
- **Confirmed live on `5d15a96`:** Chad (new model, two-step, TD held) has all five actions `before-IR` and names only the Implementation Readiness Review; Seychelles has 0 spurious verify notes.

## ITS handover (finished, quality-gated)

`output/20261208_its-handover/20261208_render-posit-release-its-handover.docx` (plus `.md` source, `.pdf`, 11 pages; `build_docx.py` regenerates the docx from the md). It covers 16 items with a mirror table, a timing map checked against the code, evidence, open items tagged by item and a suggested port order with tests per step. Code references are to `5d15a96`. `output/` is untracked by design. The three-stage quality gate passed (prose, red-team over two cycles, visual check on rendered PDF pages).

## Open items, in order

1. **Chad Word download on `5d15a96` is unconfirmed.** On the live run the tab's main thread hung during the Word download (driver status `partial`, no dialog). A local Flask replay of the saved session produced the Word file fine (`output/20261208_confirm-5d15a96/bench_chad_normal_report_local-replay.docx`), so a server or client code bug looks unlikely, but the Posit retry failed because the machine had dropped the VPN. **The VPN is back** (`nslookup datanalytics-int.worldbank.org` resolves to 10.176.161.139 at the time of writing). To close it: copy `output/20261208_production-check/run_final.py` into a new dated folder (it skips slots that already have reports), make sure the debug Edge on CDP port 9222 is signed in (the owner signs in; never enter credentials), then run `EXPECTED_BUILD=5d15a962852a PYTHONUTF8=1 C:/WBG/Python313/python.exe run_final.py <group> bench_chad_normal`. Success means a saved `bench_chad_normal_report.docx` and status other than `partial`. If it passes, update the "Open evidence gap" paragraph in the ITS handover md and rebuild with `build_docx.py`.
2. **Owner decisions on PR #120** (eight display choices listed in the PR). Then merge #120 and #121 (merge commits) under the standing authorisation once checks are green.
3. **Internal-session items (not doable here, no OPCS source in this repo):** re-verify the 15 knowledge-base blocks still stamped "Last verified: 2026-04"; review the unread Good Practice Notes (SEA/SH, labour influx, third-party monitoring, disability) and Borrower Guidance Notes; confirm MPA phase-approval wording (GUID.160), DPF gate names (OPS5.02-PROC.113), the Personal Data Privacy policy version, and wording for an MPA prepared under the new model.
4. **Known limits, documented, not bugs:** the Ethiopia AF E&S regime resolves to UNRESOLVED because the AF paper lacks the parent's Concept Decision date (safe fallback; a parent-project lookup would fix it). Protection post-checks are English substring tests tuned on three live false positives (AFG HCJ, Kenya BREHS, Seychelles); no measured detection rate, so expect occasional over-flagging.

## Working notes for the next session

- **Driver:** `run_final.py` usage and failure modes are in memory `reference_posit_live_run_driver.md`. After a batch: `mkdir -p text && python output/20261207_review/extract.py . text`, then `python opcs_scan.py text`; add any new slot to the scan's `CASES` dict (Chad is `{"instrument": "IPF", "regime": "new"}`). Session JSON `action_timing` values are the fastest timing check.
- **Regime fields:** `preparation_regime` (new_model / legacy_transitional), `processing_model`, `td_review_held` ("true"/"false"/"unknown"). On legacy runs `extract_priorities` keeps valid legacy timing values and sets anything else to null.
- **Environment:** Bash heredocs mangle backslashes and some quotes, so write scripts with the Write tool. The session scratchpad was permission-denied; put helper scripts in the dated output folder. Background-task output files were unreadable; redirect to a file instead. If the driver reports "Wrong build on /health: None", check `nslookup` for VPN loss before debugging the app.
- **Rules that still bind:** never commit to `main`; no AI attribution in commits or PRs; no OPCS source text in the repo; never touch the ITS repo; never overwrite or delete files unless the owner says "update" or "replace"; humanizer and the quality gate for any ITS-facing output (not for session handovers like this one).
