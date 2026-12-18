# Schedule A and optional sales-tax CLI routes

Use the existing command `python -B -m taxora --individual-workpaper REQUEST.json`
from the isolated integration worktree. Request schema:
taxora/individual-workpaper-request/1; tax_year 2025; workpaper; records;
trusted (reviewed digest for each named record).

New targets and exact record keys:

- schedule-a: current, prior
- itemized-and-standard: current, prior, deductions
- optional-sales-tax: sales
- sales-and-schedule-a: sales, current, prior
- sales-itemized-and-standard: sales, current, prior, deductions

The combined target recomputes the optional table, verifies the precise
Schedule A source amount and election, then reconciles the selected
deduction against the existing Schedule 1-A workpaper. Nothing posts,
selects an election automatically, generates a government return or
authorizes filing. Use independently reviewed receipts, not digests
generated from unreviewed source inputs as a replacement for approval.

The registry records partial Schedule A, Schedule 1-A, deduction,
settlement and optional sales-tax workpapers. Full 1040 remains unsupported.
See individual-schedule-a-2025.md and optional-sales-tax-2025.md for limits.
