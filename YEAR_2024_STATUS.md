# Tax year 2024 status (updated 2026-12-29)

This page lists what tax year 2024 can and cannot do. "Done" means built from
official 2024 IRS sources, hash-pinned, and covered by tests. Existing 2025 work
is unchanged. No e-filing.

## Done for 2024

### Sources
- `scripts/acquire_2024_references.py` downloaded 198 official 2024 IRS PDFs into
  the gitignored `references/federal/irs/2024/`; hashes are pinned in
  `data/irs-2024-pdf-sha256.json`. 77 files returned HTTP 404 and are listed in
  the manifest `failed` array, not pinned. `tests/test_source_pins_2024.py`.

### Individual (Form 1040)
- `taxora/year_rules.py`: 2024 and 2025 per-year values with citations.
- Generated 2024 tax table (`tax_table_2024.py`, 2,062 rows) and 2024 EIC table
  (`eic_table_2024.py`, 1,337 rows) from the pinned `i1040gi--2024.pdf`;
  `eic_2024.py`; build scripts.
- Regular tax, preferential rates, QBI threshold, AMT (`amt_2024`), standard
  deduction (no 2024 Schedule 1-A; refused), Schedule SE wage base $168,600,
  NIIT threshold: year=2024 paths with 2025 default unchanged.
- Credits/limits: Form 8863, Schedule 8812 limits and reviewed CTC ($2,000 for
  2024), EIC; Section 179 2024 limits, 60% bonus depreciation, listed property
  2024 auto limits, Form 4562 Part VI/Section C and Form 4797 Part III/IV.
- `form1040_from_data(..., tax_year=2024)`: 2024 table/brackets, AMT 2024, QBI
  2024, 8863 2024, 8812 2024, EIC 2024. Refused for 2024 on purpose: 2025-only items.
- 2024 maps and fill for Form 1040 and Schedules 1, 2, 3, A, B, D, SE, 8
  (`data/pdf_field_maps/*-2024.json`), plus 2024 maps for Schedules C, E,
  Forms 8949, 6251, 8960, 8863, 8995, 8995-A, 4562, 4797 and captions.
- 2026-12-22 (work/year-2024b): Schedule A workpaper for 2024 (`individual_schedule_a.calculate` with
  `tax_year` 2024; $10,000/$5,000 SALT limit; 2019-2023 cash carryovers), accepted by
  `form1040_from_data(tax_year=2024)`. A 2024 Form 4684 Section B result
  supplies line 16.
- 2026-12-22: Schedule D for 2024 (`schedule_d(tax_year=2024)`, Form 8949 boxes A-F, 2023 carryover
  worksheet, 28% and section 1250 worksheets, 2024 Schedule D Tax Worksheet) and the capital path in
  `form1040_from_data(tax_year=2024)` with Forms 4797 Parts I/II and 6252. Form 8824 Part III and Form 4684
  Section B take `tax_year=2024` and route the same way; 2024 print maps for 8824 and 4684 were added and
  visually checked 2026-12-29.
- 2026-12-22: Form 8889 for 2024 (`form8889(tax_year=2024)`, $4,150 / $8,300) and HSAs in
  `form1040_from_data(tax_year=2024)`. 2024-12-29: visually checked 2024 Form 8889 map and captions added.
- 2026-12-22: Form 8995-A for 2024 (`form8995a(tax_year=2024)`, $191,950 / $383,900 thresholds) and the
  above-threshold QBI path in `form1040_from_data(tax_year=2024)`.
- 2026-12-22: Form 7206 for 2024 (`taxora/form7206.py`; several businesses, long-term care limits,
  S corporation wages) through `schedule1(year=2024, se_health={"form7206": [...]})`. Marketplace coverage
  with the premium tax credit (Pub. 974) is refused. 2024-12-29: visually checked 2024 Form 7206 map and captions added.
- 2026-12-22: 2024 Schedule EIC child and filer tests (`schedule_eic_2025` with `year=2024`).
- Schedule F (Form 1040) 2024 field map `1040sf-2024.json` (89 widgets, 89
  mapped, 0 refused; built from the pinned `f1040sf--2024.pdf`) with captions
  `data/pdf_captions/1040sf-2024.captions.json`. Rendered and visually checked
  2026-12-29 (`review.status = visually_checked`), so `field_for` serves it for
  print. `form1040_print_2024.py`; `form1040_pdf.build_1040_pdf(..., year=2024)`.
- 2026-12-29: completed 2024 print maps and captions for Forms 8889, 7206, 8824
  and 4684; all mapped pages were rendered and inspected before marking
  `visually_checked`. Added 2024 attachment sequences (Form 4684=26, 8889=52,
  8824=109, 7206=206, Schedule F=14). Added 2024 Schedule F/E screens
  (`taxora/screens_2024.py`, `taxora/schedule_fe_2024.py`, `entry-2024`) and the
  2024 Schedule F/E flow in `form1040_from_data`. Tests:
  `tests/test_year_2024_required_maps.py`, `tests/test_year_2024_screens.py`,
  `tests/test_year_2024_schedule_fe_flow.py`.
