# Aera trial balance import bridge — integration candidate 06

Target: `coolchan03/Taxora`, local `P:\AI Projects\Taxora`. The private GitHub
connector returned HTTP 404 on the repository metadata request. Neither the
private source, its actual branch/commit, nor its pinned manifest was readable.
This is independently authored, additive Python 3.10+ code with no third-party
dependencies. It is not a verified Taxora/Aera wire protocol or deployment.
No upstream source is copied. No required dependency on overnight patches 01–05.

## Scope and contract proposal

The importer accepts one full adjusted **preclosing** trial balance in USD for
one already-authorized company and tax return. The caller supplies a trusted
`Scope` with permanent company/client/return identifiers, exact fiscal or short
period, start tax year >= 2010, return form and book basis. The exporter must
supply a new stable snapshot ID when content changes. The signed convention is
integer cents, debit positive / credit negative; no floats, currency conversion,
closing entries, synthetic balancing rows or automatic rounding are accepted.
Beginning balances of income/expense accounts must be zero. Opening and ending
trial balances must each independently sum to zero. Income and expense ending
balances must represent the current period, not the lifetime account balances.
A balanced export alone does not prove completeness or correctness: compare to
independent source reports before approving. Aera must explicitly establish the
preclosing stage and correct date cutoffs.

`Snapshot.from_json()` expects exactly the dataclass fields in `Snapshot` and
`Row`, with a JSON array of rows and optional array of split IDs, schema_version
1 (default if omitted). Row IDs, account IDs, and optional split evidence IDs
are opaque stable source identifiers, not amounts to add to account totals. The
bridge rejects reused split IDs across rows. Do not place names, SSNs/EINs,
credentials, or free text in identifiers. No mixed-company consolidation,
individual Schedule C aggregation, currency translations, assets, payroll,
mileage, transactions, direct filing, or Aera writeback is implemented here.
Reject unsupported payloads rather than silently omit their information. The
production exporter must supply those additional payload types separately.

## Review and transactional application

1. Validate identity and permissions against the authoritative company/client
   linkage and bind `Scope` from trusted application state, never from an upload.
2. Construct the versioned book input catalog (`BookTarget`) from the selected
   year/form/workpaper. Catalog sign convention is explicit; contra-account
   signs are retained. A `Mapping` links each source account to exactly one
   compatible book input. Multiple accounts can feed a single input. Require
   all accounts to be mapped, even zero-balance accounts. Use a reviewed
   non-tax book-workpaper bucket when needed; never omit balances silently.
3. Call `prepare(scope, snapshot, catalog_id, targets, mappings)`. It returns
   immutable account contributions, source IDs, target totals and a fingerprint
   of the entire canonical proposal. Display book income and account-level
   details. Compare the opening and ending amounts to the original reports.
4. After authenticated review, call `ReceiptStore.accept` with the reviewed
   fingerprint, trusted reviewer ID and the active fingerprint that was shown
   in the review. For replacement, explicitly set `allow_replacement=True`.
   Identical retry returns a receipt without adding amounts. Historic retries
   never reactivate superseded imports. Reused snapshot IDs with changed content
   are rejected. New approved mapping for the same source is a replacement,
   not a second accounting import. One return ID cannot silently change scope.
   A SQLite transaction preserves immutable application-level receipts and
   atomically switches the active pointer; no return fields are posted here.
5. The application must use only the current receipt's contributions, never sum
   historical receipts. Apply mapped book inputs atomically in the same
   production transaction as the active pointer, invalidate calculations and
   mark all prior tax-only workpapers stale on any replacement. Do not overwrite
   unrelated manually entered tax inputs. Reject use on locked/filed returns
   unless the authorized amendment workflow creates a separate return ID.

## Tax-only differences

`TaxDifference` is an independently reviewed permanent/temporary change to net
income, with a stable adjustment ID, source account, evidence ID, reviewer and
exact accepted import fingerprint. `reconcile()` checks that the imported
snapshot is still current, rejects duplicated IDs/evidence and stale or unknown
source accounts, and gives exact book income, difference totals, and reconciled
income. Positive deltas increase reconciled income. These are workpaper inputs,
not computed tax deductions or journal entries; an account mapping does not
establish deductibility. No M-1/M-3 line assignment or tax liability is asserted.
Book balances and stored receipts are unchanged. A new snapshot or mapping must
be reviewed again; prior difference objects cannot automatically roll forward.

Example synthetic case (dollars): book income 20,000; reviewed permanent
addition 5,000; reviewed temporary subtraction 3,000; reconciliation subtotal
22,000. The actual tax engine must still determine all statutory adjustments.

## Source basis / licensing

Inspected public GnuCash engine header (stable branch, exact revision not
confirmed): https://github.com/Gnucash/gnucash/blob/stable/libgnucash/engine/Split.h
The `xaccSplitGetAccount`, `xaccSplitGetParent`, `xaccSplitGetAmount`, and
`xaccSplitGetValue` declarations distinguish account/transaction association
and transaction-commodity value from account quantity. This informed source
provenance and the explicit USD export restriction. The bridge is not linked
against GnuCash; no GnuCash code or proprietary code was incorporated.
Verify the actual Aera revision and exporter contract before integration.

Authoritative 2025 Form 1120 instructions, Schedule L and M-1 sections:
https://www.irs.gov/instructions/i1120 (2025 version inspected on Dec 1, 2026).
They distinguish balances per books from the return-income reconciliation.
The bridge does not encode form-year applicability thresholds, tax rates,
financial statement classifications or tax law conclusions.

## Integration and security gates

The SQLite store is a reference for tested transaction semantics. It is NOT an
additional production database. Port its unique keys, compare-and-swap and
transaction behavior to Taxora's authoritative encrypted client store. The
reference SQLite payload is plaintext and its immutability is enforced only
by the module API, not against a privileged SQL writer. Do not use it with real
client data. Authenticate the source, validate signature and permissions,
limit bytes and row counts at the transport boundary, and ensure the trusted
catalog is approved for the actual tax year/form/basis. SHA-256 is an integrity
and identity fingerprint, not source authentication. Reviewer IDs are provided
by trusted application code; this module does not authenticate them. Serialize
receipt replacement and reconciliation publication in the production unit of
work, and compare active fingerprint again at publication to avoid a race.
Reconciled workpapers are previews only; authoritative adjustment storage,
locking, revision audit timestamps, supersession notifications, and controlled
amendments must be implemented in the production adapter. Verify catalog sign
and equity/net-income treatment with Schedule L/M-1 adapter; do not directly
copy preclosing equity balances onto a closed balance sheet. Independent
report completeness, actual source permissions and underlying transaction
verification remain necessary. UI work is outside the scope of this patch.

## Morning safe integration

From an isolated review branch/worktree on P:, inspect the actual repo and
contract. Check that `integration_candidates/aera_import/` is unoccupied,
copy the patch locally, then:

```powershell
git apply --check Taxora_20261201_0300_aera_import.patch
git apply Taxora_20261201_0300_aera_import.patch
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = 'integration_candidates/aera_import'
python -m unittest discover -s integration_candidates/aera_import/tests -v
Remove-Item Env:PYTHONPATH
```

If Git reports external-drive ownership, use the narrowly scoped `-c
safe.directory=<actual-worktree-path>` option; do not globally disable checks.
Do not use `--reject` or force an application into conflicting production paths.
Review changes, migrate the contract deliberately, test against synthetic real
Aera exports and Taxora return adapters, then commit only verified work.
Patches 01–05 can coexist at their independent paths; no application order is
required by this module. Use the rule registry, diagnostics and reconciliation
interfaces when the real architecture has been selected.
