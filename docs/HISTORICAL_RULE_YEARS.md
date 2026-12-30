# Historical rule years 2010-2024 — audit

Status: audit complete, 2026-12-30. Machine check: `python scripts/check_historical_rule_years.py --check`
(tests: `tests/test_historical_rule_years.py`).

No year in this range is a filing-ready return. Official sources are pinned only from
`irs.gov` in `data/irs-*-pdf-sha256.json`; the PDFs themselves are gitignored and not
committed. The check reports each year as **verified** only when the required official
pins, year-specific rule data and a working engine all agree; no year meets the
full-return bar, so the honest status is **partial** for every year 2010-2024.

**Update 2026-12-30:** the core engine and year rule data in `taxora/prior_years/pre2018/`
(Form 1040 through refund/owed, standard deduction, personal exemption and 2013-2017 phaseout,
generated tax tables, QDCGT thresholds, Schedules B/C/SE) are now wired into
`taxora/prior_years/screens.py`, the 2010-2017 review-copy printer (`prior_year_pdf`), the web
year list and `scripts/check_historical_rule_years.py`. The audit now reports 2010-2017 as
**partial** with rule data and engine present; `tests/test_historical_rule_years.py` expects
15 partial, 0 missing. The values have had no second person review.

## Summary

| Year | Status | Official pins | Rule data and engine | Coverage and gaps |
|---|---|---|---|---|
| 2010 | partial | 7 IRS PDFs in the same manifest | `prior_years/pre2018/y2010.py`, `table_2010.py`, `pre2018/engine.py`; `tests/test_prior_years_pre2018.py` | Form 1040 core, Schedules B/C/SE, standard deduction, exemptions, tax table and QDCGT/tax computation; 4 visually checked maps per year and review-copy printing (`printing_2010_2017.py`); year data and engine wired into screens/run, `prior_year_pdf` and the historical audit. `i1040sb` 2010-2016 was not published (404). Built: Schedule D (ordinary gain/loss; 28%/1250 worksheets refused), Form 8615 (ordinary routes), main credits/EIC (engine-only; no credit screens). Still missing: Schedule D/8615 print maps, credit screens, AMT, other schedules, business/niche/state returns; Schedule 1 did not exist for these years. No second review; not filing-ready. |
| 2011 | partial | 7 IRS PDFs in the same manifest | `prior_years/pre2018/y2011.py`, `table_2011.py`, `pre2018/engine.py`; `tests/test_prior_years_pre2018.py` | Form 1040 core, Schedules B/C/SE, standard deduction, exemptions, tax table and QDCGT/tax computation; 4 visually checked maps per year and review-copy printing (`printing_2010_2017.py`); year data and engine wired into screens/run, `prior_year_pdf` and the historical audit. Built: Schedule D (ordinary gain/loss; 28%/1250 worksheets refused), Form 8615 (ordinary routes), main credits/EIC (engine-only; no credit screens). Still missing: Schedule D/8615 print maps, credit screens, AMT, other schedules, business/niche/state returns; Schedule 1 did not exist for these years. No second review; not filing-ready. |
| 2012 | partial | 7 IRS PDFs in the same manifest | `prior_years/pre2018/y2012.py`, `table_2012.py`, `pre2018/engine.py`; `tests/test_prior_years_pre2018.py` | Form 1040 core, Schedules B/C/SE, standard deduction, exemptions, tax table and QDCGT/tax computation; 4 visually checked maps per year and review-copy printing (`printing_2010_2017.py`); year data and engine wired into screens/run, `prior_year_pdf` and the historical audit. Built: Schedule D (ordinary gain/loss; 28%/1250 worksheets refused), Form 8615 (ordinary routes), main credits/EIC (engine-only; no credit screens). Still missing: Schedule D/8615 print maps, credit screens, AMT, other schedules, business/niche/state returns; Schedule 1 did not exist for these years. No second review; not filing-ready. |
| 2013 | partial | 7 IRS PDFs in the same manifest | `prior_years/pre2018/y2013.py`, `table_2013.py`, `pre2018/engine.py`; `tests/test_prior_years_pre2018.py` | Form 1040 core, Schedules B/C/SE, standard deduction, exemptions, tax table and QDCGT/tax computation; 4 visually checked maps per year and review-copy printing (`printing_2010_2017.py`); year data and engine wired into screens/run, `prior_year_pdf` and the historical audit. The 2013 Form 1040 PDF begins with a one-page IRS notice, so its map uses pages 2-3. Built: Schedule D (ordinary gain/loss; 28%/1250 worksheets refused), Form 8615 (ordinary routes), main credits/EIC (engine-only; no credit screens). Still missing: Schedule D/8615 print maps, credit screens, AMT, other schedules, business/niche/state returns; Schedule 1 did not exist for these years. No second review; not filing-ready. |
| 2014 | partial | 7 IRS PDFs in the same manifest | `prior_years/pre2018/y2014.py`, `table_2014.py`, `pre2018/engine.py`; `tests/test_prior_years_pre2018.py` | Form 1040 core, Schedules B/C/SE, standard deduction, exemptions, tax table and QDCGT/tax computation; 4 visually checked maps per year and review-copy printing (`printing_2010_2017.py`); year data and engine wired into screens/run, `prior_year_pdf` and the historical audit. Built: Schedule D (ordinary gain/loss; 28%/1250 worksheets refused), Form 8615 (ordinary routes), main credits/EIC (engine-only; no credit screens). Still missing: Schedule D/8615 print maps, credit screens, AMT, other schedules, business/niche/state returns; Schedule 1 did not exist for these years. No second review; not filing-ready. |
| 2015 | partial | 7 IRS PDFs in the same manifest | `prior_years/pre2018/y2015.py`, `table_2015.py`, `pre2018/engine.py`; `tests/test_prior_years_pre2018.py` | Form 1040 core, Schedules B/C/SE, standard deduction, exemptions, tax table and QDCGT/tax computation; 4 visually checked maps per year and review-copy printing (`printing_2010_2017.py`); year data and engine wired into screens/run, `prior_year_pdf` and the historical audit. Built: Schedule D (ordinary gain/loss; 28%/1250 worksheets refused), Form 8615 (ordinary routes), main credits/EIC (engine-only; no credit screens). Still missing: Schedule D/8615 print maps, credit screens, AMT, other schedules, business/niche/state returns; Schedule 1 did not exist for these years. No second review; not filing-ready. |
| 2016 | partial | 7 IRS PDFs in the same manifest | `prior_years/pre2018/y2016.py`, `table_2016.py`, `pre2018/engine.py`; `tests/test_prior_years_pre2018.py` | Form 1040 core, Schedules B/C/SE, standard deduction, exemptions, tax table and QDCGT/tax computation; 4 visually checked maps per year and review-copy printing (`printing_2010_2017.py`); year data and engine wired into screens/run, `prior_year_pdf` and the historical audit. Built: Schedule D (ordinary gain/loss; 28%/1250 worksheets refused), Form 8615 (ordinary routes), main credits/EIC (engine-only; no credit screens). Still missing: Schedule D/8615 print maps, credit screens, AMT, other schedules, business/niche/state returns; Schedule 1 did not exist for these years. No second review; not filing-ready. |
| 2017 | partial | 8 IRS PDFs in `data/irs-2010-2017-pdf-sha256.json` | `prior_years/pre2018/y2017.py`, `table_2017.py`, `pre2018/engine.py`; `tests/test_prior_years_pre2018.py` | Form 1040 core, Schedules B/C/SE, standard deduction, exemptions, tax table and QDCGT/tax computation; 4 visually checked maps per year and review-copy printing (`printing_2010_2017.py`); year data and engine wired into screens/run, `prior_year_pdf` and the historical audit. 2017 also pins `i1040sb--2017.pdf`. Built: Schedule D (ordinary gain/loss; 28%/1250 worksheets refused), Form 8615 (ordinary routes), main credits/EIC (engine-only; no credit screens). Still missing: Schedule D/8615 print maps, credit screens, AMT, other schedules, business/niche/state returns; Schedule 1 did not exist for these years. No second review; not filing-ready. |
| 2018 | partial | 14 IRS PDFs in `data/irs-2018-2023-pdf-sha256.json` | `taxora/prior_years/y2018.py`, `table_2018.py`, `engine.py`, `printing_2018_2020.py`; hand-checked tests | Form 1040 core and Schedules 1-5, B, C, SE, standard deduction, tax table, QDCGT and tax computation; pinned visually checked core maps and review-copy printing (Form 1040, Schedules 1-5, B, C, SE); 2018 Schedule D Tax Worksheet path (its unique lines 18a-18c and line 45 ending) wired to Form 1040 with `i1040sd--2018.pdf` pinned. Headless screens have facts for Schedule D worksheet lines. Still missing: EIC and credits (8812/8863/2441 etc.), Forms 8615/6251/8995 and prior-year Schedule 1 worksheets, business/niche/state returns; 8960 is callable separately but not wired into the prior-year engine. Transcribed once; no second review. |
| 2019 | partial | 12 IRS PDFs in the same manifest | `y2019.py`, `table_2019.py`, `engine.py`, `printing_2018_2020.py`; tests | Form 1040 core and Schedules 1-3, B, C, SE, deduction and tax; pinned visually checked core maps and review-copy printing; Schedule D Tax Worksheet wired with `i1040sd--2019.pdf` pinned. Same missing areas as 2018, except 2018's unique Schedule D layout does not apply. |
| 2020 | partial | 12 IRS PDFs in the same manifest | `y2020.py`, `table_2020.py`, `engine.py`, `printing_2018_2020.py`; tests | Same core and core printing as 2019; Schedule D Tax Worksheet wired with `i1040sd--2020.pdf` pinned. 2020 unemployment compensation exclusion worksheet (lines 1-11) built from the already-pinned revised `i1040gi--2020.pdf` (April 13, 2021; SHA-256 `985cb0c1a16ae7fd19cb5e0b40a9730a4fe939f68428e92139ce19d3844b7538` pages 6, 87-88) and ARPA section 9042 / IRC section 85(c): $10,200 per spouse, $150,000 MAGI threshold (strictly less), MAGI excludes Schedule 1 line 7. Joint returns over $10,200 need the spouse split supplied. |
| 2021 | partial | 12 IRS PDFs in the same manifest | `y2021.py`, `table_2021.py`, `engine.py`, `printing_2021_2023.py`; tests | Same core and core printing as 2019; non-itemizer charitable limit is encoded for 2020/2021; Schedule D Tax Worksheet wired with `i1040sd--2021.pdf` pinned. Same missing areas as 2018 (no 2018-specific Schedule D layout). |
| 2022 | partial | 12 IRS PDFs in the same manifest, including `i1040sd--2022.pdf` | `y2022.py`, `table_2022.py`, `engine.py`, `printing_2021_2023.py`; tests | Same core and core printing as 2019. Schedule D instructions are pinned for the Schedule J 2025 base-year tax worksheet thresholds, but the prior-years return engine refuses Schedule D lines 18/19 positive and has no full Schedule D, credits, EIC or screens. |
| 2023 | partial | 12 IRS PDFs in the same manifest, including `i1040sd--2023.pdf` | `y2023.py`, `table_2023.py`, `engine.py`, `printing_2021_2023.py`; tests | Same as 2022. |
| 2024 | partial | 246 IRS PDFs/Rev. Proc. in `data/irs-2024-pdf-sha256.json` | `taxora/year_rules.py`, `tax_table_2024.py`, `eic_table_2024.py`, individual and business engines; hand-checked tests | Built individual path: Form 1040 from data (Schedules 1-3, A, B, C, D, E Part I, F, SE), 1040 chain/print/PDF, EIC, CTC/ACTC, education credit, Form 6251, Form 8960, Forms 8995/8995-A, Forms 8889 and 7206, capital path and 2024 Schedule D Tax Worksheet; 1120, 1120-S, 1065 and 1120-H paths; gift tax Forms 709 and 709-NA for 2024 using pinned 2024 forms/instructions; visually checked maps for 8889, 7206, 8824, 4684 and Schedule F; Schedule F/E screens and flow. 2024 state sources: Pennsylvania PA-40/Schedule SP pinned and a partial workpaper built; the other 50 states and DC stay `blocked_source` (see `docs/STATE_2024_SOURCES.md`). Still missing: 1040-NR, 1041, 990 and 706 engines for 2024; the remaining 2024 state returns/screens/printing; other 2024 niche engines; no 2024 Schedule 1-A (not issued). |

