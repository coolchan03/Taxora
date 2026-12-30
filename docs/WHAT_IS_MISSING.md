# What is missing, and why (updated 2026-12-30)

Started 2026-12-22; updated 2026-12-30 after the Schedule P and audit pass. "Why" is one of: **not built**, **blocked source**, **not published**, **needs you**, **not verified**.
**The current to-do list is `docs/WHAT_IS_LEFT.md`.** Older dated details remain below; the summary blocks marked 2026-12-30 supersede stale rows.

Detail and IDs live in `KNOWN_ISSUES.md`; this is the map.

## 1. Federal 2025 (the supported scope)

| Missing | Why | What would close it |
|---|---|---|
| A screen-by-screen check of the app on Windows | needs you: no Windows desktop in the build environment | `docs/WINDOWS_TEST_CHECKLIST.md` |
| Professional review of judgment calls | needs you | a preparer works through `KNOWN_ISSUES.md` |
| Forms 8867, 5472, 8858, 8938 | not verified: built from 2026 revision copies at the owner's direction | IRS 2025 revisions |
| Code signing (Windows warns on the exe) | needs you: certificate | a signing certificate or service |
| Captions typed from the printed form (`data/pdf_captions/*.overrides.json`, 6,250 captions including the 277 Form 4562 fields named by the audit) | built, not checked by a second person; sign-off sheet at `docs/CAPTION_REVIEW.md` | a read-through against the forms |
| Spreadsheet entry limits: rental/K-1 passive losses use `form8582_allocation` only when filing status, modified AGI, participation and prior unallowed losses are present (otherwise the allowed amount is typed); the 2025 fixed-asset ledger covers GDS/ADS, mid-month property, listed-property limits, section 179 Part I, section 179 recapture (including disposed property through Form 4797 Part III), listed-property disposals (pinned Pub 463 (2025), Pub 946 and 2025 Form 4562/4797 instructions; narrow refusals remain) and partial-use disposals, plus a PA 2025 state workpaper only (other state schedules not built); estate/trust K-1 (1041) losses now use the Form 8582 path or manual allowed entry; unsupported state/local withholding destinations stay manual and are listed in `state_wages["unsupported"]`; W-2 boxes 12 and 15-20, excess Social Security and prior depreciation are wired; stock sales wait until every row is marked reviewed | partly built | pinned state depreciation rules |
| Entry captions taken from the IRS PDF descriptions can carry an earlier year's wording | not verified: only cited line numbers and dollar amounts are checked against the page | a person reads the screens against the forms |
| Form 6765 Section G: amended, controlled-group and ASC 730 entries, attachment sheet past 15 rows (the entry screen and printing of rows 1-15 are built; December 2025 instructions) | not built | build, plus your confirmation of the instructions revision |
| Form 1040 amounts copied to supporting forms | not built: Form 1040-SR, Schedule EIC and Form 1040-V Calculate use their own screen entries and reviewed answers rather than copying Form 1040 lines | a reviewed cross-screen copy path |
| Schedules H, J and R (Form 1040), Form 1040-ES worksheet, Forms 1045 and 1139 | built: calculations, Calculate adapters and (for 1045/1139) letter/attachment workpapers; Schedule J has the 2022-2025 Schedule D Tax Worksheet path; no filing-readiness claim | second-person review and whole-return wiring where needed |
| Print maps for Forms 1065-X, 1045, 1139, 4136, 8810, 1118 | built for 1045/1139 and the niche pass maps; remaining positional-only maps are listed in section 2 and `docs/NICHE_FORMS_INVENTORY.md` | a look at each remaining positional page, then semantic keys where needed |

## 2. Niche 2025 forms

**Update 2026-12-30 (second pass):** Form 8813 tax year 2026 is built from pinned `f8813--2026.pdf` and `i8804--2026.pdf` (8-field map, `taxora/form8813.py` direct helper; tax year 2025 stays blocked). Form 8980 has a reviewed workpaper engine (`taxora/form8980.py`, pinned Pub. 5346 and `f8980.pdf`) and a labeled review copy, but no official print (XFA-only). Forms 8985/8986 have official XFA data fill (`taxora/xfa_fill.py`) that needs Adobe Reader to display or print; no flattened official print. Schedule R-1's 40% reading is resolved from pinned `f706sr--2025.pdf` Part III line 9 (line 8 x 40%; `i706` page 52 wording is a drafting typo); second-person review is still open. A PA 2025 fixed-asset workpaper is built (`taxora/state_fixed_assets.py`); other states remain not built. Android release workflows fail closed without owner secrets; the owner key is still absent. 2010-2017 now include Schedule D (ordinary gain/loss), Form 8615 (ordinary routes) and main credits/EIC (113 pinned PDFs; credits engine-only; Schedule D/8615 screens wired; Schedule 1 did not exist for these years); Schedule D/8615 print maps, credit screens, AMT, other schedules and business/niche/state returns remain open. See `KNOWN_ISSUES.md` and `docs/WHAT_IS_LEFT.md` section 2 for the full current list.

