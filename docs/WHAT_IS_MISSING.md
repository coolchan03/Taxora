# What is missing, and why (as of v1.0.9)

Written 2026-12-22. "Why" is one of: **not built**, **blocked source**, **not published**, **needs you**, **not verified**.
**The current to-do list is `docs/WHAT_IS_LEFT.md`.** Sections below date from v1.0.7; the state section is out of date.

Detail and IDs live in `KNOWN_ISSUES.md`; this is the map.

## 1. Federal 2025 (the supported scope)

| Missing | Why | What would close it |
|---|---|---|
| A screen-by-screen check of the app on Windows | needs you: no Windows desktop in the build environment | `docs/WINDOWS_TEST_CHECKLIST.md` |
| Professional review of judgment calls | needs you | a preparer works through `KNOWN_ISSUES.md` |
| Forms 8867, 5472, 8858, 8938 | not verified: built from 2026 revision copies at the owner's direction | IRS 2025 revisions |
| Code signing (Windows warns on the exe) | needs you: certificate | a signing certificate or service |
| Captions typed from the printed form (`data/pdf_captions/*.overrides.json`, 6,250 captions including the 277 Form 4562 fields named by the audit) | built, not checked by a second person; sign-off sheet at `docs/CAPTION_REVIEW.md` | a read-through against the forms |
| Spreadsheet entry limits: rental/K-1 passive losses use `form8582_allocation` only when filing status, modified AGI, participation and prior unallowed losses are present (otherwise the allowed amount is typed); the 2025 fixed-asset ledger covers GDS/ADS, mid-month property, listed-property limits, section 179 Part I, section 179 recapture (including disposed property through Form 4797 Part III), listed-property disposals (pinned Pub 463 (2025), Pub 946 and 2025 Form 4562/4797 instructions; narrow refusals remain) and partial-use disposals, but not state schedules; estate/trust K-1 (1041) losses now use the Form 8582 path or manual allowed entry; unsupported state/local withholding destinations stay manual and are listed in `state_wages["unsupported"]`; W-2 boxes 12 and 15-20, excess Social Security and prior depreciation are wired; stock sales wait until every row is marked reviewed | partly built | pinned state depreciation rules |
| Entry captions taken from the IRS PDF descriptions can carry an earlier year's wording | not verified: only cited line numbers and dollar amounts are checked against the page | a person reads the screens against the forms |
| Form 6765 Section G: amended, controlled-group and ASC 730 entries, attachment sheet past 15 rows (the entry screen and printing of rows 1-15 are built; December 2025 instructions) | not built | build, plus your confirmation of the instructions revision |
| Form 1040 amounts copied to supporting forms | not built: Form 1040-SR, Schedule EIC and Form 1040-V Calculate use their own screen entries and reviewed answers rather than copying Form 1040 lines | a reviewed cross-screen copy path |
| Schedules H, J and R (Form 1040), Form 1040-ES worksheet, Forms 1045 and 1139 | built: calculations, Calculate adapters and (for 1045/1139) letter/attachment workpapers; Schedule J has the 2022-2025 Schedule D Tax Worksheet path; no filing-readiness claim | second-person review and whole-return wiring where needed |
| Print maps for Forms 1065-X, 1045, 1139, 4136, 8810, 1118 | built for 1045/1139 and the niche pass maps; remaining positional-only maps are listed in section 2 and `docs/NICHE_FORMS_INVENTORY.md` | a look at each remaining positional page, then semantic keys where needed |

## 2. Niche 2025 forms

**Update 2026-12-30:** Schedule M-3 (Form 1120-L) is now served (`f1120ls3.pdf`, Rev. December 2021), pinned as `f1120ls3--2021.pdf` with a 383-field visually checked map, `taxora/form1120l_m3.py` engine/Calculate adapter and Form 1120-L attachment printing; `verify_irs_manifest.py` verifies 334 PDFs. 2010-2017 are wired into prior-year screens, `prior_year_pdf` and the historical audit (0 verified, 15 partial, 0 missing). 1120-F M-3 pages 2-4 write back through printed line/column keys; Schedule R (Form 990) has a fillable official PDF map and printer (585 fields); 1065 K-2/K-3 official printing covers Parts V-VI. Still not built: printed 1065 K-2/K-3 Parts VII-XIII, 1120-PC M-3 map/engine, 8985/8986 official prints (XFA review copies only), 8813 (blocked), 706 Schedule P and 8980 (deferred by owner). See `KNOWN_ISSUES.md` and `docs/WHAT_IS_LEFT.md` section 2 for the full current list.

Most now calculate from typed, reviewed entries. They are **not** filing-ready returns.

- **Partly assembled:** 1120-C, F, L, PC, REIT and RIC calculate with their balance sheets and reconciliations (`python -m taxora --corporate-package`, review copy only). Other niche calculations are not wired into a whole return, and most have no coverage-registry row. Schedule M-3 and attached statements are not built.
- **Screens and printing:** 70 niche forms have entry screens and official-PDF printing.
- **Calculate button:** nine screens run their calculation (4952, 1120-POL, 1120-SF, 1120-ND, 706-A, 706-QDT, 4835, 8868, 4768). The other screens still collect and print only; results must be copied from the module. Not built: adapters for modules that need lists, prior-year figures or nested inputs (for example 1041, 706, 709, 990, 990-T, 990-PF, 1040-NR, 8804, 461, 6198, 172, and the newly screened 1120-C, 1040-SS, 1042, 4972, 8582-CR, 8621 and 8843).
- **No screen or print yet:** 1120-F, L, PC, REIT, RIC, FSC, IC-DISC, 4626, 4720, 5227, 5471, 8865, 3468 and the other modules without a checked map. Not built: each needs a draft map and a page-by-page visual check.
- **Record-only** (entries checked, nothing computed): 56, 2848, 8821, 8822, 8822-B, 8233, 8833, 8288-A, 8979, 706-CE.
- **No official-form print:** 8985 and 8986 (XFA forms; labeled text review copies only), 706-P (owner deferred), most of 1065 K-2/K-3 outside Part IV (Parts V-VI now have official-page printing; Parts VII-XIII open). Schedule R (Form 990) now has an official-field printer (`taxora/form990sr_print.py`).
- **Blocked source:** 8813 (only a December 2026 revision found). Several other forms are served only as later revisions; 56, 8288 and 8979 use the revisions in force during 2025 (confirm).
- **Deferred by you:** 706 Schedule P, 8980.
- Inventory: `docs/NICHE_FORMS_INVENTORY.md`.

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

