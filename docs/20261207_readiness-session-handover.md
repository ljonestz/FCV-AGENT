# Session handover: production readiness, 2026-12-07

**Branch:** `feat/readout-exec-summary-restructure`. HEAD is pushed; the latest commit is the upload-box change after `a369deb`.

**Live build:** Posit `4ee1ff570997` at https://datanalytics-int.worldbank.org/fcv-screener/ (content `3933e9a5-1464-430d-ad77-07319a49ab86`). Posit is the production target; Render is legacy.

**PR:** #120 (https://github.com/ljonestz/FCV-AGENT/pull/120) is open and blocked (see item 1 under "Open items").

The GitHub MCP connector is signed in as `ljonestz` and works. The `gh` CLI is not authenticated.

## What was done this session (all committed)

| Commit | Change |
|---|---|
| `04bc3ed` `229e7e7` `476ce42` `e194a4e` `e0258ba` | Distillation soft deadline; CPF basis title filters; Word priority order matches the browser; doc-type disambiguation (AF/restructuring vs Project Paper); leading-word `approval_date_status` parse; `X-Frame-Options: SAMEORIGIN`; How-it-works page and README. |
| `4fbb14f` | Executive summary no longer dropped when the model leads with "Do not defer" (`_DESIGN_PRIMARY_ALLOW_MARKERS`); "[Sentence withheld. Verify before sharing: ...]" moves to Points to verify; "DOC-..." stripped from verify notes; Word 01 drops repeated Risk Exposure and S/R sub-blocks; em dashes removed from the adaptive-management definition. |
| `6666e68` | Annex C and basis drop unreadable web titles (slugs, file names, press items, "Final CPF"). |
| `0990036` | CodeQL polynomial-regex alerts: linear helpers replace the regexes (`em_dash_to_hyphen`, `split_verify_parts`, `_drop_orphan_slashes`, `_strip_tag_notes`, `_strip_title_tail`). Fuzz-checked identical to the old regexes. |
| `a369deb` | Policy fixes A to D from the Copilot review: Stage 3 prompt blocks "PROTECTION AND DO-NO-HARM IN SUGGESTED TEXT" and "POLICY APPLICABILITY IS NOT YOURS TO DECIDE"; `_PROTECTION_CHECKS` post-check adds verify notes to risky suggested text; DPF "Mid-Term Review"/"MTR" scrubbed to "programme supervision"; mid-cycle rule (no future MTR near closing; scope changes need formal restructuring). Tests in `tests/test_protection_rules.py`. |
| latest | Landing page: plain-language upload boxes matching the CPF Screener pattern (sentence, "Max N documents", closed "Examples" toggle, "Up to N MB in total"); "Coming soon" pill replaced by the amber "Project documents only ... CPF FCV Reviewer (test version)" line linking https://posit-connect.worldbank.org/cpf-fcv-reviewer/. |

Other housekeeping:
- **Parity log:** `C:\Users\wb559324\.claude\FCV_BUILD_PARITY.md` has the 12-07 entries up to the live-matrix fixes. The `a369deb` policy fixes and the landing-page change are not logged yet (see item 4 below).
- **Journal:** `docs/claude-journal.md` has the 2026-12-07 entry.
- **Clutter:** 57 untracked root files were moved to `archive/20261207_root-clutter/`. Nothing was deleted. `archive/` is excluded locally via `.git/info/exclude`.

## Open items, in order

1. **PR #120 is blocked by the CodeQL check.** All 10 CodeQL review threads show resolved, but the CodeQL check still reports failure on the latest push. The alert is not visible through the connector: the Chrome extension wasn't connected, and the debug Edge isn't signed in to GitHub.
   - The owner opens https://github.com/ljonestz/FCV-AGENT/security/code-scanning?query=pr%3A120, then pastes the alert or dismisses it if it is a false positive.
   - Fix it, push, confirm the checks are green, then merge (merge commit) under the standing authorisation.
   - Candidate cause: `VERIFY_NOTE_RE` in `static/fcv_readout.js:134`, but CodeQL only analyses Python here.
