# User Feedback (Posit build) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a quiet feedback pill (report a problem OR rate usefulness) on every page and a one-line rating strip under each final readout, stored on the Posit build and harvested before each redeploy.

**Architecture:**
- **Validation module:** `fcv_feedback.py` turns a request payload into a stored record.
- **Store:** `feedback_store.py` appends JSONL and exports it as JSONL or CSV.
- **Routes:** three Flask routes in `app.py`. The feature is gated by `FCV_FEEDBACK_ENABLED`.
- **Frontend:** a self-contained `static/fcv_feedback.js` module that mounts the pill and the strip.
- **Deploy and reporting:** the Posit deploy script sets the flag and harvests the export before uploading. A report script builds an `.xlsx`.

**Tech Stack:** Python 3.11, Flask, pytest, vanilla JS (node for JS unit tests, as `tests/test_frontend_storage_helpers.js` does), openpyxl.

**Spec:** `docs/superpowers/specs/2026-12-03-user-feedback-design.md`

## Global Constraints

- **Feature flag:** `FCV_FEEDBACK_ENABLED` is off unless the value is `1`, `true` or `yes`, case-insensitive. When it is off, every feedback route returns 404 and the frontend renders nothing.
- **Rating labels:** `1 Not useful`, `2 Slightly`, `3 Moderately`, `4 Very`, `5 Extremely`.
- **Rating question:** "How useful is the FCV Project Screener in helping you integrate FCV sensitivity into your operational work?"
- **Problem types:** `Error or crash`, `Output looks wrong`, `Slow or stuck`, `Download / export`, `Other`.
- **Text fields:** `description` and `suggestion` are trimmed, and each is capped at 2000 characters (the server truncates).
- **Run-context keys:** the allowlist is `mode`, `stage`, `doc_type`, `instrument`, `run_id`. Each value is a string of at most 120 characters. Never store document text or file names.
- **User name:** stored only when `contact` is true, taken from the `RStudio-Connect-Credentials` header (JSON, key `user`).
- **Rate limit:** 20 submissions per rolling hour per key, where the key is the user name or the remote address.
- **No em dashes** in any user-facing copy. Open Sans and the existing CSS tokens (`--color-navy`, `--color-blue`) are used.
- **No AI attribution** in commits. Stage named files only.

## Review Focus

- **Concurrent submissions** in one process must not interleave JSONL lines. Covered by a threaded append test in Task 1.
- **A hostile payload** (non-dict JSON, a rating of `"5"` or `True`, unknown keys, huge strings) must get a 400 or a truncated value, never a 500. Covered by Task 1 validation tests.
- **Export off Connect:** the export must not be reachable by spoofing the header when `CONNECT_SERVER` is unset. Covered by a Task 2 test.
- **A restored session** loads an old readout, and the strip must not ask again for a run already rated or reported. Covered by Task 3 node tests on `strip state`.
- **A first-ever deploy**, when the content does not exist yet, must skip the harvest rather than abort. Covered by a Task 4 test.

---

### Task 1: Validation and store

**Files:**
- Create: `fcv_feedback.py`, `feedback_store.py`
- Modify: `.gitignore` (add `instance/`)
- Test: `tests/test_feedback_validation.py`, `tests/test_feedback_store.py`

**Interfaces:**
- Produces:
  - `fcv_feedback.FeedbackError(ValueError)`
  - `fcv_feedback.RATING_LABELS: dict[int, str]`
  - `fcv_feedback.PROBLEM_TYPES: tuple[str, ...]`
  - `fcv_feedback.build_record(payload: object, *, user: str | None, build: str, now: datetime | None = None) -> dict`
    - Raises `FeedbackError` with a short message.
    - The record keys are `id, timestamp, build, kind, source, page, rating, rating_label, problem_types, description, suggestion, contact, user, run_context`.
  - `feedback_store.FeedbackStore(path: Path)` with these methods:
    - `.append(record: dict) -> None`, which creates the parent dirs, holds a `threading.Lock` and writes one `json.dumps(..., ensure_ascii=False)` line.
    - `.read_all() -> list[dict]`, which skips malformed lines.
    - `.export_csv() -> str`, with problem_types joined by `"; "` and run_context flattened to `run_<key>` columns.
  - `feedback_store.default_store() -> FeedbackStore`, using `FCV_FEEDBACK_DIR` or `<repo>/instance/feedback`, file name `feedback.jsonl`.