**Update 2026-12-30 (earlier pass):** Form 706 Schedule P is built from the pinned official `f706scp--2025.pdf` (Rev. August 2025, SHA-256 `0d821a02...`): checked 26-field map, 26 captions, `taxora/form706_schedule_p.py` engine, `706sp` Calculate adapter, attachment printing and tests. Schedule M-3 (Form 1120-L) is served (`f1120ls3.pdf`, Rev. December 2021), pinned as `f1120ls3--2021.pdf` with a 383-field visually checked map, `taxora/form1120l_m3.py` engine/Calculate adapter and Form 1120-L attachment printing; `verify_irs_manifest.py` verifies 334 PDFs. 2010-2017 are wired into prior-year screens, `prior_year_pdf` and the historical audit (0 verified, 15 partial, 0 missing). 1120-F M-3 pages 2-4 write back through printed line/column keys; Schedule R (Form 990) has a fillable official PDF map and printer (585 fields); 1065 K-2/K-3 official printing covers Parts V-XIII (K-2 pages 10-19, K-3 pages 11-21). Still not built: 1120-PC M-3 map/engine; 8980/8985/8986 flat official prints (XFA-only; 8980 has a workpaper and review copy, 8985/8986 have XFA data fill plus review copies); 8813 tax year 2025 (blocked; tax year 2026 helper is built). See `KNOWN_ISSUES.md` and `docs/WHAT_IS_LEFT.md` section 2 for the full current list.

Most now calculate from typed, reviewed entries. They are **not** filing-ready returns.

- **Current coverage (2026-12-30):** 190 mapped entry screens; 140 have a Calculate entry (`taxora/form_calcs.py`), leaving 50 print-only. 706spc (Schedule PC, Form 706) validates a claim record and computes no tax. 4136/8805/8082/8282/8892/706spc maps remain positional-only.
- **No official-form print:** 8980, 8985 and 8986 are XFA-only. 8980 uses the pinned `f8980.pdf` (Rev. December 2024, 0 AcroForm fields) and now has a reviewed workpaper (`taxora/form8980.py`) and labeled review copy (`taxora/review_copy_pdf.py`); 8985/8986 have official XFA data fill (`taxora/xfa_fill.py`, Adobe Reader required) and labeled review copies. No flattened official-form print exists for these three. 1065 K-2/K-3 Parts V-XIII have official-page printing (`taxora/k2k3_pages_print.py`). Schedule P (706) and Schedule R (990) have official-field printers.
- **Blocked source:** 8813 tax year 2025 (only a December 2026 revision found; tax year 2026 is built from pinned `f8813--2026.pdf` as a direct helper). Forms 8805 uses the pinned Rev. November 2019 form in force for 2025; 8288 uses Rev. January 2023.
- **Remaining limits:** 1120-PC M-3 has no map/engine; K-2/K-3 section 951/951A/960, Form 8991/8993 and PFIC figures behind the new parts stay reviewed inputs; 706 Schedule PC computes no tax; 8985/8986/8980 flattened official printing stays open; the PA 2025 fixed-asset workpaper is not a PA return and other states' schedules stay not built; no niche form is filing-ready.
- Inventory: `docs/NICHE_FORMS_INVENTORY.md` (2026-12-30 update supersedes older rows).

## 3. Tax year 2026

