# Session handover: readout restructure (2026-12-04, end of session 2)

**Purpose of this note.** It gives the next session what it needs to continue the readout restructure without the earlier chat.

**Branch and state.**
- Branch `feat/readout-exec-summary-restructure`, pushed. Last commit `bb4ee32`. Do not commit to `main`.
- Commits from this session:
  - `8d86c80`: Stage 3 prompts.
  - `a240a83`: browser and Word.
  - `bb4ee32`: docs.

**Read first.**
- `docs/20261204_readout-editorial-rules.md`: the agreed rules for both routes.
- `docs/20261203_readout-restructure-handoff.md`: decisions, the progress list and the remaining phases.
- The target text is `output/20261203_nigeria-readout-target/20261203_fcv-readout-target-v7.html`. It is untracked, so it is only on this machine.
- Parity log: `~/.claude/FCV_BUILD_PARITY.md`. The 2026-12-04 entry covers phases 1 to 3. ITS is untouched; never edit it.

## Done (normal route)
- **Prompts** (`app.py` assembly, `fcv_snapshot_rules.NORMAL_SUMMARY_RULES`, `review_stage.before_review_prompt_block`):
  - The Opening Assessment is two paragraphs, and Operational Context has no segue.
  - Optional `concise_readout` fields: `summary` (two strings), `before_review` `{for_review, after_approval}` and `review_close` (three strings).
  - Each priority's `concise` gets an optional two-sentence `summary`.
  - The before-review block is appended at Stage 3 only when the concise schema is present.
  - New done field: `after_review_label`.
- **Browser** (`static/fcv_readout.js` `renderNormal`, `execSummaryView`, `viewTabs`, `basisLine`, `guidanceAndSources`, `prioritySummaryTable`):
  - The Executive summary and Detailed note tabs appear only when `summary` exists. Older runs show the detailed note alone.
  - The detailed note runs 01 to 06, then the basis line, then Guidance and sources.
  - In `index.html`, Copy takes the active view (`reportPlainText(html, view)`), and `conciseReadout` is passed in.
- **Word** (`download_report`, normal route only, i.e. `not climate_active`):
  - No snapshot box; the narrative passes through `normal_word_narrative`.
  - Priority table with a Where column; one implementation note per card that includes Who acts and Resources; the Before-the-review subsection; then the basis line (`report.closing(normal_basis_text(meta))`).
  - Annex A is the checklist, B the watch list and C the guidance (`NORMAL_GUIDANCE`, which mirrors the JS list).
  - The Stage 2 tables appear only in the .html, and only on the legacy climate lens.
- **Tests:**
  - A full run gave 2,891 passed and 8 failed. All 8 were old-layout tests, since updated and passing.
  - Run with `C:/WBG/Python313/python.exe -m pytest -q -p no:cacheprovider tests`. Give the `tests` path, because the root also collects the worktrees. A full run takes about 30 minutes, so run it in the background.
- **Preview:**
  - `output/20261204_readout-phase2-preview/make_preview.py` builds the page from fixture data.
  - Screenshots come from `~/.claude/tools/20261204_shot_readout_preview.py` (headless Edge). It hangs on `browser.close()` after saving, so wrap it in `timeout`. The Chrome MCP was not connected.

## Open decisions for the owner (made by default; confirm or reverse)
1. Older saved runs get no Executive summary tab, following the no-weak-fallback rule.
2. "Points to check in the document" (`stage3DocChecksHtml`, passed as `tailHtml`) is kept just before the basis line.
3. The follow-on project-cycle step no longer appears in Word; there is one implementation note, matching the browser.
4. The advisory sentence moved to the top of the detailed note, in both the browser and Word.
5. The after-label depends on the stage: "After approval" (Decision Review, One Review, IR, AF and restructuring), "At Implementation Readiness" (TD), "At appraisal" (Concept) and "Later" (unknown stage).

## Session 3 update (2026-12-04)
- **Phase 4 (climate) is done:** commit `94a9b69`, with details in the restructure handoff's progress list. The full suite passed at 2,907 tests with 2 skipped, run as six parallel chunks.
- **Research aside:** the country check now accepts demonyms (commit `9f110e0`). The CPF source-cap issue does not apply here.
- **Open choices for the owner (made by default):**
  - Climate suggested text has no [placeholders], because the verified pipeline bans square brackets.
  - The static .html export (`render_reader_html`) keeps its older layout.
  - Word omits 02 when a reader has no findings.
- **Preview:** `output/20261204_phase4/make_climate_preview.py` builds the .html and .docx, with screenshots in `output/20261204_phase4/shots/`.
- **Next:** item 2 (wrap-up) below, then paid validation.

## Next steps
1. **Phase 4, climate (verified pipeline), DONE in session 3:**
   - The reader must stay byte-identical. Any new fields travel alongside it, like the checklist and watch list from the extra call (`climate_review_stage_done_fields`).
   - Needed:
     - an executive summary (consider adding it to that extra call rather than the prose layer);
     - tabs in `renderClimate`, reusing `viewTabs`, `execSummaryView` and `basisLine`;
     - short priority titles and a "Where in the PAD" column;
     - suggested text in the PAD's own voice.
   - Fix the leak of "[Verify before sharing", the raw slugs, the review-snapshot telemetry (defects 1 to 5), and the orphan sector-lens line (defect 9).
   - The climate Word export is `sector_lenses/climate_verified_render.write_reader_docx`. It needs the same A, B, C annexes and basis line.
   - Climate tests still assert `fr-limits-sec`, "Relevant WBG Guidance" and the climate closing line.
2. **Wrap-up:** full suite, then `/code-review`, a journal entry in `docs/claude-journal.md`, the deployment notes in `claude.md`, and the PR.
3. **Paid validation:**
   - One normal run, then one climate run, on `fcv-agent-1`, with `bank_only` research.
   - These need the owner's run count and cost cap, plus a ledger entry before each run.
   - Check:
     - the executive summary is plain, with no size or dates restated and paragraph 2 linking back to paragraph 1;
     - the before-review label and the "can follow" rule;
     - 01 is two paragraphs;
     - the Word layout.
4. **Posit deploy:** the owner runs it with `scripts/20261202_deploy_posit.py --deploy`.

## Gotchas from this session
- **Git Bash heredocs** with `\\n` or `\\'` arrive in Python as real newlines or quotes. Write patch scripts with the Write tool, or use raw strings with a single `\n`.
- **Compare ruff against HEAD** (`git show HEAD:app.py`) rather than expecting zero findings; app.py has 96 existing findings.
- **No AI attribution trailer** in commits (the owner's CLAUDE.md).
- The DD proposal is not for circulation.
