# Handover: implement the 2026-12-07 OPCS currency fixes

**For:** the session that will make these changes (not the one that found them).
**Branch:** `fix/opcs-currency-crosscheck`, already created, first commit `47a3236` on top of `a369deb`.
**Source of findings:** `C:\Users\wb559324\OneDrive - WBG\Claude_Outputs\20261207_screener-opcs-crosscheck\20261207_opcs-crosscheck-report.md` — 26 ranked findings. Read it for the evidence behind each item; this document is the build instruction.

---

## How the findings were established

Every claim below was verified on 7 December 2026 against the PDFs in
`C:\Users\wb559324\OneDrive - WBG\OPCS policies and proceedures\Policy and Procedure Framework - PPFDocuments`
(3,522 files, hash-named). Currency was read from each PDF's own cover page — catalogue number, effective date, last revised, retired — not from folder presence or the registry export, per the reference note's own rule.

**A full index exists. Use it instead of re-deriving anything.**
`C:\Users\wb559324\OneDrive - WBG\Claude_Outputs\20261207_screener-opcs-crosscheck\20261207_ppf-library-index.tsv`
Tab-separated, columns: `filename, title, catalogue, effective, last_revised, retired, pages, head`. To open a document, join the PPFDocuments folder path to `filename`. Helper scripts that built and queried it are in `_helper_scripts/` beside it.

**Confidentiality.** Cite by title, catalogue number, section or paragraph and date, and paraphrase. Do not quote more than one sentence from any non-public document and never paste source passages into the repository. The repository must contain no OPCS source material. All wording below is already safe to paste.

---

## Reference table: live documents as of 7 December 2026

Use these exact catalogue numbers and dates.