| Missing | Why |
|---|---|
| Final Form 8949, Schedule D instructions, Forms 8995 and 8995-A, Schedule A, 1120, 4562, 4797, Form 1040 and most other instructions | not published (irs.gov served 2025 revisions or drafts) |
| Schedule 3-A | built from an IRS early-release draft, labeled unverified |
| Form 8824 expense and recapture ordering | not verified: 2025 instructions, labeled unverified |
| New calculators (8606, 5695, 8880, 6252, 4684, 8824 and others) flowing into the return | done 2026-12-29 for the built calculators through `calculator_flow_2026.py` and `form1040_from_data(tax_year=2026)` (Forms 8941 trace only; Forms 4952/8582/8829 tie to Schedule A/E/C; 8949 rows still refuse) |
| Entry screens and print maps for the 2026 Forms 2441, 461, 4835, 4970, 5329, 8582, 8801, 8829, 8839, 8941 and Schedules B, C, E, F | done 2026-12-29: screens added and 15 maps visually checked; `1040se` column A only; `1040s1a` and other non-calculator maps still missing |
| Schedule 2 and Schedule 3 entries on a 2026 return | done 2026-12-29 for the built calculator/leaf lines; unsupported lines still refuse (see `YEAR_2026_STATUS.md` Batch 8) |
| Forms 8993, 8962, 3468, 3800 for 2026 | 8962, 3468, 3800: PROVISIONAL 2026 paths built 2026-12-29 (2025 instructions/figures marked change-later); 8993 refused (changed two-page face, `i8993--2026` not pinned) |
| Schedule 8812, Form 8863 and Form 8995 rules for 2026 | not verified against 2026 instructions: irs.gov still serves the 2025 text (they had been pinned as 2026 by mistake; corrected 2026-12-23) |
| Business returns beyond page 1 of 1065, 1120-S, 1120-H; Form 1120 | 1065/1120-S Schedule B/K/L/M-1/M-2/K-1 and summaries plus 1120-H return helper built 2026-12-29 (`business_2026_pages.py`, reviewed entries, instructions not reviewed); 2026 business PDF/return sets not built; Form 1120 not published |
| Niche and state returns | not built; 2026 state status explicitly `blocked_source` for all 51 jurisdictions (no pinned 2026 state source) |
| Qualified production property allowance (Form 8829), Form 8801 Part III, Form 461 for estates, trusts and 1040-NR | not built |
| Saving 2026 screen entries; 2026 screens inside the main window | not built |
| Partial-year, age 55+ and spouse-split Form 8889 | blocked source (2026 instructions) |

2026 output is a review copy, not for filing.

## 4. Tax year 2024

Built: Schedules 1, 2, 3, A, B, C, D, E Part I, F, SE; Forms 8889, 8995-A, 7206, EIC child and filer tests, capital path; 2024 Schedule F/E screens and return flow; visually checked 2024 print maps and captions for 8889, 7206, 8824, 4684 and Schedule F; Forms 709 and 709-NA 2024 engines from pinned 2024 sources; Pennsylvania 2024 PA-40/Schedule SP workpaper from three pinned official 2024 PA sources (`docs/STATE_2024_SOURCES.md`).

- Form 7206 with marketplace premium tax credit (needs Pub. 974): refused.
- Still not built: remaining 2024 return types (1040-NR, 1041, 990, 706), other 2024 niche engines (`niche_2024.py` reports only the 709 family as built), and 2024 state returns for the other 50 states and DC (all `blocked_source` in `state_2024.py`; no 2025 fallback). Pennsylvania has no 2024 entry screen, printing, remaining schedules/credits or second review.
- New calculators have no coverage-registry rows; UI visual checks of the 2024 Schedule F/E screens and remaining 2024 maps (for example Form 1040-NR) are open.
- Not checked: whether every 2024 print summary accepts all calculation line ids (for example 7a, 11a, 27a).

## 5. Tax years 2018-2023

Built: Form 1040 line chain, Schedules 1-3 (1-5 for 2018), B, C, SE, standard deduction, tax table and worksheets (`taxora/prior_years/`); pinned and visually checked core print maps and review-copy printing for 2018-2020 and 2021-2023 (Form 1040, Schedules 1-3, B, C, SE; 2018 also Schedules 4 and 5); headless entry screens for the core; 2018-2021 Schedule D Tax Worksheet wiring and screen facts (official `i1040sd` 2018-2021 pins added); 2020 unemployment exclusion worksheet and joint spouse-split screen field; standalone Form 8960 NIIT calculator for 2018-2023 (`data/irs-2018-2023-niit-pdf-sha256.json`, not wired into the prior-year engine).

**2010-2017 (updated 2026-12-30 second pass):** 113 official IRS PDFs pinned in `data/irs-2010-2017-pdf-sha256.json`; 32 visually checked core maps for Form 1040, Schedules B, C and SE each year and a review-copy printer (`taxora/prior_years/printing_2010_2017.py`); engine and year data (`taxora/prior_years/pre2018/`) covering Form 1040 arithmetic, standard deduction, personal exemption/2013-2017 phaseout, generated tax tables, QDCGT thresholds, Schedules B/C/SE, Schedule D (ordinary gain/loss; 28% and section 1250 worksheets refused), Form 8615 (ordinary tax routes; QDCGT/Schedule D/Schedule J/2555 refused), and the main credits/EIC (EIC, child tax credit, additional child tax credit, education credits; engine-only). Wired into `prior_years/screens.py` (including Schedule D and Form 8615 screens), `prior_year_pdf`, the web year list and the historical audit (15 partial, 0 missing). Schedule 1 did not exist for 2010-2017. Still not built: Schedule D/8615 print maps, credit screens, AMT, the other schedules and business/niche/state returns; no year is filing-ready. `i1040sb` 2010-2016 was not published on irs.gov.