## Pinned source evidence

- **2018-2023:** `data/irs-2018-2023-pdf-sha256.json` pins the official core set for
  each year: Form 1040; Schedules 1-3 (Schedules 4 and 5 also for 2018); Schedules B,
  C and SE; and their instructions, from `https://www.irs.gov/pub/irs-prior/`.
  Added 2026-12-29 for prior-year Schedule D Tax Worksheet support: `i1040sd--2018.pdf`
  (SHA-256 `81a6c60af453218d751e17978ed937b3480eb582a4e5eaaef6e3e3dca4c0463c`),
  `i1040sd--2019.pdf` (SHA-256 `9813ea5989f86431d8337214de3495e24542e7b42af5807479d03618611db99c`),
  `i1040sd--2020.pdf` and `i1040sd--2021.pdf` (hashes in the manifest).
  Added for the 2025 Schedule J work: `i1040sd--2022.pdf` (SHA-256
  `b2a22372524dd9b16721a2e1c92416235393c1972b321d89691b968da1d825c5`) and
  `i1040sd--2023.pdf` (SHA-256
  `c7f1e7207e2a2c04fcc15f1555ab156c4c7dbda60d1332b87ceecae8e7cd68b`).
  The 2018-2023 rule values are in `taxora/prior_years/yYYYY.py` and
  `taxora/prior_years/table_YYYY.py`; the engine is
  `taxora/prior_years/engine.py`.
