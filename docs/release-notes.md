# Taxora 1.0.22 release notes

## 1.0.22 (2027-01-02)
- **Education credits** on Form 1040 filing copies: Form 8863 (one student page each, up to four students) and Schedule 3. For 2026 only the nonrefundable credit can be printed, because the refundable part needs Schedule 3-A, which the IRS has not posted.

**Before you use it**
- The 2026 instructions for Forms 1040 and 8863 were not posted on 2027-01-02. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

## 1.0.21 (2027-01-02)
- **Married filing separately** on Form 1040 filing copies, for tax years 2025 and 2026. No earned income credit, student loan deduction or senior deduction on a separate return; community property splitting is not figured.

**Before you use it**
- The 2026 Form 1040 instructions were not posted on 2027-01-02. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

## 1.0.20 (2027-01-02)
- **Tax year 2026 self-employment:** Form 1040 copies now include one profitable business (Schedules C, SE and 2, Form 8995), with the 2026 social security wage base and the new $400 minimum business deduction.

**Before you use it**
- The 2026 Form 1040 instructions were not posted on 2027-01-02. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

## 1.0.19 (2027-01-01)
- **Tax year 2026 Form 1040 copies** now cover filers 65 or older (standard deduction addition and the senior deduction on Schedule 1-A), educator expenses and student loan interest.

**Before you use it**
- The 2026 Form 1040 instructions were not posted on 2027-01-01. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

## 1.0.18 (2027-01-01)
- **Tax year 2026 Form 1040 filing copies** on the official 2026 forms: single, joint and head of household; wages, interest, dividends, pensions, IRA, Social Security, unemployment and stock sales; standard deduction; up to four dependents.
- Not yet for 2026, and refused with the reason: earned income credit, refundable child credit and itemizing (the IRS has not posted Schedule 3-A or Schedule A), self-employment, adjustments and the age-65 deduction.

**Before you use it**
- The 2026 Form 1040 instructions were not posted on 2027-01-01. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

## 1.0.17 (2027-01-01)
- **1040 filing copies** now cover one profitable self-employment business (Schedules C and SE, Form 8995), educator expenses and student loan interest.

**Before you use it**
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

## 1.0.16 (2027-01-01)
- **Fixed:** the 1040 engine charged itemized 2025 returns a wildly overstated alternative minimum tax. If you prepared one with 1.0.15 or earlier, prepare it again.
- **1040 filing copies** now cover the earned income credit (Schedule EIC), unemployment, itemized deductions (Schedule A) and simple stock sales (Schedule D).

**Before you use it**
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

## 1.0.15 (2027-01-01)
More of the app works without writing files by hand, and more returns can be mailed.

- **Fill in a simple 1040 on screen** in the Windows, web and Android app.
- **1040 filing copies** now cover head of household, up to four dependents (child tax credit and Schedule 8812), age 65 or blind (with the Schedule 1-A senior deduction), pensions, IRA distributions, Social Security and Schedule B.
- **1120-S filing copies**, including Schedules K-1 and Section 199A statements.
- **Web and Android:** read W-2 and 1099 PDFs that contain text and approve each value into a saved client; the HOA 60% and 90% tests; restore a desktop key-file backup.

**Before you use it**
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.
- 2026 has no filing copies (the IRS had not posted the 2026 instructions on 2027-01-01). There is no e-filing. State business returns print amounts only; you add the header.

## Not released yet (after 1.0.14)

