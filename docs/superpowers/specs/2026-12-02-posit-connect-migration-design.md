# Posit Connect migration (internal QA build) - design

Agreed with the owner in a grilling session on 2026-12-02. Phase 1 of three.

## Goal

Run the FCV Project Screener on the internal Posit Connect server, calling Claude
through mAI Factory, with the same functionality as the Render build. Opened to
all signed-in WBG staff as a QA/testing build. Up to Official Use documents,
provided no document content reaches external web queries.

## Verified facts (2026-12-02)

- Posit Connect v2026.08 on the internal Posit Connect server (viewing URL
  `datanalytics-int.worldbank.org`). Python 3.8.18, 3.9.13, **3.11.9** only.
  Owner account `ljones12` is a publisher.
- Server-wide OAuth integration **"mAI Factory - DEV"** (Service Account,
  guid set via env `MAI_OAUTH_INTEGRATION_GUID`) is what the CPF reviewer uses.
  No approval needed to associate it. It is one mAI client shared by every Posit
  app that uses it, subject to mAI usage limits (Opus can be rate-limited).
- mAI exposes `us.anthropic.claude-opus-5-5`, `-sonnet-5-5`, `-haiku-5-5`.
  `anthropic.AnthropicBedrock` pointed at the mAI Factory DEV gateway
  (`{MAI_BASE_URL}/bedrock`, base URL set via env), with a request hook that
  drops SigV4 headers and adds `Authorization: Bearer <token>`, `x-source-type: job`,
  `x-team-name`, passed live tests for `messages.create`, `messages.stream`,
  `output_config` JSON schema, and Opus adaptive thinking. Requires `boto3`.
- Anthropic's server `web_search_20250305` tool is **rejected** by mAI (400).
- mAI's Google Search page: do not include WBG OU-or-higher information in
  queries; trim queries first.
- No 3.12+ syntax in tracked app code (`ruff --target-version py311 --select E9`).

## Decisions

1. **One repo, one `main`.** `FCV_LLM_PROVIDER` = `anthropic` (default, Render)
   or `mai` (Posit). All Anthropic clients come from one factory. No fork, no
   long-lived Posit branch.
2. **Models unchanged** on mAI: Opus 5.5 (Stages 2-3), Sonnet 5.5 (standard),
   Haiku 5.5 (light). On an Opus rate-limit error under `mai`, the stage retries
   once on Sonnet 5.5 and the readout states it.
3. **Web research on `mai`** uses a separate search model (mAI OpenAI Responses
   `web_search` with `gpt-5.6-luna`, fallback Gemini grounding `gemini-3.8-flash`),
   adapted from CPF `mai_posit.py`. Claude on mAI (internal) synthesises the brief
   from the returned sources.
4. **External query protocol** (applies to every outbound search query):
   - Layer 1: search queries are built by the app from a public research brief
     only (country, region, sector, hazard types, year). No excerpts, figures,
     names, filenames or P-numbers.
   - Layer 2: every query passes `check_external_query` before sending; blocked
     queries are dropped and logged, research continues.
   - Layer 3: every sent or blocked query is logged (JSON line, no document text).
   - `CLIMATE_RESEARCH_MODE=bank_only` still disables external research.
5. **No spend cap or ledger on `mai`.** Test batches of at most 12 runs, token
   use reported.
6. **Optional run store** (drop if complex): outputs, run metadata and query log,
   never uploaded documents; per-user visibility via Posit identity; ~60-day
   retention.
7. **Python 3.11** for both builds; CI runs tests on 3.11.
8. **Address and access:** vanity `/fcv-screener/`, access type all signed-in
   users, set at first deploy. Owner announces.
9. **Render** gains a "moved to Posit" banner (env-driven). No spend block.
   Retired or moved to the free plan later.
10. **ITS build untouched.** Changes logged in `~/.claude/FCV_BUILD_PARITY.md`.

## Parity checklist (phase 1 done when all pass on Posit)

Express and Step-by-Step, Stages 1-3; climate module incl. live research and the
pinned country bank; Word/HTML download, Copy, Share .html; sector supplements;
zero-priority path; full pytest on 3.11; side-by-side readouts versus Render for
Honduras PAD, Guinea Water, Syria STAR, Chad synthetic project paper.

## Later phases

Phase 2: Official Use documents (relies on decision 4). Phase 3: internal context
via mAI (country programme summaries, internal document search); separate design.
