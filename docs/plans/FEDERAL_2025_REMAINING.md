# Federal 2025 remaining items — section plan

Status: in progress, 2026-12-29. This plan follows the user's Federal 2025 list and
`docs/WHAT_IS_LEFT.md` section 3.

## Goal

Close the remaining review-copy gaps without inventing tax rules, rates, thresholds,
captions or PDF field IDs:

1. Add Calculate adapters for Schedule EIC (qualifying-child 4a/4b checks) and Form 1040-V
   (amount validation and formatting).
2. Build the Schedule J 2022-2025 Schedule D Tax Worksheet path, including one third of
   lines 2b and 2c allocated to each base year and the prior-year rate schedules.
3. Close fixed-asset ledger gaps: section 179 recapture and partial-use disposals.
4. Close entry-grid gaps: W-2 state/local boxes and rental/K-1 passive-loss limits.
5. Wire Forms 1045 and 1139 to Calculate, including the lettered line 1 claim detail,
   year columns, eligibility and direct deposit.
6. Handle Forms 8867, 5472, 8858 and 8938 with the pinned 2026 copies until official 2025
   revisions exist; mark every use unverified and keep the warning cover.
7. Check historical rule years 2010-2024 against pinned official sources and report what
   is verified, partial or missing.

## Official sources

Only hash-pinned IRS PDFs in `data/irs*sha256.json` are used. 2025 forms use the 2025
revision; prior revisions are used only when the IRS still serves that revision as the one
in force for 2025. The 2022 and 2023 Schedule D instructions (`i1040sd--2022.pdf`,
`i1040sd--2023.pdf`) are pinned here for the Schedule J base-year worksheet thresholds and
ordinary tax. Forms 8867, 5472, 8858 and 8938 have no published 2025 revision; the pinned
2026 copies are labelled as unverified 2026 references and are never counted as verified
2025 sources.

## Work streams

- **Schedule EIC / 1040-V:** derive the 4a/4b check boxes from the child table and reviewed
  student/disabled/younger facts; validate and format the 1040-V amount. No credit is
  posted to Form 1040 from these screens.
- **Schedule J:** extend `schedule_d_tax_worksheet.py` to 2022-2025 and add the
  Schedule J worksheet path; the caller supplies each year's Schedule D and qualified
  dividend facts. Refuse the capital-gain path until those facts are given.
- **Ledger:** route section 179 recapture through the existing Form 4797 Part IV column and
  apply the official partial-use disposal rule (business-use percentage on disposed
  property); add focused tests.
- **Entry grids:** accept W-2 boxes 15-20 and carry them into the state return screens;
  compute rental and K-1 passive-loss limits with `form8582_allocation` when the reviewed
  facts suffice and refuse otherwise.
- **1045 / 1139:** adapters read line 1a-1c / 1a-1d, per-year before/after columns, line 33
  / 29 and direct deposit fields; require the eligibility gate to be answered before
  Calculate returns a refund.
- **2026 references:** resolve the four 2026 reference PDFs only with the unverified warning
  cover; add checked maps/screens only from the pinned PDFs' own field names and captions;
  expose no verified 2025 claim.
- **Historical audit:** machine-check which years 2010-2024 have pinned forms, rules and
  engines; document missing/blocked years; no year is marked verified without an official
  pinned source.

## Acceptance checks

- Focused unit tests for each work stream and `scripts/release_check.py`,
  `scripts/audit_refusals.py --check`, `git diff --check`.
- Update `PROGRESS.md`, `KNOWN_ISSUES.md`, `COMPLETION_CHECKLIST.md`,
  `docs/WHAT_IS_LEFT.md`, `docs/WHAT_IS_MISSING.md` and the refusal audit in the same
  commit. Commit with the Freebuff footer and push `main`.
