# Posit Connect Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run FCV-AGENT on internal Posit Connect, calling Claude through mAI Factory, at parity with Render, with external web queries that never carry document content.

**Architecture:** One provider switch (`FCV_LLM_PROVIDER`) selects Anthropic direct or mAI. On mAI every Anthropic client is an `anthropic.AnthropicBedrock` with a bearer-token request hook, so existing call sites keep working. Web research on mAI is rebuilt as: public brief -> app-built queries -> query guard -> mAI search model -> Claude synthesis, emitting Anthropic-shaped blocks so the existing research normalizers are reused unchanged.

**Tech Stack:** Flask 3.1, anthropic SDK (`AnthropicBedrock`, needs `boto3`), httpx, posit-sdk (OAuth token on Connect), pytest, ruff, Posit Connect REST API.

**Spec:** `docs/superpowers/specs/2026-12-02-posit-connect-migration-design.md`

## Global Constraints

- Python floor **3.11** (Posit max is 3.11.9). No 3.12+ syntax or stdlib APIs.
- `FCV_LLM_PROVIDER` unset or `anthropic` must leave Render behaviour byte-for-byte unchanged (all existing tests pass untouched).
- mAI base URL (the mAI Factory DEV gateway) set via env `MAI_BASE_URL`; Bedrock route `{base}/bedrock`; headers `x-source-type: job`, `x-team-name: $MAI_TEAM_NAME` (set via env).
- Bedrock model ids: `us.anthropic.` + existing constant (e.g. `claude-opus-5-5` -> `us.anthropic.claude-opus-5-5`).
- Posit OAuth integration guid ("mAI Factory - DEV") set via env `MAI_OAUTH_INTEGRATION_GUID`.
- Never put a Desktop token, API key or bearer token in code, logs, bundle or chat. Local runs may use `itsai.platform` DesktopToken only when `MAI_LOCAL_DESKTOP_TOKEN=1`.
- No document text, filenames, figures, project/entity names or P-numbers in any external search query.
- Arial/no-em-dash Word rules and readout wording rules in `claude.md` still apply to any new user-facing text.
- ITS repo is off-limits. Log parity-relevant changes in `C:\Users\wb559324\.claude\FCV_BUILD_PARITY.md`.
- Commit format `<type>: <description>` ending with the Claude co-author trailer from the session reminder; no commits to `main`.

## Review Focus

1. Long Stage 2/3 runs (up to 9 min) behind the Posit proxy: SSE must keep flowing; expect no proxy cut-off below 1200 s (Task 9 sets `read_timeout`).
2. Token expiry mid-run: the OAuth token must be fetched per request, not cached for the client's lifetime (Task 2 test).
3. A document whose country or sector string itself contains a project name (e.g. extracted country "Chad - LAC Health"): the brief must keep only the canonical country (Task 4 test).
4. Both search providers fail or return zero hits: research degrades to the existing `status: 'unavailable'` dict, the run continues (Task 6 test).
5. App served under `/fcv-screener/` with or without trailing slash: page and API calls resolve (Task 7 test; Task 9 redirect check).

---

### Task 1: Python 3.11 baseline and dependencies

**Files:**
- Create: `.python-version`, `.github/workflows/tests.yml`
- Modify: `requirements.txt`

- [ ] **Step 1:** Write `.python-version` containing `3.11.9`.
- [ ] **Step 2:** Add to `requirements.txt`: `boto3>=1.34,<2`, `posit-sdk>=0.7,<1`.
- [ ] **Step 3:** Create `tests.yml`: on `pull_request` and `push` to `main`; `ubuntu-latest`; `actions/setup-python` with `python-version: "3.11"`; checkout with `submodules: recursive`; `pip install -r requirements.txt pytest ruff`; run `ruff check .` and `pytest -q`.
- [ ] **Step 4:** Run `C:/WBG/Python313/python.exe -m ruff check --target-version py311 --select E9 $(git ls-files '*.py')` -> `All checks passed!`
- [ ] **Step 5:** Commit `chore: pin Python 3.11 and run tests on 3.11 in CI`. CI result on the PR is the 3.11 verification; fix any 3.11 failures it surfaces before Task 2 merges.

