# Taxora reviewed workpaper requests (2025 federal)

This development workflow recomputes an independently reviewed JSON request. It is
not tax-return approval, signer authentication, a client-database import, a filing
workflow, or a substitute for source-document and tax-treatment review.

## Native Workpapers window

1. Open **Workpapers** in the preparation workspace.
2. Choose **Open reviewed JSON** and select a supported request (not a prior result).
3. Enter the canonical JSON SHA-256 supplied by the separate review record. A
   matching digest establishes request integrity only; it does not establish who
   approved it or whether the tax treatment is correct.
4. Inspect the Calculations, Review, and Sources and digests tabs. Search for a
   calculation line with the Find a line field.
5. Select **Clear results** to remove the displayed request results. No request
   or result is saved by the Workpapers window. Do not confuse this with secure
   deletion from operating-system memory or a previously copied clipboard item.

Synthetic examples remain selectable and visibly distinct from imported requests.
Cancellation does not change the current display. Starting a new calculation
clears old calculation results, and failure does not leave stale amounts visible.

## CLI

    python -B -m taxora --reviewed-package REQUEST.json --review-digest EXPECTED_SHA256
    python -B -m taxora --linked-k1-income REQUEST.json --review-digest EXPECTED_SHA256

The generic reviewed-package route accepts only whitelisted 2025 calculation
request schemas, strict UTF-8 JSON up to 1 MiB, unique object keys, no floating
point or nonfinite JSON numbers, and a separately provided expected digest.
Decimal monetary values must be represented using the request schema's decimal
strings. Request integrity uses the existing taxora.individual_payroll.digest
function (canonical JSON), not the SHA-256 of raw, pretty-printed file bytes.
The generic route does not accept precomputed workpaper result JSON or dynamically
load a module named by a request. Input and client files are read-only.

A successful calculation command returns JSON review evidence; success does not
mean that component reconciliation passed. Inspect component_reconciled where
the result schema provides it and the diagnostics. Every supported calculation
result is review-only; can_finalize, can_file and can_efile are false.

## K-1 income bridge

Schema: taxora/reviewed-linked-k1-income/1

- Portfolio-only mode reconciles Form 1040 lines 2a, 2b, 3a and 3b from the
  recomputed linked issuer inventory and independently reviewed nonlinked
  portfolio amounts. It checks the primary/spouse roster, return identifiers,
  source digests, qualified dividend subsets, and recomputed income/AGI
  workpaper. Other K-1 items are not admitted by this mode.
- Scoped ordinary loss/NOL mode additionally requires the exact linked
  activity and Form 461/Form 172 request chain. It reconciles Schedule 1 total,
  the reported capital-gain line and AGI. Nonzero separately stated taxable
  items, unsupported rental categories, distributions, repayments and other
  Form 461 line 8 adjustments require separate treatment, not guessed entries.
- The independent nonlinked portfolio and other Schedule 1 evidence must
  represent distinct reviewed sources, excluding amounts already included in
  the linked issuer or loss/NOL inventories.
- Unreconciled comparisons suppress the individual-income result, while
  preserving the discrepancies and relevant source evidence for review.

The bundled synthetic request examples cover both modes and include exact
review digests in taxora/workpaper_viewer.py. Never use these examples as
real-client authorization.

## Remaining boundaries

Taxora's client-file foundation is synthetic and not a production tax filing
system. Do not import live taxpayer PII into development fixtures or logs.
The reviewed request window is intentionally detached from client storage.
Connecting approved workpaper requests to immutable client/return revision
records, completing remaining tax treatments, preparing government forms,
privacy and security acceptance, and filing are separate unfinished work.

## Linked individual tax, credits and settlement

Schema: taxora/reviewed-linked-k1-tax/1

The request binds the exact reviewed K-1 individual-income request and one of
the existing individual income-to-tax routes (regular tax, tax settlement,
or child credits plus settlement). The nested income, retirement, prior
retirement and payroll requests and their digests must be identical to the
ones reviewed in the K-1 income bridge. Equal dollar totals alone are not
enough to replace these source records.

The portfolio-only tax route rejects any nonzero ordinary business, rental,
guaranteed payment, capital gain/loss, distribution, repayment or separately
stated taxable amount outside the implemented portfolio scope. Unresolved
issuer statements/items require separate treatment. The ordinary loss/NOL
route also reconciles the standard or itemized deduction, absence of
Schedule 1-A deductions in the supported NOL scope, taxable income before QBI,
and the reviewed Schedule D character and capital-gain amounts. Tax and
refund outputs are suppressed when linked-source or cross-stage controls fail.
QBI qualifications, self-employment income classification, earned income,
other taxes, credits and payment eligibility remain independently reviewed
inputs; this bridge does not infer them from K-1 boxes.

    python -B -m taxora --linked-k1-tax REQUEST.json --review-digest REQUEST_SHA256

