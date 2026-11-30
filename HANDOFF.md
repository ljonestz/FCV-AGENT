### 2026-11-30 Compact landing page release

User approved main integration and production deployment through PR111. The page
consolidates branding, clarifies World Bank document scope, reorders uploads as
primary/package/country, adds sector and thematic lens guidance, and strengthens
contact/footer contrast. The desktop guidance/advisory share one compact row.
The future label is exactly "Coming soon: Review of Implementation and Completion
documents". Formats and preview-marker rows are removed. Open Sans and the original
How this tool works markup/copy/navigation are preserved. Assessment behavior,
APIs, prompts, bank pin, retrieval, exports and hosted settings are unchanged by
this landing delta. Earlier merged PR110 is also in main and must be considered
separately when comparing against the previous production build d69f16419326.

Full offline suite: 2,512 passed, two skipped, four documented Windows headless
hangs excluded. Two landing markup contracts failed initially, were restored,
and passed with six related upload checks (eight passed in 53.84s). Actual Edge
checks at 1440/768/390/320 passed, including aligned drop areas after file removal,
guide navigation, lens/workflow/settings and viewport containment. Upload-detection
POSTs were blocked during UI testing; no paid assessment ran. Independent visual
review passed. JavaScript syntax and diff checks passed.

Evidence folder: `output/20261130_landing-page-preview/` in the preserved
`.worktrees/landing-preview-20261130` worktree. Final build/deploy records and the
ITS DOCX are saved there after rollout; this pre-merge entry alone does not
confirm deployment. Production is service srv-d6de99jh46gs73d0jjrg on main,
auto-deploy off, with live research/Quality. Preserve its settings and the branch.

### 2026-10-28 Full approved Word template restored before production

Continue from `docs/20261028_climate-word-layout.md`, the ITS handover
`20261028_ITS_handover_main_release.md`, and PR #90 on
`fix/climate-word-parity-20261028`. Bank PR #5 and app PR #89 have merged
(05b5a097 and 0a2ae95). Existing user authority covers merge and production
rollout after verification; preserve the branch/worktrees and unrelated root work.

Both Word routes now compose the approved Option 1 / Banner Report components
directly: logo, flush-top banner with project/run subtitle, amber LLM warning,
top summary rating graphic, numbered headings, lower detailed rating explanations,
linked priority overview, blue cards,
practical notes and Suggested Text boxes. Specific qualifications, optional
content and route gates remain. Saved-session filenames survive load/save and
supply real metadata. Canonical assessments, prompts, retrieval, bank pin 72ce351
and logo assets are unchanged. This supersedes the partial branding pass.

Final full suite: 2,091 passed, two skipped, four documented headless browser
hangs excluded (368.11s); source/test hashes stayed unchanged throughout the run.
This includes the final heading-parser security correction and regression. Actual
browser downloads, input/canonical integrity and native Word visual acceptance
passed for all 11 Climate and 15 normal pages, plus a long-banner fixture.
Production acceptance follows in the dated document. No new paid calls; prior conservative
debit remains USD10.729492. Production is still 6f3d5e65e213 with auto-deploy off
at this pre-release checkpoint. Earlier entries below are historical.

### 2026-10-28 Final opening-preamble cleanup verified on test

Continue from `docs/20261028_readout-presentation-simplification.md`.
Code `17d45c39a245b72c66e77afe6e7554e1e48f424b` is live only on
https://fcv-agent-1.onrender.com, deployment `dep-dbgvqkp42hec73e4em90`
(13:50:24 UTC). Summary, Detailed, Copy and Word/HTML omit generic opening
review preambles; the offline Word builder also omits the old preparation banner.
Canonical review metadata and specific qualifications remain. No prompts, bank,
model schema or Word design files changed; bank pin remains 72ce351.

Final full suite: 2,079 passed, two skipped, four documented headless hangs
excluded (515.79s). Headed Edge checked all five links, actual Copy/downloads,
phone layouts and print restoration; all 13 fresh Climate Word pages were
inspected. Hosted saved-session acceptance passed on the exact code SHA with no
assessment attempts. Evidence: `output/20261028-readout-presentation/preamble-removal/`.

No new paid calls; conservative prior debit remains USD10.729492. Test spending
blocker/settings are retained. Production health remains 6f3d5e65e213, bank-only,
Quality; complete service metadata and its 18 October updatedAt are unchanged.
Both PRs remain draft; production promotion is a separate permission boundary.
Keep both worktrees and the 253 unrelated root status entries. Earlier entries
below describe historical behavior.

### 2026-10-28 Readout presentation changes verified on test only

Continue from `docs/20261028_readout-presentation-simplification.md`.
Presentation code `a36a236fbc0b090bb584848c088e7eb52c7be735` is live only at
https://fcv-agent-1.onrender.com, deploy `dep-dbgu1tutlv9c73dd2c5g` (11:49:33 UTC).
Summary has compact regular-weight actions and no opening reader-review preamble.
One Copy follows the selected tab; Word/HTML downloads always contain Detailed.
The full optional-priorities advisory appears on both routes and in exports.
Detailed uses Practical considerations and Suggested Text; specific notes and
actual route gates remain. Generic draft/preparation banners are removed without
recording approval. Canonical reader, prompts, bank pin and Word design are unchanged.

Final app suite: 2,079 passed, two skipped, four documented headless hangs excluded
(409.68s). Real headed Edge verified both routes, every priority link, Copy,
actual downloads and 390/320-pixel layouts; standalone print states restore.
All 13 Climate and 18 normal Word pages were inspected. Syria uses an ignored
UI-only adapter of the supplied ITS JSON; no new native assessment is claimed.
The original sessions and canonical Somalia payload remain unchanged.

No new paid calls; conservative prior debit remains USD10.729492. Test spending
blocker and hosted settings are retained. Production remains 6f3d5e65e213,
bank-only, Quality, auto-deploy off. Both PRs remain draft. The saved run's three
minor source notes remain in Detailed/exports. Keep both worktrees and unrelated
root work. Earlier handoffs below describe historical behavior.

### 2026-10-28 Deploy-ready candidate; final review can use saved evidence

Continue from `docs/20261027_deploy-readiness-follow-through.md`.
Final code `f1a1bca0d8b720ff37b425d51f90af71665fb330` is live only on
`fcv-agent-climate-smoke`, https://fcv-agent-1.onrender.com, deployment
`dep-dbgjn1cipgvc73doeq00` (28 October 00:03:29 UTC). Health confirms live
research, Quality and Haiku research; Quality assessment/review remains Sonnet.
The app pins pushed bank `72ce351e0f19fe52ff786196b516e6dc4a684290`, with unchanged
qualified 146-country runtime. Final full suites: app 2,064 passed, two skipped,
four documented headless hangs deselected (192.75s); bank 702 passed (342.67s).
Headed Edge print/phone checks, actual downloads and all 13 fresh Word pages were
verified. Word design files and ancestry remain unchanged.

The fresh paid Quality run on preceding c1468ab completed HTTP200, all three
stages, ten native calls and five priorities. Its funding recommendation leaves
allocations open. Three minor verification notes remain visible and exported;
reader `revise` / validation `attention` are intentional, not forced to pass.
Source review found a modeled GDP excerpt tagged observed and Banadir figures
assigned nationally. The final guard rejects incomplete previews and numeric
title-only geography, adds a whole source-context caveat, and keeps full legacy
Stage 2 claim/caveat/status fields. Captured-preview reconstruction and valid
controls passed offline; there was no further paid assessment after that fix.
The original c1468ab session/exports remain unchanged, with source findings linked.

Combined conservative ledger debit: USD10.729492, not an invoice; no unresolved
web hold or later export-time charge. The additional USD5 was not spent. Test
spending is blocked again: web flag0, budget1 microUSD, fresh finished-blocked
SQLite path recorded in the handoff. Load the saved session for unpaid review.
Do not treat it as a new assessment under the final admission guard or as named
publication approval. Snippet limitations can cause partial research/bank fallback.

Both existing PRs stay draft and now target main. Production is unchanged at
6f3d5e65e213, bank-only, Quality, auto-deploy off. No merge, production change or
ITS port occurred. Keep the branches/worktrees and unrelated root work (253
preexisting status entries). The routine release does not expire on 30 October;
that date belongs to the separate unapproved test artifact, and individual
current-evidence deadlines still apply. Earlier entries below are historical.

### 2026-10-27 Controlled test deployment completed; human review remains

Continue from `docs/20261027_global-country-bank-deployment-acceptance.md`.
The single Smoke and conditional Quality slots are consumed. Quality on app
`7a0419f8462c15597639308f2929df69d3db687b`, assessment
`ec265e9d-c0a6-4235-9175-09a58bb8b30c`, completed HTTP200 with all three stages,
ten returned native calls, five priorities and five admitted live claims from
four World Bank/UN sources. This configured app uses the qualified 146-country
bank routinely and supplements it with live research; searches do not update the
bank. The final offline suite passed 2,051 tests, with two skipped and four
previously documented Chromium hangs excluded (253.64s).

Actual Summary/Detailed, non-first accordion, HTML/DOCX/packet downloads, exact
session restoration with POST blocked, and mismatched-reader HTTP409 were checked.
All 13 Word pages were visually inspected and the established design is preserved.
All four reader verification notes survive exports. The reader remains `revise`;
validation remains `attention`. Priority 4 still has an unsupported expected
sector-revenue link in its action narrative, although its suggested drafting was
repaired. Qualify/remove it before sharing. Two PDF-source claims remain
independently unverified, and IOM was checked through indexed official text only.
No named human approval or production/publication acceptance has been recorded.

Combined conservative pilot debit: USD5.740530, not an invoice. No unresolved web
holds remain. Spending was blocked again with web flag 0, budget 1 microUSD and
fresh `/tmp/fcv-global146-20261027-finished-blocked.sqlite`. Replacement deployment
`dep-dbgfanqfngtc738smhr0` became live at 19:04:34 UTC on the tested app SHA.
Auto-deploy is off; the final branch head adds documentation only. Production
remains `6f3d5e65e213`, bank-only, Quality. Both PRs stay draft. Keep both branches
and worktrees, the bank pin `daf594f8ca899a44bcea4e057a85b0d547ed9c33`, and unrelated
user work. All raw evidence is ignored in `output/20261027-global-bank-deployment/`.
Load the saved session for unpaid supervised review; do not start another paid run
or deploy production under this completed allowance.

The following entries record earlier milestones; the status above is current.

### 2026-10-27 Qualified routine bank activation and supplementary research

Continue from `docs/20261027_global-country-bank-routine-activation.md`.
Lindsey authorized routine/default use of all 146 remediated country banks on
27 October. This supersedes the earlier draft-only instruction for qualified
routine-use approval. Both PRs remain draft; no deployment, hosted setting,
merge, paid/live assessment or ITS port was performed.

The app pins pushed bank `daf594f8ca899a44bcea4e057a85b0d547ed9c33`:
`2026.10.27.approved-global-country-bank`, schema 1.1, 146 country profiles,
1,045 referenced sources, 2,643 evidence and 241 pathways. Old 24-country runtime,
approval records and freeze manifests are archived/preserved exactly. Country
review dates are July-October 2027; individual current-evidence deadlines remain
unchanged, starting 10 November 2026. The 30 October expiry applies only to the
separate unapproved test artifact, not this routine-use release.

Code defaults to bank plus live research. Dedicated Climate search now receives
bounded known gaps, local coverage and dated evidence scope to seek updates and
supplements. Explicit `CLIMATE_RESEARCH_MODE=bank_only` still suppresses both
providers and cached live context. The hosted health check reported `bank_only`
on build `6f3d5e65e213`; a later authorized rollout must enable live research.
Search results do not automatically update the bank. Approval is permission to
use the bank, not independent certification: only 74 evidence and one pathway
were claim-verified; all 146 audit dispositions remain `unresolved-limited`.

Default startup passed all 146 countries, 344 identifiers and 438 country/sector
prompt/search-context checks. Full offline app suite: 1,990 passed, two skipped,
four documented Chromium hangs excluded, with normal Windows process permissions.
Final checks and supervised testing instructions are in the activation note.
Word design ancestry, the approved integration ancestor and unrelated user work
remain preserved. Keep this branch and its worktrees.

### 2026-10-27 All-country draft remediation and prompt qualifications

Continue from `docs/20261027_global-country-bank-remediation-results.md`.
All 146 banks have a new reproducible `2026.10.27.remediated` candidate and audit
disposition, covering inherited evidence/pathways. Bank commit
`7a89952dee352b408f6b79132ba61406b8981cb2` was pushed first on
`feat/global-country-bank-depth-20261026`; bank PR5 stays draft. The app pins it
immutably. Production's approved 24-country runtime and Word ancestry are preserved.

Candidates total 2,643 evidence/241 pathways; only 74 evidence and one pathway have
claim-level verification. All other claims carry explicit limits; all countries
remain `unresolved-limited` and draft/null. PNG numbers retained as verified expected
reach; bounded Chad reverse pathway and Tuvalu treaty/continuity evidence added;
Somalia chronology/denominators, Vietnam historical boundaries and Venezuela mirror
limits corrected. No automatic source certification or human approval.

Shared compaction retains qualifications, source locators, profile gaps/coverage and
pathway alternatives. Selection/grounding keep whole bundles under unchanged 6,000/
12,000 budgets; all pathway support must survive. Focused app: 121 passed; bank: 697 passed;
all 438 country/sector final prompts passed; 146 identities and 878 baseline hashes match;
post-publish reconstruction matches. Final offline app suite: 1,979 passed, two
skipped, four documented Chromium hangs excluded (579.52s). Follow-up launcher
validation: six passed, including two new empty-profile negative tests (14.52s).

