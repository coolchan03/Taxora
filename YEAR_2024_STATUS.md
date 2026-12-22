# Tax year 2024 status (2026-12-19)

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
  Section B take `tax_year=2024` and route the same way; no 2024 print maps for them.
- 2026-12-22: Form 8889 for 2024 (`form8889(tax_year=2024)`, $4,150 / $8,300) and HSAs in
  `form1040_from_data(tax_year=2024)`. No 2024 Form 8889 print map.
- 2026-12-22: Form 8995-A for 2024 (`form8995a(tax_year=2024)`, $191,950 / $383,900 thresholds) and the
  above-threshold QBI path in `form1040_from_data(tax_year=2024)`.
- 2026-12-22: Form 7206 for 2024 (`taxora/form7206.py`; several businesses, long-term care limits,
  S corporation wages) through `schedule1(year=2024, se_health={"form7206": [...]})`. Marketplace coverage
  with the premium tax credit (Pub. 974) is refused; no 2024 Form 7206 print map.
- 2026-12-22: 2024 Schedule EIC child and filer tests (`schedule_eic_2025` with `year=2024`).
- Schedule F (Form 1040) 2024 field map `1040sf-2024.json` (89 widgets, 89
  mapped, 0 refused; line keys identical to the 2025 map; built from the pinned
  `f1040sf--2024.pdf`, sha256 4ba210ab...) with captions
  `data/pdf_captions/1040sf-2024.captions.json`. Review status is
  `geometry_only`, so `field_for` refuses it for print until a person renders
  and visually checks it. Line captions are generic ("Line 1a") because no
  printed label text was matched.
  `form1040_print_2024.py`; `form1040_pdf.build_1040_pdf(..., year=2024)`.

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

- State and local returns: all 2024 state work is open (state modules are 2025).
- Federal niche returns: 1041, 990 family, 706/709, 1040-NR, 8804/8805, BBA
  forms, K-2/K-3, Form 1118 and other international forms.
- Form 1040: 2024 Schedule F workpaper
  (calculation refused; only the print map exists, see above), 2024 PDF maps
  for the remaining forms (e.g. 8889, Form 1040-NR).
  - Next step to make the Schedule F map printable: render the 2024 PDF pages
    with the widget labels filled, inspect them, then set
    `review.status` to `visually_checked` in `1040sf-2024.json` and update the
    2024 map test list.
- Business: Form 1120-S/1065 workpapers refused for 2024 (varying-interest and
  interim-closing partnership allocations, special allocations, section 704(c),
  property distributions, K-2/K-3, Form 8825, Schedule D for 1065, Form 4562,
  self-employment worksheet); 1065 Schedule B pages and 1120-S page 2 maps;
  1065/1120-S review (text) PDFs stay 2025-only.
- Printing: some 2024 forms have no field map yet; check boxes and header name
  fields on many 2024 maps are incomplete; rendered caption checks are 2025.
- Year-versioned rule packages (checklist 1.2) and historical years before 2024
  stay open.
- UI, Tk screens and release checks were not re-verified for 2024 (no tkinter or
  display here).

## Verification
- Schedule F 2024 map test: `tests/test_year_2024_form1040_pdf.py` (refusal
  without `allow_unreviewed`, served lines with it).
- New 2024 tests: `tests/test_source_pins_2024.py`,
  `tests/test_year_2024_individual.py`, `test_year_2024_credits.py`,
  `test_year_2024_depreciation.py`, `test_year_2024_form1040_pdf.py`,
  `test_year_2024_from_data.py`, `test_year_2024_business.py`,
  `test_year_2024_form1120_pdf.py`, `test_year_2024_pass_through_pdf.py`,
  `test_year_2024_pass_through_return.py`.
- 2024 field maps: 27 files in `data/pdf_field_maps/*-2024.json`; 198 pinned 2024
  source PDFs in `data/irs-2024-pdf-sha256.json`.
- Focused run across these plus the touched 2024/2025 suites: 341 tests OK,
  2 skipped.
- Full-suite result is recorded in `PROGRESS.md`.