- [ ] **Step 1: Write failing validation tests.** Each case below has its own test.
  - **A rating record:** payload `{"kind":"rating","source":"results_strip","page":"output","rating":4,"suggestion":" More country detail ","contact":False,"run_context":{"mode":"express","doc_type":"PAD","file_name":"x.pdf"}}` with `user="jdoe"`.
    - Expect `rating == 4` and `rating_label == "Very"`.
    - Expect `suggestion == "More country detail"` and `user is None` (contact is false).
    - Expect `run_context == {"mode":"express","doc_type":"PAD"}`.
    - Expect `problem_types == []`, plus a uuid id and an ISO UTC timestamp ending in `+00:00`.
  - **A problem report with a rating** raises `FeedbackError`.
  - **A rating without a rating value**, or with `rating` of `0`, `6`, `"5"` or `True`, raises.
  - **Problem types:** `problem_types=["Other","Bogus"]` raises. A problem with `contact=True` and `user="jdoe"` stores `user == "jdoe"`.
  - **Unknown values:** an unknown `kind` or `source` raises, and so does a payload of `[]`.
  - **Long text:** a description of 5000 characters is stored at 2000.
  - **Required description:** a problem with an empty description and no problem types raises. At least one of the two is required.
- [ ] **Step 2: Write failing store tests.**
  - **Round trip:** two appends then `read_all()` returns both, in order.
  - **Malformed lines:** a malformed line in the file is skipped.
  - **Concurrent appends:** 8 threads × 25 appends give 200 parseable lines.
  - **CSV:** `export_csv()` has a header row including `rating_label` and `run_mode`, and one row per record. Problem types are joined with `"; "`.
- [ ] **Step 3: Run** `C:/WBG/Python313/python.exe -m pytest -q tests/test_feedback_validation.py tests/test_feedback_store.py`. Expected: FAIL (modules missing).
- [ ] **Step 4: Implement** both modules per the Interfaces. `source` must be in `("button","results_strip")` and `page` in `("home","output")`.
- [ ] **Step 5: Run** the same command. Expected: PASS. Then run ruff (`C:/WBG/Python313/python.exe -m ruff check fcv_feedback.py feedback_store.py`), which should be clean.
- [ ] **Step 6: Commit** `feat: add feedback validation and JSONL store`.

### Task 2: Flask routes and health

**Files:**
- Modify: `app.py`. Add the routes next to the `/health` route at about line 9777, and add `feedback_enabled` to the `/health` JSON.
- Test: `tests/test_feedback_routes.py`

**Interfaces:**
- Consumes: Task 1 `build_record`, `FeedbackError`, `default_store`, `FeedbackStore`.
- Produces:
  - `GET /api/feedback/status` returns `{"enabled": bool}`, always with status 200.
  - `POST /api/feedback`:
    - 201 with `{"ok": true, "id": str}`.
    - 400 with `{"ok": false, "error": str}`.
    - 429 with `{"ok": false, "error": "Too many submissions. Please try again later."}`.
    - 404 when disabled.
  - `GET /api/feedback/export?format=jsonl|csv`: 200 for an admin, 403 otherwise, 404 when disabled.
  - Helper `feedback_enabled() -> bool`.
  - Helper `connect_user() -> str | None`, which parses the header and returns None on bad JSON.
  - The store is resolved per request through `default_store()`, so tests can set `FCV_FEEDBACK_DIR` with monkeypatch.

- [ ] **Step 1: Write failing tests** with the Flask test client and `monkeypatch.setenv("FCV_FEEDBACK_DIR", str(tmp_path))`:
  - **Disabled:** status shows `enabled` false, and POST and export return 404.
  - **Enabled:** a valid rating POST returns 201, and the stored file has one line with `build` equal to `app.BUILD_MARKER`. Also assert that `[Feedback]` was logged, using caplog, and that the log line has no `user` value.
  - **Bad payloads:** a problem report with a rating gets 400, and so does non-JSON.
  - **Rate limit:** the 21st POST within an hour from the same user header gets 429. Reset the limiter between tests through a module-level dict cleared by a fixture.
  - **Export permissions:**
    - Without `CONNECT_SERVER`, export with an admin header gets 403.
    - With `CONNECT_SERVER` set and `FCV_FEEDBACK_ADMINS="owner1, owner2"`, the header `{"user":"owner2"}` gets 200 and the CSV contains the record. The header `{"user":"someone"}` gets 403.
  - **Health:** `/health` includes `feedback_enabled`.
