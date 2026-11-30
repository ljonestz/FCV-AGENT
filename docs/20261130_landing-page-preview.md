# Landing-page preview, 30 November 2026

The owner requested a standalone HTML mock-up before applying landing-page
refinements to the app. This branch contains only preview-generation and checking
scripts, plus this record. Application source, prompts, routes, exports and hosted
services are unchanged. No paid assessment was run.

Base: `origin/main`, `99c4321` (includes the merged Antigravity layout and subsequent
acceptance fixes). Worktree: `.worktrees/landing-preview-20261130`.

The preview uses the app's existing styles and landing-page markup. It moves the
blue-accented title and RED-team byline into the header, removes duplicate branding,
clarifies scope and advisory copy, orders uploads as primary/package/country, adds
sector-lens guidance and future-feature labels, and strengthens footer contrast.
The contact email is `ljones12@worldbankgroup.org`.

Upload limits in the merged frontend are separate: one primary, ten package, three
context documents. New-model document and review-stage names follow the reviewed
dual-regime design in `docs/superpowers/specs/2026-07-26-dual-regime-process-model-design.md`:
Project Paper, Program Paper, Technical Design, Implementation Readiness, One Review.
Public searching did not independently verify the current internal process names.

Run `scripts/20261130_build_landing_preview.py` with the installed Python runtime.
Run `scripts/20261130_check_landing_preview.py` for Edge checks. Both use the
repository root relative to their own location. Existing BeautifulSoup and Playwright
installations are used; no dependencies were added.

Artifacts, excluded from commits, are in `output/20261130_landing-page-preview/`:

- `20261130_fcv-landing-page-preview.html`: self-contained interactive preview.
- `preview-1440.png`, `preview-768.png`, `preview-390.png`, `preview-320.png`.
- `browser-checks.json`: passing layout and interaction checks.

Quality gate: prose PASS; independent red-team PASS after accessibility fixes;
Playwright visual PASS. Independent final visual/UX critic: PASS. Syntax checks
passed for both scripts. Four widths showed no horizontal overflow; browser checks
reported zero JavaScript errors and zero remote requests.

These results accept the offline preview for user review. Production readiness,
application integration and the ITS handover remain subsequent work after the
owner's design review. Preserve this branch and worktree.
