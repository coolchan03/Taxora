# 2025 individual workpapers - reviewed calculation routes

Run from this worktree on P:. The workpapers return review candidates only.
They never create a final return, post data, write to client files or authorize filing.

## Command line

Use `python -B -m taxora --individual-workpaper REQUEST.json`.
The input object has exactly schema (taxora/individual-workpaper-request/1),
tax_year (2025), workpaper, records, trusted. The records and trusted digest
maps must use the same keys from the following list:

- employment-tax: payroll
- deductions: deductions
- settlement: current, inventory, payroll

Digests are supplied by independently reviewed source storage, not generated
from unreviewed taxpayer inputs as approval. The old --employment-tax route
remains available.

## Supported scope

Employment tax: reviewed ordinary resident-individual wages and SE sources,
per-person SS wage limits and excess withholding, household Additional
Medicare Tax, deduction for half SE tax. No clergy/optional SE methods,
community property reallocations, employer-specific correction admission,
foreign special payroll, or RRTA.

Deductions: reviewed full-year domestic resident 2025 cases, living taxpayers,
ordinary standard deduction incl. dependent worksheet and age/blindness
boxes, explicit itemized vs standard election, Schedule 1-A Parts I-VI
monetary candidates. Reviewed qualified employee tips limited to one employer
and occupation across the return, reviewed qualified business tips limited
to one trade/occupation, overtime premium only (not total pay), up to two
eligible vehicle records net of interest deducted elsewhere. SSN qualification
is a reviewed boolean, not an SSN. Vehicle ID is an opaque source link, not
a replacement for the required VIN on an eventual actual return. No raw
eligibility inference, multi-employer/multi-occupation tips, foreign MAGI
adjustments, dual status, death-year age facts, disaster standard-deduction
increases or dependent qualifying surviving spouse cases. MFS spouse
additional boxes require independent review of spouse eligibility. HOH scope
requires reviewed legal treatment as unmarried for the relevant deduction.
QBI and tax calculation are deliberately separate.

Settlement: reconciles separately reviewed page-two controls and payment
inventory with exact payroll source recomputation; rejects employer
correction diagnostics, duplicate evidence and unsupported claims. No credit
eligibility inference, injured spouse, payment allocation between spouses,
offsets, bank data, or automatic Form 2210 penalty computation. Penalty mode
must be explicitly reviewed; IRS-calculates mode flags unresolved amount.

Authorities: 2025 IRS Form 1040 and instructions, Schedule SE, Form 8959,
Schedule 1-A (created November 4, 2025), Social Security wage-base limits.
Source paths are also carried in the individual calculation workpapers.

Do not interpret these routes as full 1040 coverage. The application coverage
registry remains partial and filing disabled.