### Task 2: Provider switch and mAI client factory

**Files:**
- Create: `mai_client.py`, `tests/test_mai_client.py`
- Modify: `app.py:9420-9481` (the four `get_*_client` factories), `pilot_spend_guard.py:445` (`pilot_http_client`)

**Interfaces:**
- Produces:
  - `llm_provider() -> Literal["anthropic", "mai"]` (reads `FCV_LLM_PROVIDER`; any other value raises `ValueError`)
  - `bedrock_model_id(model: str) -> str`
  - `mai_token_provider() -> Callable[[], str]` (Posit OAuth via `posit.connect.Client().oauth.get_content_credentials(audience=guid)`; DesktopToken when `MAI_LOCAL_DESKTOP_TOKEN=1`; else raises `MaiUnavailable`)
  - `make_anthropic_client(*, timeout: httpx.Timeout, max_retries: int | None = None) -> anthropic.Anthropic | anthropic.AnthropicBedrock`
  - `class MaiUnavailable(RuntimeError)`

- [ ] **Step 1: Write failing tests** (httpx `MockTransport` capturing the outgoing request):
  - `test_provider_defaults_to_anthropic`; `test_provider_rejects_unknown_value`.
  - `test_mai_request_uses_bearer_and_team_headers`: request has `Authorization == "Bearer tok-1"`, `x-team-name` equal to the configured team name, `x-source-type == "job"`, and no header starting `x-amz`.
  - `test_mai_request_rewrites_model_path`: `messages.create(model="claude-haiku-5-5", ...)` hits a URL ending `/bedrock/model/us.anthropic.claude-haiku-5-5/invoke`.
  - `test_token_fetched_per_request`: provider returning `tok-1` then `tok-2`; two calls carry each in order.
  - `test_anthropic_provider_unchanged`: with provider unset, `make_anthropic_client` returns `anthropic.Anthropic` and `pilot_http_client()` is still applied.
- [ ] **Step 2:** Run `pytest tests/test_mai_client.py -v` -> FAIL (module missing).
- [ ] **Step 3: Implement.** `AnthropicBedrock(base_url=f"{base}/bedrock", aws_region="us-east-1", aws_access_key="unused", aws_secret_key="unused", http_client=httpx.Client(event_hooks={"request": [hook]}, timeout=timeout))`. The hook deletes `authorization` and `x-amz-*`, sets bearer from the token provider (called per request), sets the two mAI headers, and rewrites a `/model/claude-` path segment to `/model/us.anthropic.claude-`. Replace the body of each `get_*_client` with `make_anthropic_client(...)` keeping its current timeout and `max_retries`. `pilot_http_client()` returns `{}` when `llm_provider() == "mai"`.
- [ ] **Step 4:** Run `pytest tests/test_mai_client.py -v` then `pytest -q` -> all PASS.
- [ ] **Step 5:** Live smoke (local, DesktopToken, one call per model, `max_tokens<=20`): create, stream, `output_config` schema. Record token counts in the PR notes.
- [ ] **Step 6:** Commit `feat: add mAI provider switch and Bedrock client factory`.

### Task 3: Opus rate-limit fallback to Sonnet

**Files:**
- Modify: `app.py` around `_stage_model` (`app.py:11190`) and the Stage 2/3 stream call sites (`app.py:11221`, `app.py:11323`)
- Test: `tests/test_mai_model_fallback.py`

**Interfaces:**
- Produces: `stream_with_model_fallback(client, *, model: str, **kwargs) -> tuple[stream_context, str]` returning the model actually used; and a readout notice string `MODEL_FALLBACK_NOTICE = "This stage ran on Claude Sonnet 5.5 because Claude Opus 5.5 was at its rate limit."`

- [ ] **Step 1: Failing tests:** under `FCV_LLM_PROVIDER=mai`, a fake client raising `anthropic.RateLimitError` for `claude-opus-5-5` then succeeding for `claude-sonnet-5-5` returns model `claude-sonnet-5-5` and the stage payload includes `MODEL_FALLBACK_NOTICE`; under `anthropic` provider the `RateLimitError` propagates exactly as today.
- [ ] **Step 2:** Run -> FAIL.
- [ ] **Step 3:** Implement; fallback only when provider is `mai`, the requested model is `MODEL_REASONING`, and the error is raised before the first streamed token. One retry, no loop. Surface the notice through the same channel as existing stage notices.
- [ ] **Step 4:** `pytest -q` -> PASS.
- [ ] **Step 5:** Commit `feat: fall back to Sonnet when Opus is rate limited on mAI`.

