# Taxora document intake — integration candidate 07

Target: `https://github.com/coolchan03/Taxora`, eventual local destination
`P:\AI Projects\Taxora`. The private repository contents request returned HTTP
404 on this run. No Taxora commit, private specification, pinned manifest or
current production paths could be verified. This is a newly authored Python
3.10+ integration candidate under a distinct directory, not a patch against a
known Taxora HEAD. No upstream code was copied. The six prior overnight patches
were inspected by their actual diff paths; none adds this document-intake module.
There are no mandatory dependencies on those patches.

## Scope and verified references

- Ordinary US **2025 W-2** only, and only a subset: document kind/year, employee
  SSN comparison, employer EIN, boxes 1–6. No W-2c, territorial forms, state/local
  boxes, box 12 codes, checkbox interpretation, tax calculations, transmission,
  or complete Form 1040 mapping. A returned draft is **not a complete W-2**.
- IRS Rev. Proc. 2025-24, section 3.1 (employee-copy specifications and box
  numbering, including possible truncated SSN):
  https://www.irs.gov/irb/2025-31_IRB
- PaddleOCR public source inspected at commit
  `dab3fe35379033fdcb2d0e9572fac0b36c9a9ebf`, documented JSON output fields:
  https://github.com/PaddlePaddle/PaddleOCR/blob/dab3fe35379033fdcb2d0e9572fac0b36c9a9ebf/docs/version3.x/pipeline_usage/OCR.md
- Ollama Python structured-output example inspected at commit
  `29b7d09d10df5e46810af4d7f1742ccd6ae0a290`:
  https://github.com/ollama/ollama-python/blob/29b7d09d10df5e46810af4d7f1742ccd6ae0a290/examples/structured-outputs.py
- The above are inspected reference revisions, not confirmed Taxora dependencies.
  This candidate uses the standard library only; no upstream library source or
  copyrighted workbook content is redistributed. Review licenses before adding
  actual PaddleOCR/Ollama runtime dependencies.

## Integration contract

1. Authorized host isolates a single ordinary W-2 copy from the source document.
   It retains the encrypted original and exact rendered crop, records one-based
   original page and region in original rendered-page pixels, and creates Source
   using the actual original and crop bytes. This is a trusted host operation;
   neither the model nor a client request may supply arbitrary source hashes.
   OCR coordinates must correspond to the displayed crop. If OCR preprocessing
   transforms geometry, retain the inverse transform or display the transformed
   image and record its provenance. Multiple W-2 copies on a page must be
   separated first. PDF rendering, cropping and malware checks belong to the host.
2. Run locally installed PaddleOCR on the crop. Pass its JSON-compatible result
   (`res` envelope optional; `rec_texts`, `rec_scores`, `rec_boxes`; no PDF page
   index) into `paddle_evidence`. NumPy arrays must first be converted to JSON
   lists. The adapter checks array lengths, crop boundaries and confidence.
3. A human may choose source token IDs via `parse_selection`, or the optional
   `propose_with_ollama` adapter proposes only token IDs. It sends the local model
   OCR text and boxes, never gives it tools, and rejects unknown/reused tokens,
   unexpected keys, oversized/invalid responses and duplicate JSON keys. OCR
   text is untrusted; prompt wording is not a security boundary. The application
   must never execute OCR/model instructions or treat a selection as verified.
4. Display the original crop with the selected value and field label highlighted.
   Review every field, including the form type and year, against the actual
   document. A model may select a real token from the wrong box; evidence linkage
   alone cannot detect this. For low-confidence OCR (<0.85), require explicit
   additional confirmation. Blank means visually confirmed blank, not zero or
   an unrecognized value. For malformed amounts or split/misrecognized tokens,
   re-OCR a corrected crop or use a separate human-entered correction workflow
   with evidence, audit and review. This component does not silently repair text.
5. Construct `Review` inside the authenticated application with the selected
   client/year, reviewer identity, exact proposal digest and explicit per-field
   confirmations. Never let a model, unauthenticated request or import file set
   review flags. Use the selected individual's own expected SSN (including
   spouse where applicable). The module verifies formatting/equality, not SSA
   validity or actual ownership. If truncated, independently verify identity
   using authorized records, not the last four digits alone. Review must confirm
   this is one ordinary W-2, not a corrected or territorial form. The host must
   enforce return locking, authorization, permissions and review policy.
6. Call `review_draft` with the trusted review, client/year, expected SSN and an
   application-managed high-entropy HMAC key (at least 32 bytes), and `Existing`
   indexes queried from the authoritative encrypted store. Keep the key stable
   for existing records; rotate only with coordinated index migration. Do not
   reuse the test key. Keys for source region and crop detect repeated input;
   semantic and employer keys are scoped to client, identity, year and employer.
   Identical amounts on distinct documents block pending supervised resolution;
   changed amounts from the same employer require additional review. Distinct
   legitimate identical W-2s, corrected W-2s and replacement workflow require a
   separate supervised process. A hash is not proof of taxpayer identity.
7. Save the partial draft, reviewed evidence, review metadata and duplicate
   indexes into the existing Taxora database. Do not create a competing client
   database. **In a single transaction**, requery duplicate indexes and current
   return revision, check same-employer review against the actual existing
   record(s), call review again, enforce unique source/crop/semantic keys and
   insert; retry after concurrent edits. A stale in-memory `Existing` index is
   not a concurrency control. Scope indexes to the authorized firm/data store.
   The draft retains exact integer cents, explicit None for reviewed blanks,
   source hashes/region, token IDs/boxes and reviewer/proposal identifiers. It
   does not contain a separate employee SSN field. Store all evidence securely.
   Do not post values automatically or permit filing based on this partial draft.

## Local inference security

Default disabled. Enable only when the host has verified a local installed
allowlisted model and OS-level outbound network isolation of the Ollama service,
including cloud inference, updates/model pulls, and telemetry. `LocalPolicy`
flags are host attestations, not automatic firewall configuration. A loopback
endpoint alone does not prove local processing. Adapter connects directly to
127.0.0.1:11434, without proxy, redirects or arbitrary endpoint parameters;
rejects cloud-named model IDs and does not pull models. It never logs requests,
OCR results or errors from the server. The optional local service still receives
sensitive OCR text when enabled: disable its request logging and apply encrypted
storage, least privilege, consent, retention and incident controls. Verify
installed model and service identity externally. A socket timeout is not an
absolute process deadline; the host must enforce its own cancellable job limit.
Use encrypted/authenticated storage for all documents, OCR/evidence hashes and
review metadata; do not write real taxpayer data into fixtures or Git. The
candidate contains no real taxpayer data. Model suggestions cannot post tax
entries; approval is an application action, not a model action.

## Apply/test

On a new integration branch in the real repository, inspect existing files and
architecture first. Check the candidate paths are unused, compare its contracts
with the actual engine and database, and run `git apply --check` on the patch.
Only after review, `git apply` on that branch. Do not apply directly to main.
From the branch root on PowerShell:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPATH='integration_candidates/document_intake'
python -m unittest discover -s integration_candidates/document_intake/tests -v
Remove-Item Env:PYTHONPATH
```

Standalone tests exercise normalized PaddleOCR-shaped synthetic fixtures and
mocked Ollama HTTP requests. No actual OCR engine or model was downloaded/run;
no real taxpayer data or actual client database used. Before production, verify
actual PaddleOCR geometry/JSON on synthetic form scans, actual local model and
network isolation, authenticated UI evidence review, database rollback and
concurrent duplicate enforcement, plus support for the remaining form fields.
No interface work in this patch, so UI UX Pro Max was not needed.