- **2026 Forms 1065 and 1120-S** print as whole review sets (pages, schedules, K-1s) that refuse when totals don't tie (`taxora/business_return_2026.py`).
- **2026 Form 1040 set** now carries the supporting schedules and forms in attachment order, an index, the forms left out with reasons, and the blanks still open (`taxora/individual_attachments_2026.py`).
- **Federal, state or local per item:** each 2025 income, deduction, credit, withholding or adjustment can be federal only, state or local only, or both, split by dollars, percent or days (`taxora/item_allocation.py`, one grid in both apps). A state amount typed by the preparer is no longer overwritten by the grids.
- **Newly final on irs.gov:** Form 8995 and the 2026 instructions for Forms 6251, 8889, 3800, 8993 and Schedule 8812. They were read as stored copies. This container's network refuses irs.gov, so none is downloaded or hash-pinned.
- **Form 8889 for 2026** takes part-year, mixed and age 55 coverage and the spouses' split, with its own entry screen and check boxes. **Form 6251 line 4** adds the married-filing-separately amount above $640,200.
- **2025 and 2024 fix:** Form 8889 line 1 now says family whenever December 1 was family coverage, even if self-only coverage lasted longer.
- **Land swapped for other land (Form 8824)** on 2025 and 2026 Form 1040 copies to mail, for one exchange of investment land.
- **Fixed: Form 8824 line 15.** When the other side took over your debt and you also paid cash or gave other property, the calculators counted too much as received and could tax too much gain. This affects the Form 8824 calculators for 2024, 2025 and 2026 in versions up to 1.0.22.
- **Farm land rented for a share of the crops (Form 4835)** on 2025 and 2026 Form 1040 copies to mail, when it made a profit.
- **Fixed: Form 4835 lines.** The 2025 and 2026 calculators had no entry for line 4a (CCC loans reported under election), and the 2026 one had none for line 19c (other interest).
- **Installment sales (Form 6252)** of land and other investments on 2025 and 2026 Form 1040 copies to mail.
- **Fixed: 2026 Schedule D lines 4 and 11.** An amount entered there in return data was dropped without a message, so the tax left it out. No app screen asked for these lines.
- **Warning about the underpayment penalty** with 2025 and 2026 Form 1040 drafts and copies, when too little tax was withheld or paid in estimates.
- **A child's interest and dividends (Form 8814)** on a parent's 2025 Form 1040 copy to mail, for up to six children.
- **Adoption credit (Form 8839)** on 2025 Form 1040 copies to mail, for up to three children, with the part that is paid back.
- **Wages with no social security tax withheld (Form 8919)**, for someone paid as a contractor who was really an employee, on 2025 and 2026 Form 1040 copies to mail.
- **Tips not reported to an employer (Form 4137)** on 2025 and 2026 Form 1040 copies to mail.
- **Farm income (Schedule F)** on 2025 and 2026 Form 1040 copies to mail, for one cash-method farm with a profit or a loss. A loss needs all of the investment at risk and enough other income, and is carried to next year on Form 8995.
- **Fixed: Additional Medicare Tax on Form 1040 copies with a business.** It was missed when Medicare pay and self-employment earnings passed the limit only together. Versions 1.0.17 to 1.0.22 have this error for 2025, and 1.0.20 to 1.0.22 for 2026.
- **Tax on a child's investment income (Form 8615)** on 2025 Form 1040 copies to mail, figured from a parent's taxable income.
- **A single filer someone else can claim**, such as a student, on 2025 and 2026 Form 1040 copies to mail, with the smaller standard deduction.
- **Extra social security tax** withheld by two or more employers, and money paid with an extension, on 2025 and 2026 Form 1040 copies to mail (Schedule 3 lines 10 and 11).
- **A second business** on a 2026 Form 1040 copy to mail, for the same owner or the other spouse.
- **Fix:** a 2026 joint return's Schedule SE showed both spouses' wages on line 8a. It now asks for the business owner's own.
- **Qualifying surviving spouse, children on Form 8332 and the 2025 home energy credit** (Form 5695) on a 2026 Form 1040 copy to mail.
- **Fix:** numbers and text too long for a box on an official form are no longer cut off. Form 5695 for 2026 would have shown only part of the social security number.
- **Rollovers, IRA gifts to charity, public safety officers' premiums and foreign accounts** on a 2026 Form 1040 copy to mail.
- **Section 199A dividends, a small foreign tax credit, capital gains on Schedules K-1 and a capital loss carried over from 2025** on a 2026 Form 1040 copy to mail.
- **Schedule K-1 income** from partnerships, S corporations, estates and trusts on a 2026 Form 1040 copy to mail: Schedule E Parts II and III, a partner's self-employment tax, the business deduction, and Form 7203 for S corporation distributions.
- **The owner's SEP contribution and health insurance** on a 2026 Form 1040 copy to mail.
- **Actual home office costs (Form 8829)** on a 2026 Schedule C copy to mail.
- **Fixed for 2026:** a Form 1040 copy to mail now asks whether IRA or pension money was taken out before age 59½, and adds the 10% tax (Schedule 2 line 5, Form 5329). Before, it didn't ask, so the tax could be missed. A 2026 return file saved with taxable IRA or pension money needs this answer before it prints.
- **IRA contributions that aren't deducted, partly taxed IRA withdrawals and Roth conversions (Form 8606)** on a 2026 Form 1040 copy to mail.
- **Traditional IRA deduction** on a 2026 Form 1040 copy to mail, with the 2026 limits.
- **Rental property (Schedule E, and Form 8582 when a loss is limited)** on a 2026 Form 1040 copy to mail, for up to three properties.
- **Direct deposit of a refund, IRS identity PINs, tax-exempt interest, prizes and other ordinary income, and the penalty on early
  withdrawal of savings** on a 2026 Form 1040 copy to mail.
