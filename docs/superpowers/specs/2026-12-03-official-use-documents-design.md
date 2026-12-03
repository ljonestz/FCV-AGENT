# Phase 2: Official Use and Confidential documents on the Posit build (2026-12-03)

## Intent

Staff should be able to screen internal project documents on the Posit build,
not only disclosed ones. The project owner is the sign-off authority. The
outbound query guard from phase 1 is the main safeguard: document content
never reaches external web search. Phase 2 adds what makes this safe to invite.
That means a classification check at upload, a clear notice, classification
labels on every output, and tests proving that document content cannot reach
a query, a log or disk.

## Decisions (owner, 2026-12-03)

- **Allowed on Posit:** Public, Official Use Only (OUO) and Confidential.
  Confidential is processed exactly like OUO.
- **Strictly Confidential:** blocked. The user can override by confirming that the
  marking does not apply to the document, for example a quoted template or a
  stray header. Each override is logged with no document text.
- **Exports carry the source's highest marking** (Claude's call, accepted by the
  owner's direction that outputs are not labelled lower than their source). If
  any input is Confidential, outputs say "Confidential". Otherwise, if any is
  OUO, they say "Official Use Only". With no marking found, Posit defaults to
  "Official Use Only".
- **Render (frozen on `render/legacy`) is unaffected.** Main keeps a safe default:
  `FCV_ALLOW_INTERNAL_DOCS` off means a public-only notice, and any internal
  marking (OUO, Confidential, Strictly Confidential) gets the block-with-confirm
  treatment. The Posit deploy sets `FCV_ALLOW_INTERNAL_DOCS=1`.

## Parts

1. **Detection.** `fcv_classification.py` provides
   `detect_classification(text) -> {"level", "evidence"}`.
   - **Levels**, ordered: `public` < `official_use` < `confidential` <
     `strictly_confidential`. `unknown` means no marking was found.
   - **What counts as a marking:**
     - lines made only of the marking, in any case, such as "FOR OFFICIAL USE
       ONLY", "OFFICIAL USE ONLY", "CONFIDENTIAL" or "STRICTLY CONFIDENTIAL";
     - an all-caps marking embedded in a header or footer line;
     - "Public Disclosure Authorized" or "Public Disclosure Copy" (Public).
   - **What does not count:** the word "confidential" in running prose, as in
     "confidential grievance channel", and quoted policy names.
   - **Evidence** is a short label such as "cover line" or "header text", never
     the surrounding document text.
2. **Gate.** `/api/detect-document-type` returns `classification` for each
   upload.
   - The run routes (`/api/run-stage`, `/api/run-express`) re-detect on the
     extracted primary and context documents. They refuse with a clear 400
     message when the highest level is not allowed and the request lacks
     `classification_override: true`.
   - An override is logged as `[ClassificationOverride]`, with the assessment
     id, the level and the evidence label only.
   - The browser shows a confirm step for Strictly Confidential (and, off
     Posit, for any internal marking). It reads: "This file carries a Strictly
     Confidential marking. Strictly Confidential documents must not be
     uploaded. Continue only if the marking does not apply to this document."
     The confirm button reads "The marking does not apply"; cancel removes the
     file.
3. **Notice.** On Posit (`FCV_ALLOW_INTERNAL_DOCS=1`), one line sits above the
   upload zones: "You can upload documents classified up to Confidential.
   Do not upload Strictly Confidential documents. Documents are processed by
   the World Bank's internal AI service (mAI) and are not stored after your
   session." Off Posit: "Upload public documents only." The page reads both
   from `GET /api/feedback/status`-style config, through a new field on an
   existing config endpoint (builder's choice).
4. **Labels.** The highest classification across inputs is kept in session
   state and saved with the session.
   - The Word download puts the label in the footer, so the navy header banner
     convention is untouched.
   - The HTML download and Share .html get a top line.
   - Copy text starts with the label.
   - A Strictly Confidential override still labels outputs "Strictly
     Confidential".
5. **Guard proof.** Tests build an OUO-style synthetic document containing a
   project name, P-number, district and village names, amounts in USD and
   local currency, an implementing agency, and staff names. They run the real
   brief and query builders (`build_public_brief`, `core_queries`,
   `climate_queries`) plus `check_external_query`. They assert that no
   document-only token reaches an allowed query and that adversarial queries
   are blocked.
6. **Storage and log audit.** Tests confirm that the run routes write no
   uploaded bytes or extracted text to disk, and that app log records during a
   stubbed run contain no document sentences. The feedback problem form adds
   the hint: "Please don't paste document text."

## Non-goals

- No classification selector for users, and no OCR of image-only markings.
- No changes to prompts, schemas or the knowledge base. No ITS changes; this is
  logged in the parity doc.

## Left to the builder

- Exact detection patterns, within the rules above.
- Where the config field lives, and the confirm-dialog styling (existing modal
  styles).
- Test fixture wording.
