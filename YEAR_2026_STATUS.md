# Tax year 2026 status (2027-01-01)

This page lists the 2026 sources found on irs.gov and the 2026 build.
Existing 2024 and 2025 work is unchanged. No e-filing.

## Batch 9 (2027-01-01): whole return sets and newly final sources

This section replaces older lines below that say otherwise.

- **Final on irs.gov, read, not pinned:** `f8995` (Created 5/1/26), `i6251` (Nov 19, 2026), `i8889` (Aug 4, 2026), `i3800`
  (Dec 16, 2026), `i1040s8` (Dec 23, 2026) and `i8993` (Rev. December 2026). This container's network refuses irs.gov, so
  they could not be downloaded or hash-pinned.
- **Still 2025 or draft:** 22 files, each with three searches, in `docs/source_search_2026.csv`. The ones that block most are
  `i1040gi`, `f1040sa`, `f8949`, `f8995a`, `f1120`, `f4562` and `f4797`. No draft is used.
- **Now built:** Form 8889 for part-year, mixed and age 55 coverage and split family limits; Form 6251 line 4 for married
  filing separately above $640,200; whole Form 1065 and Form 1120-S review sets; the Form 1040 set with its supporting forms.
- **Confirmed:** Form 8995 lines, thresholds and the minimum deduction line, and the Schedule 8812 worksheets, already matched.

## Batch 8 (2026-12-29): calculator flow, business pages 2+, more maps/screens, 2026 forms and state status

- **Official sources re-checked on irs.gov 2026-12-29:** still 2025 revisions (or drafts only) for
  `i1040gi`, `f1040sa`/`i1040sca`, `f8949`/`i1040sd`, `f8995`/`i8995`, `f8995a`/`i8995a`,
  `f1120`/`i1120`, `f4562`/`i4562` and `f4797`/`i4797`. `f1040sd` is final 2026 and pinned.
  No draft was used and no 2026 pin was added. The manifest lists 126 pinned 2026 files; all
  126 are present locally and hash-verified (29 were re-fetched and verified during this pass).
- **Calculator flow (`taxora/calculator_flow_2026.py`):** `form1040_from_data(tax_year=2026)`
  now accepts built 2026 calculator results by named argument or in a `calculators` mapping:
  Schedule E Part I/Form 4835 -> Schedule 1 line 5; Schedule F -> line 6; Form 461 -> line 8p;
  Forms 5329/4137/8919/8959/4972/8962 -> Schedule 2; Forms 2441/8880/5695/8801/8839/8396/8859/
  3800/8962 -> Schedule 3; Form 6781 and Form 6252 capital routes -> Schedule D lines 4/11;
  Forms 6252 business/4684-B/8824 -> the provisional 2026 Form 4797 (2025 layout, key `f4797`);
  Form 8606 -> Form 1040 line 4b (sets it when entered 4b is zero, else must tie); Schedule B
  ties to lines 2b/3b; Form 8582 limits Schedule E; Form 8829 ties to Schedule C line 30;
  Form 4952 ties to Schedule A line 9; Form 8941 stays in trace for Form 3800 input. Duplicate
  manual leaves, unknown calculators, 2025 results and non-2026 use are refused. `form1040_print_2026.py`
  lists unprinted supporting forms on the cover.
- **Extra 2026 forms:** Forms 3468, 3800 and 8962 accept `tax_year=2026` on the pinned 2026 form
  face with 2025 instructions/figures as PROVISIONAL placeholders (`f3468`, `f3800`, `f8962`);
  Form 8962 uses the 2026 face where lines 28-29 are reserved (so excess advance PTC on line 27
  is not capped by the 2025 Table 5) and the 2025 applicable figure/FPL table as a placeholder.
  Form 8962 net PTC -> Schedule 3 line 9 and excess advance PTC -> Schedule 2 line 1a; Form 3800
  line 38 -> Schedule 3 line 6a. Form 8993 2026 is refused: the pinned two-page Rev. December
  2026 face renumbers Sections 1-2 (lines 1-18g), exclusions 19a-19i and Part III 20-29, and
  `i8993--2026` is not pinned. `form1120_chain.py` now passes `tax_year` to Form 8993 so a 2026
  Form 1120 using Form 8993 refuses instead of taking the 2025 path.
- **Business beyond page 1 (`taxora/business_2026_pages.py`):** Form 1065 Schedule B, Schedule K,
  Schedule L, Schedule M-1, Schedule M-2, K-1 and K-1 allocation summary; Form 1120-S Schedule B,
  Schedule K, Schedule L, Schedule M-1, Schedule M-2, K-1 and K-1 summary; Form 1120-H return
  helper (the pinned 2026 form is one page). Reviewed entries only; results state
  `instructions_reviewed=False`, `can_file=False`, `can_efile=False`. The 2026 business PDF,
  return and print sets still refuse; no 2026 business return is filing-ready.