Ignored bundle `data/climate-fcv-country-bank/releases/testing/20261027_global146-remediated-test.json`
expires 2026-10-30; fingerprint and supervised-test commands are in results. No paid/live
assessment, merge, approval, deployment, hosted setting or ITS port. Preserve branch
and both worktrees. Source review remains incomplete; browser/model and DOCX visual
acceptance remain separate gates.

### 2026-10-26 Approved country bank integrated on Word design base; not deployed

Branch `feat/country-bank-integration-20261026` builds on Word design commit
`3ab33b5`, with Word files unchanged. Pins bank `cccf251`: approved schema 1.1,
24 countries, 272 sources, 531 evidence records, 168 pathways. Carries over the
prepared approved-schema/expiry support from `3ee149e`, absent from the Word base.
Bank: 316 passed; app: 1,941 passed, two skipped, four known browser hangs deselected;
all 24 country selections/materializations passed. No merge, deployment, paid call,
hosted configuration or ITS change. Five country deadlines expire after 10 November 2026.
See `docs/20261026_approved-country-bank-integration.md` for approval provenance,
exact pins, checks, limitations and future deployment requirements. Preserve branches/worktrees.

### 2026-10-18 Climate graceful-degradation fixes deployed to production

Honduras IPF PAD (P181166) via the Climate lens produced zero recommendations and a
garbled sector-lens notice. Root cause: instrument resolved Unknown and is_mpa true
although the datasheet stated IPF with the MPA box unchecked, so
select_operational_guidance returned 0 permitted targets -> OPERATIONAL_GUIDANCE_WITHHELD
-> the recommendation compiler failed every candidate on the routing gate ->
raw_candidate_count 0. KEY INSIGHT: instrument routing feeds operational_guidance that
the recommendation prompt requires, so an unresolved route silently empties
recommendations. Four deterministic fixes (PR84, main 6f3d5e6), tests in
tests/test_climate_graceful_degradation.py: warning-code suppression in the reader
notice; honest none-generated vs none-admitted summary; debox unchecked datasheet MPA
checkbox so a plain IPF PAD is not misrouted as MPA; and _sole_document_instrument to
resolve the instrument when the datasheet grid is chunked past source_head[:8000].
Paid Express validation (smoke cd4cd2f, USD6): raw_candidate_count 5,
final_priority_count 5 (was 0), full readout, drafting targets the PAD, no garbled
notice. Deployed main 6f3d5e6 to the main FCV-AGENT service; 1168a8f stays rollback
reference; auto-deploy remains OFF (manual deploys). KNOWN REMAINING: Overview/5-min
narrative can still fall back; paid run hit the USD6 ceiling before reader_review, and
the original run was a genuine reviewer withhold (verdict revise,
PROJECT_FACT_UNSUPPORTED). Core findings/priorities unaffected. Handover:
20261018_ITS_Handover_climate-degradation-fixes.docx.

### 2026-10-18 Fresh Quality check completed and spending blocked

Read docs/20261018_final-quality-supervised-handover.md first. Fresh e106ded Quality
bank-only run completed all stages, ten native calls, four retained priorities.
Reservation USD 4.655988 of USD 6, not invoice. New one-run authorization consumed.
Reader revise preserved useful opening/Q1 with visible AWS-scope verification notes;
all exports preserve them. No automated factual certification. Human correction and
version-bound approval remain required; publication=false. Actual HTML/Word/packet,
hashes, drift409, browser tabs/non-first toggle and exact session restore verified.
All 12 Word pages inspected. Preview blocker restored live dep-dbaabqbrjlhs739gtn5g,
e106ded quality/bank_only, health200. Production1168a8f unchanged. Current source and
fresh evidence packaged for ITS; no merge, production deployment or further call.
Preserve branch/worktree, raw output and untracked final-reader test.

### 2026-10-18 Fresh paid Quality run authorized, not submitted

User explicitly approved one additional full bank-only Quality run up toUSD6.
Read docs/20261018_fresh-quality-six-dollar-allocation.md. Earlier three full-run
slots/ledgers remain consumed and untouched. New authorization record is
output/20261016-ipf-pilot-live-preflight/20261018_final-six-dollar-authorization.json;
exclusive lock will be final-quality-20261018-six.started.lock. Never repeat it.
Guard maximum only changes5to6USD; reservation math and analytical code unchanged.
173guard/pipeline tests passed. Offline8-page PID/IPF extraction passed; same-run
planning anchor plus added prompt/schema overhead USD4.572208, not a fresh-output
guarantee or invoice. Fresh ledger /tmp/fcv-pilot-final-quality-20261018-six.sqlite.
No provider call submitted yet. Verify deployedSHA/modes before upload, capture
all outputs/reservations, then restore blocker. No production deployment authorized.

### 2026-10-18 Combined candidate deployed and handover packaged

Read docs/20261018_combined-pilot-preview-results.md first. Combined app/source
cb1b38d is live on preview, quality/bank_only; blocker remains1microUSD. Original
Quality session and labelled manual-note fixture both pass unpaid HTML/Word/packet
checks, hashes and drift409. Full1879passed/4excluded plus final143focused tests.
Updated23-file ITS bundle:20261018_ITS-Climate-FCV-cb1b38d-handover.zip in the
existing output folder. No paid calls; last full paid acceptance remains856f583.
Production1168a8f unchanged. Production activation/operating allowance pending;
human source review and publicationfalse remain. This documentation-only follow-up
does not change the deployed/source commit. Preserve branch/worktree/raw artifacts.

### 2026-10-18 Step-by-Step handover repairs

Read docs/20261018_step-by-step-handover-integration.md. User approved release
preparation and inclusion of colleague's relevant repairs. His local344949f was
not available on GitHub (write access blocked); independently reproduced the three
bugs and fixed saved stage history, Refine context setup and document-type transport
including Step-by-Step browser consumption. Legacy recovery only where text exists.
Initial full suite1878passed/one compatibility failure; restored native Climate
history shape. Final full suite1879passed/four known Chromium hangs excluded,
305.37s; final browser field fix and connected checks143passed, including three new
browser cases not collected in that full run. No provider calls. Preview8671aa0
was deployed with bank_only/quality and existing1-microUSD blocker; next preview
will use the committed combined candidate. Production remains unchanged. Preserve
branch/worktree/output and untracked final-reader test. New bundle separates source,
historical856f583Quality and unpaid replay evidence. Country matching/classification
and the model-history40000-character cap remain reported limitations. No ITS port
acceptance, production promotion or operating allowance is implied.

### 2026-10-18 Targeted verification notes: offline candidate

Read docs/20261018_targeted-verification-notes.md for the latest follow-up. User
approved precise verification markers across opening/core answers/recommendations,
sentence-only omission where coherent, and fuller180-240-word core answers. Reviews
now explicitly choose verify/omit_sentence/withhold; legacy reviews keep old handling.
One correction/re-review remains; malformed/block findings stay closed. Unresolved
core advice is excluded from final-reader accepted-action support. Notes are visible
in browser/HTML/Word and bound to snapshots; raw revise and publication=false remain.
Final offline suite1866 passed/four known Chromium hangs excluded (284.30s). Browser
and Word saved-case preview checked. No fresh generation, paid call, merge or deploy.
Preview/ITS acceptance archive remain856f583; production1168a8f unchanged. All three
full-run slots consumed. New labelled preview is not a replacement acceptance packet.
Keep branch/worktree and preserved untracked output/test; no call queued.

### 2026-10-18 Bank-based supervised pilot: tested handover candidate

Read docs/20261018_ITS_supervised-pilot-acceptance.md first; it supersedes older
pending-run status. Tested application/preview 856f583, pinned bank 12a804f. User
accepted bank-only scope and a USD5 final-run cap. Quality completed all stages,
10 native calls, four priorities; conservative reservations USD4.467768, not invoice.
All three full-run slots consumed; zero separate smaller calls. No call queued.
Scope guidance now distinguishes selected airstrips from open urban choices; fresh
maintenance advice avoids unsupported revenue exclusions. This is generation
improvement, not proof of reliable semantic detection. Final reader review=revise:
minor opening retained, first answer falls back, other answers/priorities retained.
Full suite 1846 passed/four known Chromium hangs excluded. Actual HTML/Word/packet,
hashes, drift409, tabs/non-first disclosure and session restore verified. Word12pages.
Source archive and operating guide prepared for ITS. Publication remains false;
human source review and authenticated version-bound approval required before sharing.
Preview blocker restore live in dep-dba8bp0m7kps73fsasd0; health200. Production
1168a8f unchanged. No merge/deploy to production. Preserve branch/worktree and raw
untracked artifacts/test. No further paid run without a fresh explicit decision.

### 2026-10-17 Latest autonomous campaign: candidate, not release acceptance

Read docs/20261017_supervised-pilot-handover.md first; it supersedes the pending
campaign status below. App candidate/preview 03618ab; PR83 remains draft. Two of
three authorized full runs used, zero of five smaller calls. Smoke and Quality
produced five priorities and valid exports. Quality final reader review was blocked
locally by its exhausted conservative guard, not a successful review. Research was
bank-only because that guard rejects tools. No full live acceptance is claimed.
Quality REC-001 still blurs already-selected Phase 1 airstrips with open city/site
choices; human source correction is needed. Do not discard the other useful advice.
Full suite 1,832 passed/four known browser hangs excluded on f58c67a; final bounded
SDK guard-diagnostic fix 50 focused tests passed. Word rendering, packet hashes,
drift409, browser tabs/non-first priority and restored session checked.
Reservations USD5.778093 for this campaign, not invoices. Preview blocker restored
to 1 microUSD, health200 on 03618ab. Production remains 1168a8f unchanged. Publication
false. Preserve branch/worktree/output and untracked test. No call queued. Prepare
complete guarded pipeline budget offline before considering the unused third run;
do not reset consumed ledgers or repeat calibration merely to obtain a model pass.

### 2026-10-17 Proportionate review candidate prepared for supervised handover

Read docs/20261017_proportionate-review-readiness.md. User authorized autonomous
app-wide readiness work, up to three full paid app reviews and five smaller calls;
offline first, use fewer. No new campaign paid submission yet. Reader review v1.13,
conditional review v2.22, admission v2.4, renderer v2.24. Minor-only findings retain
prose with visible review notice and avoid repair; consequential issues withhold
only affected sections after the existing bounded repair. Structural failures and
block remain closed. Native reports no longer display the unreviewed executive
precursor beside reviewed prose. Browser/HTML/Word/snapshot agree; normal FCV unchanged.
Offline: 1,828 passed, four known Chromium hangs excluded; final presentation checks
109 passed plus two browser/manifest checks. Saved real review replay retains two
useful answers without changing revise. Full live candidate acceptance still pending.
Preview-only Smoke then Quality planned; no production deployment/merge, publication=false.

### 2026-10-17 Revised reader check completed after explicit approval

Read docs/20261017_dividends-live-results.md. User explicitly approved the prepared
Anthropic payload/destination; two calls completed, zero retries, USD0.921508
conservative reservations against USD2 (not invoice charges). Authorization consumed.
Fresh dividends prose is more useful and conditional; mechanical checks pass, but
semantic review returned revise and the reader remains unadmitted. Source review
confirms blended activity/airstrip criteria and finds additional scope qualifiers;
the historical hiring objection is overstrict. Preserve useful analysis and the
approved editorial v2; no new detection architecture or paid correction loop.
Raw result/review HTML use dividends-live-20261017 in the existing output folder.
Neither app was deployed or reconfigured; publication=false. Canonical reconciliation,
matching packet, named human approval and revised full-pipeline acceptance remain.

### 2026-10-17 Revised reader check prepared; automatic review blocked submission

User approved the v2 editorial HTML and next step. Read
docs/20261017_dividends-live-preflight.md. A two-call Anthropic reader compiler/review
check is frozen from a1508ef, with corrected saved Quality evidence, no editorial
answers in the input, no retries and a fresh USD2 reservation ceiling. Offline
request/guard/package checks passed. Automatic approval review rejected submission
before execution, requiring explicit authorization for this assessment/source
payload to Anthropic. Zero paid calls; no submission lock or remote job created.
Do not bypass the rejection or reuse consumed old allowances. Both deployed apps
and original artifacts remain unchanged; publication=false. New raw preparations
use dividends-live-20261017 in the existing untracked output directory.

### 2026-10-17 Useful conditional dividends and limitations-only reports

User endorsed the opening/priority style but requested stronger, useful interpretation
under the three questions. Read docs/20261017_dividends-framing-and-limitations.md.
The supplied Peace and Social Dividends report informs conditional trust, legitimacy,
livelihood, institutional and collective-resilience mechanisms; no explicit peace
objective or proven impact is required. Include credible FCV-related maladaptation
and practical benefit pathways, with source-grounded premises and uncertainty.
Analysis v2.13, judgments v2.17, reader v1.11, reader-review v1.12; renderer v2.23.
No schema, admission, rating scale, model-call or normal-FCV change. Browser/HTML/Word
now show only Limitations in place of the method section and duplicate source list;
separate guidance and internal provenance remain. Recommendation prompts unchanged.