- 2026-12-29: 2024 state and niche returns are an explicit status layer, not built:
  `state_2024.py` marks all 51 jurisdictions `blocked_source` with no 2025 fallback;
  `niche_2024.py` reports source coverage and `blocked_source` / no-engine status for
  the 2024 niche family from `data/irs-2024-pdf-sha256.json`. Tests:
  `tests/test_state_2024.py`, `tests/test_niche_2024.py`.

### Business
- Form 1120: `form1120_chain.compute(tax_year=2024)` and
  `form1120_return.build(..., tax_year=2024)` (21% rate, 80% NOL rule, 2024
  Schedule J line 22 shape, 2024 absent lines refused). 2024 field map
  `1120-2024.json` and `form1120_pdf.build_1120_pdf(..., tax_year=2024)`.
  Refused for 2024: 2025-only workpapers (8990, 2220, M-3, 1118, 3800, 8827,
  8611, 4797/Schedule D/4562/charitable sources, 2025-only lines).
- Form 1120-S: page 1 chain `tax_year=2024`; assembled return set
  `form1120s_return.build(..., tax_year=2024)` (leap-year 366-day per-share
  allocation, 2024 Schedule K/L/M-1/M-2/K-1/Schedule B text, line 14 checkbox,
  no question 17); 2024 maps `1120s-2024.json`, `1120ssk-2024.json` and
  `form1120s_pdf.build_1120s_pdf(..., tax_year=2024)`.
- Form 1065: page 1 chain `tax_year=2024`; assembled return set
  `form1065_return.build(..., tax_year=2024)` (page 1 line 32 single overpayment,
  2024 Schedule K/L/M-1/M-2/K-1/Schedule B text); 2024 maps `1065-2024.json`,
  `1065sk1-2024.json` and `form1065_pdf.build_1065_pdf(..., tax_year=2024)`.
  Schedule B pages 2-4 of Form 1065 and page 2 of Form 1120-S are not mapped.
- Form 1125-A / 1125-E: 2024 maps (same PDF bytes as pinned) attached to 1120
  and 1120-S sets.
- Form 1120-H: 2024 calculation package was already present (`taxora/rules.py`).
- Coverage registry: 2024 entries added only for the calculators listed above.
- 2026-12-22: Schedule B and Schedule C calculators (2024 lines 27a/27b are the reverse of 2025),
  Schedule 1 worksheets (IRA, student loan, educator, self-employed health insurance), Schedule 2 and 3
  totals, all from the pinned 2024 forms and i1040gi, and wired into `form1040_from_data(tax_year=2024)`.
  A Schedule C or SE result from another year is refused.

## Not done for 2024 (refused or untouched)

- State and local returns: 2024 state sources are not pinned; `state_2024.py`
  marks every jurisdiction `blocked_source` and never falls back to 2025 rules.
  No 2024 state return is built.
- Federal niche returns: 1041, 990 family, 706/709, 1040-NR, 8804/8805, BBA
  forms, K-2/K-3, Form 1118 and other international forms. `niche_2024.py`
  reports the source status only; there is no 2024 niche engine.
- Form 1040: remaining 2024 forms such as Form 1040-NR and their print maps;
  check boxes and header name fields on many 2024 maps are incomplete.
- Business: Form 1120-S/1065 workpapers refused for 2024 (varying-interest and
  interim-closing partnership allocations, special allocations, section 704(c),
  property distributions, K-2/K-3, Form 8825, Schedule D for 1065, Form 4562,
  self-employment worksheet); 1065 Schedule B pages and 1120-S page 2 maps;
  1065/1120-S review (text) PDFs stay 2025-only.
- Printing: the listed 2024 core maps are complete and visually checked; other
  2024 forms still lack maps, and check boxes/header name fields on many 2024
  maps are incomplete. Rendered caption checks outside this pass are 2025.
- Year-versioned rule packages (checklist 1.2) and historical years before 2024
  stay open.
- UI, Tk screens and release checks were not re-verified for 2024 (no tkinter or
  display here).

## Verification
- Schedule F 2024 map test: `tests/test_year_2024_form1040_pdf.py` (refusal
  without `allow_unreviewed`, served lines with it).
- New 2024 tests: `tests/test_source_pins_2024.py`,
  `test_year_2024_individual.py`, `test_year_2024_credits.py`,
  `test_year_2024_depreciation.py`, `test_year_2024_form1040_pdf.py`,
  `test_year_2024_from_data.py`, `test_year_2024_business.py`,
  `test_year_2024_form1120_pdf.py`, `test_year_2024_pass_through_pdf.py`,
  `test_year_2024_pass_through_return.py`, `test_year_2024_required_maps.py`,
  `test_year_2024_screens.py`, `test_year_2024_schedule_fe_flow.py`,
  `test_state_2024.py`, `test_niche_2024.py`.
- 2024 field maps: 27 files in `data/pdf_field_maps/*-2024.json`; 198 pinned 2024
  source PDFs in `data/irs-2024-pdf-sha256.json`.
- Focused run across these plus the touched 2024/2025 suites: 341 tests OK,
  2 skipped.
- Full-suite result is recorded in `PROGRESS.md`.