**2010-2017 (updated 2026-12-30):** 57 official IRS PDFs pinned in `data/irs-2010-2017-pdf-sha256.json`; 32 visually checked maps for Form 1040, Schedules B, C and SE each year and a review-copy printer (`taxora/prior_years/printing_2010_2017.py`); standalone core engine and year data (`taxora/prior_years/pre2018/`) covering Form 1040 arithmetic, standard deduction, personal exemption/2013-2017 phaseout, generated tax tables, QDCGT thresholds and Schedules B/C/SE, tested by `tests/test_prior_years_pre2018.py` (54 passed). Wired into `prior_years/screens.py`, `prior_year_pdf`, the web year list and the historical audit (15 partial, 0 missing). Not built: credits/EIC, Schedule D, Form 8615, Schedule 1 worksheets, the other schedules, and business/niche/state returns; no year is filing-ready. `i1040sb` 2010-2016 was not published on irs.gov.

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

Packages exist for the income-tax states, but **all are switched off** (set `TAXORA_STATES=1` to turn on) and unsupported.

- Mostly partial full-year resident calculations; many credits and schedules are still typed in or refused.
- Added in the state depth pass (2025, official pinned sources, not reviewed by a second person): part-year or nonresident
  returns for CA (540NR), NY (IT-203), PA (PA-40 residency path), IL (Schedule NR), NC (Schedule PN percentage), VA
  (Form 763, nonresidents only), NJ (NJ-1040NR); credits and schedules for NY (IT-213, State part of IT-215), PA
  (Schedule SP), IL (ICR, IL-E/EITC), OH (Schedule of Credits lines 6-8, 13-16). GA already had Schedule 3.
- Still no part-year or nonresident return for every other state; OH IT NRC is blocked (form file not obtained); VA 760PY
  (part-year) is not built. Third-party (unverified) states were not deepened.
- No local taxes beyond what a module names (NY includes NYC for full-year residents only).
- No entry screens or printing for any state.
- Partial full-year resident calculations; many credits and schedules are typed in or refused.
- No part-year or nonresident returns (NC and others refuse them), no local taxes beyond what a module names (NY includes NYC).
- Entry screens: one generic screen (State returns button, shown only with `TAXORA_STATES`). Entries are not saved in the client file; lists and tables are typed as name=value pairs or JSON, with no per-field help.
- Printing: amounts only, onto the pinned official PDF, for AL 40, AZ 140, CA 540, CO 104, DE PIT-RES, ID 40, IL-1040, IN IT-40, MA 1, MD 502, MN M1, MO-1040, MT 2, ND-1, NE 1040N, NY IT-201, OR-40, PA-40, VA 760. Some lines are not mapped (the screen lists them to copy by hand; MN page 1 is mostly unmapped). Names, identifiers, check boxes (including loss ovals: a negative prints with a minus sign) and schedules are blank.
- No printing: CT, DC, FL, GA, HI, IA, NC, NM, OH, SC, TN, WI, WV (the pinned return PDF has no fillable fields or was not pinned as fillable); AR (no return PDF pinned); KY, ME, MI, RI, UT, VT (no official PDF); KS (the fillable copy is watermarked do-not-submit); NJ (digit boxes not matched); OK, LA, MS, TX and AL business forms (not mapped).
- **Third-party sources, unverified:** MI, KY, VT, ME, RI, UT (the official sites returned HTTP 403). Rhode Island's tax table came from what appears to be a commercial publisher's file server; decide whether to keep it. Official copies downloaded by you would replace these.
- NM official PDFs came from the file host embedded on the state site.
- AK, NV, SD, WY, NH: no-income-tax notes only, unverified. WA capital gains excise tax: not built.
- No second person has reviewed any state line rule.

## 7. AI and Aera

- Vision-model intake: built and tested with a stand-in server only. Reading accuracy with a real model is unmeasured; a confidently misread digit would pass the threshold, so check every draft.
- Atlas connection (local MCP server): untested with Atlas; no launcher in the exe. A cloud model would send client data off the computer.
- Approved values reach Form 1040 and selected Schedule 1, A and C entry lines, and page 1 of 1065, 1120 and 1120-S. Schedules K, L, M, other forms and niche returns are not covered; document import still feeds only the 1040 wage, withholding, interest, dividend and nonemployee-compensation lines.
- Training the accountant model: needs you.
- Aera: review-only mapping; no live connection (no API), Schedule C approval only.

## 8. Other

- Raw-key encrypted containers have no screen.
- State and city e-file: not built.
- One test fails only in the build container: an extra local PDF in `references/` not listed in the manifest.

## Web and Android

Not full parity with the Windows app; see `docs/WEB_AND_ANDROID.md`. The one-person flow now keeps an automatic encrypted local draft and offers Resume/Discard after reload or eviction; owner signing, a real-device in-place update and full parity remain open. Without the owner key the APK is debug-signed, and updating means uninstalling, which deletes stored clients: export them first.
