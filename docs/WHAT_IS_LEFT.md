# What is left to do

Updated 2027-01-01. Listed in the owner's priority order. The ordered queue is in `docs/BASELINE_2027-01-01.md` and every form is in `docs/COVERAGE_INVENTORY.md`.
Latest release: **v1.0.14** (2026-12-30, from pull request 26, which is not merged). The release on `main` is **v1.0.13** (2026-12-30; tagged release `v1.0.13` with Windows exe, web zip, debug-signed web-wrapper APK and GitHub Pages https://coolchan03.github.io/Taxora/). Native Android debug prerelease `android-debug-v1.0.13` is separate. Owner signing secrets are still absent, so the web-wrapper APK cannot update an owner-signed install in place.

## Handoff (2027-01-02, after release 1.0.22)

Work in the Claude Code session stopped here at the owner's request, to continue in Claude Duet. Everything is on
branch `claude/peaceful-fermi-49aqjv` (draft PR #26, not merged). v1.0.22 is released with exe, web zip and a
debug-signed APK.

Next, in order:
1. Re-check irs.gov for the 2026 instructions (i1040gi, i1065, i1120s, i8863), Schedule A and Schedule 3-A. On
   2027-01-02 they were not posted. If they are, they come first.
2. Form 1040: business losses (more than four dependents is done), then the other gaps listed in KNOWN_ISSUES.md.
3. Names, EIN and address boxes on state business returns (taxora/print_states.py).

How to check before a release: the full pytest suite under xvfb (`-n 4`), `python scripts/release_check.py`,
`python web/build.py` then `node web/tests/e2e.mjs`. The pages job fails on any branch but main; that is expected.

## 0. First, when work resumes

1. Finish or drop the two "WIP" commits on `work/r8-states-b` (New Jersey partnership and schedules; untested).
2. Unconfirmed reports from the stopped agents, to check: Utah's official TC-40 may now be reachable;
   two New Jersey blockers may be open through prior-year links.
3. Re-enable the hourly schedule (currently disabled).

## 1. State and local income taxes

State packages are active review copies by default (`TAXORA_STATES` unset or 1); set `TAXORA_STATES=0` to turn them off.
No state return is filing-ready and no state rules have had a human second review. See `docs/STATE_REVIEW.md` for coverage.

- **Done in pass 4a (2026-12-29):** official sources and rule checks for ME, RI, VT, UT, KY and MS credits; official
  printing for ME, RI, VT, UT, KY, MS (new forms), OH (IT 4708/IT K-1/IT 1041/city business/IT-SD 2210), NYC
  (202S/202/204/2S) and the fiduciary returns of IN, AZ, CO, OR, KS, DE, WV and NM; new calculations for VT IN-152,
  UT TC-40W, KY Schedules P/J, 2210-K and 741, MS 80-107/108/401, NYC-202S/202/204/2S and the eight fiduciary returns above.
- **Partly done:** PA-41 Schedule N/RK-1/NRK-1, MO-NRF, OK 513-NR and WI Form 2 Schedule NR/2K-1 (calculations and
  screens; maps, tests and WI official pins still open).
- **Third-party, unverified:** Michigan only. ME, RI, VT, UT and KY are now from pinned official 2025 PDFs.
- **Still not built:** NYC-2; nonresident fiduciary schedules; OH RITA Schedule P/Worksheet R, CAT, financial
  institution worksheets; MI Schedule NR, credits, CIT and Detroit; KY 720/720U/PTE; PA-40 schedules; NJ-1065/NJK-1/
  CBT-1065 and 2025 NJ schedules; NC D-403/D-407; parts of TX, MO, CO, NM and local taxes; many credits, estimated-tax
  penalties, K-1s, member lists, balance sheets and combined returns are still typed.
- **Blocked:** TN, NH, AK and WA official blanks are not reachable here (403 / viewer-only / online-only); CA and MA
  return 403; MI 403; NJ-2450 2025 not found; OR-21 not posted; `docs/plans/BLOCKERS.md` has the details.

## 2. Niche federal forms (tax year 2025)

- Done 2026-12-29 (see `docs/plans/NICHE_FEDERAL_2025.md` and `PROGRESS.md`): 93 niche screens / 187 maps; Calculate adapters for 125 forms (all previously uncoupled niche screens plus 990-EZ core); whole-return helpers for 4626/1118 into Form 1120 and 8804 into 8805 statements; maps for 1120-F/L/PC/REIT/RIC/FSC/IC-DISC, 4626, 4720, 5227, 5471, 8865, 3468, 4136, 1118, 8288, 8805, Schedule PC (706), 1120-F M-3 and 1120-S/8865 K-2/K-3; all pages of 1065 K-2/K-3 mapped (Part IV keys kept).
- Done 2026-12-29 (second niche pass; see `PROGRESS.md`): Schedule R-1 (Form 706) engine and adapter; Schedule PC (Form 706) claim-record validator and adapter (no tax computed); Schedule M-3 (Form 1120-F) engine and adapter; Schedules K-2/K-3 (Form 1120-S and Form 8865) engines and adapters; remaining Form 1065 K-2/K-3 parts (VII PFIC, VIII 960, IX BEAT, X, XI 871(m), XII, K-3 XIII) and adapters. `CALCS` now has 138 entries.
- Done 2026-12-30: Schedule M-3 (Form 1120-L) form `f1120ls3.pdf` (Rev. December 2021) is now served, pinned as `f1120ls3--2021.pdf`, mapped (383 fields, visually checked, pages 1-3), with `taxora/form1120l_m3.py`, Calculate adapter and Form 1120-L attachment printing. 1065 K-2/K-3 official-page printing now covers Parts V-XIII (K-2 pages 10-19, K-3 pages 11-21) using verified widget layouts from the pinned PDFs. **Schedule P (Form 706) is built** from the pinned official `f706scp--2025.pdf` (Rev. August 2025, SHA-256 `0d821a02...`): visually checked 26-field map, 26 captions, `taxora/form706_schedule_p.py` with parts 1-11 arithmetic, Calculate screen `706sp`, attachment printing and tests; `CALCS` now has 140 entries and the 190 mapped screens leave 50 print-only. Still open: 1120-F M-3 pages 2-4 now have printed line/column keys; K-2/K-3 section 951/951A/960, Form 8991/8993 and PFIC computations behind the new parts stay reviewed inputs; Part VIII needs reviewed CFC header fields, Part XII needs QDD metadata, and K-3 Part XIII line 1 and A/B/C transfer entries stay reviewed inputs; Schedule R-1's 40% reading is resolved from the pinned Schedule R Part III line 9 (line 8 x 40%); second-person review remains open. Mixed-group line 29a of 1120-L M-3 needs preparer review. Schedule M-3 (Form 1065) uses the pinned Rev. December 2021 form (the current `irs-pdf/f1065sm3.pdf` is Rev. December 2026); 1120-PC M-3 form is pinned but has no map/engine; Form 8980 has a reviewed workpaper module and labeled review copy (official form is XFA-only; no flat official print); 8985 and 8986 have an official XFA data-fill path (Adobe Reader required; no flattened official print) plus labeled review copies; 4136/8805/8082/8282/8892 maps, and 706spc (positional only, record validator), remain positional-only.
- Record only, nothing computed: 56, 2848, 8821, 8822, 8822-B, 8233, 8833, 8288-A, 8979, 706-CE.
- Done 2026-12-29: 1120-F M-3 Part II/III rows and totals write back from printed line/column keys (`form_calcs` uses `page=None`); Schedule R (Form 990) has a fillable Rev. December 2024 official PDF map and printer (`taxora/form990sr_print.py`, 585 fields); 1065 K-2/K-3 official printing covers Parts V-VI; 1065 Schedule M-3 has pinned 2025 sources (`f1065sm3--2021.pdf` + `i1065sm3.pdf`); 1120-PC M-3 form `f1120pm3--2021.pdf` and its instructions are pinned;   `i8986.pdf` pin moved to the served Rev. December 2026 instructions that apply to the December 2024 form; 8813 tax year 2025 stays blocked. Schedule P (Form 706) and Form 8980 remaining limits are recorded in the 2026-12-30 entry above.
- Second pass 2026-12-30: Form 8813 tax year 2026 is built from pinned `f8813--2026.pdf` (direct `form8813.voucher_pdf` helper, not a screen; tax year 2025 remains blocked); Form 8980 has `taxora/form8980.py` and a review copy but no flat official print; Forms 8985/8986 have `taxora/xfa_fill.py` (Adobe Reader required; no flattened print); Schedule R-1 cites the Schedule R Part III line 9 40% rule; PA 2025 fixed-asset workpaper is built, other states are not; Android release fails closed without owner secrets; 2010-2017 Schedule D, Form 8615 and credits/EIC are built (credits engine-only, Schedule D/8615 screens wired).
- Still open 2026-12-30: 8980 and 8985/8986 have no flattened official-form print (XFA-only); Schedule R-1 needs second-person review; 1065 K-2/K-3 page printing needs the reviewed inputs noted above but parts VII-XIII pages are built; Forms 8985/8986 keep `taxora/review_copy_pdf.py`; Schedule R's helper is retained only for older callers; fixed-asset state schedules other than the PA 2025 workpaper need pinned state depreciation rules.
- Per-form list: `docs/NICHE_FORMS_INVENTORY.md` (2026-12-30 update block supersedes stale rows).

## 3. Federal 2025

- Completion checklist: 46 done, 64 partial, 1 to do, 4 screen/print items left for later (2026-12-29).
- Calculate is wired for 140 forms (`taxora/form_calcs.py`, including `706sp` added 2026-12-30 and the nine added 2026-12-29: `706sr1`, `706spc`, `1120fm3`, `1120sk2`, `1120sk3`, `8865sk2`, `8865sk3`, `1065sk2`, `1065sk3`), including Schedule 1-A, H, J, R, P (706), N (1120), 1040-X, 1120-X,
  5329, 6781, 8859, 8995-A Schedules A and D, 8825 Schedule A, 1120-S Schedule D, 1040-SR, 8889, 8993, 7203, 8611, 4137, 4868,
  8919, 8959, 2441, Schedule EIC, Form 1040-V, Form 1045 and Form 1139; Form 1040-ES also has a Calculate button. No supporting
  2025 screen in this list is collect-and-print only. Schedule EIC Calculate sets the lines 4a/4b check boxes; the EIC amount
  stays on Form 1040 line 27a. Form 1040-V validates/formats line 3 or the reviewed line 37 amount.
- Schedule R, the 1040-ES worksheet, Schedule 1-A, Schedules H and J, Form 1120 Schedule N, and Forms 1045 and 1139 calculations
  are built. Forms 1045 and 1139 cover the claim lines and computation columns (lines 10-34 / 11-29), the eligibility gate,
  direct deposit screen fields and reviewed line 1 letter/attachment workpapers. Schedule J now has the 2022-2025 Schedule D
  Tax Worksheet path when line 2b/2c is more than zero, with one third of lines 2b/2c allocated to each base year and the
  prior-year rate schedules; `year_facts` is required for 2022-2025.
- Form 4868 now covers fiscal-year dates, the page 4 paper mailing address table and the electronic payment confirmation number.
  Form 1040-X covers filing status, the presidential fund boxes, carryback boxes, Part I dependents and counts, and the explanation;
  Form 1120-X covers Questions A/B, the explanation and the carryback claim, and routes quick refunds of estimated tax to Form 4466.
- Print maps for 4136 and 1118. Forms 1045, 1139, 8810 and 1065-X maps were added 2026-12-25 (claim lines and year columns; Form
  8810 has 20 fields and Form 1065-X has 221 fields; header and other boxes by position; pages looked at on the rendered PDFs).
- Spreadsheet entry: W-2 box 12 codes A/B/M/N/K, excess Social Security, prior depreciation and reviewed disposals are wired.
  W-2 boxes 15-20 now carry state/local wage records and state-entry withholding into `state_entries` for supported state
  destinations. Rental and K-1 passive losses use the existing `form8582_allocation` engine when filing status, modified AGI,
  participation and prior unallowed losses are present; missing facts still leave a check note and refuse to route the loss.
  The fixed-asset ledger covers listed-property annual limits, listed-property disposals for 2004-2024 placed-in-service property
  disposed in 2025 (pinned Pub 463 (2025), Pub 946 and 2025 Form 4562/4797 instructions; Part V prorated deduction, section
  280F(b)(2) recapture and ADS current-year deduction; narrow refusals for missing prior method, changed use percentage,
  `prior_section_179` on listed property, pre-2004 property, same-year placed/disposed and 2026), the section 179 Part I/business-income limit, ADS straight-line
  recovery, mid-month real property (27.5/39/30/40 years), section 280F(b)(2) listed-property recapture, section 179 recapture
  (including disposed property through Form 4797 Part III section 1245 with `disposition.section_179_recapture`) and partial-use
  disposals with a Form 4797 Part IV column (a)/(b) row. Estate/trust K-1 (Form 1041) losses use the Form 8582 limit path or
  manual allowed entry and flow to Schedule E Part III. Unsupported state/local withholding destinations stay manual and are
  surfaced in `state_wages["unsupported"]` with a check note. A PA 2025 fixed-asset workpaper is built in `taxora/state_fixed_assets.py` (not a PA return); state schedules for other states still need pinned state depreciation rules. Open: local withholding other than
  NYC/Yonkers for NY IT-201.
- Forms 8867, 5472, 8858, 8938 use the pinned 2026 copies, by your direction, until 2025 revisions exist. `print_set` verifies
  the 2026 hash, forces the unverified warning cover and records unverified manifest flags; only geometry-only positional maps
  exist, with no verified 2025 screens or verified-2025 source claim.
- Historical rule years: audited by `scripts/check_historical_rule_years.py` and `docs/HISTORICAL_RULE_YEARS.md`
  (0 verified, 15 partial for 2010-2024, 0 missing, 0 blocked as whole years; the 2020 unemployment exclusion
  is built from official sources). 2010-2017 have 113 pinned official PDFs (57 core plus credits, Schedule D and Form 8615 forms/instructions), 32 visually checked core maps, review-copy printing, year rule data, and a Form 1040/Schedules B/C/SE engine with Schedule D, Form 8615 and credits/EIC wired into prior-year screens and `prior_year_pdf` (credits engine-only; Schedule D/8615 screens wired; Schedule 1 did not exist for these years). No year is filing-ready.

## 4. Federal 2026

- Updated 2027-01-01 (`YEAR_2026_STATUS.md` Batch 9): Forms 1065 and 1120-S print as whole review sets, the Form 1040 set carries its supporting forms, and Form 8889 and Form 6251 use their final instructions. This replaces the lines below where they differ.
- Updated 2026-12-29 (`YEAR_2026_STATUS.md` Batch 8, `docs/plans/FEDERAL_2026.md`): 2026 calculator results now flow into
  `form1040_from_data(tax_year=2026)` through `taxora/calculator_flow_2026.py` (Schedule 1/2/3 and the 2026 capital path;
  Forms 3468/3800/8962 are PROVISIONAL 2026 paths, Form 8993 2026 refuses for the changed face). Forms 1065/1120-S now
  calculate Schedules B/K/L/M-1/M-2/K-1 and summaries beyond page 1, and Form 1120-H has a one-page return helper; 2026
  business PDF/return/print sets still refuse. 37 2026 screens and 15 new visually checked maps were added (38 printable
  forms, 27 calculator forms). All 51 2026 states are explicitly `blocked_source` (no 2026 state package).
- Still blocked on final sources (re-checked 2026-12-29): final 2026 Form 1040 instructions and the 2026 business forms
  (`1120`, `4562`, `4797`, `8949`, `8995`, `8995-A`, Schedule A) are still 2025 on irs.gov; Form 1040 Schedule 1
  worksheets, Schedule D Tax Worksheet/28%/1250 worksheets, 8949 rows, listed-property limits and Form 1120 PDF/return/print
  sets stay blocked. Form 8962 uses the 2025 applicable figure/FPL table as a placeholder; Forms 3468/3800/4797 use 2025
  rules as marked placeholders.
- Open UI/map/state items: `1040s1a` and other non-calculator 2026 maps; `1040se` covers column A only; saving 2026
  screen entries; 2026 screens in the main window; UI visual review; 2026 state returns; niche returns; e-filing. No 2026
  return is filing-ready.

## 5. Tax years 2024 to 2018

- **2024:** done: visually checked print maps and captions for 8889, 7206, 8824, 4684 and Schedule F; 2024
  attachment sequences; Schedule F and E screens and return flow; 2024 Form 709 and 709-NA engines from pinned
  2024 sources (Calculate accepts `tax_year` 2024 or 2025); Pennsylvania 2024 PA-40/Schedule SP workpaper and
  status wiring from three pinned official 2024 PA sources (`docs/STATE_2024_SOURCES.md`). Still not built:
  1040-NR, 1041, 990, 706 and other 2024 niche engines; 2024 state returns for the other 50 states and DC
  (`blocked_source`, no 2025 fallback); 2024 PA entry screen, printing, other schedules/credits and second
  review. Still open: UI visual check of the new Schedule F/E screens. No 2024 Schedule 1-A (not issued).
- **2018-2023:** done: core Form 1040/Schedules 1-3/B/C/SE official-form review printing (2018 also Schedules 4
  and 5), with pinned, visually checked maps and per-year print ties; headless entry screens for the core;
  2018-2021 Schedule D Tax Worksheet wiring (official `i1040sd` 2018-2021 pins added) and screen facts for its
  lines; 2020 unemployment exclusion worksheet and joint spouse-split screen field; standalone Form 8960 NIIT
  calculator for 2018-2023 with a 12-pin manifest (`data/irs-2018-2023-niit-pdf-sha256.json`). Still open: EIC
  and credits, Forms 8615, 6251 and 8995, Schedule 1 worksheets, 2022-2023 Schedule D Tax Worksheet wiring,
  prior-year NIIT wiring, a desktop UI for the prior-year screens, and all business, niche and state returns.
  Transcribed values have had no second review.
- **2010-2017:** updated 2026-12-30: 113 official PDFs pinned in `data/irs-2010-2017-pdf-sha256.json`; 32 visually checked
  maps for Form 1040, Schedules B, C and SE each year; review-copy printer `taxora/prior_years/printing_2010_2017.py`
  with printed-line ties; engine and year data in `taxora/prior_years/pre2018/` (Form 1040 through refund/owed, standard
  deduction, personal exemption and 2013-2017 phaseout, generated tax tables, QDCGT thresholds, Schedules B/C/SE,
  Schedule D ordinary gain/loss, Form 8615 ordinary routes, and main credits/EIC); tests `tests/test_prior_years_pre2018.py`,
  `tests/test_pre2018_credits.py`, `tests/test_pre2018_schedule_d_8615.py`, `tests/test_pre2018_screens.py`; wired into
  prior-year screens, `prior_year_pdf` and the historical audit (15 partial, 0 missing). `i1040sb` 2010-2016 was not published.
  Still open: Schedule D and Form 8615 print maps, credit screens, AMT, the other schedules and business/niche/state returns.
  Schedule 1 did not exist for 2010-2017. Transcribed values have had no second review; no year is filing-ready.

## 6. Web and Android

- Not full parity with Windows (`docs/WEB_AND_ANDROID.md`).
- The one-person web flow and Android web wrapper now keep an automatic encrypted local draft and offer Resume or
  Discard after a reload or eviction, closing loss of the in-memory session before a file is saved. The native
  Android estimate companion has no return flow.
- Android signing now fails closed: the web-wrapper and publish workflows refuse an owner-signed release when the
  owner secrets are missing or incomplete; `scripts/create_android_keystore.sh` creates the keystore. Without the
  secrets the APK is debug-signed and cannot update an owner-signed install in place. The secrets
  (`TAXORA_KEYSTORE_BASE64`, `TAXORA_KEYSTORE_PASSWORD`, `TAXORA_KEY_ALIAS`, `TAXORA_KEY_PASSWORD`), a real-device
  check and the remaining parity gaps are still open.

## AI intake

- Test with your vision model and Atlas (never run with either); extend approved values to more lines and returns.

## Only you can do these

1. Professional review of the state rules and the judgement calls in `KNOWN_ISSUES.md`.
2. An Android signing key and a Windows code-signing certificate or service.
3. Use v1.0.7 by hand on your Windows PC and phone (`docs/WINDOWS_TEST_CHECKLIST.md`).
4. Train the accountant model and test the Atlas connection.
5. Supply blocked forms once nothing else remains (`docs/plans/BLOCKERS.md`).