- [ ] **Step 2: Run** `C:/WBG/Python313/python.exe -m pytest -q tests/test_feedback_routes.py`. Expected: FAIL.
- [ ] **Step 3: Implement the routes.**
  - The log line is `app.logger.info("[Feedback] %s", json.dumps(record minus "user"))`.
  - If the store write fails (`OSError`), still log it and return 201. The log is the backup.
  - Export with `format=jsonl` returns `application/x-ndjson`, and CSV returns `text/csv`, both with an attachment filename `feedback.jsonl` or `feedback.csv`.
- [ ] **Step 4: Run** the task tests, then the full suite `C:/WBG/Python313/python.exe -m pytest -q`. Expected: PASS. `test_health_llm_provider.py` must still pass.
- [ ] **Step 5: Commit** `feat: add feedback routes and report feedback_enabled in /health`.

### Task 3: Frontend pill and results strip

**Files:**
- Create: `static/fcv_feedback.js`
- Modify: `index.html`
  - Add the script tag after `static/fcv_readout.js`, at about line 2534.
  - Add one call after the final readout renders, in both the Step-by-Step Stage 3 path (where `isLast` adds `s3-active`, at about line 5424) and the Express final render.
  - Add the CSS in a `<style id="fcv-feedback-style">` block.
- Test: `tests/test_feedback_frontend.py` (string wiring checks, like `tests/test_browser_readout_wiring.py`) and `tests/test_feedback_frontend.js` (node unit tests, run from the Python test via `subprocess` the same way the existing storage helper test is run).

**Interfaces:**
- Consumes: Task 2 routes, with relative URLs (`api/feedback/status`, `api/feedback`), because Posit serves under `/fcv-screener/`. Check how other `fetch(` calls in index.html build URLs and match that.
- Produces: the global `window.FCVFeedback`:
  - `init()`: fetches status, and mounts the pill if enabled.
  - `showResultsStrip(ctx)`: `ctx = {mode, stage, doc_type, instrument, run_id}`. No-op if disabled or if the run was already handled.
  - The pure helpers below are exported for node through `module.exports` when `module` exists.
    - `stripState(runId, storage) -> "ask" | "rated" | "problem"`
    - `markRun(runId, kind, storage)`
    - `buildPayload(form) -> object`
- `run_id` comes from the existing session or run identifier, if index.html has one. Otherwise use `sessionName + "|" + stage-3 timestamp`. Record the choice in the commit message.

- [ ] **Step 1: Write failing node tests.**
  - **Fresh run:** `stripState("r1", fakeStorage)` gives `"ask"`.
  - **After a rating:** after `markRun("r1","rating",s)` it gives `"rated"`.
  - **A problem outranks a rating:** after `markRun("r1","problem",s)` it gives `"problem"`, even after a later `markRun("r1","rating",s)`.
  - **Payload shapes:**
    - `buildPayload` for a problem form never includes `rating`, even if a rating was clicked earlier in the popover.
    - For a rating form it never includes `problem_types` or `description`.
    - `run_context` is omitted when the run-details box is unticked.
- [ ] **Step 2: Write failing wiring tests.**
  - **Script tag:** index.html includes `<script src="static/fcv_feedback.js"></script>`.
  - **Hook calls:** `FCVFeedback.showResultsStrip(` appears at least twice (Step-by-Step and Express), and `FCVFeedback.init()` is called once.
  - **Copy:** `static/fcv_feedback.js` contains the exact rating question and all five labels, and no `—` character.
  - **Exports:** `static/fcv_readout.js` export paths do not reference `fcv-feedback`. The strip lives outside the readout container that Copy, Share and Download serialise. Assert that the strip's mount point is appended after the readout container, not inside it, by checking that the JS uses a dedicated `#fcv-feedback-strip` host created as a sibling.
- [ ] **Step 3: Run** `C:/WBG/Python313/python.exe -m pytest -q tests/test_feedback_frontend.py`. Expected: FAIL.
- [ ] **Step 4: Implement** following the approved mockup `docs/20261203_feedback-button-mockups.html` (option C). Reuse its copy and behaviour:
  - **Pill and popover:**
    - The pill is fixed at the bottom right, clear of the footer.
    - The popover's choice step offers "Report a problem" or "Rate the screener", each with a back link.
    - Esc closes the popover, and focus returns to the pill.
  - **Results strip:**
    - Picking a score reveals the suggestion box and Send.
    - "Report a problem" swaps in the problem form with no rating.
    - Afterwards it shows a thank-you line.
  - **Forms:**
    - Problem reports have "Attach run details" ticked by default. "You can contact me about this" starts unticked.
    - The Send button is disabled until the form is valid (a rating chosen, or a description or type given).
    - On a non-2xx response, show the server error inline and keep the form.