Offline verification: 1,811 passed, four known hanging Chromium tests excluded,
317.60s. Five new checks failed then passed; connected tests and manifest check pass.
All three editorial answers and limitations visually inspected in existing Edge.
Review copy: output/20261016-ipf-pilot-live-preflight/
20261017_dividends-editorial-v2-browser.html (139/171/165-word answers). Opening,
ratings and four priorities retained; earlier source corrections carried into this
editorial copy. Original run/report/packet unchanged. This is not fresh generation,
a canonical approval packet or a model pass. Native review fallback remains honest.
No paid call/deployment; preview remains 460eaef with blocker restored, production
untouched, publication=false. Fresh model behavior and human approval still untested.

### 2026-10-17 Approved preview campaign completed; blocker restored

Read docs/20261017_preview-readiness-460eaef-results.md first. Both authorized
submissions are consumed: Smoke 0999c005-9be4-4558-bbf9-37e60348f5b0, Quality
13290d23-ae01-4bdc-8656-3dcbc3eeefef. Candidate 460eaef completed the technical
pipeline, exports, packet integrity/409 drift checks and exact session reload.
Quality retained four recommendations (356-381 words); second disclosure works;
12 Word pages rendered and visually inspected. Summary fallback and one withheld
REC-003 drafting block remain. Human source review found an unflagged REC-001
phasing error: four later-phase airstrips must not be called unselected Phase 1
sites. REC-004 avoids the historical revenue exclusion. Keep useful recommendations;
apply targeted offline corrections, regenerate matching exports/packet, and obtain
named organisational approval. Full analytical acceptance remains pending.

Preview blocker merge-restored; dep-db9s3njncjis73afgo90 live at 18:45:15 UTC on
460eaef, health ok/quality, branch unchanged and auto-deploy off. No runtime guard
probe was made. Production untouched. No further paid call authorized or queued.
Campaign artifacts use ipf-readiness-20261017-460eaef- in existing untracked
output directory. Original artifacts/locks preserved; publication_approved=false.
The older preparation entries below are historical and do not reopen authorization.

### 2026-10-17 Supervised-pilot source dispositions prepared

Read docs/20261017_supervised-pilot-disposition-and-acceptance.md before another
paid campaign. The full Pillar 3 sentence spans physical PDF pages 6-7 and links
sector revenues to sustainable O&M. Historical RG-006/REC-004 asset exclusion
remains unsupported and was missed by v2.21. The separate Smoke NARR-dividends
objection is more nuanced: PF-014 only records the estimate, but the whole source
supports a proposed revenue/O&M connection. Proposed wording removes the implied
dependence on sufficient overflight revenue for all benefits and asks whether/how
asset-level financing would work. Do not classify all maintenance linkage as
unsupported or transfer REC/RG IDs between these different assessments.

New offline artifacts use prefix 20261017_pilot-disposition- in the existing
untracked live-preflight output folder. Source-review HTML/JSON links the refined
style illustration and its newly generated packet. Five priorities and all displayed
sections preserved in HTML/Word text; PDF passage matches, packet hashes, 200 export,
409 reader drift and 409 canonical edit with stale reader checked. Network blocked,
zero provider calls, historical inputs unchanged. Packet snapshot:
9e518ccdf8479135b92fe4932d99cbec4906a9db6298404b3bf824e2f9b913db.
Human confirmation pending, publication=false; no borrowed model pass. Smoke
proposed wording is in the review companion only; saved revise/fallback untouched.
Local Edge brief visually inspected and report link exercised. Word layout was not
newly visually checked. Application unchanged from 9d0f547; no paid call/deployment.

The concrete next campaign is preview-only, one Smoke then at most one Quality
after technical conditions pass, with fresh approval for deployment and temporary
guard opening (no guaranteed dollar ceiling). Analytical flags remain for human
source disposition; technical completion is not report acceptance. No additional
run is authorized yet. Preserve all consumed locks and original artifacts. Named
approval in the existing authenticated organisational workflow against actual file
hashes remains required before sharing; the specific workflow is not yet recorded.

### 2026-10-17 Offline repair for contradictory aggregate review

User authorized addressing the Smoke contradiction. The initial review fallback
now preserves all explicitly passed cores only when verdict=revise, issues/targets/
reason codes are explicitly empty arrays, every core passes admission and no
admission errors exist. It retains revise and validation attention, recording
SEMANTIC_REVIEW_VERDICT_INVALID. Block, substantive reasons, unknown targets and
malformed/missing coverage keep their prior withholding behavior. No extra call,
repair loop, schema, prompt or budget change. Runtime admission metadata v2.3;
renderer v2.22. Compiler/reviewer/reader-review prompts remain v2.23/v2.21/v1.11.

Existing partial status displays Recommendations need review across browser,
HTML and Word: automated recommendation review was inconclusive; check sources
before sharing. No false claim that actions were withheld when all five remain.
The warning survives the separate short-priority-list fallback.

Verification: 1,806 passed, four known hanging Chromium-driver tests explicitly
excluded, 339.83 seconds. No complete browser-suite pass is claimed. Connected
pipeline/reader/core-admission checks: 252 passed; expanded warning cases: two passed.

Offline replay of the exact saved five candidates and conditional response retained
all five and their original action/narrative/limitation/caution text. Upstream inputs
were reconstructed from admitted saved records; this is not fresh generation or
a complete raw replay. The independent reader meaning failure/fallback remains.
Network blocked; packet200, stale-reader409, hashes and publication=false checked.
Local Edge notice and second priority/Practical considerations inspected. Artifacts
prefix 20261017_review-contradiction-replay- in the existing untracked output folder.

No paid call, deployment or merge for this fix. Preview last verified on 853771e,
blocking settings restored as below; the new fix is not deployed. Full live Quality
acceptance, the financing feedback/known REC-004 miss and named external review of
the actual packet/report hashes remain outstanding. Do not reuse the consumed
Smoke lock or run another paid assessment without fresh approval.

### 2026-10-17 Paid readiness campaign stopped after incomplete Smoke

User approved the concrete preview-only deployment, temporary guard opening and
Smoke-to-Quality plan. Candidate 853771e is now deployed on the existing Climate
preview; auto-deploy remains off. One paid Smoke assessment ran:
8dda1436-c4b5-4342-93f1-deb7953c21c9. Complete PDF extraction, research and all
ten native calls returned, but five valid/admitted candidates became zero priorities.
Conditional review said revise while all five core records passed and no issues
or targets were supplied. The unresolved-target fallback suppressed everything.
Offline replay confirms valid source IDs and five valid core reviews: do not
misdiagnose this as a parsing or unresolved-source failure. The final reader also
remained withheld after bounded correction. Quality was not submitted and no
additional paid assessment is queued or authorized. See
docs/20261017_supervised-readiness-smoke-result.md for diagnosis and next step.

Diagnostic session/HTML/DOCX/review packet saved under the existing output folder,
prefix ipf-readiness-20261017-853771e-smoke-. Packet hashes and draft notices passed;
live stale-reader export rejected with 409. Publication remains false. These are
incomplete Smoke exports, not live acceptance or Word visual-layout acceptance.
Native usage 255,394 input / 24,758 output tokens excludes upstream helpers; actual
invoice cost is unavailable. Historical reservations were not reused or reset.

Preview srv-d6gsivcr85hc73a2833g, fix/climate-opcs-parity, free plan, is restored
to Quality and blocking settings MICROUSD=1 / DB=/tmp/fcv-ipf-readiness-20261017-853771e-post.sqlite.
Restore dep-db9qrvu1egvs738a1kog became live on 853771e at 17:20:18 UTC; health
confirmed same build/Quality. Merge acknowledgement, deploy and health are the
restoration evidence; live guard hook not independently inspected or provider-probed.
Production srv-d6de99jh46gs73d0jjrg unchanged, main, health build 1168a8f2ab2a.
No merge/production deploy/plan change. Preserve branch/worktree, consumed Smoke
lock, historical artifacts and pre-existing untracked test. The Quality lock is absent.

Next: reproduce this contradiction offline and prepare narrow handling that keeps
explicitly passed cores for supervised review while flagging the inconsistency;
do not silently certify a pass. The earlier REC-004 detection miss remains unresolved.
Full Quality pipeline/export acceptance and named external source/file-bound
human approval are still required before sharing. A fresh paid assessment requires
new approval after the handling change and checks are concrete.

### 2026-10-17 Main FCV recommendation writing benchmark

User selected main FCV's style, depth and tone. Compiler v2.23 now targets about
300-500 words in four to six paragraphs when warranted, with substantive rationale,
direct recommendations and related practical edits/preparation work. Proposed
operational arrangements remain proposals; source/authority distinctions remain.
The prose disclosure layout is retained under the new title Practical considerations.
After reading the illustration, the user approved its fuller style and asked for
task-team notes instead of model-facing caveats. The prompt and editorial example
now focus those notes on open questions, practical checks and preparation decisions.
Narrative schema description
aligned within the existing size budget; no new fields, admission rule, reviewer
or call limit. Conditional review v2.21 and final-reader review v1.11 unchanged.

Renderer v2.21 fixes the specific negated-responsiveness false positive that hid
the first two saved narratives. Unsupported positive occurrences still trigger
the existing fallback. See docs/20261017_main-fcv-recommendation-style.md.
Focused checks: 373 passed with four known hanging browser tests excluded.
New untracked illustration prefix: output/20261016-ipf-pilot-live-preflight/
20261017_main-fcv-style-refined-. The earlier main-fcv-style example is preserved.
REC-001 and REC-004 are explicit editorial examples, 346/375 words, and all five
considerations sections are tidied. Other narratives/actions and canonical facts/judgments
are preserved. All five
narratives survive browser/HTML/in-memory Word rendering. No fresh generation,
source approval or new review packet is claimed for this style illustration.
The final title/prose disclosure checks passed all 11 affected contracts.
Final broader suite: 1,799 passed, four known hanging browser tests excluded,
253.18 seconds. Final local Edge card/considerations visually inspected. The
isolated browser had only a missing favicon; no application JavaScript error.
Hashes/source preservation verified in the refined illustration's verification.json.

Fresh v2.23 generation and full live acceptance remain outstanding. A new paid
readiness run is authorized as recorded above, with deployment/execution preparation
still pending. The real
REC-004 semantic detection miss is unresolved; human source review and external
snapshot/file-bound approval remain necessary. No provider call or deployment;
publication=false. Keep the existing branch/worktree and untracked artifacts.

### 2026-10-17 Recommendation details prose

User-approved presentation change: Climate Recommendation details now uses the
existing limitation/caution paragraphs, conditional further work and compact
lead/confidence or distinct timing notes. Repeated action/completion rows and
drafting-status/guidance IDs are removed from the disclosure; suggested wording
keeps its destination. Browser, HTML and DOCX agree. Canonical data, visible
actions, normal FCV, schemas and admission checks are unchanged. Recommendation
compiler v2.22, renderer v2.20; conditional review v2.21 and reader review v1.11.
Fresh v2.22 generation remains untested. See
docs/20261017_recommendation-details-prose.md for evidence and preview hashes.

356 focused checks passed; broader suite 1,794 passed, four known hanging browser
checks excluded. Local Edge disclosure and all nine Word pages inspected. New
untracked preview prefix: output/20261016-ipf-pilot-live-preflight/
20261017_recommendation-details-. This is an editorial review copy with two
explicit REC-004 prose edits, not a fresh model result or human approval. Packet
hashes verified; stale reader rejected. Native Summary remains a fallback.

The real REC-004 semantic miss remains unresolved in automated detection. Human
source review of consequential claims, handling of the known financing finding,
and external version/file-bound approval are needed before sharing. Full live
pipeline/export acceptance remains outstanding. No provider call, deployment or
merge; publication=false. No further paid call authorized. Preview last recorded
at 98048797116a; production unchanged. Preserve this branch/worktree and untracked
output/ and tests/test_climate_final_reader.py.

### 2026-10-17 Recommendation-review detection still fails

See docs/20261017_recommendation-review-calibration.md. Normal conditional review
v2.20 missed the known REC-004 financing exclusion and objected to REC-002/003.
Source inspection supports the named sites and distinguishes proposed arrangements
from existing commitments. Recommendation/compiler review prompts now v2.21:
independent premises, inclusion/exclusion evidence, proposal scope and linked
footnotes. No schema/admission/renderer changes. The paid v2.21 recheck removed the
two objections but still passed REC-004. TARGETED DETECTION FAILED despite model
verdict pass. Keep the known finding for named human source review; do not claim
the automatic gate is reliable or discard all otherwise useful advice.

One additional $1 explicitly approved and consumed for the recheck. Total campaign
reservations $2.427104 of $3 (not invoices); no further call authorized. The reduced
replay was blocked offline before any submission. Full acceptance/deployment was
deferred; preview remains 98048797116a, publication=false. Earlier sentence and
proposition adjudication attempts also missed real defects; do not repeat them as
an assumed fix. Current generation instruction changes remain untested live.
Verification: 200 focused tests and 1,790 broader tests passed; four known hanging
Chromium-driver checks excluded. No complete browser-suite or full acceptance pass.

### 2026-10-17 Bounded calibration result

See docs/20261017_calibration-live-results.md. Three isolated calls on aa653e0:
saved corrected reader now passes; synthetic batch catches exactly three planted
defects and leaves four qualified inferences unflagged; all five raw recommendation
candidates name a document/section/edit in the visible action. No retries. The
existing guard reserved $1.154676 under a $2 ceiling, not a verified invoice.
Offline schema, exact-quote, target-set and saved-reader application checks passed.