### Task 4: Public research brief, query guard and query log

**Files:**
- Create: `fcv_external_query.py`, `tests/test_fcv_external_query.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) PublicResearchBrief: country: str; region: str; sector: str; hazards: tuple[str, ...]; year: int`
  - `build_public_brief(country: str, sector: str, *, hazards: Iterable[str] = (), year: int) -> PublicResearchBrief` (country through the existing canonical-country helper used by research; sector and hazards kept only if in fixed allowlists; region from the country)
  - `core_queries(brief) -> list[str]` and `climate_queries(brief) -> list[str]` (templates only; max 4 and 3 queries, matching current `max_uses`)
  - `@dataclass(frozen=True) QueryVerdict: allowed: bool; reasons: tuple[str, ...]`
  - `check_external_query(query: str, *, document_text: str = "", protected_terms: Iterable[str] = ()) -> QueryVerdict`
  - `log_external_query(query: str, verdict: QueryVerdict, *, provider: str, assessment_id: str) -> None` (one JSON line via the app logger, tag `[ExternalQuery]`; fields: time, assessment_id, provider, allowed, reasons, query)

- [ ] **Step 1: Failing tests** (exact reasons strings):
  - `"P512345 water results"` -> blocked, `"project_id"`.
  - `"US$ 150 million Chad grant"` and `"150m USD"` -> blocked, `"money_amount"`.
  - Query sharing 5 consecutive words with `document_text` -> blocked, `"document_overlap"`; 4 words -> allowed.
  - Query containing a `protected_terms` entry (case-insensitive) -> blocked, `"protected_term"`.
  - `"official use only"`, `"strictly confidential"` -> blocked, `"classification_marking"`.
  - `"Chad conflict and displacement trends 2026"` -> allowed.
  - `build_public_brief("Chad - LAC Health", "Health", year=2026).country == "Chad"`; unknown sector -> `""`.
  - Every query from `core_queries`/`climate_queries` for a sample brief passes `check_external_query` with a sample document.
- [ ] **Step 2:** Run -> FAIL.
- [ ] **Step 3:** Implement with linear scans (CodeQL flagged polynomial regexes before; no nested quantifiers). Word-overlap check: normalise both texts to lowercase word lists, build the set of document 5-grams once, test each query 5-gram.
- [ ] **Step 4:** `pytest tests/test_fcv_external_query.py -v` -> PASS.
- [ ] **Step 5:** Commit `feat: public research brief, external query guard and query log`.

### Task 5: mAI search gateway

**Files:**
- Create: `mai_search.py`, `tests/test_mai_search.py`
- Reference (read, adapt): `cpf-fcv-reviewer/.worktrees/20261201-posit-enterprise-migration/src/cpf_fcv_reviewer/mai_posit.py` (`_discover_openai_urls`, `_discover_gemini_urls`, `_fetch_url_allowed`)

**Interfaces:**
- Consumes: `mai_token_provider()`, `MaiUnavailable` (Task 2)
- Produces:
  - `@dataclass(frozen=True) SearchHit: url: str; title: str; snippet: str; page_age: str = ""`
  - `class MaiSearch: def __init__(self, token_provider, *, base_url: str, timeout: float = 60.0); def search(self, query: str) -> list[SearchHit]`