- **Screens and print maps:** 61 screens in `screens_2026.py` (`python -m taxora entry-2026`),
  adding Forms 2441 (credit and benefits), 461, 4835, 4970, 5329, 8582, 8801, 8829, 8839
  (adoption and employer benefits), 8941, 4972, 6781, Schedules B, C, E Part I, F and a Form
  1120 provisional calculate-only screen. 15 new visually checked maps (1040sb, 1040sc, 1040se,
  1040sei, 1040sf, 2441, 461, 4835, 4970, 5329, 8582, 8801, 8829, 8839, 8941); 38 forms are
  printable under `print_2026` and 27 are in `CALCULATOR_FORMS`. `print_2026.refusal("1120")`
  still says 2026 Form 1120 print is not built. The `1040se` map covers column A property lines
  only; Schedule E Part II and other property columns are unmapped.
- **2026 states (`taxora/state_2026.py`):** all 51 state/DC jurisdictions report `blocked_source`
  for 2026 (no pinned 2026 state form/instruction/rule package; no 2025 fallback).
  `state_registry.jurisdiction_status(code, 2026)` and `require_jurisdiction` refuse with unblock
  steps, `state_coverage.coverage(2026)` reports `not_supported` for every jurisdiction, and
  `entry_states.review_saved(saved, 2026)` refuses every 2026 draft. 2025 state behavior is
  unchanged. No 2026 state return is built or filing-ready.
- **Still open:** final 2026 sources above; 2026 Form 1120 PDF/return/print sets; Form 8993
  2026; Form 1040 Schedule 1 worksheets, Schedule D Tax Worksheet and 8949 rows; listed-property
  limits; 2026 business return sets and PDFs; 1040s1a and other remaining 2026 maps; saving 2026
  screen entries; 2026 screens in the main window; 2026 state returns; e-filing. No return is
  filing-ready. Focused tests are listed in `PROGRESS.md` (2026-12-29) and the plan is
  `docs/plans/FEDERAL_2026.md`.

## Batch 7 (2026-12-25): provisional 2026 placeholders (owner direction: use 2025, change later)

This section supersedes older Batch 5/6 bullets that say 2026 is completely blocked. The final
2026 sources are still missing, and **no 2026 rule, threshold or SHA-256 pin was added from a
draft**. On owner direction, the 2025 versions are used as clearly marked placeholders:

- **`taxora/provisional_2026.py`**: shared registry (`CHANGE_LATER`), `warning()` and `mark()`.
  Every marked result has `provisional_2026: True`, `provisional_sources`, `change_later`,
  `unverified` (starts `PROVISIONAL 2026 - USES 2025 SOURCES; CHANGE WHEN FINAL 2026 SOURCES POST`),
  `rules_tax_year: 2025` and `can_file: False` / `can_efile: False`.
- **Schedule A (`f1040sa`)**: `individual_schedule_a.calculate` accepts a 2026 record with a
  2025 prior-year opening and uses 2026 SALT and vintage years on the 2025 layout; `form1040_from_data.py`
  accepts the provisional 2026 Schedule A workpaper and marks the return. `SCHEDULE_A_2026_REFUSAL`
  is now the provisional warning, not a refusal.
- **Form 8995-A (`f8995a`)**: `form8995a.py` accepts `tax_year=2026` using the 2026 thresholds
  and ranges (minimum computed for reviewed active trades on provisional layout) and marks its result and trace;
  the `form1040_from_data.py` QBI path accepts it for 2026.
- **Form 1040 instructions (`i1040gi`)**: 2026 Schedule 2 lines 1y, 7, 8, 13a, 13b, 13g-13o, 13z
  and Schedule 3 lines 6z, 13b, 13z are accepted as reviewed inputs using 2025 instructions;
  the return is marked with `i1040gi`. Other unsupported lines still refuse.
- **Form 1120 chain (`f1120`)**: `form1120_chain.compute` and `schedule_j` accept `tax_year=2026`
  via `_rule_year` (2026 maps to the 2025 Form 1120 page 1, Schedule J and NOL rules) and mark
  the result. PDF, return and print sets still refuse 2026. Form 1120-S and 1065 are unchanged.
- **Form 4562 / 4797 (`f4562`, `f4797`)**: `fixed_asset_ledger.build_ledger` and
  `calculate_asset` accept 2026 with 2026 section 179 limits on the 2025 layout and mark both keys; `form4797.form4797` takes
  `tax_year=2026` with the 2025 form and marks the result.
- **Form 8949 (`f8949`)**: `box_totals` uses the 2025 boxes for 2026; `schedule_d_totals` marks
  its 2026 result (`rules_tax_year: 2025`).
