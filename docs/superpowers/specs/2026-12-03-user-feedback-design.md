# User feedback on the Posit build: design (2026-12-03)

## Intent

Staff need a quiet way to (a) report a problem with the screener, with an
optional suggestion, and (b) rate how useful the screener is in helping them
integrate FCV sensitivity into operational work. The owner uses the reports
to fix problems and the ratings as evidence of usefulness. The feature goes
on the home page and on the output page, and it must not dominate either.

## Decisions taken with the owner

- **Option C** from `docs/20261203_feedback-button-mockups.html`:
  - A small floating "Feedback" pill sits at the bottom right of every page.
    Clicking it opens a popover whose first step asks for a choice: "Report a
    problem" or "Rate the screener".
  - After a final readout (the Stage 3 Step-by-Step output or the Express
    output), a one-line rating strip appears below it, offering the 1 to 5
    scale and a "Report a problem" link.
- **Problem reports never carry a rating.** Choosing "Report a problem"
  hides the rating. The server also rejects a problem report that includes
  a rating.
- **Posit only.** Render stays on `render/legacy` and is not developed
  further. The feature is behind `FCV_FEEDBACK_ENABLED` (default off), and
  the Posit deploy script sets it to `1`.
- **Anonymous by default.** The Connect user name is stored only when the
  person ticks "You can contact me about this".

## Content

- **Rating question:** "How useful is the FCV Project Screener in helping you
  integrate FCV sensitivity into your operational work?" Scale 1 to 5: Not
  useful, Slightly, Moderately, Very, Extremely. These are the ITS usefulness
  labels, so the two builds can be compared.
- **Problem types** (multi-select chips): Error or crash, Output looks wrong,
  Slow or stuck, Download / export, Other.
- **Free text:**
  - Problem reports: "What happened?"
  - Both paths: "How could we improve the screener?" (optional)
  - Each field is capped at 2,000 characters.
- **Run details** are opt-in and ticked by default only on problem reports.
  They are the mode, stage, document type, instrument and build. Document
  text, file names and model output are never sent.

## Behaviour

- **One strip per run.** The rating strip appears once per run, keyed on a
  run id (assessment id plus the Stage 3 timestamp) kept in `localStorage`
  (capped at 50 runs), so a handled run stays handled across tabs and restores. After a rating or a problem report, it
  collapses to a thank-you line.
- **A problem report blocks the rating.** If the person reports a problem
  about the current run (from the pill or the strip), the strip shows
  "Thanks, we've logged the problem" and offers no rating for that run.
- **Kept out of shared outputs.** The strip and pill appear in no exported
  output: not Copy, not Share .html, and not the Word or HTML downloads.
- **Accessibility:**
  - Esc closes the popover.
  - Focus moves into the popover when it opens and returns to the pill when it
    closes.
  - All controls work from the keyboard.
- **Hidden when the feature is off.** `GET /api/feedback/status` returns
  `{"enabled": bool}`, and the frontend renders nothing when it is false.

## Server

- **`POST /api/feedback`** returns 404 when the feature is disabled.
  - It validates `kind` (`problem` or `rating`) and `source` (`button` or
    `results_strip`), plus a `page` field.
  - A rating must be an integer from 1 to 5, and rating responses only.
  - `problem_types` must come from the fixed list, and problem reports only.
  - Text fields are capped and trimmed, and the run-context keys are
    allowlisted.
  - The server adds an id (uuid4), a UTC timestamp, the build commit and, only
    when `contact` is true, the Connect user name from the
    `RStudio-Connect-Credentials` header.
  - It has a simple in-process rate limit: 20 submissions an hour for each
    user or IP.
- **Storage** goes through `feedback_store.py`:
  - Each record is appended as one JSON line to `FCV_FEEDBACK_DIR`, by
    default `instance/feedback/feedback.jsonl`, which is git-ignored. A
    process lock guards the write. Posit runs one process (`max_processes=1`).
  - Each record is also logged as one `[Feedback]` JSON line, without the
    contact name, so a failed file write loses nothing.
- **`GET /api/feedback/export`** returns `format=jsonl` or `csv` for owner-only
  access.
  - It requires the feature to be enabled, a Connect runtime
    (`CONNECT_SERVER` set) and a Connect user name in
    `FCV_FEEDBACK_ADMINS`, a comma-separated list set by the deploy script
    from env or HKCU.
  - Otherwise it returns 403, or 404 when the feature is disabled.

## Durability

Connect gives each bundle a fresh directory, so the file may not survive a
redeploy. Two measures:

1. **Harvest before every deploy.**
   - `scripts/20261202_deploy_posit.py --deploy` downloads the export with the
     owner's API key before it uploads a new bundle.
   - It saves the download to an archive folder outside the repo, by default
     `%USERPROFILE%\OneDrive - WBG\fcv-project-screener\feedback\`, as
     `YYYYMMDD-HHMMSS_feedback.jsonl`.
   - It aborts if the export fails, unless `--skip-feedback-harvest` is given.
   - An empty or missing store is fine.
2. **Probe after the first deploy.** Check whether `instance/` is writable and
   survives a process restart. Also check whether `CONNECT_API_KEY` exists at
   runtime. If it does, a Connect pin store can replace the file later. This
   is not in scope now.

`scripts/20261203_feedback_report.py` merges the archive files (deduplicated
on id) into a dated `.xlsx` that holds all responses, the rating distribution
and the mean rating.

## Non-goals

- No changes to the ITS repo. The parity doc records the feature as Render or
  Posit only, and the ITS handover note describes it.
- No email or Teams notifications, and no in-app admin dashboard beyond the
  export.
- No accuracy scale: problem reports cover errors.

## Left to the builder

- **Exact placement** of the pill. It must clear the footer and existing
  toasts.
- **Strip styling**, within the app's existing tokens (Open Sans, navy and
  blue).
- **Hook points** for "final readout rendered" in Step-by-Step and Express.
- **Test structure.**

## Approaches considered

- **A: floating button only.** Few ratings, skewed towards strong opinions.
- **B: toolbar button with tabs.** Easy to miss, and the no-rating-with-
  problem rule needs a check at submit.
- **C: button plus a strip under the results (chosen).** It rates at the moment
  of use and ties each rating to a run, and the problem path folds the rating
  away.
