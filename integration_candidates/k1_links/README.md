# 2025 federal K-1 linked workpaper integration candidate

Target: coolchan03/Taxora. Private GitHub metadata request returned HTTP 404;
actual branch, commit, engine, upstream manifest and project instructions could
not be read. This independent Python 3.10+ standard-library component is NOT a
verified patch against the production tree. No live source or taxpayer data was
accessed. No copied upstream implementation or external runtime dependency.

## Scope and authority

Calendar-year 2025 Form 1065 / 1120-S K-1 to calendar-year individual return
only. Source and destination year must match. Fiscal, short years, other
recipient types and all other years are rejected until explicit rules exist.
The IRS partner and shareholder instructions establish the separate boxes and
recipient-level tax treatment:

- https://www.irs.gov/instructions/i1065sk1 (2025), income boxes and limitations.
- https://www.irs.gov/instructions/i1120ssk (2025), income boxes and limitations.
- https://www.irs.gov/instructions/i1065 (2025), partner identities and K-1.
- https://www.irs.gov/instructions/i1120s (2025), shareholder identities and K-1.

Public upstream design reference, inspected through GitHub: OpenTaxEngine
`ARCHITECTURE.md`, https://github.com/cameronehrlich/opentaxengine/blob/main/ARCHITECTURE.md
(MIT project; canonical ledger, provenance and per-owner K-1 projection).
The private manifest's pinned revision was not available. The public reference
is architectural only; no upstream source or example formulas are copied.

The module preserves source amounts, including negative losses, explicit zero,
blank, unsupported boxes and coded items. Qualified dividends are not added to
ordinary dividends; guaranteed payment totals are not added to components.
Selected issuer Schedule K totals can be checked against a complete roster of
independently supplied owner allocations. The module does not calculate pro rata
shares or validate special allocations, ownership percentages, basis, at-risk,
passive loss, QBI, SE, foreign income, Schedule D or other tax treatment. A
matched allocation is not proof of statutory compliance. No tax return is
posted, filed, rendered or transmitted. Unsupported items and statements remain
visible, and every line needs downstream tax treatment. No missing amount is
converted to a recipient tax zero. The ordinary/qualified and guaranteed total
checks deliberately reject incomplete or unusual source documents for review.

## Integration contract

Use host-issued stable opaque issuer/owner/document/return/evidence IDs. The
identity service must resolve both linked and manually entered external K-1s
onto the same canonical issuer and individual IDs. Do not pass actual TINs or
names as IDs. Source documents must be complete, authenticated and immutable;
retain every attachment in secure storage and supply an opaque reference. This
component expects a single consolidated K-1 per issuer/owner/form/year; multiple
activities, separate statements, changed entity identities, disregarded owners
and tiered entities require separate handling. Unknown boxes are carried for
review, not interpreted. The issuer adapter must normalize Schedule K line
identifiers to K-1 box identifiers and attest its expected owner roster; it must
supply explicit cents (including reviewed zero) for each reconciled box. The
issuer revision must be consistent across all owner documents in the batch.

`approve()` represents a host-authenticated review of a source snapshot; it is
not authentication, a signature or a permission check. `transfer()` checks
review binding, current source fingerprint, destination revision, duplicates
and amendments. Persist its result atomically with a compare-and-swap of both
source and destination revisions; record old/new state and reviewer in an
append-only audit log. The pure module does not provide database transactions,
access control, encryption or durable persistence. On source changes, use
`check_current()` with the authoritative complete current roster and block
finalization until all differences are resolved. Changing an external entry to
a linked issuer, or removing a source, requires a host-reviewed replacement or
removal workflow; the module deliberately refuses to overwrite such entries.
Prevent parallel manual tax posting outside this workpaper via the same host
canonical key. A source fingerprint detects changes, not authenticity.

No UI changes; UI UX Pro Max not applicable. No dependencies on prior patches.
Use the existing authoritative tax engine and client store, not a parallel
ledger. Integrate loss limitations, mapping and diagnostics only after review.

## Safe application and tests

In an isolated integration branch/worktree after reading the actual project
instructions, verify the target path is new and review the entire patch:

```
git apply --check Taxora_20261201_0700_k1_links.patch
git apply Taxora_20261201_0700_k1_links.patch
python -m unittest discover -s integration_candidates/k1_links/tests -v
git diff --check
```

Use the absolute patch path if it is not in the repository. If checks fail, do
not force application; adapt the code to the real architecture. Run the full
Taxora suite and add integration tests using synthetic clients before merging.
