# What is left to do

Written 2026-12-23, when work was paused. Listed in the owner's priority order.
Latest release: **v1.0.9** (Windows, web, Android).

## 0. First, when work resumes

1. Finish or drop the two "WIP" commits on `work/r8-states-b` (New Jersey partnership and schedules; untested).
2. Unconfirmed reports from the stopped agents, to check: Utah's official TC-40 may now be reachable;
   two New Jersey blockers may be open through prior-year links.
3. Re-enable the hourly schedule (currently disabled).

## 1. State and local income taxes

Every state package is switched off and no line rules have had a second review.

- **No printing:** Maine, Rhode Island, Utah, Vermont (no official form obtained); Tennessee (calculated, form
  refused); Washington and Alaska (no form used); New Hampshire (business taxes not built).
- **Michigan:** only the Grand Rapids forms print; MI-1040 and business forms do not.
- **Third-party, unverified:** Michigan, Kentucky, Vermont, Maine, Rhode Island, Utah (individual), parts of Mississippi.
  Rhode Island's tax table seems to come from a commercial publisher's file server: decide whether to keep it.
- **Part-year or nonresident returns:** missing for several states (per-state detail in `docs/plans/status/`).
- **Typed instead of calculated:** many credits, estimated-tax penalties, K-1s, member lists, balance sheets,
  combined and consolidated returns.
- **Not built:** most Ohio business city returns and IT 4708; NYC business returns; Detroit; several fiduciary returns;
  some state business forms (per state in the status files).
- **Blocked forms:** `docs/plans/BLOCKERS.md`, one row each with what was tried.

## 2. Niche federal forms (tax year 2025)

- Write the section plan first (`docs/plans/`), then three builders.
- Wire calculations into whole returns: most calculate on their own only.
- Calculate button for the screens that only collect and print (lists, prior-year figures and nested inputs:
  1041, 706, 709, 990, 990-T, 990-PF, 1040-NR, 8804, 461, 6198, 172 and others).
- Screens and print maps for 1120-F, L, PC, REIT, RIC, FSC, IC-DISC, 4626, 4720, 5227, 5471, 8865, 3468 and others.
- Schedule M-3, attached statements, most of K-2/K-3 outside Part IV.
- Record only, nothing computed: 56, 2848, 8821, 8822, 8822-B, 8233, 8833, 8288-A, 8979, 706-CE.
- Cannot print: 8985, 8986, 990 Schedule R, 706-P, 8805, 8288. Blocked: 8813. Deferred by owner: 706 Schedule P, 8980.
- Per-form list: `docs/NICHE_FORMS_INVENTORY.md` (some rows are stale).

## 3. Federal 2025

- Completion checklist: 46 done, 63 partial, 2 to do, 4 screen/print items left for later.
- Calculate is wired for 58 form screens (`taxora/form_calcs.py`), including Schedule 1-A, H, J, R, N (1120), 1040-X, 1120-X,
  5329, 6781, 8859, 8995-A Schedules A and D, 8825 Schedule A, 1120-S Schedule D, 1040-SR, 8889, 8993, 7203, 8611, 4137, 4868,
  8919, 8959 and 2441; Form 1040-ES also has a Calculate button. Still collect-and-print only: Schedule EIC and Form 1040-V.
- Schedule R, the 1040-ES worksheet, Schedule 1-A, Schedules H and J, Form 1120 Schedule N, and Forms 1045 and 1139 calculations
  are built. Forms 1045 and 1139 cover the claim lines and computation columns (lines 10-34 / 11-29), the eligibility gate and
  direct deposit screen fields; the Schedule J Schedule D Tax Worksheet path and 1045/1139 letter detail remain open.
- Form 4868 now covers fiscal-year dates, the page 4 paper mailing address table and the electronic payment confirmation number.
  Form 1040-X covers filing status, the presidential fund boxes, carryback boxes, Part I dependents and counts, and the explanation;
  Form 1120-X covers Questions A/B, the explanation and the carryback claim, and routes quick refunds of estimated tax to Form 4466.
- Print maps for 4136 and 1118. Forms 1045, 1139, 8810 and 1065-X maps were added 2026-12-25 (claim lines and year columns; Form
  8810 has 20 fields and Form 1065-X has 221 fields; header and other boxes by position; pages looked at on the rendered PDFs).
- Spreadsheet entry: W-2 box 12 codes A/B/M/N/K, excess Social Security, prior depreciation and reviewed disposals are wired.
  The fixed-asset ledger now covers listed-property annual limits, the section 179 Part I/business-income limit, ADS straight-line
  recovery, mid-month real property (27.5/39/30/40 years) and section 280F(b)(2) listed-property recapture with a Form 4797
  Part IV column (b) row. Open: state and local boxes, rental and K-1 passive loss limits, section 179 recapture, partial-use
  disposals and state schedules.
- Forms 8867, 5472, 8858, 8938 use 2026 copies, by your direction, until 2025 revisions exist.
- Historical rule years still need checking against each year's official forms.

## 4. Federal 2026

- Final 2026 Schedule 2/3 form faces are wired for the supported lines (`YEAR_2026_STATUS.md` Batch 5); other Schedule 2/3
  lines refuse. Final 2026 Form 1040 instructions and the 2026 business forms (`1120`, `4562`, `4797`, `8949`, `8995-A`,
  Schedule A) are still 2025 on irs.gov, so those chains stay blocked.
- New calculators do not flow into the return.
- Screens and print maps for most 2026 forms; saving 2026 screen entries; 2026 screens in the main window.
- Forms 8993, 8962, 3468, 3800; business returns beyond page 1; niche and state returns.
- Not published when last checked: 1040 instructions, Form 8949, Schedule D instructions, 8995, 8995-A,
  Schedule A, 1120, 4562, 4797.

## 5. Tax years 2024 to 2018

- **2024:** print maps for 8889, 7206, 8824, 4684 and Schedule F check; Schedule F and E screens and flow;
  state and niche returns.
- **2018-2023:** screens, printing, Schedule D Tax Worksheet, EIC and credits, Forms 8615, 6251, 8960, 8995,
  Schedule 1 worksheets, and all business, niche and state returns. 2020 unemployment is refused.

## 6. Web and Android

- Not full parity with Windows (`docs/WEB_AND_ANDROID.md`).
- Android release signing uses the owner's keystore when the repository secrets exist; without them the APK is
  debug-signed and cannot update in place. A CI in-place 10009 to 10010 upgrade test exists but was not run here.
  Owner secrets and a real-device check are still open.

## AI intake

- Test with your vision model and Atlas (never run with either); extend approved values to more lines and returns.

## Only you can do these

1. Professional review of the state rules and the judgement calls in `KNOWN_ISSUES.md`.
2. An Android signing key and a Windows code-signing certificate or service.
3. Use v1.0.7 by hand on your Windows PC and phone (`docs/WINDOWS_TEST_CHECKLIST.md`).
4. Train the accountant model and test the Atlas connection.
5. Supply blocked forms once nothing else remains (`docs/plans/BLOCKERS.md`).