- **2024:** `data/irs-2024-pdf-sha256.json` pins the 2024 forms and instructions,
  including `i1040gi--2024.pdf`, `f1040sd--2024.pdf`, `i1040sd--2024.pdf`,
  `i6251--2024.pdf`, `i8960--2024.pdf`, `i8995--2024.pdf`, `i8995a--2024.pdf`,
  `i8889--2024.pdf`, `i7206--2024.pdf` and Rev. Proc. 2023-34 (`rp-23-34.pdf`,
  `https://www.irs.gov/pub/irs-drop/rp-23-34.pdf`, SHA-256
  `544ba41c7ba64f77da521e0d174a7b7394dc72b5c7c73d10adb19952d5aaae57`).
  The 2024 rule table and pinned-PDF hashes are in `taxora/year_rules.py`
  (`SOURCES[2024]`, `RULES[2024]`).
- **2010-2017:** `data/irs-2010-2017-pdf-sha256.json` pins 113 official IRS PDFs
  downloaded from `https://www.irs.gov/pub/irs-prior/` and checked against each year's
  first-page header. The 57 core PDFs cover Form 1040, Schedules B, C and SE and their
  instructions for every year, plus `i1040sb--2017.pdf` (not published for 2010-2016).
  Added 2026-12-30: 56 official PDFs for the main credits (Forms 8863 and instructions
  2010-2017; Forms 8812 2010-2011; Schedule 8 / Form 1040 instructions 2012-2017),
  Schedule D (form and instructions 2010-2017) and Form 8615 (form and instructions
  2010-2017). All 32 core maps (4 per year) are marked `visually_checked`; the printer
  is `taxora/prior_years/printing_2010_2017.py`. Each year has
  `taxora/prior_years/pre2018/yYYYY.py`, a generated tax table and the shared
  `pre2018/engine.py` with Schedule D, Form 8615 and credits/EIC; these are wired into
  the prior-year screens and printing (credits are engine-only).

