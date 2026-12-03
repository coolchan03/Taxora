# Carryforward continuity integration candidate (patch 08)

Target: coolchan03/Taxora, eventual P:\AI Projects\Taxora. GitHub connector returned HTTP 404 for the private repository on this run. The actual production source, instructions and pinned manifest could not be inspected; there is no verified Taxora base commit. This is additive Python 3.10+ reference implementation, not a drop-in application feature. No prior candidate is required. No production files, P: drive or remote branches were changed.

## Scope

- Immutable reviewed opening inventory and contiguous annual closing chain. The lot is a reviewed unused amount, with source year, activity, category, taxpayer/jurisdiction/basis scope, evidence document digest and field locator, and reviewed expiry. A pre-2010 origin is allowed only as historical evidence for a 2010+ checkpoint.
- Annual closes explicitly reconcile every opening lot, including unchanged and fully consumed lots. Current-year lots are unused amounts after current-year tax calculations, available from the following year only. Negative balances, unexplained disappearance, repeated IDs/locators (including retired lots), and out-of-order/missing years are rejected. No automatic legal expiry, usage order or deduction is inferred; a reviewed final eligible year must be honored. `None` means reviewed no expiry, not unknown.
- The predecessor content digest incorporates the entire prior chain recursively; editing a prior return revision invalidates its dependent closes. Use complete reviewed history from the opening checkpoint, never an arbitrary suffix. Digests detect changes relative to a trusted stored head; they are not signatures or proof of approval.
- `CreditRollforward2025` checks Form 3800 Part IV column (i) against columns (e), (f), (g), (h) for a single 2025 row with no carryback or upward adjustment. Column (e) is already after passive limits. Disallowed passive credits, current-year Part III, credit-specific eligibility, tax liability caps, FIFO, transfers, recapture liability, and other exceptions require separate calculations and inventory reconciliation. Never treat this row as the whole credit inventory.
- `capital_loss_2024_to_2025` computes the short/long character carryforward for ordinary unchanged-ownership resident individual returns only, using the 2025 Schedule D worksheet and prior-year net character amounts, unclamped taxable income, allowable capital loss deduction and filing status. Returns positive cents for 2025 lines 6/14 (the form adapter supplies negative signs where required). Excludes AMT, ownership/filing-status changes, decedent, debt attribute reduction, section 1256 carryback and all special cases. No other year is advertised as calculated. The host must validate the source return/year, correct deduction, eligibility and unclamped taxable income, not infer them from a clipped zero on the printed return.

## References and provenance

Independently authored code; no external source code copied. Public candidate UsTaxes (AGPL-3.0, license not adopted or linked) was inspected via GitHub connector at exact commit `2d1c3739079619ae7f67e5aa7242686e60511c6f`, file `src/redux/data.ts` (blob `8be533393fe0e5fee6c3fd387909f45e6d5da45c`). Its year-keyed information structure informed separation of annual snapshots from persistent history. See https://github.com/ustaxes/UsTaxes/blob/2d1c3739079619ae7f67e5aa7242686e60511c6f/src/redux/data.ts . No actual private manifest pin verified. Review upstream license compatibility before any reuse of upstream code.

Official references accessed December 1, 2026:
- 2025 Instructions for Schedule D, Capital Loss Carryover Worksheet: https://www.irs.gov/instructions/i1040sd (2024 to 2025); Publication 550 (2025), Capital Losses and Worksheet 4-1: https://www.irs.gov/publications/p550 .
- 2025 Instructions for Form 3800, Part IV carryovers, columns (e)-(i), and carryback/carryforward limitations: https://www.irs.gov/instructions/i3800 .
- Freeze/retain authoritative year-specific versions with the production rule package rather than relying on mutable IRS links; archive 2025 instructions before release.

## Host integration gates

Map `Scope.owner_id` to the actual stable taxpayer/entity identity and distinct jurisdiction/tax regime; this module expects opaque IDs, not SSN/EIN. Use the canonical rule registry for category/activity IDs, verified expiry and eligibility. All amounts are USD cents; no floating-point or implicit currency conversion. No short-period/fiscal-year collision handling (annual integer key only); host must reject these cases or extend keys to explicit tax periods before integration. Source year represents the tax-year label, not the document scan date.

Validate approval receipts against authenticated preparer/reviewer permissions, verify document hashes and canonical field locations, verify return revisions and unique economic source across imports, including across scopes when appropriate. A document hash/field locator is a deduplication aid, not a guarantee of economic uniqueness across different scans or amended source documents. Integrate with existing encrypted client database; do not create a competing store. Persist history plus trusted head/revision transactionally, use atomic compare-and-swap against latest return and inventory revision, and never accept stale branches; this pure function does not itself implement persistence or concurrency control. If prior year is amended, invalidate/recalculate dependent closes and drafts before permitting use; require audited explicit correction of the checkpoint if imported historical evidence changes. Verify ledger balances against the authoritative calculated closing amounts, never auto-post reviewed-looking inputs. Require explicit approval for expiry, movements and fresh lots. All unsupported ownership transfers, carrybacks, upward adjustments, revised legal attributes and special tax rules remain blocked outside this candidate. No actual NOL/passive-loss/credit eligibility calculation or filing support is implied.

## Safe application and tests

Review actual project instructions, current source and prior patches; take a clean isolated integration branch, verify no target files already exist and review language/architecture. Run from repo root:

```
git apply --check --whitespace=error-all <path-to-patch>
git apply --whitespace=error-all <path-to-patch>
```

Then run (PowerShell):

```
$env:PYTHONPATH = 'integration_candidates/carryforwards'
python -m unittest discover -s integration_candidates/carryforwards/tests -v
```

Or POSIX:

```
PYTHONPATH=integration_candidates/carryforwards python -m unittest discover -s integration_candidates/carryforwards/tests -v
```

Run actual Taxora regressions, verify the tax-year rules and storage/review integrations, and commit only reviewed changes. No UI changes or UI UX Pro Max requirements for this backend patch. Synthetic tests only.