Do not label this full acceptance: REC-004 inherits RG-006's unsupported assertion
that local airstrips sit outside the airport revenue stream. The useful maintenance
question can remain, but that exclusion is not established by PF-023/PF-024. Raw
candidates have not undergone downstream semantic review. Preserve this concern
for the normal review boundary; no raw output was edited or manually approved.
Preview remains 98048797116a, production unchanged, publication=false. No further
call queued. Artifacts and hashes are recorded in the dated results note.

### 2026-10-17 Reader calibration and visible action specificity

User authorized whole-record reviewer calibration and closer alignment with normal
FCV's concrete document-edit advice. Recommendation prompt v2.20 now leads the
visible action paragraph with the current document, permitted section and specific
project element to change. Reader review v1.11 checks qualifications across the
record and the supplied source passage, while still rejecting invented premises,
targeting and completed-status claims. No new gate, schema or renderer change.
See docs/20261017_reader-calibration-and-action-specificity.md for the rationale,
positive/negative calibration cases and visible-action evaluation criteria.
No new paid call or deployment; the last real review remains revise. Publication
approval remains false. Model behavior and end-to-end acceptance remain unproven.
Verification: 1,790 tests passed in 446.80 seconds; the four previously hanging
Chromium-driver tests were explicitly deselected. Focused checks first found only
the expected recommendation-version assertion, updated and verified passing.
Diff whitespace check passed. These checks do not prove improved model judgments.

### 2026-10-17 Saved reader meaning review

See docs/20261017_reader-meaning-live-check.md. The single approved review ran:
37,729 input/366 output tokens, 4 seconds, no retry. Verdict revise; passed=false;
publication=false. One remaining objection to the possible Challenge Fund appears
to be a reviewer false positive: PF-025 is cited, its original passage supports the
exploratory fund and community enterprises, and the full reader explicitly says
the fund is only to be explored. No claim of fund targeting displaced/vulnerable
groups is made. Preserve the failed verdict; do not silently override it.
Next: general reviewer calibration on whole-record qualifications and actual
claimed scope, using this as a development case. No additional paid call, source
code change, production change or preview budget change was made.

### 2026-10-16 Targeted reader correction and editorial length

See docs/20261016_reader-correction-live-check.md. One explicitly approved isolated
Anthropic correction call returned all three exact edits (16,979 input/447 output
tokens, 5.016 seconds runner time). Native schema accepted; merge checks passed.
The old 200-word cap rejected a 202-word finding, so no meaning review ran.

User then approved advisory reader word targets with generous hard ceilings.
Native Summary now allows nonempty prose up to 500 words and each finding up to
400; existing writing targets, evidence/numeric/date checks and mandatory meaning
review remain. Strict Summary callers unchanged. Offline replay admits the saved
corrected prose mechanically and still withholds it without a real meaning review.
No additional paid call; preview spend guard remains; publication=false.
Preview deployment dep-db98qcifngtc739asn0g went live at 20:48:38 UTC on
98048797116a22f2bc36a961c10ee2a070d10285; health confirms build 98048797116a
and status ok. Production unchanged; end-to-end acceptance remains outstanding.
Verification: 1,789 passed in the suite excluding four Chromium-launch checks;
one stale research-handoff assertion updated for the earlier 700-character quote
allowance, then all 11 tests in that file passed. No research runtime change.
Unrestricted suite stalled on its Playwright driver child and was interrupted.
Four browser-driver tests remain unverified; do not claim a complete suite pass.

### 2026-10-16 Paid repair acceptance and offline follow-up

User authorized one new paid quality run, not a repeat against the consumed $5
campaign. Submitted once via fresh Edge session ipf-repair-acceptance on preview
ea88abe9cabf82629472580b50cf028f40a76e06 (code repair 4f68489), deployment
dep-db96sabodcbs739htv40. Complete standard public Somalia PID; extraction 21,988
characters, no warnings. Assessment 2c30863d-cdc1-4a29-939d-25c368aeb2d0 ran
18:45:33-18:49:24 UTC (231 seconds), HTTP 200, correct PID/IPF/MPA routing.

Research repair improved admission: first attempt, 23.265 seconds, 12 native
passages admitted/10 retained, six selected claims from three sources; grounding
bank+research, warning none. No research retry. Research remains labelled partial:
some provider excerpts are fragments, publication dates missing, and historical
events are not current site conditions. The January 2026 Somalia CCDR URL opened
independently; UN and ReliefWeb URLs could not be reopened by the review browser.
Do not interpret admission as complete source or analytical verification.

Five priorities admitted, with concrete concept-description, implementation and
results-framework changes. A drafting correction passed re-review. Generic repeated
next-gate reviewer wording is absent; project-cycle rows still repeat some action
text. Final-reader prechecks passed and meaning review ran, flagging causal
overstatement and site/absence scope. Its targeted correction failed immediately
with provider HTTP400/schema_rejected, so Summary remains visibly fallback. This
is NOT a release pass. Pipeline usage 360,090 input/29,302 output tokens excludes
research/preprocessing and is not a complete bill. Ten returned pipeline calls,
one rejected correction; no OOM, timeout, restart or gateway failure observed.

Saved artifacts in output/20261016-ipf-pilot-live-preflight/ with prefix
somalia-repair-acceptance-: session.json, review-packet.zip, report.docx, report.html,
summary.png, browser-detailed.html, render-logs.json. Packet file hashes, run ID,
draft notices and publication_approved=false verified. Snapshot SHA256:
ed1855f6c51799317be24746fb031fc8a7964be2bcd94a47f8396ffc710c29c9.
Summary screenshot inspected, fourth card toggled, Detailed tab opened. Word was
checked for content, not visual layout. Historical evidence is not rewritten.

Paid guard restored: FCV_PILOT_BUDGET_MICROUSD=1, ledger
/tmp/fcv-ipf-pilot-20261016-post-repair-acceptance.sqlite. Deployment
dep-db974omk1f9s738mgdk0 live at 18:53:40 UTC, still ea88abe. No second assessment.

Offline follow-up identified minimum:0 on reader_correction.paragraph_index, which
Anthropic's native JSON schema does not support. Removed only that transport
constraint; local integer/range checks, exact-edit boundaries and independent
meaning review remain. Raw provider message was not retained, so no exact schema
path was supplied by the live error; this is a demonstrated compatibility defect,
not a claim of a successful post-fix provider run. Regression first failed on this
stage only; all nine schemas now checked for unsupported bounds, plus negative,
out-of-range, boolean and fractional patch-index rejection. 174 connected
client/pipeline/schema tests passed in normal permissions after sandbox-only Temp
setup errors. Full-suite gap from prior repair remains; not rerun here.

User spotted lowercase pid. Shared reader now displays PID in recommendation prose
and drafting destination labels; internal assessment/routes/evidence remain intact.
Browser/HTML/Word consume the same projection. 100 renderer/review-packet tests pass,
including original-assessment immutability and both export casing checks. No new
prompt or acceptance gate. These offline follow-ups are not yet live-tested.
Production/main/ITS untouched; PR83 remains draft, publication_approved=false.

Follow-up fixes committed/pushed as 4d4f4e0b97a4d6bf34e101a4550e8217e24c4d78.
After user's proceed, preview deployed with the paid guard still active (no env
change), deployment dep-db97us61egvs73cqejfg live 19:49:26 UTC. /health verified
build 4d4f4e0b97a4, quality mode, status=ok. No assessment submitted after this fix;
provider acceptance of the corrected schema remains untested live.

### 2026-10-16 Repair after acceptance; no further paid run

User requested the underlying research/reader failures fixed, tolerance for minor
imperfections, more specific document/preparation actions without repetitive review-
gate prose, and comparison with normal FCV while retaining Climate core functions.

Confirmed integration mismatch: Climate search had no allowed_domains, while
passage admission accepted only TRUSTED_CLIMATE_HOST_SUFFIXES. Search now uses that
same list. Latest live logs had 22/28 then 18/24 invalid-source candidates (including
metadata hits); those counters combine missing URLs and disallowed sources, so no
claim is made about exact rejected hosts. Raw citation objects were not retained.
The separate 150-character hard rejection is relaxed to 700 (existing claim-text
bound), preserving whole native passages and qualifications through all three
research boundaries. Total packet remains 12,000 characters; no extra calls/retries,
source-domain relaxation, fabricated quote, or substring clipping was introduced.

Final-reader format normalization removes empty/punctuation-only entries and folds
excess paragraph breaks while preserving substantive text and IDs. Both pass and
block reviewer outcomes are regression-tested. Replaying the actual failed reader
offline changes READER_STRUCTURE_INVALID to no precheck issues, so it is eligible
for meaning review. No meaning-review pass or analytical acceptance is implied.
Recommendation prompt v2.19 targets concrete edits/decisions in the current document
and permitted section, completion evidence, and relevant later preparation tasks.
Removed the unconditional reviewer-at-next-gate sentence; no new admission gates.
Normalization v2.12. Core FCV route is unchanged.

Normal-FCV comparison: core preserves whole longer provider quotations, separates
source evidence from uncited model interpretation, labels single-source evidence
limited, and asks directly for document elements and specific actions. Adopted
whole-passage handling and document specificity; retained Climate's source/meaning
checks, climate pathways, instruments and time horizons. Its two-source/country-
coverage threshold still governs live grounding; single-source proof is retained
for inspection but not relabelled complete. This is a remaining product distinction,
not proof the quote is false. Broadening partial-grounding use is outside this fix.

Four regression failures reproduced before repair, then all four passed. Connected
suite initially 314 passed/one stale prompt-version assertion, subsequently updated.
Final connected suite: 338 passed in 80.29 seconds, including normal-FCV research,
Climate research/pipeline/client/render/packet and updated recommendation prompt
contracts. Independent read-only review found no functional blocker; its stale
negated-phrase prompt-test finding was corrected and all three prompt tests passed.
Pinned bank submodule verified at 12a804fe. Diff whitespace checks passed.
Full-suite attempt was interrupted after progress stalled before the 20% marker;
no full-suite pass or definitive cause is claimed. Test Python PID23836 was confirmed
gone afterward. This remains a broader verification gap, separate from the 338
passing connected checks. No live model calls or production change; preview remains blocked from paid calls
after the prior run. publication_approved=false. No generalization claim.

Repair committed/pushed as 4f684890b96b445f86b51754660fa0debe8281fe. Preview
srv-d6gsivcr85hc73a2833g remains on fix/climate-opcs-parity, auto-deploy off.
Reapplied budget=1 microUSD with fresh ledger
/tmp/fcv-ipf-pilot-20261016-repair-blocked.sqlite, triggering deployment
dep-db96m5mq1p3s73apmovg. Confirmed live 18:22:24 UTC; /health returned build
4f684890b96b, status=ok, quality mode, research budget=150 seconds. Deployment
error-log query returned no entries. No model assessment submitted. Existing
browser results remain historical until a separately authorized new run.

### 2026-10-16 Safeguards browser acceptance: incomplete, not a release pass

Exactly one authorized quality run on preview b977196f7ab0d126b68d7b74d162120aafe55097,
deployment dep-db95mg67bikc73dqdtt0, using the complete standard public Somalia PID.
Assessment cf075325-7b1b-44cd-bc8b-cd4e12ff6ad3 ran 17:24:49-17:29:01 UTC (about
251 seconds), HTTP 200. Nine pipeline calls returned end_turn, including one
bounded drafting correction/re-review. No timeout, OOM, restart or gateway failure
observed. Pipeline usage 318036 input/31306 output tokens excludes research and
preprocessing; it is not a complete bill. No second assessment was submitted.

Confirmed PID/IPF/is_mpa=true. Reader compiler v1.9 used the updated candidate;
all generated reader evidence IDs exist in the current support registry. However,
NARR-inclusion contained three paragraphs, the third only ".". The one-or-two
paragraph precheck rejected it as READER_STRUCTURE_INVALID, skipped meaning review,
and withheld the final reader. Summary falls back visibly. This is a format failure,
not evidence of a consequential analytical error, but the intended reader path
remains unaccepted. A general normalization/schema correction should preserve
substantive text and all evidence/meaning gates; do not patch this case's prose.

Research remains rejected: two attempts each retain one usable passage. Admission
counts (candidates/invalid_source/missing_quote/overlong_quote/admitted/retained):
28/22/4/1/1/1 then 24/18/4/1/1/1; missing_title and duplicate both zero. Invalid_source
combines missing or non-allowlisted HTTPS URLs, and metadata-only hits count as
candidates. These counts locate the admission bottleneck, not its provider-level
cause; raw citation objects were not retained. Grounding stayed bank-only with
climate_research_insufficient. Do not lower provenance checks to obtain a pass.

Five priority cores were admitted by conditional review. REC-004 current-document
drafting was flagged DRAFTING_SCOPE_UNSUPPORTED, corrected once, then withheld after
re-review. Its priority core remains available. Final validation also records
GAP_PROJECT_REF_INVALID and READINESS_FLAGS_NOT_ACCEPTED. Browser Summary/Detailed
display incomplete-evidence and unverified-Summary notices. Existing commitments,
concept-stage uncertainty and SURP II precedent are distinguished in the visible
report. This inspection is not independent human analytical sign-off or holdout
acceptance; valid IDs alone do not prove meaning or major-error recall.