Not built: a desktop UI for the prior-year screens, 2022-2023 Schedule D Tax Worksheet wiring, prior-year NIIT wiring, EIC and credits, Forms 8615, 6251 and 8995, Schedule 1 worksheets, 2020 self-employment tax deferral, and every business, niche and state return.
Transcribed values, including the 2020 unemployment exclusion rules, have had no second review.

### Tax years 2018-2026 at a glance (individual return, 2026-12-23)

"Entered" means you type a reviewed amount. No year here is a filing copy except the 2025 scope in section 1.

| Year | Form 1040 and tax | Schedules that calculate | Credits that calculate | Screens | Official-form printing |
|---|---|---|---|---|---|
| 2026 | yes; Form 1040 instructions not published | 1, B, C, D, E Part I, F, SE; 3-A from a draft; 2/3 calculator leaves flow (2026-12-29); unsupported lines refuse | 8812, EIC, 8863 in the return; 8962/3800 route in; 3468/3800/8962 provisional; 2441, 8839, 8880, 8941, 8801 and others flow or calculate on their own | 37 screens, not saved | review copy of 1040, 1-3, D, SE, 8812 and 38 mapped forms total |
| 2024 | yes | 1, 2, 3, A, B, C, D, E Part I, F, SE | 8812, EIC, 8863; others entered | Schedule F/E screens | review copy of 1040, Schedules 1-3/B/C/SE/F, 8889, 7206, 8824, 4684 and previously mapped forms |
| 2023 | yes | 1-3, B, C, SE | none: entered | headless core screens | core Form 1040/Schedules 1-3/B/C/SE review copy |
| 2022 | yes | 1-3, B, C, SE | none: entered | headless core screens | core Form 1040/Schedules 1-3/B/C/SE review copy |
| 2021 | yes; Schedule D lines 18/19 via Schedule D Tax Worksheet | 1-3, B, C, SE | none: entered | headless core screens | core Form 1040/Schedules 1-3/B/C/SE review copy |
| 2020 | yes; unemployment exclusion built | 1-3, B, C, SE | none: entered | headless core screens | core Form 1040/Schedules 1-3/B/C/SE review copy |
| 2019 | yes | 1-3, B, C, SE | none: entered | none | core Form 1040/Schedules 1-3/B/C/SE review copy |
| 2018 | yes | 1-5, B, C, SE | none: entered | none | core Form 1040/Schedules 1-5/B/C/SE review copy |

## 6. States

Current status (2026-12-30): state packages are active review copies by default (`TAXORA_STATES` unset or truthy = on; `0` = off). No state return is filing-ready and no state line rule has had a second-person review. Coverage differs by state and year: many states have official maps, entry screens and review-copy printing; 2024 has only a partial Pennsylvania workpaper; all 51 2026 jurisdictions are explicitly `blocked_source`. The maintained current lists are `docs/STATE_REVIEW.md`, `docs/STATE_GAPS_CURRENT.md`, `docs/STATE_2024_SOURCES.md` and `docs/WHAT_IS_LEFT.md` section 1. Older pass details below are retained as historical notes and are superseded by those files.

## 7. AI and Aera

- Vision-model intake: built and tested with a stand-in server only. Reading accuracy with a real model is unmeasured; a confidently misread digit would pass the threshold, so check every draft.
- Atlas connection (local MCP server): untested with Atlas; no launcher in the exe. A cloud model would send client data off the computer.
- Approved values reach Form 1040 and selected Schedule 1, A and C entry lines, and page 1 of 1065, 1120 and 1120-S. Schedules K, L, M, other forms and niche returns are not covered; document import still feeds only the 1040 wage, withholding, interest, dividend and nonemployee-compensation lines.
- Training the accountant model: needs you.
- Aera: review-only mapping; no live connection (no API), Schedule C approval only.

## 8. Other

- Raw-key encrypted containers have no screen.
- State and city e-file: not built.
- `scripts/verify_irs_manifest.py` verifies all 334 pinned PDFs. The unpinned `references/federal/irs/2025/f8805.pdf` is the Rev. December 2026 revision and is not used for 2025; Forms 8805 uses `f8805--2019.pdf`.
- The fallback captions for positional boxes now show descriptive text or a page/table/row/line/box location instead of a bare field number. They are not second-person reviewed; `docs/caption_review_sheet.csv` still lists the 6,250 hand-written override captions (0 approved).

## Web and Android

Not full parity with the Windows app; see `docs/WEB_AND_ANDROID.md`. The one-person flow now keeps an automatic encrypted local draft and offers Resume/Discard after reload or eviction. The release workflows now fail closed without owner secrets; `scripts/create_android_keystore.sh` creates the key. Owner signing, a real-device in-place update and full parity remain open. Without the owner key the APK is debug-signed, and updating means uninstalling, which deletes stored clients: export them first.
