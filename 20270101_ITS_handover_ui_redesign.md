# ITS Handover: UI/UX Redesign, Due Diligence Framing & Feedback Pop-up

**Date:** 2027-01-01  
**Branch:** `feat/ui-redesign` (HEAD: `4616c8a`, base: `de29572`)  
**Scope:** Presentation, copy, and feedback-UX improvements on top of `main` (`de29572`). **No changes** to backend prompts, delimiter schemas, Stage 3 JSON fields, API routes, or the knowledge base.

---

## 1. Changes That Affect Shared Exports / Wording (Mirror in ITS)

| Surface | Change | Files |
|---|---|---|
| Organisation name | Renamed `WBG FCV Group` to **`WBG FCV Department`** in UI chrome, readout contact/lead lines, HTML export footer, and Word export closing contact line. | `index.html`, `static/fcv_readout.js`, `fcv_docx_style.py` |
| Due-Diligence Checklist collapsed header | Replaced terse label (`FCV due-diligence questions · <Stage> · N partly`) with conversational phrasing: **`How this package covers the N FCV Due Diligence areas (<Stage>): X largely addressed, Y partly addressed, Z not yet evident, W not material`**. | `static/fcv_readout.js` |
| Executive Summary segues & Timing headings | Added two concise segues (before Priority actions and before Timing and next steps). Renamed `Before the <stage>` to **`Timing and next steps`** with safe default card titles (**`Priorities for the current stage`** / **`Subsequent actions and follow-up`**) and the detected milestone shown as a muted subtitle. | `static/fcv_readout.js`, `index.html` |
| Collapsed FCV Glossary | Added a collapsed **`Key FCV terms and definitions`** disclosure next to `Guidance and sources` containing explanatory summaries (explicitly labelled as non-policy summaries) for `FCV Due Diligence`, `FCV Sensitivity`, and `FCV Responsiveness`. | `static/fcv_readout.js`, `index.html` |

*Compatibility note:* Backend prompts, JSON payloads (`dd_checklist`, `concise_readout`, `before_review`), and the Climate verified reader snapshot check (`READER_SNAPSHOT_MISMATCH`) are unchanged. Word and HTML export structures remain aligned.

---

## 2. Presentation-Only UI/UX Changes (Reference for ITS Shell)

These live in `index.html`, `static/landing.css`, and `static/fcv_feedback.js` and carry no backend contract obligation:

- **Single 56px light translucent sticky header:** Replaced the dark navy double-row header by folding `#session-bar` (`Prompts`, `Save session`, `Load session`) inline into `.top-bar`. (Single `"How this tool works (2 min)"` button kept in the hero `"What happens"` card to avoid a duplicate header button.)
- **Compact hero with Due Diligence framing:** One navy gradient band with **`Grounded in`** chips (`WBG FCV Strategy 2026-2030`, `FCV Due Diligence (7 areas, draft)`, `OST Manual`, `FCV Playbook`, `Good Practice Notes`) and a `"What happens"` 3-step card (Step 2: *"Draws on core Due Diligence areas, Do No Harm principles & relevant sector lenses"*).
- **Slim scope strip & cleaner upload card:** Removed the orphan `1` badge next to `"Add your documents"`, updated supporting package wording (*"Additional project documents from the wider preparation package, scanned for specific operational signals."*), and defaulted `#upload-size-mb` to `100` (matching `app.py`'s `MAX_UPLOAD_MB`).
- **Quiet Optional settings drawer:** Collapsed bar displays `"Using defaults"` at rest and shows chips only for non-default choices. Moved **`Dedicated sector deep dive`** (`Experimental`, `#lens-selector`) and **`Workflow`** (`Express` / `Step-by-Step`) to a bottom 2-column row inside the drawer, each with a short sentence and info popover. Added a dismissible Climate-FCV suggestion banner beneath Step 1.
- **On-demand right-side walkthrough drawer:** Converted `#onboarding-modal` into a right-hand slide-over (`min(620px, 92vw)`) that no longer auto-opens on first visit. Updated Overview with the *"How this supports FCV Due Diligence"* advisory callout and Stage 2 around the seven assessment areas.
- **Honest Express progress & local Cancel:** Dropped the coffee message card and simulated sub-step framing in favor of Due Diligence streaming text. Added a quiet `Cancel run` control whose inline confirmation swaps the bottom bar itself (`Keep running` / `Yes, cancel run`), aborts `expressAbort`, and returns to upload with files kept.
- **Warm orange priority pills & clickable summary table:** Shifted High/Medium pills from red/yellow to `#FDE3C8`/`#8A4B0F` and `#FEF3E6`/`#8F6330`. Priority table titles act as jump buttons that open and scroll smoothly to the matching card (`#fr-priority-N`). Added `prefers-reduced-motion` coverage.
- **Scroll-triggered bottom-right Feedback pop-up:** On the `output` view, the static floating pill hides and `#fcv-feedback-strip` (still mounted as a sibling after `#act-area`, outside Copy/HTML/Word exports) slides up from bottom-right once the user scrolls past `min(360px, 35% of scroll height)`. Dismissible via `×` or `Escape`.
- **Isolated `docChecks` guard:** Guarded `typeof docChecks !== 'undefined'` in `renderClimateVerifiedAssessment` and `renderNormalReadoutHtml` so extracted readout calls run cleanly in isolation.

---

## 3. Pre-existing ITS Visual Items Flagged (Out of Scope for This Repo)

Observed in the December 2026 ITS captures and reported here for the ITS Angular team (not modified in `FCV-AGENT`):

1. A blank white card and ~90px of empty vertical space above the caution box on ITS readouts.
2. A magenta block in the ITS shell header.
3. The `"Skip to Main Content"` link rendering mid-page in a full-page capture.

---

## 4. Verification Before Merge

- Focused pytest suite (12 files incl. `test_climate_export_snapshot.py`, `test_fcv_readout.py`, `test_feedback_frontend.py`, `test_review_stage.py`, `test_climate_lens_frontend.py`, `test_browser_readout_wiring.py`): **288 passed**.
- Live Posit Connect QA5 (`R01`, `R03`, `R05` on build `fc36e086fd9a`): landing UI checks and screenshots passed cleanly, but Stage 1 failed server-side with `Posit OAuth credential exchange failed: ClientError http_status=400` on Posit's `mAI Factory - DEV` integration (unrelated to UI changes; re-run `20270101_posit-ui-redesign-qa5/run_qa5.py` once OAuth is restored).
