# What is left to do

Written 2026-12-23, when work was paused. Listed in the owner's priority order.
Latest release: **v1.0.7** (Windows, web, Android). Newer work is in draft PR #17 and is not released.

## 0. First, when work resumes

1. Merge and test `work/r8-states-a` (North Dakota 40/58/60, Montana CIT/PTE, ratio-printing fix).
2. Merge and test `work/r8-states-b` (Iowa, New Jersey, Connecticut fiduciary returns). Its "WIP" commits
   (New Jersey partnership and schedules) are unfinished and untested: finish or leave them out.
3. Unconfirmed reports from the stopped agents, to check: Utah's official TC-40 text and form may now be
   reachable (would allow pinning and printing); two New Jersey blockers may be open through prior-year links.
4. Get PR #17 green, merge it, and publish the next version for Windows, web and Android.
5. Re-enable the hourly schedule (currently disabled).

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
- Cannot print: 8985, 8986, 990 Schedule R, 706-P, 8805, 8288. Deferred by owner: 706 Schedule P, 8980.
- Per-form list: `docs/NICHE_FORMS_INVENTORY.md` (some rows are stale).

## 3. Federal 2025

- Completion checklist: 46 done, 63 partial, 2 to do, 4 screen/print items left for later.
- Calculate for 21 printable forms (1040-SR, Schedules 1-A, EIC, H, J, R, 1040-V, 1040-X, 5329, 6781, 7203,
  8611, 8859, 8889, 8993, 8995-A Schedules A and D, 8825 Schedule A, 1120 Schedule N, 1120-S Schedule D, 1120-X).
- Calculations for Schedules H, J, R, the 1040-ES worksheet, Forms 1045 and 1139.
- Print maps for 1065-X, 1045, 1139, 4136, 8810, 1118.
- Spreadsheet entry: use W-2 box 12, state and local boxes; calculate K-1 and rental loss limits; real property,
  disposals and section 179 in depreciation.
- Forms 8867, 5472, 8858, 8938: done 2026-12-24, the continuous-use revisions in force for 2025 were found and pinned
  (KNOWN_ISSUES); no PDF of them is printed yet.
- Historical rule years still need checking against each year's official forms.

## 4. Federal 2026

- Schedule 2 and 3 entries are refused, so those taxes and credits do not reach Form 1040.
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
- Android is debug-signed: each update means uninstalling, which deletes on-phone clients.

## AI intake

- Test with your vision model and Atlas (never run with either); extend approved values to more lines and returns.

## Only you can do these

1. Professional review of the state rules and the judgement calls in `KNOWN_ISSUES.md`.
2. An Android signing key and a Windows code-signing certificate or service.
3. Use v1.0.7 by hand on your Windows PC and phone (`docs/WINDOWS_TEST_CHECKLIST.md`).
4. Train the accountant model and test the Atlas connection.
5. Supply blocked forms once nothing else remains (`docs/plans/BLOCKERS.md`).
