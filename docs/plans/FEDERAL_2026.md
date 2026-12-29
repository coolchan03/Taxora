# Federal 2026 remaining items — section plan

Status: in progress, 2026-12-29. This plan covers the owner's Tax year 2026 list and
`docs/WHAT_IS_LEFT.md` section 4.

## Goal

Close the review-copy gaps that do not need unpublished final 2026 sources, and keep every
use of a 2025 source marked for later change:

1. Re-check official 2026 sources and pin only final 2026 files.
2. Route built 2026 calculators into Form 1040 Schedule 1/2/3 and the 2026 capital path.
3. Add 2026 paths (or explicit refusals) for Forms 3468, 3800, 8962 and 8993.
4. Extend 2026 Forms 1065, 1120-S and 1120-H beyond page 1 from the pinned 2026 form faces.
5. Add 2026 entry screens and visually checked print maps for the missing calculators.
6. Make 2026 state coverage and refusals explicit; do not reuse 2025 state law silently.

## Official sources

- Checked irs.gov on 2026-12-29. Still final 2025 or draft only: `i1040gi`, `f1040sa`/`i1040sca`,
  `f8949`/`i1040sd`, `f8995`/`i8995`, `f8995a`/`i8995a`, `f1120`/`i1120`, `f4562`/`i4562`,
  `f4797`/`i4797` (and `f1040sd` is final 2026).
- `data/irs-2026-pdf-sha256.json` lists 126 pinned 2026 files. All 126 are present in the
  gitignored `references/federal/irs/2026/` and hash-verified; 29 were re-fetched and verified
  from irs.gov during this pass.
- No draft PDF is used and no draft SHA-256 is pinned.

## Work streams

- **Calculator flow:** `taxora/calculator_flow_2026.py` validates each 2026 calculator result
  and maps it to Schedule 1/2/3 leaves, Schedule D leaves or the provisional 2026 Form 4797.
  `form1040_from_data` accepts the results by name or in a `calculators` mapping, refuses
  duplicate manual leaves and 2025 results, and propagates `provisional_2026` keys.
- **Extra forms:** Forms 3468, 3800 and 8962 accept `tax_year=2026` on the pinned 2026 form
  face with 2025 instructions/figures as marked placeholders (`f3468`, `f3800`, `f8962`).
  Form 8962 uses the 2026 face where lines 28-29 are reserved; Form 8993 is refused because
  the 2026 two-page form renumbers and changes the sections and `i8993--2026` is not pinned.
- **Business pages:** `taxora/business_2026_pages.py` adds Schedule B, Schedule K, Schedule L,
  Schedule M-1, Schedule M-2, K-1 and K-1 summaries for Forms 1065 and 1120-S, plus the
  one-page Form 1120-H return helper, from reviewed entries and the printed 2026 form faces.
  Results are unverified review arithmetic because the 2026 instructions are not pinned.
- **Screens and maps:** `screens_2026.py` gains screens for Forms 2441, 461, 4835, 4970,
  5329, 8582, 8801, 8829, 8839, 8941, 4972, 6781, Schedules B, C, E Part I and F, and the
  Form 1120 provisional calculation. Fifteen new 2026 maps are visually checked from pinned
  PDFs and registered in `print_2026.py`.
- **States:** `taxora/state_2026.py` marks all 51 jurisdictions `blocked_source` for 2026
  (with no-individual-income-tax notes), `state_coverage.coverage(2026)` reports no 2026
  package, and `entry_states.review_saved(..., 2026)` refuses every 2026 draft. 2025 state
  behavior is unchanged.

## Acceptance checks

- Focused 2026, business, calculator, print, state and form tests; `scripts/release_check.py`,
  `scripts/audit_refusals.py --check`, `scripts/state_review_sheet.py --check`,
  `scripts/check_historical_rule_years.py --check` and `git diff --check`.
- Update `YEAR_2026_STATUS.md`, `docs/PROVISIONAL_2026.md`, `PROGRESS.md`, `KNOWN_ISSUES.md`,
  `COMPLETION_CHECKLIST.md`, `docs/WHAT_IS_LEFT.md`, `docs/WHAT_IS_MISSING.md` and
  `docs/REFUSAL_AUDIT.md` in the same commit. Commit with the Freebuff footer and push `main`.

## Still blocked or open

- Final 2026 sources listed above; no 2026 return is filing-ready.
- Form 1120 PDF, return and print sets for 2026 remain refused; only the provisional
  calculation chain runs.
- Form 8993 2026 is refused (changed face, unpinned instructions).
- 2026 Form 1040 Schedule 1 worksheets, Schedule D Tax Worksheet/28%/1250 worksheets,
  Forms 8949 rows and listed-property limits remain blocked on final sources.
- 2026 state returns have no pinned 2026 source or rule package.
- `1040s1a` 2026 map, other non-calculator 2026 maps, saving 2026 screen entries, 2026
  screens in the main window and UI visual review remain open.
