# Retirement, income and deduction workpaper routes (2025)

Run `python -B -m taxora --individual-workpaper REQUEST.json` in this
integration worktree. Use schema taxora/individual-workpaper-request/1,
tax_year 2025, a named workpaper and exact records/trusted digest maps.
Previously supported targets remain available.

New routes:
- retirement: retirement, retirement_prior
- income: income, retirement, retirement_prior, payroll
- income-and-deductions: income, retirement, retirement_prior, payroll,
  deductions (standard election only; rejects MFS spouse-itemizes cases).
- income-itemized-and-standard: preceding five plus current and prior,
  the reviewed Schedule A and its charity opening.
- income-sales-itemized-and-standard: preceding seven plus sales,
  the reviewed optional sales-tax worksheet.

Each route recomputes the same upstream records and verifies identity,
year, return revision and applicable roster, not a manually entered AGI.
The actual Schedule A is required for itemized deductions in this income
chain, and the optional sales table needs a bound source record. No
automated election, QBI, final tax calculation, refund, real-client
storage, government print or filing. See individual-retirement-income-2025.md
for strict scope and prior-year basis/contract record requirements.

Run examples/1040-retirement-income-2025-synthetic.json once generated.