The generic --reviewed-package route and Workpapers window also support this
request schema. Three pinned synthetic examples demonstrate regular tax and
settlement, child tax credits and settlement, and loss/NOL continuity through
settlement. None is a completed tax return.

## Immutable synthetic return review evidence

The separate schema-v2 ReturnStore can now retain reviewed workpaper evidence
without posting amounts to the return. This is an explicit opt-in CLI/API
workflow for existing synthetic files, not a migration of the existing native
client UI or a live-taxpayer filing workflow.

Supported requests currently have an explicit client_id, return_id, tax_year,
filing_status and revision_id at their root: linked K-1 source inventory,
linked K-1 individual income, linked K-1 individual tax, and individual NOL.
The selected stored return must be a confirmed native 2025 calendar-year
original federal Form 1040 with an explicitly stored filing_status. The
revision_id in the request is the SHA-256 of that exact immutable stored
source revision, not a guessed revision number or the digest of a JSON file.
Canonical UUID4 identifiers issued by the storage layer are supported;
raw SSNs and EINs are not accepted as linked opaque identifiers.

Preview (no attachment save):

    python -B -m taxora --bind-reviewed-workpaper REQUEST.json --return-db CLIENT.taxora --return-id RETURN_UUID --expected-revision REVISION_NUMBER --snapshot-digest SNAPSHOT_SHA256 --review-digest REQUEST_SHA256

Explicitly retain the request and recomputed-result receipt:

    python -B -m taxora --attach-reviewed-workpaper REQUEST.json --return-db CLIENT.taxora --return-id RETURN_UUID --expected-revision REVISION_NUMBER --snapshot-digest SNAPSHOT_SHA256 --review-digest REQUEST_SHA256

Replay a retained review against its original immutable revision:

    python -B -m taxora --replay-reviewed-workpaper RECORD_ID --return-db CLIENT.taxora --return-id RETURN_UUID

The attachment is a metadata-only new version under _reviewed_workpapers.
Original draft fields and the source revision remain unchanged. The stored
record contains the canonical reviewed request, source and attachment
revision, request and recomputed-result digests, reconciliation status, and
disabled filing flags. The store's transactional expected-revision check
prevents overwriting a concurrent edit. Replay recomputes the original
request, verifies historical provenance and the metadata-only attachment,
and reports whether the current substantive draft is unchanged. Even a
metadata-only newer revision requires current-revision review; a matching
payload is not a current-head approval. Changing the calculation version
or source inputs requires review again rather than silently accepting a
stale result. Unreconciled evidence may be retained for diagnostics, with
unsupported calculation outputs suppressed.

The request is independently reviewed; binding a request to a source snapshot
does NOT establish that each reviewed amount was derived from that draft,
authenticate the reviewer, verify taxpayer consent, or authorize automatic
posting or filing. Do not store live taxpayer data in this synthetic
development workflow. The CLI requires an existing ordinary .taxora file on
P: on Windows. Attachments are bounded to 32 records and 4 MiB of canonical
metadata; individual canonical requests are bounded to 1 MiB.

### Native Return Evidence window and return inventory

Open **Workpapers -> Return evidence** to inspect a selected existing synthetic
schema-v2 return database. Open database lists only eligible confirmed 2025
original federal individual returns, with their exact stored revision and
snapshot SHA-256. The inventory exposes opaque IDs and review receipt metadata,
not the original draft payload or retained request bodies. Refresh rereads the
current return anchors and validates the historical origin of retained receipts.

Open reviewed JSON and enter the independently reviewed canonical request
SHA-256. Preview recomputes against the selected revision without saving.
Attach review evidence is enabled only after a successful preview of that exact
database, return, revision, snapshot digest, request path and expected request
digest. Changing a selection or digest invalidates the preview. Attachment
requires a separate confirmation and recomputes the request again before using
the store's expected-revision transaction. Selecting a retained record and
choosing Replay selected review recomputes the historical request and displays
its original evidence, stale-draft status and current revision review requirement.
No calculation amounts are posted into tax inputs.

The equivalent metadata inventory is available through:

    python -B -m taxora --list-reviewed-returns --return-db CLIENT.taxora

A forged or altered receipt cannot be legitimized merely by computing a new
record digest: inspection and subsequent attachment check its historical
metadata-only source and attachment revisions. Unresolved or invalid records
require review. The native window operates asynchronously on an explicitly
selected synthetic file; it is not connected to the v1 client store and does
not migrate, create or approve real taxpayer returns.