- **Print**: `form1040_print_2026.py` shows a provisional line on the cover when the result is marked.
- **Still not done**: final 2026 forms/instructions are not posted; 2026 business PDF/return/print
  sets, 2026 Form 1120-S/1065, other unsupported Schedule 2/3 lines, 2026 states and e-filing
  remain refused or absent. Details and the change-later checklist: `docs/PROVISIONAL_2026.md`.
- **Tests**: `tests/test_provisional_2026.py`, updated `test_schedule_a_2026_refusal.py`,
  `test_form8995a.py`, `test_year_2026_from_data.py` and `test_fixed_asset_ledger.py`.

## Batch 6 (2026-12-25 re-check): final 2026 source status

Checked on irs.gov again on 2026-12-25. No new rules, values or pins were added from drafts.

- **Still final 2025 (blocked):** Form 1040 instructions `i1040gi.pdf` (page prints 2025, Feb 25, 2026);
  Forms `f1120.pdf` (2025, posted 01/08/2026), `f4562.pdf` (2025), `f4797.pdf`, `f8949.pdf`,
  `f8995a.pdf` and `f1040sa.pdf` (2025). The IRS forms list checked for Form 1120 shows revision
  2025 for Form 1120 and its instructions.
- **Drafts only (not for filing, not used):** `irs-dft/i1040gi--dft.pdf` (2026, posted 2026-11-24),
  `irs-dft/f4562--dft.pdf` (2026, posted 12/15/2026), `irs-dft/i4797--dft.pdf` (2026, posted
  12/11/2026) and `irs-dft/i8995a--dft.pdf` (2026, posted 2026-11-24). Drafts are not pinned and
  no code or test uses them.
- **New final source:** Instructions for Schedule C (Form 1040), `i1040sc.pdf`, now prints 2026
  (Dec 1, 2026). This instruction update alone does not unblock a 2026 business return chain:
  Forms 4562, 4797, 8995-A, Schedule A and the Form 1040 instructions remain 2025 final.
- **What this means:** 2026 business return chains, 2026 Schedule A/8995-A and 2026 Schedule 2/3
  lines that depend on the final Form 1040 instructions stay blocked. The 2026 Schedule 2/3 lines
  already wired from the final 2026 form faces (Batch 5) are unchanged.

## Batch 5 (2026-12-25): final 2026 Schedule 2/3 form faces and wiring

This section supersedes older bullets below that say 2026 Schedule 2/3 entries are refused.

- **Sources re-checked on irs.gov 2026-12-25.** `f1040s2.pdf` and `f1040s3.pdf` were
downloaded and print **2026** (final forms; IRS forms listing showed them posted 12/01/2026).
Their SHA-256 values match the pins already in `data/irs-2026-pdf-sha256.json` and the
visually checked 2026 maps:
  - `f1040s2--2026.pdf` sha256 `f77ecdf5d4cd5096e544e4f93c3263bbb0bd444f4dc20b08c627b6d01190ae88`
  - `f1040s3--2026.pdf` sha256 `86c6d0c15c80a287c61cbc01fa9c15690aaa4bec6f4d5a918eef2c3b1703f92c`
