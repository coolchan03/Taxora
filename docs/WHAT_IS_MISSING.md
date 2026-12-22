# What is missing, and why (as of v1.0.5)

Written 2026-12-22. "Why" is one of: **not built**, **blocked source**, **not published**, **needs you**, **not verified**.
Detail and IDs live in `KNOWN_ISSUES.md`; this is the map.

## 1. Federal 2025 (the supported scope)

| Missing | Why | What would close it |
|---|---|---|
| A screen-by-screen check of the app on Windows | needs you: no Windows desktop in the build environment | `docs/WINDOWS_TEST_CHECKLIST.md` |
| Professional review of judgment calls | needs you | a preparer works through `KNOWN_ISSUES.md` |
| Forms 8867, 5472, 8858, 8938 | not verified: built from 2026 revision copies at the owner's direction | IRS 2025 revisions |
| Code signing (Windows warns on the exe) | needs you: certificate | a signing certificate or service |
| Some captions read "Line N" or "Field N" | not built | caption pass with a visual check |
| Form 6765 Section G entry screen | not built (calculation exists, uses December 2025 instructions; confirm) | screen plus your confirmation |

## 2. Niche 2025 forms

Most now calculate from typed, reviewed entries. They are **not** filing-ready returns.

- **Not assembled:** calculations are not wired into a whole return, and most have no coverage-registry row.
- **Screens and printing:** 63 forms have generic screens and official-PDF printing. These screens collect and print only; they do not run the calculations. Maps were checked at low resolution and many labels are rough.
- **Newest corporate and international modules** (1120-C/F/L/PC/REIT/RIC, 4626, 4720, 5227, 1040-SS, 1042, 8865, 5471, 8621, 8582-CR and others): no printing or screens. Several omit schedules (balance sheets, reconciliations); each module docstring lists what is left out.
- **Record-only** (entries checked, nothing computed): 56, 2848, 8821, 8822, 8822-B, 8233, 8833, 8288-A, 8979, 706-CE.
- **No screen or print:** 8985 (XFA form), 8986 and 990 Schedule R (no fillable fields), 706-P, 8805, 8288 (no usable pinned 2025 PDF), most of K-2/K-3 outside Part IV.
- **Blocked source:** 8813 (only a December 2026 revision found). Several other forms are served only as later revisions; 56, 8288 and 8979 use the revisions in force during 2025 (confirm).
- **Deferred by you:** 706 Schedule P, 8980.
- Inventory: `docs/NICHE_FORMS_INVENTORY.md`.

## 3. Tax year 2026

| Missing | Why |
|---|---|
| Final Form 8949, Schedule D instructions, Forms 8995 and 8995-A, Schedule A, Form 1040 instructions | not published (irs.gov served 2025 revisions or drafts) |
| Schedule 3-A | built from an IRS early-release draft, labeled unverified |
| Calculations for newly posted forms (8606, 5695, 8880, 6252, 4684, 8824 and others) | not built |
| Business, niche and state returns; 2026 entry screens | not built |
| Printing beyond Form 1040, Schedules 1, 2, 3, 8812, D, SE and Forms 6251, 8863, 8889 | not built |

2026 output is a review copy, not for filing.

## 4. Tax year 2024

Built: Schedules 1, 2, 3, A, B, C, D, SE, Forms 8889, 8995-A, 7206, EIC child and filer tests, capital path.

- Form 7206 with marketplace premium tax credit (needs Pub. 974): refused.
- No print maps for 8889, 7206, 8824, 4684; the Schedule F map needs a person to check it; no 2024 Schedule F calculation.
- New calculators have no coverage-registry rows.
- Not checked: whether the 2024 print summary accepts the calculation's line ids (7a, 11a, 27a).
- State and niche returns for 2024: not built.

## 5. Tax years 2018-2023

Built: Form 1040 line chain, Schedules 1-3 (1-5 for 2018), B, C, SE, standard deduction, tax table and worksheets (`taxora/prior_years/`).

Not built: screens, printing, registry rows, Schedule D Tax Worksheet, EIC and credits, Forms 8615, 6251, 8960, 8995, Schedule 1 worksheets, 2020 self-employment tax deferral, and every business, niche and state return.
2020 unemployment income stops with a refusal until the later-enacted exclusion is confirmed. Transcribed values have had no second review.

## 6. States

Packages exist for the income-tax states, but **all are switched off** (set `TAXORA_STATES=1` to turn on) and unsupported.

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
- Approved values reach only Form 1040 wage, withholding, interest, dividend and Schedule C lines.
- Training the accountant model: needs you.
- Aera: review-only mapping; no live connection (no API), Schedule C approval only.

## 8. Other

- No password change or removal for encrypted clients; raw-key containers have no screen.
- State and city e-file: not built.
- One test fails only in the build container: an extra local PDF in `references/` not listed in the manifest.