- [ ] **Step 1: Failing tests** (MockTransport): OpenAI Responses at `{base}/openai/responses` with model `gpt-5.6-luna` and tool `{"type": "web_search"}` parsed into hits (url, title from `url_citation` annotations and `web_search_call.action.sources`); OpenAI 5xx -> Gemini `{base}/gemini/interactions` model `gemini-3.8-flash` tool `{"type":"google_search"}` used; both fail -> `[]`; the request body's input text equals the query exactly (no extra context added); bearer header present, never sent to non-`worldbank.org` hosts.
- [ ] **Step 2:** Run -> FAIL.
- [ ] **Step 3:** Implement with httpx; retries on 429/5xx at 5 s and 15 s (CPF values); de-duplicate hits by URL; drop hits failing the existing `live_source_policy` safety check.
- [ ] **Step 4:** Run -> PASS. Live smoke: one query `"Chad conflict and displacement trends 2026"` through each provider; record hit counts.
- [ ] **Step 5:** Commit `feat: mAI search gateway with OpenAI web_search and Gemini fallback`.

### Task 6: Research pipeline on mAI

**Files:**
- Create: `mai_research.py`, `tests/test_mai_research.py`
- Modify: `app.py:8227` (`run_fcv_web_research`), `app.py:8429` (`run_climate_web_research`): branch to the mAI path when `llm_provider() == "mai"` and research mode is live.

**Interfaces:**
- Consumes: Tasks 2, 4, 5.
- Produces: `run_mai_research(*, queries: list[str], synthesis_prompt: str, client, model: str, max_tokens: int, document_text: str, protected_terms: Iterable[str], assessment_id: str, search: MaiSearch) -> list[types.SimpleNamespace]`, returning Anthropic-shaped blocks:
  - one block `type="web_search_tool_result"`, `content=[SimpleNamespace(type="web_search_result", url, title, page_age)]`
  - `type="text"` blocks whose `citations` are `SimpleNamespace(type="web_search_result_location", url, title, cited_text)`

- [ ] **Step 1: Failing tests:**
  - Guarded flow: a blocked query is never passed to `search.search` and is logged; remaining queries still run.
  - Synthesis prompt sent to Claude contains numbered sources `[1]..[n]`; model text `"Displacement rose [2]."` becomes a text block with one citation for hit 2; markers removed from the text.
  - `normalize_core_research_response(blocks, "Chad")` on the returned blocks yields `sources` with the hit URLs (end-to-end with the real normalizer).
  - Zero hits -> `run_fcv_web_research` returns the existing unavailable dict with `status == "unavailable"`.
  - Under provider `anthropic`, `run_fcv_web_research` still sends `web_search_20250305` (existing tests stay green).
- [ ] **Step 2:** Run -> FAIL.
- [ ] **Step 3:** Implement. Core path: `build_public_brief` -> `core_queries` -> `run_mai_research` with the existing `build_core_research_prompt` output as `synthesis_prompt` (document context is allowed here; mAI is internal) -> existing `normalize_core_research_response`. Climate path: `climate_queries` with hazards from the climate profile -> `run_mai_research` -> feed the returned blocks where the current code accumulates `provider_content`, skipping the `pause_turn` continuation loop. `protected_terms` = project names, document filenames and entity names already in the project profile.
- [ ] **Step 4:** `pytest -q` -> PASS.
- [ ] **Step 5:** Commit `feat: run core and climate research through mAI with guarded public queries`.

### Task 7: Serve under a path prefix

**Files:**
- Create: `connect_app.py`, `tests/test_mount_prefix.py`
- Modify: `index.html` (every root-absolute `fetch('/api/...`, `EventSource('/...`, `src="/static/...`, `href="/static/...`)

- [ ] **Step 1: Failing tests:** no string matching `(fetch|EventSource)\(\s*['"`]/` or `(src|href)="/static/` remains in `index.html`; Flask test client with `environ_base={"SCRIPT_NAME": "/fcv-screener"}` gets 200 for `/` and `/health`; `connect_app.app` is the Flask app and importing it does not call `gevent.monkey.patch_all`.
- [ ] **Step 2:** Run -> FAIL.
- [ ] **Step 3:** Make the paths relative (`api/...`, `static/...`). `connect_app.py` imports `app` from `app` without the gevent patch in `wsgi.py`.
- [ ] **Step 4:** `pytest -q` -> PASS; `flask run` locally and click through one Express run on a public test document to confirm the frontend still works at `/`.
- [ ] **Step 5:** Commit `feat: relative frontend URLs and Posit Connect entrypoint`.

### Task 8: Render "moved to Posit" banner

**Files:** Modify `index.html`, `app.py` (index route); Test `tests/test_moved_banner.py`