- **Still blocked for 2026 rules:** `i1040gi.pdf` (Form 1040 instructions, which contain
the Schedule 2/3 instructions) is still the 2025 revision (downloaded on 2026-12-25; printed
2025). Only an early-release 2026 draft (`irs-dft/i1040gi--dft.pdf`, dated 2026-11-24) was
found; it is not pinned and nothing here uses it. Final 2026 Form 1040 instructions are still
needed for lines that depend on eligibility, exceptions or worksheets.
- **Still 2025 for business returns (checked on irs.gov 2026-12-25):** `f1120.pdf` ("For
calendar year 2025"), `f4562.pdf` (2025), `f4797.pdf` (no 2026 revision), `f8949.pdf` (2025)
and `f8995a.pdf` (2025). `f1040sa.pdf` and `i1040sca.pdf` are also still 2025. The 2026
business page-1 figures in `taxora.business_2026` remain calculation-only; full 2026 business
chains, return sets, print maps and PDF fills stay blocked until those forms are final.
- **What is wired (schedule arithmetic + data path):**
  - `taxora.individual_schedules_2_3` now takes `year=2026` and computes the final 2026
    Schedule 2 lines (1z, 3, 14, 15, 16c, 17d, 19c, 20, 21) and Schedule 3 lines (7, 8, 14, 15)
    from the printed 2026 form faces. 2026 Schedule 3 lines 5b and 6e are reserved and refused.
  - `form1040_from_data(tax_year=2026)` accepts only 2026 Schedule 2/3 leaf lines from built
    2026 calculators or the printed form face: Schedule 2 lines 4 (Schedule SE; or a reviewed
    leaf when `schedule_se` is not given), 5 and 18 (Form 5329 via
    `schedule2_lines_2026`), 6 (Form 8960 line 17), 11 and 17b (Form 8959), 16a (Form 4137),
    16b (Form 8919), 13c/13d (computed from `hsa` by `form8889_2026`, or a reviewed leaf), and
    17c (W-2 box 12). Line 2 is computed from Form 6251 AMT and line 4 from `schedule_se`.
    Schedule 3 accepts line 2 (Form 2441 line 11), line 3 (computed from `education` by Form
    8863 or a reviewed leaf), line 4 (Form 8880), line 5a (Form 5695 carryforward 2026), line
    6b (Form 8801), line 6c (Form 8839 line 18), line 6g (Form 8396), line 6h (Form 8859) and
    line 10 (extension payment). The 2026 totals flow to Form 1040 lines 17, 20, 23 and 31
    (`line 3` -> 17, `line 21` -> 23, `line 8` -> 20, `line 15` -> 31).
  - 2026 Schedule 8812 Part II-B line 22 and Credit Limit Worksheet B line 8 now use
    Schedule 2 line 16c and line 17c through the shared helper (final 2026 Schedule 8812
    page 2 checked). Schedule 3-A line 4 now receives Schedule 2 line 20 (draft Schedule 3-A,
    still UNVERIFIED).
  - Form 8960's 2026 line candidate is now `schedule2.6` (2025 stays `schedule2.12`).
  - 2026 Schedule 2/3 printing fills every nonzero supported line in its 2026 box, refuses any
    other nonzero line, and lists the supporting forms that are not printed (Forms 5329, 8960,
    8959, 4137, 8919, 2441, 8880, 5695, 8801, 8839, 8396 and 8859 when used).
- **Still refused for 2026 (clear message, not silently accepted):** Schedule 2 lines 1a-1f,
  1y, 7-10, 12, 13a, 13b, 13e-13z, 17a, 19a and 19b (Forms 8962, 8936 Schedule A, 4255, 8611,
  965-A, 8853, 8621, Schedule H or final 2026 instructions needed); Schedule 3 lines 1, 6a, 6d,
  6f, 6i-6l, 6m, 6z, 9, 11, 12, 13a-13e and 13z (Forms 1116, 3800, Schedule R, 8936, 8834,
  8911, 8912, 8978, 8962, 4136, 2439, 1062 or the 2026 payroll/extension rules needed). Form 1040
  Schedule A, Form 8995-A, other Schedule 1 worksheets and 2026 Schedule D leaves remain
  open as listed below.
- Tests: `tests/test_year_2026_schedule23.py` (new: pins, arithmetic, calculator wiring,
  Schedule 8812 mapping, Schedule 3-A mapping, printing), updated
  `tests/test_year_2026_from_data.py`, and updated one stale 2026 line-candidate expectation
  in `tests/test_year_2026_individual.py`. Focused run: 134 passed, 6 skipped (PDF fill tests
  skip without references/).

## Batch 4 (2026-12-22): calculators, printing, screens, business page 1

This section supersedes older bullets below that say Form 8889 is not wired, no 2026 screens or business chains exist,
or printing covers only Form 1040 and a few schedules.

- IRS re-check: newly final since batch 3 are only Form 990 and i1065s23 (both pinned). Schedule A, Form 8949, the
  Schedule D instructions, Forms 8995 / 8995-A, 1120, 4562, 4797 and the Form 1040 instructions are still not 2026.
- Calculations with `tax_year=2026` (or a 2026 function), from the pinned 2026 form faces: Forms 8606 (Parts I-III),
  5695 (carryforward only), 8880, 6252, 4684 (Sections A and B), 8824 Part III (**UNVERIFIED** ordering rules), 4137,
  8919, 4952, 4972, 6781, 8396, 8859 and 8959. Tests: `tests/test_year_2026_forms.py`.
- Form 8889 (full-year coverage only) is wired into `form1040_from_data(tax_year=2026, hsa=...)`; Schedule 2 lines
  13c, 13d and 14.
- Business: `taxora/business_2026.py` figures page 1 of Forms 1065, 1120-S and 1120-H from reviewed entries.
- Printing: added visually checked maps for Forms 4137, 4684, 4952, 5695, 6252, 8606, 8824, 8880, 8919, 8959 and
  page 1 of 1065, 1120-S, 1120-H. `print_2026.calculation_review` makes a review copy.
- Screens: `python -m taxora entry-2026` (`taxora/screens_2026.py`). Opened from a client (desktop "2026 entry", web More > Tax year 2026), entries are saved in the client file.
- Calculators added 2026-12-23: Forms 2441, 461, 4835, 4970, 5329, 8582, 8801, 8829, 8839, 8941 and Schedules B, C, E Part I
  and F (tests/test_year_2026_calculators.py). Schedule C feeds Form 1040; no screens or print maps for any of them.
- Not built: these calculators (other than 8889 and Schedule C) do not flow into Form 1040 or a business return; Forms 8993
  (the 2026 form is substantially new), 8962, 3468 and 3800; no 2026 niche or state returns.

## 2026 sources available now

`scripts/acquire_2026_references.py` checked the current-year PDFs at
`https://www.irs.gov/pub/irs-pdf/` for the 2025 file list plus extra 2026
sources. It reads the printed revision of each PDF and pins only files whose
revision year is 2026 in `data/irs-2026-pdf-sha256.json` (101 files pinned,
saved under the gitignored `references/federal/irs/2026/`).

Finished 2026 forms/instructions now pinned include:
- Form 1040 and Schedules 1, 1-A, 2, 3, 8 (Schedule 8812), B, C, D, E, SE,
  F, H, J, R, SS, 1040-SR, 1040-SS, 1040-X, 1040-NR,
  1040-NR schedules, 1116, 1118, 1120-H, 1120-S, 1120-S K-1, 1065, 1065 K-1,
  K-2/K-3, 1120-F/H/FI/FM3/FP/POL, 1041, 1041 K-1, 2441, 3468, 3800, 461,
  4835, 4952, 4970, 5329, 5471, 6251, 8582, 8829, 8839, 8863, 8865, 8889,
  8959, 8960, 8962, 990 schedules, 706-GSD/GST/SJ, 709.
- Instructions: 2026 i1040sb, i1040sc, i1040se,
  i1040sf, i1040sh, i1040sj, i1040sr, i1040sse, i1041si, i1041sk1,
  i1120pol, i2441, i4562, i709, i8582, i8801, i8829, i8839, i8865, i8865k23, i8941, i461, i5695.
  Corrected 2026-12-23: i1040s8, i8863, i8995 and i4562 had been listed as 2026 but irs.gov serves the 2025
  text under those names; they are no longer pinned as 2026.
- Publication 1040 (2026), Tax and Earned Income Credit Tables, and
  Publication 915 (2026).
- Rev. Proc. 2025-32 (2026 inflation adjustments).

Not yet a 2026 revision on irs.gov when checked (122 files; still 2025):
- Forms: 1040-ES/ESN, 1040 Schedule A, 1120 and most 1120 series, 4562,
  4797, 8949, 8995, 8995-A, 8995-AA, 8825, 8990, 990 family, 706 and
  schedules, 4136, 4868, 7004, 709-NA.
- Instructions: i1040gi (2026 Form 1040 instructions), i1040nr, i1040sca,
  i1040sd, i1040x, i1040c, i1120 series, i6251 is still 2025 (IRS posted a
  2026 draft at `irs-dft/i6251--dft.pdf`), i8960
  is still 2025 (the 2026 Form 8960 itself is final).
- 38 more downloads returned a PDF but the printed revision year could not
  be read by the script; they are listed in the manifest `failed` array with
  status 200 and are not pinned.

2026 law changes that affect this build (P.L. 119-21 / Rev. Proc. 2025-32):
- Standard deduction $32,200 MFJ/QSS, $24,150 HOH, $16,100 single/MFS;
  additional age/blind $1,650 married, $2,050 unmarried (birth before
  1962-01-02); dependent floor $1,350 + $450 earned.
- 2026 tax rate brackets and 0% / 15% capital-gain tops; 0% to $98,900 MFJ,
  $49,450 single/MFS, $66,200 HOH; 15% to $613,700 MFJ, $545,500 single,
  $306,850 MFS, $579,600 HOH.
- CTC $2,200 per child; ACTC $1,700. EIC maximum $8,231; investment income
  limit $12,200.
- Section 179 $2,560,000 / $4,090,000 phase-out, SUV cap $32,000.
- QBI threshold $403,500 MFJ, $201,775 MFS, $201,750 all other returns.
- Schedule SE wage base $184,500; optional method maximum $7,560; farm test
  $11,340 / $8,186.
- AMT exemption $90,100 single/HOH, $140,200 MFJ/QSS, $70,100 MFS; phase-out
  now 50%, thresholds $500,000 / $1,000,000 / $500,000; 26% bracket
  $244,500 ($122,250 MFS). Form 6251 for 2026 is built (see below); MFS line 4
  above $640,200 is refused because the 2026 instructions are not posted.

## Done for 2026 (first pass)

- `taxora/year_rules.py`: 2026 sources and per-year values with citations;
  `SUPPORTED_YEARS = (2024, 2025, 2026)`.
- Generated 2026 tax table (`taxora/tax_table_2026.py`, 2,062 rows) and 2026
  EIC table (`taxora/eic_table_2026.py`, 1,405 rows, 8 footnotes) from the
  pinned Publication 1040 (2026) pages 2-13 and 16-27; build scripts
  `scripts/build_tax_table_2026.py`, `scripts/build_eic_table_2026.py`.
- `taxora/eic_2026.py`: EIC Worksheet A/B for 2026 with the 2026 table.
- `individual_regular_tax.py`: 2026 Tax Table / Tax Computation Worksheet,
  QDCGT worksheet and simplified Form 8995 QBI; Schedule D Tax Worksheet for
  2026 is refused (not built).
- `individual_deductions.py`: 2026 standard deduction only; 2026 Schedule 1-A
  entries are refused (not built yet).
- `schedule_se.py`, `niit_8960.py`, `form8863.py`, `section179.py`,
  `schedule8812_limits.py` and `individual_credits.py`: 2026 paths with 2026
  values (EIC/CTC/ACTC from 2026 forms and Rev. Proc. 2025-32).
- `taxora/schedule_eic_2026.py`: 2026 Schedule EIC qualifying-child tests and
  EIC Steps 1, 3 and 4, using 2026 dates and field names and `eic_2026`.
- `taxora/amt_6251.py` and `taxora/year_rules.py`: 2026 Form 6251 lines 1-11
  (exemptions $90,100 / $140,200 / $70,100; 50% phase-out over $500,000 /
  $1,000,000 / $500,000; 26/28% bracket $244,500 / $122,250 with $4,890 /
  $2,445 subtraction; Schedule 1-A line 43 in line 1a; line 2b refund from
  Schedule 1 line 1 or 8z) and Part III line 19/25 amounts ($98,900 / $49,450
  / $66,200 and $545,500 / $306,850 / $613,700 / $579,600). MFS line 4 above
  $640,200 is refused until the 2026 instructions are posted. AMT flows to
  Schedule 2 line 2.
- `taxora/form8889.py` `form8889_2026`: Form 8889 for 2026 (f8889--2026 sha256 e206d84f...,
  checked against the pinned file). Full year of the same self-only ($4,400) or family ($8,750)
  coverage; lines 2, 4, 9, 10, 14a-19 as on the form; Schedule 1 line 8f and 13; Schedule 2 lines
  13c and 13d (2026 numbering; 17c/17d are other taxes in 2026). Refused: partial-year, mixed or
  Medicare months, age 55+, spouse split (line 6), since the 2026 instructions are not pinned.
- `form1040_from_data(..., tax_year=2026)`: limited path with 2026 table,
  QDCGT, simplified QBI, Form 8863, EIC (direct inputs or Schedule EIC
  filer/child tests), Schedule 8812 (direct inputs), standard deduction and
  Form 6251 AMT. Schedule D for 2026 (`capital.schedule_d`, reviewed 8949
  totals) flows to line 7a when the result is a loss (line 21, limited) or
  zero (wired 2026-12-22, tests/test_form1040_schedule_d_2026.py). It refuses
  for 2026: Schedule D with 8949 rows, prior-year carryover, 28%/1250 inputs,
  any gain on line 16 (the line 22 tax needs i1040sd--2026), losses over the
  limit (Capital Loss Carryover Worksheet), Forms 4797/6252/4684/8824 (not
  pinned), Form 8889, Form 8995-A, Schedule 1 worksheets, Schedule 1-A amounts,
  MFS Form 6251 line 4 above $640,200 and user-entered Schedule 2/3 lines.
- Schedule D 2026 check (2026-12-22, pass 2): i1040sd--2026, f8949--2026 and i8949--2026 are still 2025 revisions on irs.gov (printed text checked), so they stay unpinned. The gain flow uses only the pinned f1040sd--2026 Part III text. Line 22 tax on gains is not built (`LINE22_NOT_BUILT`).
- `taxora/schedule_d_2026.py` (added 2026-12-22): 2026 Schedule D lines 7, 15,
  16, 17 (flow), 21 (loss limit $3,000 / $1,500 MFS, printed on f1040sd--2026
  line 21) and the Form 1040 line 7a amount. Pinned source: f1040sd--2026.pdf
  only (sha256 740d5abb..., re-downloaded and hash-matched). Form 8949 totals
  (lines 1b, 2, 3, 8b, 9, 10) and the Schedule D line 6 / 14 carryovers are
  reviewed caller inputs, because f8949--2026 and i1040sd--2026 are not pinned.
  Fail closed: both lines 15 and 16 gains raise (lines 18-20 need the unpinned
  28% and 1250 worksheets and the Schedule D Tax Worksheet); a loss over the
  limit is flagged `carryover_worksheet_required` and not carried; line 22 tax
  is not computed. 14 hand-checked tests in `tests/test_schedule_d_2026.py`.
- 2026 tests: `tests/test_source_pins_2026.py`,
  `tests/test_year_2026_individual.py`, `tests/test_year_2026_from_data.py`,
  `tests/test_schedule_eic_2026.py` and 2026 cases in
  `tests/test_amt_6251.py`. Stale 2024/2025 tests that expected 2026 to be
  rejected now use 2027.
- `taxora/coverage.py` now lists the five 2026 partial packages: individual
  deductions, regular income tax, qualified dividends/capital gain tax,
  individual tax chain and simplified Form 8995.

- 2026-12-22 (batch 3): 27 newly posted 2026 PDFs pinned (includes f8606, f5695, f8880, f4137, f4972, f6252, f6781, f4684, f8824, f8801, f8396, f8859, f8919, f8941, f8993, f8810, f8804, i461, i5695, i8801, i8829, i8941, i1045, f1045). Schedule D gains are now wired: net capital gain goes to the 2026 QDCGT worksheet when lines 18-19 are zero and Form 4952 is not filed (KNOWN_ISSUES "2026 Schedule D"). Older bullets below that say gains refuse at line 22 are superseded.
- 2026-12-22 (batch 3): Schedule 1-A 2026 lines 1-44 are built in `taxora/individual_deductions.py` from the pinned f1040s1a--2026 form face (no 2026 instructions: eligibility stays with the reviewer). The total is entered on the data path as "13b" (printed line 13a) with `amt['schedule1a_line43']`; the 2026 print puts it on line 13a and lists Schedule 1-A as not printed. Older bullets below that say Schedule 1-A is refused are superseded.
- 2026-12-22 (batch 3): Schedule 3-A is figured (`schedule3a=` on the data path), **UNVERIFIED** from the IRS draft; see KNOWN_ISSUES.md.

## Not done for 2026 (open)

_Updated 2026-12-29: Batch 8 at the top supersedes the bullets below where they conflict._

- Form 6251: the final 2026 instructions (`i6251--2026.pdf`) are not posted;
  the MFS line 4 additional amount above $640,200 is refused, and Part III
  inputs that differ for the AMT (Schedule D as refigured) are still caller
  inputs. Form 2555 and the AMT foreign tax credit (line 8) are not built.
- Schedule A (Form 1040) for 2026: BLOCKED, fail-closed. `f1040sa--2026.pdf`
  and `i1040sca--2026.pdf` are not pinned (irs.gov still shows a 2025 revision,
  checked 2026-12-19). `taxora/individual_schedule_a.py` refuses any 2026 record in
  `calculate` and `calculate_with_deductions` with `SCHEDULE_A_2026_REFUSAL`; the
  Form 1040 data path refuses the Schedule A workpaper for 2026. Tests:
  `tests/test_schedule_a_2026_refusal.py`. Unblock steps: (1) when irs.gov posts
  2026 revisions of f1040sa and i1040sca, run `scripts/acquire_2026_references.py`;
  (2) pin the verified SHA-256 values in `data/irs-2026-pdf-sha256.json`; (3) build
  the 2026 Schedule A calculation from the pinned 2026 instructions only (no 2025
  rules), with hand-checked tests; (4) remove the refusal and update
  `tests/test_source_pins_2026.py` NOT_YET_2026.
- Form 1040: Schedule A workpaper, Schedule D/capital leaves (2026 Schedule D
  lines 1-16 and 21 are built in `taxora/schedule_d_2026.py` but not wired into
  form1040_from_data for gains: losses and zero are wired 2026-12-22; gains
  refuse at line 22; gain flow tests in tests/test_schedule_d_2026_gains.py),
  2026 Schedule D Tax Worksheet and the 28%/1250 worksheets (need pinned i1040sd and f8949 2026), Form 8889 wiring into form1040_from_data (2026 Schedule 2 totals and the
  partial-year/age 55+/spouse-split cases need the 2026 Form 8889 instructions), Form 8995-A (with the 2026 minimum $400
  deduction and wider phase-in ranges), full Schedule 1 worksheets, 2026
  Tax Worksheet, Form 8889, Form 8995-A (blocked: the 2026 Form 8995-A and
  Instructions for Form 8995-A, `f8995a--2026.pdf` and `i8995a--2026.pdf`, are
  not pinned in `data/irs-2026-pdf-sha256.json`; the 2026 $400 minimum and
  wider phase-in ranges cannot be checked against a pinned source), full Schedule 1 worksheets, 2026
  Schedule 1-A (tips, overtime, car loan interest, senior deduction), Form
  1040 instructions/tax table cross-checks (i1040gi 2026 not out).
- Depreciation: 2026 bonus depreciation rate (OBBBA 100% for property
  acquired after January 19, 2025) and 2026 listed-property/auto limits are
  not added; Form 4562 2026 is still 2025 and Form 4797 2026 is still 2025.
- Business 2026: no 2026 calculation chains, return sets, review PDFs or
  field maps. Forms 1065, 1120-S, 1120-H, their K-1s and some 1120 series
  forms are final 2026, but Form 1120 itself is still 2025. Form 1120-S/1065
  page 2 and Schedule B maps, 1125-A/E maps and all 2026 PDF fills are open.
- Niche federal returns (1041, 990 family, 706/709, 1040-NR, 8804/8805,
  BBA, K-2/K-3, 1118) and all state returns: 2025-only.
- 2026 PDF maps exist only for Form 1040 and Schedules 1, 2, 3 and 8812 (see
  "2026 printing" below). `print_set.py` and the business PDF builders still
  accept 2024/2025 only.
- 2026-specific UI screens are not built; the shared entry screens remain
  2024/2025-only.

## Form 8995-A for 2026 (fail closed)

- `taxora/form8995a.py` computes 2025 rules only. It now takes `tax_year`
  (default 2025) and refuses any other year with a guided message, so 2025
  thresholds ($197,300 / $394,600) are never applied to 2026 or 2024.
- `form1040_from_data.py` still routes 2026 cooperative or above-threshold QBI
  to a refusal ("Form 8995-A for 2026 is not built"); the year is passed through
  to the engine as a second check.
- Unblock: pin `f8995a--2026.pdf` and `i8995a--2026.pdf` (hash-verified) in
  `data/irs-2026-pdf-sha256.json`, then check the 2026 thresholds, the $400
  minimum and phase-in ranges line by line before enabling the 2026 path.

## Verification

- Focused run of 22 modules: 348 tests, 4 errors (all `No module named
  'tkinter'`), 0 failures.
- Full suite: 4,745 tests, 25 errors (all `No module named 'tkinter'`),
  25 skipped, 0 failures. `git diff --check` is clean and the release check
  passed inside the suite.

## 2026 printing (2026-12-22; updated 2026-12-29 in Batch 8)

Batch 8 adds 15 visually checked 2026 maps (1040sb, 1040sc, 1040se, 1040sei, 1040sf, 2441, 461,
4835, 4970, 5329, 8582, 8801, 8829, 8839, 8941). `print_2026.PRINT_FORMS_2026` now has 38 forms
and `CALCULATOR_FORMS` has 27. Older counts below are the 2026-12-22 snapshot.

- `taxora/print_2026.py` is the only 2026 print gate. A 2026 official PDF prints only when (1) it is in the reference folder with the SHA-256 pinned in `data/irs-2026-pdf-sha256.json`, (2) the 2026 field map has the same pin, and (3) the map review is `visually_checked`.
- Visually checked maps: Form 1040 (207 entries, pages 1-2), Schedule 1 (pages 1-2), Schedule 2 (pages 1-2), Schedule 3 (page 1), Schedule 8812 (pages 1-2). Every mapped entry was filled with its own key, rendered and looked at. Reserved lines are unmapped.
- `build_1040_pdf(result, folder, year=2026)` takes the whole `form1040_from_data(tax_year=2026)` result and writes a review copy (cover page: not for filing, 2026 instructions not posted, and the forms still to attach). `taxora/form1040_print_2026.py` translates the data path's 2025 numbering: data 13a (QBI) to 13b, 24 to 24a/24c, 32 to 32a/32c.
- Also printed when the result carries them: Schedule D (column (h) only for the Form 8949 rows), Schedule SE, Form 6251 (refused when it has lines 2c-3 adjustments the result does not carry), Form 8863 (Part III student identification not filled) and Form 8889 (`form8889_results=`). Name and SSN boxes on these are blank.
- Refused: any amount on line 27a, 28, 29 or 30 when Schedule 3-A was not figured (when figured it is draft-based and UNVERIFIED); Schedule 1-A amounts; Schedule 2 amounts other than lines 2 and 4; schedules that do not tie to Form 1040 (for example after an override); a missing or altered PDF; every other 2026 form.
- The official PDFs are not in Git. Put `f1040--2026.pdf`, `f1040s1--2026.pdf`, `f1040s2--2026.pdf`, `f1040s3--2026.pdf` and `f1040s8--2026.pdf` in `references/federal/irs/2026/`.
- Individual UI: `print_2026.status_rows()` gives a read-only row per form. The Tk screens are not wired to it: the Workspace is 2025-only (`SUPPORTED_YEAR`).
- Tests: `tests/test_print_2026.py`, `tests/test_form1040_print_2026.py` (the fill tests skip when the PDFs are absent).
- Open items: KNOWN_ISSUES.md ("2026 print").