| Instrument / topic | Current document | Effective |
|---|---|---|
| IPF Policy | `OPS5.03-POL.130` | 14 Jul 2026 (replaced POL.129, retired 13 Jul 2026) |
| IPF Directive | `OPS5.03-DIR.122` | 29 Aug 2024 |
| IPF one-step preparation | `OPS5.03-PROC.281` | 18 Apr 2026; applies to OIS created **on or after 17 Apr 2026** |
| IPF two-step preparation | `OPS5.03-PROC.282` | 18 Apr 2026; applies to OIS created **on or after 17 Apr 2026** |
| IPF legacy preparation | `OPS5.03-PROC.283` | 1 Jan 2026, rev 30 Apr 2026 |
| IPF urgent need / capacity constraints | `OPS5.03-PROC.284` | 9 Oct 2025, rev 30 Apr 2026; applies to OIS created **before 18 Apr 2026** |
| IPF preparation guidance | `OPS5.03-GUID.177` | 9 Jun 2026 |
| Project Paper (PP) guidance | `OPS5.03-GUID.182` | 3 Dec 2026 (replaced GUID.180, retired 2 Dec 2026) |
| IPF implementation support to completion | `OPS5.03-PROC.278` | 15 Jan 2026 — contains Midterm Review and Restructuring |
| IPF implementation support guidance | `OPS5.03-GUID.178` | 17 Jun 2026 |
| Learning and Results Note (LRN) | `OPS5.03-GUID.179` | 26 Jun 2026 |
| E&S Directive/Procedure for IPF | `OPS5.03-DIR.123` | 15 Jan 2026 |
| Procurement in IPF | `OPS5.03-PROC.286` / `OPS5.03-DIR.119` | 1 Jul 2026 / 1 Apr 2024 |
| Procurement in urgent need (FCCE) | `OPS5.05-GUID.177` | 7 Mar 2019 — **still live, citation is correct** |
| PforR Policy | `OPS5.04-POL.126` | 14 Jul 2026 (replaced POL.125, retired 13 Jul 2026) |
| PforR Directive | `OPS5.04-DIR.110` | 9 Apr 2025 |
| PforR Procedure | `OPS5.04-PROC.124` | 13 Mar 2026 |
| PforR one-step / two-step | `OPS5.04-PROC.126` / `OPS5.04-PROC.125` | 18 Apr 2026 |
| Program Paper (PP) guidance | `OPS5.04-GUID.128` | 28 Jun 2026 |
| PforR Technical Assessment | `OPS5.04-GUID.122` | 10 Jan 2024 |
| PforR ESSA guidance | `OPS5.04-GUID.124` | 17 Sep 2020 |
| PforR Fiduciary Systems Assessment | `OPS5.04-GUID.125` | 22 Jul 2025 |
| PforR preparation and implementation | `OPS5.04-GUID.127` | 11 Sep 2025 |
| DPF Policy | `OPS5.02-POL.121` | 14 Jul 2026 (replaced POL.120, retired 13 Jul 2026) |
| DPF Directive | `OPS5.02-DIR.108` | 22 Jan 2025 |
| DPF Procedure (new model) | `OPS5.02-PROC.113` | 22 May 2026; applies to OIS created **on or after 18 Apr 2026** |
| DPF Processing Instructions (legacy) | `OPS5.02-PROC.112` | 13 Dec 2025 |
| PSIA for DPF | `OPS5.02-GUID.105` | 17 Sep 2020 |
| Country Engagement Directive | `OPS5.01-DIR.105` | 3 Jul 2025 |
| Country Engagement Guidance | `OPS5.01-GUID.120` | 5 Aug 2026 (replaced GUID.117, retired 4 Aug 2026); **Official Use Only** |
| Country Engagement (PLR/CLR with HLOs) | `OPS5.01-GUID.118` | 21 Jan 2026 |
| Streamlined Country Diagnostic | `OPS5.01-GUID.121` | 5 Aug 2026 |
| MPA guidance | `OPS5.06-GUID.160` | 3 Dec 2026 |
| SORT | `OPS5.06-GUID.147` | 15 Jul 2021 |
| ToC / Results Framework / M&E | `OPS5.06-GUID.155` | 17 Jun 2026 |
| Rapid Response to Crises and Emergencies | `OPS5.08-POL.125` | 10 Jul 2015, rev 25 Jun 2024 — replaced OP 8.00, retired 24 Jun 2024 |
| Rapid Response Option (RRO) | `OPS5.06-PROC.223` | 18 Jul 2025 |
| FCV Policy | `LEG5.08-POL.123` | 6 Aug 2021 |
| FCV Envelope | `SEC2.01-POL.140` / `DFI2.01-DIR.108` | 1 Jul 2025 / 6 Dec 2025 |
| Personal Data Privacy | `SEC4.05-POL.110` | only live record; see caution in Gaps |

**Two things that are already correct — do not "fix" them.**
1. `regime_router.py:21-22`. IPF/PforR boundary is 17 April 2026 and DPF is 18 April 2026. The procedures are *effective* 18 April but IPF/PforR *apply to* OIS created on or after 17 April (PROC.281 §I and §VII, PROC.282 §I and §VII). DPF PROC.113 §I says on or after 18 April. The code uses the applicability dates, which is right.
2. ISRs on DPF. `OPS5.02-PROC.113` has a full ISR section. Allowing "ISR" on DPF is correct.

---

## Already done in commit `47a3236`

Do not redo these.

- `app.py` `INSTRUMENT_VOCABULARY_RULES` — PforR and DPF banned lists extended beyond the ESF family to ESRS, ESIA, ESMP, ESMF, RAP, LMP and ESRC, plus CERC on both, and PAD, Project Appraisal Document, Project Paper, DLI and Disbursement-Linked Indicator on DPF. Introduces a shared `_ESF_ONLY_TOOLS` list. (Findings 11, and open question 4.)
- `app.py` `_VOCABULARY_SCRUB_MAP` — a replacement added for every new banned term; SEP and Stakeholder Engagement Plan remapped away from "the borrower's GRM" (PforR → the ESSA consultation arrangements, DPF → the Program Document consultation and participation arrangements, per `OPS5.02-POL.121` §III ¶9); ESS10 still maps to the GRM. (Findings 12, 13.)
- `app.py` `_VOCABULARY_SCRUB_MAP["DPO"]` — Mid-Term Review and MTR now map to "the next Implementation Status and Results Report (ISR)" instead of "programme supervision". (Finding 6.)
- `tests/test_protection_rules.py` — the MTR assertion updated to match.
- `tests/test_opcs_currency.py` — **new, and it is the specification for everything below.** 16 tests; 6 pass, 10 fail by design until the remaining work lands.