2. **OPCS cross-check (another Claude Code session, read-only).**
   - Handover prompt: `%USERPROFILE%\OneDrive - WBG\Claude_Outputs\20261207_screener-opcs-crosscheck\20261207_handover-prompt.md`.
   - Expected report: `20261207_opcs-crosscheck-report.md` in the same folder. It is a ranked table of code changes, confirms or questions fixes A to D, and answers open questions (do DPFs file ISRs; the DPF follow-up point; IPF-only tools in DPF/PforR modules).
   - **Next session:** implement the report's items here, working from its paraphrases only, since the repo must hold no OPCS source text. Items marked "needs internal-session edit" go back to that session.
3. **Rerun the five Copilot cases on the new build** once item 2's fixes are in. The cases are Syria (climate), Chad, Zambia MPA, Georgia DPF and Ethiopia restructuring.
   - Use the driver `output/20261207_live-final/run_final.py`: copy it into a new dated folder, set `EXPECTED_BUILD=<hash>`, and pass the slots as a comma list in argv[2].
   - Slot names: `bench_syria_climate`, `bench_chad_normal`, `div_mpa_zambia`, `div_dpf_georgia`, `div_af_ethiopia`.
   - Check that each Copilot quote is gone or carries a verify note:
     - Syria: registry plus displacement status (climate route; prompt-only fix).
     - Chad: "publicly displayed" lists.
     - Zambia: "phone-based follow-up with complainants".
     - Georgia: "not triggered" / "(Mid-Term Review)".
     - Ethiopia: "through the Mid-Term Review" / completion plan settling scope.
   - Extract text with `output/20261207_review/extract.py <src> <src>/text`. The leak scan is `output/20261207_review/scan.py <src>/text`.
4. **Parity log entry** for `a369deb` and the landing page. Mirror in ITS: the two Stage 3 prompt blocks, the DPF MTR vocabulary rule, the mid-cycle rule and `_PROTECTION_CHECKS`. The landing page is UI only. Never edit the ITS repo.
5. **Optional, small:** reword the programme-context checkbox on the landing page, "(latest CPF/CEN, recent portfolio PADs/ICRs, and peer FCV lessons)", in plain language. Suggested: "(the latest country strategy, recent World Bank projects in the country, and lessons from similar FCV settings)".

## Known residuals (owner decided to leave for now)

- **Concurrency:** Posit allows about 8 concurrent connections (`max_processes 4 x max_conns 2`). The owner is fine with this for now.
- **Non-project uploads:** no upload-time gate; the amber line is the mitigation. A warning on a primary upload classified "Unknown", or one with a CPF/CEN/PLR/SCD/RRA title, was scoped as a small fix but not built.
- **Stale temporal framing:** elections in the document's future, but past by today, are described as upcoming.
- **Climate wording:** some climate "points to verify" read like drafting instructions.
- **Untested live:** PforR, Go Deeper and the management brief. The `div_pforr_turkiye` test file is actually an IPF PAD.
- **OP 7.30 country list:** kept as is (owner decision).
- **Flaky test:** `test_distillation_timeout_returns_named_stub_without_waiting` is wall-clock flaky under machine load.

## Environment notes

- **Deploy:** `C:/WBG/Python313/python.exe scripts/20261202_deploy_posit.py --deploy`. Standing approval; report the build and `/health`. It takes about 5 to 10 minutes.
- **Signed-in Edge:** the debug Edge at `127.0.0.1:9222` is signed in to Posit.
  - Screenshot or text helper: `output/20261207_review/cdp_shot.py <url> <txt> <png> <wait_s> [js]`. The JS argument can remove the intro modal: `document.querySelectorAll('[role=dialog],.modal,.hiw-overlay,.modal-overlay,.hiw-modal').forEach(e=>e.remove())`.
  - Headless Edge hangs while the debug Edge runs.
- **Windows, OneDrive and AV:**
  - Commands are slow; run test files in the background and write results to `output/`.
  - Temp task output files are not readable.
  - In Python heredocs, `'\\n'` and `'\\b'` inside nested quotes can turn into real control characters. Use the Edit tool for multi-line code, run `ast.parse` after edits, and scan for control characters.
- **Lint baseline:** compare against `output/20261207_review/lint_before.txt` (pre-existing errors); only new errors matter.