## Check behaviour

`scripts/check_historical_rule_years.py` verifies that every required pin exists in the
manifest with an `https://www.irs.gov/` URL and a 64-hex SHA-256, that the year's rule
table hashes match, and that a representative engine call runs. `--check` exits nonzero
if a year is labelled `verified` without all three, if a 2010-2017 year is marked
verified, if a `partial` year lacks pins/rules/engine, or if any year is marked
filing-ready. The current output is:

```
Summary: 0 verified, 15 partial, 0 missing, 0 blocked.
No year is filing-ready. 2010-2024 are partial; 2010-2017 cover the core Form 1040 / Schedules B, C, SE and D, Form 8615 (ordinary routes) and the main credits/EIC.
CHECK OK: official pins, rule data, engines and status labels are consistent.
```

## What remains

- **2010-2017:** core official forms and instructions are pinned; review-copy printing, the
  engine/year data package, screens/run, `prior_year_pdf` and this audit are wired. Built:
  Schedule D (ordinary gain/loss; 28%/1250 worksheets refused), Form 8615 (ordinary tax
  routes; QDCGT/Schedule D/Schedule J/2555 refused), and the main credits/EIC (engine-only;
  no credit screens). Still open: Schedule D/8615 print maps, credit screens, AMT, the other
  schedules, business/niche/state returns and a second review of the transcribed values.
  Schedule 1 did not exist for 2010-2017. `i1040sb` 2010-2016 is not published. No year is
  filing-ready.
- **2018-2023:** core Form 1040/Schedules 1-3/B/C/SE official-form review printing is now
  built (2018 also Schedules 4 and 5); headless entry screens exist for the core and
  collect the 2018-2021 Schedule D Tax Worksheet lines and the 2020 joint unemployment
  split; the Schedule D Tax Worksheet path is wired for 2018-2021 (2022-2023 still
  refuse Schedule D lines 18/19 positive). The 2020 unemployment exclusion is built from
  official sources. The NIIT (Form 8960) is built for 2018-2023 as a standalone module
  with a new pin manifest but is not wired into the prior-year engine. Add: EIC and
  credits, Forms 8615, 6251, 8995, Schedule 1 worksheets, 2022-2023 Schedule D Tax
  Worksheet wiring, NIIT wiring, second review of the transcribed values, business,
  niche and state returns; and prior-year screens have no desktop UI yet.
- **2024:** print maps for 8889, 7206, 8824, 4684 and Schedule F and Schedule F/E
  screens/flow are built; gift tax Forms 709 and 709-NA are built for 2024; Pennsylvania
  has a 2024 state workpaper from pinned 2024 sources (`docs/STATE_2024_SOURCES.md`).
  Add remaining return types (1040-NR, 1041, 990, 706), the other 50 states and DC 2024
  sources/returns, PA screens/printing/second review and other 2024 niche engines;
  complete UI checks.
