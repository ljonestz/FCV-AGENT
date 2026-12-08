# Handover prompt — OPCS currency alignment (7 December 2026)

Paste everything below the line into a fresh Claude Code session opened on
`C:\Users\wb559324\OneDrive - WBG\Documents\GitHub\FCV-AGENT`.

---

You are picking up a policy-alignment job that was reviewed but not finished. A
7 December 2026 cross-check compared the FCV Project Screener's prompts,
knowledge base and deterministic rules against current World Bank operational
policy. The branch `fix/opcs-currency-crosscheck` (pushed, tip `73a6238`) carries
the finished fixes and an executable specification for the rest.

## Read these three, in this order

1. `docs/20261207_opcs-currency-implementation-handover.md` — the build
   instruction. Work grouped A to G with `file:line`, suggested wording,
   verification commands, parity note and coverage caveats. This is your task
   list.
2. `tests/test_opcs_currency.py` — 25 tests, each tied to a catalogue number and
   effective date. **19 fail by design.** They are the specification. Green is
   the definition of done.
3. `C:\Users\wb559324\OneDrive - WBG\Claude_Outputs\20261207_screener-opcs-crosscheck\20261207_opcs-crosscheck-report.md`
   — the evidence behind each finding, with severity and parity flags. Read it
   when a test's intent is unclear. It is outside the repo on purpose.

A reusable index of all 3,522 PPF PDFs (filename, title, catalogue number,
effective date, last revised, retired) sits beside the report as
`20261207_ppf-library-index.tsv`. Use it to check whether a document is live
before citing it — do not re-scan the library.

## Start here

```powershell
cd "C:\Users\wb559324\OneDrive - WBG\Documents\GitHub\FCV-AGENT"
git checkout fix/opcs-currency-crosscheck
C:/WBG/Python313/python.exe -m pytest tests/test_opcs_currency.py tests/test_protection_rules.py -q
```

You should see 10 passed, 19 failed. Work Group A first, then B to G in any
order. Run the suite after each group. Do not change a test to make it pass
without saying so and giving the policy reason.

## Ground rules that bind this work

- **Advisory only.** The tool makes no policy, compliance, eligibility,
  endorsement or clearance determination. Every recommendation is a suggestion
  for professional review. Do not introduce a mandatory claim you cannot source.
- **No OPCS source material in the repository.** Cite by title, catalogue
  number, section and effective date, and paraphrase. Never paste a passage from
  a non-public document into code, tests or docs.
- **Parity.** Every change to a prompt, a knowledge-base entry, a delimiter
  schema, a Stage-3 priority JSON field, a route or the knowledge base must be
  mirrored in the ITS build (`C:\Users\wb559324\WBG\FCV-RISK-PYTHON-API`) and
  logged in `C:\Users\wb559324\.claude\FCV_BUILD_PARITY.md`. **Do not edit or
  fetch from the ITS repo yourself** — flag each shared change for the owner.
- **Branch discipline.** Stay on `fix/opcs-currency-crosscheck`. Never commit to
  `main`, never force-push, never rewrite history.
- **Deployment.** Posit Connect is the default target
  (`scripts/20261202_deploy_posit.py --deploy`). Render is a legacy test only.

## Sources you have locally

All in `C:\Users\wb559324\OneDrive - WBG\OPCS policies and proceedures\`:

- the hash-named PPF library (3,522 PDFs) plus the index described above
- `README\114278-WP-REVISED-PUBLIC-Environmental-and-Social-Framework-Dec18-2017.pdf`
  — the consolidated ESF, 121 pages, E&S Policy for IPF plus ESS1 to ESS10.
  **Not in the hash-named library**, so a title search there will not find it
- `README\ESF\` — the Good Practice Note on the use of security personnel (First
  Edition, October 2018), the SOGI Good Practice Note, ESS1, ESS2, ESS10 as
  standalone PDFs, and the E&S Directive and Procedure

## What is still missing, and is public

Retrieve these if you have web access, confirm the edition date, then re-check
Group A against them:

- Good Practice Note on Addressing Sexual Exploitation and Abuse and Sexual
  Harassment in IPF involving Major Civil Works, and its Human Development
  companion. **This is the one that would firm up A0d**, the survivor-contact
  carve-out
- Good Practice Notes on disability non-discrimination, labour influx, and
  third-party monitoring
- ESF Guidance Notes for Borrowers on ESS1, ESS2 and ESS10 — the Standards
  themselves are supplied, the Borrower guidance is not

Also confirm the Security Personnel Note is still the current edition. October
2018 is a First Edition and the Bank has reissued other Notes since.

## Three open items the review could not close

1. **`OPS5.06-GUID.160`** (MPA, 3 December 2026) was never read past its cover
   page. The phase-approval claim at `background_docs.py:1369` depends on it.
2. **The Personal Data Privacy family is hard to version.** Forty-eight records,
   many translations, only `SEC4.05-POL.110` showing live with an effective date
   of 25 May 2018 that sits oddly against the retired `SEC4.05-POL.108`
   (effective 1 January 2023). Confirm the operative version with LEG before
   citing a paragraph number.
3. **"OIS" is expanded inconsistently in the source itself.** `OPS5.03-PROC.281`
   §II says *Operation Information Summary*; `OPS5.03-PROC.282` §II says
   *Operation Initiation Summary*. `app.py:5092` uses the former. Leave it and do
   not expand the acronym elsewhere until OPCS resolves it.

Out of scope by the owner's instruction: which countries fall under OP 7.30. The
app keeps its own working list deliberately.

## One known rough edge in the work already landed

Banning `CERC` on PforR will mangle the legitimate sentence "PforR has no CERC
equivalent" into nonsense via the scrub map. The handover documents a suggested
alternative. Fix it when you reach Group F.