- **Employer child care benefits (Form 2441 Part III)** on a 2026 Form 1040 copy to mail.
- **Income up to $250,000 on a joint return, and Additional Medicare Tax (Form 8959)**, on a 2026 Form 1040 copy to mail.
- **Home office by the simplified method** on a 2026 Schedule C copy to mail.
- **Health savings accounts (Form 8889)**, one for each spouse, on a 2026 Form 1040 copy to mail.
- **Tips, overtime and car loan interest (Schedule 1-A)** on a 2026 Form 1040 copy to mail, when they come from a W-2 or a car loan.
- **Retirement savings credit (Form 8880)** on a 2026 Form 1040 copy to mail.
- **Child and dependent care credit (Form 2441)** on a 2026 Form 1040 copy to mail, with the 2026 rates.
- **Stock, a car, other expenses and Forms 1099** on a 2026 Schedule C copy to mail (Parts III to V).
- **A business loss** on a 2026 Form 1040 copy to mail, with the loss carried on Form 8995. The copy now also asks for the business loss carried from 2025, which lowers the business deduction. Before, it was not asked, so the deduction could be too large.
- **Fixed:** a separate return now checks the box for spouses who lived apart for the last six months (2026, and the simple 2025 file), and line 6d when social security was received after a whole year apart (2025 and 2026). Both were left blank.
- **More than four dependents** on a 2026 Form 1040 copy to mail: up to ten, with the fifth and later ones on a statement page.
- **Mortgage interest over the debt limit** on a 2025 Form 1040 copy to mail is now figured by IRS Publication 936, by when each loan was taken out. Interest paid to the person who sold the home goes on Schedule A line 8b.
- **Donated goods** up to $5,000 (Schedule A line 12, with Form 8283 over $500) and **gambling losses** up to the winnings on a 2025 Form 1040 copy to mail.
- **HSA money over the limit** that stays in the account: Form 5329 Part VII and its 6% tax on a 2025 Form 1040 copy to mail.
- **Two health savings accounts** on a joint 2025 Form 1040 copy to mail: one Form 8889 for each spouse, with the family limit split as they choose.
- **Dependent care benefits (W-2 box 10)** on a 2025 Form 1040 copy to mail: Form 2441 Part III, and the smaller credit that is left.
- **Fixed for 2026:** a business loss carried over from last year now counts in the $1,000 test for the $400 minimum business deduction. Before, a return could get $400 it wasn't due.
- **Form 8995 for 2026:** the review set and a copy to mail both fill the official form. In the review set you enter each business for line 1, and the amounts must add up to line 2.
- **Inventory:** `scripts/coverage_inventory.py` writes `docs/COVERAGE_INVENTORY.md` and its table; `docs/source_search_2026.csv` records the searches for 22 missing files.
- **2026 entries** are saved in the client file, and a names screen fills the top of the printed 2026 Form 1040 set.
- **2026 Form 1120-H copy to mail** for a simple association return, on the official 2026 form. Marked UNVERIFIED until the IRS posts the 2026 instructions.
- **2026 Forms 1065 and 1120-S** can be typed on screens, with up to six owners, and print as a whole set.
- **2025 Form 1120-S copy to mail** for simple returns: page 1 receipts, payments, refund and item G, both addresses and the service center on each Schedule K-1, and a Section 199A statement and Schedule K-3 notice for each shareholder (`docs/FILING_COPIES.md`).
- **2025 Forms 4562 and 4797** are filled on the official pages from the equipment entered on a Form 1120 or 1120-S return, so those returns can be mailed (`taxora/business_attachments.py`).
- **2025 Form 1120-S** also prints Form 8825 (up to eight rentals) and Schedule D for direct sales.
- **2025 Form 1065 copy to mail** now carries Forms 4562, 4797, 8825 and Schedule D, filled from the entries. Form 1120 prints Schedule D. Form 8949 prints for all three business returns from a list of sales.
- **Fix:** the new Form 4562 for a Form 1120-S no longer adds section 179 to line 22.
- **2025 fix, affects 1.0.14 and earlier:** Form 1040 returns with itemized deductions added back 100 times their state and local taxes for the alternative minimum tax. Refigure those returns.
- **2025 Form 1040 copies to mail** also deduct student loan interest, teachers' classroom costs, early withdrawal penalties and fully deductible IRA contributions (Schedule 1).
- **2025 Form 1040 copies to mail** take up to three rental properties on Schedule E, and Form 8582 when a rental loss is limited or carried over. A building first rented in 2025 is depreciated on Form 4562.
- **2025 Form 1040 copies to mail** also depreciate a business vehicle first used in 2018 to 2024, and deduct new appliances for a rental.
- **2025 Form 1040 copies to mail** take the child care credit (Form 2441) and the education credits (Form 8863), with Schedule 3.
- **2025 Form 1040 copies to mail** deduct tips (from one job or several), overtime pay and interest on up to two car loans (Schedule 1-A).
- **2025 Form 1040 copies to mail** take the saver's credit (Form 8880) and one health savings account (Form 8889), with coverage for all or part of the year.
- **Early IRA and pension withdrawals** add the 10% tax, on Schedule 2 alone or with Form 5329 for each filer who has an exception.
- **Foreign bank and investment accounts** fill Part III of Schedule B, when they are small enough not to need Form 8938.
- **Marketplace health insurance** figures the premium tax credit or the amount to repay on Form 8962, for the whole year or month by month.
- **Home energy credits** for solar panels, batteries, insulation, doors, windows, heating and cooling print on Form 5695.
- **Foreign tax on interest and dividends**, up to $300 or $600 on a joint return, is credited on Schedule 3 without Form 1116.
- **IRA basis and Roth conversions** print on Form 8606, including nondeductible contributions and partly taxed withdrawals.
- **HSA money not spent on medical costs** is taxed, with the 20% additional tax on Schedule 2.
- **Household employees**, such as a nanny, are covered by Schedule H, for one state outside California.
- **A second business**, of the same owner or the other spouse, prints its own Schedule C and, when needed, Schedule SE.
- **Businesses with inventory** print the cost of goods sold in Part III of Schedule C.
- **Rollovers and charitable gifts paid by an IRA** are left out of income, with their boxes on Form 1040 lines 4c and 5c.
- **A child who lives with the other parent** can be claimed with that parent's signed Form 8332, and Taxora lists what to attach to the return.
- **Up to ten dependents**, with those past the fourth on a statement page.
- **Three or more children on a low income:** the refundable child tax credit prints Schedule 8812 Part II-B from W-2 boxes 4 and 6.
- **Head of household** now also works through a child the other parent claims, a parent, or another close relative. A child the other parent claims still counts for the earned income credit.
- **Partnership, S corporation and trust income** without losses prints on Schedule E page 2 and its capital gains on Schedule D, with Form 7203 for an S corporation distribution. A partner's self-employment earnings print on Schedule SE.
- **2025 Form 1040 copies to mail** take income up to $500,000, with the Additional Medicare Tax and net investment income tax (Forms 8959 and 8960).
- **The business deduction at higher incomes** prints on Form 8995-A, with Schedule A for a specified service business. Section 199A dividends (Form 1099-DIV box 5) now count, with or without a business.
- **A business vehicle whose use changed** since its first year is depreciated on this year's percentage when no special allowance or section 179 deduction was taken.
- **2025 Form 1040 copies to mail** take married filing separately and surviving spouse, unemployment pay, state refunds, winnings, prizes, tax-exempt interest and IRS identity PINs.
- **Windows app:** the Filing copies window can now type a 2025 Form 1040, with the same questions as the web and Android apps.
- **Typed form for a 2025 Form 1040 copy to mail** in the web and Android apps, instead of writing a JSON file. Blank questions are marked. Form 1120-S is now on the Filing copies list there too.
- **Fixed: losses on 2025 forms that print their own parentheses**, such as Form 8995 line 16 and Schedule D line 21, no longer show a minus sign inside them on printed copies.
- **2025 Form 1040 copy to mail** now takes Schedule B, up to ten dependents with Schedule 8812, head of household, filers 65 or over or blind (Schedule 1-A), pensions, IRA income, social security, itemized deductions (Schedule A) the earned income credit (Schedule EIC), stock and fund sales (Schedule D and Form 8949) and one sole proprietorship (Schedules C, SE, 1 and 2 and Form 8995), with depreciation of equipment and of a vehicle first used in 2025 (Form 4562), a home office (simplified method or Form 8829), and the owner's SEP and health insurance deductions. A refund can go to a bank account (lines 35b to 35d).
- **Aera import:** contra balances (accumulated depreciation, overdrafts, deficits) are accepted and listed for review.

## 1.0.14 (2026-12-30)
Filing copies you can mail, for simple returns, after you check and approve them: federal 1040, 1065, 1120, 1120-H, Mississippi 80-105, Louisiana IT-540 and any 2025 state form with a print map. New "Filing copies" window in the Windows app and screens in the web and Android app; the return is still a JSON file (state forms can be typed in the web app). Fixes four crashes found by a code audit. The full Android app is now named "Taxora".

**Before you use it**
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.
- 1120-S prints drafts only. 2026 has no filing copies. There is no e-filing.

## 1.0.13 (2026-12-30)
Tax year 2025 federal remains the supported scope. Tax year 2026 results are provisional. No complete return is filing-ready.

