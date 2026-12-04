# Handoff: final readout restructure (executive summary + detailed note), 2026-12-03

Session goal: before the Posit build goes to production, rework the tone, structure and clutter of the
Stage 3 readout, and reinstate a short executive summary in the style the CPF Screener adopted on the same day.
Work so far is target text only (HTML drafts). **No app code has been changed.** Branch: none yet (repo on `main`, `a83ed0c`).

## Reference files

| What | Path |
|---|---|
| **Target text, current (v3)** | `output/20261203_nigeria-readout-target/20261203_fcv-readout-target-v3.html` (4 tabs: Normal and Climate, each Executive summary + Detailed note) |
| Draft source + builder | `_body_v3.html` + `assemble.py v3` in the same folder (wraps the app readout CSS taken from the 28 Nov export) |
| Earlier drafts | `..._v1.html` (normal only), `..._v2.html` |
| Normal test case (source run) | `output/20261128_prod-validation-sector-cards/20261128_normal-nigeria-acresal-*` (normal route, build `b66f1f7`) |
| Climate test case (source) | `output/20261129_readout-preview/20261129_climate-somalia-full-preview-v2.docx` (build `c1202ee`); text dump `output/20261203_nigeria-readout-target/somalia_climate_full.txt` |
| CPF benchmark | `cpf-fcv-reviewer/.worktrees/20261201-posit-enterprise-migration/output/20261203_guinea-target-text/` (Guinea v3 + `20261203_output-editorial-rules.md`) and `.../output/20261203_live-corpus/` (shipped CPF runs, e.g. Benin) |

`output/` is git-ignored. The `%TEMP%` Phase 2/3 handoff could not be read (deny rule); in-repo `docs/20261203_*` handoffs were used instead.

## Key findings that shaped the work

- Nigeria ran on the **normal route** (Climate lens not selected). It lacks the due-diligence checklist only because
  the checklist became default on 29 Nov (`c1202ee`), after the 28 Nov run. Any new validation run will include it.
- The two routes have **different structures** and must stay distinct (see below). The climate core questions stay.
- CPF pattern: the five-minute readout is built from separate fields (e.g. per-priority `readout_summary` = one gap
  sentence + one action/location sentence), so it is related to, but not a copy of, the detailed overall assessment.

## Agreed decisions (owner, this session)

Carried over from the CPF session: audience is the task team; findings in third person ("the PAD"), actions as
direct suggestions; no standalone segue paragraphs, the opening sentence of each section links to the previous one
(banned: "below", "above", "panels", "a consistent picture emerges"); caveats stated once; question answers open with a
direct answer, varied; acronyms fine; no em dashes; humanizer pass on final text.

**Executive summary (website tab only; no Word download; copy/paste)**
- One short caution box; retrospective notice if applicable.
- Blue Snapshot box holds **both** summary paragraphs (decision-oriented, ~120 words), **first sentence of each
  paragraph bold**; priority-count tile beside it (Normal: priority levels; Climate: confidence).
- Numbered priorities: bold title (+ level pill on normal), then one gap sentence and one action-and-where sentence.
- One "Before the Decision Review" / "Before the review" sentence.
- Wording distinct from the detailed Overall Assessment (summary speaks to the decision; detailed note diagnoses).

**Detailed note (website tab = the single Word download)**
- Snapshot box removed. Opening assessment returns as **01 Overall Assessment** (2 paragraphs: what the design gets
  right; where it breaks down + stakes + the five actions in one sentence), followed by Operational context,
  Strengths, Potential gaps as today.
- **Keep depth close to the original** (owner: the v2 trim went too far). v3 is roughly halfway to original length.
- One merged caution box at top (absorbs responsiveness note, "not mandatory" priorities preamble, Snapshot disclaimer).
- First sentence bold only in paragraphs with 2+ sentences (detailed note only).
- **05 Due-Diligence Checklist** directly after the priorities, as an open-by-default disclosure (7 questions).
- **Removed:** drafting points in the PAD; climate "Points to check" section; Basis/Limitations section;
  "subjective judgement" line; "Review snapshot: preview-…" telemetry; sector-lens provenance line;
  "fuller judgment behind each summary at the top" intro.
- End of note: one grey basis line (documents, research date, not an official classification/decision) and one
  collapsed "Guidance and sources" disclosure. Stage 2 annex tables stay in the shared .html only.