- [ ] **Step 5: Run** the task tests, then the full suite. Expected: PASS.
- [ ] **Step 6: Local smoke.** Run `FCV_FEEDBACK_ENABLED=1 C:/WBG/Python313/python.exe -m flask --app app run`. Check that `GET /api/feedback/status` is enabled and that a curl POST of a rating gets 201. There is no browser check here: the owner does the browser run on Posit.
- [ ] **Step 7: Commit** `feat: add feedback pill and results rating strip`.

### Task 4: Deploy script (flag, admins, harvest)

**Files:**
- Modify: `scripts/20261202_deploy_posit.py`
- Test: `tests/test_posit_bundle.py` (extend), or a new `tests/test_posit_feedback_harvest.py`

**Interfaces:**
- Consumes: Task 2 export route.
- Produces:
  - `harvest_feedback(send, api_key: str, content_url: str, archive_dir: Path, *, now: datetime) -> Path | None`
    - Calls GET `content_url + "api/feedback/export?format=jsonl"` with header `Authorization: Key <api_key>`.
    - On 200 it writes `archive_dir / f"{now:%Y%m%d-%H%M%S}_feedback.jsonl"`. An empty body skips the write and returns None.
    - On 404 (feature not yet deployed) it returns None.
    - Any other status raises `RuntimeError("feedback harvest failed: HTTP <code>")`. It never includes the body or the key.
  - Constant `FEEDBACK_ARCHIVE_DEFAULT = Path.home() / "OneDrive - WBG" / "fcv-project-screener" / "feedback"`.
  - CLI flags `--skip-feedback-harvest` and `--feedback-archive PATH`.
  - `ENVIRONMENT` gains `"FCV_FEEDBACK_ENABLED": "1"`.
  - `FCV_FEEDBACK_ADMINS` is read with the existing `local_setting()` (env or HKCU) and pushed with the other environment values. If it is unset, deploy still proceeds, but it prints a warning that the export will be unavailable.

- [ ] **Step 1: Write failing tests** with a fake `send`:
  - **200 with two lines:** writes the dated file with exactly that content.
  - **404:** returns None and writes nothing.
  - **500:** raises `RuntimeError`, and the message has no key text.
  - **Order:** in `deploy()`, the harvest is called before the bundle upload when the content already exists, and not called when the content is being created. Assert the call order on the fake transport.
  - **Environment:** `ENVIRONMENT["FCV_FEEDBACK_ENABLED"] == "1"`.
- [ ] **Step 2: Run** the new tests. Expected: FAIL.
- [ ] **Step 3: Implement** the changes. Find the existing content's URL the same way `_verify_health` gets `content_url`.
- [ ] **Step 4: Run** the full suite. Expected: PASS.
- [ ] **Step 5: Commit** `feat: harvest feedback before each Posit deploy and enable it on Posit`.

### Task 5: Report script and docs

**Files:**
- Create: `scripts/20261203_feedback_report.py`
- Test: `tests/test_feedback_report.py`
- Modify: `claude.md`. Add a "User feedback" bullet under the Posit QA build: flag, export, harvest, archive folder, report command.
- Modify: `docs/claude-journal.md`. Add a 2026-12-03 entry.

**Interfaces:**
- Produces: `build_report(archive_dir: Path, out_path: Path) -> dict`.
  - It reads every `*.jsonl` in archive_dir, deduplicated on `id`, and writes an xlsx with three sheets:
    - `Responses`: all records, with Arial and a frozen header row.
    - `Ratings`: counts for 1 to 5 with labels, the n, and the mean to 2 dp.
    - `Problems`: problem reports only.
  - It returns `{"responses": int, "ratings": int, "mean_rating": float | None, "problems": int}`.
  - CLI: `--archive` (default the deploy constant) and `--out` (default `<archive>/<YYYYMMDD>_fcv-screener-feedback.xlsx`).

- [ ] **Step 1: Write failing test.**
  - **Input:** two archive files that share one duplicate id, with ratings 4 and 5 and one problem.
  - **Expected result:** `{"responses": 3, "ratings": 2, "mean_rating": 4.5, "problems": 1}`.
  - **Workbook:** it has the three sheets.
- [ ] **Step 2: Run.** Expected: FAIL. **Step 3: Implement. Step 4: Run** the full suite and ruff. Expected: PASS.
- [ ] **Step 5: Commit** `feat: add feedback report script and document the feedback workflow`.
