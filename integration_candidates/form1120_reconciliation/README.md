# 2025 Form 1120 Schedule L / M-1 reconciliation

Independent Python 3.9+ additive candidate. No Taxora base commit available: the
private repository metadata request returned GitHub HTTP 404 on this run.
Do not apply blindly. The first three overnight patches target different
`integration_candidates/` directories; no runtime dependency on any of them.

## Authority and scope

- IRS 2025 Form 1120 page 6 (verified visually):
  https://www.irs.gov/pub/irs-prior/f1120--2025.pdf#page=6
- IRS 2025 Form 1120 instructions, Schedule L, Schedule M-1, Item D:
  https://www.irs.gov/instructions/i1120
- Architectural reference only: OpenTaxEngine `opentaxengine/engine.py`,
  commit `90035119e91513e6eae1473f47e9eb8abb2467e8`, blob
  `819bb318d14dcf236ab28fb87d5f66a3e7bd2caa`, inspected via GitHub.
  Its per-field provenance concept informs source identifiers; this module
  is independently written, not a copy of upstream code. The upstream
  evaluator's implicit missing-value defaults are deliberately avoided.

Only the 2025 ordinary Form 1120 line structure is implemented; no claims
about other forms, years, jurisdictions, M-2/M-3 computation, or a complete
return. An upstream applicability resolver must verify Schedule L and M-1
are applicable, including Schedule K question 13 and M-3 requirements and
exceptions. The module consumes that decision, not an inference based on
one entity's balances. Initial/final/short-year/consolidated situations and
continuity with prior years must be handled by the authoritative adapter.

## Adapter contract

1. Map **book**, not tax-basis, balances to every Schedule L leaf identifier
   for both periods; explicitly verify zeros. Use integer cents and opaque
   source IDs linked to the source book snapshot. Contra balances are
   positive magnitudes; lines 15 and 28 are calculated, not user overrides.
   Provide independent book totals, including liabilities and equity. Gross,
   contra and net values are exposed; the form renderer must map columns
   (a)/(b)/(c)/(d), including line 22 stock subtotals, and perform independently
   validated IRS rounding. The results are cents, not printed whole dollars.
2. Supply independently computed return page 1 line 28 (before NOL and
   special deductions), Item D and Schedule K item 9. Do not derive those
   inputs from this component itself to manufacture a passing reconciliation.
   In the permitted M-3 Part I plus M-1 mode also supply M-3 Part I line 11.
3. Provide book net income and every M-1 adjustment group explicitly. An
   empty list means confirmed no adjustment. Line 2 is book federal income
   tax, 3 excess capital losses, 4 taxable income not in books, 5a book
   depreciation, 5b book charitable contributions, 5c applicable travel and
   entertainment, 5other other book expenses not deducted; 7interest exempt
   interest, 7other other book income excluded from return, 8a tax depreciation,
   8b tax charitable deductions, 8other other deductions not charged to books.
   These are reviewer-approved **reconciling amounts**, not necessarily full
   book or tax totals; never double-count a net adjustment and its components.
   The adapter must derive eligibility and line classifications under the
   correct statutory rules. Signed corrections retain their direction.
4. Maintain allocation identity and source evidence. Duplicate allocation
   IDs are rejected, but repeated source references are allowed for distinct
   allocations. Upstream mapping must prevent semantic duplicates and ensure
   reference integrity and a consistent snapshot. The component does not
   verify references against an actual database or mutate bookkeeping records.
5. Route issues to the existing diagnostics engine; nonzero unresolved
   permanent/temporary classifications are an internal review blocker, not a
   statutory e-file rejection. `reconciled` indicates component-level checks
   only. Statement hints identify nonzero Schedule L lines that require
   supporting detail; document presence and completeness must be separately
   validated. M-1 itemized entries remain on the immutable input for renderer
   use. Never log raw source IDs or actual values to general telemetry.
6. Keep original ledger, book adjustments and tax-only adjustments distinct.
   Integrate with one authoritative Taxora engine. Review licensing and
   actual production interfaces before moving files or adapting the code.

No UI, client database, tax rates, tax deduction calculation, file encryption,
or electronic filing is included. No client data or upstream code was copied.

## Test and apply

After reviewing paths and adapter compatibility, create an isolated branch
or worktree at the actual Taxora base, then:

```
git apply --check Taxora_20261201_0100_form1120_reconciliation.patch
git apply Taxora_20261201_0100_form1120_reconciliation.patch
python -m unittest discover -s integration_candidates/form1120_reconciliation/tests -v
git diff --check
```

Tests use synthetic values. Run Taxora's full suite plus form rendering,
rounding and source mapping integration tests before marking supported.