Artifacts in output/20261016-ipf-pilot-live-preflight/, all with prefix
somalia-safeguards-acceptance-: session.json, review-packet.zip, report.docx,
report.html, summary.png, browser-detailed.html and render-logs.json. Verification
script verify_safeguards_acceptance.py is uncommitted experiment scaffolding.
Packet file hashes, run identity, snapshot hash in both packet reports, draft and
fallback notices all verified. Snapshot SHA256:
7a57f35a7c7ae0567033340d64d8e4ec7a2af294c40e51b3d94707807b7a4c0b.
publication_approved remains false. Word content verified, not visual layout.
Summary screenshot inspected, fourth accordion exercised, Detailed tab inspected
and browser HTML preserved. Dedicated Edge session ipf-safeguards-acceptance stays
open. Previous Edge session controls stalled; no old session was closed.

After all exports, restored FCV_PILOT_BUDGET_MICROUSD=1 and fresh ledger
/tmp/fcv-ipf-pilot-20261016-post-safeguards-acceptance.sqlite, triggering deployment
dep-db9608mq1p3s73cv9gs0, confirmed live at 17:35:40 UTC. Production
unchanged, PR83 remains draft. Next work: general reader format resilience and
research admission diagnosis, then broader source-reviewed supervised IPF acceptance.
No new paid run is authorized by this handoff. Prior full-suite verification gap
remains; this browser run does not replace it.

### 2026-10-16 Updated-candidate acceptance run authorized

User requested "proceed with acceptance on run" after safeguards were pushed.
Treat as one complete browser quality acceptance run, same existing model/token/
retry/time limits and previously explained no fixed-dollar guarantee; no automatic
repeat. Preview branch fix/climate-opcs-parity targets b977196. Cleared the two
experimental guard variables, triggering deployment. Verify live SHA and quality
mode before submitting. Standard complete public Somalia PID is a development
workflow check, not an independent holdout. Preserve new artifacts with prefix
somalia-safeguards-acceptance-. Restore paid-call blocking after exports. Production
and publication approval remain unchanged.

### 2026-10-16 General safeguards; focused verification passed

User authorized general safeguards rather than a Somalia-specific patch. Reader
compiler provider schema now enumerates only this request's support IDs and rejects
an empty support registry before any provider call. No ID mapping or quote repair
is introduced. Provider constraints supplement, not replace, application validation
and independent meaning review: a valid ID can still be semantically misused.

Narrative validation checks evidence even when length is invalid. Findings target
70-180 words with admission slack to 200; factual/numeric/date/meaning checks remain.
Unrepairable reader precheck codes propagate to final validation. Compiler/correction
versions v1.9/v1.6; normalization v2.11. Historical invalid final reader still fails
offline with READER_EVIDENCE_INVALID rather than a misleading length-only diagnosis.

Research now logs fixed numeric admission counters (candidates, invalid source,
missing title/quote, overlong quote, duplicate, admitted and retained). No text,
title or URL is logged. Existing provenance checks and budgets remain unchanged.
Counts are bounded by input limits; entries beyond the 24-passage collection cap
have no separate counter. These diagnostics do not establish the cause of the live
research failure: raw provider citations were not retained in that run. Do not
claim research reliability repaired or lower its evidence gate to force a pass.

New regressions initially: 7 failed, 1 passed; after implementation all 8 pass.
Connected client/pipeline/research/renderer/review-packet suite: 312 passed in 57.55s.
Independent read-only review: no blocker. Full-suite verification is incomplete.
The initial full run used Windows cp1252 and failed encoding a Unicode frontend
symbol; rerunning with python -X utf8 passed that point. That run then stalled in
Playwright browser checks. The headless browser exited but its test-owned driver
remained hung; stopping driver50560 (parent test Python14128) released the suite.
A later test-owned driver52564 stalled similarly. Stopped that driver and the suite;
no interactive browser sessions were closed. These forced stops are not test passes,
and no full-suite pass is claimed. No product/browser configuration was changed.
312 connected tests and offline replay are the current verification evidence.
No paid model calls, deployment, production change or publication approval.
PR83 stays draft; repeat the full UTF-8 suite when browser tooling is healthy.

Remaining acceptance: diagnose research from actual admission evidence on a later
authorized run; confirm provider-constrained generation live; test source-reviewed
IPF document families beyond development examples. Existing supervised acceptance
plan remains the governing generalization boundary; unit tests are not model-recall
or human-workflow acceptance. Human review includes unflagged consequential claims.

### 2026-10-16 Full browser quality run: not accepted for release

Ran exactly one authorized Express quality assessment on the complete standard
Somalia PID, Climate-FCV lens, fresh Edge session ipf-full-quality. Preview build
930c8d383fbb44ff1948f64fbf55d0ba2adedbad, deployment dep-db94dtqjnfac73ahd4e0.
Assessment ID: 573f117c-8bee-4229-b200-6b7f761269be. Started 15:59:32 UTC,
completed 16:03:15 UTC (about 223 seconds), HTTP 200. No automatic rerun.

MPA repair confirmed live: PID, base IPF, is_mpa=true, evidence note
mpa_marker:primary_operation_description. Four priorities were admitted and the
conditional recommendation reviewer passed. The report credits existing selection
criteria, weather/early-warning investments, consultation commitments and planned
O&M frameworks; no repeat of the false internal-metadata/document contradiction
was found in the rendered report. Recommendations distinguish concept-stage
unknowns and exploratory funding from established omissions or commitments.
This is a development-case check, not independent analytical acceptance.

Two release gaps remain:
- Research executed with the experimental dollar guard disabled. Attempt 1
  retained one passage/claim from one source; attempt 2 had zero received passages
  and three invalid selections. Gate rejected the partial bundle, leaving
  bank-only grounding / climate_research_insufficient. This is not a budget or
  timeout failure. Short-passage admission needs investigation using actual
  provider evidence; do not relax provenance checks or fabricate missing quotes.
- Final reader compilation returned, but its NARR-inclusion cited nonexistent
  PF-046. The precheck also recorded 182 words against a 180-word ceiling. The
  missing reference makes the record ineligible for meaning review; reader_review
  is empty, no reader correction ran, and FINAL_READER_WITHHELD triggered the
  explicit fallback Summary. Do not describe this as a mere length problem.
  Diagnostic reporting currently exposes only the length issue, concealing the
  invalid-reference reason. Preserve fail-closed evidence checks when repairing.

Seven pipeline model calls returned normally; no timeout, OOM, worker restart or
5xx appeared in the saved run-window logs. Pipeline-only token usage: 216445 input,
26787 output, no cache tokens. This excludes research and preprocessing and is
not a total invoice. Duration is explained by these actual stage timings plus
about 42 seconds of research, not by the UI's generic 10-12 minute estimate.

Browser checks: non-first priority accordion toggled, Summary/Detailed switched,
Summary screenshot viewed, Detailed DOM saved, session saved, and actual HTML,
Word and review packet downloaded. Packet hashes all verified; both packet report
formats contain draft/human-review and fallback notices plus snapshot ID
 dbd5c836076b1aaa96280ba607aa3f624995774ed5dd0e9740d29502aec683a1.
publication_approved remains false. Word content checked, no visual layout claim.

Artifacts (uncommitted): output/20261016-ipf-pilot-live-preflight/ with prefix
somalia-full-quality-: session.json, browser-detailed.html, render-logs.json,
Climate-FCV-Verified-Assessment-2026-10-16.html,
FCV-Recommendations-Note-2026-10-16.docx,
Climate-FCV-Review-Packet-2026-10-16.zip.
Screenshot: output/playwright/.playwright-cli/page-2026-10-16T16-05-23-602Z.png.

After collecting exports, restored FCV_PILOT_BUDGET_MICROUSD=1 with new ledger
/tmp/fcv-ipf-pilot-20261016-post-full-run.sqlite. Deployment
dep-db94p60473hc73b18bmg confirmed live at 16:12:33 UTC with that block.
Production untouched; PR83 remains draft; no publication approval.

### 2026-10-16 One complete paid quality run authorized

User replied proceed to the explicit choice of one complete run without a fixed
dollar guarantee, retaining application token/retry/time limits. This authorizes
one browser Express quality run on the complete public Somalia PID with Climate
lens and Sonnet 5.5; no automatic repeat or follow-on calls. Cleared both guard env
values on the isolated preview. Deployment dep-db94dtqjnfac73ahd4e0 targets
930c8d383fbb44ff1948f64fbf55d0ba2adedbad. Verify live SHA before upload. No production
change or publication approval. Restore paid-call blocking after artifacts finish.
The pending decision recorded below is superseded by this authorization.

### 2026-10-16 Fixed preview staged; next paid-run terms pending

Isolated fcv-agent-climate-smoke service srv-d6gsivcr85hc73a2833g is live at
cc92b19aaa415bcc1ca04dc2918ed61ba995f154, deployment dep-db9487rrjlhs73c7elc0.
Health confirms build cc92b19aaa41 and quality mode. Paid calls are blocked:
FCV_PILOT_BUDGET_MICROUSD=1 with a new readiness-only ledger at
/tmp/fcv-ipf-pilot-20261016-mpa-readiness.sqlite. The old smoke/quality allowances
were not regranted. No model calls were made. Production remains unchanged.

The current guard rejects web tools independent of its dollar allowance. Raising
the allowance alone cannot validate a complete research-enabled run. Provider
web-search documentation says search results also incur input tokens through
search iterations; max_uses limits searches, not a total dollar charge. Task
budgets are advisory and cannot replace a hard spending cap. No speculative
web-search cost bound or new budget-control implementation was introduced.

Concrete proposed next test: one browser Express quality run, Climate-FCV lens,
same complete public Somalia PID, Sonnet 5.5, fresh assessment session, existing
application call/token/retry/time limits; no follow-on actions or automatic rerun.
Verify MPA routing, usable research and completed required review stages, then
inspect consequential claims and actual Word/HTML/review-packet exports. Report
provider token usage and costs separately from prior reservations. This is a
development-case acceptance check, not independent holdout or publication approval.

User decision still needed: explicitly authorize that one run without the
experimental dollar-reservation guard, or retain a hard dollar ceiling and first
arrange provider-side spending controls. The previous USD5 authorization must not
be silently relaxed. Do not clear the two guard env vars until that decision.
References checked 2026-10-16: Anthropic web-search-tool, pricing and task-budgets
documentation at platform.claude.com. Research currently allows max_uses3 for core
and max_uses2 for Climate; existing Climate attempts/continuation remain bounded.

### 2026-10-16 MPA routing repair; local verification

User authorized fixing the browser-test defect, with another paid review only
when ready. Added conservative whole-primary-document matching for explicit
current-operation MPA self-descriptions after the header window. The real Somalia
PDF now resolves PID + IPF + MPA through the app's extractor and receives
GUIDE-MPA-PROGRAM-LAYER. Tests also cover three positive phrasings and exclude
other-project, historical, negated, future and supporting-document references.
The body matcher is deliberately narrow, not a general language classifier.

Facts v2.9, recommendations v2.18 and conditional review v2.20 distinguish
application operation_context from uploaded evidence: metadata mismatches are
not source-document inconsistencies. This is a prompt safeguard, not proof of
model compliance. Saved earlier reports are unchanged and remain unapproved.

Observed three failing routing regressions and a failing prompt-boundary check
before implementation. All 212 focused runtime/integrity/guidance/pipeline tests
pass after repair and prompt-version expectation updates. Read-only review found
no blocker; diff whitespace checks pass. Full regression suite: 1,757 passed
in 1,084.13 seconds (18:04), exit 0. Repair commit cf28827 is pushed to PR 83.

The short live run was the dedicated Climate-FCV route, not ordinary core FCV.
Quality provider timings: facts 47.5s, analysis 29.3s, judgments 35.7s,
recommendations 37.1s, drafting/correction 14.2s, initial conditional review 7.9s.
Web research was blocked; later correction review and reader compilation were
blocked by the conservative spend guard. A fallback report returned in 178s,
which is not equivalent to a completed usual ten-minute full FCV run.

No new paid calls or deployment. Do not reset old phase ledgers or treat the
user's willingness to pay later as a new quantified budget. Next live acceptance
must identify the route, allow research/review to finish within an agreed bound,
and distinguish fallback output from a complete quality pass. Production unchanged;
publication_approved=false; named human acceptance remains required.

### 2026-10-16 Browser smoke and quality campaign completed with acceptance gaps

Tested deployed e8a2d8c on the isolated free preview through visible Edge using
the complete standard Somalia PID. Health confirmed each run mode and SHA before
upload. Smoke ran 14:35:58-14:38:06 UTC; quality ran 14:47:20-14:50:18 UTC.
Both Express requests returned HTTP 200; extraction yielded 21,988 characters with
zero warnings. No run-stage requests are expected on this Express route.
The browser reused assessment_id d7aedb1d-25e2-423a-b08c-c043f5b9860e after
Start new analysis, so distinguish runs by timestamps, deployment and mode.

Conservative nonrefundable reservations: smoke USD 0.989790 of 1; quality
USD 3.691442 of 4; combined USD 4.681232 of the authorized 5. These are upper
reservations, not billed usage. Do not restart/redeploy and regrant these budgets.
Both runs blocked web tools and used candidate SOM bank-only context. Smoke's
later correction/reader review was blocked; quality's correction review and
reader compiler were blocked. Both rendered fallback output with the visible
automated-Summary-not-independently-verified warning. No full analytical pass.