- [ ] **Step 1: Failing test:** with `FCV_MOVED_NOTICE_URL=https://datanalytics-int.worldbank.org/fcv-screener/`, `/` contains a banner with that link and text `"The FCV Project Screener has moved to the World Bank's internal Posit Connect. Please use the internal version:"`; unset -> no banner.
- [ ] **Step 2-4:** Implement (server-side injection into the index response), run, pass.
- [ ] **Step 5:** Commit `feat: optional moved-to-Posit banner for the Render build`.

### Task 9: Posit deploy script

**Files:** Create `scripts/20261202_deploy_posit.py`, `tests/test_posit_bundle.py`

**Interfaces:** `stage_bundle(out_dir: Path) -> Path` (allowlist: `*.py` app modules, `sector_lenses/`, `static/`, `index.html`, `prompts`/knowledge files the app reads, `data/climate-fcv-country-bank/` pinned files, `requirements.txt`, generated `manifest.json` with `python.version = "3.11.9"`, entrypoint `connect_app:app`, app mode `python-api`); `deploy(bundle: Path, *, server: str, api_key: str) -> str` (content guid).

- [ ] **Step 1: Failing tests:** staged bundle contains `connect_app.py`, `manifest.json`, the country bank index file, and excludes `.env*`, `.git`, `tests/`, `output/`, `*.docx`, `*.pdf`, `.tmp*`, `.task4_*`.
- [ ] **Step 2-4:** Implement, run, pass. `deploy` uses the Connect REST API (CPF guide's Windows push workaround): create content `name="fcv-screener"`, upload bundle, set env (`FCV_LLM_PROVIDER=mai`, `MAI_BASE_URL`, `MAI_OAUTH_INTEGRATION_GUID`, `MAI_TEAM_NAME` (all set via env), `CLIMATE_RESEARCH_MODE=live`, `FCV_APP_ENV=posit-qa`), associate the OAuth integration, set runtime (`min_processes=1`, `max_processes=1`, `read_timeout=1200`, `connection_timeout=1200`, `idle_timeout=1800`, `init_timeout=300`), vanity `/fcv-screener/`, `access_type="logged_in"`, deploy, poll the task. API key from `POSIT_CONNECT_API_KEY` env or `HKCU\Environment`; never printed.
- [ ] **Step 5:** Deploy. Verify through `https://datanalytics-int.worldbank.org/fcv-screener/` in the browser: page loads, `health` returns 200, one Express run on a public test document completes.
- [ ] **Step 6:** Commit `feat: Posit Connect bundle staging and deploy script`.

### Task 10 (optional): Run store

Drop this task if it needs anything beyond the Connect API key already available to the app, or if the owner declines when told the cost.

**Files:** Create `run_store.py`, `tests/test_run_store.py`; Modify Stage 3 completion handler in `app.py`.

- [ ] **Step 1: Failing tests:** saving a run writes outputs, metadata (`doc_type`, `country`, `models`, `duration_s`, `user`) and the query log, and never the uploaded document text; listing as user A excludes user B's runs; owner `ljones12` sees all; runs older than 60 days are excluded and deleted on next save.
- [ ] **Step 2-4:** Implement against Connect pins (`pins` `board_connect`), user from the Posit `RStudio-Connect-Credentials` header; run; pass.
- [ ] **Step 5:** Commit `feat: optional per-user run store on Posit Connect`.

### Task 11: Parity validation and records

- [ ] **Step 1:** Run the parity checklist from the spec on the Posit URL. Benchmark batch: the four named cases, one run each (4 runs; max 12 including reruns). Record token use per run.
- [ ] **Step 2:** Compare each readout with its latest Render readout; list differences in findings, priorities and sources.
- [ ] **Step 3:** Inspect the `[ExternalQuery]` log lines for the batch: zero queries containing document content.
- [ ] **Step 4:** Journal entry in `docs/claude-journal.md`; parity entry in `~/.claude/FCV_BUILD_PARITY.md`; update `claude.md` Deployment section with the Posit service, vanity URL and deploy script.
- [ ] **Step 5:** Commit `docs: record Posit migration validation`, push, open PR.
