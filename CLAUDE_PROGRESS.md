# CLAUDE_PROGRESS.md - Taxora cycle 13 recovery

Branch: claude/taxora-cycle13 (base b069e07, commit 52282d6)
Source: recovered from codex-recovered-candidate uncommitted working tree (196 files copied).

## Verified
- Full suite: python -B -m unittest discover -s tests -> Ran 1143 tests, OK (about 175 s, Windows, P: drive).
- Log: .artifacts/cycle13-tests.log (git-ignored, not committed).

## Implemented (per code and tests, not new this cycle)
- Linked K-1 review and loss limits: taxora/linked_k1*.py, taxora/loss_limitations.py.
- Form 6198 (at-risk) and Form 8582 (passive) are implemented in loss_limitations.py and registered in taxora/coverage.py as 2025 schedules. The earlier handoff list named them as next work; they were already done.

## Not verified or not implemented
- Native UI and storage acceptance: not verified.
- Partial coverage only: no complete return, no filing, no state returns, no depreciation/MACRS engine.
- Aera integration and electronic filing: not present.

## Next
- Choose the next uncovered area from registry/coverage.json and implement it with tests.

## Cycle 14: MACRS half-year schedule (taxora/macrs.py)
- Added exact-Decimal MACRS schedule for 3/5/7/10/15/20-year property, half-year convention, with cent-exact cumulative totals.
- Tests: tests/test_macrs.py, 7 tests, all OK (python -B -m unittest tests.test_macrs).
- Verification status: the 7-year row was cross-checked against published MACRS tables (Paychex 2025, ustax.tools). The 3/5/10/15/20-year rows are entered from Publication 946 Table A-1 but NOT yet checked against the IRS source; they must be verified before acceptance.
- Not implemented: mid-quarter/mid-month conventions, Section 179, bonus, ADS, listed property, dispositions/recapture. Form 4562 is not yet wired to this module.

## Cycle 14 verification
- Form 4562 Part III workpaper (taxora/form4562_depreciation.py) with 14 tests in tests/test_form4562_depreciation.py.
- Full suite: 1164 tests OK (python -B -m unittest discover -s tests -v, 1690 s on the P: drive). Log: .artifacts/cycle14-verbose.log (git-ignored).
- MACRS 3/5/10/15/20-year rates still need Pub 946 Table A-1 verification before acceptance.

## Cycle 14: MACRS rates verified
- All six Table A-1 half-year rows (3/5/7/10/15/20-year) match the official IRS Publication 946 PDF (https://www.irs.gov/pub/irs-pdf/p946.pdf, Table A-1, PDF page 71), extracted locally with pypdf.
- tests/test_macrs.py pins the exact published values (new test: MacrsPublishedTableTests). 22 tests OK with the Form 4562 workpaper.
- Remaining MACRS scope gaps: mid-quarter and mid-month conventions, Section 179, bonus, ADS, dispositions.

## Cycle 14: mid-quarter MACRS tables
- Added Tables A-2 to A-5 (mid-quarter, Q1-Q4) to taxora/macrs.py, read from the same official Publication 946 PDF (printed pages 71-72). Every row was parsed programmatically and matched with 0 mismatches against the module.
- The module takes an explicit convention; it does not decide whether the 40-percent mid-quarter test applies. That test remains a caller/workpaper input.
- Tests: tests/test_macrs.py (26 tests with the Form 4562 workpaper, all OK).
- Still not implemented: mid-month convention (Table A-6 and A-7 for real property), Section 179, bonus, ADS.

## Cycle 14: 2025 Form 1120-H arithmetic (HOA returns, partial)
- taxora/rules.py: 2025 package (lines 8-25) from the official 2025 form and instructions (https://www.irs.gov/pub/irs-pdf/f1120h.pdf, https://www.irs.gov/pub/irs-pdf/i1120h.pdf), each pinned by SHA-256 in _SOURCE_META. 2024 unchanged.
- registry: (2025, US, 1120-H, form) partial. Coverage-count tests updated 55 -> 56 for the one new partial target.
- Tests: tests/test_form1120h_2025.py (hand-computed values). Full suite: 1175 tests OK.
- Still blocking: Section 528 qualification (60%/90% tests), attachments, credits, printed output (see TASKS.md P2-P8).

## Cycle 14 - HOA Section 528 qualification tests (P2, partial)

- taxora/hoa_qualification.py: 60% gross-income test and 90% expenditure test from the 2025 Form 1120-H instructions (Items B and C), exact decimal comparisons, missing amounts rejected, untestable ratios (zero gross or zero expenditures) not met.
- tests/test_hoa_qualification.py: 13 tests, all passing (python -m unittest tests.test_hoa_qualification).
- Not yet wired into taxora/rules.py: the 2025 result stays non-fileable (QUALIFICATION_NOT_VALIDATED) until exempt-function classification (P3) and attachments (P4) are done.

## Cycle 14 - HOA exempt-function classification (P3, done)

- taxora/hoa_income_classification.py: income items must carry a documented category; exempt categories are condominium, residential and timeshare assessments, each matched to the association type; nonexempt categories follow the 2025 instructions list. Every category cites its sentence. Unclassified, negative, mismatched and empty inputs are rejected.
- qualification() feeds the classified totals into the Section 528 tests.
- tests/test_hoa_income_classification.py: 11 tests. With test_hoa_qualification: 24 passing.
- Still blocking filing: attachments (P4), credits and payments (P5), printed output (P6).

## Cycle 14 - HOA attachments (P4, done)

- taxora/hoa_attachments.py: lines 5, 6, 7, 14, 15 and 21 of Form 1120-H require the attached form or statement when nonzero (2025 instructions, Assembling the Return and line descriptions). A required attachment is satisfied only by a non-blank reference. A missing line is MISSING_INPUT, not zero.
- tests/test_hoa_attachments.py: 9 tests, all passing.
- Still blocking filing: credits and payments (P5), printed output (P6), association types (P7), multi-year coverage (P8).

## Cycle 14 - HOA credits, recapture and payments (P5, partial)

- taxora/hoa_payments.py: line 23g = 23b + 23d + 23e + 23f + backup withholding; line 24 owed and line 25 overpayment from line 22 (input). Nonzero 23d, 23e and 23f need Form 2439, Form 4136 and Form 3800. Lines 23a and 23c are blocked because the instruction text here does not cover them. Line 21 investment credits are blocked (sections 48, 48C, 48E). Line 22 recapture needs the LIHTC, QEV or NMTC label.
- tests/test_hoa_payments.py: 14 tests, all passing.
- Not done: line 22 total-tax arithmetic (the instruction text does not state the line 21 treatment, so it is left to the existing total-tax code) and the 23a source.

## Cycle 14 - HOA printed summary (P6, partial)

- taxora/hoa_print.py: prints lines 1-25 with the 2025 form's printed captions (taken from the saved 2025 form PDF). Missing lines print MISSING, never 0.00. Output is marked DRAFT unless fileable.
- tests/test_hoa_print.py: 6 tests, all passing.
- Not done: the government-format layout and attachment list on the printed package, and the official copy.