Quality produced four priorities. Source comparison credits planned measures,
retains the unsettled city/activity lists and tentative Challenge Fund, and
qualifies uncertain gaps. One unsupported drafting block was suppressed.
Substantive unresolved defect: operation_context.is_mpa=false despite the PID's
explicit MPA Phase 1 description (printed p. 4). Generated readiness flags wrongly
describe this internal mismatch as a document inconsistency. Resolver currently
checks only source_head[:8000]; the first standalone MPA marker is at character
11815 in pypdf extraction. Fix routing and prevent internal metadata errors being
attributed to source documents before release. This is not a holdout evaluation.

Browser Summary/non-first accordion/Detailed navigation exercised; saved browser
Detailed DOM and screenshots. Actual standalone HTML and Word downloads returned
success and retain draft/review warnings. Review ZIP hashes validated; packet
HTML and Word both contain snapshot dc8c39b3ae8ac72fa053cb4b5b190423ea9d8abc48101cef1d72aae6191e1a75.
The separate standalone exports do not embed that packet snapshot ID; use the
packet's actual file hashes for external approval. All approval fields pending.

Artifacts (uncommitted): output/20261016-ipf-pilot-live-preflight/
somalia-smoke-session.json, somalia-quality-session.json,
somalia-quality-browser-detailed.html, somalia-quality-* exports,
render-campaign-logs.json (80 entries; hasMore=false).
Browser captures: output/playwright/.playwright-cli/; quality Summary screenshot
page-2026-10-16T14-57-54-911Z.png shows draft and incomplete-review notices;
page-2026-10-16T14-51-26-988Z.png shows the second priority. Detailed capture
page-2026-10-16T14-56-26-425Z.png. Word layout not visually accepted.

Final full suite: 1,747 passed in 1,953.75s (32:33), exit 0. Code pushed on PR 83.
Production unchanged; no merge. publication_approved=false. Release remains
pending routing correction, complete review execution and named human acceptance.

### 2026-10-16 Preview budget guard implementation

User explicitly requested the fresh test through the browser. Implemented opt-in
pilot_spend_guard.py and wired all four app Anthropic clients. Fifteen focused
guard tests pass. Review identified MCP/unknown-content bypasses; reproduced
three failures and closed them with request-field/text-block allowlists. Reviewer
confirmed no remaining blocker. Full regression suite is running; no full-suite
pass is claimed yet. No paid calls made. The earlier full attempt was interrupted
to apply the review fix; the current run uses the corrected code.

Phase allowances chosen before execution: smoke USD1, quality USD4, total USD5.
Single existing free preview instance only. Use distinct fixed SQLite paths per
phase, never regrant a spent allowance after redeploy. Reservations include full
max output, UTF8 request bytes plus framing headroom, a2x price margin and retries;
no refunds. Server tools, caching, unknown request extensions and nontext inputs
fail before send. This can suppress optional web research; disclose the limitation.

Actual browser saved-session checks on previous deployed f71375d succeeded:
restored canonical Great Lakes case, visible draft/review warnings, Detailed tab,
review ZIP download with hashes matching snapshot. HTML download initiated.
This remains development-case export acceptance, not fresh generation acceptance.
Local browser artifacts are in output/playwright/.playwright-cli; source session
output/20261016-ipf-pilot-live-preflight/canonical-saved-session.json.

### 2026-10-16 Controlled IPF pilot authorized; isolated preview deployed

User selected controlled supervised IPF pilot, confirmed FCV LLM Services workspace
tea-d6de2tsr85hc73bqdi0g, and authorized USD5 total model spend for the first
smoke-and-quality test. No repeat budget/workspace confirmation is needed.
Spent so far: USD0, zero model calls. Scope does not approve reports or production.

Existing free test service fcv-agent-climate-smoke (srv-d6gsivcr85hc73a2833g),
https://fcv-agent-1.onrender.com, already targets fix/climate-opcs-parity with
auto-deploy off. Manually deployed f71375da8d7d814b862cc5031d6e8581d76e1c4d;
Render deployment dep-db92k1lg1s2s73943vb0 reports live. Production FCV-AGENT remains
main / 1168a8f2ab2af0bcc6a3a174c4b2eeacd9403205; no merge or production change.
Rollback reference for test service: 23958aea7d0f7cf21efec180ce8f2f4932d5015c.

Live no-model checks passed: landing200, review-packet200, edited reader409;
all ZIP file hashes valid and snapshot matches local canonical rebuild; draft
status and pending review preserved. Saved Great Lakes development assessment
only, not fresh pipeline smoke/quality or analytical acceptance. Evidence:
output/20261016-ipf-pilot-live-preflight/live-preflight.json and
live-saved-case-packet.zip. Snapshot 5bf4db530ac6144049ab1bd2d52fcc9e6da2fd998f932075efd6bfcfd69d4455.

Paid generation remains unstarted: existing per-stage output/retry caps do not
establish an aggregate USD5 ceiling, so enforce a pre-call total budget (including
retries, input and output) before running. No additional budget was assumed.
Current official pricing was checked at https://platform.claude.com/docs/en/about-claude/pricing:
Sonnet5.5 USD2/10 per million input/output; Haiku5.5 USD0.10/0.50 up to100k input,
USD0.50/2.50 above100k. Recheck billing configuration/routing before execution.
Source review and final human approval remain pending; publication_approved=false.

### 2026-10-16 HCJ cross-document reference addendum

Read the full local ESRS and April13 annotated CRM agenda without model outputs.
Added six pending checks in the existing local reference folder:
`output/20261016-afghanistan-hcj-source-reference/CROSS_DOCUMENT_REVIEW.html`
and `cross_document_addendum.json`. Original reference files are preserved.

Material refinements: credit the agenda's planned climate assessments and green
jobs/indicator without claiming completion; distinguish agency ESCPs from the
later proposal to consider a single ESCP; distinguish national programme scope
from SOP1 service coverage; preserve conditional Pandemic Fund AF; distinguish
risk categories and proposed rating changes; retain multiple delivery actors
rather than treating the basic-data table as exhaustive. Agenda is not minutes
or an approval decision. Six records have exact excerpts/locators, the CRM hash
matches inventory, and all human decisions remain pending. No runtime changes,
paid calls, current external-policy verification or release qualification.
Country context remains unreviewed; exposure unknown; publication_approved=false.

### 2026-10-16 Afghanistan HCJ source-first candidate preparation

Prepared `output/20261016-afghanistan-hcj-source-reference/START_HERE.html`
and `source_reference.json`: 12 consequential interpretation checks with exact
DOCX paragraph locators, source hashes, decision boundaries and pending human
labels. Covers concept/IPF identity, financing, SOP versus SOP1 duration,
conditional geography/cofinancing, youth/returnee scope, monitoring funding,
specific proposed protections, access criteria, safeguard timing and stale date
estimates. PID and ESRS hashes match the earlier inventory. ESRS pages 1–2
corroborate identity/stage/instrument/cost; no full ESRS audit is claimed.

No candidate model outputs examined. A filename-only check of saved browser-session
inputs found no HCJ match, which does not prove no prior exposure. Family remains
exposure-unknown and holdout-ineligible; independent_gold_complete=false.
Country context and CRM agenda not reviewed. This is a bounded source reference,
not exhaustive coverage or current external-status verification. Validation:
12 records, nonempty exact paragraph excerpts, both source hashes, pending status.
No runtime change, paid call, deployment or approval. Human source review is the
next dependency before freezing acceptance labels; publication_approved=false.

### 2026-10-16 Great Lakes real-case review preparation

Prepared local `output/20261016-great-lakes-review-calibration/START_HERE.html`
and `current-renderer-draft.zip` from the saved quality13 assessment. This is
DEV-GL workflow calibration, not a fresh holdout or completed analytical audit.
The frozen narrative exactly matches that assessment's final_reader. All 34 frozen
source blocks match a unique physical PDF page after whitespace normalization;
source PDF SHA-256 remains 70238ba18f619c36e0d678468779427134c5a3c77572c6e6cdfb3fd7457579c3.

Historical assessment/session preserved; historical reader export returns 409.
A separate current-renderer projection passes the actual packet route (200), with
all packaged file hashes verified. Snapshot:
5bf4db530ac6144049ab1bd2d52fcc9e6da2fd998f932075efd6bfcfd69d4455.
Stored model review remains `revise`; no review verdict was upgraded. The current
renderer may fall back from the historical narrative. The two candidate narrative
corrections remain separate and unapplied. The review queue includes all 30 frozen
narrative sentences plus project facts, analysis, priorities and readiness flags;
this enumeration is not a claim of complete semantic coverage. Minor allocation
rounding is explicitly separated from potentially consequential funding/status
issues. Human review of unflagged consequential claims and recommendation premises
is still pending, as is independent holdout evaluation.

Local verification.json records provenance, route results and pending status.
No new model call, runtime change, deployment, merge or human approval.
publication_approved=false. Regenerate a corrected canonical packet before any
external approval; do not approve the historical narrative against the new render.

# Current handoff

### 2026-10-16 External human review packet

User selected approval in an existing authenticated organisational workflow.
Climate Summary, Detailed, HTML and Word now say Draft - human review required;
client approval flags cannot remove that status. The review-packet download reuses
the snapshot mismatch gate and creates a ZIP containing Detailed HTML, Word,
canonical snapshot JSON, a checksum manifest, blank named-review template and
instructions. The actual report files and snapshot have SHA-256 hashes; both
reports display the snapshot ID. Reviewer identity, decision and workflow reference
must be recorded externally. No approval is imported or asserted by the app.
Changes require a new packet and review against actual file checksums held in the
authenticated record. Source uploads are not bundled; the reviewer must resolve
source access/provenance and all consequential claims, including unflagged claims.

Render read-only check: service srv-d6de99jh46gs73d0jjrg remains on main with
commit-triggered auto-deploy. This PR branch was not deployed. No in-app identity
or durable approval storage was found in repository review. Workspace database
inventory was unavailable without selecting a workspace; no inventory absence is
claimed. No new infrastructure, paid calls, merge or live acceptance.
Synthetic packet: output/20261016-external-review-packet/synthetic-review-packet.zip.
Validation: 1,732 full-suite tests passed in 1,605.74 seconds (26:45);
187 connected packet/renderer/route tests passed. Read-only review found no
blockers. Synthetic HTML inspected in headless Edge at desktop and phone widths,
with readable notice/hash and no phone overflow. Word content/checksums were
verified programmatically; no visual Word-layout acceptance is claimed.


### 2026-10-16 Climate export consistency boundary

Climate HTML and Word exports now share a no-model assessment/reader consistency
check. Supplied stale or edited readers receive READER_SNAPSHOT_MISMATCH (409),
not a silently rebuilt report. Canonical assessment corrections remain exportable.
The HTML path checks before downloading and rejects an in-flight report change.
Runtime readers use JSON-compatible evidence values and deterministic evidence
ordering so saved/restored reports can pass the same boundary. A SHA-256 snapshot
identity includes the complete supplied assessment and projected reader; it is not
an authenticated approval or independent source verification. Publication approval
remains false. Older mismatching saved readers require regeneration from their
assessment; missing-reader legacy Word requests still export the canonical draft.
No provider calls, prompt changes, merge or deployment. Validation: 1,721 full-suite tests passed in 1,064.31 seconds using Python
UTF-8 mode and normal process permissions; final snapshot tests 17 passed.
Read-only code review found no remaining blockers. The first default-encoding
run was stopped after reproducing a Windows cp1252 subprocess error; the UTF-8
full rerun passed. No live-service acceptance is claimed.


### 2026-10-15 claim-level paid check: overall failed

Both authorized calls completed normally, without retries. Discovery returned no
findings and missed both known factual defects. Independent review of the manually
corrected reader accepted the two narrow edits and correctly rejected the false
access objection; schemas, source quotes and the finalizer pass. This is successful
targeted adjudication, not an automated detection/correction chain or release pass.
Usage: 32,758 input / 5,275 output tokens; 50.491 seconds provider time. No full run,
deployment or merge. No additional paid authority. Production/ITS acceptance remains
held because missed factual premises remain unresolved. See [results](docs/20261015_climate-claim-model-results.md).

### 2026-10-15 claim-level repair: offline prototype verified

A standalone adapter now records exact factual findings, permits multiple narrow
edits in one paragraph, retains disputed analysis for explicit adjudication and
requires complete final review. Optional precision alone cannot block acceptance.
Production prompts, runtime and deployments are unchanged.

170 focused/connected tests passed. Curated replay of the saved five-record reader
made two factual edits and preserved the disputed access paragraph and all evidence.
This validates mechanics, not fresh model judgment. No paid calls were made;
production/ITS acceptance remains held. The next gate is bounded claim-level model
validation before runtime integration or another full paid assessment.
See [validation](docs/20261015_climate-claim-repair-validation.md).

### 2026-10-15 source-scope paid validation: failed

Two targeted calls on 039a112 are consumed, no retries/full assessment/deployment.
The reviewer catches safeguard specificity but still falsely equates regional
continuity with affected-population access in REC-003 and NARR-inclusion. Reader
issues duplicate NARR-inclusion, so the actual correction-admission gate returns
False despite valid native JSON and exact quotes. Raw 13/14 ID agreement is not
semantic/application acceptance. Usage: 111,619 input / 7,571 output; provider time 68.926 s.
No more paid authority from this check. Production/ITS acceptance remains held.
See [results](docs/20261015_climate-source-scope-review-results.md).

### 2026-10-15 source-scope reviewer repair: offline verified