- **Form 8813 (2026):** built tax year 2026 from the pinned official Rev. December 2026 `f8813--2026.pdf` and `i8804--2026.pdf`, with an 8-field map, captions and `taxora/form8813.py` (`voucher`, `voucher_values`, `voucher_pdf`). Tax year 2025 remains blocked because only the 2026 revision is served.
- **Form 8980:** added a reviewed workpaper engine (`taxora/form8980.py`) from pinned Pub. 5346 and `f8980.pdf`, plus a labeled text review copy. The official PDF is XFA-only, so no flat official print exists. The column 8 sign reading is flagged for reviewer confirmation.
- **Forms 8985/8986:** added official XFA dataset fill (`taxora/xfa_fill.py`). Adobe Reader is required to display or print it; non-Adobe viewers show the placeholder, and no flattened official print exists.
- **Schedule R-1 (Form 706):** resolved the 40% reading from pinned `f706sr--2025.pdf` Part III line 9 (line 8 x 40%); `i706` page 52 is a drafting typo. Second-person review remains open.
- **Fixed-asset state schedules:** built a Pennsylvania 2025 PA Schedule C-2 workpaper from pinned PA-40 sources; other states, prior-year assets, listed property, dispositions and 2026 refuse. It is not a PA return.
- **Android signing:** web-wrapper release and publish workflows require owner secrets by default; added `scripts/create_android_keystore.sh`. Owner secrets are still absent. This release publishes `Taxora-web-1.0.13-DEBUG-SIGNED.apk` only through the explicit `allow_debug_signed_apk` override; it cannot update an owner-signed install in place.
- **2010-2017:** added Schedule D (ordinary gain/loss), Form 8615 (ordinary routes), and the main credits/EIC engine; wired Schedule D and Form 8615 screens. Credits remain engine-only. Schedule 1 did not exist for these years. Added 56 official pins (113 total).
- **Earlier 2026-12-30 work included:** Schedule P (Form 706) built and printable; Schedule M-3 (Form 1120-L) built and printable; 1065 K-2/K-3 official-page printing covers Parts V-XIII; caption fallback and audit fixes regenerated `docs/REFUSAL_AUDIT.md` (9,112 structured, 0 plain) and `docs/DIAGNOSTIC_EXACT_REVIEW.md`.
- **Published release:** `v1.0.13` includes `Taxora-1.0.13.exe`, `taxora-web-1.0.13.zip` and `Taxora-web-1.0.13-DEBUG-SIGNED.apk`; Pages is live at https://coolchan03.github.io/Taxora/. Windows run `52777824804` and publish run `52777824539` passed (build, Playwright phone/desktop, Android emulator, release upload, Pages). Native Android debug prerelease `android-debug-v1.0.13` exists from run `52777031058`. The web-wrapper APK is debug-signed and cannot update an owner-signed install in place.
- **Checks:** focused tests passed across the changed areas (338 passed / 84 subtests, 171 passed / 48 subtests, 23 passed / 9 subtests); `scripts/release_check.py`, `scripts/verify_irs_manifest.py` (334 PDFs), `scripts/check_historical_rule_years.py --check` (0 verified, 15 partial, 0 missing), `scripts/audit_refusals.py --check`, `compileall` and `git diff --check` passed. Not run here: full non-UI suite, real Windows/Tk window, browser e2e, Android build/device, owner-signed APK or real printer. No return is filing-ready.

## 1.0.12 (2026-12-29)
Tax year 2025 federal remains the supported scope. Tax year 2026 results are provisional. No complete return is filing-ready.

- **2025 niche sources and printing:** pinned available 2025 sources for Schedule M-3 (Form 1065) (`f1065sm3--2021.pdf`, `i1065sm3.pdf`), Schedule M-3 (Form 1120-PC) (`f1120pm3--2021.pdf`) and Publication 463 (2025). Moved the `i8986.pdf` pin to the served Rev. December 2026 instructions, which state they apply to the December 2024 Form 8986 (`f8986.pdf` unchanged). `scripts/verify_irs_manifest.py` now verifies all 333 pinned PDFs. Schedule M-3 (Form 1120-L) form is still not served (404 at every official path tried); its instructions are pinned. Form 8813 stays blocked; 706 Schedule P and 8980 stay deferred by the owner.
- **Schedule M-3 (Form 1120-F):** pages 2-4 table keys now use printed line/column keys; Part II/III detail rows, totals and Part I line 11 write back to the entry screen through Calculate. Page 1 line 10 stays in the `w6` input field.
- **Schedule R (Form 990):** the official Rev. December 2024 `f990sr.pdf` is a fillable AcroForm PDF; added a full 585-field map and official-field printer for Parts I-VI (and Part VII text). Rendered all 5 filled pages and checked the values. Forms 8985 and 8986 remain XFA-only labeled text review copies.
- **Form 1065 Schedules K-2/K-3:** added official-page printing for Parts V and VI (K-2 pages 10-11, K-3 pages 11-12). Parts VII-XIII remain unbuilt.
- **Fixed-asset ledger:** listed-property disposals for 2004-2024 placed-in-service property disposed in 2025 are now figured from pinned Pub 463, Pub 946, and the 2025 Form 4562/4797 instructions, including section 280F(b)(2) recapture and ADS current-year deduction. State schedules remain open.
- **Web draft and recovery fixes:** typed values update the automatic encrypted local draft even when Live preview is closed; Save/Calculate cancels the pending autosave so revision restore is not blocked; the recovery card shows beside the draft card; automatic draft/recovery snapshots store pending typing inside the encrypted payload and do not create saved revisions. `tests/test_web_recovery.py` (9 passed) and all Playwright suites passed in the 1.0.12 publish run. Release `v1.0.12` includes the Windows exe, web zip and a debug-signed web-wrapper APK; Pages deployed to https://coolchan03.github.io/Taxora/.
- **Historical years:** added the standalone 2010-2017 core Form 1040/Schedule B/C/SE engine and year data (`taxora/prior_years/pre2018/`), built from each year's pinned official PDFs, including generated tax tables, exemptions/phaseout, deductions, QDCGT thresholds and Schedule SE limits. It is not yet wired into the prior-year screens/printer or the historical audit. Earlier 2026-12-29 work also added 2024 Forms 709/709-NA, the 2020 unemployment exclusion, 2018-2021 Schedule D Tax Worksheet, standalone 2018-2023 NIIT, partial Pennsylvania 2024, and diagnostic class-level form defaults (`docs/REFUSAL_AUDIT.md`: 8,967 structured sites, 0 plain, 0 other custom).
- **Checks:** focused tests passed for the changed modules (including 227 tests in the combined niche/ledger/prior-year run, 77 ledger tests and 54 pre-2018 tests). Pre-existing failures remain in `test_field_map_generated.py` (2025 `1065x` key `p3:IV.1` and unknown-form/year check), `test_caption_quality.py`, `test_form_capabilities.py` and `test_year_2024_form8995a.py`. Full suite, real-window Tk/UI check, Android build/device check and Windows build were not run here. Android owner keystore/GitHub secrets remain absent; the web-wrapper APK is debug-signed when built without them. No return is filing-ready.

