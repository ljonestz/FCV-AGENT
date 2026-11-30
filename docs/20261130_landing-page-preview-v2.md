# Landing-page preview v2

This revision incorporates the owner's internal WBG review and subsequent requests
to retain the existing guide, match the site's font and keep the page compact.
It supersedes the initial preview for design review. Application source is unchanged.

Accepted terminology changes: World Bank project preparation; financing instruments;
DPF consistently; expanded MPA; explicit MTR/ICR future labels; legacy Program Appraisal
Document and Restructuring Paper; instrument-specific supporting examples; CPF/CEN,
RRA, country diagnostic including SCD, CCDR and RPBA; sector and thematic lenses;
analysis steps; consistent Auto-detect; and For WBG staff use. Formats sit directly
under the first upload area. The selected Step-by-Step mode explains its behavior.

The existing OST Manual, FCV Operational Playbook and RED-team names remain at the
owner's direction. RED attribution now appears only in the header. No claim was added
that the full FCV Policy is separately pre-loaded: the checked source includes policy
references within guidance summaries. No new policy source was loaded.

SCD remains a useful inclusive example. Current official country pages use both
Systematic and Streamlined Country Diagnostic, so the UI uses the broader wording:
[Chad CPF](https://www.worldbank.org/ext/en/country/chad/cpf),
[Sri Lanka CPF annex](https://documents.worldbank.org/en/publication/documents-reports/documentdetail/099835104012663314).
The supporting-assessment distinctions also appear in the
[PforR Policy](https://thedocs.worldbank.org/en/doc/100b8a625834bdb25526e4a05391927a-0290012023/original/Policy-PforR.pdf).

Data handling remains a release follow-up. Source inspection alone cannot establish
provider retention, processing geography, or approval to upload Official Use Only
documents for each deployment. No such promises or classifications were added.
The preview itself keeps selected files local and makes no remote requests.

The preview embeds installed Open Sans weights 400/600/700, matching the site.
The existing guide markup and its navigation script were checked for exact equality
against index.html. The guide is opened on demand in the preview; its text is unchanged.

Artifacts in `output/20261130_landing-page-preview/`:

- `20261130_fcv-landing-page-preview-v2.html`
- `preview-1440-v2.png`, `preview-768-v2.png`, `preview-390-v2.png`, `preview-320-v2.png`
- `browser-checks-v2.json`

At the same 1440px viewport, screenshot height fell from 1304px to 1186px, about 9%.
Prose gate PASS; independent red-team/UX gate PASS; Playwright visual gate PASS.
All four widths passed without horizontal overflow, JavaScript errors or remote
requests. Python and JavaScript syntax checks passed. Generated artifacts are not
committed. No paid run, app integration or deployment occurred.