The two review prompts now compare exact population/access and risk/instrument
relationships, credit broad provisions without treating them as narrower proof,
and retain qualified analysis. Explicit matching provisions defeat blanket omission
claims; unseen safeguard content does not mean failed protection. Review versions
are core2.19 and reader1.9. Schemas, correction paths, model settings and budgets
are unchanged. Four synthetic contrast cases reuse the existing offline harness.

171 focused tests and all 1,677 full-suite tests passed (1,274.80s); all 158 checked
source/fixture hashes remained unchanged. Seven other rendered stage prompts are
byte-identical to the preceding commit. Independent review found no blocking issue.
No paid calls, full assessment, deployment or merge. This candidate's model judgment
is unvalidated: the prior 12/14 result applies to older prompts. Production/ITS
acceptance remains held. See [repair](docs/20261015_climate-source-scope-review-repair.md).

### 2026-10-15 reasoning-enabled comparison: improved, still failed

Two authorized isolated reviewer calls are consumed, no retries or full assessment.
Adaptive/high reasoning caught study scope, separate funding envelopes and planned
versus delivered facilities; readiness decisions were correct. Decision agreement
was 12/14 against pre-frozen adjudicated labels. Remaining failures: false rejection
of qualified cancelled-site access analysis and missed exclusion-specific safeguard
overstatement. Both actual schemas, fingerprints and exact quote checks passed;
33 focused tests passed. Usage: 110,643 input / 7,831 output tokens; provider time 56.608 s.
No app settings, deployment or merge changed. Production/ITS acceptance remains
held. No further paid authority from this experiment. See
[results](docs/20261015_climate-reasoning-review-results.md).

### 2026-10-15 explicit-premise paid check: failed

Two newly authorized reviewer calls on candidate8b1039c are consumed; no retries,
correction-generation calls, full assessment or deployment. Both native schemas and
reader quote checks pass, but the model still admits Kasindi study-scope and separate
funding-envelope errors, misses planned-versus-delivered flood-ready status, and
accepts rounding as an inconsistency. The historical REC-003 reject label was too
strict: its explicitly qualified access question is valid analysis. Inclusion needs
a narrow safeguard wording correction; other reader objections overstate precision
issues. Keep frozen expectations and the separate source adjudication visible.
Actual Sonnet5.5 usage:110641 input/2024 output tokens. Production/ITS readiness stays
held; no further paid authority from this check. See [results](docs/20261015_climate-explicit-premise-review-results.md).

### 2026-10-15 explicit premise review and bounded correction

The offline candidate now requires a source-linked premise decision for every core
recommendation and an exact current-text quote for every reader objection. Supported
facts, qualified analysis and proposed actions remain admissible. An unsupported
parent premise cannot pass merely because only its optional draft was flagged.
Precise findings use the existing bounded correction and fresh review; malformed
findings cannot authorize speculative edits. Valid unrelated cores and untouched
reader text are preserved. Reader publication still needs a clean meaning review;
the verified Detailed fallback remains available if it fails.

Core review2.18, reader review1.8 and normalization2.10 record the contract change;
renderer2.19 and maximum call/retry budgets are unchanged. No provider calls or
deployment occurred in this repair. Offline tests establish admission behavior,
not model judgment: fresh semantic acceptance and production/ITS readiness remain
unproven. Stored assessments are not automatically re-reviewed. See
[repair and verification](docs/20261015_climate-explicit-premise-repair-validation.md).

### 2026-10-15 full-context paid reviewer check: failed

Two explicitly approved reviewer-only calls are now used; no retries, full run,
deployment or merge occurred. Candidate 94a0f2c used claude-sonnet-5-5 and recorded
108,819 input / 1,068 output tokens. Both native responses validated, but analytical
acceptance failed: all five core recommendations passed, including known scope
errors REC-001/003/005; all four readiness decisions matched; reader review again
rejected valid coordinated wording and missed the flood-ready status overstatement.
A new inclusion objection is recorded with its source nuance. REC-005's financing
scope error was recognized only on its optional draft, leaving the faulty core
approved. More context alone did not solve admission. No further paid authority
remains from this approval; production/ITS acceptance stays held. See
[full results](docs/20261015_climate-full-context-review-results.md).

### 2026-10-15 full-context offline repair (not production accepted)

The user approved an offline repair following quality13. Cited original source
blocks now accompany facts through generation and reader stages so site/activity
and recipient/funding boundaries remain visible. Corrections use unique anchored
sentence/clause edits, preserving surrounding text and evidence; numeric/date
checks and fresh independent meaning review remain mandatory. Research telemetry
recognizes selections and preserves numeric rejection counts, distinguishing
unknown diagnostics from known zero counts without logging source text.

The full-context replay reconstructs 104 source blocks, 60 facts, five core
recommendations, four flags and five reader records; its recorded outcome correctly
fails seven acceptance checks. It separates reconstructed baseline inputs from the
current candidate reader input and never injects expected labels into model input.
The offline validation record is docs/20261015_climate-full-context-repair-validation.md.
Added source context increases input size (43,322 serialized characters per full
context call on quality13); no new model calls or retries were added. No provider
calls, paid assessments or deployments occurred in this repair. Production/ITS
acceptance remains outstanding; saved failures remain unchanged. Draft PR83 and
its worktree are preserved. Do not treat software tests as semantic certification.

### 2026-10-15 quality13: production acceptance failed

The one newly authorized full paid run is used; all six targeted reviewer calls are
also used. Candidate f463684 passed 1,591 offline tests, exact-commit CodeQL and the
four targeted calibration cases, but quality13 failed source-based acceptance.
Assessment 09c194d6-a4f0-40a7-bc9b-3eccfc952f6a completed HTTP200 at 07:10:45UTC.
Four priorities survived; REC-001 misroutes Kasindi through Haut-Katanga feasibility
studies and REC-005 combines separate Burundi/DRC financing pools. The reviewer
admitted false rounding/status contradictions and again rejected valid qualified
reader wording. One real reader status defect was found; its correction introduced
new numeric tokens and was correctly rejected. Summary 198 words was not the issue.
Research returned zero admitted claims; stale structural telemetry cannot establish
why selections failed. See docs/20261015_climate-quality13-acceptance-diagnosis.md.

Production restored to original main 1168a8f by dep-db87rsm89jmc73ciiij0, live
2026-10-15 07:17:29UTC; branch main, On Commit and HTTP200 build health verified.
Preview 23958ae/auto-deploy off; branch/worktree and draft PR83 retained. Actual
browser/HTML/DOCX artifacts are local and agree, including the review-needed fallback.
No further paid call, main merge, ITS deployment or successful ITS handover is
approved by this failed result. Historical allowance statements below are superseded.
The isolated calibration did not generalize; production readiness is not established.

### 2026-10-15 reviewer calibration complete; full acceptance pending

The latest user authority permits six targeted reviewer-only calls and one further
full paid assessment after repairs. All six targeted calls are now used; the new
full run is not yet used. This supersedes historical exhausted-allowance statements
below. No additional reviewer-only calls are authorized.

The repair separates accepted proposed actions from factual evidence, retains
material siting criteria, checks every core premise against source passages, and
calibrates reader review for faithful weaker paraphrases and conditional inference.
Four final calibration cases passed the configured reviewer with native schemas,
exact targets, appropriate per-object reasons and manual source review. Two negative
cases were purified and repeated within the six-call cap; positive payloads and
runtime prompts were unchanged. See docs/20261015_climate-reviewer-calibration.md.

Frozen verification: 1,591 tests passed in339.79 seconds; all157 checked Python/fixture
source hashes unchanged. Independent acceptance review found no remaining blocker.

Versions: facts2.7, analysis2.11, judgments2.15, recommendations2.16,
conditional-review2.16, drafting1.6, compiler1.7, correction1.4,
reader-review1.6, normalization2.8. Renderer2.19 and all schemas/call budgets
are unchanged. No cached-result re-review is implied. Fresh end-to-end analytical,
browser and export acceptance remains mandatory before a successful ITS handover.
Production remains original main1168a8f/On Commit; preview23958ae/auto-deploy off.

### 2026-10-15 quality12 outcome: rollout held

Final combined offline verification: 1,573 tests passed; 163 source/test hashes unchanged.
See the quality12 diagnosis for live failures, offline changes and remaining limits.

Offline follow-up (not deployed): conditional-review2.15 now receives readiness
flags in its existing call and returns passed_readiness_ids. Only explicit, valid,
uncontested acceptances reach output; no-priority runs withhold unreviewed flags
without another call. Flag disputes cannot remove explicitly accepted core actions.
Correction calls clear the flag list. Original flag wording remains reserved against
minor-point duplication, conservatively preventing rejected claims from resurfacing.
Reader-correction1.3 exposes per-target numeric/date tokens while retaining deterministic
rejection. Normalization2.7; renderer2.19 unchanged. These changes are offline verified
only; relational-scope errors and reviewer false positives still require fresh analytical
acceptance. No further paid call is authorized under the exhausted two-run allowance.

Both authorized paid runs are consumed. Quality12 on 23958ae completed HTTP 200,
retained three priorities and two-country research, but failed analytical/native-reader
acceptance. Summary length was valid at 204 words. One initial meaning review ran;
the correction added a date outside the original record and was rejected before any
fresh review. Source checks found unsupported displaced-trader/site linkage, overstated
missing siting criteria, and unverified integrity flags, alongside reviewer false positives.
See docs/20261015_climate-quality12-acceptance-diagnosis.md. Do not admit saved results,
run another paid assessment/provider review, merge, or deploy to ITS.
Production rollback dep-db80ii8u01pc738ev6tg restored original main1168a8f at
2026-10-14 23:00:04 UTC; On Commit and HTTP200 original-build health verified.
The branch preview remains23958ae with auto-deploy off. No successful ITS Word
handover has been authored. Historical statements below about one remaining run
are superseded. Offline safety improvements do not establish fresh analytical acceptance.

October15 quality11 follow-up: the first of two newly authorized paid trials
completed on paid production but failed analytical acceptance (false same-scope
contradiction, incomplete country research, Summary321/288 words without meaning
review). Production was restored to original main1168a8f, On Commit, healthy.
One paid trial remains. Native reader repair now combines initial meaning issues
with repairable text prechecks in one correction, followed by fresh review; length
patches receive220 total words of application-owned paragraph budgets, while the
admission ceiling remains260. Malformed/block reviews skip correction. Research
retains received proof ahead of snippets and reserves coverage within existing
caps. Fact/review prompts verify comparability and residual-gap premises. Versions:
facts2.6, review2.14, compiler1.6, correction1.2, reader-review1.5, normalization2.6.
Renderer2.19 unchanged. See docs/20261015_climate-quality11-repair-validation.md.
Earlier paid-authority restrictions below are historical. Rollout remains held.


Latest October14 authority supersedes the historical restrictions below: the user
authorized further paid acceptance, including a full run if needed, and accepts
modest additional length. Quality10 completed once on4231ab9, retaining five accepted
priorities but withholding native prose solely at the mechanical length gate
(250 then239 words). Native allowance is now260, target160-230; genuine independent
meaning review is still mandatory. See
[quality10 follow-up](docs/20261014_climate-quality10-validation.md).
Production/main/ITS remain held until analytical acceptance. Saved runs are unchanged.

October 14 Climate candidate remains on `fix/climate-opcs-parity` in the preserved
`.worktrees/climate-opcs-parity` worktree; draft PR83 and production/ITS rollout
remain held. Quality9 consumed the single further paid allowance and failed native
reader acceptance before meaning review, retaining four accepted priorities and
five gaps. No further paid run or provider review is authorized. The approved
offline reader contract repair, verification and limitations are recorded in
[reader contract validation](docs/20261014_climate-reader-contract-validation.md).
Local raw evidence is under the worktree's `output/playwright/`; private continuation
notes are in `output/20261014_reader-contract-handover.md`. Do not stage those files
or the unrelated untracked `tests/test_climate_final_reader.py`.

September 21 readability follow-up: see [strengths/gaps bullet formatting](20260921_strengths-gaps-bullets.md).

The current release combines [the September 20 standard-FCV handover](20260920_ITS_handover_standard_fcv.md)
and [the September 21 detailed restoration](20260921_detailed-analysis-restoration.md).
Production at https://fcv-agent.onrender.com follows `main`; this release supersedes
the July rollback and preserves the tested Summary and Detailed templates.
The original technical sections, full actions/drafting and saved-session recovery
are restored. The user authorized main integration and production deployment on
September 21. ITS deployment is separate and has not been performed here.
Analytical limitations remain documented; release approval is not factual approval
of the diagnostic project assessment.

The remainder of this file is retained as a historical handoff for the earlier Climate-FCV output-redesign work.

# Climate-FCV Module Rework — Session Handoff

**Date:** 2026-07-24
**Repo:** `ljonestz/FCV-AGENT` (public)
**Worktree (work here):** `C:\Users\wb559324\OneDrive - WBG\Documents\GitHub\FCV-AGENT\.worktrees\sector-lens-platform`
**Branch:** `codex/climate-fcv-output-redesign`
**HEAD at handoff:** `da56d23` (Phase 2a WIP)
**Render:** `https://fcv-agent.onrender.com/` — this service is set to auto-deploy **this branch** (not `main`). Every push redeploys. Free tier → ~50s cold start; wake it in a second tab before a run.

---