## Earlier 2026-12-29 work included in 1.0.12
- 2026 provisional continuation: final 2026 `i1040gi`, Schedule A, 8949, Schedule D instructions, 8995, 8995-A, 1120, 4562 and 4797 were still not posted when re-checked; no draft used or pinned. Built 2026 calculators flow into `form1040_from_data(tax_year=2026)`; Forms 3468/3800/8962 have marked provisional paths; Forms 1065/1120-S schedules and the 1120-H helper are calculated from the printed 2026 faces; 15 more 2026 maps and 37 screens; all 51 2026 states report `blocked_source`.
- Web/Android: automatic encrypted one-person draft resumes after reload or eviction; Android owner-signing preflight fails closed. Owner keystore secrets and real-device in-place checks remain open; full Windows parity is not claimed.
- Diagnostics: plain `ValueError` refusals are 0; legacy custom `*Error` classes inherit `DiagnosticError`; 698 class-default sites, 0 generic `Return` adapter sites, 694 lines still `n/a` and awaiting exact printed-line review (`docs/DIAGNOSTIC_EXACT_REVIEW.md`).
- Historical 2018-2024 additions: 2024 print maps/screens, 2024 Forms 709/709-NA, 2020 unemployment exclusion, 2018-2021 Schedule D Tax Worksheet, 2018-2023 NIIT calculator, partial Pennsylvania 2024 state workpaper. Deeper 2018-2023 rules, credits and business/state returns and other 2024 return types remain open.

## 1.0.11 (2026-12-28)

## 1.0.11 (2026-12-28)
Tax year 2025 federal remains the supported scope. No complete return is filing-ready. Tax year 2026 results are provisional.

- Resident preview: `python -m taxora.review_return` and `Workspace.review_resident` copy reviewed Form 1040 totals into one of 27 full-year resident state forms for 2025. Command line and library only; no screen offers it yet. See `docs/RESIDENT_LINKS.md`.
- 2026 (provisional): new SALT cap and phaseout, charity floor for ordinary cash gifts, gift deduction for non-itemizers, section 68 itemized limit (2/37) and the QBI minimum deduction. A 2026 Schedule A figured on a different AGI than the return is now refused.
- State drafts: stricter entry checks, and saved state drafts report review blockers in the diagnostics list. State entry requires a 2025 return.
- Linked review cases (command line only): K-1 issuer statements to owners, W-2 to state withholding, rental assets to passive losses, corporate NOL and capital loss rollforwards, and partial worksheets for Forms 1041, 706, 990, 1116, K-2/K-3 and state agreements. Internal review only. See `docs/EXPANDED_V7.md`, `docs/SUPPLEMENTS_V6.md`, `docs/OWNER_FLOW_V5.md` and `docs/REVIEW_LINKS_V4.md`.
- Mississippi, Delaware PIT-RES and Texas franchise line calculations extended. These are not reconciled to worked official returns.

## 1.0.10 (2026-12-25)
Tax year 2025 federal remains the supported scope. No complete return is filing-ready.

Changes from the 2026-12-24 audit (Phase A reliability fixes):