**Verification state at handover:** `tests/test_protection_rules.py`, `test_vocabulary_validator.py`, `test_vocabulary_gating.py`, `test_vocabulary_repair_wiring.py`, `test_instrument_metadata_hygiene.py` all pass (53). A wider sweep of 192 instrument-related tests passes with only the 2 intentionally-red new knowledge-base tests failing. `ruff check app.py` reports 88 errors on `main` and 89 on the branch; the one added is in the new test file and is auto-fixable.

**One caution on what was committed.** Banning `CERC` on PforR is correct in substance, but the blunt regex scrub will also rewrite a legitimate sentence such as "PforR has no CERC equivalent" into something ungrammatical. Consider whether the PforR CERC entry should instead be a validator-only warning with no scrub replacement, or whether the replacement string should be phrased to survive that sentence shape. Same risk, smaller, for `PAD` on DPF.

---

## Work remaining

Run `C:/WBG/Python313/python.exe -m pytest tests/test_opcs_currency.py -q` after each group. Line numbers are as of commit `47a3236`.

### Group A — protection (findings 3, 3b to 3h, 4). Highest priority.

**Sources now available.** Both the Standards and the guidance layer are in the owner's README folder; neither is in the hash-named library, so a title search there will not find them.

- `…\OPCS policies and proceedures\README\114278-WP-REVISED-PUBLIC-Environmental-and-Social-Framework-Dec18-2017.pdf` — the 121-page consolidated ESF (E&S Policy for IPF, ESS1 to ESS10). Relevant: ESS4 ¶¶24-27 (around p.62-67), ESS10 ¶19 and ¶27(b) (around p.111-121).
- `…\README\ESF\ESF Good Practice Note_Security Personnel_English.pdf` — **First Edition, October 2018**, 28 pages. This is the guidance layer over ESS4 ¶¶24-27 and it settles the A0 question below.
- Also supplied in `…\README\ESF\`: the SOGI Good Practice Note, ESS1, ESS2, ESS10 as standalone PDFs, and the E&S Directive and Procedure.

Cite the Note by title and edition ("Good Practice Note on Assessing and Managing the Risks and Impacts of the Use of Security Personnel, First Edition, October 2018"); do not paste its text into the repo.

**A0. `app.py:6047`, the Stage 3 protection rule, fifth limb — this one is drafted wrongly and matters most.**
Current text ends: *"Allegations involving security forces are received, documented and referred to competent authorities through an agreed mechanism; the project or its implementing entity does not investigate them."*

ESS4 ¶27 requires the Borrower to **review all** allegations of unlawful or abusive acts of security personnel, take action (or urge appropriate parties to take action) to prevent recurrence, and where necessary report such acts to the relevant authorities. ESS4 ¶26 separately requires reasonable inquiries that security workers are not implicated in past abuses. A management review is not a criminal investigation; the current wording conflates them and could lead the tool to advise against a step the ESF requires. Rewrite so both duties survive, for example:

> Allegations involving security personnel are received, documented, reviewed by the borrower and acted on to prevent recurrence, and reported to the competent authorities where required (ESS4 paragraph 27); the borrower also makes reasonable prior inquiries that security workers are not implicated in past abuses (paragraph 26). What the project or its implementing entity does not do is run its own criminal or fact-finding investigation of security forces in place of the competent authorities.

**The Good Practice Note confirms this and sharpens it.** §3 is explicit that investigations of allegations against security personnel and of Code of Conduct non-compliance **should be undertaken by an experienced and neutral party**, and that where allegations include gender-based violence an expert in that field is included in the investigation and is responsible for any discussion with survivors. So the defect is not that the app forbids investigation; it is that the app frames the bar as "nobody investigates" when the guidance frames it as "not the implementing entity or the security provider itself". Prefer neutrality wording over non-investigation wording in the final text.

Check the Cameroon case still fails under the new wording: a company officer investigating soldiers is still out — now because the investigator is neither experienced nor neutral.

**A0b. Same rule, fourth limb.** *"Security risk assessments are disclosed only as summaries that withhold threat details."* This is **supported**, not wrong — the Good Practice Note's Box 3 checklist asks whether a summary or description of the Security Management Plan has been disclosed to nearby communities and stakeholders, including reference to the Code of Conduct and the grievance mechanisms for workers and the public, and ESS4 ¶25 has the Borrower encourage the relevant authorities to disclose security **arrangements** to the public, subject to overriding security concerns. What the limb omits is the positive duty. Keep the restriction on threat and vulnerability detail and add: a summary or description of the SMP, the Code of Conduct and the grievance route is disclosed to affected communities, and material changes are communicated to local stakeholders consistent with ESS10.

**A0c. Add the positive citations while you are in there.** ESS10 ¶27(b) requires grievance handling to be discreet, objective and sensitive and requires the mechanism to allow **anonymous complaints** — that is the anchor for the rule's "confidential way to challenge decisions". ESS10 ¶19 covers disclosure of project information, which supports the published-criteria and aggregate-results alternative to publishing names.

**A0d. Same rule, third limb — the survivor-contact carve-out (report finding 3d).** The limb tells monitors and third-party verifiers never to review individual case files, track individual cases or **contact complainants or survivors**. That is right for monitors, but read as a flat prohibition it collides with the Good Practice Note, which makes a gender-based-violence expert responsible for any discussion with survivors inside an investigation. Split the two roles: third-party monitors and verifiers check that the system works and do not contact complainants or survivors; where a case involving gender-based violence is investigated, a qualified GBV/SEA specialist is the only person who speaks with survivors. The Zambia case (a monitor phoning complainants) must still fail.

**A0e. `background_docs.py:3487-3488`, `esf_security_personnel`, GBV and SEA Obligations (report finding 3e).** The entry requires an immediate Bank Management alert and GBV/SEA expert involvement but never says **who investigates**, so once A0 and A0d are reworded the model has no supporting knowledge to draw on. Add the neutral-party rule and the ESS4 ¶27 review duty here so prompt and knowledge base agree. Add the edition to the `source` line at `background_docs.py:3442`: First Edition, October 2018.

**A0f. `background_docs.py:3494` — an unsourced "must" (report finding 3f).** *"Security personnel must not be present during community engagement meetings, consultations, or grievance hearings."* Sensible do-no-harm practice, but there is no such provision in ESS4 ¶¶24-27 or in the Good Practice Note; a search of the Note for security presence at consultations returns nothing. The repo's own Stage 3 guardrail forbids inventing established requirements and the tool is advisory only. Either source it or soften it to a question: consider whether security presence at consultations or grievance hearings would suppress participation, and separate community engagement from security arrangements where it would.

**A0g. `background_docs.py:3490-3493`, Supervision Requirements (report finding 3g).** The ISR bullet is thinner than the guidance and the audit bullet is stronger than it.

- ISR. The Good Practice Note asks the ISR to record significant changes in the security situation and in the composition of private or public security; a summary of incidents or credible allegations of abuse by security personnel in or around the project site; actions taken and follow-up on previous incidents; an update on meetings with public security providers covering commitments, performance, grievance management and the Code of Conduct; and, for armed security, training on the use of force and the Code of Conduct, and personnel rotation. That list is directly useful for FCV screening — expand the bullet to it.
- Audit. The Note says the Security Management Plan is reviewed during Bank supervision missions and that, depending on the level of risk and where appropriate, this review **may** take place through an independent security audit. It is not tied to the mid-term review. Reword to match.

**A0h. `background_docs.py:3453`, Instrument Scope (report finding 3h).** The entry says the ESF applies to IPF operations with a **Project Concept Note dated 1 October 2018 or later**. The trigger is the **Concept Decision** date, and `regime_router.classify_es_regime` already implements exactly that, citing `OPS5.03-DIR.123` §III.A ¶1. Under the new operating model there is no Concept Review at all and the router treats the OIS decision as the equivalent. Change the entry to "Concept Decision (or, for new-model operations, the OIS decision as the equivalent) on or after 1 October 2018" so the knowledge base stops contradicting the router.

**A1. `background_docs.py:2756`, inside `WB_PROCESS_GUIDE["ISR"]["fcv_considerations"]`.**
Current text asks: `"by displacement status, ethnicity, or geographic area? Is M&E functioning or are "`.
This contradicts the Stage 3 protection rule at `app.py:6047`, which is injected into the same generation. Replace the question so it asks whether aggregate results reveal exclusion, and whether any individual-level sensitive attribute is justified, minimised and protected. Suggested wording:

> Are results reported in a way that would reveal exclusion of conflict-affected groups or areas, without recording sensitive personal attributes against individuals? Where displacement, ethnic, religious or political status is held at individual level, is it necessary for the stated purpose and protected (purpose limitation, minimal fields, restricted access, retention limits, consent, threat assessment)?

Then search the rest of `background_docs.py` for the same pattern — any other place that treats disaggregation by a sensitive attribute as an unqualified good.
Test: `test_isr_entry_does_not_ask_for_ethnicity_disaggregation`.

**A2. `app.py:7467` `_PROTECTION_CHECKS`.**
The tuple implements roughly two and a half of the Stage 3 rule's five limbs. Add:
- an ethnicity / religion / political-status trigger with **no companion word required** (the existing displacement check requires one of registry / identifier / recorded / database, so "collect data on ethnic origin" passes untouched);
- a trigger for disclosing a security risk assessment in full rather than as a summary;
- a trigger for the project or implementing entity investigating allegations against security forces.

Note for each the matching live case from the report: Syria, Honduras, Cameroon.

**A3. `app.py:7490` `_add_protection_notes`.**
It reads only `priority["actions"][*]["suggested_language"]`. Extend it to the narrative, strengths, executive summary and readout prose fields, so protection-relevant text generated outside a suggested-language block is also flagged. Keep the existing idempotence behaviour — the current test asserts a second call does not double-append.

**A4.** The protection rule lives only in the Stage 3 prompt. Consider adding it to the Stage 2 prompt and the sector-lens prompts, so protection-relevant language generated earlier is also constrained.

### Group B — Paragraph 12 (findings 1, 2)

`background_docs.py:3700` and `:3711`, in `KNOWLEDGE_SNIPPETS["ipf_urgent_need"]`.

Two problems. The citation `OPS5.03-PROC.254 (effective July 2024)` is superseded. And the whole entry is legacy-framed around Condensed Procedures and a Decision Review.

- Replace both `OPS5.03-PROC.254` mentions with `OPS5.03-PROC.284` (effective 9 October 2025, last revised 30 April 2026).
- State that PROC.284 applies **only to operations with OIS creation before 18 April 2026**.
- Add a new-model branch: for OIS created on or after 17 April 2026, urgent need or capacity constraints is a one-step trigger under `OPS5.03-PROC.281` §I(iii); the single gate is the **One Review**, and the ESCP and SEP are disclosed as early as possible and no later than the One Review. There is no Decision Review in the new model.
- Keep the substance. The Paragraph 12 content itself did not change: `OPS5.03-POL.130` §III ¶12 is word-for-word identical to POL.129 ¶12, and the four triggers, the Fragile State definition (harmonised CPIA 3.2 or less, or a UN or regional peacekeeping presence for at least three years), the three/five and ten/eighteen business-day compressions and the 40 per cent retroactive financing limit are all confirmed against PROC.284.
- Ideally gate which branch is injected on `preparation_regime`, which `regime_router.classify_preparation_regime` already computes.

Tests: `test_paragraph_12_cites_the_live_procedure_not_proc_254`, `test_paragraph_12_entry_distinguishes_legacy_from_new_model`.

### Group C — policy citations (findings 5, 14)

Replace retired catalogue numbers. Known locations:
- `background_docs.py:1214`, `:1236`, `:1687`, `:1696`, `:1722`, `:2062` — `OPS5.02-POL.120` → `OPS5.02-POL.121` (effective 14 July 2026).
- `background_docs.py:1789` — `OPS5.04-POL.125` → `OPS5.04-POL.126` (effective 14 July 2026).
- Any `OPS5.03-POL.129` → `OPS5.03-POL.130`.
- `background_docs.py:1687` also says "(effective 1 February 2024)" — update to 14 July 2026.

**Paragraph numbers that survived the DPF reissue, verified against POL.121:** macroeconomic framework ¶8, PSIA ¶13, conditions and prior actions ¶16, operational structure and indicative triggers ¶17, Cat DDO ¶¶26-28, conflict exception ¶¶38-39, approval and the delegation of scalable Cat DDO approval to Management ¶40. Keep all of these.

**The one that moved:** `background_docs.py:1721` says `para 3p` for the defined term "Countries Affected by Conflict". In POL.121 it is **§II ¶3(r)** — an MPA Program definition was inserted at 3(q). Fiduciary arrangements are ¶¶22-24, not 21-24.

Tests: `test_governing_policies_use_the_14_july_2026_versions`, `test_countries_affected_by_conflict_paragraph_reference`.

### Group D — OP 8.00 (finding 8)

`background_docs.py:1004`, `:1492`, `:1555` present OP 8.00 as a live instrument; `app.py:6049` names it in the Stage 3 applicability example list. It was retired 24 June 2024 and replaced by `OPS5.08-POL.125`. The file already records this correctly at `:551` and `:658`, so it contradicts itself.

Replace every operative use with `OPS5.08-POL.125` or "the Rapid Response Option", and keep the retirement notes as history. In `app.py:6049`, swap "OP 8.00" for "the Rapid Response Option".
Test: `test_op_8_00_is_not_presented_as_a_live_instrument` — it allows a line mentioning OP 8.00 only if that line also contains "retired", "replaced" or "former".

### Group E — regime-aware lifecycle labels (finding 7)

`app.py:3747` `build_concise_lifecycle_context(doc_type, temporal_context, review_mode)` picks labels from `doc_type` and `temporal_context['processing_track']` alone, so a new-model operation can be told to "Resolve by Decision Review". `review_stage.py:377-440` already resolves gate names correctly from the regime.

Add an optional `regime_context=None` parameter to `build_concise_lifecycle_context` and to `append_core_concise_stage3_contract` (`app.py:3855`), and pass `regime_context` at both call sites — `app.py:11356` and `app.py:13731`, where it is already in scope. Default to `None` so the existing three-argument callers in `tests/test_concise_stage3_contract.py:299` and `:1079` keep working. When `preparation_regime == "new_model"`, reuse the `review_stage.py` resolver rather than emitting "Decision Review" or the generic "Resolve before the review gate".

Add a test asserting that a new-model regime context never produces the string "Decision Review".

### Group F — remaining knowledge-base currency

| Location | Change |
|---|---|
| `background_docs.py:1124-1125` | Track 1 / Track 2 → one-step / two-step, citing PROC.281 and PROC.282. Keep the observation that FCV operations usually fall in the two-step route. Test: `test_track_1_and_track_2_are_replaced_by_one_step_and_two_step` |
| `background_docs.py:1176-1178` | "Program Systems Assessment (PSA) replacing standard appraisal" → the Technical Assessment (`OPS5.04-GUID.122`), ESSA (`GUID.124`) and Fiduciary Systems Assessment (`GUID.125`), with preparation guidance `GUID.127`. Test: `test_program_systems_assessment_is_not_claimed` |
| `background_docs.py:1304` | Delete the October 2024 PAD/PD template sentence; point at `OPS5.03-GUID.182` and `OPS5.04-GUID.128`. "Decision Meeting" is legacy vocabulary |
| `background_docs.py:1804`, `:1857` | "PAD datasheet" and "PforR PAD sections" → Program Paper (PP) for new-model operations, keeping PAD on the legacy branch. Test: `test_pforr_module_uses_program_paper_terminology` |
| `background_docs.py:1684-1760` | Add a short MPA branch to the DPF guide: under POL.121 a DPF may sit inside an MPA Program (new defined term §II ¶3(q), ¶6, and a distinct Board role at ¶40). Phrase as a prompt to confirm, never a determination |
| `background_docs.py:2727-2730` | ISR frequency is stated generically as "approximately every six months". Qualify by instrument: DPF is initial within six months of Board approval then every twelve months to Loan Closing (PROC.113); IPF per PROC.278 |
| `background_docs.py:1612-1614` | The Level One "change in safeguard category to Category A" trigger is accurate against PROC.278 p.20, but Category A is legacy-safeguards vocabulary. Add one line: under the ESF an operation carries an ESRC (Low / Moderate / Substantial / High), so confirm with OPCS which regime governs the parent before treating this as a Level One signal |
| `background_docs.py:1592-1594` | "PDO change: Level 2 / RVP advisory signal (the CD concurs and the RVP decides)". PROC.278 shows TL recommends, PM concurs, CD decides for Other Level Two, with Board approval where Management judges significant institutional or operational risk including a significant PDO change. Drop the named approver — it also conflicts with the guide's own instruction not to make approval-authority determinations |
| `background_docs.py:1910-1914` | Cite `OPS5.06-GUID.160` (3 Dec 2026) for MPA. **Read the new version before relying on the existing phase-approval claim at `:1369`** ("Management at RVP level approves subsequent phases, as of FY24") — that claim was not verified against the new text |
| `background_docs.py:2222` onward | Add the Streamlined Country Diagnostic (`OPS5.01-GUID.121`, 5 Aug 2026) to the CPF/CEN evidence vocabulary, and cite `OPS5.01-GUID.120` (5 Aug 2026) alongside GUID.118. Zero matches repo-wide today. Test: `test_streamlined_country_diagnostic_is_known` |
| `background_docs.py:3745` | `OPS5.05-GUID.177` is correct and live — keep it. Add the current governing procurement anchor, `OPS5.03-PROC.286` (1 Jul 2026) and `OPS5.03-DIR.119` |
| `background_docs.py` "Last verified: 2026-04" at `:7, 111, 168, 379, 445, 536, 645, 746, 825, 970, 1579, 2215, 2253, 2661, 2944` | Re-verify each block and re-date. Add the catalogue number and effective date beside every procedural claim so the next check is mechanical |

### Group G — two smaller items

**G1. `regime_router.py:147` (finding 25).** `classify_es_regime` returns `UNRESOLVED` for any `mpa` instrument before any other test. Under `OPS5.03-POL.130` an MPA Program's phases are each an IPF, PforR or DPF, and POL.130 ¶24 applies the ESF risk classification to a Project under an MPA Program. Resolve the phase's own instrument first and route on that; fall back to `UNRESOLVED` only when the phase instrument cannot be determined.

**G2. `app.py:6049` (finding 26).** The applicability rule is prompt-only, with no deterministic backstop, even though the failure it answers (Georgia DPF, "conflict exception not triggered") was a generated-text failure. Add a post-check on the `_PROTECTION_CHECKS` pattern that flags determinative verbs — applies, does not apply, is triggered, is not triggered, is eligible — within a short window of a named policy or flexibility, and appends a verify-before-sharing note.

---

## Build parity

Nearly every change above touches a prompt, a knowledge-base entry or a deterministic rule, so all of it is parity-relevant for the ITS build at `C:\Users\wb559324\WBG\FCV-RISK-PYTHON-API`.

**Do not edit the ITS repository.** The owner's standing instruction is that this repo is Render/Posit-only and shared changes are flagged, not ported. Log each change in `C:\Users\wb559324\.claude\FCV_BUILD_PARITY.md` and list the parity items in the PR description so the owner can schedule the ITS mirror.

---

## Verification before you call it done

```powershell
C:/WBG/Python313/python.exe -m pytest tests/test_opcs_currency.py tests/test_protection_rules.py -q
```

```powershell
C:/WBG/Python313/python.exe -m pytest -q
```

```powershell
C:/WBG/Python313/python.exe -m ruff check .
```

Expect `ruff` to report roughly 88 pre-existing errors in `app.py`; do not treat those as yours, but do not add more. All 16 tests in `tests/test_opcs_currency.py` should pass when the work is complete.

Deployment, when the owner asks for it, is Posit Connect — `scripts/20261202_deploy_posit.py --deploy`. Render is a legacy test only.

---

## What this handover does NOT cover

**1. Part of the ESF guidance layer is still missing — but the part Group A needed is not.** The hash-named library holds none of it: zero matches across all 3,522 indexed PDFs for the Good Practice Notes or the Guidance Notes for Borrowers. The only current SEA/SH document there is procurement-specific (`OPS5.03-GUID.158`); the only stakeholder-engagement document is a 2009 note retired on 28 July 2026.

*The ESSs are no longer a gap, and neither is security personnel.* The owner supplied the consolidated ESF plus, in `…\README\ESF\`, the Security Personnel Good Practice Note (First Edition, October 2018), the SOGI Good Practice Note, ESS1, ESS2, ESS10 and the E&S Directive and Procedure. Group A is cited to those and findings 3b to 3h were derived from them. **Anyone re-checking the Security Personnel Note should still confirm it is the current edition** — October 2018 is a First Edition and the Bank has reissued other Notes since.

What is still outstanding, all of it public:

- Good Practice Note: Addressing Sexual Exploitation and Abuse and Sexual Harassment in Investment Project Financing involving Major Civil Works (reissued more than once — get the edition right), and the Human Development operations companion. This is the one that would firm up the SEA/SH limb at A0d
- Good Practice Notes on disability non-discrimination, on labour influx and on third-party monitoring
- ESF Guidance Notes for Borrowers for ESS1, ESS2 and ESS10 (the Standards themselves are supplied; the Borrower guidance is not)

Do not copy any retrieved text into the repository; paraphrase into the rule wording only.

**2. `OPS5.06-GUID.160` (MPA, 3 Dec 2026) was not read in full.** Only its cover page was checked. The phase-approval claim at `background_docs.py:1369` depends on it.

**3. The Personal Data Privacy family is hard to version.** Forty-eight records, many of them translations, with only `SEC4.05-POL.110` showing as live and carrying an effective date of 25 May 2018 that sits oddly against the retired `SEC4.05-POL.108` (effective 1 January 2023). Confirm the operative version with LEG before citing a paragraph number.

**4. "OIS" is expanded inconsistently in the source itself.** `OPS5.03-PROC.281` §II defines it as *Operation Information Summary*; `OPS5.03-PROC.282` §II defines it as *Operation Initiation Summary*. `app.py:5092` uses the former, which matches one of the two. Leave it as is and do not expand the acronym elsewhere until OPCS resolves it.

**5. Out of scope, by the owner's instruction:** which countries fall under OP 7.30. The app keeps its own working list deliberately.

**6. The 7 December reference note has been corrected separately.** `20261207_ppf-screeners-readme.docx` had four links resolving to retired records; they now point to POL.130, POL.126, POL.121 and GUID.120, and a Streamlined Country Diagnostic entry was added. The original is preserved as `20261207_ppf-screeners-readme_ORIGINAL-before-link-fix.docx`. No action needed here, but do not re-derive the link set from an older copy of that note.