## 0. Read first (rules + access)
- Read the worktree `claude.md` (dev guide, currently v9.20), the shared `AGENTS.md`, and the private parity contract `C:\Users\wb559324\.claude\FCV_BUILD_PARITY.md` before changing prompts, delimiters, priority JSON, routes, or shared schemas.
- **OPCS access restriction (hard):** Do NOT open/read the OPCS policy corpus (`C:\Users\wb559324\WBG\Policy and Procedure Framework - PPFDocuments`, `OPCS docs.xlsx`, the LLM-triage docx, the ESF Manual). Work only from GitHub-Copilot/WBG-LLM-authored summaries. The climate frameworks under `docs/climate_module/` are NOT restricted and ARE the grounding for climate content.
- **Machine quirks:** run python as `C:/WBG/Python313/python.exe`; run tests with `-p no:cacheprovider --ignore-glob=pytest-cache-files-*` (OneDrive pytest-cache crash otherwise); the Edit tool can silently no-op on the OneDrive path (re-read after editing); git staging is lost between tool calls (chain `git add` + `git commit`); no `Co-Authored-By` trailer on commits; the tracked dev guide is lowercase `claude.md`; `docs/superpowers/` is gitignored but force-added on this branch (use `git add -f`).

---

## 1. Overarching goal
Make the **Climate-FCV sector lens** produce a genuinely good, coherent, *climate-led* assessment when selected — not a generic FCV memo with climate bolted on. The user (FCV specialist) confirmed the three real problems: **(a) priority recommendations panel broken/absent, (b) assessment content thin/generic/not lay-readable, (c) rendering/ordering off.** The dedicated-module *framing* is fine; do NOT rebuild from scratch.

## 2. Approved design — Approach C ("climate-native flow")
Full spec: **`docs/superpowers/specs/2026-07-24-climate-native-flow-design.md`** (committed `5679baa`). Read it — it's the source of truth. Essence:
- Today climate mode runs the **entire generic FCV engine** (400–500w memo + 12-OST table + DNH-9 + 25-question map) **AND** a climate layer, in one overloaded call that must also emit a big hidden diagnostic block. That double-run causes the token/timing pressure, the dropped trailing blocks, and the "FCV-only memo."
- Approach C: when Climate is active, branch to a **climate-native flow** — one coherent climate-led note (context/interactions/reflections/dividends/priorities all at the climate-FCV intersection), with the generic engine kept only as **lean internal input** (compact S/R ratings + evidence trail, NOT the verbose tables). Non-climate mode is untouched.
- Phased rollout (spec §8): **Phase 1** graceful priorities gate; **Phase 2** native single-call diagnostic + fluent content; **Phase 3** reflections-as-prose + rendering/ordering; **Phase 4** lean internal ratings/trail.

## 3. THE root-cause insight (most important thing to understand)
Confirmed by two live South Sudan PCN runs: **the primary Sonnet Stage 2 finishes normally but does NOT emit the hidden `%%%LENS_DIAGNOSTIC%%%` block** (no `max_tokens` — it's trailing-requirement fatigue after a huge visible output, not truncation). Stage 3 shows the **same** behaviour: it sometimes omits the trailing `%%%JSON_START%%%` priorities block (download 5 = no priorities; download 6 = 5 priorities — variance).

Consequences:
- The **Haiku diagnostic "recovery"** (v9.18) is therefore the *de-facto* generator on almost every climate run — and its prompt demanded "short evidence-grounded sentences, ≤3 short strings per array," which is exactly why the interaction/reflection/dividend content read **thin and fragmented**.
- The empty priorities panel is caused **upstream** (Stage 3 not emitting the block), not only by the `climate_links` gate.

Recorded in memory: `~/.claude/projects/.../memory/project_climate_primary_omits_diagnostic.md`.

## 4. What this session implemented (all on the branch)
Commit-by-commit (oldest → newest):
1. **`c5cfc43` — v9.20 completeness fix (pushed, deployed, LIVE-VERIFIED in download 4).** Enforces the dedicated-module fields so they're never silently dropped: `climate_readout_is_complete()` + `climate_lens_readout()` in `sector_lenses/pipeline.py`; `extract_or_repair_lens_diagnostic` now recovers on incomplete-but-usable diagnostics and never downgrades a usable primary; the Haiku recovery prompt was extended to request `reflections`/`integration_level`/`integration_summary`/`less_central`/S-R evidence (max_tokens 6000→8000, char budget 12k→16k); honest amber partial-notice in `renderClimateModuleNotice` (frontend + DOCX) when a readout stays incomplete; `_stream_stage` now captures provider `stop_reason` and logs a Stage 2 climate `max_tokens` warning.
2. **`5679baa` — design spec (Approach C).**
3. **`8bd57c6` — Phase 1 implementation plan** (`docs/superpowers/plans/2026-07-24-climate-native-phase1-priorities-gate.md`).
4. **`875f22e` — Phase 1 backend: graceful `climate_links` gate.** `extract_priorities()` no longer returns an error/empties the whole priorities array when a priority's `climate_links` fail — it keeps every priority, tags `climate` only where valid, nulls + counts the rest (`climate_unlinked`/`climate_total`), and threads those counts into both Stage 3 SSE payloads. (Genuine JSON/parse errors still error.)
5. **`41b23ee` — Phase 1 frontend:** captures the counts and shows an honest amber notice ("Climate provenance could not be validated for N of M priorities…"); the panel always renders when priorities exist. **LIVE result:** download 6 rendered 5 priorities (panel works when Stage 3 emits the block).
6. **`16a1835` — observability:** a visible WARNING `"Climate Stage 3 produced no priorities: … json_block=… parse_error=… climate_total=… climate_unlinked=…"` fires when the climate panel would be empty, to pinpoint the exact failure sub-mode on empty runs.
7. **`da56d23` — Phase 2a WIP (CURRENT HEAD; may still be un-pushed — check `git log origin/...`):** fluent interaction narratives.
   - New optional `narrative` field on `interaction_readout` (parser `extract_lens_diagnostic` in `sector_lenses/pipeline.py`, bounded 1600 chars).
   - Primary Stage 2 climate suffix AND the recovery prompt now instruct a **flowing, lay-readable `narrative` per interaction direction** (why-it-matters-first; climate pressure → collision with conflict/fragility in the project's *named* places/components → concrete meaning for activities → what design does → what's unconfirmed; acronyms glossed on first use; one story; no fragments).
   - **Recovery model switched Haiku → `claude-sonnet-4-6`** (since recovery is the de-facto generator, Sonnet gives fluent, project-specific depth). Bounded client timeout unchanged; recovery failure still non-fatal.
   - Render: `renderClimateInteractions` (live/shared HTML) and `add_climate_interactions` (DOCX) now render the `narrative` as flowing prose, falling back to the old stitched pathway strip when absent.

**Approved target voice for the narratives** (user signed off on this register — match it): plain, connected, one story per box, "so what" up front, acronyms explained. Example the user approved:
> *"In the Sudd wetlands, seasonal flooding does more than damage infrastructure — it pushes fishing communities off their land and into areas controlled by armed groups, so a climate shock quickly becomes a security and displacement crisis at the same time. When that happens, people can't reach the landing sites the project is investing in, and the community fishing committees the project relies on to manage access stop functioning. The design partly anticipates this (flood-resilient construction standards), but three things aren't yet pinned down: whether those standards are built against realistic 20–50 year flood projections, whether the project's emergency financing could be released for a flood displacement, and how traders would safely reach cold-storage sites when routes are insecure."*

## 5. Current codebase state
- Full test suite: **366 passed** (`C:/WBG/Python313/python.exe -m pytest -q -p no:cacheprovider --ignore-glob=pytest-cache-files-*` from the worktree). Frontend contract tests spawn `node` (v22 available).
- `claude.md` version history goes up to **v9.20** (the completeness fix). **Not yet updated for Phase 1 / Phase 2a** — update it when Phase 2 lands.
- **Pre-existing UNSTAGED working-tree changes not made this session** (review before committing anything sweeping): `README.md`, `docs/reference/reference_backend_routes.md`, `docs/reference/reference_frontend_functions.md`, `docs/reference/reference_prompt_architecture.md`, `sector_lenses/README.md`, `docs/superpowers/plans/2026-07-23-climate-fcv-dual-use-output-redesign.md`, `docs/superpowers/specs/2026-07-23-climate-fcv-dual-use-output-redesign-design.md`, plus untracked `docs/20260722_climate_module_unresolved_failure_handoff.md` and `docs/20260723_climate_fcv_output_redesign_handoff.md`. These were on the worktree at session start — decide if they're wanted; they are unrelated to this session's commits.
- **Confirm push state:** `git rev-parse HEAD` vs `git rev-parse origin/codex/climate-fcv-output-redesign`. If `da56d23` isn't on origin, push it (auto-deploys) before live validation.

## 6. Exact next steps (in order)
1. **Push `da56d23` if not pushed, then LIVE-VALIDATE Phase 2a** on the South Sudan PCN (Express). Check: do the two interaction boxes now read as fluent, lay-readable, connected narratives (matching §4 voice) instead of stitched fragments? Confirm the Sonnet recovery actually fires and produces the `narrative` (watch the run time — Sonnet recovery adds ~30–60s vs Haiku; ensure no timeout on free tier). Capture the downloaded HTML + the Render log slice by assessment_id.
2. **Add the missing Phase 2a unit tests** (were not written before the session was cut short): parser accepts/bounds `narrative`; `renderClimateInteractions` emits `climate-interaction-prose` from `narrative` and falls back to the strip when absent; the recovery prompt string contains the narrative instruction; recovery uses `claude-sonnet-4-6` (already asserted in `test_lens_diagnostic_repair_uses_recovery_client_not_fast_client`). TDD going forward.
3. **Apply the same fluency bar to reflections + dividends** (Phase 2 §4): they still read somewhat mechanical/checklist-like. The reflections chip-checklist → prioritised prose is spec Phase 3, but the *content* fluency guidance should extend to reflection `text` and dividend descriptions now that the generator is Sonnet.
4. **Priorities reliability (the real Phase 2 linchpin, spec §3.3):** Stage 3 still omits the priorities block on some runs (variance). Decide between: (a) same trick as Phase 2a — make the effective generator reliable (e.g. a focused Stage 3 priorities emission / retry), or (b) the fuller climate-native Stage 2/3 restructuring that drops the verbose generic engine so the structured output is the reliable primary. The observability WARNING from `16a1835` will tell you the exact sub-mode on an empty run (`json_block=False` → block omitted → needs reliable emission; `json_block=True,parse_error=True` → malformed JSON → robustness/prompt fix).
5. **`climate`-tagged priorities:** `High Climate-FCV materiality produced no climate-tagged priority` still fires because the (recovered) diagnostic's pathway IDs don't match what Stage 3 cites in `climate_links`. A reliable native diagnostic with stable IDs (step 4) should largely fix this; verify priorities get `lens_ids:["climate"]` and the amber "provenance could not be validated" notice disappears.
6. **Then Phase 3 (reflections-as-prose + ordering/hierarchy) and Phase 4 (lean internal ratings/trail)** per the spec.
7. **Deferred:** ITS/FastAPI parity (`FCV_BUILD_PARITY.md`) — the user explicitly said hold this until the climate branch is settled. Then PR to `main` (auto-deploys = public release) once the user is happy.

## 7. Key files & symbols
- `sector_lenses/pipeline.py`: `extract_lens_diagnostic` (parses the diagnostic incl. new `narrative`, `reflections`, `integration_*`), `climate_readout_is_complete`, `climate_lens_readout`, `normalize_priority_climate_links`.
- `app.py`: `build_lens_stage_context` (Stage 1/2/3 lens prompt suffixes incl. the climate Stage 2 diagnostic instruction ~line 900–1015 and Stage 3 branch ~1028+), `repair_lens_diagnostic` (the Sonnet recovery generator), `extract_or_repair_lens_diagnostic` (orchestration: recover on failure OR incompleteness, no-downgrade), `extract_priorities` (graceful climate_links gate ~5264–5300), `_stream_stage` (stop_reason capture), the express `/api/run-express` and step `/api/run-stage` Stage 2/3 blocks, DOCX `download_report` nested helpers (`add_climate_notice`, `add_climate_interactions`, `add_climate_reflections`, `add_climate_dividend_synthesis`, etc.).
- `index.html`: `renderClimateInteractions` (now narrative-prose), `renderClimateModuleNotice`, `renderClimateReflections`, `renderClimateDividendSynthesis`, `climateReadoutComplete`, `renderPrioritiesIntro` (soft link notice), `initStage3UI` (`if(!stageThreePriorities.length) return;` — why the panel skips when empty), `downloadHTML` (export parity).
- Tests: `tests/test_sector_lens_pipeline.py`, `tests/test_sector_lens_app_contract.py`, `tests/test_extract_priorities.py`, `tests/test_climate_lens_frontend.py`, `tests/test_climate_diagnostic_completeness.py`.

## 8. How to run / validate
- Local tests: `cd` to the worktree, `C:/WBG/Python313/python.exe -m pytest -q -p no:cacheprovider --ignore-glob=pytest-cache-files-*`.
- Live: push the branch → Render redeploys → wake the free-tier service → run South Sudan PCN in Express → download the HTML + read the Render log (filter by the `assessment_id`). Distinguish app-stage `TimeoutError` (needs more time / smaller output) from worker OOM/kill.

## 9. Process note for the next agent
This session twice moved to a fix before fully confirming root cause in the running system (the `climate_links` gate was real but not the live blocker; Stage 3 not emitting priorities was). **Confirm the failure sub-mode from a live log line before building the next fix** — the `16a1835` observability warning exists precisely for this.