- Web spreadsheet entry: every insertion (Add row, Duplicate, Paste, Import CSV) checks the row limit before rows change (BUG-001). Duplicate warns that the copy is not reviewed (BUG-006). Undo and Redo cover add, duplicate, paste and delete (Ctrl+Z / Ctrl+Y) (BUG-007).
- Web spreadsheet entry: one ordered write queue with draft revisions. A slow reply never replaces newer typing; the server refuses a write from an older revision or a closed form (BUG-003).
- Web spreadsheet entry: Tab after the last cell goes straight to the lower detail editor; Shift+Tab before the first cell returns to the page controls; F2 opens the detail editor (BUG-002).
- Web entry screens: drafts are keyed by return and form with revisions; a slow save never deletes newer typing (BUG-008). A failed or obsolete preview update says "Preview unavailable" and keeps every entry (BUG-004). Section G joins the unsaved-change guard, and "Remove all" keeps entries if it fails (BUG-009).
- Web header shows the open return's tax year instead of a fixed year, and marks the return as a draft, not for filing (BUG-005, BUG-022).
- Web one-person return: clearer warning that the page keeps work in memory only (BUG-015). Save and Make PDF ask for unsaved Section G changes first.
- Windows desktop: the header shows client, year, return type, save state, preparer and "Draft, not for filing". Grid Duplicate and Undo delete respect the row limit; Redo (Ctrl+Y) added; duplicate warns about the unreviewed copy.
- Android: the native estimate app is now 1.0.10-debug (versionCode 10010); Settings states that clients are unencrypted and deleted by uninstalling. The web-wrapper APK takes version 1.0.10 from the package.
- Each entry screen shows a plain capability label: entry and print only, or calculate and print. No screen is labeled flows-into-return or validated (BUG-019).
- State workpapers show a coverage table for all 50 states and DC: switched off and unreviewed, or partial and unreviewed; never filing-ready (BUG-013).
- `docs/PARITY_MATRIX.md` lists each feature for Windows, web, Android web wrapper and Android estimate (BUG-016).
- A CI test stops new plain `ValueError` refusals in user-facing modules; existing sites stay at a recorded baseline (BUG-010, first guard).
- Web one-person save panel shows a backup status line and names a PDF as a draft review copy. The preview toggle and last form per return are remembered in this browser. Windows remembers the preview on/off choice and the window geometry in `workspace-settings.json` (BUG-015, BUG-022).
- Recovery failure tests: wrong password, corrupted or truncated backup, existing destination and stale save or autosave all keep the old client data intact (`tests/test_recovery_failures.py`) (BUG-021, automated part).
- Web one-person return: optional encrypted recovery copy in this browser (BUG-015). It is off until you turn it on and choose a recovery password. It is refreshed after each save and comes back after a reload only with that password. Starting or opening another return, or turning it off, deletes the copy. It is not a backup file.
- Web: read-only History list from the audit log on the open client and the one-person return, and a preparer name setting under More that is recorded in audit entries (BUG-016).
- Entry screens, the Calculate button and entry grids now refuse with a structured diagnostic that names the form or grid, the line, the reason and the exact fix (BUG-010). Every plain `ValueError` in the user-facing modules is now converted: `form_screens.py`, `form_calcs.py`, `workspace.py`, `entry_states.py`, `print_states.py`, `release_scope.py` and the web API modules are at 0; `entry_grids.py` keeps 3 in the amount parser, which the grid checker catches and shows as a note. A test keeps the lower baseline.
- Saved revisions can be listed and restored on the desktop Audit screen and in the web app (Clients open card and one-person Return page). A restore adds a new revision and keeps earlier ones (BUG-016).
- Prior-year opening record: the desktop Audit screen and web More > Prior-year opening accept a validated prior-year return package for the open client and keep it as an unposted opening record with its source digest. Replacing an existing record needs a separate confirmation. Nothing is written to current-year amounts; automatic proforma amounts are not built (BUG-020).
- Grid/detail split is remembered: the desktop grid screen saves its pane split in `workspace-settings.json`, and the web grid has a draggable, keyboard-operated handle saved in this browser.
- Remaining plain refusals outside the user-facing modules converted to structured diagnostics: storage, return store, return identity, migration, bonus depreciation, section 179 and year rules. Only the amount parser note in `entry_grids.py` (3) and the argument checks in `diagnostics.py` (4) stay plain. `docs/REFUSAL_AUDIT.md`: 7,471 sites (6,402 structured, 7 plain, 1,062 other custom errors) (BUG-010).
- 2026 Form 1040 now uses the final 2026 Schedule 2 and 3 form faces for the wired lines (Schedule 2 and 3 lines listed in `YEAR_2026_STATUS.md` Batch 5). Unsupported lines and Form 1040 lines that need the 2026 instructions still refuse. 2026 business forms on irs.gov are still the 2025 revision, so 2026 business return chains stay blocked (BUG-012, BUG-019).
- Filing states: `taxora/filing_state.py` records append-only evidence for draft, calculated, checked, reviewed, approved, filed and printed, plus not_submitted, transmitted, accepted and rejected e-file statuses. Only an external authorized acknowledgment can mark a return accepted or filed; `submit_efile` always refuses. The readiness report shows the state and that e-filing is not available (`docs/EFILING.md`) (BUG-022).
- Fixed-asset ledger (2025): `taxora/fixed_asset_ledger.py` figures Form 4562 lines 14/17 and Form 4797 lines 6/13 from a reviewed asset inventory for MACRS GDS 3-20 year property, with disposition fractions, prior and book depreciation and recapture. Entry grids now use disposal fields and prior depreciation, W-2 box 12 codes A/B/M/N and K, and excess Social Security (BUG-011). Open: rental and K-1 passive loss limits, state/local boxes, ADS, mid-month property, listed-property and section 179 Part I limits.
- Storage v2 in the desktop app (opt-in): open one schema-v2 return or save a separate verified v2 copy from the Audit screen. Synthetic data only, unencrypted, no automatic cutover, no restore of a v2 client file; the web app does not open v2 files (BUG-020).
- Second-person sign-off sheets: `docs/CAPTION_REVIEW.md` with `docs/caption_review_sheet.csv` (all 6,250 hand-written captions) and `docs/STATE_REVIEW.md` (all 51 jurisdictions, LA partial unreviewed). Both show zero reviews; a second person still must review (BUG-013, BUG-018).
- Android: owner-keystore signing from repository secrets, version overrides, instrumentation seed/verify tests, `scripts/android_upgrade_test.sh` and a CI `upgrade` job for an in-place 10009 to 10010 update. Not run in the build container; the owner key and a real-device check are still needed (BUG-014).
- Part IV workpapers: `taxora/book_to_tax_workpaper.py` ties a validated Aera line-mapping proposal through tax-only adjustments to tax lines and prints a plain-text workpaper (review only, never posts). `docs/DOCUMENT_INTAKE.md` states the OCR and document-intake limits; real OCR is untested.
- Provisional 2026 placeholders (owner direction 2026-12-25): where final 2026 sources are still missing on irs.gov, 2026 now uses the 2025 version and marks the result to change later. `taxora/provisional_2026.py` adds the registry and marking helper; every affected 2026 result carries `provisional_2026: True`, `provisional_sources`, `change_later`, `unverified` (`PROVISIONAL 2026 - USES 2025 SOURCES; CHANGE WHEN FINAL 2026 SOURCES POST`), `rules_tax_year: 2025`, `can_file: False` and `can_efile: False`. Covered: Schedule A (`f1040sa`), Form 8995-A and QBI (`f8995a`), instruction-dependent Schedule 2/3 lines (`i1040gi`), Form 1120 calculation chain and Schedule J (`f1120`), fixed-asset ledger Form 4562/4797 (`f4562`, `f4797`), Form 4797 (`f4797`) and Form 8949 (`f8949`). The 2026 Form 1040 print cover shows a provisional line. No draft was used, no 2026 rule value or SHA-256 pin was added, and 2026 Form 1120 PDF/return/print sets, Form 1120-S/1065, other unsupported Schedule 2/3 lines, 2026 states and e-filing remain refused or absent. Change-later checklist: `docs/PROVISIONAL_2026.md`; status: `YEAR_2026_STATUS.md` Batch 7 (BUG-012, BUG-019). `docs/REFUSAL_AUDIT.md` regenerated: 7,473 sites (6,404 structured, 7 plain, 1,062 other). Focused verification (2026-12-25): `py_compile`, `scripts/audit_refusals.py --check`, `scripts/release_check.py` and `git diff --check` passed; focused pytest run 287 passed, 2 skipped, 9 subtests passed (all 2026 test modules plus the affected Schedule A, Form 8995-A, Form 1120 chain, fixed-asset ledger, Form 4797, Form 8949, refusal ratchet and audit documents tests). Full suite, browser e2e, Android/Windows builds, real OCR and e-filing were not run.
- No final 2026 tax calculation rules were invented or pinned; state packages stay off. E-filing and filing-ready returns are still not provided.
- Still open from the audit: 2026 business return breadth (BUG-012, BUG-019), state package review (BUG-013), Android owner signing secrets and real-device checks (BUG-014), remaining desktop/web parity (BUG-016), Windows screen-reader and DPI device checks (BUG-017), caption review (BUG-018), storage-v2 automatic cutover/proforma amounts (BUG-020), recovery testing on real devices (BUG-021), remaining unused grid fields (BUG-011), e-filing transport (BUG-022) and complete Part IV workpapers. See `KNOWN_ISSUES.md`.
- Verification (2026-12-25, build container): earlier 1.0.10 batches passed `node --check` on changed web scripts, `py_compile` on changed Python files, 59 tests and 1 skip; later batches passed `py_compile`, `bash -n scripts/android_upgrade_test.sh`, `scripts/audit_refusals.py --check`, `scripts/caption_review_sheet.py --check`, `scripts/state_review_sheet.py --check`, `scripts/release_check.py` and `git diff --check`, plus a focused pytest run of 295 passed, 3 skipped and 170 subtests passed (refusal ratchet and audit, book-to-tax workpaper, review sheets, audit documents, state coverage, 2026 Schedule 2/3, filing states, fixed-asset ledger, entry-grid wiring, workspace storage v2, workspace and history, storage, return store/identity/migration, bonus depreciation, section 179, Aera mapping, tax-only adjustments, balance check and Form 6765 Section G). Not run there: the browser end-to-end suite, Tk grid tests (no tkinter), Android builds and the new `upgrade` emulator job (no Android SDK), the Windows exe build, and `tests/test_document_intake.py` (needs pymupdf, not installed). The workflow YAML was not machine-parsed (no YAML parser in the container). Run the CI workflows before tagging or publishing.