**Normal route detailed order:** 01 Overall Assessment (+ context/strengths/gaps) · 02 FCV Risk Exposure ·
03 FCV Sensitivity and Responsiveness (Shift A/B/C glossed) · 04 Priority Actions (one heading: lead sentence, summary
table with Where column, cards) · 05 Due-Diligence Checklist · 06 Watch List for Supervision (3 items + basis line +
Guidance and sources). Smaller checks folded into the checklist notes / dropped.

**Climate route detailed order:** 01 Overall Assessment (+ context/strengths/gaps) · 02 Assessment Findings (the three
core questions as headings, direct-answer openings, trailing "the proposed actions..." sentences removed, "Related
priorities: 1 · 2 · 4 · 5" line kept) · 03 Climate and FCV S&R (question-led) · 04 Ranked Operational Priorities
(short action-led titles; location moves to a "Where in the PAD" column; Confidence kept; cards = Why this matters,
What the team could do (up to 2 paras), one Suggested Text in the PAD's own voice with [placeholders], one-line
Implementation note with suggested lead) · 05 Due-Diligence Checklist + basis line + Guidance and sources.

**Priority cards (normal):** Timing field dropped (identical on all five). Gap / Why it matters / Suggested actions
kept at near-original depth; suggested text sits directly under its action; about 9 text blocks instead of 16; Practical
considerations merged into one Implementation note line with Who acts / Resources. No "[S+R]" tag leaks.

## Defects found in current output (fix during implementation)

1. Climate body leaks reviewer notes: "[Verify before sharing: Check CE-BANK-SOM-P-101 ...]" in Assessment findings.
2. Climate "Drafting target" shows raw slugs ("pad - project description").
3. Climate Limitations prints "Review snapshot: preview-c1202ee".
4. Climate suggested text is meta ("The project proposes that ..."); should be PAD voice.
5. Climate priority titles carry the location (~25 words).
6. `static/fcv_readout.js` `ddChecklistSection` slices to 6 rows; there are 7 questions (Word shows 7).
7. Normal Word export splits priorities into "04 Priority Actions" (table) and "05 Strategic Priorities" (cards).
8. Normal: note intro paragraph renders inside Priority Actions in the browser but before the Executive Summary in Word.
9. Normal Priority 3 "Tagged [S+R] because ..." and orphan sector-lens line.

## Implementation map (where the rules live; verify line numbers)

- Stage 3 prompts / section specs: `app.py` around `_STAGE3_FINAL_FORMAT_CHECK` (~l.3420: `### Opening Assessment,
  ### Operational Context, ...`), `_STANDARD_CONCISE_READOUT_SCHEMA` (concise readout fields: headline, overview,
  strengths, transitions, closing). Executive summary will need fields like the CPF's per-priority `readout_summary`
  and a two-paragraph summary.
- Opening-assessment-to-Snapshot handling: `app.py` ~l.14785 (`split_opening_assessment`) and
  `static/fcv_readout.js` ~l.644-666 (overview tile), ~l.52-121 (section parsing).
- Normal readout order, checklist, guidance, limitations: `static/fcv_readout.js` ~l.594-610 (`ddChecklistSection`),
  ~l.725-745.
- Word export: `app.py` ~l.15490-15575 (watch list, focus responses, DD checklist annex, Stage 2 annex).
- Climate route builders: `build_climate_readout.py` and the climate branch of `fcv_readout.js` (~l.1000+).
- Do not touch the ITS repo; flag shared prompt/schema changes for the owner (parity doc `~/.claude/FCV_BUILD_PARITY.md`).

## Next steps

1. Owner reviews v3; settle open questions: (a) climate core-question headings verbatim or shortened;
   (b) Confidence (climate) vs Priority level (normal) acceptable; (c) whether "Guidance and sources" stays at all.
2. Write the agreed rules per route as `docs/20261203_readout-editorial-rules.md` (mirror the CPF rules file).
3. Run `humanizer` on the v3 target text (preserve all facts), then use it as the reference for prompt examples.
4. Branch `feat/readout-exec-summary-restructure`; implement prompts, schema, `fcv_readout.js`, Word export; fix the
   defects above; update tests (`tests/` readout and docx structure tests; full suite is slow, prefer CI).
5. Validation: one normal and one climate run (paid runs need fresh owner authorisation and the ledger), compare
   against v3, then Posit deploy by the owner (`scripts/20261202_deploy_posit.py --deploy`).

## Update 2026-12-04: v4 to v6 decisions (owner)

**Current (frozen) target: `output/20261203_nigeria-readout-target/20261203_fcv-readout-target-v7.html`** (built by `make_v4.py` → `make_v5.py` → `make_v6.py` → `make_v7.py`, then `assemble.py v7`). Copilot review prompt: `20261204_copilot-review-prompt.md`.

- **Checklist (both routes, 05 / Word Annex A):** all 7 rows, verbatim key-question wording (Q6 keeps "where relevant, the reduction of FCV drivers or strengthening of resilience"). Each row: muted italic indicative read + Shows / Missing / To check (~50-80 words). Reads: Largely addressed / Partly addressed / Not evident in the documents reviewed / Not material for this operation (with reason); one-line definitions in the intro. No traffic-light colours. Header label follows the stage (legacy PAD: "Appraisal / Decision Review"; code today says "Appraisal / One Review" in `review_stage.COLUMN_LABELS["key"]`). The checklist prompt currently bans status labels (`review_stage.py` ~l.429): change it. Store rows as structured fields (shows, missing, check, read enum): Stage-3 JSON change, parity log.
- **No expert-review columns** in Word Annex A (mocked in v6, dropped by the owner: reviewers add their own). No in-app editing or storage.
- **Before the [next] review:** label by stage (TD / IR / One Review / Decision Review for legacy / AF / restructuring / next review). Exec summary: "For the [review]:" and "After approval:" lines. Detailed note: closing subsection at the end of 04 (aim; what the review should be able to answer + commitments + document checks; what can follow). "Can follow" only when a dated ESCP commitment, an effectiveness or disbursement condition, or a later review holds it; One Review never defers open design choices. No predictive "reviewers are likely to ask". Stage table in the v6 Word tab (provisional; confirm with OPCS).
- **Watch List:** 06 on both routes, one collapsed disclosure with 3 items; climate generated in the existing checklist call. Prioritise ACLED, OCHA, IOM, UNHCR, WB and UN sources, but keep other sources, dated and named.
- **Caution box:** keep "LLMs are not magic, and neither is the FCV Project Screener." and add "This note is an AI-assisted first pass for the task team and FCV reviewers, not a review or clearance." Basis line on both routes: "not an official WBG classification ... not a compliance, eligibility, adequacy or clearance decision", plus the absence rule ("not found in the documents supplied"), plus the contact line.
- **Executive summary style (v7):** halfway between the detailed-note opening and Copilot's plainer style. Do not restate project size, dates or scope the team already knows; open with the FCV setting and what the design gets right, and link paragraph 2 to paragraph 1 ("that mapping", "that sharing"). Copilot's plainer style (owner likes it; keep it going forward): name the project, what it finances and where; explain instruments by their effect; who acts and what could go wrong; no metaphor verbs. Add to `fcv_snapshot_rules.py`.
- **Word:** main body 01-04 + basis line; Annex A checklist, B watch list, C guidance and sources.
- **Open verification:** Somalia "nearly 62,000 drought displacements across five districts" (check the IOM source); OPCS stage mapping.
- **Next:** target text frozen at v7 → editorial rules doc → branch `feat/readout-exec-summary-restructure` → implement + nine defects → paid validation runs (owner authorisation).

## Implementation progress (branch `feat/readout-exec-summary-restructure`)

Done (targeted suites green: test_review_stage, test_fcv_readout, test_overview_box, test_concise_stage3_contract, test_climate_word_layout, test_browser_readout_wiring, test_word_style, test_climate_verified_render):
- `391b642` **Checklist:**
  - 7 structured rows: `read` / `shows` / `missing` / `check`; legacy `note` rows still render.
  - `checklist_column_label`, plus the `next_review_label` helper and done field.
  - Browser checklist open by default, with a numbered heading; Word annex on both routes. Fixes defect 6.
- `0e8196a` **Watch list:**
  - Normal prompts ask for 3 labelled items with the source rule.
  - The climate checklist call also returns `watch_list` (browser 06 and a climate Word annex).
  - One collapsed "Points to follow during supervision (n)" disclosure.
- `4a16703` **Caution box:** adds the first-pass sentence (Word `BE_AWARE` and browser `screenerCaveatHtml`).

- `8d86c80` **Stage 3 prompts (normal):**
  - `NORMAL_SUMMARY_RULES` replaces `SNAPSHOT_RULES` on the normal route (climate keeps it).
  - The Opening Assessment is two paragraphs; Operational Context has no segue.
  - Optional concise fields: `summary`, `before_review`, `review_close` and the priority `summary`.
  - `review_stage.before_review_prompt_block` names the review; `after_review_label` is a new done field.
- `a240a83` **Browser and Word (normal):**
  - Browser: Executive summary and Detailed note tabs, shown only when `summary` exists.
  - The detailed note runs 01 to 06, then the grey basis line and one "Guidance and sources" disclosure.
  - Smaller points, Limitations, the snapshot box, timing and the sector provenance line are removed.
  - Copy takes the active view.
  - Word: 01 to 04, the close and the basis line, then Annex A (checklist), B (watch list) and C (guidance).
  - The Stage 2 tables are in the .html only. Defects 7 and 8 fixed.
  - Preview: `output/20261204_readout-phase2-preview/`, rendered with headless Edge.

- **Phase 4, climate (session 3, 2026-12-04):**
  - **Checklist call:** the climate checklist call also returns `readout`: `summary`, per-priority `{rank, title, summary, where}`, `before_review` and `review_close` (`fcv_snapshot_rules.CLIMATE_SUMMARY_RULES`). The new done field `climate_readout` travels alongside the reader, which stays byte-identical. The call runs even with no checklist column. `max_tokens` is 9000.
  - **Browser `renderClimate`:**
    - Tabs appear only with a summary.
    - The note runs 01 Overall Assessment, 02 Assessment Findings ("Related priorities: 1 · 2"), 03 Climate and FCV S&R, 04 Ranked Operational Priorities (summary table with "Where in the PAD", one implementation note with the suggested lead, the close), then 05, 06, the basis line, and Guidance and sources.
    - Smaller points, Limitations, the snapshot box, timing and the closing line are removed.
  - **Word `write_reader_docx`:** the same order, Annex A, B and C, and the basis line. Verify notes move after the basis line (defect 1), targets are in reader casing (defect 2), and the snapshot hash is removed (defect 3).
  - **Defect 4:** the climate prose layer's drafting replacement now asks for the PAD's own voice and bans "The project proposes to". Brackets are still banned by the verified pipeline, so the suggested text has no [placeholders].
  - **Defect 5:** short titles come from the readout; older runs keep the reader titles.
  - **Reader wording:** sentences that point at removed sections ("points to check below") are dropped at display only.
- **Research aside (commit `9f110e0`):** the country check now accepts demonyms (CPF audit Q18). The source caps did not apply here: the core route already keeps 8 sources.

Remaining phases (1 to 4 done; see above):
1. **Stage 3 schema and prompts (normal):**
   - New concise fields: a two-paragraph `exec_summary`, a per-priority `summary` (gap sentence plus action-and-where sentence), and `before_review` `{for_review, after_approval}`.
   - A detailed closing subsection (3 paragraphs) using `next_review_label`.
   - 01 Overall Assessment as 2 paragraphs (no Snapshot split).
   - v7 plain-style rules in `fcv_snapshot_rules.py`; drop the Timing field and [S+R] tags.
   - Parity log.
2. **Browser restructure** (`fcv_readout.js` plus `index.html`):
   - Executive summary / Detailed note tabs, and remove the Snapshot box from the detailed note.
   - Order: 05 checklist, 06 watch list.
   - Remove "Smaller Points" and the Limitations section; replace them with the grey basis line (standard wording, absence rule, contact) and one "Guidance and sources" disclosure that merges guidance and research. Tests assert `fr-limits-sec`, so update them.
3. **Word** (`download_report` plus climate `write_reader_docx`):
   - Main body 01-04 plus the closing subsection and the basis line.
   - Annex A checklist, B watch list, C guidance and sources.
   - Stop `split_opening_assessment` and the Snapshot box; merge "05 Strategic Priorities" into 04 (defect 7); intro placement (defect 8).
4. **Climate:**
   - Executive summary (prose layer), short priority titles plus a "Where in the PAD" column, PAD-voice suggested text.
   - Fix the leak of "[Verify before sharing", raw slugs, and the review-snapshot telemetry (defects 1-5).
   - Defect 9: orphan sector-lens line.
5. **Wrap-up:** full suite, `/code-review`, journal entry, claude.md, then the PR. Then paid validation (one normal and one climate run; owner authorisation and ledger), then the Posit deploy by the owner.