## 1.0.9 (2026-12-24)
Tax year 2025 federal remains the supported scope.

- Web: made for one person. Choose the tax year and return type and start, with no client number or password. Save downloads your file, with a password only if you want one, and can make the PDF. Nothing is kept in the browser.
- Windows and Android: no change in behaviour.

## 1.0.8 (2026-12-24)
Tax year 2025 federal remains the supported scope.

- Web: spreadsheet entry and live preview of the draft form pages.
- Android: pages stay clear of camera cutouts.
- More state and local calculations and printing, including business, fiduciary, part-year and nonresident returns in several states. State returns stay switched off and unreviewed.
- State print: a ratio of exactly 1.000 keeps its decimals.

## 1.0.7 (2026-12-23)
Tax year 2025 federal remains the supported scope.

- Security (Android): the 1.0.6 APK was debuggable, so someone with the unlocked phone and a USB cable could read an open client. Fixed; replace 1.0.6.
- Windows entry: spreadsheet area for W-2, 1099-R, stock and asset sales, 1099-INT, 1099-DIV, 1099-NEC, K-1s, dependents, rentals and depreciation assets.
- Windows: live preview of the draft form pages beside the entry screen.
- Windows: Ctrl+O and Ctrl+F work; a client can be selected from the keyboard; captions are no longer cut off.
- Android: Back returns to the previous screen.
- 21 more supporting 2025 forms can be entered and printed (no calculation from those screens yet).
- More 2026 calculations. More state schedules, credits, nonresident returns and printing (states stay switched off).
- Each build is now started and driven on Windows and on an Android emulator before release.

What is missing and why: `docs/WHAT_IS_MISSING.md`.

## 1.0.6 (2026-12-23)
First web and Android builds. Tax year 2025 federal remains the supported scope.

- Web app: runs the same engine in your browser; client data stays on the device, password-encrypted.
- Android app: the web app packaged, with no network permission. Never yet run on a phone or emulator.
- Neither has every Windows feature: `docs/WEB_AND_ANDROID.md`.
- Corporate packages with balance-sheet schedules, password change and removal, Form 6765 Section G screen.
- State entry screens, printing for 19 states, some part-year and nonresident returns (switched off).
- More 2026 calculations, printing and screens (review copies only).

What is missing and why: `docs/WHAT_IS_MISSING.md`.

## 1.0.5 (2026-12-22)
**Fixes 1.0.4, which could not open:** it loaded a library the exe did not include. Do not use 1.0.4.

Tax year 2025 federal remains the supported scope. Everything below is partial or unverified unless `docs/WHAT_IS_MISSING.md` says otherwise.

- Scanned pages can be read by a local vision model; values are drafts you approve.
- 63 niche 2025 forms gained entry screens and official-PDF printing; many more calculate.
- 2026: Schedule D gains, Schedule 1-A, Schedule 3-A (from an IRS draft, unverified), more printing.
- 2024 schedules and capital path; 2018-2023 Form 1040 core (no screens or printing).
- State packages, switched off (`TAXORA_STATES=1`); MI, KY, VT, ME, RI, UT use unverified third-party copies.

What is missing and why: `docs/WHAT_IS_MISSING.md`.

Not verified: no screen-by-screen check on Windows; the exe is unsigned.

## 1.0.4 (2026-12-22)
Tax year 2025 federal remains the supported scope. State packages stay inactive unless `TAXORA_STATES=1`.

### Changes since 1.0.3
- Guided fix messages for workpaper errors.
- Encryption hardening, password screen, encrypted client backup and restore.
- Document intake with draft staging; approved values go into Form 1040 lines 1a, 25a, 2b, 3b and Schedule C lines.
- Local MCP server for an AI assistant: read and propose drafts only. Not tested with Atlas's own client.
- 2026 Form 1040 prints as a review copy, not for filing.
- More 2025 niche form calculations (many are not printed or assembled into a return).
- More state work, gated and unsupported.

### Verification
- Full test suite: 5,684 passed; one local reference-manifest check fails in the build container.

### Not verified
- No screen-by-screen check on Windows. The exe is unsigned.
- Real OCR, a local model and Atlas connection are untested.
- Preparer judgment calls in `KNOWN_ISSUES.md` remain open for review.
- Forms 8867, 5472, 8858 and 8938 use 2026 revision copies for 2025 and are marked unverified.

## 1.0.3 (2026-12-22)
Version 1.0.3 is the v1.0 release: tax year 2025, federal only. It is a patch on 1.0.2 and keeps the same scope. State packages stay inactive unless `TAXORA_STATES=1`.

### Changes in 1.0.3
- Judgment calls applied: Virginia 760 uses the rate schedule; Tennessee FAE 170 counts a partial $100 unit as a full unit; Form 6765 uses the December 2024 revision; Form 8829 rounds to whole dollars; Mississippi 84-401 is unchanged.
- Forms 8867, 5472, 8858 and 8938 have no published 2025 revision. They compute from the 2026 reference copies, and every result that uses them is marked unverified (text previews, unverified keys, and a warning cover page in the printed set).
- Print set: page numbers in the manifest; opt-in duplex order with blank filler pages.
- Printed captions for 491 more numbered 2025 fields; 673 numbered fields still show generic "Line N" captions.
- Form 1041: Schedule A wiring, Form 172 Parts I and II (80% limit), Form 172 line 15b on page 1, ESBT S-portion qualified dividends, Schedule I line 14b, and ESBT S-portion NIIT.
- Form 1040 income path: Schedule 1 line 15 comes from the Schedule SE result when supplied; hand-entered line 15 is refused.
- Form 1040-NR: Schedule NEC 183-day count from Schedule OI; Schedule P Part I and pairing.
- Form 1065: preparer block filled from the return's preparer input; a missing preparer refuses; Schedule B 4a/4b answers refuse (the 2025 form has no 4a/4b statement).
- Form 6765: Section G map for pages 3-4 (computation not built; Section G values refuse).
- Form 1120-H: diagnostic lines 26a-26e route to entry-screen fields.
- Form 1120 Schedule M-3: the pinned 2025 revision is December 2019 (confirmed against the 2025 instructions).
- 2026: Form 8889 computed; Form 8995-A and Schedule A fail closed until the 2026 forms are pinned.
- Guided refusals converted for the v1.0 return paths; refusal audit regenerated.

### Verification
- Full suite on the release commit: failures are environmental only (state gate off in v1.0, tkinter missing in the build container, and gitignored PDFs absent from the test worktrees). Run with `TAXORA_STATES=1` the state tests pass.
- `scripts/release_check.py` and `tests/test_version.py` must pass before tagging.
- Windows workflow: builds the unsigned `Taxora-1.0.3.exe`, smoke-tests `--version`, and attaches it to the release.

### Not verified
- No real-window click-through on Windows. The Windows startup test and screen review are owner steps (`docs/WINDOWS_TEST_CHECKLIST.md`).
- Code signing is not configured; the exe is unsigned.
- Judgment calls remain open for preparer review (`docs/DECISIONS_V1.md`).
- Forms 8867, 5472, 8858 and 8938 use 2026 revision copies for 2025 and must not be relied on until the IRS publishes 2025 versions.
- Form 6765 Section G is not computed.

# Taxora 1.0.2 release notes

## 1.0.2 (2026-12-21)
Version 1.0.2 adds the Track 2-6 reference and print fixes, PR #6 (Form 1041 Schedule A and K-1 charitable deductions) and PR #7 (Form 990, 990-EZ and 990-T core) content, Form 1040-NR Schedule A line 1b phase-down, Georgia Form 500 other-state credit and Schedule 1 wiring, Form 1041 Schedule B derivation, and Form 1120 Schedule C/K printing. It bumps the version and installer spec to 1.0.2. Full suite: 4,988 passed, 0 failed, 19 skipped, 2,173 subtests. Judgment calls listed in `docs/DECISIONS_V1.md` remain unverified. The Windows exe is built by GitHub Actions; Android is not built or published.


## 1.0.1 (2026-12-19)
Version 1.0.1 adds 2026 Schedule EIC filer/child tests (`taxora/schedule_eic_2026.py`) and 2026 Form 6251 AMT (`amt_2026`, with 50% exemption phase-out, 2026 thresholds and Part III amounts) to `form1040_from_data(tax_year=2026)`, with the AMT routed to Schedule 2 line 2. MFS Form 6251 line 4 above $640,200 is refused until the 2026 instructions are posted. It also bumps the Windows build and installer spec to 1.0.1. The Windows installer build is run by GitHub Actions; it is not built or run in this environment.

## 1.0.0 (2026-12-19)
Version 1.0.0 carries the 0.8.0 draft work plus the 2026-12-19 remaining-work pass (Form 6765 map, Form 4562 Part VI and Section C, full 1120-S K-1 allocation, Form 4797 section 291, autosave and revision restore, and print/state updates). It also includes the UI/UX and release audit fixes: QSS QBI thresholds for 2024/2025, the 2026 coverage registry entries, the workspace theme/shortcut/search/autosave/close-guard polish, and refreshed synthetic K-1 fixtures. The Windows installer build is run by GitHub Actions; it is not built or run in this environment.

## 0.8.0 (2026-12-18)
Draft for review, not filing-ready. Merges the 2025 v1 work to `main`: 1040, 1065, 1120 and 1120-S calculation chains and
schedules, hand-captioned entry screens for every mapped form, PDF printing on the official forms (government, client and
preparer copies), per-partner and per-shareholder K-1 printing, Form 4562 later recovery years, the blank-form library,
and a GitHub Actions build of the Windows exe. The app no longer requires the D: or P: drive. What is left is listed in
`REMAINING_WORK.md`.

## 0.1.0

Foundation release. Version is defined once in `taxora/__version__.py`.

- Deterministic tax calculation foundation with exact decimal money.
- Import validation, audit history, and diagnostics modules.
- Windows launcher `Launch_Taxora.cmd` reads the version from `taxora/__version__.py`.
- Installer spec `packaging/taxora-0.1.0.spec` (PyInstaller). Not built or run in this release.
