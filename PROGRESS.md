# Taxora progress

## 2027-01-02: land exchanges on mailed Forms 1040

- 2025 and 2026 copies take `land_exchange` (Form 8824). Hand check: land that cost 40,000 goes for land worth 90,000 and 12,000 of cash, with 2,000
  of costs: 10,000 is taxed, 50,000 is put off and the new land's basis is 40,000.
- **Fixed:** Form 8824 line 15 now sets cash paid and other property given up against the debt the other party took over. Two new tests failed before
  the fix; the instructions' own example gives the same answer as before.
- **Checked:** Form 8824 and Schedule D were looked at for both years, and the questions on a phone-size screen.

## 2027-01-02: farm losses on mailed Forms 1040

- 2025 and 2026 copies take a farm loss of up to 200,000 with all of the investment at risk. Hand check: 10,000 of crops less 20,500 of costs takes
  10,500 off 60,000 of wages, no Schedule SE prints, and Form 8995 carries 10,500 to next year.
- **Checked:** Schedule F and Form 8995 were looked at for both years, and the questions on a phone-size screen.

## 2027-01-02: crop-share farm rentals on mailed Forms 1040

- 2025 and 2026 copies take `farm_rental`: Form 4835, Schedule E lines 40 to 42 and Schedule 1 line 5. Hand check: 23,000 of income less 5,000
  of costs adds 18,000 to 60,000 of wages, with no self-employment tax.
- **Fixed:** the Form 4835 calculators left out line 4a, and for 2026 line 19c. The new tests failed before the fix.
- The 2026 field map gained the ID number, line A and the names on lines 30a to 30g.
- **Checked:** Form 4835 with every taken line filled and Schedule E were looked at for both years, and the questions on a phone-size screen.

## 2027-01-02: installment sales on mailed 2026 Forms 1040

- 2026 copies take `installment_sales` too, on the 2026 Form 6252 and Schedule D. Hand check: the same 8,000 gain beside 60,000 of wages adds
  367.50, because 2,450 of it is over the 0% limit.
- **Fixed:** the 2026 engine dropped Schedule D lines 4 and 11 when they were entered directly. The new test fails without the fix.
- **Checked:** Form 1040 page 1, Schedule D and two Forms 6252 were looked at, and the 2026 questions on a phone-size screen.

## 2027-01-02: installment sales on mailed 2025 Forms 1040

- 2025 copies print Form 6252 for each sale (`installment_sales`) and Schedule D line 4 or 11. Hand check: land sold in 2024 for 100,000 with 20,000
  of basis and costs taxes 80% of a 10,000 payment; with 60,000 of wages the tax is 5,660.
- Only page 1 of Form 6252 is mailed. Its other three pages are instructions.
- **Checked:** two Forms 6252 and Schedule D were looked at, and the questions on a phone-size screen.

## 2027-01-02: a warning about the underpayment penalty

- **Gap found:** a mailed Form 1040 could show a large balance due without a word about the penalty the IRS may bill. Drafts and copies for 2025 and
  2026 now say so, in both apps, from lines 4 to 9 of Form 2210 and 26 USC 6654. Taxora still doesn't figure the penalty.

## 2027-01-02: a child's interest and dividends on a parent's mailed 2025 Form 1040

- 2025 copies print Form 8814 for each child (`child_income`), Schedule 1 line 8z and box 1 of Form 1040 line 16. Hand check: 3,500 adds 800 of
  income, taxed 96 at 12%, and 135.
- **Checked:** Form 1040 page 2, Schedule 1 and two Forms 8814 were looked at, and the questions on a phone-size screen.

## 2027-01-02: the adoption credit on mailed 2025 Forms 1040

- 2025 copies print Form 8839 (`adoption`), with Form 1040 line 30 and Schedule 3 line 6c. Hand check: a joint return with two other children,
  7,746 of tax and 17,280 of expenses gets 5,000 back, uses 6,746 and keeps 1,000 of the child tax credit (Worksheet B).
- **2026 is blocked:** its instructions (December 3, 2026) ask for Schedule 3-A, which the IRS has not posted.
- **Checked:** Form 8839, Schedule 3 and Form 1040 page 2 were looked at, and the questions on a phone-size screen.

## 2027-01-02: wages with no social security tax withheld, on mailed Forms 1040

- 2025 and 2026 copies take them (`uncollected_tax_wages`): Form 8919 for each person, Form 1040 line 1g and Schedule 2 (lines 6 and 7 for
  2025, 16b for 2026). Hand check: 10,000 of pay owes 620 and 145, which is 765.
- **Found by looking at the page:** the 2026 form cut the last letter of a long firm name. Names that wide are now refused.
- **Checked:** Form 1040, Schedule 2 and Form 8919 were looked at for both years, and both entry forms on a phone-size screen.

## 2027-01-02: tips not reported to an employer, on mailed Forms 1040

- 2025 and 2026 copies take them (`unreported_tips`): Form 4137 for each person, Form 1040 line 1c and Schedule 2 (line 5 for 2025, 16a for 2026).
  Hand check: 3,000 unreported, 100 of it from months under $20, owes 7.65% of 2,900, which is 221.85.
- **Checked:** Form 1040 page 1, Schedule 2 and Form 4137 were looked at for both years, and both entry forms on a phone-size screen.

## 2027-01-02: farms on mailed Forms 1040, and a missed Medicare tax

- 2025 and 2026 copies take one cash-method farm with a profit (`farm`): Schedule F, Schedule SE line 1a, Schedule 1 line 6 and Form 8995. Hand
  check: 65,000 of income less 20,500 of costs is 44,500, with 6,287.65 of self-employment tax.
- **Fixed, 2026 files and older 2025 files:** Form 8959 was asked for only when W-2 pay alone passed the limit. Pay and self-employment earnings share it, so a business or
  partnership return could miss the 0.9% tax. 195,000 of pay with a 10,000 profit now asks for the form and adds 38.12. Released 1.0.22
  leaves it out for both years (`KNOWN_ISSUES.md`). The full 2025 form was right already.
- **Checked:** Schedules 1, F and SE and Form 8995 were looked at for both years, and both entry forms on a phone-size screen.

## 2027-01-02: Form 8615 on mailed 2025 Forms 1040

- A 2025 copy prints Form 8615, tax on a child's investment income, from a parent's figures (`claimed_by_another.parent`). Hand check: 5,000 of
  wages, 10,000 of interest and parents with 150,000 taxable gives 1,832 on line 18 instead of 958.
- **Found by looking at the page:** line 12b's box holds four digits and cut six to ".0000". The line is now rounded to four places.
- **Corrected:** the entry below first cited a pinned 2026 Form 8615. That file is the 2025 form, so 2026 copies still refuse this tax.
- **Checked:** Form 8615 and Form 1040 page 2 were looked at. Line 1 and the choice of parent follow a stored web copy of the instructions.

## 2027-01-02: filers someone else can claim, on mailed Forms 1040

- 2025 and 2026 copies take a single filer who is someone's dependent, such as a student (`claimed_by_another`). Hand check: 8,000 of wages and
  1,000 of interest gets a deduction of 8,450. More than $2,700 of unearned income is refused unless Form 8615 is ruled out.
- **Checked:** Form 1040 page 2 was looked at for both years. The $1,350, $450 and $2,700 were read on pinned IRS forms for 2025, and for 2026 in
  a stored copy of Rev. Proc. 2025-32.

## 2027-01-02: extra social security and extension payments on mailed Forms 1040

- 2025 and 2026 copies take social security tax withheld over the yearly most by two or more employers (Schedule 3 line 11), each spouse alone,
  and money paid with Form 4868 (line 10). Hand check: 6,200 and 5,580 is 11,780, which is 861.80 over for 2025 and 341 for 2026.
- **Checked:** Schedule 3 and Form 1040 page 2 were looked at for both years.

## 2027-01-02: a second business on a mailed 2026 Form 1040

- A 2026 copy takes `second_business`. Hand check: 39,000 and 11,000 for one owner owes what a single 50,000 does; for two spouses the
  Schedules SE are 5,510.53 and 1,554.25.
- **Fix:** on a joint return, Schedule SE line 8a printed both spouses' wages for the business owner. The owner's own social security wages are
  now asked, which also lets wages and profit pass $184,500.
- **Checked:** the second Schedule C, both Schedules SE and Form 8995 were looked at.

## 2027-01-02: surviving spouse, Form 8332 and the 2025 home energy credit on a mailed 2026 Form 1040

- A 2026 copy takes the filing status qualifying surviving spouse, children released to or by the other parent (Form 8332), and the home
  energy credit carried over from 2025 (Form 5695, Schedule 3 line 5a). Hand check: 90,000 of wages less 32,200 is 57,800, and the joint tax is 6,443.
- **Fix in the shared PDF filler:** Form 5695 cut "000-00-0001" down to "000-00-00", because its box holds nine digits. A number now loses its
  dashes in such a box, and other text that would be cut off is refused, on every form.
- **Checked:** Form 1040 page 1 for both statuses, Schedule 3 and Form 5695 were looked at.

## 2027-01-02: rollovers, IRA gifts and foreign accounts on a mailed 2026 Form 1040

- A 2026 copy takes the three entries of `individual_rollovers` (lines 4c and 5c, with the 2026 limit of $111,000 for gifts) and
  `foreign_accounts` (Schedule B Part III). A rollover stays out of Form 8606.
- **Checked:** Form 1040 page 1, Schedule B and the phone screen were looked at.

## 2027-01-02: dividend credits and capital loss carryovers on a mailed 2026 Form 1040

- A 2026 copy now takes section 199A dividends (Form 8995 line 6), foreign tax up to $300 or $600 (Schedule 3 line 1), capital gains on
  Schedules K-1 and a capital loss carried over from 2025 (Schedule D lines 5, 6, 12 and 14). Hand check: 1,000 of section 199A dividends
  lowers income by 200. Form 6251 line 10 subtracts the foreign tax credit.
- **Checked:** Schedule 3, Schedule D, Schedule E and Form 8995 were looked at with a return that has all of them.

## 2027-01-02: Schedule K-1 income on a mailed 2026 Form 1040

- **`individual_k1_2026`** adds Schedule E Parts II and III, a partner's Schedule SE, the Form 8995 rows and Form 7203. Hand checks: 60,000
  of wages and 20,000 from an S corporation owes 7,896, and a partner with 50,000 owes the same as a sole proprietor with 50,000.
- **Source:** Form 7203 isn't revised each year. The manifest has a new list, `current_revisions`, for a form like that, with the evidence
  that the older revision is still current.
- **Checked:** every new Schedule E box was filled with its own key and looked at. Schedule E pages 2 and 3, Schedule SE, Forms 8995 and
  7203 and the phone screen were looked at with a return's figures.

## 2027-01-02: SEP contributions and health insurance on a mailed 2026 Form 1040

- A 2026 business now takes the owner's SEP contribution (Schedule 1 line 16) and health insurance (line 17). Hand check: 60,000 of
  profit less 4,238.87, 5,000 and 6,000 is 44,761.13, which is also the income the business deduction starts from.
- **Checked:** Schedule 1 page 2 and Form 8995 were looked at, and the phone screen doesn't scroll sideways.

## 2027-01-02: actual home office costs on a mailed 2026 Form 1040

- **`individual_home.actual`** now takes 2026 and fills Form 8829, with what can't be used carried to 2027. Hand check: a tenth of 20,500
  of costs, 300 of direct repairs and 615 of depreciation is 2,965.
- **Checked:** Schedule C page 1, Form 8829 and the phone screen were looked at.

## 2027-01-02: the tax on early withdrawals on a mailed 2026 Form 1040

- **Fixed:** a 2026 copy with taxable IRA or pension money didn't ask about withdrawals before age 59½, so the 10% tax could be missed. It
  now needs `no_early_withdrawals`, or the `early_withdrawals` entry, unless every filer was 65 or older.
- **`individual_early.figure_2026`** adds Schedule 2 line 5 and Form 5329 Part I. Hand check: 10,000 taken early owes 1,000, or 600 when
  4,000 has an exception.
- **Checked:** Schedule 2 page 1, Form 5329 page 1 and the phone screen were looked at.

## 2027-01-02: Form 8606 on a mailed 2026 Form 1040

- **`individual_ira_basis.figure_2026`** adds IRA contributions that aren't deducted, partly taxed withdrawals and Roth conversions, with a
  form for each spouse. Hand check: 6,000 of basis in 30,000 makes 6,400 of an 8,000 withdrawal and conversion taxable.
- **Checked:** both pages of Form 8606 and the phone screen were looked at. A blank amount on the fill-in form is refused, not read as zero.

## 2027-01-02: traditional IRA contributions on a mailed 2026 Form 1040

- **`individual_ira_2026`** fills Schedule 1 line 20, with the 2026 limits from IRS Notice 2025-67 (read as a stored web copy). Hand
  checks: 7,500 on 60,000 of wages makes the tax 4,123; with a plan at work, 86,000 of income allows 3,750.
- **Checked:** Form 1040 page 1, Schedule 1 page 2 and the phone screen were looked at.

## 2027-01-02: rental property on a mailed 2026 Form 1040

- **`individual_rental_2026`** adds up to three properties on Schedule E, with Form 8582 when the loss has to be limited. Hand checks:
  4,000 of rent after expenses makes the tax 5,503 on 60,000 of wages. A 26,500 loss with 120,000 of other income is held to 15,000.
- The 2026 Instructions for Schedule E (Nov 19, 2026) and for Form 8582 were read as stored web copies. Anything first depreciated in
  2026 is refused, because the 2026 Form 4562 is not on hand.
- **Checked:** Schedule E pages 1 and 2, Form 8582 pages 1 and 2, and the phone screen were looked at.

## 2027-01-02: direct deposit and other ordinary income on a mailed 2026 Form 1040

- A 2026 copy now takes direct deposit, IRS identity PINs, tax-exempt interest, other ordinary income on Schedule 1, and the penalty on
  early withdrawal of savings. Hand check: 50,000 of wages, 1,050 of other income and a 100 penalty leave 34,850, and the tax is 3,937.
- **Checked:** Form 1040 page 2, Schedule 1 and the phone screen were looked at.

## 2027-01-02: employer child care benefits on a mailed 2026 Form 1040

- **`individual_care_2026`** fills Form 2441 Part III. Hand check: 5,000 of benefits leaves 1,000 of the 6,000 limit, and 35% is 350.
- **Checked:** both pages of Form 2441, with the line 22 boxes now mapped, and the phone screen were looked at.

## 2027-01-02: Additional Medicare Tax on a mailed 2026 Form 1040

- **`individual_high_income.figure_2026`** adds Form 8959 and raises the joint income limit to $250,000. Hand check: 260,000 of Medicare
  wages on a joint return is 10,000 over the limit, which is 90 of tax; 270 was withheld.
- **Checked:** Form 8959, Schedule 2 and the phone screen were looked at. Form 8960 waits for the 2026 PDF.

## 2027-01-02: a home office on a mailed 2026 Schedule C

- **`individual_simple_business`** takes the simplified home office method for 2026. The 2026 Instructions for Schedule C (Dec 1, 2026),
  read as a stored web copy, keep $5 a square foot, 300 square feet and the same worksheet. Hand check: 200 square feet is 1,000.
- **Checked:** Schedule C page 1 and the phone screen were looked at.

## 2027-01-02: health savings accounts on a mailed 2026 Form 1040

- **`individual_filing_savings.hsas`** now takes 2026 accounts, one for each spouse. Hand check: 60,000 of wages less 4,000 and 16,100
  leaves 39,900, and the tax is 4,543. Money spent on other things adds income and 20%, on Schedule 2 line 13c.
- **Checked:** Schedules 1 and 2, Form 8889 and the phone screen were looked at.

## 2027-01-02: tips, overtime and car loan interest on a mailed 2026 Form 1040

- **`individual_additional_2026`** checks the entries and fills Schedule 1-A Parts II to VI. Hand check: 60,000 of wages less 16,100
  and 10,000 leaves 33,900, and the tax is 3,823, the same as on 50,000 of wages alone.
- **Checked:** all three pages of the 2026 Schedule 1-A were filled with line labels and looked at, then a sample return and the
  phone screen. The 2026 instructions are not posted, so the facts asked follow the 2025 rules.

## 2027-01-02: the retirement savings credit on a mailed 2026 Form 1040

- **`individual_filing_savings.saver`** now figures Form 8880 for 2026 too, after the child care and education credits. Hand check: 2,500 put in stops at 2,000, and 10% at 38,000 of single income is 200.
- **Checked:** the filled Form 8880 and the phone screen were looked at.

## 2027-01-02: the child care credit on a mailed 2026 Form 1040

- **`taxora/individual_care_2026.py`** fills Form 2441 Parts I and II and Schedule 3 line 2. Hand check: 7,500 of costs stops at 6,000, and 35% at 95,000 of joint income is 2,100; the 4,400 child tax credit then leaves 543 of the 7,043 tax.
- **`pdf_fill.Rows`** draws text on the printed rows of one tall box. Looking at the first page showed the provider's address running through the printed lines; the same fix now places the seller's name and address on the 2025 Schedule A.
- **Checked:** Form 2441, Schedule 3 and the 2025 Schedule A were looked at.

## 2027-01-02: Schedule C Parts III to V on a mailed 2026 Form 1040

- **Stock, a vehicle, up to nine other expenses and the Forms 1099 answers** print on the 2026 Schedule C, with the checks the 2025 copy already uses. Hand check: 82,000 of sales less 20,000 of goods, 1,725 of listed costs and 275 of other costs is 60,000.
- **Checked:** both filled pages were looked at.

## 2027-01-02: a business loss on a mailed 2026 Form 1040

- **`individual_simple_business`** takes a loss of up to $200,000 that is all at risk and not more than the other income. A 2026 file with a business now has to give `qbi_loss_from_2025`; without it the copy is refused, because the loss was silently taken as zero. Hand check: a profit of 19,000 with 9,000 carried gives (19,000 - 1,342.31 - 9,000) x 20% = 1,731.53.
- **Checked:** the filled Schedules 1 and C and Form 8995 were looked at.

## 2027-01-02: more than four dependents on a mailed 2026 Form 1040

- **`individual_2026`** ticks the box for more than four dependents and prints the rest on a statement page that asks what page 1 asks. Hand check: six children of 8 give 13,200 of child tax credit. 2025 files from the simple screen still stop at four; the full 2025 screen takes ten.
- **Found while looking at page 1:** the boxes for spouses who lived apart (under the dependents, and line 6d) were left blank. Both are checked now, for 2025 and 2026.
- **Checked:** page 1 and the statement page were looked at.

## 2027-01-02: mortgage debt over the limit on a mailed 2025 Form 1040

- **`individual_schedules.mortgage_interest`** figures Publication 936 Table 1, and `seller_interest` fills Schedule A line 8b with the seller's name, number and address. Hand check: 1,000,000 of newer debt counts .750 of the interest, so 30,000 and 10,000 paid become 22,500 and 7,500. 1,200,000 of older debt counts .833.
- **Checked:** the filled Schedule A and the phone screen were looked at. Publication 936 (2025) and the 2025 Schedule A instructions were read as stored web copies.

## 2027-01-02: donated goods and gambling losses on a mailed 2025 Form 1040

- **`taxora/individual_gifts.py`** fills Schedule A line 12 and Form 8283 Section A; `gambling_losses` fills line 16. Looking at the first filled page showed the description in the vehicle number box; fixed and covered by a test.
- **Checked:** Schedule A, both Form 8283 pages and the phone screen were looked at. Hand check: 525 of medical, 14,000 of taxes, 18,000 of interest, 5,000 of gifts and 2,500 of losses make 40,025.

## 2027-01-02: HSA money over the limit on a mailed 2025 Form 1040

- **`excess_left_in_the_account`** fills Form 5329 Part VII, one form for each spouse, together with Part I when there was an early withdrawal. Hand check: 4,800 put in against a 4,300 limit owes 6% of 500, 30. The arithmetic is printed on the pinned form. The stored instructions are the 2026 revision, so their line 47 wording still has to be compared with `i5329--2025.pdf`.
- **Checked:** the filled page and the phone screen were looked at.

## 2027-01-02: an HSA for each spouse on a mailed 2025 Form 1040

- **`second_hsa`** prints the other spouse's Form 8889. Hand check: with 3,000 of the 8,550 family limit, a spouse of 55 may put in 4,000 and the other 5,550. The line 6 rule was read in a stored copy of the 2025 instructions. Coverage that changed during the year is refused.
- **Checked:** both filled forms and the phone screen were looked at.

## 2027-01-02: dependent care benefits on a mailed 2025 Form 1040

- **`child_care.benefits`** fills Form 2441 Part III from W-2 box 10. Hand check: 2,000 of benefits on 4,000 of costs for one child leaves 1,000 x 20% = 200 of credit. 5,500 less 500 forfeited leaves no credit, and the form stops at line 29. Taxable benefits are refused.
- **Checked:** both filled pages and the phone screen were looked at; loading and retyping the saved return gives the same file.

## 2027-01-02: the official 2026 Form 8995 in the 2026 Form 1040 review set

- **The form replaces the worksheet page.** Loss lines 3, 7, 18 and 19 print without a minus sign inside the form's own brackets. Business names, numbers and amounts are entered, must add up to line 2, and are listed as open items when blank. A return over the income limit is now named as needing Form 8995-A, not Form 8995.
- **Checked:** 12,500.50 of income less 5,000 carried over, with 100 of REIT dividends, gives 1,520.10 on line 17 by hand and on the page, which was rendered and looked at.

- **Fixed: the 2026 $400 minimum deduction.** A business loss carried over from last year now lowers active income in the $1,000 test, as the final line 16 instructions say. Before, 1,500 of income with a 5,000 active loss carried over still got $400; it now gets zero. When the loss could decide the test and its active part isn't given, the result asks for it. The final instructions (Dec 22, 2026) were read as a stored copy.
- Not built: the statement Form 8995 needs for more than five businesses.

## 2027-01-02: a 2026 Form 1120-H to mail

- **`taxora/hoa_2026.py`** drafts and approves a simple 2026 association return on the official 2026 form, with statements for lines 7 and 15. Hand figures: 1,000 of interest less 100 of repairs gives 240 of tax. The IRS 2026 test return gives the same lines. Filled pages were rendered and looked at.
- **Checked:** the PDF pinned as `f1120--2026.pdf` is the 2025 form, so a 2026 Form 1120 can't be printed. 2026 Forms 1065 and 1120-S wait for their official Schedules K-1, which this network can't download.
- UNVERIFIED until the 2026 instructions are posted; see KNOWN_ISSUES.md.

## 2027-01-02: tips from more than one job on a mailed 2025 Form 1040

- **`tips_by_employer`** lists two to ten jobs and prints zero on Schedule 1-A lines 4a and 4b and the total on 4c. Hand check: 5,000 and 3,000 give the same 8,000 deduction as one job. The 4c rule is marked UNVERIFIED (see KNOWN_ISSUES.md).

## 2027-01-02: versions 1.0.15 to 1.0.22 combined with this branch

- Those versions were released from `claude/peaceful-fermi-49aqjv` while this branch grew its own Form 1040 and 1120-S copies. Both are kept: 2026 returns and return files those versions saved use `taxora/individual_simple.py`; 2025 returns typed now use `taxora/individual_filing.py`. `individual_simple.wants` tells the files apart.
- **1120-S files from those versions** are translated by `form1120s_filing.from_released`; approval asks for the four answers they never had.
- **Fixed:** the alternative minimum tax on a 2025 return with the senior deduction, in the copies those versions made, now counts that deduction on Form 6251.
- **Not checked:** Windows, a real Android device, and no professional review.

## 2027-01-01: Schedule 8812 Part II-B on a mailed 2025 Form 1040

- **Three or more children under 17 and little earned income** now print lines 21 to 26 from `payroll_taxes_withheld` (W-2 boxes 4 and 6), checked against box 5 wages. Clean energy credits in the same case use it too. Additional Medicare Tax and railroad retirement tax are still refused.
- **Checks:** tests were watched failing first, and a family with 20,000 of wages matches hand figures. The printed Schedule 8812 page 2 and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: Up to ten dependents on a mailed 2025 Form 1040

- **Dependents past the fourth** check the "more than four dependents" box and print on a statement page after the forms, answering each question the form asks.
- **Checks:** tests were watched failing first, and a family of eight matches hand figures. The printed Form 1040 page 1, Schedule 8812 and the statement were looked at. The instructions were read as a stored web copy. The full suite was not rerun.

## 2027-01-01: More head of household cases on a mailed 2025 Form 1040

- **A child the other parent claims** (`released_children`) gives head of household, prints by name below the filing status, and counts for the earned income credit and Schedule EIC (`taxora/individual_head.py`).
- **A parent or another close relative** (`home_person`) who is a listed dependent gives head of household. A parent may live elsewhere.
- **Checks:** tests were watched failing first, and samples match hand figures. The printed Form 1040 page 1, Schedule EIC and both phone-size screens were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: A child who lives with the other parent on a mailed 2025 Form 1040

- **With the other parent's signed Form 8332**, the child counts for the child tax credit and the credit for other dependents, but not for head of household, the earned income credit or child care.
- **After approval**, Taxora now says who signs and what to attach: Forms W-2, Forms 1099-R or W-2G with tax withheld, and each Form 8332.
- **Checks:** samples match hand figures, and the phone-size screen was looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: Rollovers and charitable IRA gifts on a mailed 2025 Form 1040

- **Rollovers, charitable gifts paid by an IRA, and a retired public safety officer's premiums** check their boxes on lines 4c and 5c, and the taxable amounts must leave them out (`taxora/individual_rollovers.py`).
- **Checks:** a couple with all three owes the same tax as one without them. The printed Form 1040 and the phone-size screens were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: Inventory on a mailed 2025 Form 1040

- **A business that sells goods** prints Schedule C Part III, with inventory valued at cost or at the lower of cost or market. Either business can have it (`inventory` in `taxora/individual_business.py`).
- **Checks:** samples match hand figures, and the printed Schedule C and phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: A second business on a mailed 2025 Form 1040

- **Two sole proprietorships**, of one owner or one for each spouse, print two Schedules C, a Schedule SE for each owner and both businesses on Form 8995 (`second_business`, `taxora/individual_business.py`).
- **Checks:** one owner's two businesses give the same return as one business with the same total. A couple's sample matches hand figures, and every printed page and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: Partners' self-employment earnings on a mailed 2025 Form 1040

- **A partner's earnings** (Schedule K-1 box 14, code A) print on Schedule SE and count for the earned income, child tax and child care credits, the IRA deduction and the Additional Medicare Tax. Guaranteed payments go on Schedule E line 28 column (k) (`taxora/individual_k1.py`).
- **Checks:** a partner's return equals, line by line, that of a sole proprietor with the same earnings. Every printed page of a two-partnership sample and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: Schedule K-1 income on a mailed 2025 Form 1040

- **Partnership, S corporation, estate and trust income** without losses prints on Schedule E page 2 (`taxora/individual_k1.py`). It counts for the business deduction (Form 8995, up to five businesses), the net investment income tax and the earned income credit's investment limit.
- **Capital gains on a Schedule K-1** go on Schedule D lines 5 and 12 (`capital_gains.schedule_k1`).
- **An S corporation distribution** prints Form 7203 and checks line 28 column (e). One over the stock basis is refused.
- **Checks:** samples match hand figures, and the printed Schedule E page 2, Schedule D, Form 8995, Form 7203 and phone-size screens were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: Household employees and taxable HSA money on a mailed 2025 Form 1040

- **Schedule H** prints Part I and Section A of Part II for one state; the tax goes on Schedule 2 line 9 (`taxora/individual_household.py`).
- **HSA money not spent on medical costs** goes on Schedule 1 line 8f, with the 20% tax on Form 8889 line 17b and Schedule 2 line 17c.
- **Checks:** samples match hand figures, and the printed forms and the Schedule H phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: IRA basis and Roth conversions on a mailed 2025 Form 1040

- **Form 8606** prints for each filer with nondeductible contributions, basis recovered from a withdrawal, a Roth conversion, or a Roth withdrawal within the contributions. Line 4b must agree with it, and Form 5329 leaves out conversions (`taxora/individual_ira_basis.py`).
- **Checks:** samples match hand figures, and the printed form and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: Foreign tax credit without Form 1116 on a mailed 2025 Form 1040

- **Schedule 3 line 1** takes foreign tax of up to $300 ($600 joint) on interest and dividends, no more than the regular tax. Every later credit's limit allows for it (`foreign_tax` in `taxora/individual_other_income.py`).
- **Checks:** samples match hand figures, and the printed schedule and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: Home energy credits on a mailed 2025 Form 1040

- **Form 5695** prints both parts, with the credits on Schedule 3 lines 5a and 5b. Solar credit over the tax carries to 2026, and with children the limit comes from Schedule 8812's Credit Limit Worksheet B (`taxora/individual_home_energy.py`).
- **Checks:** samples match hand figures, and the printed form and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: Marketplace health insurance on a mailed 2025 Form 1040

- **Form 8962** figures the premium tax credit from Form 1095-A, for the year or by month. A credit goes on Schedule 3 line 9 and a repayment, up to its limit, on Schedule 2 line 1a (`taxora/individual_marketplace.py`).
- **Checks:** samples match hand figures, and the printed forms and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: foreign accounts on a mailed 2025 Form 1040

- **Schedule B Part III** takes foreign accounts, with the countries when FinCEN Form 114 is required. It prints even without interest or dividends.
- **Checks:** the printed form and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: early IRA and pension withdrawals on a mailed 2025 Form 1040

- **The 10% additional tax** goes on Schedule 2 line 8 with its check box, or on a Form 5329 for each filer when there is an exception or another distribution code (`taxora/individual_early.py`).
- **Checks:** samples match hand figures, and the printed forms and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: part-year HSA coverage on a mailed 2025 Form 1040

- **Form 8889** takes coverage that changed, started or stopped during 2025, from the count of self-only and family months and the coverage on December 1.
- **Checks:** limits match hand figures for six coverage patterns, and the printed form and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: section 199A dividends and changed vehicle use on a mailed 2025 Form 1040

- **Section 199A dividends** (Form 1099-DIV box 5) earn the deduction on Form 8995 or 8995-A, with or without a business. Before, they were not asked for and the deduction was missed.
- **A vehicle whose business use changed** takes this year's percentage in Form 4562 Part V, when no special allowance or section 179 deduction was taken and it is still in its recovery period. Otherwise it is refused (KNOWN_ISSUES.md has the source conflict).
- **Checks:** samples match hand figures, and the printed Forms 8995, 8995-A and 4562 and the phone-size screen were looked at. Related tests in a cloud container showed no new failures. The full suite was not rerun.

## 2027-01-01: the business deduction at higher incomes on a mailed 2025 Form 1040

- **Form 8995-A** prints instead of Form 8995 when taxable income is over $197,300 ($394,600 on a joint return), with Schedule A for a specified service business in the phase-in range (`taxora/individual_qbi.py`).
- **Field positions:** page 2 of the 2025 Form 8995-A was drawn with every line label and looked at, then added to its map's checked pages. The two tests that used it as their unchecked example now use Form 4972 page 3.
- **Still refused:** a business loss at that income, combined businesses, cooperative members and publicly traded partnerships. Section 199A dividends were added next, with or without a business.
- **Checks:** samples match hand figures, and the printed forms and the phone-size screen were looked at. 164 related test files gave 2,296 passed, 92 skipped, 28 failed and 17 errors in a cloud container. Two failures were new, the two tests above; they pass now and the rest were there before. The full suite was not rerun.

## 2027-01-01: more filing statuses and income on a mailed 2025 Form 1040

- **Married filing separately and surviving spouse** (`taxora/individual_status.py`). A separate return is refused in community property states and for entries whose rules were not checked for it.
- **Unemployment pay, state refunds, winnings, prizes, jury pay and Alaska dividends** go on Schedule 1, with tax-exempt interest on line 2a and IRS identity PINs on page 2 (`taxora/individual_other_income.py`).
- **Fix:** a return with too much income for the child tax credit stopped with an error. It now leaves out Schedule 8812. This only affected unreleased work on income over $200,000.
- **Checks:** samples match hand figures, and the printed pages and phone-size screens were looked at. 101 related test files gave 1,658 passed, 41 skipped, 20 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: income up to $500,000 on a mailed 2025 Form 1040

- **Additional Medicare Tax (Form 8959)** and **net investment income tax (Form 8960)** print with Schedule 2 lines 11 and 12, and extra Medicare tax withheld goes to Form 1040 line 25c (`taxora/individual_high_income.py`).
- **Still refused:** income over $500,000, and a business when taxable income calls for Form 8995-A.
- **Checks:** samples match hand figures, and the printed forms and the phone-size screen were looked at. 114 related test files gave 1,849 passed, 43 skipped, 20 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: saver's credit and health savings account on a mailed 2025 Form 1040

- **Saver's credit (Form 8880)** goes to Schedule 3 line 4, limited by the tax left after the child care and education credits (`taxora/individual_filing_savings.py`).
- **One health savings account (Form 8889)** with the same coverage all year. The deduction goes to Schedule 1 line 13. Money not spent on medical costs, or put in over the limit, is refused.
- **Checks:** samples match hand figures, and both printed forms and the phone-size screens were looked at. 108 related test files gave 1,703 passed, 41 skipped, 20 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: tips, overtime and car loan interest on a mailed 2025 Form 1040

- **Schedule 1-A Parts II to IV** print with the income limits figured, alone or with the deduction for seniors (`taxora/individual_filing_1a.py`). Each has its own screen on the typed form.
- **Source limit:** the Schedule 1-A pages of the 2025 Form 1040 instructions could not be read here. The rules come from the pinned form and other IRS guidance; KNOWN_ISSUES.md lists what to compare.
- **Checks:** samples match hand figures, and both printed pages and the phone-size screens were looked at. 106 related test files gave 1,679 passed, 46 skipped, 20 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: child care and education credits on a mailed 2025 Form 1040

- **Child care (Form 2441):** up to three care providers and three dependents. The credit goes to Schedule 3 line 2 (`taxora/individual_filing_credits.py`).
- **Education (Form 8863):** the American opportunity and lifetime learning credits for up to six students. Each extra student adds a page 2, and the refundable part goes to Form 1040 line 29.
- **Checks:** samples match hand figures. The printed Schedule 3 and both forms, the phone-size screens, and the Windows form (on Linux, light and dark) were looked at. 111 related test files gave 1,714 passed, 42 skipped, 20 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: typed Form 1040 in the Windows app

- **Filing copies > Type a Form 1040** asks the same questions as the web and Android apps, one section at a time, and lists how many are left in each (`taxora/ui/filing_form_window.py`). It saves the same return file and hands it to the filing copies window.
- **Real window checks:** this cloud container can now install Tk, so the window was tested with a real display on Linux and looked at in light and dark. Windows itself was not available.
- **Checks:** the 32 test files that use Tk ran on a real display (Python 3.12) with 288 passed, 4 skipped and 8 failed, all for IRS PDFs this container lacks. 85 related test files on Python 3.13, without Tk, gave 1,353 passed and the same failures as before this work. The full suite was not rerun.

## 2027-01-01: older vehicles and rental appliances on a mailed 2025 Form 1040

- **A business vehicle first used in 2018 to 2024** is depreciated in Form 4562 Part V, with the yearly limit for cars, when its business use is the same as in its first year.
- **Appliances, carpets and furniture** bought for a rental after January 19, 2025 are deducted in full on Form 4562 line 14.
- **Checks:** samples match hand figures, and both printed Forms 4562 and the phone-size screen were looked at. 148 related test files gave 2,169 passed, 47 skipped, 12 failed and 18 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: new rental buildings on a mailed 2025 Form 1040

- **A building first rented in 2025** is depreciated over 27.5 or 39 years from the middle of the month, with its own Form 4562. The steps come from the 2025 Instructions for Form 4562, read as a stored web copy.
- **Older buildings** keep the preparer's figure, because a building on the optional percentage tables has to stay on them.
- **Checks:** samples match hand figures, the printed Form 4562 was looked at, and a saved file reloads unchanged at phone size. 148 related test files gave 2,156 passed, 47 skipped, 12 failed and 18 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: limited rental losses on a mailed 2025 Form 1040

- **Form 8582** prints with Schedule E when a rental loss is limited by income or by $25,000, or when a loss is carried over from 2024. Parts I to IV and VI to VIII are filled; Part VIII column (b) shows what carries to 2026.
- **Generic 2025 printing:** a typed negative on Form 8582 line 1c no longer prints a second minus sign. The earlier fix named the wrong box for that line.
- **Checks:** samples match hand figures, and both printed pages were looked at. 120 related test files gave 1,718 passed, 39 skipped, 21 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: rental property on a mailed 2025 Form 1040

- **Schedule E Part I** prints one to three rental properties, and the net goes to Schedule 1 line 5 (`taxora/individual_rental.py`). It is on the typed form.
- **Losses** print only when the 2025 Schedule E instructions allow them in full without Form 8582: $25,000 or less, with modified income of $100,000 or less.
- **Depreciation** is the preparer's own figure. The percentage table for buildings could not be read from a stored web copy, so nothing was guessed.
- **Checks:** samples match hand figures, and the printed page and phone-size screen were looked at. 109 related test files gave 1,575 passed, 36 skipped, 20 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: personal adjustments on a mailed 2025 Form 1040

- **Student loan interest, educator expenses, early withdrawal penalties and traditional IRA deductions** print on Schedule 1 Part II, with or without a business (`taxora/individual_adjustments.py`, using the `schedule1_1040` worksheets). They are on the typed form.
- **Refused:** an IRA contribution that isn't fully deductible, and a plan at work together with social security.
- **Checks:** samples match hand figures, and the phone-size screen was looked at. 90 related test files gave 1,325 passed, 32 skipped, 4 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: SEP and health insurance deductions on a mailed 2025 Form 1040

- **A sole proprietor's own SEP contribution and health insurance premiums** go on Schedule 1 lines 16 and 17 and lower the qualified business income deduction, but not earned income (`taxora/individual_business.py`). Both are on the typed form.
- **Refused:** other retirement plans, a SEP contribution over the limit, Marketplace coverage, long-term care premiums, and either deduction without a profit.
- **Checks:** samples match hand figures; the printed Schedule 1 and the phone-size screen were looked at. 90 related test files gave 1,310 passed, 32 skipped, 4 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: vehicle depreciation on a mailed 2025 Form 1040

- **A car or truck first used in 2025** is depreciated in Form 4562 Part V, with the passenger automobile limit, straight line at 50% business use or less, and the mid-quarter test shared with the equipment (`taxora/individual_equipment.py`, using `form4562_listed_property`). With the standard mileage rate, the vehicle questions move from Schedule C Part IV to Part V when Form 4562 is attached.
- **Refused:** depreciation of a vehicle first used before 2025, a section 179 deduction on a vehicle, and a vehicle that changes the equipment's convention.
- **Checks:** samples match hand figures; the printed Part V and the phone-size screen were looked at. 129 related test files gave 1,864 passed, 44 skipped, 12 failed and 18 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: minus signs inside printed parentheses

- **Fixed** in `taxora/form1040_pdf.py` for 2025 Forms 8995, 6251, 8582 and 6198 and Schedules 1, D and SE. The 2024 forms were not checked, because their PDFs are not in the container.

## 2027-01-01: business losses on a mailed 2025 Form 1040

- **A sole proprietor's loss** lowers the other income, checks Schedule C line 32a and carries to 2026 on Form 8995 (`taxora/individual_business.py`). The section 179 limit now shows its carryover when it binds.
- **Refused:** a loss not all at risk (Form 6198), over $200,000 (Form 461 may apply), or more than the other income (a net operating loss).
- **Checks:** samples match hand figures and the printed pages were looked at. 84 related test files gave 1,233 passed, 32 skipped, 4 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: Form 8829 on a mailed 2025 Form 1040

- **Actual home office expenses** print Form 8829 for a renter, or an owner who first used the home for business before 2025, with the standard deduction (`taxora/individual_home.py`, using `form8829_home_office`). What doesn't fit the income is shown as the carryover to 2026. It is also on the typed form.
- **Refused:** Form 8829 with itemized deductions, daycare, casualty losses, home improvements, and an owned home first used for business in 2025.
- **Checks:** samples match hand figures; the printed form and the phone-size screen were looked at. 96 related test files gave 1,423 passed, 35 skipped, 4 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: equipment depreciation on a mailed 2025 Form 1040

- **The `depreciation` entry** figures Schedule C line 13 and prints Form 4562 Parts I to IV for a sole proprietor's equipment: section 179, the special allowance, and yearly depreciation of new and older items (`taxora/individual_equipment.py`, using `corporate_4562`). It is also on the typed form.
- **Refused:** vehicles, buildings and improvements, amortization, sales, elections out, and yearly depreciation in the year the business started.
- **Checks:** samples match hand figures; the printed form and the phone-size screen were looked at. 129 related test files gave 1,827 passed, 44 skipped, 12 failed and 18 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: home office by the simplified method on a mailed 2025 Form 1040

- **Schedule C line 30** takes $5 a square foot, up to 300, averaged over the months used and limited to income from the home less line 28 (`taxora/individual_business.py`). It is also on the typed form. Form 8829 is still refused.
- **Source:** official IRS text read as stored web copies, not downloaded or pinned (see KNOWN_ISSUES.md).
- **Checks:** hand-figured samples match, including Publication 587's part-year example. The printed page and the form at phone size were looked at. 122 related test files gave 1,665 passed, 54 skipped, 5 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: typed form for a mailed 2025 Form 1040

- **More > Filing copies** in the web and Android apps asks for every Form 1040 entry, so no JSON file has to be written (`taxora/individual_filing_form.py` holds the questions, `web/app/filing1040.js` draws them). Sections appear only when they apply, blank questions are marked, and the return can be saved and loaded. A file with entries the form can't show is refused, not trimmed.
- **Checked:** 16 sample returns load and come back unchanged, with the same approval digest. In Chromium a joint return with two children was typed field by field, saved, drafted, approved and downloaded. The form was looked at on computer and phone sizes, with no sideways scrolling. Not tried on a real Android device.
- **Checks:** the 88 test files that touch this code or the reports gave 1,192 passed, 32 skipped, 4 failed and 16 errors in a cloud container, none new. Of the browser test, only the Filing copies section was run, at phone size. The full suite was not rerun.

## 2027-01-01: stock and fund sales in a mailed 2025 Form 1040

- **Form 8949 and Schedule D** (`taxora/individual_sales.py`, `capital_gains` entry) print from a list of sales, fund distributions and the loss carried over from 2024. Each sale's box is checked against its dates. Gains count as investment income for the earned income credit, and toward taxable social security.
- **Checked by hand:** a mix of gains taxed at 0% and 15% (tax 5,135) and a loss limited to 3,000 (tax 4,715). The pages for a gain and for a loss were looked at.
- **Checks:** the 116 test files that touch this code or the reports gave 1,551 passed, 40 skipped, 10 failed and 17 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: sole proprietors in a mailed 2025 Form 1040

- **One business with a profit** (`taxora/individual_business.py`, `business` entry) prints Schedules C, SE, 1 and 2 and Form 8995. Self-employment tax also feeds the earned income credit, the child credit and taxable social security.
- **Checked by hand:** a designer with 50,000 of profit, an owner whose wages use up most of the social security wage base, a parent with the earned income credit, and a filer with social security. All printed pages of one return were looked at.
- **Refused:** a loss, inventory, a home office, depreciation and a second business, among others (KNOWN_ISSUES.md).
- **Checks:** the 110 test files that touch this code or the reports gave 1,493 passed, 47 skipped, 4 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: direct deposit on a mailed 2025 Form 1040

- **Lines 35b to 35d** print from a `direct_deposit` entry. The routing number's length, first digits and check digit are checked, and the approval covers the bank details. The printed lines were looked at.

## 2027-01-01: earned income credit in a mailed 2025 Form 1040

- **Earned income credit** (`taxora/individual_eic.py`, `earned_income_credit` entry in `docs/FILING_COPIES.md`): line 27a is figured with the existing step tests and EIC Table, and Schedule EIC prints up to three children. The claim answer must match the result, so a credit that is due can't be missed and one that isn't can't be claimed.
- **Checked by hand:** a parent with one child (4,060), a couple with two (5,140) and a worker without children (312). The printed Schedule EIC and Form 1040 page 2 were looked at.
- **Cents taken as dollars:** after the AMT fix below, 539 calculation test files were run with a probe for whole numbers reaching the dollar parser. Every one found was an amount entered in whole dollars. Paths those tests don't reach were not checked.
- **Checks:** the 89 test files that touch this code or the reports gave 1,175 passed, 32 skipped, 4 failed and 16 errors in a cloud container, none new. The full suite was not rerun.

## 2027-01-01: itemized deductions in a mailed 2025 Form 1040, and a 2025 AMT fix

- **Fix, wrong since before v1.0.13:** `form1040_from_data` passed Schedule A line 7 to the 2025 Form 6251 in cents instead of dollars. With 14,000 of state taxes it added back 1,400,000. The 2024 and 2026 paths were right. A test that failed first now covers it.
- **Fix:** the deduction for seniors is added back on Form 6251 line 1a. Filing copies left it out, and the engine took a missing amount as zero; it now asks for it.
- **Schedule A** prints in the Form 1040 copy to mail (`itemized` entry, `docs/FILING_COPIES.md`). A joint sample with 37,750 of deductions matches the hand figures, and the printed Schedule A and Form 1040 page 2 were looked at.
- **Checks:** the 192 test files that touch this code or the reports gave 2,309 passed, 44 skipped, 64 failed and 15 errors in a cloud container. Every failure and error is on the starting commit too (missing PDFs, Tk, PyMuPDF). The full suite was not rerun.

## 2027-01-01: Form 1040 copy to mail with Schedule B, dependents and head of household

- **Form 1040 filing copies** (`taxora/individual_filing.py`, new `taxora/individual_schedules.py`) print Schedule B from a list of payers, and the dependents rows with Schedule 8812: child tax credit, credit for other dependents and the refundable credit. Head of household is accepted for an unmarried filer with a listed qualifying child at home.
- **Checked by hand:** tax, credits and refunds of six synthetic returns match figures worked out in the tests. The printed pages were looked at.
- **Filers 65 or over or blind:** the larger standard deduction, the line 12d boxes and Schedule 1-A Part V (the deduction for seniors) are figured and printed.
- **Retirement income:** IRA and pension amounts and the taxable part of social security (Publication 915, Worksheet 1) fill lines 4a to 6b. Low income is accepted only when the earned income credit is impossible.
- **Approvals given before** to simple returns stay valid. The digest also covers the new schedules.
- **Still refused:** see the Form 1040 entry in KNOWN_ISSUES.md. Form 8867 must be prepared by hand by a paid preparer.
- **Checks:** the 288 test files that touch this code or the generated reports gave 3,438 passed, 75 skipped, 27 failed and 18 errors in a cloud container. Every failure and error is on the starting commit too (missing PDFs, Tk, PyMuPDF). The full suite was not rerun. After retirement income was added, the 80 files that touch it gave 1,038 passed, 4 failed and 15 errors, again none new.

## 2027-01-01: supporting forms in a mailed 2025 Form 1065, Schedule D for Form 1120

- **Form 1065 copy to mail** now carries Forms 4562, 4797, 8825 and Schedule D, filled from the entries (`taxora/business_attachments.py`). Property sold is a new `form_4797` list; its totals tie to page 1 line 6 and Schedule K line 10. The approval digest covers the attached pages.
- **Form 1120** prints Schedule D, with the Form 4797 gain on line 11, and can be mailed with it.
- **Form 8949** prints for Forms 1065, 1120 and 1120-S from a list of sales (`taxora/business_8949.py`). Each sale's box is checked against its dates, and the totals go to, or must equal, the Schedule D lines. A Form 8949 code without an adjustment now prints; it was left blank before.
- **Fixes:** Form 4562 line 22 on a Form 1120-S wrongly included section 179 (i4562, line 22). A Form 1065 with amortization could be approved for mailing without its Form 4562 Part VI; the form is now included.
- **Still refused:** see the Form 1065 entry in KNOWN_ISSUES.md.
- **Checks:** the 389 test files that touch these forms gave 4,243 passed, 65 skipped, 62 failed and 17 errors in a cloud container. The failures and errors are the same ones the starting commit has there (missing PDFs, Tk, PyMuPDF). The full suite was not rerun. Filled Schedules D and Forms 4562, 4797 and 8949 were rendered and looked at. Nothing is e-filed or reviewed by a tax professional.

## 2027-01-01: 2025 Form 1120-S copy to mail

- **Form 1120-S has a filing copy** for simple returns (`taxora/form1120s_filing.py`, a new print-only `filing` part). Page 1 now prints lines 1a, 1b, 24a-24d, 28a, 28b and item G. Each Schedule K-1 has both addresses, the service center, items F2 and F3, a Final K-1 mark for a shareholder who left, and box 17 code V.
- **Statements:** each shareholder gets a Section 199A page (QBI and W-2 wages per share per day, UBIA by shares held on the last day, 26 CFR 1.199A-2) and the Schedule K-3 notice. Schedules L, M-1 and M-2 detail prints too.
- **Attached forms** (`taxora/business_attachments.py`): equipment entered on a 1120 or 1120-S return fills Forms 4562 and 4797, including section 179 and a statement for more than two items. A 1120-S also prints Form 8825 (up to eight rentals, counted in total receipts) and Schedule D for direct sales, each tied to its Schedule K line. Form 1065 drafts print Form 8825. The pages were rendered and looked at.
- **Fix:** Form 1120-S page 1 lines 4 and 14 printed blank when they were figured from Form 4797 or 4562.
- **It refuses** anything that needs a form the set doesn't hold, and names the line. `docs/FILING_COPIES.md` has the entries and limits; `examples/1120s-filing-2025-synthetic.json` is a sample.
- **Checks:** the 379 test files that touch these forms or the generated reports gave 4,091 passed, 63 skipped, 62 failed and 17 errors in a cloud container. Every failure and error is on the starting commit too (missing PDFs, Tk, PyMuPDF). The full suite was not rerun for this change.
- **Limits:** when box 17 code AC is required stays UNVERIFIED, so the preparer must answer it (KNOWN_ISSUES.md). No tax professional has reviewed the printout. Nothing is e-filed.

## 2027-01-01: saved 2026 entries, 2026 names screen, Aera contra balances

- **2026 entries are saved in the client file** as its own 2026 draft (`Workspace.entries_2026`, `save_entries_2026`), so the 2025 return and its revisions don't change. The web app keeps typed values while you move between screens, and has a Save entries button. The desktop workspace has a "2026 entry" button; its window saves on Ctrl+S, on changing screens and on closing, and refuses to save into a different client.
- **Names, address and up to four dependents** have their own 2026 screen and print at the top of the Form 1040 set. A spouse on a single, head of household or surviving spouse return is refused.
- **2026 Form 1065 and 1120-S screens** (`taxora/business_screens_2026.py`): details and Schedule B, Schedule K, Schedule L, Schedules M-1 and M-2, statements, and up to six owners for each form. Once they are saved, the page 1 screen prints the whole tied set. Unanswered questions are listed as open. Typing the two example returns into the screens gives the same results as their files.
- **The web app lists** what a printed 2026 set leaves out and what is still open.
- **Fix:** a 2026 Form 1120-S Schedule K line 9 (section 1231) loss was refused as negative; it is accepted now.
- **Aera import:** accumulated depreciation, an overdraft or a deficit no longer stops the mapping. Non-tax accounts keep their sign and get an `OPPOSITE_SIDE_BALANCE` diagnostic; accounts that reach a tax line still refuse a flipped balance.
- **Checks:** full suite in a cloud container: 8,621 passed, 217 skipped, 111 failed, 25 errors; the failures and errors are the same ones the starting commit has there (missing PDFs, Tk, PyMuPDF). The web flow (type, save, print, reload, resume) ran in Chromium for Form 1040 at phone width and, without the reload, for Form 1065 at desktop width; the printed pages were looked at.
- **Limits:** dependent rows 5 to 7 (lived with you, student, credits) stay blank for the preparer. A 2026 Form 1065 or 1120-S with more than six owners still needs an input file. The Tk window ran only against stand-in widgets. A version 2 development file can't hold 2026 entries beside its 2025 return.

## 2026-12-31 to 2027-01-01: 2026 return sets, item splits and newly final 2026 sources

- **2026 Forms 1065 and 1120-S** print as whole review sets (pages, schedules, K-1s) that refuse when totals don't tie (`taxora/business_return_2026.py`).
- **2026 Form 1040 set** now carries the supporting schedules and forms in attachment order, an index, the forms left out with reasons, and the blanks still open (`taxora/individual_attachments_2026.py`).
- **Federal, state or local per item:** each 2025 income, deduction, credit, withholding or adjustment can be federal only, state or local only, or both, split by dollars, percent or days (`taxora/item_allocation.py`, one grid in both apps). A state amount typed by the preparer is no longer overwritten by the grids.
- **Newly final on irs.gov:** Form 8995 and the 2026 instructions for Forms 6251, 8889, 3800, 8993 and Schedule 8812. They were read as stored copies. This container's network refuses irs.gov, so none is downloaded or hash-pinned.
- **Form 8889 for 2026** takes part-year, mixed and age 55 coverage and the spouses' split, with its own entry screen and check boxes. **Form 6251 line 4** adds the married-filing-separately amount above $640,200.
- **2025 and 2024 fix:** Form 8889 line 1 now says family whenever December 1 was family coverage, even if self-only coverage lasted longer.
- **Form 8995 for 2026:** its lines print on a worksheet page, because the official form isn't on hand.
- **Inventory:** `scripts/coverage_inventory.py` writes `docs/COVERAGE_INVENTORY.md` and its table; `docs/source_search_2026.csv` records the searches for 22 missing files.
- **Checks:** full suite in a cloud container: 8,592 passed, 216 skipped, 112 failed, 25 errors. The starting commit gives 8,509 passed with the same failures and errors except one, a generated report that has since been refreshed and passes. The shared failures come from PDFs, Tk and PyMuPDF that the container lacks. Filled pages of the new 2026 sets were rendered and looked at. The items grid and the HSA screen were run in the web app in Chromium.
- **Limits:** the Tk windows were not opened (no display toolkit here). No return is filing-ready.

## 2027-01-01 releases 1.0.14 to 1.0.18
- 1040 filing copies: dependents, child tax credit, earned income credit, itemized deductions, stock sales, one profitable business, educator and student loan adjustments; 1120-S filing copy. Fixed a wrong alternative minimum tax on itemized 2025 returns.
- 1.0.18: tax year 2026 Form 1040 filing copies (`taxora/individual_2026.py`). Full suite 9,098 passed, 46 skipped; release check and browser test (14 checks) passed; fuzzed without crashes.
- Not built for 2026: anything needing Schedule 3-A or Schedule A (not posted), business, adjustments, age-65 deduction, 2026 business-return filing copies.
- 1.0.19: 2026 copies add the age-65 deductions (Schedule 1-A) and educator and student loan adjustments.
- 1.0.20 (2027-01-02): 2026 self-employment. Repinned the reissued 2026 Form 8995 and its instructions.
- 1.0.21 (2027-01-02): married filing separately, 2025 and 2026.
- 1.0.22 (2027-01-02): education credits, Form 8863 and Schedule 3.
- No professional review and no real-device test.

## 2026-12-30 baseline, scoreboard and Form 1065 filing copy

- Full suite with pinned references fetched: 8,717 passed, 10 failed, 52 skipped, 1 collection error before fixes; most were missing test libraries (`pymupdf`, `fonttools`). Fixed: PA fixed-asset workpaper now honors the state switch; W-2 grid test. Still failing: generic "Line N" captions on several 1120-family niche screens. The full suite was not rerun after the fixes.
- Official PDFs that could not be fetched: all CA, MA, ME (HTTP 403) and FL; partial misses for AR, DE, OH, SC, WI, WV and one BBA file.
- Added `docs/SCOREBOARD.md` (generated) and `taxora/filing_approval.py` for Form 1065; fixed K-1 box 20 code Z being left off the printed K-1.
- After a separate review: a filing copy now refuses unapproved pages, anything the set does not print, incomplete partnership addresses and "e-file" as the service center; the approval covers every printed value; K-1 STMT codes carry an asterisk. Full suite: 8,782 passed, 47 skipped; 3 failures (two stale audit reports, since regenerated, and the generic captions).
- Known limits, not fixed: draft wording is stripped by text match, so the same words typed by a user would be removed from a filing copy; whole-dollar returns show cents on statement pages; partner addresses are not checked.

## 2026-12-30 release 1.0.13 publication
- **Version 1.0.13 published:** commits `ab45f10b` (code and version bump) and `b96bee74` (explicit debug-signed publish override) are on `main`. `scripts/release_check.py`, `tests/test_version.py` and `tests/test_android_signing.py` (20 passed), workflow YAML parse and `git diff --check` passed before publishing.
- **Platforms published:** release `v1.0.13` (tag at `b96bee74`) has `Taxora-1.0.13.exe` (63,549,826 bytes), `taxora-web-1.0.13.zip` (47,892,657 bytes) and `Taxora-web-1.0.13-DEBUG-SIGNED.apk` (47,911,231 bytes). Windows workflow run `52777824804` passed. Publish workflow run `52777824539` passed for build (Playwright phone/desktop, APK), Android emulator device check, release upload and Pages deployment. Pages is live at https://coolchan03.github.io/Taxora/ (HTTP 200; deployment `8962351837` at `b96bee74`, updated 2026-12-30T15:25:49Z).
- **Android signing:** owner secrets remain absent. The web-wrapper APK was published with the explicit `allow_debug_signed_apk=true` input, keeps `DEBUG-SIGNED` in its name, and cannot update an owner-signed install in place; uninstalling first deletes clients, so export them first. Native Android debug prerelease `android-debug-v1.0.13` also exists from run `52777031058` (success on `ab45f10b`) with `Taxora-1.0.13-debug.apk` and UI screenshots. No owner-signed APK exists.
- **Limits:** no full non-UI suite, real Windows/Tk window, owner-signed APK or real-device check ran in this publication pass; CI smoke, browser and emulator checks passed. No return is filing-ready.

## 2026-12-30 second pass: 8813 (2026), 8980, 8985/8986 XFA, R-1, PA state schedule, Android and pre-2018 credits/Schedule D/8615
- **Form 8813, tax year 2026:** pinned `f8813--2026.pdf` (Rev. December 2026, SHA-256 `efaa1b42...`, 47,822 bytes) and `i8804--2026.pdf` in `data/irs-2026-pdf-sha256.json`; copied to `references/federal/irs/2026/`; added 8-field map and captions, `taxora/form8813.py` (`voucher`, `voucher_values`, `voucher_pdf`); tests `tests/test_form8813.py`. Direct helper only (not a registered screen or print-map entry). Tax year 2025 stays blocked (404 at the 2025 URL).
- **Form 8980:** added `taxora/form8980.py` (reviewed workpaper from pinned Pub. 5346 and `f8980.pdf`) and `form8980_review_pdf` in `taxora/review_copy_pdf.py`; pinned `p5346.pdf` and updated the `f8980.pdf` pin; tests `tests/test_form8980.py`. Official `f8980.pdf` is XFA-only, so no flat official print.
- **Forms 8985/8986:** added `taxora/xfa_fill.py` (official XFA dataset fill, pinned-PDF hash and template-node checks) and `tests/test_xfa_fill.py`. Adobe Reader required for dynamic XFA display/print; no flattened official-form output.
- **Schedule R-1 (Form 706):** cited pinned `f706sr--2025.pdf` Part III line 9 ("Multiply line 8 by 40% (0.40)") in `taxora/form706_schedule_r1.py`; `i706` p52 wording is a drafting typo. Second-person review remains open.
- **Fixed-asset state schedules:** added `taxora/state_fixed_assets.py` and PA-only `state_schedules` wiring in `taxora/fixed_asset_ledger.py`, from pinned 2025 PA-40 IN and Schedule C instructions; tests `tests/test_fixed_asset_state_schedules.py`. Other states, prior-year assets, listed property, dispositions and 2026 refuse. Workpaper only, not a PA return.
- **Android signing:** `.github/workflows/web-android.yml` and `publish-web-android.yml` fail closed without owner secrets; added `scripts/create_android_keystore.sh`; extended `tests/test_android_signing.py`. Owner secrets still absent; no owner-signed APK built.
- **2010-2017:** added `taxora/prior_years/pre2018/schedule_d.py`, `form8615.py`, `credits.py`, `eic_tables.py`; wired `engine.py` results; added 56 official pins (113 total in `data/irs-2010-2017-pdf-sha256.json`) and copied the PDFs; wired Schedule D and Form 8615 into `taxora/prior_years/screens.py` (credits remain engine-only); tests `tests/test_pre2018_credits.py`, `tests/test_pre2018_schedule_d_8615.py`, `tests/test_pre2018_screens.py`. Schedule 1 did not exist for 2010-2017. Business/niche/state returns and a second review stay open.
- **Checks:** focused run 338 passed / 84 subtests (form8813, form8980, xfa_fill, fixed-asset state/ledger, android signing, pre2018 credits/Schedule D/screens, prior-year screens/printing, historical audit, R-1, Schedule P, niche estate, capabilities, field map); 171 passed / 48 subtests (pre2018 screens, Schedule D/8615, credits, prior-year engine/screens/printing, R-1, historical); 23 passed / 9 subtests (xfa_fill, refusal audit, refusal ratchet). `verify_irs_manifest.py` verified 334 PDFs; 2026 manifest 128 files and 2010-2017 manifest 113 files matched on disk; new BBA pins `f8980.pdf`/`p5346.pdf` matched (pre-existing `f8979.pdf`/`i8979.pdf` blockers remain); `check_historical_rule_years.py --check` OK (0 verified, 15 partial, 0 missing); `release_check.py`, `audit_refusals.py --check` (9,112 structured, 0 plain) and `compileall` passed. Not run: full suite, real UI/Tk window, browser e2e, Android build/device or owner APK check. No return is filing-ready.

## 2026-12-30: Form 706 Schedule P, caption fallback and full audit
- **Schedule P (Form 706) built:** pinned source `f706scp--2025.pdf` (Rev. August 2025, SHA-256 `0d821a02...`); added 26-field visually checked map and captions (`706sp-2025.json`), `taxora/form706_schedule_p.py` (lines 10-11 arithmetic, text/identity/SSN checks, 14-country cap), `706sp` Calculate adapter and screen, `print_set` alias `f706scp--2025.pdf`, and 706 attachment ordering. `CALCS` = 140; mapped screens = 190; print-only screens = 50. Tests: `tests/test_form706_schedule_p.py` (engine, refusals, screen roundtrip, filled official PDF, 706+Schedule P print set).
- **Audit fixes:** `test_field_map_generated.py` (unknown year and `text` map-key regex), `test_form_capabilities.py` (current threshold), `test_year_2024_form8995a.py` (2026 provisional result), `test_ui_source_search.py` (states on by default, off with `TAXORA_STATES=0`) and `test_year_2026_calculator_flow.py` (2024 refusal message) updated. `form_screens._field_caption` now strips informational `Field N:` prefixes and falls back to page/table/row/line/box labels, so `test_caption_quality.py` passes. Regenerated `docs/DIAGNOSTIC_EXACT_REVIEW.md`, `docs/REFUSAL_AUDIT.md` (9,022 structured sites) and `docs/caption_review_sheet.csv` (6,250 overrides). Tk-only tests skip when `tkinter` is absent. Docs updated: `WHAT_IS_LEFT`, `WHAT_IS_MISSING`, `NICHE_FORMS_INVENTORY`, `COMPLETION_CHECKLIST`, `ROADMAP`, `BLOCKED_SOURCES`, `KNOWN_ISSUES`.
- **Checks:** full non-UI suite (excluding 24 Tk/UI modules) **8,395 passed, 51 skipped, 6,810 subtests passed**. Focused Schedule P run 35 passed; audit/report tests 54 passed; screen/print/calcs run 76 passed, 3 skipped. `verify_irs_manifest.py` verified 334 PDFs; `check_historical_rule_years.py` 0 verified, 15 partial, 0 missing. Not run: real Tk/Windows window, browser e2e, Android build/device or owner-signed APK. No return is filing-ready.
- **Still blocked or open:** Form 8813 (only Rev. December 2026 served); Form 8980 pinned XFA-only, no module/official print; Forms 8985/8986 XFA labeled review copies only; Schedule R-1 40% tax-exclusive reading needs reviewer confirmation; fixed-asset state schedules need pinned state depreciation rules; Android owner keystore secrets absent (debug-signed APK cannot update in place); 2010-2017 still lack credits/EIC, Schedule D, Form 8615, Schedule 1 worksheets and business/niche/state returns. No return is filing-ready.

## 2026-12-30: 1065 K-2/K-3 Parts VII-XIII official-page printing
- **K-2/K-3 official printing closed for Parts V-XIII:** extended `taxora/k2k3_pages_print.py` with page printers using layouts read from the pinned 2025 widget geometry (map suffixes and widget rectangles): Part VII Section 1 (K-2 p12, K-3 p13) and Section 2 (K-2 p13, K-3 p14); Part VIII section 960 lines 1a-5 with unit rows and the reviewed header fields (K-2 p14-15, K-3 p15-16); Part IX Sections 1-2 (K-2 p15-16, K-3 p16-17); Part X Sections 1-3 (K-2 p16-18, K-3 p17-19; Section 4 reserved); Parts XI-XII on one page (K-2 p19, K-3 p20); and K-3 Part XIII (p21). `SUPPORTED` now lists every part and `NOT_BUILT` is empty. `taxora/k2k3_remaining.py` Part X result now carries the validated Section 1/2 lines for printing; `taxora/k3_parts_11_12_13.py` Part XIII result carries the printed lines 2/3/4/5/7 (line 1 and the A/B/C transfer entries stay reviewed inputs). Part XII printing requires the QDD metadata; Part VIII printing requires the reviewed header fields. Nothing is invented: missing required result fields are refused, and extra rows/units/periods are refused with a statement instruction.
- **Tests:** added `tests/test_k2k3_remaining_print.py` (layout boundaries plus filled-page checks for every part on K-2 and K-3, checkbox strokes, and refusals). Focused run: 60 passed / 42 subtests.
- **Still open or blocked:** Form 8813 blocked (only Rev. December 2026 served); 706 Schedule P and 8980 deferred by the owner; 8985/8986 remain XFA-only labeled text review copies; Schedule R-1's 40% tax-exclusive reading needs reviewer confirmation; fixed-asset state schedules remain `not_built` (no pinned state depreciation rules); Android owner keystore secrets are absent so any APK remains debug-signed; 2010-2017 still lack credits/EIC, Schedule D, Form 8615, Schedule 1 worksheets and business/niche/state returns. No return is filing-ready.
## 2026-12-30: 1120-L M-3, pre-2018 wiring, 2010-2017 audit and pin
- **Schedule M-3 (Form 1120-L):** IRS now serves `https://www.irs.gov/pub/irs-pdf/f1120ls3.pdf` (Rev. December 2021, 3 pages, 169,883 bytes, SHA-256 `85e13ce8...`), which `i1120lm3--2025.pdf` (Rev. December 2025) says to use. Pinned it in `data/irs-2025-pdf-sha256.json` as `f1120ls3--2021.pdf` (manifest verifies 334 PDFs). Added visually checked map `data/pdf_field_maps/1120lm3-2025.json` + captions (383 mapped fields): page 1 lines 4a-11 and 12a-12d, Part II rows 1-22/23a-g/24-30 and Part III rows 1-40 in four columns; Part III keys use `.A-.D` so Parts II and III do not collide; rendered all pages and inspected a filled 3-page sample. Added `taxora/form1120l_m3.py` (Part I line 11 sum of 4a-10c; Part II line 26 sum 1-25, line 27 inverse of Part III line 40; line 28 no-differences check; line 29a 26+27+28 and line 30 sum of 29a-29c; ties to Part I line 11 and optional Form 1120-L page 1 line 20), registered `1120lm3` in `form_screens`/`form_calcs`, added the template file override in `form_library.py` and `print_set.py`, and added `1120lm3` to the unnumbered attachment list. Focused tests: `tests/test_form1120l_m3.py` (10 passed). Mixed-group line 29a special computation stays preparer-reviewed.
- **2010-2017 engine wired:** `taxora/prior_years/screens.py` now uses `taxora.prior_years.pre2018.engine` for 2010-2017 sections/run, with exemptions fact, Schedule B filtered for printing and generated captions from each year's pinned official PDF; `web/api/web_years.py` lists 2010-2024; `web/api/web_parity.py` runs 2010-2017 and adds `prior_year_pdf` review-copy printing (tested for 2010 and 2017: 2-page 1040 PDFs); `web/app/more.js` shows the 2010-2017 button/label. `scripts/check_historical_rule_years.py` now checks each year's `pre2018/yYYYY.py`, table hash and engine call; `tests/test_historical_rule_years.py` updated. Audit output is now **0 verified, 15 partial, 0 missing, 0 blocked**; no year is filing-ready.
- **Checks:** focused 131 passed / 48 subtests (`test_form1120l_m3`, `test_form_screens`, `test_historical_rule_years`, `test_prior_years_pre2018`, `test_prior_years_print_2010_2017`, `test_k2k3_pages_print`); `verify_irs_manifest.py` verified 334 PDFs; `check_historical_rule_years.py --check` passed; `node --check web/app/more.js` passed. Not run: full Python suite, real Windows UI window, Android owner-signed build, K-2/K-3 Parts VII-XIII printing.
- **Still open or blocked:** 1065 K-2/K-3 official printing for Parts VII-XIII (K-2 pages 12-19, K-3 pages 13-21) remains unbuilt; 8813 stays blocked (only Rev. December 2026 served); 706 Schedule P and 8980 stay deferred by the owner; 8985/8986 remain XFA-only labeled text review copies; Schedule R-1's 40% tax-exclusive reading needs reviewer confirmation; fixed-asset state schedules stay in `not_built` (no pinned state depreciation rules); Android owner keystore/secrets are absent so the APK remains debug-signed; 2010-2017 still lack credits/EIC, Schedule D, Form 8615, Schedule 1 worksheets and business/niche/state returns. No return is filing-ready.
## 2026-12-29: 2025 niche sources, listed-property disposals, M-3 writeback, K-2/K-3 pages, 990 Schedule R printing, 2010-2017 engine and 1.0.12 release prep
- **Published 1.0.12:** GitHub release `v1.0.12` has `Taxora-1.0.12.exe`, `taxora-web-1.0.12.zip` and `Taxora-web-1.0.12-DEBUG-SIGNED.apk`; GitHub Pages deployed at https://coolchan03.github.io/Taxora/ (`pages` job reported success). Windows `windows-exe.yml` and `publish-web-android.yml` succeeded on the final code; the web-wrapper APK is debug-signed because owner keystore secrets are absent. Native Android debug upgrade run on `b6df15d` passed (10011 to 10012). Browser e2e passed all suites, including the new web draft/recovery checks.
- **Web draft and recovery fixes found during release browser tests:** typing now updates the automatic encrypted browser draft even when the Live preview panel is off; a pending autosave is cancelled before an explicit Save/Calculate so it cannot mark the screen dirty again and block revision restore; the recovery copy card is shown alongside the draft card on reload; automatic draft and recovery snapshots keep in-memory unsaved typing inside their encrypted payloads and no longer create saved revisions. `tests/test_web_recovery.py` extended (9 passed).
- **Official pins and manifest:** pinned the available 2025 sources `f1065sm3--2021.pdf` (SHA `e4089c97...`) and `i1065sm3.pdf` (`086c4b79...`, Rev. November 2023) for Schedule M-3 (Form 1065) after confirming irs.gov serves those as the form/instructions for 2025; pinned `f1120pm3--2021.pdf` (SHA `ffccc803...`) for Schedule M-3 (Form 1120-PC) alongside the already pinned `i1120pm3--2025.pdf`; pinned `p463.pdf` (Publication 463 (2025), SHA `ddc3bb15...`). Moved the `i8986.pdf` pin to the served Rev. December 2026 instructions (`89f361c1...`, 224,388 bytes), which state they are for use with the December 2024 Form 8986; `f8986.pdf` is unchanged. `scripts/verify_irs_manifest.py` now passes with 333 verified PDFs. Schedule M-3 (Form 1120-L) form is still not served (404 on every official path tried; instructions `i1120lm3--2025.pdf` are pinned). Form 8813 stays blocked; 706 Schedule P and 8980 stay deferred by the owner.
- **Schedule M-3 (Form 1120-F) writeback:** pages 2-4 table keys now use printed line/column keys derived from the mapped widgets (Part II lowercase columns `.a-.e`, Part III uppercase `.A-.E`); `reconcile()` puts Part II/III detail rows, totals and Part I line 11 into `lines`, and the Calculate entry now uses `page=None`, so all four mapped pages write back to the entry screen. Page 1 line 10 stays in input field `w6`. Also made `form_screens.resolve_target` prefer an exact-case line match so `1.a` and `1.A` do not collide. Tests: `tests/test_form1120f_m3.py`, `test_diagnostics_panel_model.py`, `test_form_calcs.py`.
- **Schedule R (Form 990) official printing:** corrected the stale blocker: the served Rev. December 2024 `f990sr.pdf` is a fillable AcroForm PDF (pinned in `data/irs-990-schedules-pdf-sha256.json`; the `f990sr--2025.pdf` entry is only the IRS placeholder). Added `scripts/build_990sr_map.py`, `data/pdf_field_maps/990sr-2025.json` (585 widgets, 5 pages), captions, `taxora/form990sr_print.py`, and `tests/test_form990sr_print.py`. Filled a synthetic result and rendered/inspected all 5 pages; values and check boxes land in the correct cells. `990sr` is registered in `form_screens.py` and added to the unnumbered attachment list in `attachment_sequences-2025.json`. Forms 8985 and 8986 remain XFA-only labeled text review copies.
- **Form 1065 Schedules K-2/K-3 pages:** added `taxora/k2k3_pages_print.py` with official-page printing for Part V (K-2 page 10, K-3 page 11) and Part VI (K-2 page 11, K-3 page 12), using the existing positional maps and pinned PDFs. Parts VII-XIII (K-2 pages 12-19, K-3 pages 13-21) remain unbuilt and are not emitted. Tests: `tests/test_k2k3_pages_print.py`.
- **Fixed-asset ledger listed-property disposals:** `taxora/fixed_asset_ledger.py` now handles listed-property disposals for 2004-2024 placed-in-service property disposed in 2025 from pinned Pub 463 (2025) pages 30-35, Pub 946 (2025) pages 39 and 56-57, and the 2025 Form 4562 Part V and Form 4797 Part III/IV instructions (year-of-disposal prorated Part V deduction, Passport automobile limit, section 280F(b)(2) recapture in Part IV column (b), ADS current-year deduction, ordinary section 1245 recapture through Part III). Narrow refusals remain for missing prior method, changed use percentage since placed-in-service, `prior_section_179` on listed property, property placed before 2004, same-year placed/disposed, and the 2026 provisional path. State schedules remain in `not_built` (no pinned per-state depreciation rules). Tests: `tests/test_fixed_asset_ledger*.py` (77 passed, 23 subtests).
- **2010-2017 prior-year engine:** new standalone package `taxora/prior_years/pre2018/` (engine, y2010-y2017 data, table_2010-table_2017 generated by `scripts/build_pre2018_tax_tables.py`) built from each year's pinned official PDFs in `data/irs-2010-2017-pdf-sha256.json`. Covers Form 1040 core through refund/amount owed with year-specific layouts, standard deduction (including dependents), personal exemption and 2013-2017 phaseout, tax tables/tax computation, QDCGT thresholds, Schedules B/C/SE (including 2011-2012 rates/employer-equivalent deduction). Tests: `tests/test_prior_years_pre2018.py` (54 passed). Not yet wired into prior-year screens/printer or the historical audit; credits/EIC, Schedule D, Form 8615, Schedule 1 worksheets and business/niche/state returns remain outside it.
- **Checks and limits:** combined focused run 227 passed / 26 subtests (ledger, 1120-F M-3, 990sr, K2/K3 pages, pre2018, form screens/calcs, diagnostics panel, niche print); refusal audit/ratchet 13 passed / 9 subtests; `scripts/release_check.py`, `audit_refusals.py --check`, `review_generic_diagnostics.py --check`, `verify_irs_manifest.py` and `compileall` passed. Refusal audit is current at 8,967 structured sites (0 plain, 0 other custom) with baseline moved to pass-start 8,929. Pre-existing test failures remain in `test_field_map_generated.py` (2025 `1065x` key `p3:IV.1` and unknown-form/year check), `test_caption_quality.py`, `test_form_capabilities.py` (>100 print-only threshold; actual 49 at the start of this pass) and `test_year_2024_form8995a.py`. No full suite, Tk/UI visual check, Android build/device check or Windows exe build was run in this environment (no tkinter, web/node_modules, adb/Android SDK or Windows runner). Android owner keystore/GitHub secrets remain absent. No return is filing-ready.
## 2026-12-29: 2024 gift/PA state, 2020 unemployment, prior-year SDTW/NIIT and diagnostic exact-form pass
- **2024 gift tax:** Forms 709 and 709-NA now have 2024 engines using only the pinned 2024 forms and instructions (`references/federal/irs/2024/f709--2024.pdf`, `i709--2024.pdf`, `f709na--2024.pdf`, `i709na--2024.pdf`): annual exclusion $18,000, noncitizen-spouse annual exclusion $185,000, basic exclusion $13,610,000, credit $5,389,800 and GST exemption $13,610,000. The `niche_calcs_estate.form709`/`form709na` adapters and `form_calcs.py` accept `tax_year` 2024 or 2025 (default 2025). `niche_2024.py` reports the 709 family as `source_pinned_engine_built` for 2024; other 2024 niche families remain without an engine. Tests: `tests/test_709_2024.py`, updated `test_form709_return.py`, `test_niche_2024.py`, `test_niche_calcs_estate.py`.
- **2020 unemployment exclusion:** added the worksheet lines 1-11 in `taxora/prior_years/y2020.py`/`engine.py` from the already-pinned revised `i1040gi--2020.pdf` (April 13, 2021; SHA-256 `985cb0c1a16ae7fd19cb5e0b40a9730a4fe939f68428e92139ce19d3844b7538`, pages 6, 87-88) and ARPA section 9042 / IRC section 85(c): $10,200 per spouse, $150,000 MAGI threshold (strictly less), MAGI excludes Schedule 1 line 7. Joint returns with line 7 over $10,200 refuse until `unemployment_spouse` is supplied. `prior_years/screens.py` now offers the reviewed-exclusion check, the spouse split, and (for 2018-2021) Schedule D Tax Worksheet lines 15/16/18/19. The historical audit no longer records a blocked 2020 component. Tests: `tests/test_prior_years_2020_unemployment.py`, updated `test_prior_years_2020.py`, `test_prior_year_screens.py`, `test_historical_rule_years.py`.
- **2018-2021 Schedule D Tax Worksheet:** `taxora/schedule_d_tax_worksheet.py` supports 2018-2025 with 2018's unique lines 18a-18c and line 45 ending; `taxora/prior_years/engine.py` wires Form 1040 Schedule D lines 15/16/18/19 for 2018-2021. Pins `i1040sd--2018.pdf` to `i1040sd--2021.pdf` were appended to `data/irs-2018-2023-pdf-sha256.json`. 2022-2023 still refuse Schedule D lines 18/19 positive in the prior-year engine. Tests: `tests/test_sdtw_2018_2021.py`.
- **2018-2023 NIIT (Form 8960):** `taxora/niit_8960.py` supports 2018-2026 with per-year Schedule 4/Schedule 2 line candidates (2018 Schedule 4 line 62; 2019-2020 Schedule 2 line 8; 2021-2025 Schedule 2 line 12; 2026 Schedule 2 line 6; thresholds $250,000 MFJ/QSS, $125,000 MFS, $200,000 single/HOH; 3.8%). Twelve 2018-2023 Form 8960/instruction pins are in new `data/irs-2018-2023-niit-pdf-sha256.json`. It is a standalone module; the prior-year Form 1040 engine does not yet call it. Tests: `tests/test_niit_2018_2023.py`.
- **2024 state (Pennsylvania only):** new `data/pa-2024-sources-sha256.json` pins three official 2024 Pennsylvania PDFs (PA-40, PA-40 instructions, Schedule SP) and `taxora/state_pa_2024.py` calculates PA-40 lines and Schedule SP (3.07%, Schedule SP base eligibility income and table steps). `state_2024.py`, `state_registry.py`, `state_coverage.py` and `entry_states.py` report PA as the only partial 2024 state; the other 50 states and DC stay `blocked_source` with no 2025 fallback. There is no 2024 PA screen or official-form printing and no second review. Sources, hashes and tried state sites: `docs/STATE_2024_SOURCES.md`. Tests: `tests/test_state_2024_sources.py`, updated `test_state_2024.py`, `test_state_registry.py`, `test_state_scope.py`.
- **Diagnostics exact form context:** `taxora/diagnostics.py` adds class-level `default_form`/`default_fix`; 91 custom `*Error` classes in 69 modules now carry a form default, and `diagnostic_adapter.py` uses it and extracts a line when the message names the same form and line. `scripts/review_generic_diagnostics.py` and `docs/DIAGNOSTIC_EXACT_REVIEW.md` track the result: 698 class-default sites, 0 generic `Return` adapter sites (one literal `refuse("Return", ...)` remains in `taxora/workspace.py`), 694 sites still have line `n/a` and need printed-line/site-specific review, and 89 messages are dynamic or unreadable. `docs/REFUSAL_AUDIT.md` is regenerated (baseline moved to the pass start 8,896). Tests: `tests/test_diagnostic_exact_fields.py`.
- **Checks in this pass:** focused 709/prior-year/state tests 220 passed (76 subtests); diagnostics/refusal tests 33 passed; `test_prior_year_screens.py`/`test_historical_rule_years.py` 31 passed after integration; `audit_refusals.py --check`, `review_generic_diagnostics.py --check` and `check_historical_rule_years.py --check` all passed. The full-suite collection was attempted but stops with 24 `ModuleNotFoundError: No module named 'tkinter'` errors (UI test modules); a non-UI rerun (857 files) was started and stopped before completion (2 known pre-existing failures seen early: `test_field_map_generated.py` and `test_year_2024_form8995a.py`). Live browser e2e, Android build/emulator/real device, Windows build, Tk check and desktop UI visual check were not run: tkinter is absent in this environment, `web/node_modules` is absent and no adb/Android SDK is installed. Android owner signing secrets remain absent. No return is filing-ready.
## 2026-12-29: remaining 2025 engines, ledger gaps and 2010-2017 pins pass
- **Schedule R-1 (Form 706):** added `taxora/form706_schedule_r1.py` from pinned `f706sr1--2025.pdf` and `i706--2025.pdf` (Part II lines 2-9: item column (iii) sum, line 4, line 6, line 8, line 9 = line 8 / 3.5, or 40% of line 8 when the property does not bear the tax per i706 page 52). Replaced the refusal in `niche_calcs_estate.form706sr1` with a real adapter; registered in `form_calcs.py`.
- **Schedule PC (Form 706):** added `taxora/form706_schedule_pc.py` from pinned `f706spc--2025.pdf` and `i706--2025.pdf` pages 55-56. It validates the protective/partial/final claim record and line 12/13 rows and computes no tax. Added the `706spc` adapter and registered it in `form_calcs.py`.
- **Schedule M-3 (Form 1120-F):** added `taxora/form1120f_m3.py` from pinned `f1120fm3--2025.pdf` and `i1120fm3--2025.pdf` (Part I line 11, Part II lines 25-28 by columns (a)-(e), Part III line 33, tie checks to Part I line 11 and Form 1120-F page 5 line 29). Added the `form1120fm3` adapter in `niche_calcs_intl.py` and registered it. Pages 2-4 of the map are positional `wN` fields, so Part II/III rows stay in the result; line 11 is computed but not auto-written to screen field `w7`.
- **Schedules K-2/K-3 (Form 1120-S and Form 8865):** added `taxora/form1120s_k2k3.py`, `taxora/form8865_k2k3.py` and `taxora/niche_calcs_k2k3.py`. 1120-S covers Parts II-VII (K-3 shares and special allocations); 8865 covers Parts II-VIII with FDII and BEAT sections and K-3 partner exceptions. The section 951/951A/960 figures behind Parts V-VII and Form 8991/8993/PFIC computations stay reviewed inputs. All four adapters (`1120sk2`, `1120sk3`, `8865sk2`, `8865sk3`) are registered.
- **Form 1065 K-2/K-3 remaining parts:** added `taxora/k2k3_remaining.py` and `taxora/niche_calcs_k2k3_1065.py` covering Part VII PFIC column (o), Part VIII section 960 totals/shares, Form 1118 Schedule D section 960(d), Part IX BEAT, Part X foreign partner lines, Part XI 871(m) line 3(e), Part XII QDD column (c), and K-3 Part XIII plus existing Part V/VI/deemed-paid paths. Registered `1065sk2` and `1065sk3`. Printing for these new parts was not added because the remaining K-2/K-3 maps are positional-only; existing Part IV official printing is unchanged.
- **Fixed-asset ledger and entry grids:** disposed section 179 property is now accepted and recaptured through Form 4797 Part III section 1245 rules (with `disposition.section_179_recapture`), not a Part IV row, per Pub. 946 (2025). Listed-property disposals stay refused with guidance naming Publication 463 (not in the pinned set); state schedules stay in `not_built` (no pinned state depreciation rules). Estate/trust K-1 (Form 1041) losses now use the Form 8582 limit path or manual allowed entry and flow to Schedule E Part III lines 35-37. Unsupported state/local withholding destinations stay manual and are surfaced in `state_wages["unsupported"]` with a check note. Tests: `tests/test_fixed_asset_ledger_remaining.py`, `tests/test_entry_grids_remaining.py`.
- **2010-2017 official pins:** added `data/irs-2010-2017-pdf-sha256.json` with 57 hash-verified official IRS PDFs (2010-2017 Form 1040, Schedules B, C, SE and instructions; 2017 also `i1040sb`), 32 visually checked maps (`scripts/build_prior_maps_2010_2017.py`), a review-copy printer (`taxora/prior_years/printing_2010_2017.py`) and tests. No 2010-2017 rule table or calculation engine exists; the audit now reports 7 pinned files per year (8 for 2017) and keeps 2010-2017 `missing` with pins and print copies only. `i1040sb` 2010-2016 was not published (404).
- **Manifest fetch:** fetched pinned 2025 references: 329 of 329 in `irs-2025-pdf-sha256.json` and 44 of 45 niche pins verified. The only remaining gap is `i8986.pdf`: irs.gov now serves a later revision (SHA-256 `89f361c1...`), not the pinned Dec. 2024 hash `ca5476f6...`; the pin was not changed. `f8805--2025.pdf` and `f8813--2025.pdf` (unmanifested 2025 files) were moved to gitignored `references/federal/irs/_extra_2025/`. `scripts/verify_irs_manifest.py` now reports only `missing: i8986.pdf`.
- **Refusal audit:** regenerated `docs/REFUSAL_AUDIT.md`: **8,896 refusal sites, 8,896 structured, 0 plain ValueError, 0 other custom errors** (was 8,752). `BASELINE` reset to the new pass start (8,752).
- **Checks:** focused new/changed suites: **290 passed, 218 subtests passed**; `test_form_calcs`/`test_form_screens`/`test_niche_print`: **46 passed**; refusal audit/ratchet/adapter/diagnostics: **31 passed, 9 subtests passed**; `scripts/release_check.py`, `scripts/audit_refusals.py --check` and `scripts/check_historical_rule_years.py --check` passed. No full suite, real-window UI check, Android build/device, Windows build or Tk check was run. No return is filing-ready.
- **Still blocked or open:** Schedule M-3 (Form 1065) has no pinned 2025 PDF (only Rev. December 2026 served); 1120-L/PC M-3 forms are absent from the manifest; 8985, 8986 and 990 Schedule R have no fillable official PDF (review copies only); 8813 stays blocked (only Rev. December 2026 served); 706 Schedule P and 8980 remain deferred by the owner. Listed-property disposals and state schedules remain open in the fixed-asset ledger; 2010-2017 still need rule data and an engine; Android owner signing, a real-device check and the remaining Windows parity gaps stay open.

## 2026-12-29: historical years, web/Android recovery, and refusal completion pass
- **2024 printing and Schedule F/E:** added visually checked maps and captions for Forms 8889, 7206, 8824 and 4684; rendered every mapped page and inspected it before marking `visually_checked`; completed the 2024 Schedule F map check (89 fields). Added 2024 attachment sequences (Form 4684=26, 8889=52, 8824=109, 7206=206, Schedule F=14), 2024 Schedule F/E screens (`screens_2024.py`, `schedule_fe_2024.py`, `entry-2024`) and the 2024 Schedule F/E flow in `form1040_from_data`. All official 2024 PDFs used were downloaded, SHA-verified against `data/irs-2024-pdf-sha256.json`, and kept in gitignored `references/`. Tests: `tests/test_year_2024_required_maps.py`, `tests/test_year_2024_form1040_pdf.py`, `tests/test_year_2024_screens.py`, `tests/test_year_2024_schedule_fe_flow.py`.
- **2024 state and niche status:** `state_2024.py` marks all 51 jurisdictions `blocked_source` for 2024 with no 2025 fallback; `niche_2024.py` reports read-only source coverage and not-built engines from the pinned 2024 manifest. 2024 state and niche returns are still **not built**. Tests: `tests/test_state_2024.py`, `tests/test_niche_2024.py`, updated state coverage/registry/entry tests.
- **2018-2023 core printing:** added visually checked maps and a review-copy printer for 2021-2023 (`prior_years/printing_2021_2023.py`) and 2018-2020 (`prior_years/printing_2018_2020.py`; 2018 also includes Schedules 4 and 5). The 2018 Form 1040 map has explicit fields for 12a, 17a-17d and 22; the 2019 map has explicit fields for 11a and 11b; reserved lines (including Schedule C 27b, 2018 Schedule 3 line 52 and 2018 Schedule 5 lines 65/67a/67b) stay unmapped. Print ties use each year's roles (2018 Schedule 1 business income, Schedule 4 SE tax). Every rendered mapped page was inspected. Tests: `tests/test_prior_years_print_2018_2020.py`, `tests/test_prior_years_print_2021_2023.py`; latest focused run: **18 passed, 107 subtests passed**.
- **Web and Android:** automatic encrypted one-person draft now saves in the browser/WebView and offers Resume or Discard after a reload or eviction (`web/api/web_clients.py`, `web/app/worker.js`, `web/app/start.js`, `web/tests/e2e.mjs`; `tests/test_web_recovery.py`). Android owner-signing preflight is fail-closed (`scripts/check_android_signing.py`, `tests/test_android_signing.py`; Gradle and workflows updated). Owner keystore secrets and a real-device in-place check remain open; full Windows parity is still not claimed.
- **Errors and diagnostics:** plain `ValueError` refusals are **0** (were 8). All legacy custom `*Error` classes now inherit `DiagnosticError`; message-only raises build a Diagnostic through the shared adapter while keeping the original message text. Internal storage/UI exceptions (storage, permissions, runtime) are classified as non-refusal sites in the audit. `docs/REFUSAL_AUDIT.md` regenerated: **8,752 refusal sites, 8,752 structured, 0 plain, 0 other custom errors**. Exact field/fix review remains for messages that name no form or line. Tests: refusal audit, ratchet, adapter and diagnostics suites: **52 passed, 9 subtests passed**. A broader 56-module run: **610 passed, 1 skipped, 170 subtests passed**; 3 known pre-existing failures remain (`test_field_map_generated` on `1065x-2025.json` key `p3:IV.1`, its unknown-form/year check, and `test_year_2024_form8995a::test_2026_still_refused` because 2026 Form 8995-A became provisional).
- **Still open:** 2018-2023 deeper rules (Schedule D Tax Worksheet, EIC/credits, Forms 8615/6251/8960/8995, Schedule 1 worksheets), business/niche/state returns and screens; 2024 remaining return types (1040-NR, 1041, 990, 706, 709) and 2024 state/niche engines and pinned state sources; 2024 Schedule F/E UI verification; 2020 unemployment exclusion confirmation; Android owner key, real-device check and full parity; exact form/line/fix review for adapter-derived diagnostics. No return is filing-ready. Full suite, real browser e2e, Android build/device, Windows and Tk checks were not run.

## 2026-12-29: Federal 2026 remaining pass (calculator flow, business pages, screens/maps, extra forms, state status)
- Section plan: `docs/plans/FEDERAL_2026.md`.
- Sources: irs.gov re-checked 2026-12-29; final 2026 `i1040gi`, Schedule A, 8949, Schedule D instructions, 8995, 8995-A, 1120, 4562 and 4797 are still 2025 revisions or drafts only. No draft used and no new 2026 pin added. All 126 pinned 2026 PDFs are present in `references/federal/irs/2026/` and hash-verified (29 re-fetched and verified).
- Calculator flow: `taxora/calculator_flow_2026.py` validates built 2026 calculator results and maps them to Form 1040 Schedule 1/2/3 or the 2026 capital path; `form1040_from_data(tax_year=2026)` accepts 28 named calculator keywords or a `calculators` mapping (Schedule B/E/F, Forms 461, 4835, 5329, 4137, 8919, 8959, 2441, 8880, 5695, 8801, 8839, 8941, 8396, 8859, 4952, 4972, 6781, 8582, 8606, 6252, 4684-B, 8824, 8962, 3800, 8829). Duplicate leaves, wrong tax years and 2025 results refuse; provisional source keys propagate. `form1040_print_2026.py` now lists the unprinted supporting forms on the cover (including Forms 4972, 8962 and 3800).
- Extra 2026 forms: Forms 3468, 3800 and 8962 accept `tax_year=2026` on the pinned 2026 form face with 2025 instructions/figures as PROVISIONAL placeholders (`f3468`, `f3800`, `f8962` added to `provisional_2026.CHANGE_LATER`). Form 8962 uses the 2026 face where lines 28-29 are reserved and routes net PTC to Schedule 3 line 9 and excess advance PTC to Schedule 2 line 1a; Form 3800 line 38 routes to Schedule 3 line 6a. Form 8993 2026 now refuses with the changed-face blocker, and `form1120_chain.py` passes `tax_year` so 2026 Form 1120 cannot silently use the 2025 Form 8993 path.
- Business pages: `taxora/business_2026_pages.py` adds Form 1065 Schedule B/K/L/M-1/M-2/K-1/summary, Form 1120-S Schedule B/K/L/M-1/M-2/K-1/summary and the one-page Form 1120-H return helper from reviewed entries and the printed 2026 form faces. All carry `instructions_reviewed=False`, `can_file=False`, `can_efile=False`; 2026 business PDF/return/print sets still refuse.
- Screens/maps: `taxora/screens_2026.py` now has 37 screens (`entry-2026`), adding Forms 2441, 461, 4835, 4970, 5329, 8582, 8801, 8829, 8839, 8941, 4972, 6781, Schedules B/C/E Part I/F and a calculate-only Form 1120 provisional screen. Fifteen new visually checked 2026 maps (1040sb, 1040sc, 1040se, 1040sei, 1040sf, 2441, 461, 4835, 4970, 5329, 8582, 8801, 8829, 8839, 8941) bring `print_2026.Print_FORMS_2026` to 38 and `CALCULATOR_FORMS` to 27. The `1040se` map covers column A property lines only; reserved lines stay unmapped.
- States: `taxora/state_2026.py` marks all 51 jurisdictions `blocked_source` for 2026 with unblock steps; `state_registry`, `state_coverage.coverage(2026)` and `entry_states.review_saved(..., 2026)` refuse 2026 state returns and never fall back to 2025. 2025 behavior is unchanged.
- Tests: `tests/test_year_2026_calculator_flow.py` (18), `tests/test_year_2026_extra_forms.py` (12), `tests/test_business_2026.py` (17), `tests/test_state_2026.py` (9), updated `tests/test_screens_2026.py`, `tests/test_print_2026.py`, `tests/test_provisional_2026.py` and `tests/test_year_2026_from_data.py`. Focused 2026 + business + state + print suite: **351 passed, 78 subtests passed** (last run 2026-12-29; 27 test modules).
- Still open/blocked: final 2026 sources listed above; Form 1120 PDF/return/print sets; Form 8993 2026; Schedule 1 worksheets, Schedule D Tax Worksheet/28%/1250 and 8949 rows; listed-property limits; 2026 business return sets and PDFs; `1040s1a` and other non-calculator 2026 maps; saving 2026 screen entries; main-window 2026 screens; 2026 states; e-filing. No return became filing-ready.

## 2026-12-29: Federal 2025 remaining pass (EIC/1040-V, Schedule J SDTW, ledger and entry-grid gaps, 1045/1139, 2026 references, historical audit)
- Section plan: `docs/plans/FEDERAL_2025_REMAINING.md`.
- Calculate: `Schedule EIC` and `Form 1040-V` are now wired in `taxora/support_calcs.py` and `taxora/form_calcs.py` (`CALCS` 129 forms). Schedule EIC figures the lines 4a/4b check boxes from each child row and reviewed younger/student/disabled answers; Form 1040-V validates and formats line 3 (or the reviewed Form 1040 line 37 amount). `print_from_calc.entry_values` now accepts check-box `cbN` result keys. Forms 1045 and 1139 are wired too, including line 1a-1c / 1a-1d, per-year before/after columns, line 33 / 29, optional eligibility, direct deposit answers and lettered attachment workpapers. Tests: `tests/test_remaining_2025_calcs.py`.
- Schedule J: `taxora/schedule_j_1040.py` now requires `year_facts` for 2022-2025 when line 2b is more than zero and computes the 2022-2025 Schedule D Tax Worksheet path with one third of lines 2b and 2c allocated to each base year and the prior-year printed rate schedules; the old review note is gone. `schedule_d_tax_worksheet.py` gained 2022/2023 thresholds (pinned `i1040sd--2022.pdf` / `i1040sd--2023.pdf` added to `data/irs-2018-2023-pdf-sha256.json`) and `force` / `rate_schedules` modes; `individual_regular_tax.ordinary_tax` now handles 2022/2023. Tests: `tests/test_schedule_j_1040.py`, `tests/test_schedule_j_sdtw.py`.
- Fixed-asset ledger: section 179 recapture and partial-use disposals are built in `taxora/fixed_asset_ledger.py` (Form 4797 Part IV section 179 column; business-use allocation for partial-use dispositions). `_NOT_BUILT` now contains only `state schedules`; listed-property disposals and section 179 recapture on disposed property stay refused. Tests: `tests/test_fixed_asset_ledger_gaps.py` and existing ledger tests.
- Entry grids: W-2 boxes 15-20 now produce state/local wage records, state-entry withholding and totals in `Result.state_wages`, and `Workspace.apply_grids` stores/clears them in `state_entries` for supported state destinations. Rental and K-1 passive losses use `form8582_allocation.allocate_8582` when filing status, modified AGI, participation and prior unallowed losses are present; otherwise the existing check notes and manual allowed-loss path remain. Tests: `tests/test_entry_grids_wiring.py` (and `tests/test_entry_grids.py` updated for the removed unused-box note; that UI test needs tkinter).
- Forms 1045 and 1139 letter detail: `letter_detail` workpapers and optional `detail=` on `calculate` cover the line 1 letters, the full 2025 What To Attach checklist, per-line computation/statement/explanation requirements and reviewer confirmations; existing calculate calls stay compatible. Tests: `tests/test_1045_1139_letter_detail.py` and existing form tests.
- Forms 8867, 5472, 8858 and 8938: `taxora/reference_2026_forms.py` plus `print_set.py` resolve the pinned 2026 reference PDFs for a 2025 print set only after SHA-256 verification, force the unverified warning cover, and mark the manifest `template_year=2026`, `reference_revision=2026`, `unverified=true`. Geometry-only positional maps in `data/pdf_field_maps_2026_reference/` are marked `geometry_only` and `usable_for_2025=false`; no verified 2025 screen claims them. Tests: `tests/test_reference_2026_forms.py`, `tests/test_unverified_print_warning.py`.
- Historical rule years: `scripts/check_historical_rule_years.py`, `docs/HISTORICAL_RULE_YEARS.md` and `tests/test_historical_rule_years.py` audit 2010-2024: 0 verified, 7 partial (2018-2024), 8 missing (2010-2017), 0 blocked as whole years (2020 unemployment exclusion is a blocked component). No year is filing-ready.
- Still open: state schedules in the fixed-asset ledger, listed-property disposals, section 179 recapture on disposed property, K-1 estate/trust losses, unsupported state/local destinations, 2010-2017 official pins and engines, and the remaining checklist/UI items. No return became filing-ready.

## 2026-12-29: niche federal 2025 pass (maps, Calculate adapters, K-2/K-3, M-3, review copies)
- Section plan: `docs/plans/NICHE_FEDERAL_2025.md`. 187 visually checked 2025 maps now have screens (93 niche titles). New maps/screens: 1120-F, 1120-L, 1120-PC, 1120-REIT, 1120-RIC, 1120-FSC, 1120-IC-DISC, 4626, 4720, 5227, 5471, 8865, 3468, 4136, 1118, 8288 (Rev. January 2023, pinned in force for 2025), 8805 (Rev. November 2019, pinned in force for 2025; source URL fixed to the pinned `f8805--2019.pdf`), Schedule PC (Form 706), Schedule M-3 (Form 1120-F), Schedules K-2/K-3 (Form 1120-S), and Schedules K-2/K-3 (Form 8865). Existing 1065 Schedules K-2/K-3 maps extended to all 19/21 pages while preserving the Part IV named keys. All new map pages were rendered and looked at; duplicate widget names were checked (one map key per box).
- Calculate adapters: new `taxora/niche_calcs_estate.py`, `niche_calcs_exempt.py`, `niche_calcs_intl.py` and `niche_calcs_corp.py`, registered in `taxora/form_calcs.py` (`CALCS` now 125 forms). Covers 706, 706-GS(D), 706-GS(D-1), 706-GS(T), 706-NA, 706 Schedule R, 709, 709-NA, 1041-QFT, Schedule D (1041), Schedule K-1 (1041), 1041-T, 990 (whole-return core plus schedules A-O, B, EZB), 990-EZ core, 990-PF, 990-T, 990-T Schedule A, 4720, 5227, 1040-NR and Schedules A/NEC/OI/P, 8804, 8804 Schedule A, 8805, 8621, 8840, 8843, 8854, 5471, 8865, 1120-F/FSC/IC-DISC, 1120-C/L/PC/REIT/RIC, 4626, 3468, 4136, 1118, 4970, 4972, 6198, 172, 8082, 8282, 8892 and 8978. Simple money lines come from the screen; lists, prior-year figures and nested inputs use documented JSON answers. Blank calls refuse and all adapters call the existing engines without new tax rules.
- Whole-return wiring: `taxora/niche_return_integration.py` moves Form 4626 line 13 into Form 1120 Schedule J line 3 (conflicting hand entry refused), places a reviewed Form 1118 input set on Schedule J with duplicate-line refusal, and returns Form 8804 plus its Form 8805 statements from one reviewed engine. Existing 1041 `form172`/`form1041t`, 1120 Schedule M-3/Form 1118 and 1040-NR chain paths are covered by tests.
- No-fillable forms: Forms 8985, 8986 and Schedule R (Form 990) have XFA/placeholder PDFs with no AcroForm widgets. `taxora/review_copy_pdf.py` now makes plain one-or-more-page review copies for 8985, 8986 partner statements and Schedule R (990); every page says `REVIEW COPY - NOT AN OFFICIAL IRS FORM`. Official-PDF filling stays unavailable and is not claimed.
- Tests: new `tests/test_niche_calcs_{estate,exempt,intl,corp}.py`, `tests/test_niche_return_integration.py`, `tests/test_review_copy_pdf.py`; existing form-calc, form-screen, niche-print and K-2 Part IV tests pass; `tests/test_form_screens.py` 35 tests, `tests/test_form_calcs.py` and niche suites 100+ passed. A synthetic fill of all 25 new/extended maps through the official PDF filler succeeded. Still open: see `KNOWN_ISSUES.md` (2026-12-29 niche entry).

## 2026-12-29: state and local tax pass 4g (KY business returns, OH CAT/RITA/CCA, IL-1041/MN M2, second reviews 4d/4e, review fixes)
- Kentucky: new `state_ky_720.py` (Schedule L, Form 720 Parts I-III), `state_ky_pte.py` (PTE Parts I-III, built-in gains and excess net passive income tax worksheets), `state_ky_720u.py` (Form 720U page 1 and Schedule U9 combined totals) from six pinned 2025 revenue.ky.gov PDFs; screens KY Form 720/PTE/720U; maps KY-720 (82 lines, pages 1-5), KY-PTE (58 lines, pages 1-4), KY-720U (17 lines, page 1 and U9); `tests/test_state_ky_business.py` (17 tests). Not built: unitary schedules U1-U8/U10 detail and per-member columns, U2 exempt-member $0 LLET rule, combined offset netting, Schedule K/K-1, composite/nonresident withholding, Form 2220-K, Schedule TCS, Schedule L maps; credits/payments entered only.
- Ohio: new `state_oh_rita_schedules.py` (`compute_rita_schedule_p`, `compute_rita_worksheet_r`), `state_oh_cat.py` (`compute_oh_cat` calendar 2025: $6M exclusion, 0.26%, four quarterly returns; electronic-only so no map), `state_oh_cca_loss.py` (`compute_cca_loss_worksheet`, CCA Form 120-17-BR Schedule Y Part B); four 2025 official PDFs pinned; screens OH RITA Schedule P / Worksheet R / OH CAT quarterly / OH CCA loss worksheet; maps OH-RITASP (38 lines), OH-RITAR (15), OH-CCALOSS (108); `tests/test_state_oh_cat_rita.py` (14 tests). Not wired into existing `compute_rita37`/`compute_cca_business` yet; no municipality names printed; JEDD/JEDZ not built.
- Fiduciaries: new `state_il_1041.py` (`compute_il1041`, lines 1-61 with trust replacement tax) and `state_mn_m2.py` (`compute_m2`, lines 1-42 with 2025 rate schedule); IL-1041 and M2 PDFs/instructions pinned; screens IL IL-1041 / MN Form M2; maps IL-1041 (64 lines, pages 1-3), MN-M2 (42 lines, pages 1-3); `tests/test_state_fiduciary_il_mn.py` (15 tests). Not built: IL beneficiary columns/Schedule NR; Schedules CR/1299-D/4255/NLD, IL-477, Schedule D detail, K-1-T; M2 lines 44-77 detail/allocation, M2NM, M2SB, NIIT, M1LS, M2MT, Schedule EST, Schedule KF, penalty/interest formulas.
- Second reviews: `docs/state_review_4d.md` (pass 4e fixes + nonresident fiduciary schedules) and `docs/state_review_4e.md` (sample of 8 earlier-built individual modules; CA/MA skipped because pinned PDFs are not on disk). Fixes applied from the reviews: NJ-1040 and NJ-1040NR no longer zero the tax at the $10,000/$20,000 filing threshold (lines 43/40 use the tax table; tests updated); GA Form 500 Low Income Credit defaults to 2 exemptions for MFJ/QSS and line 22 is capped at line 16 instead of refused (tests added); NM FID-B Schedule 1 caps at 100% whenever a loss was allocated outside New Mexico; NM FID-B Schedule 2 refuses a dropped positive factor unless `election=True`; NJ-1065 accepts partner code PI; NYC-202/204 `nol_loss` uses line 10 before any prior-year NOL deduction; unverified label wording covers both refused access and unpinned forms. Open low items from 4d: KS K-41 fiduciary_percent cross-check, DE Schedule C eligibility gate, DE/WV whole-dollar rounding, NM FID-CR instruction line reference note.
- Checks: full state suite + entry/print/activation/coverage/map-key 1889 passed, 3 skipped, 3824 subtests; `state_review_sheet.py --check`, `audit_refusals.py --check` (8,418 sites) and `release_check.py` pass; `git diff --check` clean.

## 2026-12-29: state and local tax pass 4f (Philadelphia NPT and BIRT)
- New `state_pa_phila_business.py`: Philadelphia 2025 Net Profits Tax (`compute_phila_npt`: lines 1-21c, Worksheets C/D/E/K, resident 3.74%/1.5%, nonresident 3.43%/1.5%, 60% BIRT credit, $100 estimate rule, overpayment split) and BIRT (`compute_phila_birt` page 1 plus Schedules A, B, C-1, D, E and SC) from the pinned official 2025 forms and the newly pinned 2025 general instructions PDF. Entry screens PA Philadelphia NPT and PA Philadelphia BIRT, maps PA-PHINPT (25 lines) and PA-BIRT (14 lines, page 1 only), `tests/test_state_pa_philadelphia_business.py` (15 tests). Not built: BIRT second-year quarterly installment election, BIRT-EZ, BIRT-HJ, acquired-loss Schedule LCF computation, NPT Extension worksheet; penalty/interest is entered only; BIRT schedule helpers have no separate screens or maps.
- Checks: PA state tests + print/entry/activation/coverage/map-key 126 passed, 2 skipped, 1694 subtests; `state_review_sheet.py --check`, `audit_refusals.py --check` (8,330 sites) and `release_check.py` pass.

## 2026-12-29: state and local tax pass 4e (reviews 4b/4c and fixes, nonresident fiduciary schedules, map-key fix, gap inventory)
- Independent AI reviews 4b (OH, NYC business, NJ) and 4c (NC, PA-40 schedules, 12 fiduciary returns, WI schedules, local/misc) are recorded in `docs/state_review_4b.md` and `docs/state_review_4c.md` (not preparer sign-offs). All pins and new maps matched SHA-256.
- Fixes from review 4b: NYC-2S refuses a Schedule B line 11 loss (instructions require NYC-2); NJ-1065 treats an omitted line 4 as zero; NJ-1065 column K requires every partner to be an individual, trust or estate; NJ-HCC computes part-year Part III with resident months instead of 12 (booklet p. 41); NJK-1 line 1 uses the profit or loss share by each column's sign; Cincinnati uses "less than $10" (exactly $10 due and refundable); NYC-202S/204 `nol_loss` excludes the unused exemption/allowance; NYC-2 captions document that gross receipts used for Schedule A line 3 at 100% allocation must be the Schedule F NYC receipts figure.
- Fixes from review 4c: Philadelphia Employee Earnings Tax income-based rate follows the form's OR rule (lines 4/7/10/13 zero, eligible compensation on 5/8/11/14 at 1.5%; blended formula removed); KS K-41 interest is entered only (the pinned booklet prints no rate; interest_months refused); WI Form 2 Schedule NR and 2K-1 screens now carry the UNVERIFIED label (not pinned; revenue.wi.gov download timeout) with the module note; NC D-403 Part E loss clamping, OK 513-NR line 38 subtraction and TX 05-169 item 14 rounding documented in docstrings, with a NC loss-partner test.
- Nonresident fiduciary schedules: KS K-41 Parts II-IV (`compute_k41_part2/3/4`, nonresident `compute_k41`), WV IT-141 Schedule NR (`compute_schedule_nr`), NM FID-1 FID-B Schedules 1-2 (`compute_fid_b_schedule1/2`, `compute_fid_b`), FID-CR (`compute_fid_cr`), FID-D (`compute_fid_d`), DE FID-BEN (`state_de_fid_ben.py`, `compute_fid_ben`) and DE Schedule C (`compute_de_schedule_c`) feeding FID-TAX line 6. Pins FID-BEN (DE) and 2025fid-cr.pdf (NM); map DE-FIDBEN; `tests/test_state_fiduciary_nr.py` (22 tests). DE FID-TAX nonresident sourcing stays refused (the pinned instructions define no worksheet).
- Print-map key bug fixed: MN-LTI, MN-MA and AL-40NR maps had uppercase line keys that never matched lower-cased results; maps and configs fixed (MN-MA keeps page 1), and `tests/test_map_key_case.py` checks every map/config for lowercase keys plus rendered text. No other map had the bug.
- `docs/STATE_GAPS_CURRENT.md` added: per-state inventory from code (447 entry screens, 693 print maps, 45 pin files, 221 state test files; 46 built + LA partial, 0 filing-ready; only MI unverified by coverage). Top remaining items: WI NR/2K-1 pins/maps, NYC-2A/222/Schedule D, PA-40 Schedules D-1/D-71/19/DC/F/C-2, Philadelphia NPT/BIRT calculations, OH CAT/RITA Schedule P/CCA worksheet, KY 720 family, UT TC-20/20S/65, missing fiduciary modules (CA 541, IL/MA/MN/WI/MI), typed credits/penalties/K-1s/member lists/combined returns, and the blocked MI/TN/NH/AK/WA forms.
- Checks: state suites + entry/print/activation/coverage/map-key tests 1827 passed, 3 skipped, 3666 subtests; `state_review_sheet.py --check`, `audit_refusals.py --check` (8,294 sites) and `release_check.py` pass.

## 2026-12-29: state and local tax pass 4d (nonresident return verification, NYC-2, independent review 4a)
- Nonresident/part-year returns that were already built were verified against their pinned 2025 forms and fixed where wrong: MN Schedule M1NR map used uppercase keys so lines 1-25 never printed (map rebuilt, keep pages 1-2; below-minimum line 29 and the 5-place factor fixed); CT-1040NR/PY divided by zero when CT AGI is 0 and CT-source income is a loss; VA 760PY spouse_days refusal message clarified; DE PIT-NON line 45 other-state credit is now allowed only for part-year filers (`part_year=True`); AZ/OR source citations corrected. New tests: `tests/test_state_nr_mn_mo.py` (17), `test_state_nr_az_or.py` (5), `test_state_nr_ct_ok_va.py` (9), `test_state_nr_sc_ia_ks_de.py` (20). AZ 140PY/140NR, OR-40-N/P, CT-1040NR/PY, OK 511-NR, VA 760PY, SC Schedule NR, IA 126, KS Schedule S, DE PIT-NON, MN M1NR and MO-NRI were already built with screens and maps.
- NYC-2 full Business Corporation Tax return built in `state_ny_business.py` (compute_nyc_2: Schedules A/B/C/H, rates, capital base, credits, prepayments), map NY-NYC2 (78 lines) and screen. NYC-2A combined return, NYC-222 and Schedule D stay entered or not built.
- Independent AI review 4a (`docs/state_review_4a.md`; not a preparer sign-off): all pins were hashed and 3-6 rules per state checked for ME, RI, VT, UT, KY and MS. Four issues were found and fixed: MS 80-401 code 60 (MFLEX) is now in the no-carryover set with refusal tests; Utah code 01 at-home parent credit now requires the at-home parent's W-2 wages plus Schedule C gross income of $3,000 or less (new inputs and tests); RI-1040H wording changed to questions A-E including the income limit; `docs/STATE_REVIEW.md` regenerated from current coverage (the old copy was stale). ME/RI/VT/UT/KY core rules had no other mismatch.
- Checks: state suites 1794 passed, 3 skipped, 3558 subtests before the review fixes; after the fixes UT/RI/MS plus coverage/print/entry 239 passed, 2 skipped, 1621 subtests; `state_review_sheet.py --check`, `audit_refusals.py --check` (8,190 sites) and `release_check.py` pass.

## 2026-12-29: state and local tax pass 4c (PA-40 schedules, NC tests, local/misc forms)
- Pennsylvania PA-40 schedules: new `compute_schedule_c1`, `compute_schedule_c`, `compute_schedule_gl`, `compute_schedule_nrh` and `compute_schedule_oc` in `state_pa_schedules.py`, five entry screens, five print maps (PA-C, PA-C1, PA-GL, PA-NRH, PA-OC) and `tests/test_state_pa_missing_schedules.py` (21 tests). Schedule OC is the 2025-folder PDF; pa.gov only posts current C/NRH/G-L revisions (03-26/03-24), so those pins say so in the note. Rules were checked against the official instructions (G-L Example 2 matches). Line 37a-37j items, C-2, the G-L Section II source worksheet and non-amount OC columns are not mapped/printed.
- North Carolina: D-403/D-407 verified against the pinned 2025 forms and instructions; NC-NPA form pinned; one new D-403 refusal (Foreign Gov partner). `tests/test_state_nc_d403_d407.py` (12 tests). Maps cover D-403 Part 1 and D-407 page 1 only.
- Local/misc: Missouri Schedule PTE-BD, St. Louis E-1CR (2026-season form with blank year box, pinned like the existing E-1/E-234), New Mexico Form PTE (lines 1-46), New Mexico CIT-1 page 2 map, Texas 05-169 map, Philadelphia School Income Tax and Employee Earnings Tax (`state_pa_philadelphia.py`) now have calculations, maps and screens; pins added for TX 05-160/05-102/05-167, CO DR 0112CR, Philadelphia NPT/BIRT. `tests/test_state_locals_misc.py`. Blocked or not built: MO-NAI (only Revised 12-2026 is posted), Wilmington WCWT-6, Louisville OL-3, KC RD-108 and the KC RD-109NR page (403); the official undated Kansas City packet is not pinned, so the KC function stays UNVERIFIED.
- Checks: state suites 1737 passed, 3 skipped, 3509 subtests; `scripts/audit_refusals.py --check` (8,173 refusal sites), `scripts/release_check.py` and `git diff --check` pass.

## 2026-12-29: state and local tax pass 4b (New Jersey partnership/schedules, fiduciary maps, NC business/fiduciary)
- New Jersey 2025: 22 official pins (NJ-1065, NJK-1, NJ-CBT-1065, NJ-BUS-1/2, NJ-COJ, NJ-DOP, NJ-HCC, NJ-2210 and instructions; 2025 editions from nj.gov `/pdf/partnership/2025/` and `/pdf/other_forms/tgi-ee/2025/`). New `state_nj_1065.py` (NJ-1065 lines 1-26 with NJ-NR-A factor, Partners Directory, NJK-1s; NJK-1; NJ-CBT-1065) and `state_nj_schedules.py` (BUS-1, BUS-2, COJ, DOP, HCC Worksheet L, 2210 Parts I-II/Option 1). Eight maps and nine entry screens; NJ-HCC has no amount boxes so it has no map. NJ-2450 2025 was not found and CBT-160-P is not built.
- Fiduciaries PA/MO/OK/WI: fixed PA-41 Schedule N allocation columns and exposed nested Schedule N on the PA-41 screen; verified OK 513-NR and WI Form 2 Schedule NR/2K-1 (the Wisconsin PDFs still time out in the shell, so they stay unpinned with no maps); five print maps (PA-41N, PA-41RK1, PA-41NRK1, MO-NRF, OK-513NR) and `tests/test_state_fiduciary_pa_mo_ok_wi.py`.
- North Carolina 2025: official D-403/D-403A and D-407/D-407A PDFs pinned; new `state_nc_partnership.py` (compute_d403) and `state_nc_fiduciary.py` (compute_d407), entry screens and maps NC-D403/NC-D407. Tests, visual map checks and a source review are still pending.
- Checks: state suites 1686 passed, 3 skipped, 3347 subtests; `scripts/audit_refusals.py --check`, `scripts/release_check.py` and `git diff --check` pass. `tests/test_state_coverage.py` now expects only MI as an unverified-source state. Still open: tests for NC D-403/D-407, PA-40 schedules, local and misc forms, NYC-2, MI, TN/NH/AK/WA.

## 2026-12-29: state and local tax pass 4a (states active by default, official sources, printing)
- Scope switch: under the owner's direction, state packages are active review copies by default (`release_scope.py`: TAXORA_STATES unset or truthy = on; explicit `0`/off = off; an unknown value fails closed). The 2025 registry lists 46 built packages and 1 partial (LA); NV, NH, SD and WY stay unsupported and 2024 stays unsupported. `state_coverage.py` and `docs/STATE_REVIEW.md` were regenerated: 47 built_unreviewed/partial_unreviewed packages, 0 filing-ready, 0 preparer sign-offs. The web state years and review sheet follow the new default.
- Official sources replaced the third-party or unverified copies for ME, RI, VT, UT and KY; MS Forms 80-160/80-161 are now verified against pinned official copies, with 80-107, 80-108, 80-401 and 80-205 built from pinned official copies. New official pins cover OH, NYC business returns, fiduciary returns of IN, AZ, CO, OR, KS, DE, WV and NM, and PA/MO/OK/WI fiduciary schedules. ME, RI, VT, UT and KY were removed from the whole-state UNVERIFIED set in `entry_states.py`; only MI stays.
- Printing: 55 new print maps built with `scripts/build_state_print_maps.py` (now uses PyMuPDF when pdftotext/pdftoppm are absent): ME (1040ME, S1A, S1S, NR, PTFC), RI (RI-1040, NR, H), VT (IN-111, IN-112 parts, IN-113), UT (TC-40, TC-40B, TC-40S, TC-40W), KY (740, A, M, P, J, ITC, NP, 2210-K, 741), MS (80-205, 107, 108 A/B/C/IV/N, 160, 161, 401), OH (IT 4708, IT K-1, IT 1041, Cincinnati/Toledo/Dayton/Akron business returns, IT/SD 2210), NYC (202S, 202, 204, 2S), fiduciaries IN IT-41, AZ 141AZ, CO DR 0105, OR OR-41, KS K-41, DE FID-TAX, WV IT-141 and NM FID-1. Each rendered page was looked at.
- New calculations from the pinned 2025 forms and instructions: VT IN-152 and UT TC-40W; KY Schedules P and J, Form 2210-K and Form 741; MS 80-107, 80-108, 80-160, 80-161, 80-401 and 80-205; OH IT 4708/IT K-1, IT 1041, Cincinnati/Toledo/Dayton/Akron business returns and IT/SD 2210; NYC-202S, NYC-202, NYC-204 and NYC-2S; fiduciary IT-41 (IN), 141AZ (AZ), DR 0105 (CO), OR-41 (OR), K-41 (KS), FID-TAX (DE), IT-141 (WV) and FID-1 (NM); PA-41 Schedule N/RK-1/NRK-1, MO-NRF, OK 513-NR and WI Form 2 Schedule NR/2K-1 (the last group has calculations and screens only so far; maps and tests are next). Rule fixes from the source checks: ME tax table first row, KY Family Size Tax Credit table, RI tax table and schedules, VT rounding, MS credits.
- Tests: state tests plus entry, print, activation, coverage, scope and registry suites: 1640 passed, 3 skipped, 3185 subtests. Still open after this checkpoint: maps and tests for the PA/MO/OK/WI fiduciary calculations and WI pins (revenue.wi.gov times out in the shell; the rules were read from official web pages), NJ-1065/NJK-1/CBT-1065 and 2025 NJ schedules, NC D-403/D-407, PA-40 schedules, local and misc forms, NYC-2, MI, TN/NH/AK/WA, an independent second review, and status-file updates.

## 2026-12-28: v7 review supplement applied on 1.0.11
- Applied Taxora_PR25_v7.patch (includes v4 to v6) on e47dbe6. Converted its three plain ValueError refusals in reference_check.py.
- Full suite on Linux: 7581 tests. No new failures except test_every_mapped_check_box_draws, which also fails on e47dbe6 when TAXORA_FM_DIR is set.
- The seven v7 handoff results reproduce exactly. Review-Taxora.ps1 and Windows remain unrun.

## 2026-12-28: version 1.0.11 (v3 handoff patch)
- Applied Taxora_Cumulative_v3.patch on PR 24 head fe12216; all 26 base blobs matched.
- Fixed three regressions found by the full test tree: two plain ValueError refusals in entry_states, the 2026 Schedule A warning no longer naming the 2025 source, and a stale test for the new AGI consistency check.
- Converted 23 plain ValueError refusals in the three new modules to structured refusals. Fixed browser tests that could not pass; web/tests/e2e.mjs passes end to end. Full Python suite: 7469 tests, 17 failures or errors, all also present on fe12216.
- Bumped version to 1.0.11. The three example workpapers reproduce the handoff result files. Windows, live browser use, Android build and filing remain unverified.


## Local v3 review against fe122165
- Added explicit 2025 resident transfers through the review command and Workspace.review_resident. Tests compare 27 synthetic individual cases against manual controls after a client save and reopen. Fixed nested table paths, checkbox and amount validation, and missing-source isolation.
- Selected Linux run with TAXORA_STATES=1 passed 728 of 736 tests with eight skips. Input adapter tests check transport and arithmetic consistency. No independent statutory certification or filing permission.

## 2026-12-27 • Second local review patch
- Added 2026 cash gifts on 12f, active QBI minimum, Schedule A cash floor and section 68 ordering. Internal QBI 13a prints on 13b. Internal Schedule 1-A 13b prints on 13a.
- Connected MS 80-320 to 80-105 and 80-205. Preserved default state flags. Added a local JSON review command and synthetic examples for both years. No filing capability.
- Source checks include IRC 68, 170(p), 199A(i), IRS Form 1040 and draft Schedule A, 8995 and 8995-A, plus Mississippi DOR forms 80320258, 80105258 and 80205258. Drafts remain provisional.

## 2026-12-27 • Review patch against fe122165
- Applied year-specific 2026 QBI, SALT, charity vintage and section 179 inputs to provisional layouts. Added Part III traces and propagated Schedule A warnings.
- Added DE detail groups and MS 80-107 and 80-108 transfers, plus TX reporting status. Reject duplicate state input keys and conflicting table edits. Correct the Form 6765 browser test selector.
- Synthetic Python subset on Linux with TAXORA_STATES=1 ran 320 tests, 317 passed. Two Tk checks lacked a display and the MS reference file check lacked local PDFs. Node syntax check passed. Full browser and platform builds remain untested. No filing or review status changed.

## 2026-12-25 Version 1.0.10, checklist push: 4137/4868/8919/8959/2441 Calculate, 1040-X/1120-X fields, 8810/1065-X maps
- Calculate adapters (`taxora/support_calcs.py`, `taxora/form_calcs.py`): wired Form 4137 (line 1 employer rows and lines 5, 8), Form 4868 (line 6 from lines 4, 5 and 7, due dates and confirmation number), Form 8919 (line 1 firm rows and line 8), Form 8959 (source lines and filing status) and Form 2441 (line 2 person rows, Part III benefits and line 30/31), for 58 Calculate forms in total. Form 2441 line 8 is now the ratio key `p1:8`; Form 4868 lines 4-7 now use numeric map keys. Tests: `tests/test_new_support_calcs.py`.
- Form 4868 (`taxora/form4868_extension.py`): fiscal-year due dates (`tax_year_end`), out-of-country and 1040-NR no-wage dates, the page 4 paper mailing address table (`filing_address`) and the electronic payment confirmation number. Tests: `tests/test_form4868_extension.py`.
- Form 1040-X (`taxora/form1040x_amended.py`): optional filing status, presidential fund self/spouse, NOL and general business credit carryback flags, one-line explanation, up to four Part I dependents with check boxes, more-than-four flag, and lines 25/27 dependent count columns (B = C - A). Tests: `tests/test_form1040x_amended.py`.
- Form 1120-X (`taxora/form1120x_amended.py`): optional Questions A/B with election text, explanation, carryback claim, and a refusal that routes quick refunds of estimated tax to Form 4466. Tests: `tests/test_form1120x_amended.py`.
- Print maps and screens: reviewed semantic maps for Form 8810 (20 fields, page 1) and Form 1065-X (221 fields, pages 1-4, six unused text widgets recorded as refused) in `data/pdf_field_maps/` and `data/pdf_captions/`, built by `scripts/build_8810_1065x_maps.py` and visually checked from rendered pages. Tests: `tests/test_form_screens.py`.
- Docs: `COMPLETION_CHECKLIST.md` (15.2, 15.2a, 8.15), `docs/WHAT_IS_LEFT.md` (checklist counts corrected to 46 done / 63 partial / 2 to do / 4 UI-later; 164 maps; 58 Calculate forms) and `docs/PARITY_MATRIX.md` updated; `docs/REFUSAL_AUDIT.md` regenerated: 7,706 refusal sites (6,632 structured, 8 plain ValueError, 1,066 other custom errors).
- Still open in this area: Forms 1045 and 1139 are not wired to Calculate; Schedule EIC and Form 1040-V remain collect-and-print; Form 4136 and 1118 print maps; Form 2441 line 19-21 married filing separately rules; Form 4137 50% penalty and Form 1040-SS Part I routing; Form 8919/8959 whole-return wiring. Owner-only checks remain open.
- Verification: focused suite 106 passed (new adapter, 4868, 1040-X, 1120-X, screens, 2441, 4137/8919 and 8959 tests); `scripts/audit_refusals.py`, `--check`, `scripts/release_check.py`, `compileall` and `git diff --check` passed. Not run: full suite, browser e2e, Android/Windows builds, Tk real-window checks, real OCR and e-filing.

## 2026-12-25 Version 1.0.10, checklist push: five more Calculate forms, 1045/1139 gates, listed-property recapture
- Calculate adapters (`taxora/support_calcs.py`, `taxora/form_calcs.py`): wired Form 1040-SR (24 input lines across pages 1-3, `form1040_chain.chain`), Form 8889 (Parts I-III with twelve monthly coverage facts), Form 8993 (columns A-C flattened and reviewed QBAI/gross-up questions), Form 7203 (K-1 boxes, up to three loans and carryover as JSON) and Form 8611 (building workpaper facts; lines 4, 6, 8, 16 and 17 stay manual), for 29 Calculate screens in total. Still collect-and-print only: Schedule EIC and Form 1040-V. Tests: `tests/test_new_support_calcs.py`.
- Forms 1045 and 1139 (`taxora/form1045.py`, `taxora/form1139.py`): added reviewed `eligibility()` gates (claimant/entity, 1-year/12-month deadlines, original-return timing, farming or insurance NOL only for a 2025 loss, section 965 rules, 2-year NOL, 3-year net capital loss and 1-year unused credit limits) and `direct_deposit()` validation/screen fields for line 34/30 routing, account and checking/savings boxes; `calculate(..., deposit=...)` includes them only when a refund is due. Tests: `tests/test_form1045.py`, `tests/test_form1139.py`, `tests/test_form1045_1139_print.py`.
- Fixed-asset ledger (`taxora/fixed_asset_ledger.py`): added section 280F(b)(2) listed-property recapture for a later-year asset whose reviewed MACRS qualified business use falls to 50% or less. With reviewed `prior_depreciation` and `ads_recovery_years`, it recomputes prior ADS straight-line depreciation, reports the excess in `listed_property_recapture` and `form_4797_part_iv` (column `section_280f_b_2`, lines 33-35), uses ADS for the current year and increases adjusted basis by the recapture. Hand-checked against the Publication 946 (2025) chapter 5 example: prior allowed $16,618, recomputed ADS $12,600, excess $4,018, current ADS $3,600, adjusted basis $1,800. Tests: `tests/test_fixed_asset_ledger.py`, `tests/test_fixed_asset_ledger_ads.py`.
- Docs: `COMPLETION_CHECKLIST.md` (9.6 and 15.2a), `docs/WHAT_IS_LEFT.md` and `docs/PARITY_MATRIX.md` (Calculate 29 forms) updated; `docs/REFUSAL_AUDIT.md` regenerated: 7,671 refusal sites (6,597 structured, 8 plain ValueError, 1,066 other custom errors).
- Still open: Schedule J Schedule D Tax Worksheet path, 1045/1139 letter detail, partial-use ledger dispositions, section 179 recapture, and print maps for 1065-X, 4136, 8810 and 1118 (unapproved drafts were removed). Owner-only checks remain open.
- Verification: focused suite 116 passed, 96 subtests passed; audit/document/map tests 74 passed, 3 skipped, 9 subtests passed; `scripts/audit_refusals.py --check`, `scripts/release_check.py`, `compileall` and `git diff --check` passed. Not run: full suite, browser e2e, Android/Windows builds, Tk real-window checks, real OCR and e-filing.

## 2026-12-25 Version 1.0.10, checklist push: Calculate buttons, ledger limits, readiness gate, practice desk
- Calculate buttons (`taxora/form_calcs.py`, new `taxora/support_calcs.py`, `taxora/print_from_calc.py`): wired 5329, 8859, 6781, 1040-X, 1120-X (including dotted column cells), 8995-A Schedules A and D, 8825 Schedule A, 1120-S Schedule D, Schedule R (Form 1040) and Form 1040-ES, for 20 Calculate screens in total. New tests: `tests/test_support_calcs.py`, `tests/test_dotted_calcs.py`, `tests/test_calcs_extra.py`. Still collect-and-print only: 1040-SR, Schedules 1-A, EIC, H, J, 1040-V, 7203, 8611, 8889, 8993, 1120 Schedule N.
- New calculations: `taxora/schedule_r_1040.py` (Schedule R Part III lines 10-22 from the pinned 2025 map/captions; `tests/test_schedule_r_1040.py`, 24 tests) and `taxora/form1040es.py` (2025 Form 1040-ES Estimated Tax Worksheet lines 1-15 from the pinned 2025 map/captions and 2025 tax rules; `tests/test_form1040es.py`, 14 tests). Not wired into whole-return flow; Schedule R credit is reported for Schedule 3 line 6d. Forms 1045/1139 and Schedules H/J remain open.
- Fixed-asset ledger (`taxora/fixed_asset_ledger.py`, `tests/test_fixed_asset_ledger.py`): added `section_179_part_i()` and `build_ledger(..., section_179_inputs=...)` for Form 4562 Part I lines 1-13 (phase-out, carryover, reviewed business-income limit), and optional per-asset `listed_property` facts mapped to the existing 2025 listed-property annual limits (`form4562_listed_property`); listed-property amounts route to Part V lines 25/28/29 and refuse disposals or 2026 provisional listed-property use. Remaining open: ADS, mid-month real property, section 280F recapture, partial-use disposals, state schedules; the business-income amount is a reviewed input.
- Filing-readiness gate (`taxora/package_assembly.py`, new `tests/test_package_readiness.py`): `assemble_2025_1040_draft_package` now includes `filing_readiness` and its digest, keeps draft assembly allowed, and refuses `fileable=True` while blockers remain. Still open for item 2.6: print-set and Tk review-screen wiring.
- Practice desk (`taxora/practice.py`, new `tests/test_practice_gaps.py`): `signature_report` lists required/present/missing client signatures for a client-year return; `BillingLedger.add_tax`, `apply_discount` and `write_off` adjust invoices in exact cents; due dates cover 1065, 1120-S, 8804, 1120, 1120-H and 1041. Still open: Tk screen wiring, persisted per-case requirement lists, separate persisted adjustment breakdown.
- Docs: `docs/REFUSAL_AUDIT.md` regenerated: 7,524 refusal sites (6,451 structured, 7 plain ValueError, 1,066 other custom errors). `COMPLETION_CHECKLIST.md`, `docs/PARITY_MATRIX.md` (Calculate 20 forms) and `docs/WHAT_IS_LEFT.md` updated.
- Verification: `py_compile` passed; `scripts/audit_refusals.py --check`, `scripts/release_check.py` passed; focused pytest run: 261 passed, 3 skipped, 86 subtests passed, plus a later 88-test Calculate-suite run passed. Not run: full suite, browser e2e, Android/Windows builds, Tk screens (no tkinter), real OCR and e-filing.

## 2026-12-25 Version 1.0.10, provisional 2026 placeholders (use 2025, change later)
- Owner direction: use the 2025 form/instructions as a clearly marked placeholder where final 2026 sources are still missing (Batch 6: final `i1040gi`, `f1040sa`, `f8995a`, `f1120`, `f4562`, `f4797`, `f8949` are still 2025 on irs.gov; drafts are not used or pinned).
- New `taxora/provisional_2026.py`: `CHANGE_LATER` registry for `i1040gi`, `f1040sa`, `f8995a`, `f1120`, `f4562`, `f4797`, `f8949`; `warning()` and `mark()` add `provisional_2026: True`, `provisional_sources`, `change_later`, `unverified` (PROVISIONAL 2026 - USES 2025 SOURCES; CHANGE WHEN FINAL 2026 SOURCES POST), `rules_tax_year: 2025`, `can_file: False` and `can_efile: False`.
- 2026 provisional paths: `individual_schedule_a.calculate` (2025 rules, 2025 prior-year opening) and the `form1040_from_data` Schedule A path; `form8995a` and the QBI path; instruction-dependent 2026 Schedule 2/3 lines in `form1040_from_data`; `form1120_chain.compute`/`schedule_j` via `_rule_year`; `fixed_asset_ledger.build_ledger`/`calculate_asset` (Form 4562 and 4797); `form4797.form4797(tax_year=2026)`; `form8949.box_totals`/`schedule_d_totals`; the 2026 Form 1040 print cover shows a provisional line.
- Still refused or absent: final 2026 forms/instructions, 2026 Form 1120 PDF/return/print sets, Form 1120-S/1065 changes, other unsupported 2026 Schedule 2/3 lines, 2026 states and e-filing. No 2026 rule values or SHA-256 pins were added; results are not filing-ready. Change-later checklist: `docs/PROVISIONAL_2026.md`; status: `YEAR_2026_STATUS.md` Batch 7.
- Tests: new `tests/test_provisional_2026.py`; updated `test_schedule_a_2026_refusal.py`, `test_form8995a.py`, `test_year_2026_from_data.py` and `test_fixed_asset_ledger.py`. Verification: `py_compile` passed; `scripts/audit_refusals.py --check` passed after regenerating `docs/REFUSAL_AUDIT.md` (7,473 sites: 6,404 structured, 7 plain, 1,062 other); `scripts/release_check.py` and `git diff --check` passed; focused pytest run: 287 passed, 2 skipped, 9 subtests passed (provisional 2026, Schedule A 2026, Form 8995-A, all 2026 test modules, Form 1120 chain, fixed-asset ledger, Form 4797, Form 8949, individual Schedule A, refusal ratchet, audit documents). Not run: full suite, browser e2e, Android/Windows builds, real OCR, e-filing.

## 2026-12-25 Version 1.0.10, audit batches 8-14: refusals, 2026 schedules 2/3, inputs, filing states, storage v2, review sheets, Part IV workpapers
- BUG-010 (remaining plain refusals converted): `taxora/storage.py` 24, `return_store.py` 19, `return_identity.py` 17, `return_migration.py` 1, `bonus_depreciation.py` 12, `section179.py` 3 and `year_rules.py` 1 plain `ValueError` sites now use `taxora.diagnostics.refuse` (form, line, reason, fix). `tests/test_refusal_ratchet.py` allows only `entry_grids.py` 3 (amount parser note) and `diagnostics.py` 4 (validates its own arguments). `docs/REFUSAL_AUDIT.md` regenerated: 7,471 sites (6,402 structured, 7 plain, 1,062 other).
- BUG-012 / BUG-019 (2026 Schedule 2/3): final 2026 Schedule 2 and 3 form faces are pinned and their hash values were re-checked on irs.gov 2026-12-25 (`f1040s2--2026.pdf`, `f1040s3--2026.pdf`). `taxora/individual_schedules_2_3.py` now takes `year=2026`; `form1040_from_data.py` accepts the wired 2026 Schedule 2/3 leaf lines and ties lines 3/21/8/15 to Form 1040 lines 17/23/20/31; `niit_8960.py` uses `schedule2.6` for 2026; `form1040_print_2026.py` fills every supported 2026 line and refuses the rest. Details and the refusal list: `YEAR_2026_STATUS.md` Batch 5. Still blocked: final 2026 Form 1040 instructions (irs.gov still shows 2025; only an early 2026 draft exists) and 2026 business forms `f1120`, `f4562`, `f4797`, `f8949`, `f8995a`, `f1040sa`, `i1040sca` (still 2025 on irs.gov 2026-12-25), so 2026 business return chains stay blocked. Tests: `tests/test_year_2026_schedule23.py`, updated `test_year_2026_from_data.py` and `test_year_2026_individual.py`.
- BUG-022 (filing states): new `taxora/filing_state.py` records append-only evidence for draft, calculated, checked, reviewed, approved, filed and printed, plus e-file statuses not_submitted, transmitted, accepted and rejected. Only an external authorized acknowledgment can set accepted/filed; `submit_efile` always refuses. `filing_readiness.py` adds a `filing_state` section to reports. `docs/EFILING.md`; tests `tests/test_filing_state.py` (12). E-filing is still not available: no transmitter, EFIN, MeF schema or signature support.
- BUG-011 (unused inputs): new `taxora/fixed_asset_ledger.py` (2025 reviewed asset ledger using `macrs` and `form4797_part3`; disposal fraction rules, prior and book depreciation, recapture; Form 4562 lines 14/17 and Form 4797 6/13). `entry_grids.py` now uses disposal fields and reviewed disposals, prior depreciation, W-2 box 12 codes A/B/M/N to Schedule 2 line 13 and K to line 17k, and excess Social Security to Schedule 3 line 11. Still refused or open: ADS, mid-month real property, listed-property limits, section 179 Part I and business-income limits, partial-business-use disposals, state schedules, rental/K-1 passive loss limits and state/local boxes. Tests: `tests/test_fixed_asset_ledger.py` (18), `tests/test_entry_grids_wiring.py` (15).
- BUG-020 (storage v2 in the active app): new `taxora/return_store_client.py` maps the v1 client calls to one schema-v2 return. `Workspace.clients` lists v2 files, `open_client` detects and opens a v2 return (`return_id` when a year has several), `Workspace.v2` exposes the adapter, and `migrate_to_v2` makes a separate verified synthetic copy (source bytes unchanged). Desktop Audit screen shows schema v2 and a "Save version 2 copy..." button; v2 backup uses `.taxora`. Opt-in only: synthetic files, unencrypted, no automatic cutover, no restore of a v2 client file, session audit entries are not written to the v2 file. Web does not open v2 files. Tests: `tests/test_workspace_storage_v2.py` (7) and a UI wiring test.
- BUG-013 / BUG-018 (review sheets): `scripts/caption_review_sheet.py` writes `docs/caption_review_sheet.csv` and `docs/CAPTION_REVIEW.md` for all 6,250 hand-written captions (0 reviewed); `scripts/state_review_sheet.py` writes `docs/STATE_REVIEW.md` for all 51 jurisdictions (LA is the one partial unreviewed package; 0 filing-ready; 0 second-person reviews). Both scripts only prepare sign-off sheets; a second person still must review. Tests: `tests/test_review_sheets.py` (2).
- BUG-014 (Android signing and in-place update test): `android/app/build.gradle.kts` takes `versionCode`/`versionName` from `-P` properties (defaults 10010/1.0.10-debug), reads the owner keystore from `TAXORA_KEYSTORE`, `TAXORA_KEYSTORE_PASSWORD`, `TAXORA_KEY_ALIAS`, `TAXORA_KEY_PASSWORD`, and signs release with it when present (otherwise the runner debug key). `ClientStore.saveClients` now commits. New instrumentation tests `UpgradeTests.kt` seed a client before the update and check it after; `scripts/android_upgrade_test.sh` builds 10009 then 10010 and installs 10010 over 10009 without uninstalling. `.github/workflows/android-debug.yml` adds an `upgrade` emulator job and optional owner-signed release APK artifact when `TAXORA_KEYSTORE_BASE64` exists. NOT RUN in this container (no Android SDK or emulator); owner keystore secrets and a real-device check are still needed.
- Part IV workpapers: new `taxora/book_to_tax_workpaper.py` ties a validated Aera line-mapping proposal through tax-only adjustments to tax lines (book trial balance and target tie-outs, refusal of unknown or non-tax accounts, negative tax lines and mismatches, plain-text workpaper). Tests: `tests/test_book_to_tax_workpaper.py` (8). New `docs/DOCUMENT_INTAKE.md` states the document-intake and OCR limits. Not built: complete print packages and new basis workpapers; one 2025 fixed-asset ledger exists (above).
- Not run here: browser end-to-end suite, Android build or emulator/device check, Windows exe and real-window checks, and `tests/test_document_intake.py` (needs pymupdf, not installed in this container). No real OCR or e-file acknowledgment was tested. No tax rule values were invented; no unpinned 2026 source was used.
- Verification (2026-12-25): `py_compile` passed on the new and changed Python files; `bash -n scripts/android_upgrade_test.sh` passed; `scripts/audit_refusals.py --check`, `scripts/caption_review_sheet.py --check`, `scripts/state_review_sheet.py --check`, `scripts/release_check.py` and `git diff --check` passed; focused pytest run: 295 passed, 3 skipped, 170 subtests passed (files: refusal ratchet and audit, book-to-tax workpaper, review sheets, audit documents, state coverage, 2026 Schedule 2/3, filing states, fixed-asset ledger, entry-grid wiring, workspace storage v2, UI workspace wiring, workspace, workspace history/rollover, storage, return store/identity/migration, bonus depreciation, section 179, Aera line mapping, tax-only adjustments, balance check, Form 6765 Section G). The workflow YAML was not machine-parsed (no YAML parser in the container).

## 2026-12-25 Version 1.0.10, audit batch 7: remembered grid/detail split
- Windows (`taxora/ui/grid_screen.py`, `taxora/ui/workspace.py`): the grid/detail split is saved as `grid_pane` in `workspace-settings.json` (0.15 to 0.80) and restored when a grid screen opens. `tests/test_ui_workspace_wiring.py` checks the save and load.
- Web (`web/app/grid.js`, `web/app/styles.css`): a separator handle between the grid and the detail can be dragged or moved with the arrow keys (Home/End set positions); the ratio is kept in `localStorage` as `taxora-grid-split`. The list stays virtualized after a resize. Syntax checked; no browser run here.

## 2026-12-25 Version 1.0.10, audit batch 6: saved revision restore and prior-year opening record (BUG-016, BUG-020)
- Workspace (`taxora/workspace.py`): `revisions()` lists saved draft revisions; `restore_revision(revision)` restores an older revision as a new revision (refuses while unsaved changes exist; earlier revisions stay). `prior_year_opening()` and `import_prior_year(prior, replace=False)` validate a prior-year return package with `taxora.prior_year_rollover` for the client number and the year before the current one, keep the unposted opening record with its input digest in the draft, record an audit entry (`prior_year_rollover`), and refuse to overwrite without `replace=True`. Nothing is written to current-year amounts.
- Web (`web/api/web_clients.py`, `web/api/web_parity.py`, `web/app/ui.js`, `clients.js`, `start.js`, `more.js`, `worker.js`): `revisions`, `restore_revision`, `prior_year_opening`, `import_prior_year` methods. Saved revisions panel on the Clients open card and one-person Return page; More > Prior-year opening (JSON file or text) with an unposted summary. New methods refresh the recovery copy. Page suite `revisionsAndOpening` added to `web/tests/e2e.mjs` (not run here).
- Windows (`taxora/ui/workspace.py`): Audit screen shows saved revisions, Restore this revision, and Prior-year opening package... (asks before replacing; keeps unsaved edits as a revision first).
- Tests: `tests/test_workspace_history_rollover.py` (5), `tests/test_web_history_rollover.py` (2), `tests/test_ui_workspace_wiring.py` (grid pane save/load).
- Docs: `docs/PARITY_MATRIX.md` rows for revision restore, prior-year rollover and grid split; `docs/WEB_AND_ANDROID.md`, `KNOWN_ISSUES.md`, `docs/release-notes.md`.

## 2026-12-25 Version 1.0.10, audit batch 5b: user-facing refusals converted to structured diagnostics (BUG-010)
- Converted every plain `ValueError` in `taxora/workspace.py` (26 → 0), `taxora/print_states.py` (8 → 0), `taxora/entry_states.py` (9 → 0), `taxora/release_scope.py` (2 → 0) and the web API modules `web_clients.py` (16 → 0), `web_grids.py` (3 → 0), `web_years.py` (2 → 0), `web_parity.py` (3 → 0) to `taxora.diagnostics.refuse` with a form or screen, line, reason and fix. Refusals from the storage layer are wrapped as structured diagnostics.
- Ratchet baseline (`tests/test_refusal_ratchet.py`) is now 0 for all 16 user-facing modules except `taxora/entry_grids.py` 3 (amount parser, caught and shown as a note). `docs/REFUSAL_AUDIT.md` regenerated: 7,364 sites (2,644 structured, 3,663 plain ValueError, 1,057 other). Plain sites remain outside the user-facing modules.
- `tests/test_v1_state_activation.py` expects the structured release-switch refusal and skips the new `state_coverage.py` metadata module in its state-module AST check.
- Verification for batches 5b, 6 and 7: `py_compile` and `node --check` passed on changed files; `audit_refusals.py --check`, `release_check.py` and `git diff --check` passed; focused tests 134 passed, 2 skipped, 2 deselected (2 Tk window tests in `test_entry_states.py` cannot run without tkinter in this container), 1,405 subtests passed. Not run: browser e2e, real Tk grid screen, Android and Windows builds.

## 2026-12-25 Version 1.0.10, audit batch 5: structured diagnostics for entry screens, Calculate and grids (BUG-010)
- `taxora/form_screens.py`: all 10 plain refusals now use `diagnostics.refuse(form, line, message, fix)`: no map, unknown form, unchecked map, no mapped lines, field not on this form, Section G pages, check box value, text line, not an amount, more than two decimals. Messages name the printed form title and the line; the fix says what to type.
- `taxora/form_calcs.py`: no connected calculation and review-not-confirmed refusals now name the form and line (Calculate or Review) with a fix.
- `taxora/entry_grids.py`: row limit, unknown field, paste extra cells and paste row limit refusals now name the grid title and line (Rows, Columns, Paste) with a fix. The plain amount parser stays plain (its text is caught by the grid checker and shown as a note).
- Ratchet baseline (`tests/test_refusal_ratchet.py`): form_screens 10 → 0, form_calcs 2 → 0, entry_grids 7 → 3. `docs/REFUSAL_AUDIT.md` regenerated: 7,360 sites (2,595 structured, 3,708 plain ValueError, 1,057 other).
- Tests: `tests/test_screen_diagnostics.py` (7); existing `test_form_screens.py`, `test_form_calcs.py`, `test_field_map.py`, `test_diagnostics_panel_model.py`, `test_refusal_ratchet.py` all pass (69 passed).

## 2026-12-25 Version 1.0.10, audit batch 4: web preparer name and audit log viewer (BUG-016)
- Engine (`web/api/web_clients.py`): `preparer` and `set_preparer(name)` (one line, at most 80 characters, whitespace collapsed; structured refusal). The preparer is written into the open client's preparer field, persisted, and recorded as the audit actor for new clients, new one-person returns and later saves. Client creation and one-person return creation now set the client preparer when one is known.
- UI (`web/app/ui.js`, `clients.js`, `start.js`, `more.js`, `app.js`): read-only History list from `audit()` (No., When UTC, Who, Action, Detail) on the Clients open card and the one-person return page. More > Preparer name saves the name in local storage (`taxora-preparer`, not encrypted) and the app sends it on start; `set_preparer` also refreshes the recovery snapshot when recovery is on.
- Docs: `docs/PARITY_MATRIX.md` row updated (web audit viewer and preparer name yes; revision restore no), `docs/WEB_AND_ANDROID.md` present/not-present lists, `KNOWN_ISSUES.md` and release notes.
- Tests: `tests/test_web_audit_preparer.py` (4 tests: preparer on create, change updates open client and later saves, validation and setting with no open client, session return actor and audit row keys). Page test `historyAndPreparer` added to `web/tests/e2e.mjs` (not run here).

## 2026-12-25 Version 1.0.10, audit batch 3: optional encrypted recovery copy for the web one-person return (BUG-015)
- Engine (`web/api/web_clients.py`, `taxora/encrypted_storage.py`): `recovery_enable`, `recovery_snapshot`, `recovery_restore`, `recovery_disable`, `recovery_state`. A random 32-byte data key is wrapped with the user's recovery password (scrypt container) and the session client file is sealed with the data key (AES-256-GCM). Only session returns in `/tmp/session` can use it; stored clients are refused with a structured diagnostic. A wrong password or damaged copy fails before any session file or open return is touched. `seal_bytes`/`open_bytes` added for raw-key sealing.
- Browser (`web/app/worker.js`, `web/app/start.js`): IndexedDB upgraded to version 2 with a `recovery` store. The recovery snapshot is written after each save request when recovery is on; if it cannot be refreshed the stale copy is deleted and the reason is kept for the page. Starting or opening another return deletes the browser copy. The Return page shows a recovery card after a reload (password required) and a Recovery copy panel on the open one-person return (turn on with a password, turn off deletes the copy). No plaintext data or recovery password is stored in IndexedDB.
- UI wording: recovery copy is optional, off by default, not a backup file; download a file for records. `docs/WEB_AND_ANDROID.md`, `docs/PARITY_MATRIX.md` and `KNOWN_ISSUES.md` updated.
- Tests: `tests/test_web_recovery.py` (4 tests: enable/snapshot/restore after reload, wrong password leaves no session file, damaged copy keeps the open return, stored-client refusal, seal/open helpers). Page test `recoveryCopy` added to `web/tests/e2e.mjs` (not run here: no Playwright/Pyodide build).

## 2026-12-25 Version 1.0.10, audit batch 2: capability labels, state coverage, parity matrix, refusal guard, preferences
- BUG-019: `taxora/form_capabilities.py` gives every entry screen a plain capability (entry + print only, or calculate + print). No screen is labeled flows-into-return or validated. The web picker marks calculating screens and each screen shows its label. Tests: `tests/test_form_capabilities.py`.
- BUG-013: `taxora/state_coverage.py` gives one coverage row for all 50 states and DC (off and unreviewed, or partial and unreviewed; entry-screen and print counts; unverified-source and no-income-tax notes; never filing-ready). Web `More > State returns` shows the table. Tests: `tests/test_state_coverage.py`.
- BUG-016: `docs/PARITY_MATRIX.md` lists each feature for Windows, web, Android web wrapper and Android estimate. Tests: `tests/test_audit_documents.py`.
- BUG-010 (first guard): `tests/test_refusal_ratchet.py` fails if plain `ValueError` refusals grow in the user-facing modules (taxora screens, grids, workspace, web API). New refusals must use `taxora.diagnostics.refuse`. `docs/REFUSAL_AUDIT.md` regenerated: 7,357 sites (2,578 structured, 3,724 plain, 1,055 other).
- BUG-015/BUG-022: web one-person save panel shows a backup status line (not yet saved, or file downloaded) and names a PDF as a draft review copy, not a filing. Preview on/off and last form per return are remembered in `localStorage` (display settings only).
- Windows desktop: `workspace-settings.json` now remembers the live-preview on/off choice and the window size and position. Preview reopens automatically when a client opens if it was on at the last close.
- BUG-021 (automated part): `tests/test_recovery_failures.py` (4 tests) checks that a wrong password leaves container bytes unchanged, a corrupted or truncated backup writes nothing and keeps an existing file intact, and a stale save or autosave raises VersionConflict and keeps the newer data.
- Verification: 59 tests passed, 1 skipped (version, web audit, capabilities, state coverage, audit documents, refusal ratchet, recovery failures, state registry, refusal audit, workspace, UI workspace wiring); `audit_refusals.py --check`, `release_check.py` and `git diff --check` pass. Not run: browser e2e, Tk grid tests (no tkinter), Android and Windows builds.

## 2026-12-25 Version 1.0.10: audit Phase A fixes for web, Windows and Android
- Audit used: TAXORA_COMPREHENSIVE_AUDIT_2026-12-24.md at `main` commit `bc8ea7e`.
- Web spreadsheet entry (`web/app/grid.js`): one row-limit guard for add, duplicate, paste and CSV import (BUG-001); duplicate warns the copy is not reviewed (BUG-006); undo/redo history for row operations with Ctrl+Z/Ctrl+Y and buttons (BUG-007); ordered write chain with draft revisions and server `open_id`/revision check in `web/api/web_grids.py` (BUG-003); explicit Tab/Shift+Tab exits and F2 to the detail editor (BUG-002).
- Web entry (`web/app/entry.js`, `preview.js`, `start.js`): drafts keyed by return and form with revision checks (BUG-008); preview errors become a non-blocking "Preview unavailable" notice and obsolete previews are cancelled (BUG-004); Section G joins the unsaved-change guard and "Remove all" keeps entries on failure (BUG-009); tax year in the header comes from the open return, with a draft/not-for-filing label (BUG-005, BUG-022); stronger memory-only warning (BUG-015).
- Windows desktop (`taxora/ui/workspace.py`, `taxora/ui/grid_screen.py`): header shows client, year, return type, save state, preparer and "Draft, not for filing"; grid Duplicate and Undo delete check the row limit, duplicate warns about the unreviewed copy, Redo (Ctrl+Y) added.
- Android: native Compose estimate app bumped to 1.0.10-debug (versionCode 10010) with storage/uninstall warning in Settings; web-wrapper APK reads the package version 1.0.10; workflow names updated to 1.0.10.
- Version bumped to 1.0.10 (`taxora/__version__.py`, `packaging/taxora-1.0.10.spec`, README, release notes).
- Verification in this container: `node --check` passed on `web/app/grid.js`, `entry.js`, `start.js`, `preview.js` and `web/tests/e2e.mjs`; `py_compile` passed on the changed Python files; `tests/test_version.py` and `tests/test_web_audit_fixes.py` passed (12 passed); `scripts/release_check.py` passed; `git diff --check` clean. Not run here: browser e2e (no Playwright or Pyodide build), `tests/test_entry_grids.py` (no tkinter), Android builds (no Android SDK), Windows exe build and real-window check.

## 2026-12-23 Spreadsheet entry, live preview and UI audit (branch work/r7-ui)
- Twelve entry grids with detail below, on the desktop and web, feeding the existing engine (`taxora/entry_grids.py`). Live preview of the official page, in memory. Pattern in `design-system/taxora/MASTER.md`; findings in `docs/UI_AUDIT.md`.
- Web: Section G, 8949 CSV import, K-1 sets, labelled Schedules 1-3 and 2018-2023 screens. Adds pdf.js 5.4.394 (Apache-2.0), pinned by SHA-256.
- Desktop: scaling declared to Windows, screens fit 1366x768 at 150 %, 277 captions typed from printed forms.
- Browser suites and the related Python tests pass; the full Python suite was not run. Not checked on Windows, a real phone, or with a screen reader.

## 2026-12-23 Other tax years, paused for state work (branch work/r7-years)
- Rechecked irs.gov: no newly final 2026 forms. Four 2025 instruction files wrongly pinned as 2026 were unpinned (KNOWN_ISSUES Y26-PINS).
- 2026 calculators: 2441, 461, 4835, 4970, 5329, 8582, 8801, 8829, 8839, 8941, Schedules B, C, E Part I, F. Schedule F and E Part I also calculate for 2024. Calculation only.
- Pick up at KNOWN_ISSUES Y26-CALC (2026 Schedules 2 and 3), then 2024 print maps (8889, 7206, 8824, 4684), then 2018-2023 credits and printing (none started).
## 2026-12-23 CI uses the real exe and APK (branch work/r7-smoke)
- `windows-exe.yml` drives the built exe on Windows before the release step; `web-android.yml` drives the uploaded APK on an Android 15 emulator. What they check and what still needs a person: docs/WINDOWS_TEST_CHECKLIST.md, docs/WEB_AND_ANDROID.md.
- Fixed: Ctrl+O and Ctrl+F did nothing; no client could be picked without a mouse; clipped captions; Calculate window in the screen corner; Tk icon on the window; debuggable APK; Back closed the Android app; web address in the delete question; broken line numbers in the phone's 1040 table. Small fixes only; the UI UX Pro Max search was not run.

## 2026-12-23 Web app and Android web wrapper (branch work/web-android)
- `web/` runs the desktop engine in the browser (Pyodide); `android-web/` packages it with no permissions. Scope and limits: docs/WEB_AND_ANDROID.md. Not full parity.
- Browser tests (`node web/tests/e2e.mjs`) pass at phone and desktop sizes. The APK builds (debug and keystore-signed) but was not run on a device or emulator. Nothing published.

## 2026-12-22 Federal 2025 screens: captions, Calculate button, seven more forms (branch work/f25-screens)
- Captions for mapped boxes now come from the IRS PDF descriptions; Calculate button on nine form screens; screens and printing for 1040-SS, 1042, 1120-C, 4972, 8582-CR, 8621 and 8843.
- Full test run: the only failures left are those the base branch also has in a checkout without the untracked `references/` PDFs. `fetch_form_library.py` into an empty folder: 0 missing. Not checked by a person or on Windows. The UI UX Pro Max search was not run; the dialog follows the existing ttk theme.

## 2026-12-22 Niche 2025 screens and printing, 2026 schedule printing (branch work/print-screens)
- Entry screens and official-PDF printing for the niche 2025 forms in `NICHE_TITLES` (estate, trust, gift, exempt organization, nonresident, foreign partner withholding and related). Each map was rendered and looked at. Screens collect and print only.
- 2026 printing added for Schedule D, Schedule SE, Forms 6251, 8863 and 8889 (review copy).
- Full suite: 5,822 passed, 220 skipped, 1 failed (`test_irs_manifest`: unmanifested `f6765--2025.pdf` in the local references folder).
- Open: 2026 entry screens, state screens and printing, K-2/K-3 beyond Part IV.

## 2026-12-22 State resident returns, batch 3b (branch work/states-batch3b)

- New gated 2025 resident packages, each with pins, hand-checked tests and a KNOWN_ISSUES entry: OH, IN, WI, MN, MO, DE, MD, DC, HI, NM. Registry status stays unsupported.
- Registry notes (no support implied, labeled unverified): AK, NV, SD, WA, WY, NH.
- Blocked by HTTP 403 on official sites: MI, KY, VT, ME, RI (KNOWN_ISSUES STATE-403).
- State tests plus activation gate: 582 passed, 9 skipped with TAXORA_STATES=1; 466 passed, 125 skipped with it off.
- Not verified: line-by-line review by a preparer, print mapping, real returns.

## 2026-12-22: verified merge of the parallel work batch

Branch claude/eager-pascal-09kdse at e453d49. Full suite under xvfb with tkinter (Python 3.13): 5,666 passed, 113 skipped,
1 failed. The failure is test_committed_irs_manifest_matches_reference_archive: this checkout's gitignored references/
holds f6765--2025.pdf, which the manifest does not list. Windows exe workflow run 51113773622 (commit 2948227) succeeded.
Not verified: a person's screen-by-screen check on Windows, real OCR or a local model, and the reviewer readings listed
in KNOWN_ISSUES.md.

## 2026-12-22 Approval path from drafts into the return

- `taxora/approved_inputs.py` writes only reviewer-approved values into the client's saved 2025 Form 1040 entry values (lines listed in KNOWN_ISSUES.md), with provenance, idempotent, and refusing to overwrite a different value without a flag.
- `python -m taxora approvals` (import, import-aera, list, approve, reject, revoke, apply) and an Approvals screen (Ctrl+8) under the existing navigation. Page notes: `design-system/taxora/pages/approvals.md` (the UI UX Pro Max search script could not run here, so the existing MASTER.md and ttk theme were used).
- Aera Schedule C proposals are staged the same way; fixed the mapping bug that made Schedule C proposals always fail.
- Tests: `tests/test_approved_inputs.py`, `tests/test_ui_approvals.py`.

## 2026-12-22 State triage and Mississippi Form 80-320

- Added `docs/STATE_TRIAGE.md` (triage of every state package in ROADMAP.md and the registry, pins counted from `data/*-2025-sources-sha256.json`).
- Added `taxora/state_ms_form80_320.py` and `tests/test_state_ms_form80_320.py` (13 pass, 1 skipped when the official PDF is not in the checkout). Gated by `require_state_package("MS")`; reproduces the printed worked example by hand.
- Full state suite with `TAXORA_STATES=1`: 447 passed, 9 skipped. One failure is pre-existing on 258a48b: the gate test rejects `taxora/state_template.py` (noted in KNOWN_ISSUES.md).

## 2026-12-22 Tax assistant: retrieval over official sources with optional local model

- Added `taxora/tax_assistant/`: `corpus.py` indexes a file only when its manifest entry has an official origin (a `.gov` host, or an IRS manifest with no per-file URL), it is not marked `usable_for_2025: false`, a copy exists under `references/`, and its SHA-256 matches the pin. Secondary-source entries, hash mismatches, missing files and unreadable files are reported, never indexed. `retrieval.py` is a standard-library BM25 index over 150-word passages carrying source ID and page. `answer.py` refuses with "not in the indexed official sources" when nothing matches and does not call the model. Without a model it returns the cited passages and says the model is unavailable. With a model, each claim must cite a retrieved passage label and at least 60% of its content words must appear in that passage; other claims are dropped and listed.
- `ollama_adapter.py` is off by default. It accepts only `http` URLs whose host is `localhost`, `127.0.0.1` or `::1`, and it does not follow redirects. `api.py` is a read-only GET-only API bound to loopback. `python -m taxora.tax_assistant "question"` has `--ollama`, `--ollama-url`, `--model`, `--json`, `--status` and `--serve PORT`. None of these modules read or write client returns.
- Tests: `tests/test_tax_assistant.py` (18) on a synthetic corpus: right source and page for a known rule, no-hit refusal without a model call, uncited and unsupported claims dropped, non-JSON output, Ollama off or absent falls back, non-localhost hosts refused, redirects not followed, end-to-end validation against a fake localhost Ollama, read-only API and loopback bind check, CLI without a model.
- Current inventory: this checkout has no `references/` directory, so 0 passages are indexed and every answer is a no-hit. Run `python -m taxora.tax_assistant --status` to see which manifest entries are missing.
- Not built: no model training or fine-tuning; no real model has been run here (no Ollama in this environment); no real corpus coverage has been verified or indexed; no PDF-table or form-box extraction; no UI integration; no write path for returns, by design. Ranking is keyword BM25 only, with no embeddings.

## 2026-12-22 Aera account-group line mapping (proposal only)

- Added `taxora/aera_line_mapping.py`: account-group to tax-line table for Form 1065, 1120, 1120-S and Schedule C, reusing `integration.prepare_import` for validation. Unmapped, split, unknown-group, sign-flip, wrong-tax-type, wrong-company and wrong-year cases are refused. Proposal carries account IDs, source split IDs, target totals and a SHA-256 fingerprint; no writes.
- Added synthetic fixture `examples/aera-line-mapping-1065-2025-synthetic.json` and `tests/test_aera_line_mapping.py` (13 tests). `tests/test_integration.py` still passes (11 tests).
- Real Aera exporter is NOT verified: no live Aera API here. Field names and group names are Taxora-side assumptions. Form 1120 lines 1a-2 field names are unverified. See `docs/aera-import-boundary.md`.
- Not built: posting or approval of mapped amounts, UI, Schedule C Part III COGS and line 27a, the 1120 and 1120-S full return wiring, and any Aera acceptance test.

## 2026-12-21 v1.0 continuation: Form 4562 PDF, 1040 Schedule C/SE wiring, Georgia Schedule 3, print and refusal pass 3
- Form 4562 official PDF: new `taxora/form4562_pdf.py` fills the pinned 2025 Form 4562 page 3 from `form4562_amortization` results: Part VI line 42 rows (keys `p3:w1`-`p3:w12`, at most two printed rows; more refused because there is no statement page), line 43 column (f) total (`p3:43`), line 44 (`p3:44`), and Part V Section C lines 37-41 Yes/No check boxes (`p3:cb1`-`p3:cb10`; Yes left, No right, checked against the printed page). Other mapped 2025 lines can be passed through a reviewed `extra` mapping; unmapped and duplicate keys are refused. `taxora/form1120_pdf.py` now builds the Form 4562 values when the Form 1120 return has `form4562_amortization` (2025) and adds Form 4562 as a required attachment in IRS sequence order (179); a 2024 Form 4562 attachment is refused because the 2024 map has no page 3 keys. `data/pdf_field_maps/4562-2025.json` lost 200 stale refused entries for fields already mapped. Verified by filling and viewing a rendered page 3. Tests: `tests/test_form4562_pdf.py` (new) and `tests/test_form1120_pdf.py`.
- Settlement route joined to Schedule C and Schedule SE (2025): `taxora/individual_settlement.calculate` takes optional `schedule_c` and `schedule_se` (with `se_owner`). The Schedule SE result is passed to `taxora/individual_payroll.calculate` (new optional `se_results`), which uses its lines 6, 12 and 13 for the SE tax, Form 8959 SE income and Schedule 1 line 15; line 8a must equal the W-2 Social Security wages, Schedule SE line 2 must equal Schedule C line 31, and self-employment activity rows for the same person are refused (double entry). The output reports `joined_schedules` (Schedule 1 lines 3 and 15, Schedule 2 line 4). Dispatcher target `settlement-with-schedules` binds both results by digest. Without the new arguments the route is unchanged. Tests: `tests/test_individual_settlement_schedules.py` (12: joined route equals activity route to the cent, double-entry and mismatch refusals, dispatcher digest checks); existing `test_individual_settlement`, `test_individual_payroll`, `test_individual_workpapers` and `test_form1040*` still pass. Still open: Schedule SE farm lines (1a/1b) are refused on this route; Schedule SE is not yet bound to the W-2 box 3 totals beyond line 8a; the Tk-dependent `test_individual_credits` cannot run in this container (no tkinter).
- Form 1040 data path and Schedule C: `taxora/form1040_from_data.py` now accepts optional `schedule_c` (a `schedule_c()` result, 2025 only; its line 31 supplies Schedule 1 line 3 and a hand-entered line 3 is refused) and optional `schedule_se` (a `schedule_se()` result; line 13 supplies Schedule 1 line 15 and line 12 supplies Schedule 2 line 4; double entries are refused). Existing calls without the new parameters are unchanged. Hand-checked end-to-end tests in `tests/test_form1040_schedule_c_wiring.py` (7) and `tests/test_form1040_from_data.py` match the hand-entered route to the cent. Still open: the older digest-bound `individual_workpapers.py` settlement route is untouched; QBI trade amounts and Schedule 8812 `business_profit` stay entered by the preparer; the Schedule SE result does not carry its inputs, so the caller gives Schedule SE built from the same Schedule C line 31.
- States: Georgia 2025 Schedule 3 (Form 500) Part-Year and Nonresidents is built in `taxora/state_ga_schedule3.py` from the pinned IT-511 booklet pages 26-28 (and pages 16-18 and 34 for Form 500 lines 15a, 17, 18 and 19), gated by `require_state_package("GA")` like the other state modules. It computes lines 1-14 (columns A/B/C with A = B + C, adjustments, line 8, line 9 ratio with the printed 0%/100%/cap rules, standard or itemized lines 10-12, line 13, line 14) and reproduces the booklet page 27 example (line 9 78.98%, line 13 12,637, line 14 26,456). `taxora/state_ga_form500.py` now accepts `part_year_or_nonresident=True` with `schedule3_inputs`, uses Schedule 3 line 14 as line 15a, wires the page 34 part-year other-state credit worksheet, and adds `resident_at_year_end` and `georgia_resident_183_days_or_last_day` for the line 17 and line 19 part-year tests; full-year output is unchanged. This is the first state part-year/nonresident return built; states stay off in v1.0. Tests: `tests/test_state_ga_schedule3.py` (6), `tests/test_state_ga_form500.py` (7 new).
- Printing: Form 1120-S page 3 Schedule K lines 14a/14b check boxes now print from the computed `k2k3` result (`form1120s_pdf.k2k3_values`: 14a when K-2/K-3 must be filed, 14b when an exception is met, blank when `k2k3` is absent; 2024 unchanged). Form 1065 official PDF accepts an optional reviewed `header_print` keyword (2025): tax-year beginning/ending dates (`w1`-`w3`), split address parts (street `w8`, suite `w9`, city `w12`, state `w13`, country `w14`, ZIP `w15`), item K initial/final boxes (`cb10`/`cb11`), and direct deposit routing `w21`, account `w22` and checking/savings `cb12`/`cb13`; signatures and dates stay blank for the signer, and the return input dict `q` and CLI do not pass the new keyword yet. Tests: `tests/test_form1120s_pdf.py`, `tests/test_form1065_pdf.py`, `tests/test_form1065_pdf_set.py`.
- Refusal pass 3: 247 plain `ValueError` sites converted to `diagnostics.refuse` in seven modules: `__main__.py` (51), `hoa_pdf.py` (38), `form1041_return.py` (37), `form1065_chain.py` (36), `form1065_schedules.py` (32), `hoa_3800.py` (30) and `form1120s_chain.py` (23). Audit regenerated: 4,930 sites, 721 structured, 1,918 plain `ValueError` (was 2,130), 2,291 other custom errors; 221 modules still have plain refusals only (top: `state_ga_form500.py` 34, `hoa_form8611.py` 25, `k1_print.py` 25, `storage.py` 24, `ui_session.py` 24).
- Verification after this pass: `.venv/bin/python -B scripts/audit_refusals.py --check` passes, `scripts/release_check.py` passes, `git diff --check` clean; focused tests across all touched areas 545 passed, 2 skipped, 220 subtests passed. Full suite was not rerun. No display or Tk here, so the UI icons/labels are still not viewed in a real window.

## 2026-12-21 v1.0 continuation: state gate, Schedule C Form 4562, print and refusal pass 2
- State activation is now enforced in code: `release_scope.require_state_package(code)` is the first statement of 72 public functions in the 30 state compute modules (`taxora/state_*.py` except `state_registry.py`, `state_residency.py`, `state_al_tables_2025.py`). With `TAXORA_STATES` off (default) each raises a ValueError that says states are in the code but not active in v1.0 and how to switch them on; an unknown value is named as not recognised. The CLI `--la-credits` path in `taxora/__main__.py` has the same gate. `tests/conftest.py` sets `TAXORA_STATES=1` only for test modules that touch `taxora.state_*` compute modules; `tests/test_v1_state_activation.py` (8 tests, marked `v1_states_off`) checks the off and on behaviour across 11 states, registry `available_states()`, the CLI and an AST check that every public state function has the gate. Run: 356 passed, 1 skipped, 135 subtests.
- Calculation gap closed for Schedule C (Form 1040): `taxora/schedule_c.py` takes optional `form4562_amortization` (same shape as Form 1120/1065/1120-S: `part_vi` and/or `section_c`) and `tax_year=2025`. Line 44 becomes one Part V row 'Amortization from Form 4562, line 44' that flows to line 27b, line 28 and line 31 (sources: i4562--2025.pdf p. 19 Line 44; i1040sc--2025.pdf p. 16 Line 48; f1040sc--2025.pdf p. 2 shows 9 printed Part V rows). Refused: 2024, bad rows, an existing row that mentions 4562 (double count), and a 10th row (no statement page). Section C answers are recorded without changing amounts. Tests: `tests/test_schedule_c_4562.py` (9 new) + `tests/test_schedule_c.py` = 23 passed. Still open: `taxora/individual_workpapers.py` (Form 1040 line candidates) does not call Schedule C, so the Form 1040 route is not joined yet; no Schedule C PDF fill of the Part V rows.
- Printing: `taxora/form1065_pdf.py` now prints page 1 item H(3) 'Other (specify)' from the reviewed header field (`head["H_other"]`, map key `p1:w17`, widget `f1_17[0]`, caption checked on f1065--2025.pdf page 1) in both the review PDF and the mapped print set. D7 2024 Form 1125-A/1125-E in the 1120-S set: the 2024 maps are installed and pin the same PDF SHA-256 as the 2025 templates, but the template files `f1125a--2024.pdf` and `f1125e--2024.pdf` are missing from `references/federal/irs/2024`; the refusal message and docstrings now give that true reason instead of 'no map is installed'. Tests: `tests/test_form1125_pdf.py`, `tests/test_form1065_pdf.py`, `tests/test_form1065_pdf_set.py`, `tests/test_form1120s_pdf.py` = 61 passed. Not added (no reviewed input or no template): Form 1065 item K, fiscal-year dates, split address fields, direct deposit, signature/date, Schedule B-1/B-2 templates, Form 4562 attachment (map has no Part VI keys).
- Refusal pass 2: 287 plain ValueError sites converted to `diagnostics.refuse` with the same message text and a plain fix in `hoa_passive_8810.py` (88), `form4136.py` (87), `form3800_part3_carryforward.py` (44), `form1120_chain.py` (43), `form1120_schedule_c.py` (25). Audit regenerated: 4,852 sites, 474 structured, 2,130 plain ValueError (from 2,416), 2,248 other custom errors; 227 modules still have plain refusals only (top: `__main__.py` 51, `hoa_pdf.py` 38, `form1041_return.py` 37, `form1065_chain.py` 36, `form1065_schedules.py` 32).
- Verification after this pass: `.venv/bin/python -B scripts/audit_refusals.py --check` passes, `scripts/release_check.py` passes, `git diff --check` clean; focused tests across the touched areas 300 passed, 96 subtests passed; state tests (all `tests/test_state*.py` + new activation test) 356 passed, 1 skipped, 135 subtests passed. Full suite was not rerun.

## 2026-12-21 v1.0 scope, source labels, printing, diagnostics, states base and save icons
- Scope: v1.0 is tax year 2025, federal only. State code stays in the repo. New `taxora/release_scope.py` controls activation with the `TAXORA_STATES` environment variable (off by default; `1`/`true`/`on`/`yes` turns states on). `taxora/state_registry.py` adds `active`, `require_jurisdiction` and `available_states`; existing status values are unchanged. Workspace status footer now reads `release_scope.scope_label()` ('Tax year 2025 · Federal' by default).
- Missing-forms list for the owner: `docs/MISSING_FORMS.md`, 205 check-box items built from repo evidence: 20 federal source PDFs/instructions (section A), 57 federal calculation gaps (B), 40 forms without an entry screen or field map (C), 7 printing gaps (D), 51 state/DC entries (E), 10 part-year/nonresident gaps (F) and a top-20 send-first list (G).
- Input labels: `data/field_sources-2025.json` (57 reviewed entries for Form 1040, Schedule 1, Schedule A and Schedule C) and `taxora/field_sources.py` add the source document box and plain name to screen labels (e.g. Form 1040 line 1a shows 'W-2 box 1' and 'Wages from your employer'; line 6a shows 'Form SSA-1099 box 5'). `form_screens.sections_for` uses these labels and `form_screens.find_fields(query)` searches all available forms by plain words or source names. The Forms screen now also matches field names in its search box and focuses the matched field; verified with `tests/test_field_sources.py` and `tests/test_ui_source_search.py`.
- Diagnostics: new `scripts/audit_refusals.py` scans 438 modules (4,851 refusal sites) and writes `docs/REFUSAL_AUDIT.md` (baseline 2,464 plain ValueError sites; structured diagnostics 139 → 187). `diagnostic_adapter.from_exception` now builds a concrete fix from the message words. 48 plain refusals in 9 modules now use `diagnostics.refuse` with explicit fixes and the same message text: `schedule_m1.py`, `schedule_m2.py`, `schedule_m3.py`, `form1040x_amended.py`, `form1120x_amended.py`, `form8801_prior_year_minimum_tax.py`, `form8941_small_employer_health.py`, `form2441_dependent_care.py`, `form706_schedule_r.py`. 232 modules still have plain refusals only.
- Printing to official PDFs: `taxora/form1120_pdf.py` now fills page 1 taxpayer name and EIN for 2025; `taxora/form1120s_pdf.py` now fills page 1 name and EIN and prints Schedule B (page 2 questions 1-11, page 3 questions 12-16, 4-row limit refused as `PrintSetError`); 2024 output unchanged. Tests: `tests/test_form1120_pdf.py`, `tests/test_form1120s_pdf.py` (38 passed, 2 skipped) plus a rendered check of the filled pages.
- Calculation gap: `taxora/form1120_return.py` now accepts `form4562_amortization` (Form 4562 Part VI line 44 goes to page 1 line 26; Section C answers recorded; 2024 refused) with 6 new tests in `tests/test_form1120_return.py`. Still open: attaching the official Form 4562 to the 1120 PDF set and the 1040 path.
- States base: `taxora/state_residency.py` adds shared part-year/nonresident allocation helpers (residency periods, day proration with half-up cents, direct allocation, nonresident source income, validation refusals). Not yet wired into any state return; the state form gaps are in `docs/MISSING_FORMS.md` section E/F.
- Save icons: `taxora/ui/icons.py` draws save/unsaved/saving/saved/autosaved icons on Tk canvas; `taxora/ui/workspace.py` shows a 16 px status icon and an 18 px icon beside the Save button. Real-window check skipped here (no display/Xvfb); pure-spec and mocked-Tk tests pass (`tests/test_ui_icons.py`).
- Verification: focused runs passed: field sources/form screens/diagnostics/state scope/residency/registry/print/1120 return 191 passed, 1 skipped before the audit refresh; after regenerating the audit, `tests/test_refusal_audit.py` and `tests/test_ui_*.py` 85 passed, 14 skipped; `tests/test_ui_source_search.py` 4 passed; `scripts/release_check.py` and `git diff --check` pass. Full suite was not rerun.

## 2026-12-21 Android debug app start
- Added a separate Jetpack Compose Android project in `android/` (package `com.taxora.mobile`, version `1.0.2-debug`, min SDK 26, target/compile SDK 35).
- Ported the 2025 federal individual estimate from `taxora/individual_regular_tax.py` and `taxora/year_rules.py`: exact generated 2025 IRS tax table below $100,000 taxable income, 2025 rate schedule above it, qualified dividend/capital gain worksheet, standard deduction and capital loss limit. JUnit tests use expected values from the desktop engine.
- Added local client list, form reference catalogue, settings and light/dark theme. Added UI/UX Pro Max design system at `design-system/taxora-android/` from `nicohodt/claude-code-ui-ux-skill` and mobile page override `pages/app.md`.
- Added `.github/workflows/android-debug.yml`: runs `gradle testDebugUnitTest assembleDebug`, verifies the APK with `aapt`, uploads an artifact and publishes the APK to prerelease `android-debug-v1.0.2`.
- Android workflow run 50842788661 on `main` completed with success: calculator unit tests passed, `Taxora-1.0.2-debug.apk` was built, verified with `aapt`, uploaded as artifact and published to prerelease `android-debug-v1.0.2` (16,595,322 bytes).
- Scope is a debug estimate companion only: no filing, no PDF filling, no encryption, unsigned APK. See `docs/ANDROID_APP.md`.
- Earlier note in this file said Android was not built; this supersedes it.

## 2026-12-21 Android UI UX check
- Added JVM UI tests in `android/app/src/test/java/com/taxora/mobile/ui/AppUiTest.kt` (Robolectric 4.14.1, Roborazzi 1.50.0, Compose UI test). They drive the real Compose UI on a Pixel 7 profile at SDK 35 and save 16 PNG screenshots: all bottom tabs, add-client, client detail, estimate form, filled form, validation errors, result, forms filter, form detail and light/dark themes.
- The tests check the main flows: add a client, start an estimate from the client, calculate single wages of $60,000 to $5,075.00, return to Home, switch tabs and categories, open a form, and switch to dark mode.
- Fixed two issues found by the run: the result check now allows the total to appear twice (main card and breakdown), and user-facing copy no longer shows a code path (`taxora/individual_regular_tax.py`).
- Workflow `.github/workflows/android-debug.yml` now also uploads `Taxora-android-ui-screenshots.zip` (16 PNGs) as an artifact and as a prerelease asset, and uploads screenshots plus test XML on failures.
- Workflow run 50850670919 on `main` (commit 649860d) succeeded: 11 UI tests and 8 calculator tests passed, APK built and verified, 16 screenshots captured, prerelease assets updated. APK is 16,595,541 bytes, SHA-256 `9d14fc92777f85276d51b4b336c9f33fc800ec47a4a1bf2b973b07269a308108`.
- Viewed all 16 rendered screens. Layout, contrast, spacing, labels, error messages and light/dark themes look consistent. Not verified on a real phone or emulator; that check is still open.

## 2026-12-21 release 1.0.2 preparation
- Bumped version to 1.0.2 and renamed the PyInstaller spec to `packaging/taxora-1.0.2.spec`; updated `tests/test_version.py`, README, release notes and known issues.
- Rewrote `docs/INTEGRATION.md` to describe the current engine, printing, UI, store, connections and limits. Added plain-language explanations of the seven open judgment calls to `docs/DECISIONS_V1.md`.
- Full suite before release prep: 4,988 passed, 0 failed, 19 skipped, 2,173 subtests. Release check and version tests to be rerun after these edits.
- Fixed `data/pdf_field_maps/1120sm3-2025.json` source URL to `https://www.irs.gov/pub/irs-pdf/f1120sm3.pdf` (same pinned SHA-256; the old irs-prior URL returns 404 and broke the 1.0.2 Windows build).
- Windows workflow run 50837131064 on tag `v1.0.2` completed with success; it built and smoke-tested `Taxora-1.0.2.exe` (38,030,251 bytes) and published GitHub release v1.0.2.
- Android: no Android toolchain, SDK, UI layer or publishing account exists in this environment; no APK was built or published.

## 2026-12-21 future-work pass (batch 2)
- Form 1120 2025 Schedule C (page 2) and Schedule K (pages 4-5) value helpers and map keys added in `taxora/form1120_pdf.py` and `data/pdf_field_maps/1120-2025.json`; filled rendered pages checked with PyMuPDF. Focused print/map/schedule tests passed.
- Georgia Form 500 line 9 wired to `state_ga_schedule1.compute_schedule1` through `schedule1_inputs`; all `tests/test_state_ga*.py` passed.
- Form 1041 Schedule B lines 2, 4 and 5 can be derived from the Schedule A result via `schedule_b_from_schedule_a`; new `tests/test_form1041_schedule_a.py` and return wiring tests passed.
- Combined focused run for all three changes passed; checklist, known issues and progress updated.
- Full suite at main after batch 2: 4988 passed, 0 failed, 19 skipped, 2173 subtests passed (189.83s). `scripts/release_check.py` passed.

## 2026-12-21 future-work pass (continued)
- Built Form 1040-NR Schedule A line 1b phase-down: 30% of line 11b over $500,000 ($250,000 MFS), floor $10,000 ($5,000 MFS), MFS halves the worksheet limit. Sources: i1040nr--2025.pdf (thresholds, floor) and i1040sca--2025.pdf State and Local Tax Deduction Worksheet (30% rate). `tests/test_form1040nr_schedule_a.py` 14 passed.

## 2026-12-21 future-work pass
- Merged PR #6 and PR #7 after rebase (see the Track 7 entry below).
- Wired the Georgia other-state credit worksheet into Form 500 line 18: `form500(other_state_credit_inputs=...)` computes the credit and refuses giving both the worksheet and a direct line 18 amount. Georgia focused tests pass.
- Wired Form 1041 Schedule A into the return set: `form1041_return.build(q)` accepts `q["schedule_a"]` and sets page 1 line 13 from Schedule A line 7, refusing a duplicate page 1 charitable amount. Form 1041 focused tests pass.
- Updated checklist 8.1 and 11.9 and KNOWN_ISSUES.

## 2026-12-21 Track 7 (PR #6 and PR #7 rebase and merge)
- Rebased PR #6 (`claude/project-thread-g5b3yi`) onto `main` with no conflicts and merged it: Form 1041 Schedule A charitable deduction and K-1 charitable deduction (`taxora/form1041_schedule_a.py`, `taxora/form1041_k1.py`; `tests/test_form1041_k1.py` 7 passed).
- Rebased PR #7 (`claude/project-thread-tffkoe`) onto `main`. Conflict in old Form 709 WIP files resolved in favour of the newer `main` versions already using the current Form 709 API; added the PR's new Form 990 family files (`taxora/form990.py`, `taxora/form990_schedule_a.py`, `taxora/form990ez_return.py`, `taxora/form990t.py` with their tests, 38 focused tests passed).
- Updated checklist 8.1-8.3 and `docs/PARALLEL_TRACKS.md`. Full suite after the merge: 4969 passed, 0 failed, 19 skipped, 2164 subtests passed (190.92s).

## 2026-12-21 Tracks 2-6
- Track 2 (Form 4562 wiring): added `taxora/form4562_amortization.py` `return_wiring()` for Part VI line 44 and Part V Section C; wired Part VI line 44 into Form 1065 page 1 line 21 and Form 1120-S page 1 line 20 (+ Section C review text) in `taxora/form1065_return.py` and `taxora/form1120s_return.py`; wired the S corporation `s_corp_c_corp_3_years` section 291 workpaper (`form4797_part3`) into Form 4797 lines 6 and 13 for Form 1120-S. Sources: pinned 2025 Form 4562 and Form 4797 instructions. Tests: `tests/test_form4562_part_vi.py`, `tests/test_form4562_part_v.py`, `tests/test_form4562_depreciation.py`, `tests/test_form1065_return.py`, `tests/test_form1065_pdf_set.py`, `tests/test_form1120s_return.py`, `tests/test_form1120s_pdf.py` (all pass). Still open: Form 4562 PDF fill of Part VI/Section C and the 1040 path.
- Track 3 (Print gaps): added `data/pdf_field_maps/1120sm3-2025.json` (341 fields from pinned `f1120sm3-2025.pdf`, rendered and checked), `schedule_m3_values` in `taxora/form1120_pdf.py`, one-hyphen template fallback in `taxora/print_set.py`, `1120sm3` attachment sequence, and appended Form 1065 statement pages to the 2025 official PDF set (`taxora/form1065_pdf.py`). Tests: `tests/test_form1120_pdf.py`, `tests/test_form1065_pdf_set.py`, `tests/test_form1065_pdf.py`, `tests/test_form1125_pdf.py`, `tests/test_print_set.py`, `tests/test_year_2024_form1120_pdf.py`, `tests/test_e2e_print_set.py`, `tests/test_field_map_generated.py`, `tests/test_pdf_fill.py`, `tests/test_pdf_fill_all_checkboxes.py`, `tests/test_pdf_fill_checks_with_text.py` (all pass). Still open: 1120 Schedule C/K maps, K-1 overflow statements in the mapped 1065 set, M-3 Part I check boxes.
- Track 4 (Captions): added 118 captions to `data/pdf_captions/*-2025.overrides.json` for 4562, 1040sc, 1040se, 2210, 3800, 1040, 8824 and 4684, each taken from the printed 2025 PDF page text and position checked; updated `RECORDED` counts to fallback 0 on those listed pages. Tests: `tests/test_render_caption_checks.py` (3 passed; pymupdf was installed locally only, not added to project dependencies). Still open: other 2025 forms/pages outside the listed set, and visual readability review.
- Track 5 (Storage/UI): `taxora/ui/workspace.py` autosave now calls `ClientStore.autosave_draft` with the revision check and adds `pick_hoa`/`jump("hoa_1120h", field)`; `taxora/ui/hoa_screen.py` adds `focus_field`. Tests: `tests/test_ui_workspace_wiring.py`, `tests/test_ui_entry_flush.py`, `tests/test_ui_personal_return_screen.py`, `tests/test_hoa_screen_ui.py`, `tests/test_diagnostics_panel_model.py`, `tests/test_diagnostics_panel_ui.py`, `tests/test_ui_session.py`, `tests/test_autosave_revisions.py`, `tests/test_firm_access_autosave.py` (all pass under Xvfb). Still open: Windows visual review (14.1-14.6).
- Track 6 (Federal return fixes): no federal test failures remain after the reference pass; no additional code change needed. `f8979.pdf`/`i8979.pdf` remain named PDF blockers.
- Added `taxora/form_screens.py` title for `1120sm3` so the new map has an entry screen, and added `f8824--2025.pdf` to `data/irs-2025-pdf-sha256.json` (327 PDFs; `scripts/verify_irs_manifest.py` passes).
- Full suite: `xvfb-run -a .venv/bin/python -m pytest -q --continue-on-collection-errors -p no:cacheprovider` (run with local Xvfb DISPLAY) -> 4,944 passed, 0 failed, 19 skipped, 2,164 subtests passed. The 7 judgment calls in `docs/DECISIONS_V1.md` stay open; Windows checks remain owner work; Track 7 (PR #6/#7 rebase) was not done.

## 2026-12-21 Track 1 reference sources
- Fetched and SHA-256 verified the federal 2025, 2024 and 2026 reference sets and the state pin sets into gitignored `references/`. `scripts/fetch_pinned_references.py` now tries IRS file-name variants (`--2025`, `-2025`, no suffix) and reuses an already-verified file with the same SHA-256 under the pinned name. This resolved `f1120sm3-2025.pdf`, `f7203--2025.pdf`, `f7205-2025.pdf`, `i7205-2025.pdf`, `f8995ad--2025.pdf`, `f172--2025.pdf`, `i172--2025.pdf`, the v1b aliases (`f1040es`, `f1045`, `f1116`, `f2441`, `f4972`, `f6252`, `f8396`, `f8582`, `f8859`, `f8908`, `i2441`, `i8582`), `f8993--2025.pdf`, `i8993--2025.pdf`, `f1118sk--2018.pdf`, `i1118sk--2018.pdf`, `p510--2025.pdf`, `f8611--2021-12.pdf`, `f2439--2021-11.pdf`, `f8826--2017-09.pdf`, `f1125a--2025.pdf`, `f1125e--2025.pdf`, plus the missing Mississippi 2025 forms and instructions.
- Merged the verified 2025 federal pin lists into `data/irs-2025-pdf-sha256.json` (326 files; `scripts/verify_irs_manifest.py` passes) and added the verified Mississippi files to `data/ms-2025-sources-sha256.json`. Added `tests/conftest.py` to create the gitignored `.artifacts` folder used by migration/storage tests. Updated `BLOCKED_SOURCES.md`, `docs/DECISIONS_V1.md` and checklist 1.3 (PARTIAL).
- Tests: `xvfb-run -a .venv/bin/python -m pytest -q --continue-on-collection-errors -p no:cacheprovider` (Xvfb installed locally under `/tmp/xroot` because the container has no `xvfb-run`) -> 4,926 passed, 0 failed, 22 skipped, 2,141 subtests passed. The 7 judgment calls in `docs/DECISIONS_V1.md` stay open. Remaining blockers: `f8979.pdf`, `i8979.pdf`, the AR/SC/TN/WV state pins, and the Windows checks (16.1, 16.2, 14.1-14.6). Tracks 2-6 and the PR #6/#7 rebase (Track 7) were not started in this session.

## 2026-12-20 verification baseline (cloud session)
- Environment fixed: Python 3.13 with tkinter from uv (`uv python install 3.13`), run under `xvfb-run`. Tk modules now load.
- Federal references fetched from the pins with `scripts/fetch_pinned_references.py`: 387 of 404 federal 2025 PDFs verified against their SHA-256 pins. 17 are not served at the pinned revision (listed in `docs/DECISIONS_V1.md`).
- Suite after the fix: 4,852 passed, 52 failed, 44 skipped, 0 collection errors. Remaining failures are missing reference PDFs (Form 1118 and 1118 Schedule K, HOA 8611/2439/8826, Form 8993, 1125-A, 1120-S Schedule M-3, p510) plus a few migration and source-registry checks. Work split into tracks in `docs/PARALLEL_TRACKS.md`.
- Scope decided by owner: federal v1.0 first as the test, then all states; PR #6 and PR #7 to be merged after rebase.
- Ran the full suite on `claude/sharp-babbage-kiqacd` in a Linux container with Python 3.13: 4,557 passed, 145 failed, 88 skipped, 19 collection errors (`pytest --continue-on-collection-errors`).
- The 19 collection errors are all `ModuleNotFoundError: No module named 'tkinter'` (Tk UI modules; no display or tkinter here). Not code defects.
- Most of the 145 failures are `FileNotFoundError` for pinned IRS/state PDFs under `references/` (gitignored, absent in this container: for example `f1120h--2025.pdf`, `f1118--2025.pdf`, `f1065--2025.pdf`, `f8993--2025.pdf`). They need the local reference set and cannot pass here until it is restored.
- No code changed in this session. The remaining "Code I can do" items in `REMAINING_WORK.md` (Form 4562 Part VI/Section C wiring, 1120 Schedule M-3 placement, 1065 Schedule B fill, caption and UI gaps) were not started. They change tax-return paths and need PDF fixtures to verify, so they are left for a session with the reference set in place.

## 2026-12-19 tax year 2026 start
- Checked irs.gov 2026 sources with `scripts/acquire_2026_references.py`: 101 PDFs with printed revision 2026 are pinned in `data/irs-2026-pdf-sha256.json` (including Form 1040 and Schedules 1, 1-A, 2, 3, 8, B, C, D, E, SE, K-1/K-2/K-3, Forms 6251, 8863, 8960, 8962, 8889, 1065, 1120-S, 1120-H, i1040sse, i4562, i8863, i8995, Publication 1040 (2026) and Rev. Proc. 2025-32); 122 files are still 2025 revisions (including Form 1120, 1040 Schedule A, 4562, 4797, 8949, 8995, 8995-A and i1040gi); 38 downloads could not be classified and are listed as `failed` (status 200) without pins.
- Built the first 2026 layer: `year_rules.py` 2026 sources/values and `SUPPORTED_YEARS=(2024,2025,2026)`; `scripts/build_tax_table_2026.py` and `scripts/build_eic_table_2026.py` generated `taxora/tax_table_2026.py` (2,062 rows, pages 2-13) and `taxora/eic_table_2026.py` (1,405 rows, 8 footnotes, pages 16-27) from pinned Publication 1040 (2026); `taxora/eic_2026.py`; 2026 paths in regular tax/QDCGT/simplified QBI, standard deduction only (Schedule 1-A refused), Schedule SE, NIIT, Form 8863, Section 179, Schedule 8812/CTC and a limited `form1040_from_data(tax_year=2026)` path. 2026 AMT is refused (`amt_6251._amt_rules` limited to 2024/2025; 50% phase-out not built). `form1040_from_data(tax_year=2026)` also refuses Schedule A workpaper, capital/Schedule D, Form 8889, Form 8995-A, Schedule 1 worksheets, 2026 Schedule EIC filer/child tests and user Schedule 2/3 amounts. See `YEAR_2026_STATUS.md`.
- Tests: added `tests/test_source_pins_2026.py`, `tests/test_year_2026_individual.py`, `tests/test_year_2026_from_data.py`; moved stale 2026-unsupported assertions to 2027 in 2024/2025 suites. Focused run of 22 modules: 348 tests, 4 errors (all missing tkinter), 0 failures. Full suite: 4,745 tests, 25 errors (all `ModuleNotFoundError: No module named 'tkinter'`), 25 skipped, 0 failures; `git diff --check` clean; release check passed inside the suite.
- Open: 2026 AMT/Form 6251, Schedule 1-A, Schedule A, Schedule D/capital and Schedule D Tax Worksheet, Form 8889, Form 8995-A, full Schedule 1 worksheets, Schedule EIC tests, 2026 bonus/listed-property limits, all business 2026 chains/PDFs, niche federal returns, states, 2026 field maps/captions/print sets, coverage registry entries and UI checks. Work is uncommitted.

## 2026-12-16 HOA passive-credit carryforward
- Form 8810 passive-credit carryforward lifecycle: Worksheet 6 unallowed balances now export as a reviewed next-year bundle keyed by activity, Form 3800 source/destination and origin year; imports validate the consecutive tax year and match each activity/vintage without mutating current review inputs. If the reviewed Part III basis election reduces an unallowed credit, the outgoing bundle reduces only that selected vintage. The HOA preview/PDF expose the carryforward, and the saved Form 8810 review preserves the incoming bundle across reopen. IRS sources: pinned `f8810--2025.pdf` p. 1 and `i8810--2025.pdf` pp. 12-13 (Worksheet 5/6 and prior-year unallowed credits). This closes the explicit package/import/export path; automatic later-year draft transfer and calculation remain open, so checklist 3.5 stays PARTIAL. Verification: `python -m pytest tests/test_hoa_passive_8810.py tests/test_hoa_pdf.py tests/test_hoa_saved.py -q` — 58 passed, 19 subtests passed; `git diff --check` and `compileall` passed.

## 2026-12-16 HOA backend continuation
- Form 1118 Schedule A (HOA): the review PDF now attaches the pinned 2025 IRS page 1, populated by category and up to three country/source rows per page. Additional rows get further official Schedule A pages; each page has totals scoped to the displayed rows. Income, currency codes, columns 13(a)-(k), apportioned deductions, NOL, line 16/17 totals, and identity are mapped; a continuation preserves detailed deduction types and source IDs. Sources: `f1118--2025.pdf` p. 1 and `i1118--2025.pdf` pp. 9-12, SHA-256 checked against the 2025 registry. The attachment is marked draft/support and does not imply that Form 1118 is complete; the other required schedules and full Form 1118 gate remain open. Verification: `python -m pytest tests/test_form1118_schedule_a.py tests/test_form1118_schedule_a_pdf.py tests/test_form1118.py tests/test_hoa_pdf.py tests/test_hoa_saved.py -q` — 54 passed, 16 subtests passed; `git diff --check` and `compileall` passed.

## 2026-12-16 HOA backend continuation
- Form 4136 line 11 now calculates all eight 2025 alternative fuels, including the IRS LPG/CNG/LNG GGE/DGE factors, base rates and type 5 bus rates; each fuel row can have its own eligible use type. Tax-paid ultimate-purchaser/use and duplicate-credit review is required. Form 4136 and every activity Schedule A receive the line 11 types, converted equivalents, costs and credits; mixed types attach an activity-level continuation, and type 5 rates plus the required “Bus” notation print. Line 11 credits reconcile to HOA line 23e and survive review save/reopen. Sources: pinned `f4136--2025.pdf` p. 3 and `i4136--2025.pdf` pp. 2, 6. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py tests/test_source_registry.py tests/test_form4136_vendor.py tests/test_form4136_alternative.py -q` — 97 passed, 168 subtests passed; `git diff --check` clean. Form 4136 checklist item 3.5 remains PARTIAL.
- Form 4136 registered ultimate-vendor lines 6a-b, 7a-c, and 8a-f now compute at the 2025 IRS rates/CRNs, with required UV/UP/UB/UA registration prefixes, buyer certificate/waiver review, sale-date and duplicate-gallon controls, type 9 line 8f pairing, and the government/blocked-pump sales statements. Main Form 4136 and each activity Schedule A print the registration numbers and line totals; line 7a/b shared cost and credit boxes reconcile, line 8d/e continuations print activity and type details, and all vendor credits flow to Form 4136 line 17 and HOA line 23e. Sources: pinned `f4136--2025.pdf` pp. 2-3, `f4136sa--2025.pdf` p. 2, `i4136--2025.pdf` pp. 4-5, `p510--2025.pdf` pp. 52, 54, 56-57. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py tests/test_source_registry.py tests/test_form4136_vendor.py -q` — 91 passed, 168 subtests passed; `git diff --check` clean. Form 4136 checklist item 3.5 remains PARTIAL.
- Form 4136 line 13 now computes registered credit-card issuer claims for government-exclusive diesel and kerosene at $.243/gallon and aviation kerosene at $.218 (taxed at $.219) or $.243 (taxed at $.244). Claims require a valid IRS issuer registration and explicit review of government-only purchase, tax collection/consent, vendor reimbursement, and valid purchaser certificate conditions. Registration, gallons, actual cost, credits and the line 13c alternate-rate notation print on Form 4136; credit totals reconcile to the HOA fuel credit and survive review save/reopen. Sources: pinned `f4136--2025.pdf` p. 4 and `i4136--2025.pdf` p. 6. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py tests/test_source_registry.py -q` — 85 passed, 163 subtests passed. Form 4136 checklist item 3.5 remains PARTIAL.
- Form 4136 line 16a calculates the $.001/gallon credit for exported dyed diesel and exported gasoline blendstocks taxed at $.001, aggregating their gallons/costs and rounding the combined line credit; line 16b calculates exported dyed kerosene at $.001. Reviewed exporter identity, taxed/dyed fuel and export evidence; main form and activity Schedule A print rows and totals. Sources: `f4136--2025.pdf` p. 4, `f4136sa--2025.pdf` p. 4, `i4136--2025.pdf` pp. 2, 6. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py tests/test_source_registry.py -q` — 83 passed, 163 subtests passed.
- Form 4136 line 15 computes the $.046/gallon blender credit on undyed diesel taxed at $.244 that was used to produce diesel-water emulsion. It requires reviewed IRS Form 637 activity M registration and the four required certifications (14% water, U.S.-manufacturer EPA-registered additive, taxed diesel input, and use/sale in the blender's trade or business). The review PDF attaches the certification statement and prints registration, gallons, actual cost and credit to Form 4136 and per-activity Schedule A. Publication 510 (December 2025) is source-pinned. Sources: `f4136--2025.pdf` p. 4, `f4136sa--2025.pdf` p. 4, `i4136--2025.pdf` p. 6, `p510--2025.pdf` p. 16. Verification: 82 passed, 163 subtests passed in the focused Form 4136, saved-return, UI, and source-registry suite.
- Form 4136 line 14a now computes diesel-water emulsion at $.197/gallon or $.124 for type 5 buses, and line 14b exports at $.198/gallon. Reviewed claimant/use and export evidence, form fields, activity Schedule A pages, persistence and HOA credit/refund reconciliation are implemented. The final PDF draws the row values and line 17 totals visibly; the bus rate patch replaces the IRS template's preprinted $.197 on both the main form and Schedule A. Rendered output confirmed type, rates, gallons, costs, credits and totals. Sources: pinned `f4136--2025.pdf` p. 4, `f4136sa--2025.pdf` p. 4, `i4136--2025.pdf` p. 6. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py -q` — 67 passed, 20 subtests passed. Item 3.5 remains PARTIAL.
- Form 4136 lines 4a-f calculate undyed non-aviation kerosene at $.243 (line 4a permitted use types), $.243 (farm use), $.17 (eligible bus use), $.244 (exports), $.043 (type 2 off-highway, fuel taxed at $.044), and $.218 (type 2 off-highway, fuel taxed at $.219). Line 5a/b calculate commercial aviation at $.200/$.175 for kerosene taxed at $.244/$.219; lines 5c/d calculate eligible noncommercial aviation at $.243/$.218 for reviewed types 1/9/10/11/13/15/16; line 5e calculates foreign-trade LUST tax at $.001/gallon and requires a corresponding type 9 line 5c/d claim for the same activity. The editor requires relevant use, claimant, dye/no-waiver, export and paid-rate reviews. The main form and per-activity Schedule A pages print types, gallons, actual costs and credits; 4a/4b shared costs and credits reconcile. Saved return tests exercise all kerosene claim rows and combined credit/refund totals.
- Pinned-source evidence: `f4136--2025.pdf` p. 2, `f4136sa--2025.pdf` pp. 1-2, and `i4136--2025.pdf` pp. 3-4; CRNs 346, 347, 354, 355, 369, 377, 414, 417 and 433. Rendered main Form 4136 page 2 and Schedule A pages 1-2 confirm labels and populated values.
- Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py -q` — 66 passed, 18 subtests passed. Form 4136 checklist item 3.5 remains PARTIAL; registered vendor claims, other fuels and additional credit requirements remain open.

## 2026-12-15 HOA backend continuation
- Form 1118 (HOA): implemented a source-pinned 2025 Schedule B limitation engine for reviewed PAS/GEN/FB categories, computing Part II lines 6-14 and Part III lines 7-10 with rounding from the IRS instructions; category inputs reconcile into HOA line 21, the review PDF includes a clearly labeled Schedule B workpaper, and the review payload survives save/reopen. Full Form 1118 preparation remains partial: Schedules A/C-I/J/K/L, full category/carryover treatment, and official Form 1118 attachment are not implemented. Sources pinned in `taxora/source_registry.py`: f1118--2025.pdf and i1118--2025.pdf. Verification: `python -m pytest tests/test_form1118.py tests/test_source_registry.py tests/test_hoa_pdf.py tests/test_hoa_saved.py -q` — 56 passed, 156 subtests passed.
- Form 4136: added reviewed gasoline line 1c types 5/7 and 11/13/14/15, and undyed-diesel line 3a types 11/13/14/15; per-activity Schedule A codes, UI serialization, and saved-review paths are covered. Sources: pinned 2025 Form 4136 and Instructions pp. 3-4. Commits pushed on taxora/hoa-review-2025: 5782d76, 6db60b0, d0264ec, a34e16c.
- Verification before the latest persistence-only addition: python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py -q — 49 passed, 6 subtests; specialty gasoline save/reopen regression — 1 passed.
- HOA late-payment interest now has an optional backend path using the shared daily-compounding engine when reviewed quarterly rates/rulings are supplied; taxes paid by the due date produce zero interest, missing rates remain explicitly uncomputed, and output includes segment/source details. Interest on penalties and payment allocation remain uncomputed. IRS source for the 2026 Q2 rate fixture: Rev. Rul. 2026-5 (6%); the broader 2025 HOA gate remains partial.
- Verification: python -m pytest tests/test_hoa_penalties.py -q — 9 passed, 2 subtests passed.
- Combined verification after interest integration: python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py tests/test_hoa_penalties.py -q — 59 passed, 8 subtests passed. Specialty gasoline persistence was rerun separately and passed.


## 2026-12-11 business backend continuation

- Form 1065 page 1: added strict unknown-field rejection and source-registry enforcement to the existing lines 1a-23 computation; registered verified 2025 Form 1065 (`f1065--2025.pdf`, SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`) and instructions (`i1065--2025.pdf`, SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`). The registry entries cite the local canonical D: reference library. The full return remains partial; checklist 5.2 now documents exact supported lines and remaining leaf-workpaper scope.
- Verification: `python -m pytest tests/test_form1065_chain.py tests/test_form1065_chain_print.py tests/test_source_registry.py tests/test_return_entry_screen.py -q` — 59 passed, 73 subtests passed.
- Texas franchise tax: added Form 05-160 Part A-C credit-claim validation in `taxora/state_tx_franchise.py`. It computes the 50% limit from tax due before credits, checks entered category claims against the caller-supplied available amounts and the limit, rejects a combined claim above the limit, and returns Form 05-158-B line 32 total and remaining tax. It does not calculate credit-specific eligibility or carryforwards and does not choose allocation priority.
- Source pin: Texas Comptroller 2025 Form 05-160, `references/state-local/US-TX/2025/05-160-f-25.pdf`, SHA-256 `78ac715ae53504344fe6f76760df442f6b0bf5b0bdc172acf987a5a393d3b99b`; Part A items 1-2 and Part C items 14-23.
- Verification: `python -m pytest tests/test_state_tx_franchise.py -q` — 36 passed.
- Full suite: `python -m pytest -q` — 2,342 passed, 1,538 subtests passed, 2 failed. Failures are the pre-existing Tk screen test (local Python Tcl/Tk installation missing `ttk/clamTheme.tcl`) and return-evidence test whose Windows path policy requires P: while the authorized development checkout is on D:. Neither failure is in the Texas module.
- Checklist 11.1 remains PARTIAL. The active checklist in this worktree is `COMPLETION_CHECKLIST.md`; no competing copies are being edited here.

### Texas Item 28 continuation

- Added `compute_tx_item28` for Form 05-158-A Items 28-29: 10% of eligible solar and clean-coal amortized cost, eligible relocation costs only on the first annual report, deductions limited to apportioned margin, and no carryover for the disallowed excess. Connected the result to the standard-rate tax calculation; EZ rejects Item 28 inputs.
- Statutory criteria remain explicit caller attestations and cost amounts are prepared workpaper inputs. Source: Texas Comptroller 2025 Form 05-914 SHA-256 `d0066e19c5b180f22687737796209e80b51bd06c73c375f6f59c2c828a7a7f09`, Item 28; Texas Tax Code §§171.107, 171.108, 171.109. Solar eligibility includes in-state use and qualifying amortization; clean-coal and relocation requirements also need workpaper validation before this gate can be called complete.
- Verification: `python -m pytest tests/test_state_tx_franchise.py -q` — 42 passed, 2 subtests passed. Checklist 11.1 remains PARTIAL.
- Full suite after this change: `python -m pytest -q` — 2,347 passed, 3 skipped, 1 failed, 1,547 subtests passed. The only failure is the existing Windows P: drive restriction in `test_return_evidence`; the authorized checkout and synthetic temp DB are on D:. No Texas tests failed.

### Form 1065 Schedule L continuation

- Expanded `schedule_l_1065` to compute printed 2025 asset lines 1-14, contra-asset net rows 2/9/10/12, and liabilities/capital lines 15-22 from explicit line inputs, refusing missing/extra rows, negative amounts, and contra-assets greater than the associated asset. The output includes the existing line 14/22 balance diagnostic.
- Source: pinned 2025 printed Form 1065 Schedule L (PDF SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`). Checklist 5.3 remains PARTIAL; this adds numeric Schedule L computations, not printed Schedule L output.
- Verification: `python -m pytest tests/test_form1065_schedules.py tests/test_source_registry.py -q` — 49 passed, 74 subtests passed.
- Full suite after Schedule L changes: `python -m pytest -q` — 2,352 passed, 1,548 subtests passed, 2 failed. The failures are environment-level Tk startup (missing Tcl `init.tcl`) and the existing P: drive return-database restriction while running from the authorized D: checkout; no Schedule L test failed.

### Texas Item 17 other compensation

- Added `compute_tx_item17` (Form 05-158-A Item 17, Other): active duty personnel compensation and aerospace costs are added, undocumented worker compensation is subtracted, and the signed result feeds the compensation option for Item 21 through the new `compensation_other` input of `compute_tx_franchise_tax`. Unknown categories, negative category amounts, floats and EZ use are refused. Item 13 (Other COGS, same categories) is not built.
- Sources: Texas Comptroller 2025 Form 05-914 SHA-256 `d0066e19c5b180f22687737796209e80b51bd06c73c375f6f59c2c828a7a7f09` (re-downloaded and verified this session from comptroller.texas.gov/forms/05-914.pdf). Form 05-160-f-25 `78ac715ae53504344fe6f76760df442f6b0bf5b0bdc172acf987a5a393d3b99b` also re-verified. Form 05-158-A-25 (report form) downloaded, hash `51f851674677e8a56de35896212fee4af72a698296ba37d8556f8d2fd86fa8ac`, not yet pinned in `data/`.
- Verification: `python -m pytest tests/test_state_tx_franchise.py -q` — 56 passed (switch on, enforced by conftest); a switch-off refusal test is included. Full suite with TAXORA_STATES unset and set: the same failures as the base branch tip (Tk UI and local-reference environment failures), no new failures.

### Texas tax and credit connection

- Connected the existing Form 05-160 claim validator to the 2025 long-form Texas franchise computation: line 31 tax feeds credit limit; line 32 total claims and line 33 after-credit tax are returned; line 34 discount is zero and line 35 total tax due equals line 33. EZ mode rejects credits, consistent with the 2025 Comptroller instructions.
- Verification: `python -m pytest tests/test_state_tx_franchise.py -q` — 44 passed, 2 subtests passed. Full suite after the credit wiring: `python -m pytest -q` — 2,351 passed, 3 skipped, 1,548 subtests passed, 2 failures. One Tk UI test fails because the local Tcl/Tk install is missing `ttk/notebook.tcl`; the other remains the Windows P: drive policy test while the authorized checkout is on D:. No Texas tests failed.

### Form 1065 source dependency audit

- Registered official 2025 Form 7205 and its December 2025 instructions (the 2025 form rules specify continued use of the December 2023 form revision), then made Form 7205 computation require both verified pins. Form 1065 now requires verified Form 1125-A, Form 4797, and Form 7205/instructions pins when those source workpapers are used. The `f1125a`, `f4797`, `f7205`, and `i7205` pins match the PDFs in the canonical IRS 2025 reference library.
- Verification: `python -m pytest tests/test_form7205.py tests/test_form1065_chain.py tests/test_form1065_chain_print.py tests/test_source_registry.py -q` — 57 passed, 82 subtests passed.

### Form 1065 Schedule B / M-3 routing

- Acquired the applicable IRS Schedule M-3 (Form 1065) form and instructions to the external canonical reference directory on D:. The IRS instructions state to use the December 2021 form until a new revision is available, and the 2023 instructions remain current for 2025. Added pinned registry entries for both.
- Implemented the four 2025 Schedule M-3 filing tests ($10M Schedule L assets, $10M adjusted total assets, $35M total receipts, reportable entity partner at 50%+) and Schedule B question 4 small-partnership exemption (total receipts under $250K, assets under $1M, timely K-1s, no required M-3). Total receipts are computed from the complete Form 1065 / Schedule K / Form 8825 line list; adjusted total assets remains a caller-prepared worksheet input.
- Verification: `python -m pytest tests/test_form1065_schedules.py tests/test_source_registry.py -q` — 54 passed, 94 subtests passed. Full suite: `python -m pytest -q` — 2,357 passed, 3 skipped, 1,568 subtests passed, 1 failure. The only failure remains the P: drive return-database policy test running from the authorized D: checkout. No Form 1065 schedule or source-registry tests failed.

### Form 1065 adjusted-total-assets worksheet

- Implemented the 8-line 2025 Schedule M-3 adjusted-total-assets worksheet, including distributions, losses, M-2 line 7 positive adjustments, M-2 line 4 negative adjustments, and the K-1 total-liabilities floor. Schedule B question 4 now derives the M-3 requirement from this calculated worksheet instead of accepting an opaque adjusted-assets total. M-2 line 4 now preserves valid negative adjustments.
- Sources: IRS 2023 Instructions for Schedule M-3 (Form 1065), adjusted-assets worksheet lines 1-8, SHA-256 `086c4b79384e4c350ee561b3fe55d7afc7f25535b376d28297b2c87d47345f10`; 2025 Instructions for Form 1065 Schedule M-2 lines 3, 4, and 7, SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`.
- Verification: `python -m pytest tests/test_form1065_schedules.py tests/test_source_registry.py -q` — 57 passed, 94 subtests passed. Full suite: `python -m pytest -q` — 2,359 passed, 3 skipped, 1,568 subtests passed, 2 failures. One local Tk startup test fails because Python's Tcl installation lacks `init.tcl`; the other remains the P: drive return-database policy test while using the authorized D: checkout. No Schedule M-3 or Schedule M-2 tests failed.

### Form 1065 Schedule M-3 Part I income reconciliation

- Added `taxora/form1065_m3.py` for Part I lines 4a-11: removes nonincludible entity income, adds back nonincludible entity losses, includes signed disregarded-entity and consolidation/period/other adjustments, and ties calculated line 11 to the reported amount. Nonzero adjustments require an explicit confirmation that their supporting statements were reviewed. Added a blocker tie from Part I line 11 to Part II line 26(a) / Analysis line 1.
- Sources: December 2021 Schedule M-3 (Form 1065), lines 4a-11, SHA-256 `e4089c97675ba01eb02d53e8a549e6b41f83f4d72fe33e25ac45172470f858c9`; November 2023 instructions pages covering Part I lines 4-11, SHA-256 `086c4b79384e4c350ee561b3fe55d7afc7f25535b376d28297b2c87d47345f10`.
- Verification: `python -m pytest tests/test_form1065_m3.py tests/test_source_registry.py -q` — initially 19 passed, 90 subtests; after line 12 coverage, 21 passed, 90 subtests. Full suite at the Part I change: 2,368 passed, 3 skipped, 1,570 subtests, 2 failures (local Tcl/Tk missing `tk.tcl`; existing P: drive return-database restriction in D: checkout). Schedule M-3 remains partial; its Part I source-selection questions, Parts II/III, and print output are not implemented.

## Current milestone: initial platform foundation (2026-11-30)

Canonical project: `D:\AI Projects\Taxora`. Development uses isolated `D:\AI Projects\Taxora-Workspaces\*` Git worktrees. All acquired references, dependencies, environments, logs, and build artifacts remain on D:. No real taxpayer data is used.

### Repository and architecture

- Required project instructions were read. Initial requirements commit: `4d04200`.
- The GitHub repository `coolchan03/Taxora` was verified through the host's existing Git authentication as private, with main as its default branch. The connected GitHub app did not have access to the new repository; host Git is the working access route.
- Selected one original Python deterministic runtime and immutable year/jurisdiction/form packages. Upstream engines remain isolated evaluation references. No competing engines are merged into production.
- The client-file architecture uses one versioned SQLite-backed .taxora file for a permanent entity and all supported years. The initial backend is restricted to synthetic data until encryption/access/recovery controls are reviewed.

### Implemented and under verification

- Exact decimal input parsing, a validated declarative dependency graph, deterministic package/input fingerprints, and transitive input/legal source tracing.
- A partial 2024 federal Form 1120-H arithmetic package. Qualification, unsupported required attachments, incomplete coverage, and filing are blocking diagnostics. Other returns/years remain explicitly unsupported.
- A machine-readable federal/state/DC coverage-target registry for 2010 onward. Family targets are not claims that every listed tax exists in a jurisdiction or that all actual state/local forms have been inventoried.
- Client identity, annual drafts, transactional history, optimistic revision conflicts, safe identity-only backward transfer, and consistent backups are being verified in the client-storage worktree.
- Aera import proposal validation and explicit arithmetic-context isolation are in progress. Preparing an import does not post it to a return or to Aera.
- UI UX Pro Max is pinned at `8dcc92c1970fa40d204dcdcce42bda9862371501`. The actual original generator ran successfully from its acquired ZIP. The restrained finance design is being adapted to dense native professional preparation screens.

### Test evidence so far

- Root engine/coverage baseline: 21 tests passed, 0 failures, 0.152 seconds; log `.artifacts/engine-green.log`.
- A subsequent regression reproduced an inherited Decimal-trap failure; an Aera import test suite was added before implementation. The latest current suite was intentionally red pending those changes. The earlier green baseline does not imply the current expanded suite passes.
- Client-storage baseline tests were observed red before implementation. Green suite and locking/error-classification regression are pending review.

### Acquisition and baseline work

- Candidate upstream archives are pinned, hashed, and stored outside published source. Actual download/build/license results are being collected by the upstream worktree.
- Actual TelosTax, OpenTaxEngine, and Filed OpenTax build/test commands must finish or record reproducible failures before the baseline milestone can be called complete.
- Excel1040 original-author links for 2010 onward and official federal/state/local reference downloads run independently. A source-label conflict and a separate forecast edition are preserved rather than silently reassigned to tax years.
- Local references and workbooks are ignored by Git. Downloaded forms are not evidence of implemented tax coverage.
- REA is limited to authorized research evaluation; no proprietary software or client data is targeted.

### Current operational constraint

New Tunnel intermittently times out, and P: is heavily active because another project is working on the same host. Remote tool calls are sequenced and large source writes are staged through Python on P:. Existing unrelated processes are preserved.

### Remaining foundation gates

Complete the actual upstream builds/test reports and archive/license manifest; audit exact reference counts and source hashes; finish and review import/storage/UI work; visually verify the native preparation screen; run the integrated suite; update this record with exact changed files and results; commit verified changes and publish the private Git repository.

### Coverage and release gaps

No complete production return, professional-data encryption, OCR pipeline, AI/MCP tools, government form printing, signature workflow, or e-filing transport is implemented. Comprehensive federal business/individual/fiduciary/exempt/estate/gift schedules, state/local taxes, depreciation, basis, carryforwards, reconciliation, and multistate support remain explicitly planned coverage. Critical errors cannot be bypassed to file.

## Continuation: verified calculation and import additions

The user directed additive development to continue on P: and explicitly declined stopping any running work. No further termination, suspension, repair, dismount, or cleanup is part of this continuation.

### Verified root result

`python -B -m unittest discover -s tests -v` in the foundation worktree completed with **35 tests passing in 0.149 seconds**, with no failures or errors. Full output: `.artifacts/foundation-green.log`.

This supersedes the earlier intentionally red root-suite checkpoint. The inherited Decimal-trap regression is fixed using a fresh explicit Context. Aera proposal validation now passes its balanced/unbalanced, identity/year, duplicate-content, changed-export, exact-input, source-split, and book-depreciation tests. CLI JSON parsing and explicit coverage queries also pass.

Verified root implementation files include `taxora/money.py`, `taxora/model.py`, `taxora/engine.py`, `taxora/rules.py`, `taxora/coverage.py`, `taxora/integration.py`, and `taxora/__main__.py`, with tests in `tests/test_engine.py`, `test_coverage.py`, `test_integration.py`, and `test_cli.py`. GUI integration, independent review, and the separate storage suite remain outstanding at this checkpoint.

### UI skill and baseline execution

The pinned UI UX Pro Max installation was confirmed, including archive SHA-256 `3290332295ff6734311751f1432c63df83f0c4c21bb438987776dd1eed1f7740`. The narrower tax-preparation product query found no exact profile; the reviewed adjacent finance profile is adapted in `design-system/taxora/pages/preparation.md`.

The upstream design generator's hard-link publication failed on exFAT. A wrapper compatibility addition uses Windows non-overwriting rename for the generator's own completed temporary design files. Original upstream archive contents are unchanged. Successful final design persistence must be checked separately.

An additive upstream runner, `test_upstreams_v3.py`, was launched. It records commands that exceed an observation threshold and waits for their natural exit; it does not terminate them. The older queued runner observed the active v3 job and skipped its launch, confirmed by `BASELINES_ALREADY_ACTIVE ['21884']`. No comparative engine build or accuracy result is inferred from launch status.

### Storage verification in progress

The existing storage run observed successful abrupt-exit recovery, consistent backups, and safe backward identity transfer. The added real-lock test reproduced an incorrect corruption classification. A narrow constructor fix and the expanded 24-test storage run were launched separately, leaving the earlier run in place. Their final results must be collected before claiming storage verification complete.

## Reviewed core additions: 41 tests passing

The expanded foundation suite completed with **41 tests passing in 0.223 seconds**, exit code 0. Evidence: `.artifacts/review-green.log`. The preceding regression run reproduced the review findings (41 tests, 5 failures and 7 errors) before the fixes. Tests cover controlled errors for malformed source references, exact fractional rates, official-source evidence, and retention of the full import envelope.

Independent review of the original source and the exact executed patch approved the explicitly partial, nonfilable core. The follow-up reviewer verified the patch behavior in memory; the revised remote source reread timed out, so the remote suite and retained-original hash verification are lead/reference evidence.

Changes resolving review findings:
- `taxora/engine.py` validates input/source container shapes and exposes a source catalog; absent/malformed source pins add a critical diagnostic.
- `taxora/rules.py` binds both 2024 IRS originals by their verified SHA-256 values.
- `taxora/model.py` adds the source-catalog evidence contract and states the normalized input-digest scope.
- `taxora/integration.py` retains an independent complete `source_envelope`; period validation still requires review.
- `taxora/money.py` has a separate exact fractional-rate parser. Its synthetic test adds arithmetic capability, not a production tax year or return.
- `tests/test_evidence.py`, the expanded integration tests, and the CLI regression reproduce and protect these behaviors.

Complete operand/parameter schema validation for externally supplied developer rule packages remains a nonblocking framework-hardening task. Only the installed reviewed package is selected by the public calculation entry point. The current `input_digest` describes accepted normalized values and source references, not the entire original request.

### Acquisition evidence now collected

All **19 candidate upstream repositories** have successful pinned archive records. Each record has a full revision, archive SHA-256, size, and license-file evidence. IRS Direct File is included at `e365f9f43446010af36cccf7edecc52953c00fe9`, archive SHA-256 `4db4c521337d97815e6faacda53518cf89430976354ba61af916a80a41d8e60b`. These are source archives, not Git history clones. Upstream build results remain separate and are not inferred from acquisition.

The reference snapshot captured 2026-12-01 04:09:18 UTC and completed 04:12:52 UTC recorded:
- Excel1040: 22 downloaded records, one failed optional 2014 Lite link. Main workbooks for every year 2010â€“2025 are represented; the two 2023 files are distinct revisions and match their labels. The 2026 forecast remains separately labeled.
- Federal IRS: 108 downloaded records out of 3,369 planned.
- Selected state/local collection: 68 downloaded records out of 821 planned, then comprising 61 Louisiana and 7 Mississippi records. Local and additional state acquisitions remain pending.
- Tax-authority directory: 51 of 51 state/DC jurisdiction records with taxation links.

Counts are timestamped acquisition-ledger evidence, not complete tax-form or calculation coverage. Long-running collection jobs continue naturally.

### UI and storage evidence

UI UX Pro Max's generated `design-system/taxora/MASTER.md` now exists (234 lines), with the reviewed native preparation override. Original quick/pro guidance and the MIT license are installed. The wrapper compatibility addition publishes new design files on Windows/exFAT without overwriting an existing master.

All **25 UI-session behavior tests passed in 0.031 seconds**, exit code 0. They cover coalesced edits, matched save acknowledgements, failed/stale saves, conflict rebasing, source override history, explicit zeros versus blanks, and navigation guards.

The real SQLite locking regression now passes after the constructor error-classification fix. The full 24-test storage suite remains in progress. The native widget implementation and actual-window verification have been staged/launched separately; their success must be collected before being claimed.

## JSON export and storage integration correction
The actual native UI save reproduced a strict-JSON rejection because dataclasses.asdict retained diagnostic field tuples. The failed first UI fixture was preserved. Core CalculationResult.to_dict now exports diagnostic fields as JSON lists while leaving the immutable internal Diagnostic tuples unchanged.
The targeted regression first failed for both the partial installed return and an unsupported return. After correction, the full core suite passed **42 tests in 0.186 seconds**, exit code 0. Evidence: .artifacts/json-contract-green.log. Source changes: taxora/model.py and tests/test_evidence.py.
Native window verification will rerun in a fresh synthetic workspace against this corrected exporter; no success is claimed until that result is collected. Additional UI session identity/type guards are being verified in the separate client-storage branch. The full SQLite and upstream build jobs continue naturally.

## Upstream source and license milestone
All 19 requested candidate repositories are acquired as immutable full-commit source archives on P:, with full commit SHAs, archive SHA-256 values, byte counts and pinned license-file evidence. The independently reviewed source-only payload is now integrated: UPSTREAM_MANIFEST.json; docs/upstream-evaluation.md; scripts/acquire_upstreams.py; scripts/test_upstreams.py; registry/upstream_baselines.json; third_party/license-evidence.json; third_party/README.md.
Both reproduction scripts passed syntax and no-process-termination AST checks. The three priority baseline records retain known target pins and explicitly pending results. Unperformed source-integrity comparisons are labeled not yet verified, not mismatches. Normal import bytecode suppression does not imply pip/ensurepip cannot generate bytecode inside the P: environment.
No competing engine implementation was copied into Taxora. TelosTax is a permissive candidate subject to independent rule/dependency validation; Cameron's missing actual license grant remains unresolved; Filed's AGPL/commercial and reserved MeF notices require a deliberate rights strategy. Bundled OpenTaxSolver obligations, model licenses and third-party dependencies remain separate admission reviews. REA is evaluated for authorized interoperability only; no proprietary target was analyzed.
The active original baseline job continues naturally. At the last collected output, Cameron source extraction was complete and P: virtual-environment creation was running; no completed upstream calculation-test result had yet been observed. Host-only execution was also considered, but Cameron's authored compute module requires unavailable yaml, and the CLI also requires click/rich/pypdf. No stubbed substitute or duplicate environment was launched.

## Reference tooling and timestamped acquisition milestone
Integrated four hash-verified, syntax-checked workflow sources (scripts/acquire_references.py, scripts/acquire_state_local.py, scripts/build_agency_registry.py, scripts/audit_references.py), the 51-jurisdiction authority directory (registry/tax_authorities.json), and the source-only reference milestone Markdown/JSON named reference-milestone-20261201T041252Z.
The snapshot covers 22 successful Excel1040 downloads, 108 IRS documents, and 68 Louisiana/Mississippi documents at its stated interval. Main workbook years 2010-2025 are all present; the optional 2014 Lite author's link redirects to account sign-in and remains blocked. It contains no sign-in response/session data. The separately classified 2026 forecast is not a completed tax-year workbook or a calculation package.
The original independent audit had rehashed 56 artifacts, including all 22 workbooks and both 2024 Form 1120-H source bindings, at the last observed checkpoint. Its bulk audit/export process continues naturally in its own worktree and has not been represented as complete. No duplicate acquisition or audit job was started for this integration.
Original references, workbooks, PDFs, ledgers and build outputs remain outside published source. No workbook macros/formulas were run. Acquisition counts and agency links do not establish nationwide forms or calculation coverage. A punctuation encoding correction was applied only to the new foundation Markdown copy and verified against the reviewed corrected SHA-256; original source files and jobs were left intact.


## Native client preparation and supplemental engine checkpoint

The reviewed client implementation is integrated with the existing deterministic core. The source checkpoint includes four runtime modules, two behavioral/storage test modules, the UI verification helper and storage design. Client identity, transactional multi-year drafts, history, consistent backups, conservative identity transfer, threaded/coalesced saving, conflict review, source overrides, dense entry, source navigation, diagnostics and light/dark/accent presentation are implemented for synthetic development.

Final source changes fixed established-form deletion during rebase, exact JSON-type acknowledgement checks, unrelated metadata overwrites, mapped-pane initialization, worksheet reading order/labels and selected-tab F 6 focus. Independent review closed the identified issues. The three actual own-window screenshots were visually inspected and approved.

Fresh integrated verification passed 42 core tests and 36 pure session/worksheet tests with no failures/errors/skips. The final real-window report passed 131 checks and preserved existing saved financial inputs, metadata and revision. The native Windows launcher reported Taxora 0.1.0 foundation through the verified Python 3.13 runtime. Exact evidence and hashes are in registry/client-foundation-verification.json; the user-facing development workflow and limits are in docs/client-preparation-foundation.md.

The existing 23-test and 24-test real-file storage suites were still running at last observation; full completion is not claimed. They were not stopped or duplicated for integration. The original ordinary Git/acquisition/baseline jobs also continue independently. This isolated source checkpoint preserves their worktrees and indexes.

The Cameron OpenTaxEngine supplemental run executed two unchanged synthetic examples with a genuinely pinned PyYAML dependency. It found two exact family-example expectation failures and a single-filer/joint-bracket mismatch, plus recorded approximate refund differences without inventing a tolerance. All 19 authored source files matched the pinned archive before/after. The process exited 1; this is a limited/failing evaluation, separate from the pending full installation/CLI/build baseline. See docs/cameron-smoke-20261201.md and registry/cameron-smoke-20261201.json. Its original local result/log/wheel remain preserved.

The reference export audit separately reached its commit formatting gate and reported one excess blank line at EOF in an owned helper. Read-only diagnosis found only the seven intended staged additions and no staged deletions. A source-only repair and index-preservation improvement are being prepared; the already-published reference milestone remains available.

Coverage remains partial 2024 federal 1120-H only. No complete return, government PDF, e-file pathway or real-client security release is claimed. All other registered coverage rows remain explicit targets/unsupported combinations. The architecture now explicitly describes migration to independently versioned return instances for jurisdiction, period and amendment relationships, preserving permanent client identity and provenance.

Source text is normalized to LF with a single trailing newline in Git; original executed evidence and exact source-disk hashes are retained separately. This commit uses command-scoped fastimport.unpackLimit=0, preserves existing author/committer identity, refuses active commit hooks rather than bypassing them, and touches only an explicit source whitelist. No client databases, downloaded workbooks/PDFs, upstream archives, dependency files or captures enter published source control.

## Storage concurrency observation - 2026-12-01T06:17:45.055466+00:00

The client source checkpoint 1c374f56dbeccb3d11a9dcd1ca8497082523a849 was published and its private remote branch SHA verified. Its 42 integrated core tests, 36 integrated session tests and 131 final visual-only native-window checks remain distinct from the full storage suites.

The original 23-case storage run has now emitted FAIL and ERROR for test_simultaneous_writers_do_not_lose_updates, then passed the tampered-history test and continued to the final transfer-error case. The final traceback and process exit are still pending. The current 24-case run has passed path-extension validation and is running reordered JSON keys, with no failure observed at the last read. Neither full suite is claimed to pass.

Read-only source review established a test-lifetime weakness: its per-thread join(timeout=20) is followed immediately by an assertion, which can skip joining remaining workers before TemporaryDirectory cleanup. The method is unchanged between the two suites; the newer constructor fix only changes busy-error classification. The observed failure's exact cause and any production data-loss defect are not yet established. Existing tests continue naturally, and no speculative source correction or duplicate suite was launched.

This evidence-only update changes registry/client-foundation-verification.json, docs/client-preparation-foundation.md and this progress record. No runtime, test, client database, source reference or calculation coverage changed. The original source checkpoint and failure evidence remain preserved.

## Client worktree integration - 2026-12-01T06:45:58.487236+00:00

The published client source snapshot 3368a8536270cd81c55963db049d78d0db1270e4 is now materialized into the foundation worktree after the ordinary source/provenance commit 646d14025a29a1c6739f37abca2fe6edef3a4ae1. This preserves that branch's existing progress history and adds the client checkpoint sections above. Existing runtime files retain their exact previously verified bytes. The two client test files are copied from the frozen source; no test was launched by this materialization.

Since the earlier storage observation, the original 23-case suite finished naturally with one failure and one cleanup error in 10943.858 seconds. The traceback identifies the timed thread-liveness assertion and subsequent WinError32 cleanup of a still-open fixture. The current 24-case run has also emitted FAIL and ERROR for the unchanged concurrency method and continues at its last observed stage. No full passing storage suite or production data-loss defect is claimed. The independent reviewed candidate under client-storage/.artifacts/storage-concurrency-candidate has entered one focused test against unchanged storage.py; its result remains pending observation.

The accepted return-instance storage direction is documented in docs/decisions/return-instance-storage.md. It selects separately indexed return versions and a lossless legacy archive while retaining permanent client identity. No v2 schema or migration is implemented. Tax coverage and the synthetic-only security boundary are unchanged.

## Client integration and verified concurrency correction

The ordinary foundation branch now integrates the native preparation client and client container on top of source/provenance checkpoint 646d14025a29a1c6739f37abca2fe6edef3a4ae1. The accepted return-instance direction is documented in docs/decisions/return-instance-storage.md: distinct return identities and indexed versions, per-return optimistic checks, dated facts and a lossless legacy archive. This is a design decision; schema v2 and migration are not implemented.

Fresh verification completed at 2026-12-01T07:02:22.346342+00:00. The integrated source passed 42 calculation/import/core tests in 0.173013 seconds and 36 pure session/worksheet tests in 0.041365 seconds. All failure, error, skip, expected-failure and unexpected-success counts were zero. Every imported runtime path resolved into this worktree; its hash was unchanged before and after execution. The final source preflight removed no bytes. The separate 131-check native-window report and actual launcher verification remain pinned in registry/client-foundation-verification.json.

Both original real-file storage suites finished naturally. The original 23-case run exited 1 with one failure and one cleanup error in 10943.858 seconds. The current 24-case run exited 1 with the same harness failure and cleanup error in 9834.926 seconds; its other 23 cases passed. Both tracebacks identify the old 20-second thread-liveness assertion and subsequent WinError32 temporary-file cleanup while a worker still held the database. Those failed harness runs never reached their winner/conflict/history assertions and do not establish production data loss.

The reviewed replacement owns all worker lifetime through completion and closure. Its focused test passed separately against unchanged storage.py: one test, 529.131 seconds, exit 0. The observed path was retried_after_busy: one actual save, one genuine SQLITE_BUSY, both worker connections closed, then the identical stale payload/revision raised actual VersionConflict. The current snapshot exactly matched the winner and history was exactly the initial and winning revisions. No direct simultaneous-conflict path or clean full-suite rerun after promotion is claimed.

Promotion at 2026-12-01T06:50:41.155267+00:00 preserved the original raw test, verified candidate SHA c7e1f58b43273a8a94a1e2fd695469be13002b7f96b6e785b488ec1dd74415c7 in both worktrees, and established AST equality of the other 23 test methods. Independent review was code review, not a separate execution. Detailed observed results and fingerprints are in docs/storage-verification.md and registry/storage-verification.json. Raw database fixtures, tracebacks, screenshots and test outputs remain excluded from Git.

This checkpoint integrates taxora/storage.py, taxora/ui_session.py, taxora/ui_theme.py, taxora/ui.py, tests/test_storage.py, tests/test_ui_session.py, scripts/verify_ui.py, docs/storage-design.md and the client/storage verification records; updates README.md and docs/architecture.md; adds the return-instance decision; and retains the supplemental Cameron harness/results and upstream evaluation already published in the separate client source checkpoint. Only explicit reviewed source paths enter the commit.

Coverage remains partial 2024 federal 1120-H arithmetic with filing blocked. Real-client encryption/access control, same-field client-metadata conflict policy, multi-return migration, document intake, official packages, production Aera posting and authorized e-filing remain unfinished. The Telos and Filed build jobs and reference acquisition/export work continue separately; a launch, extraction progress or validator regression pass is not an upstream calculation/build pass. The initial master assignment is not represented as fully complete.

## Completed reference data and scoped upstream observation

The source checkpoint now includes the completed reference audit snapshot at 2026-12-01T04:29:32.055573+00:00. Root independently verified the exact raw hashes of registry/reference_sources.json, docs/reference-coverage.md and registry/tax_authorities.json, parsed their data and checked the recorded counts. The source export contains 291 successful artifact records: 22 Excel1040 files, 155 IRS documents and 114 selected Louisiana/Mississippi documents. All main workbook years 2010-2025 are present; the separate 2026 forecast is not a released filing package. The optional 2014 Lite public link remains blocked while the main 2014 workbook is present.

The completed audit rehashed 56 retained artifacts, including all 22 workbooks and representative official PDFs. Every successful record retains an acquisition hash, but the entire PDF corpus was not independently rehashed. IRS revision-year records in this snapshot cover 2020-2026, with applicability unassigned where it could not be established. The remaining 3214 IRS and 707 selected state/local planned downloads are explicit pending counts at that snapshot, not current live counters or completed historical packages. No workbook macros or formulas were executed.

The 51-jurisdiction authority directory changed only its Louisiana and Mississippi acquisition counts and incomplete collection status. Root's recursive export scan found no flagged authentication/session fields or URLs. Original PDFs, workbooks, catalogs, append-only ledgers and raw audit evidence remain on P: outside Git. The older 04:12 reference milestone remains separate historical evidence. Exact raw and normalized source fingerprints are in registry/reference-export-verification.json.

This data review is independent of the existing source-fix job for the export helper. That job had reproduced the original EOF formatting failure; no new safety-test PASS, completed source freeze or own-branch commit was claimed by this checkpoint. The original workflow script syntax checks do not stand in for those new index-preservation tests.

The scoped upstream observation at 2026-12-01T07:20:04.381113+00:00 records Telos still extracting its pinned source and Filed v2 with a verified, hash-pinned Bun runtime but no observed completed upstream build/calculation-test result. The first Filed attempt failed our license-format validator before runtime execution or upstream commands. Its corrected classifier passed exact-notice and negative-notice checks without changing approved commands or process-lifetime constraints. Bun's own MIT designation and mixed bundled-component licenses are recorded separately; redistribution compliance is not asserted. The original failed attempt and all existing jobs were preserved.

Changed source paths: registry/reference_sources.json, docs/reference-coverage.md, registry/tax_authorities.json, registry/reference-export-verification.json, registry/upstream_baselines.json, docs/upstream-evaluation.md, README.md and PROGRESS.md. This checkpoint changes metadata/documentation only. Runtime, calculation rules, test source and tax coverage are unchanged. No new full calculation/storage suite, nationwide form coverage, completed candidate baseline or filing readiness is claimed.

## 2026-12-01 â€” independently versioned return storage (synthetic development)

Added an opt-in SQLite schema-v2 provider under the same permanent client identity. Returns have separate UUIDs, revision counters, immutable histories and heads. Identity records explicit jurisdiction/form/catalog references, tax-year label, period, filing kind and pinned relationships; unknown scope stays unresolved. Confirmed identity corrections create separate instances with immutable reasons and anchors.

Added lossless v1 migration into an exclusive review-candidate file. Read-only capture preserves all original raw JSON strings, hashes, timestamps, revisions and client metadata in sealed archive tables. A fresh full-snapshot comparison detects later source metadata or financial edits at its observation time. Migration does not switch the active application or infer form/period scope.

Independent source review identified a SQLite replacement-insertion guard gap, reproduced by two focused failures. Persisted duplicate-key insertion triggers close that gap; retained-history relationship and confirmed-identity checks are also exercised. The original 35-test run completed with 0 assertion failures and 1 test-cleanup error from an unclosed fixture connection; that evidence is preserved. The fixture now explicitly closes its SQLite connection. Final working-source verification completed at 2026-12-01T16:12:03.423788+00:00: 42 new v2, 42 core and 36 session tests passed, with zero failures/errors/skips/expected failures/unexpected successes. All recorded source hashes were unchanged and imported runtime paths resolved to this worktree. This final run includes the corrected malformed-source fixture and the promoted insertion guards; it does not replace the separate old v1 storage evidence.

Exact final verification outcomes and source hashes are recorded in docs/storage-v2-verification.md and registry/storage-v2-verification.json.

The native interface and v1 runtime remain unchanged. This milestone adds no complete tax return, government PDF, encryption, real-client admission, e-filing authorization, dated ownership/classification fact ledger, cross-client combined-return relationship or automatic migration cutover. See docs/storage-v2.md for API/CLI use and limits.

The engine continuations launched at 2026-12-01 15:34 UTC preserve the incomplete historical baselines. Current process inspection did not find their earlier matching runners; their exits were not observed. New continuation scripts verify retained source/archive/runtime hashes, reuse completed environments and caches, create missing Filed archive members exclusively, and preserve mismatches or existing compiled outputs as blockers. They do not terminate processes. All new temporary-directory settings and package caches are bound to P:, with a child temporary-directory probe before Cameron package operations. Existing historical logs, including an older pip temporary path on C:, remain intact.

Changed files: the three new taxora/return_*.py modules, scripts/migrate_client.py, five tests/test_return_*.py modules, return-instance decisions/plan, docs/storage-v2.md, docs/storage-v2-verification.md, registry/storage-v2-verification.json, README.md, docs/architecture.md and this progress record. Background engine/reference results remain separately observed.

## 2026-12-01 - Individual workpaper development

- Saved ordinary 2025 Schedule SE, Form 8959, excess Social Security withholding workpapers and application CLI/coverage integration; 64 tests pass (includes existing regressions).
- Saved reviewed Form 1040 page-two payment, tax, overpayment, estimated penalty and refund allocation workpaper; 33 additional tests pass.
- Saved standard deduction and Schedule 1-A tips, overtime, car interest and senior deduction candidates; 51 additional tests pass.
- The combined candidate CLI dispatcher regression passed 161 tests (148 previous plus 13 dispatcher tests). Verify the dispatcher and updated CLI file readback before using its new route.
- Verified source writeback and test counts are component evidence, not full return support, real-client admission, e-file authorization, GUI validation, or a Git commit. Scope is ordinary reviewed 2025 domestic individual cases only.
- Separately verified offline development bundle Taxora_Development_Cycles7_8_20261201.zip, SHA-256 b6c092e61cd5dfac6abc99c942f6fe3d79265dbb34142dc0e4d4b710bc4b1c58: 743 passing tests. Corporate, Form 2210, Form 8960, Form 4952 and their reviewed composition remain separate from this worktree until integrated. Do not overwrite the active main project.

## 2026-12-01 - Schedule A and optional sales-tax worksheets

- Implemented and verified reviewed 2025 Schedule A: medical, SALT, mortgage interest and points, ordinary cash charity, same-category prior carryovers and itemization election binding. 57 new tests.
- Added 2025 optional sales-tax tables for TX/MS/LA and local A/B/C (684 cells), reviewed annual locality rates and major purchases, bound Schedule A amounts. 36 new tests.
- Expanded individual-workpaper dispatcher to eight targets, added 12 CLI/coverage/guard tests; 266 passing individual and CLI regression tests.
- Saved and verified synthetic full-flow request and result in examples. No full return or e-file authorization. Coverage: ten partial targets; no complete returns.
- All ten recovered overnight patches applied to integration_candidates (30 files); they are not production-admitted. Separate verification is required.

## 2026-12-04 - Bonus depreciation 2025 and Aera full suite

- Aera full suite (claude-prod-fixes): 13949 passed, 488 skipped, 0 failed.
- Taxora bonus depreciation 2025: 100% after Jan 19 2025, 40%/60% transitional and pre-Jan 20 2025. Quoted from Form 4562 (2025) What's New. 11 tests pass. Line 14 election-out text not verified; checklist 9.4 PARTIAL.

## 2026-12-04 - Form 8949 box totals and Schedule D reconciliation (4.3 partial)

- New taxora/form8949.py: box A-L totals, column (g) code required when adjusted, routing to Schedule D lines 1b, 2, 3, 8b, 9, 10, lines 7/15/16.
- Box and line mapping read from printed 2025 Form 8949 (f8949.pdf, sha256 274513891e4e281d11e14286f14b9df724c24b6030fca0f0681da64fb2e7f525) and Schedule D (f1040sd.pdf, sha256 90564c8b7e49280363612639b804d113ebedb516c2e87c70649f29c844da1d2e), extracted with pdftotext.
- tests/test_form8949.py: 10 tests, all OK. Ties output to capital_amounts.
- Not done: printed Form 8949 layout, Schedule D lines 6/14 computation, Form 4797 inputs.

## 2026-12-04 - Code-only checklist batch

- 10.2 DONE: 2025 Schedule D Capital Loss Carryover Worksheet lines 6 and 14 (taxora/capital_loss_carryover.py, tests/test_capital_loss_carryover.py, 5 tests). Transcribed from https://www.irs.gov/pub/irs-pdf/i1040sd.pdf (sha256 650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002). Other years not built.
- 1.4 DONE: root ARCHITECTURE.md records the single-engine decision (taxora/engine.py, taxora/money.py).
- 1.5 DONE: cycle, unknown-dependency and missing-input checks verified by tests/test_engine.py (19 tests OK).
- 2.2 PARTIAL: diagnostics now carry form, line and fix for balance checks, HOA qualification, HOA payments and HOA income classification (taxora/diagnostics.py DiagnosticError; tests/test_hoa_diagnostics.py, 6 tests; all 64 HOA tests OK). Remaining individual_*, corporate and other modules still raise plain errors.
- 4.3 PARTIAL (unchanged): Form 8949 totals and Schedule D reconciliation, taxora/form8949.py, 10 tests.

## 2026-12-04 - Code-only batch 2

- 12.3 DONE tax-only adjustments: taxora/tax_adjustments.py (tests/test_tax_only_adjustments.py, 4).
- 12.2 DONE trial balance mapping: taxora/tb_mapping.py (tests/test_tb_mapping.py, 3).
- 11.4 DONE state registry: taxora/state_registry.py, 51 jurisdictions unsupported (tests/test_state_registry.py, 4).
- 13.4 DONE audit history: taxora/audit_history.py hash chain (tests/test_audit_history.py, 4). Not yet persisted.
- 4.6 DONE Pub 915 Worksheet 1: taxora/social_security_taxable.py (tests/test_social_security_taxable.py, 6). Source p915--2025.pdf sha256 44c4053d...; Worksheets 2-4 not built.
- 4.4 PARTIAL: Form 8960 lines 12-17 in taxora/niit_8960.py (tests/test_niit_8960.py, 7). Schedules 2/3 and 5329 TODO.

## 2026-12-04 - 4.2 schedule verification (2025 printed forms)

- f1040s1--2025.pdf sha256 8dafec719f6a4716c259a2bdaca546d9bb9e262d1eabef885fe116a7327458fa
- f1040sa--2025.pdf sha256 c14acf3478f4c33f27ac6e8ecd9f94b6fb25b16745b341728bd27847d2ef56bb
- f1040sse--2025.pdf sha256 05bc2b3e1dfca65d8c6fc6d652af4fa3736e953c6575d6e9f82590484677d347
- Checked against code: Schedule 1 8a/8p/15; Schedule SE 176,100 base, 92.35%, 12.4%, 2.9%, $400, skip rule; Schedule A 40k/500k SALT rules, lines 1-14 labels. 30% SALT phase-out rate not in form text (unverified). Schedules B, C, E not built.

## 2026-12-04 - Schedules B, C and E Part I built

- 2025 sources: f1040sb--2025.pdf sha256 dd1ec371...; f1040sc--2025.pdf sha256 ddf401db...; f1040se--2025.pdf sha256 c5e2c8fa...
- taxora/schedule_b.py (7 tests), taxora/schedule_c.py (8 tests), taxora/schedule_e.py Part I (7 tests). All pass.

## 2026-12-04 - Schedule E Part II and line 41; Schedule C Part IV and 8829 requirements

- taxora/schedule_e.py: royalties (line 4) and 23b, Part II partnerships/S corps (lines 29-32), line 41 total; Part III refused (11 tests OK).
- taxora/schedule_c.py: refuses line 9 without Part IV info and line 30 without Form 8829 (12 tests OK).
- Still open: Schedule E Part III, Part IV (Form 4835), Form 8582 computation.

## 2026-12-04 - Schedule E Part III/IV, Form 4835, Form 8582 core

- f4835--2025.pdf sha256 8ecc6172e79daf0224b596a4a3f7cc03f481203a71a764544ecd178a939b7b5c
- f8582--2025.pdf sha256 d929884fe07b58aca9561aefbfe9fe2196d9e8526b4726e49460589501080537
- taxora/farm_rental_4835.py (4 tests), taxora/form8582.py Parts I-III (7 tests), Schedule E Part III and line 40 added (13 tests). All pass.

## 2026-12-04 - Form 8582 Parts IV-VIII, Form 4835 full lines, Schedule A 30% verified

- f8582--2025.pdf sha256 d929884f...; i8582--2025.pdf sha256 76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71; f4835--2025.pdf sha256 8ecc6172...
- i1040sca--2025.pdf sha256 b0999b12d9dc4b13868501a9c1879011c00d2fc035f13a1391251d355a6242c8: SALT worksheet line 7 = 30% confirmed.
- taxora/form8582_allocation.py: 6 tests OK. taxora/farm_rental_4835.py: lines 19a/19b, 21-30g admitted; 24 refused.
- Note: the i8582.pdf at irs.gov/pub/irs-pdf is the 2026 instructions; used the 2025 archive for allocation rules.

## 2026-12-04 - Open gaps closed where sources allow

- Schedule A SALT worksheet now uses AGI (1040 line 11b) per 2025 instructions; tests/test_schedule_a_salt_agi.py (2 tests).
- Schedule C Part III COGS computed (lines 35 to 42); tests added (14 total).
- Form 4835 line 24 (seeds and plants) admitted; printed line verified.
- Form 8582 prior-year CRD worksheet (2025 instructions); 3 tests. Part IX and CRD allocation refused, not built.

## 2026-12-04 - Step 1 started: 4.5 AMT (partial)

- f6251--2025.pdf sha256 6995bfd29c6fe1b80fdc396c9c4796c7cef58a966070db0346721eae815fea3f
- taxora/amt_6251.py, 8 tests OK. Capital-gain worksheet and phase-out refused.
- Not yet started: 4.7 QBI, 9.5 Form 4797, 9.6 Part V, 10.3 NOL, 10.4 Form 8990, 10.5 Form 3800; UI items 2.3, 3.9, 4.10, 14.1-14.5, 15.1-15.3 not started.

## 2026-12-04 - Step 1 batch: 10.4, 10.5, 4.7 status

- f8990--2025.pdf sha256 60eb4a97...; i8990--2025.pdf sha256 001d2a9c...; taxora/business_interest_8990.py (7 tests).
- f3800--2025.pdf sha256 cdfb169a...; taxora/form3800.py Section A (5 tests).
- 4.7: 8995-A not built; simplified already present.
- Not started in this pass: 9.5 Form 4797 (f4797--2025.pdf sha256 e8ab787f...), 9.6 Part V listed property, 10.3 NOL carryforward.

## Batch: Form 4797 Parts I-II (9.5 partial)
- Source: irs-prior/f4797--2025.pdf sha256 e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54, pdftotext.
- taxora/form4797.py + tests/test_form4797.py: 9 tests pass.

## Batch: Form 4562 Part V (9.6 partial)
- Source: irs-prior/f4562--2025.pdf sha256 c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a.
- taxora/form4562_listed_property.py + tests/test_form4562_part_v.py: 7 tests pass.

## Batch: Form 8990 lines 7-22 (10.4 partial)
- Source: irs-prior/f8990--2025.pdf sha256 60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5.
- Lines 7-15 added, 17-20 reductions, 16/21/22 computed; 11 tests pass.

## Batch: Form 3800 Sections B-D (10.5 partial)
- Source: irs-prior/f3800--2025.pdf sha256 cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555.
- form3800_bcd lines 18-38; 4 new tests; module 9 tests pass.

## Batch: Form 8995-A Parts II-IV (4.7 partial)
- Source: irs-prior/f8995a--2025.pdf sha256 3362db81b8ef60cfaa93354858c6c92bac16e63984be0805c6479d272a6ec9aa.
- taxora/form8995a.py + tests/test_form8995a.py: 11 tests pass.

## Batch: Form 6251 exemption phase-out (4.5 partial)
- Source: i6251--2025.pdf sha256 b130e87362006177794ac29affd2637652cc4c8c03e54227891e2d1b9c976753 Exemption Worksheet (line 5).
- amt_6251 phase-out worksheet; 10 tests pass.

## Batch: Form 4562 election-out statement (9.4 partial)
- Source: irs-prior/i4562--2025.pdf sha256 5c1c95b78d557130f2afa0bd192bef352ef65e42ae6210fbc457f1c7ff086020, "Election out" text.
- election_out_statement; 14 tests pass.

## Batch: Form 1120 NOL 80% limit and Schedule J income tax (7.2 partial)
- Sources: f1120--2025.pdf sha256 016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e; i1120--2025.pdf sha256 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358 (line 1a 21% text; NOL 80% text).
- 15 tests pass.

## Batch: Form 1120 line 19 charitable limit (7.1 partial)
- Source: i1120--2025.pdf sha256 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358 (Line 19 text).
- taxora/corporate_charitable.py, 5 tests pass.

## Batch: Corporate NOL roll-forward (7.1 partial)
- Source: i1120--2025.pdf sha256 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358 (line 29a 80% text).
- taxora/corporate_nol_roll.py, 5 tests pass. Carryover period not in pinned text; expiry not modeled.

## 2026-12-11 - Form 8990 Schedule A partnership row integrity (partial)

- Source: `references/federal/irs/2025/f8990--2025.pdf`, Schedule A columns (c)-(i), Rev. 12-2025; pinned SHA-256 `60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5`.
- `taxora/business_interest_8990_schedules.py`: preserve optional partnership name/EIN on each Schedule A row, require both when either is supplied, reject duplicate identities, and compute remaining excess interest per partnership before column (i) aggregation.
- Tests cover per-partnership isolation, identity validation, and duplicate rows. Schedule A/B and Form 8990 remain partial; no checklist gate is marked complete.

## 2026-12-11 - Form 1065 Schedule M-1 printed detail (partial)

- Source: `references/federal/irs/2025/f1065--2025.pdf`, Schedule M-1; SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`.
- `taxora/form1065_schedules.py` now preserves printed line 4a depreciation, 4b travel and entertainment, and 7a depreciation detail while retaining legacy aggregate input compatibility. Partial detail and aggregate-plus-detail double entry are refused.
- Hand-computed test verifies 5=124, 8=24, 9=100 from the explicit rows; all 86 Form 1065-related tests and source pins pass. Checklist 5.3 remains partial pending its other full gate requirements.

## 2026-12-11 - Form 1065 Schedule K-1 Item L capital roll-forward (partial)

- Sources: `references/federal/irs/2025/f1065sk1--2025.pdf` Item L captions, SHA-256 `66098d4d48537ce2dac1f093d6351567957896e5843d8c524823b380068f6547`; and `i1065--2025.pdf` tax-basis capital account instructions.
- Added `k1_item_l_capital` and a strict Item L print-builder path that preserves the six printed capital fields, computes ending capital, allows the negative ending balance described by the instructions, and refuses a conflicting reported ending balance.
- Hand-computed cases cover increases/decreases, negative ending capital, and print refusal on mismatch. 90 Form 1065-focused tests including source pins pass. Checklist 5.3 remains partial.

## 2026-12-11 - Form 1065 K-1 Item L preview and CLI integration (partial)

- `taxora/form1065_chain_print.py` now carries reviewed Item L capital analysis into the K-1 text preview; `taxora/__main__.py` accepts `item_l` only for K-1 print mode.
- CLI test supplies a hand-computed capital roll-forward ending at 1,350.00; mismatch is refused. 93 focused Form 1065 tests pass.

## 2026-12-11 - Form 1065 Schedule K supported totals and page-one ties (partial)

- Sources: `references/federal/irs/2025/f1065--2025.pdf` Schedule K lines 1 and 4a-4c, SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`; `i1065--2025.pdf` guaranteed-payment capitalization/reporting instructions, SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`.
- `schedule_k_1065` validates Form 1065 line 23 / Schedule K line 1, computes K line 4c from 4a+4b, requires reviewed line 10 and outside-line-10 guaranteed-payment amounts to reconcile to Schedule K, and ties each K-1 payment type to Schedule K. It accepts only supported printed plain-amount line keys.
- Tests include hand-calculated totals, capitalized/outside-line-10 payments, Schedule K/K-1 typed ties and mismatches/unbuilt-line refusals. Focused schedule/source tests: 59 passed, 114 subtests passed. Complete allocations, coded and statement lines remain open.

## 2026-12-11 - Form 1125-A to Form 1065 line 2 reconciliation (partial)

- Source: official Form 1125-A, November 2024 revision applicable to 2025, URL `https://www.irs.gov/pub/irs-pdf/f1125a.pdf`, SHA-256 `447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2`.
- Restored the Form 1125-A lines 1-8 arithmetic module and strict input validation; Form 1065 nonzero line 2 now requires a workpaper and reconciles exactly to Form 1125-A line 8.
- Source registry and byte-pin test updated. Inventory valuation and section 263A classifications remain reviewed inputs. Focused tests: 79 passed, 1 skipped (reference PDF absent from this lane checkout), 46 subtests passed.

## 2026-12-11 - Form 1065 line 6 Form 4797 reconciliation (partial)

- Source: `references/federal/irs/2025/f4797--2025.pdf`, SHA-256 `e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54` (registered verified source).
- Nonzero Form 1065 line 6 now requires reviewed Form 4797 inputs; Part II line 17 is recomputed and must match exactly. Tests cover positive, negative and mismatched results.
- Focused Form 4797/1065 and source-registry suite: 101 passed, 1 skipped because the pinned PDF is absent from this checkout, 46 subtests passed. Checklist 5.2 remains partial.



## 2026-12-11 - Verified Form 1120-S sources and four-column Schedule M-2 (partial)

- Registered and byte-pinned the 2025 Form 1120-S (`f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`), its instructions (`i1120s--2025.pdf`, `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`), printed Schedule K-1 (`f1120ssk--2025.pdf`, `104ac7b1137cb78c9051d4e3424630dca233887f17928b311fef6fd578baacd0`), and K-1 instructions (`i1120ssk--2025.pdf`, `fb6194da1d1f9e898385f4a5b3df1355f04c478f9422d969b182d4dc04f2a355`).
- Added a four-column Schedule M-2 workpaper (AAA, PTEP, accumulated E&P, OAA) that computes printed line 6/8 arithmetic from explicitly reviewed account-specific line 1-5 and 7 inputs. AAA can separately apply distributions before a supplied net negative adjustment, as the 2025 instructions direct.
- IRS worked worksheet is tested (AAA -6,000; OAA ending 0). Schedules/chain/print/source suite: 94 passed, 1 skipped due to lane-local PDF path, 59 source-registry subtests passed.
- Still partial: source-account classification, elections, PTEP/E&P allocation and shareholder tax effects are caller-reviewed/not inferred; checklist 6.3 remains open.

## 2026-12-11 - Form 1120-S Schedule K line 3c detail (partial)

- Source: pinned 2025 Form 1120-S, Schedule K lines 3a-3c (`f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`).
- Schedule K no longer accepts an opaque line 3c amount: it requires gross other rents (3a) and expenses (3b), computes 3c = 3a - 3b, and uses that result in line 18. Tests hand-calculate 3c = 400 and line 18 = 98,350; direct 3c input is refused.
- 1120-S/source test batch: 95 passed, 1 skipped (reference PDF unavailable at the lane-local pin path), 59 registry subtests passed.

## 2026-12-11 - Form 1120-S Schedule K/M-1/K-1 reconciliation gate (partial)

- Source: 2025 Form 1120-S (`f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`).
- Added a combined review gate that calculates Schedule K line 3c/18, Schedule M-1 lines 1-8/result, and requires M-1 result = Schedule K line 18 and total shareholder K-1 box 1 = page 1 line 22. Mismatch diagnostics identify each broken tie independently.
- Fixed Decimal acceptance in the existing M-1-to-K18 tie helper. S-corp/source batch: 97 passed, 1 skipped due to lane-local PDF reference path, 59 registry subtests passed.

## 2026-12-11 - Form 1120-S Schedule L printed row totals (partial)

- Source: printed 2025 Form 1120-S Schedule L lines 1-27, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`.
- Added a beginning/end Schedule L workpaper requiring every printed asset and liability/equity row, computing lines 15 and 27, and preserving contra accounts as negative values (allowance, accumulated depreciation/depletion/amortization, treasury stock).
- Hand-checked both periods with contra balances; unbalanced beginning-period totals are surfaced, and balanced ending-period totals reconcile to 2,350. S-corp/source batch: 99 passed, 1 skipped (lane-local PDF pin path), 59 registry subtests passed.

## 2026-12-11 - Schedule K (Form 1120-S) line-by-line preview and CLI (partial)

- Source: 2025 printed Form 1120-S Schedule K lines 1-18, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`.
- Added a strict Schedule K text preview that prints supported amount rows, computes lines 3c and 18, and marks unsupported/unprovided printed lines MISSING. Exposed via `--form1120s-print` JSON mode for a 2025 draft preview.
- CLI hand case computes line 3c = 15 and line 18 = 115. S-corp/source batch: 102 passed, 1 skipped (lane-local PDF source path), 59 source-registry subtests passed.

## 2026-12-11 - Form 1120-S Schedule M-1 and M-2 text previews (partial)

- Source: 2025 Form 1120-S page 5, Schedule M-1 lines 1-8 and Schedule M-2 lines 1-8/four account columns; SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`.
- M-1 now accepts separate printed line 3a/3b details, computes lines 4, 7 and 8, and renders the printed rows; print mode refuses aggregate-only line 3 inputs.
- M-2 prints computed lines 1-8 for all four account columns from explicit reviewed inputs. CLI `--form1120s-print` supports `schedule-k`, `schedule-m1`, and `schedule-m2` modes.
- S-corp/source batch: 107 passed, 1 skipped due to lane-local PDF path, 59 source-registry subtests passed.

## 2026-12-11 - Business backend continuation (partial)

- Added `render_allocated_k1` and `--form1120s-print` mode `allocated-k1`. It connects the existing exact-cent S-corporation allocation result to the printed 2025 Schedule K-1 captions, preserves shareholder allocation diagnostics, and labels the preview not for filing. Source captions are from pinned 2025 `f1120ssk--2025.pdf` and `i1120ssk--2025.pdf`; hashes were independently matched to `D:\AI Projects\Taxora\references\federal\irs\2025`. Schedule K-1 boxes and shareholder limits outside supported allocation rows remain incomplete.
- Fixed Form 8990 annual roll-forward input validation and tested prior-year line 31 into the next-year line 2 across three years. Sources `f8990--2025.pdf` and `i8990--2025.pdf` hashes were checked against the 2025 reference directory. Partnership-specific Form 8990 schedules still do not form a complete carryforward calculation.
- Tightened the Form 3800 aggregate draft carryforward helper to reject missing/unknown fields and keep its unmodeled credit-specific expiration/ordering limits explicit. The 2025 Form 3800 PDF hash was checked against the 2025 reference directory.
- Registered the 2025 Schedule D (Form 1120-S), SHA-256 `8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078`, and connected its Part III line 23 calculation to Form 1120-S page 1 line 23b and settlement. The extracted Schedule D text confirms line 18's smallest-of-three rule, line 20 deduction, line 21's 21% rate, and line 23's credit subtraction. Lines 16, 17, Schedule B line 8, line 19, and line 22 remain explicit required inputs. Form 1120-S line 23a is still refused when nonzero.
- Focused recent changes: 76 passed, 1 skipped because the business lane source-pin helper resolves a different checkout path, 63 subtests passed. `git diff --check` clean before the backend changes were committed. Checklist gates remain partial; this entry does not mark any checklist item done.
- Pinned the 2025 Form 7203 (`f7203--2025.pdf`, SHA-256 `e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d`) in the source registry and made the shareholder-basis workpaper require that verified source. Result evidence includes the hash and states that IRS instructions currently available are the December 2022 revision; no 2025-instructions coverage is claimed. Basis/source tests: 36 passed, 1 lane-path skip, 82 subtests passed. Form 7203 remains partial.
- Implemented the 2025 Instructions for Form 1120-S Excess Net Passive Income Tax Worksheet lines 1-11 (`i1120s--2025.pdf`, SHA-256 `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`). The helper requires explicit year-end accumulated E&P and the separate taxable-income amount defined under Reg. 1.1374-1A(d)(1), calculates the 25% gross-receipts threshold and the 21% tax, and routes the result into page 1 lines 23a/23c alongside Schedule D tax. LIFO recapture and other additional line 23c taxes remain refused when nonzero. Synthetic hand case: worksheet line 3 $250,000, line 8 $135,000, taxable-income cap $120,000, line 23a $25,200. Full 1120-S family/source-registry suite: 125 passed, 1 skipped because of the source-pin helper's checkout path, 70 subtests passed; Form 1120-S and instructions hashes both matched the 2025 reference directory. This does not complete checklist 6.2 because taxable-income support and other taxes remain incomplete.
- Added a recomputing Form 1120-S page-1 draft printer and `--form1120s-print` mode `page1`. It maps the 2025 chain outputs and required inputs to the verified printed captions, includes the computed 23a/23b/23c taxes and settlement, and keeps the draft banner. Synthetic CLI test verifies all page-1 rows are present without `MISSING`. Full 1120-S family/source-registry suite: 128 passed, 1 skipped due to checkout path, 70 subtests passed. Still partial: Form 1120-S lines 23a LIFO and other line 23c taxes refuse nonzero values, and the passive worksheet line-9 taxable income is a caller-provided input; no page-1 filing gate is claimed.
- Added the exact pinned `i1120s--2025.pdf` SHA-256 to the excess-net-passive worksheet result and asserted the citation in tests. Regression remains 128 passed, 1 skipped, 70 subtests.
- Hardened the Form 1120-S tax-chain input boundary: unexpected or misspelled amount keys now fail instead of being silently ignored. Full 1120-S/source regression: 129 passed, 1 lane-path skip, 70 subtests.
- Made the 2025 excess-net-passive worksheet payload mandatory for every Form 1120-S chain calculation; absent worksheet evidence can no longer silently set line 23a to zero. Regression: 130 passed, 1 lane-path skip, 70 subtests.

## 2026-12-11 - Form 8990 source enforcement and input integrity

- Form 8990 Part II/III and Schedules A/B now require the verified 2025 Form and instructions pins. Schedule A rejects unknown row fields; Schedule B requires exactly its printed columns. Negative amounts on Form 8990 Part II/III are rejected instead of silently floored or propagated.
- Sources: 2025 Form 8990 SHA-256 `60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5`; 2025 Instructions for Form 8990 SHA-256 `001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3`.
- Verification: `python -m pytest tests/test_business_interest_8990_part2.py tests/test_business_interest_8990_schedules.py tests/test_business_interest_8990.py tests/test_source_registry.py -q` — 34 passed, 96 subtests. Form 8990 remains partial; partnership negative-expense/basis adjustment and entity-specific carryforward rules remain outside this work.
- Full-suite verification after this work: `python -m pytest -q` — 2,371 passed, 1 failed, 3 skipped, 1,576 subtests passed. The sole failure is the pre-existing P: drive return-database restriction when the authorized D: checkout runs `tests/test_return_evidence.py`; no Form 8990 failures.

## 2026-12-11 - Mississippi Form 83-122 corporate taxable income schedule

- Added `taxora/state_ms_income_schedule.py` for printed 2025 Form 83-122 lines 1-30. It computes federal/state additions and deductions, adjusted federal income, multistate nonbusiness subtraction and reviewed apportionment ratio, Mississippi-source allocations, NOL limitation, exemption and net taxable income. The all-Mississippi path follows the form's direct line 16-to-20 route; missing, unknown and conflicting inputs are refused. All amount lines round to whole dollars as instructed.
- Sources: Form 83-122 (2025), `references/state-local/US-MS/2025/83122258.pdf`, SHA-256 `aed8d98264c0acea35b6753e28af541350690f16b388cbc398da50346319e374`; 2025 Instructions for Form 83-100, pages 17-18, `references/state-local/US-MS/2025/2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf`, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_income_schedule.py tests/test_state_ms_corporate.py tests/test_source_registry.py -q` — 32 passed, 96 source-registry subtests. Form 83-125 factor computation, supporting schedules 83-150/155/124, credits and Form 83-105 remain open; checklist 11.2 remains PARTIAL.
- Full-suite verification after this work: `python -m pytest -q` — 2,378 passed, 3 skipped, 1,576 subtests passed, 2 failures. The failures are the local Tcl/Tk installation missing `auto.tcl` and the return-evidence P: drive policy in the D: checkout; none is in the Mississippi tests.

## 2026-12-11 - Mississippi Form 83-105 corporate tax and settlement

- Added `taxora/state_ms_corporate_return.py` to compute Form 83-105 lines 1-22: franchise tax and credit, corporate income tax and credit, total tax, prior/estimated/PTE payments, underpayment and late-charge inputs, balance due, overpayment and its carryforward/refund split. Inputs from Forms 83-110, 83-401 and 83-305 remain caller-reviewed; strict required/nonnegative checks and whole-dollar rounding are applied.
- Corrected the Mississippi franchise minimum: the 2025 instructions say $25 minimum and the printed Form 83-105 labels line 2 “minimum tax $25”. The minimum now applies when taxable capital is at or below $100,000 as well; the former zero-tax behavior was inconsistent with these authorities.
- Sources: 2025 Form 83-105, `references/state-local/US-MS/2025/83105258.pdf`, SHA-256 `67930e5e06c9f4d82fbbf0be76b29d237cc0dcef9557120b9105f83067ba94bc`; 2025 Instructions for Form 83-100 pages 16-17, same source SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_corporate_return.py tests/test_state_ms_income_schedule.py tests/test_state_ms_corporate.py -q` — 28 passed. Checklist 11.2 remains PARTIAL pending Forms 83-110/125/150/155/124/401/305, individual return and print output.
- Focused source-integrity verification: `python -m pytest tests/test_state_ms_corporate_return.py tests/test_state_ms_income_schedule.py tests/test_state_ms_corporate.py tests/test_source_registry.py -q` — 41 passed, 96 subtests. Full suite: `python -m pytest -q` — 2,386 passed, 1 skipped, 1,576 subtests, 2 environment failures (Tk resource installation and P: drive database policy from the D: checkout); no Mississippi calculation failures.
- Corrected the business source-pin test to resolve local reference libraries first and the specified canonical D: Taxora reference folder otherwise. Restored the missing IRS Form 1125-A official PDF to that reference library; its SHA-256 matched the existing pin `447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2`. Business source-pin and source-registry tests now run without skips: 14 passed, 66 subtests.

## 2026-12-11 - Mississippi Form 83-110 taxable capital

- Added the 2025 Form 83-110 workpaper and connected it to Form 83-105 line 1. It computes capital base lines 1-8, the printed property/receipts ratio and apportioned capital, county assessed-property totals/floor, initial-return-aware short-year proration, exemption subtraction and round-up to the next $1,000.
- Sources: 2025 Form 83-110, `references/state-local/US-MS/2025/83110258.pdf`, SHA-256 `89e53e2a57d5c459d1069c413d2550dd8e7c70732aa158413516e4219b528664`; 2025 Instructions for Form 83-100, franchise tax and multistate capital provisions, page 7, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_franchise_capital.py tests/test_state_ms_corporate_return.py tests/test_state_ms_income_schedule.py tests/test_state_ms_corporate.py -q` — 36 passed. Balance-sheet account sourcing, holding-company exclusion formula, capital-exemption eligibility/computation and supporting statements remain open.
- Full-suite verification after Form 83-110 integration: `python -m pytest -q` — 2,396 passed, 1 failed, 1,576 subtests. The failure is the return-evidence P: drive policy test in this authorized D: checkout; no Mississippi tests failed.

## 2026-12-11 - Mississippi Form 83-125 apportionment

- Added 2025 property/payroll/sales factor calculations with four-decimal percentage rounding and Form 83-125 Part II formulas for retail/wholesale sales-only, retail-focused manufacturers, financial institutions/pipelines/wholesale-focused manufacturers, and the documented 2:2:1 property/payroll/sales pharmaceutical-supplier method. Other special-industry formulas require a reviewed line 7 schedule and ratio.
- Connected Form 83-125 line 19 into Form 83-122; multistate Form 83-122 no longer accepts an opaque standalone ratio. Explicit zero/nonapplicable amounts, unknown methods, bad denominators and unsupported factor relationships fail closed.
- Sources: 2025 Form 83-125, `references/state-local/US-MS/2025/83125258.pdf`, SHA-256 `e6fb754041dddd056cda1f35fe0704d4df6ce55fefff91b73390a693bc465626`; Instructions for Form 83-100, page 17 pharmaceutical supplier formula, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_apportionment.py tests/test_state_ms_income_schedule.py tests/test_state_ms_franchise_capital.py tests/test_state_ms_corporate_return.py tests/test_state_ms_corporate.py -q` — 43 passed. Checklist 11.2 remains PARTIAL; supporting book/source data, special-industry formulas, remaining Mississippi schedules/credits and filing output are open.
- Full-suite verification after Form 83-125 integration: `python -m pytest -q` — 2,403 passed, 1 failed, 1,576 subtests. The failure remains the return-evidence P: drive policy test in this authorized D: checkout; no Mississippi failures.

## 2026-12-11 - Mississippi Form 83-150 nonbusiness schedule

- Added the 2025 Form 83-150 lines 1a-1i and line 2 arithmetic. Each line supplies signed everywhere/Mississippi income or loss and nonnegative directly related expenses; columns E/F net and total separately. Form 83-122 now consumes those computed line 2 amounts on lines 17 and 21 and exposes the source-backed schedule in its result. Multistate 83-122 requires both 83-125 and 83-150 workpapers.
- Sources: Form 83-150 (2025), `references/state-local/US-MS/2025/83150258.pdf`, SHA-256 `36a3c2ff344dc19e2a8c7e2376f5b2f94f2a50c1ad56da6025173af003503657`; 2025 Instructions for Form 83-100, page 19, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_nonbusiness.py tests/test_state_ms_income_schedule.py tests/test_state_ms_apportionment.py -q` — 19 passed. The nonbusiness item remains PARTIAL until classification, sourcing evidence and attachments are built.
- Full-suite verification after Form 83-150 integration: `python -m pytest -q` — 2,404 passed, 3 skipped, 1,576 subtests, 1 failure. The failure is the return-evidence P: drive restriction under the D: checkout; no Mississippi tests failed.
# 2026-12-11 - Mississippi Form 83-155 loss carryforward worksheet

- Added `taxora/state_ms_loss_schedule.py` for 2025 Form 83-155 prior-vintage arithmetic. It validates explicit reviewed remaining balances, applies oldest eligible vintage first, limits NOL use to Form 83-122 income before NOL, limits capital loss to available Mississippi capital gains, reports remaining and expired balances, and rejects current-year losses in vintage rows.
- Connected calculated Form 83-155 deductions and source-backed supporting schedule output to Form 83-122 lines 25 and 28. Direct handwritten loss deduction fields were removed.
- Carryback-year computations, amended-return processing and combined-group loss allocation remain open; the 83-155 interface requires those determinations be reflected in the reviewed balances provided to the worksheet.
- Sources: Mississippi Form 83-155 (2025), `references/state-local/US-MS/2025/83155258.pdf`, SHA-256 `fc0ff6b05e101e0560ef8fe524bef8efbb1314d580fe5033374a656b801ee515`; 2025 Instructions for Form 83-100, pages 9 and 19, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Focused tests: `python -m pytest tests/test_state_ms_loss_schedule.py tests/test_state_ms_income_schedule.py -q` → 12 passed.
# 2026-12-11 - Schedule F source workpaper for Form 1065 line 5

- Added `taxora/schedule_f.py` with 2025 cash-method gross income (lines 1c and 9), accrual-method income/inventory arithmetic (lines 44, 47, 49 and 50), expenses (lines 10-32f), and net farm profit/loss (lines 33-34). Explicit taxable amounts are reconciled to their gross receipt lines; negative line 32f is supported for capitalized preproductive expenses.
- Form 1065 line 5 now requires an explicit Schedule F accounting method and workpaper whenever the line is nonzero, and reconciles to Schedule F line 34. Partner-level at-risk, passive, and excess-business-loss limitations remain separate and open.
- Registered and pinned official 2025 Schedule F (Form 1040), SHA-256 `c6f7f19e1a4f5729515b2ac4604a06e0c2215043fdf94ad0f914f76396d7ec09`, and instructions, SHA-256 `857bfefc9895a944b2f0094f229a59ab49e8a7395b9fad18ce85387a2e65ece2`, in the source registry. Source-pin tests hash the PDFs in the canonical external federal reference library.
- Verification: `python -m pytest tests/test_schedule_f.py tests/test_form1065_chain.py tests/test_source_registry.py -q` — 50 passed, 102 subtests. Hand calculations cover cash income/expenses and accrual inventory income/expense totals.
- Full-suite verification after Schedule F integration: `python -m pytest -q` — 2,422 passed, 1,582 subtests, 1 environment failure. The return-evidence test enforces P: while this checkout is on D:. No Schedule F, Form 1065, or source-registry tests failed.
# 2026-12-11 - Pin IRS Publication 946 for Form 4562 MACRS

- Added the official IRS Publication 946 (2025) PDF to the canonical reference library at `D:\AI Projects\Taxora\references\federal\irs\2025\p946--2025.pdf`, SHA-256 `07fadfb2a6ee34767d77b9a2d3a28413c4afa2d0bd2f0488fd6a4b1b9b5904c4`. Confirmed the document is for preparing 2025 returns and extracted Table A-1 (PDF page 71).
- Registered the publication as a verified 2025 source. MACRS rate lookup now requires the pinned entry. Tests assert the published table values and exact source-file hash; 2025 Form 4562 Part III workpaper uses the verified GDS half-year tables.
- Corrected the stale source-status note in `taxora/form4562_depreciation.py`; checklist 9.2 now states the validated supported scope and explicit exclusions.
- Verification: `python -m pytest tests/test_macrs.py tests/test_form4562_depreciation.py tests/test_source_registry.py -q` — 39 passed, 190 subtests.
- Full-suite verification after source enforcement: `python -m pytest -q` — 2,421 passed, 1 skipped, 1,586 subtests, 1 environment failure. The return-evidence test still requires P: while running from D:; no depreciation or source-registry tests failed.
# 2026-12-11 - Form 1065 line 4 other pass-through statement

- Added `taxora/form1065_other_pass_through.py` to validate and sum line 4 ordinary income/loss from partnership, estate, trust, and foreign-source entries; produce the entity name/address/identifier statement; ensure each source period ends inside the return period; require loss-basis review; and refuse PTP, rental, or portfolio amounts on line 4.
- Form 1065 line 4 now requires and reconciles to this reviewed statement whenever nonzero. The source file and source registry cite and hash-check the official 2025 Form 1065 and instructions in the canonical federal IRS reference directory.
- Loss basis is a reviewed condition only; the outside-basis amount is not computed here. PTP/rental/portfolio routes remain open in the relevant Schedule K and Form 8825 workpapers; checklist 5.2 remains PARTIAL.
- Verification: `python -m pytest tests/test_form1065_other_pass_through.py tests/test_form1065_chain.py tests/test_form1065_chain_print.py tests/test_source_registry.py -q` — 56 passed, 111 subtests. Tests cover hand-summed ordinary income/loss, source year ends, line 4 exclusions and pinned source PDFs.
- Full-suite verification: `python -m pytest -q` — 2,430 passed, 2 failures, 1,591 subtests. Environment failures: local Tcl/Tk files are broken; the return-evidence test requires P: while this checkout is on D:. No Form 1065 line 4 or supporting calculation tests failed.
## 2026-12-11 - Form 1065 line 7 other-income statement (partial)

- Source: 2025 Instructions for Form 1065, line 7 (`references/federal/irs/2025/i1065--2025.pdf`, SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`); Form 1065 page 1 (`f1065--2025.pdf`, SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`).
- Added source-linked line 7 statement rows with type/amount, explicit trade/business and non-duplication reviews, strict inputs, exact sum, and mandatory reconciliation for nonzero line 7.
- Focused source/chain tests: 50 passed, 111 subtests. Full suite: 2,439 passed, 3 skipped, 1,594 subtests, 1 known P: drive policy failure in `test_return_evidence` under this D: checkout. Checklist 5.2 remains partial.
## 2026-12-11 - Form 1120-S line 4 Form 4797 reconciliation (partial)

- Source: 2025 Form 4797, SHA-256 `e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54`.
- Nonzero Form 1120-S line 4 now requires reviewed Form 4797 inputs and recomputes/reconciles line 17; naked line 4 values and mismatches are refused. Source registry requires the pinned 2025 Form 4797.
- Focused chain/Form 4797/source suite: 50 passed, 110 subtests. Full suite: 2,441 passed, 3 skipped, 1,594 subtests, 1 known P: drive policy failure in `test_return_evidence` from this D: checkout. Checklist 6.2 remains partial.
## 2026-12-11 - Form 1120-S line 5 other-income statement (partial)

- Sources: pinned 2025 Form 1120-S SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d` and Instructions SHA-256 `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`.
- Added source-linked line 5 statement rows and strict checks for reviewed business-income scope, type/amount detail, no duplication from lines 1-4, and exact reconciliation to the page 1 amount.
- Focused statement/chain/source suite: 48 passed, 110 subtests. Full suite: 2,451 passed, 1,594 subtests, 1 known P: drive policy failure in `test_return_evidence` on D:. Checklist 6.2 remains partial.
## 2026-12-11 - Form 1120-S line 20 other-deduction statement (partial)

- Sources: pinned 2025 Form 1120-S and Instructions (`f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`; `i1120s--2025.pdf`, SHA-256 `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`).
- Added line 20 itemized statement rows, reviewed allowable trade/business and not-reported-elsewhere checks, source references, signed arithmetic for negative section 481(a) adjustments, exact total and chain reconciliation.
- Focused statement/chain/source tests: 50 passed, 110 subtests. Full suite: 2,456 passed, 1,594 subtests, 3 environment failures: two Tk tests cannot load the installed Tcl/Tk files and the return-evidence test requires P: but this checkout is on D:. Checklist 6.2 remains partial.
## Batch: Form 8990 digest-bound carryforward review
- Added a reviewed multi-year workpaper path to `taxora/business_interest_8990_reviewed.py`, reusing the existing 2025 carryforward rules. Consecutive-year nonpartnership disallowance rolls to next-year line 2; partnership line 31 routes to same-year Part II line 32 and never carries to line 2.
- The review request is bound by the existing canonical digest and requires explicit reviewed Form 8990 lines 1, 3, 4 and 29 per consecutive year. It emits pinned IRS source hashes and remains non-fileable. The calculator does not infer future-year limits or historical applicability.
- Sources: `references/federal/irs/2025/f8990--2025.pdf` SHA-256 `60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5`; `i8990--122025.pdf` SHA-256 `001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3`.
- Focused suite: 45 Form 8990 tests passed. `git diff --check` clean.
- Checklist 10.4 remains PARTIAL: source-linked entity and line 29 data, historical applicability, exceptional schedule cases, ratio precision validation, and print/export remain open.
- Full branch suite `python -m pytest tests -q`: 2,317 passed, 1 skipped, 1,519 subtests passed; 2 environment failures remain (Tk test cannot load `icons.tcl`; evidence-storage test requires P: drive). Form 8990 focused suite: 45 passed.

## Batch: Form 3800 vintage-input validation
- Confirmed 2025 IRS Form 3800 and instructions hashes match the local primary-source PDFs: `f3800--2025.pdf` SHA-256 `cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555`; `i3800--2025.pdf` SHA-256 `97e4570dab8ffdfad85f43c1582f4167d05fce5a86033f60570d0a39a49a146e`.
- Hardened `carryforward_roll` to reject duplicate opening vintages for an origin year, opening vintages that originate in the first roll year or later, and sub-cent current/limit/opening balances; source-defined 20-year life and oldest-first roll remain unchanged.
- Focused verification: `python -m pytest tests/test_form3800_part3_carryforward.py tests/test_form3800.py -q`: 20 passed, 3 subtests passed; `git diff --check` clean.
- 10.5 remains PARTIAL for missing source-form credit calculations, cross-class ordering/composition, carryback computation, Part V/VI detail, and review/print workflow.

## Batch: Form 8990 Part II/III ratio precision
- IRS Form 8990 (`references/federal/irs/2025/f8990--2025.pdf`, SHA-256 `60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5`) labels lines 35 and 40 as decimal ratios and gives no 4-place ratio rounding instruction. Both computations now preserve the fixed arithmetic-context quotient through line 36/41 cents rounding.
- Hand trace: line 34/39 = $1; line 26 = $3; line 22 = $10,000. The ratio 1/3 times $10,000 rounds to $3,333.33; rounding the ratio to four places first would incorrectly yield $3,333.00.
- Focused suite: 49 tests passed. (Part II, Part III and reviewed multi-year Form 8990 tests.)
- Checklist 10.4 stays PARTIAL: entity/source integration, historical carryforward limitations, exceptional Schedule A cases, CFC/K-1 integration, and print/export remain open.

## Batch: Form 1120-S Schedule K-1 box 13 details
- Added optional box 13 credit detail rows to the Schedule K-1 draft renderer. The printed box 13 total is required when detail is supplied; details appear as a separate attached statement so amounts are not added twice to the printed total. Reserved and unknown codes and blank values are refused.
- Source: `references/federal/irs/2025/i1120ssk--2025.pdf`, SHA-256 `fb6194da1d1f9e898385f4a5b3df1355f04c478f9422d969b182d4dc04f2a355`; code captions and reserved ranges checked against the Box 13 List of Codes.
- Hand case: box 13 total $120.00; details C=$100, H=$20 appear in printed order; ZZ=$5 separate synthetic case. No aggregation or double counting performed by renderer.
- Focused verification: `python -m pytest tests/test_form1120s_box13_codes.py tests/test_form1120s_print.py -q`: 34 passed, 3 subtests passed.
- Checklist 6.4 remains PARTIAL for other K-1 boxes/statements, full K-1 packet, and schedule printing.

## Batch: Form 1065 calculated print reconciliation
- Reviewed pending commit `42224e1` against the current branch. Its manual-line renderer duplicates the exposed chain-to-print path and validates caller-supplied total lines. The active bridge recomputes totals from required source amounts and emits unsupported lines 24-32a as `MISSING`; this path is retained and tested via the CLI.
- Added an independent tie-out test on the bridge's actual PrintSet output for 2025 page 1 lines 1c = 1a - 1b; 3 = 1c - 2; 8 = lines 3-7; 16c = 16a - 16b; 22 = deductions 9-21; and 23 = 8 - 22.
- Source: `references/federal/irs/2025/f1065--2025.pdf`, SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`; rendered source hash agrees with the pinned 2025 form.
- Verification: Form 1065 bridge/chain/print suite 38 passed; CLI suite 4 passed with 9 subtests. Full suite pending this batch.
- Form 1065 remains partial: tax/payment chain, K-1 code boxes, full schedules, PDF output and full review path remain open.
- Corrected malformed Form 8990 instructions hash in checklist 10.4 after independently matching it against the pinned-source digest already recorded above.

## Batch: Form 1065 guaranteed-payment total reconciliation
- Schedule K-1 box 4c is now derived as boxes 4a plus 4b; a caller-provided 4c is checked against that derived total and requires both components. The reviewed partnership allocation retains reviewed Schedule K box 4c as a provenance and reconciliation control, checks it against 4a+4b, derives each partner's 4c from actual reviewed payment records, and reconciles those allocations and page 1 line 10.
- Sources: `references/federal/irs/2025/f1065sk1--2025.pdf`, SHA-256 `66098d4d48537ce2dac1f093d6351567957896e5843d8c524823b380068f6547`, printed Part III lines 4a-4c; 2025 Form 1065 page 1 line 10 verified in `f1065--2025.pdf` SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`.
- Hand case: partner A service payments $18,000 + capital payments $0 = box 4c $18,000; partner B service payments $0 + capital payments $2,000 = box 4c $2,000; total $20,000 ties to Schedule K boxes 4a+4b and page 1 line 10. Mismatches remain blockers.
- Focused verification: 141 partnership/K-1/linking tests passed, 60 subtests passed. Full suite: 2,334 passed, 1 skipped, 1 environment failure (evidence database path must be P: while this worktree is C:). Tk test behavior varied between runs because the local Tcl/Tk installation is incomplete.
- Checklist 5.1 remains PARTIAL: fixed-rights allocation and limited basis scope do not satisfy complete 1065 allocation/basis gate.

## Batch: Form 1120-S Schedule M-2 four-column arithmetic
- Implemented line 6 and line 8 arithmetic for columns (a)-(d), requiring explicit cent-exact inputs for lines 1-5 and 7 in each column. Line 4 loss, line 5 other reductions, and line 7 distributions are entered as nonnegative magnitudes and subtracted. No account classification is inferred.
- Sources: `references/federal/irs/2025/f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`; `i1120s--2025.pdf`, SHA-256 `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`. Printed form specifies lines 6 and 8; instructions explain account-specific columns. Synthetic trace follows the IRS worksheet: AAA line 2 $10,000 + line 3 $20,000 - line 5 $36,000 = line 6 ($6,000), distributions $0, line 8 ($6,000); column (d) line 3 $5,000 and distributions $5,000 yields ending $0.
- Focused verification: full Form 1120-S calculation/print/K-1 modules plus partnership workpapers: 114 passed, 37 subtests passed. Full suite: 2,336 passed, 1 skipped, 2 environment failures (incomplete local Tcl/Tk files; evidence database path requires P: while this worktree is C:).
- Checklist 6.3 remains PARTIAL for column-specific tax-account rules, Schedule K/K-1 print outputs and remaining schedule coverage.

## Batch: Louisiana individual refundable and nonrefundable credits
- Added reviewed 2025 Louisiana Schedule F EIC calculation and Schedule J child-care/school-readiness worksheet calculation. The CLI accepts only explicit 2025 modes, rejects unknown fields and returns non-fileable results with pinned source hashes.
- Sources: official LDR `references/state-local/US-LA/2025/IT540i-WEB-2025.pdf`, SHA-256 `79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643`; `IT540WEB-BC-2025-F.pdf`, SHA-256 `4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627`. Manually inspected schedule and worksheet text; EIC is 5% rounded to nearest dollar; nonrefundable child-care percentages are 30% through $35,000, then 10%, capped at $25 above $60,000; school readiness multiplies the available current child-care credit by star weights and rounds to dollars. Worksheet carryforward order and 2020-2024 vintage window are represented; underlying vintage qualification remains caller-reviewed.
- Hand traces: federal childcare credit $2,000 × 30% = $600; prior childcare credit $200 used first; with $1,000 tax available, child-care current $600 and prior $200 apply, then prior readiness $200 applies; $400 current readiness remains carried. EIC $3,121 × 5% = $156.05, rounded to $156. A second trace confirms available $100 childcare credit yields $200 readiness at 5-star weighting even when only $50 tax is available; all unused amounts carry.
- Focused verification: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py -q`: 34 passed, 10 subtests passed. Full suite: 2,348 passed, 1 skipped, 1 environment failure; `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay` requires a P: drive database but this isolated worktree is on C:.
- Checklist 11.3 is PARTIAL; full Louisiana Schedule C-J, adjustment worksheets, corporate return, full return composition, and full gate remain open.

### 2025 refundable child-care and school-readiness worksheet
- Implemented Louisiana refundable child-care worksheet Lines 3-11 and refundable school-readiness worksheet Lines 1-4 for federal AGI through $25,000. The workpaper applies the $3,000 one-dependent/$6,000 two-or-more expense cap, earned-income limitation, 35%-30% AGI bands, 50% factor, star weights, and whole-dollar readiness rounding.
- Required evidence includes one-five per-dependent amounts already limited under 2025 IRC §21/Form 2441, taxpayer/spouse earned income, reviewed dependent qualification, and R-10614 facility star counts. Form 2441 itself and qualification determination are upstream reviewed inputs. Louisiana CLI requests now require a source revision and matching review digest, return pinned sources, and remain non-fileable.
- Official LDR references and SHA-256 were rechecked from `D:\AI Projects\Taxora\references\state-local\US-LA\2025`: IT-540 `4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627`; instructions `79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643`.
- Hand cases cover one/two dependents, shared cap, lower spouse earned income, star weighting, nearest-dollar rounding, all AGI percentage bands and boundary/refusal conditions. Focused verification: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py tests/test_source_pins_business.py -q`: 42 passed, 23 subtests passed. Checklist 11.3 remains PARTIAL.

## Batch: Form 1120-S Schedule K line 18 source correction
- Re-extracted the IRS 2025 Form 1120-S printed Schedule K. Line 18 expressly combines lines 1-10 and subtracts lines 11-12e and 16f; credit items and other separately reported lines are not added to line 18. The official local source hash matches the documented pin (`f1120s--2025.pdf`, `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`).
- Renamed the primary calculation API to `k_income_loss_reconciliation`, retained the old name as a compatibility alias, and corrected the checklist/module description. The hand trace remains $98,210 with synthetic inputs.
- Focused verification: `python -m pytest tests/test_form1120s_schedules.py tests/test_form1120s_chain.py tests/test_form1120s_print.py tests/test_source_pins_business.py -q`: 65 passed, 18 subtests passed.

## Batch: Louisiana Schedule E adjustment reconciliation
- Implemented 2025 Schedule E lines 1-5: signed federal AGI/negative checkbox, mandatory lines 2A-2E, up to seven source-code-validated exemptions from the printed 2025 code table, line 3 addition, line 4H total, and line 5 zero floor to IT-540 line 7.
- Add-back/exemption statutory qualification and source amounts remain review inputs; CLI is digest-bound and non-fileable. Source pins: official LDR IT-540 form `4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627`; instructions `79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643`.
- Hand case: $100,000 federal AGI + $1,620 reviewed add-backs − $2,300 exemptions = $99,320 Louisiana AGI; negative $1,000 federal AGI with no add-backs/exemptions floors to zero and sets the negative checkbox.
- Focused verification: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py -q`: 46 passed, 30 subtests passed. Checklist 11.3 remains PARTIAL.

### Louisiana school-expense deduction worksheet
- Added reviewed per-dependent calculation of 2025 tuition (100%, capped $6,000), home-school expenses (50%, capped $6,000), and quality-public expenses (50%, capped $6,000), outputting Schedule E codes 17E, 18E and 19E. Each row requires qualification review and confirmation START K12-funded amounts were excluded. More than six dependents is refused pending the required attachment path.
- Hand cases verify each percentage, caps applied per dependent, and aggregated same-code deduction. Focused Louisiana suite: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py -q`: 50 passed, 34 subtests. Checklist 11.3 remains PARTIAL.

### Louisiana Schedule C additional priority-1 credits
- Added source-computed Form/Schedule C codes 150, 155 and 190: playground donations ×36% up to $720; qualified State Bond Commission filing fee ×72%; eligible maternal-wellness donations ×50% limited to 50% of reviewed Louisiana income tax liability. Eligibility and receipts remain reviewed facts; unsupported codes are refused.
- Hand cases exercise rates/caps and unsupported/unreviewed input refusal. Focused Louisiana suite with source-pin checks: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py tests/test_source_pins_business.py -q`: 55 passed, 38 subtests. Checklist 11.3 remains PARTIAL.
- Full suite after the Louisiana Schedule C/E changes: 2,408 passed, 1,595 subtests passed, 1 environment failure. `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay` requires a P: drive database, while this isolated checkout is on C:.

### Louisiana Schedule F stillborn-child refundable credit
- Added 2025 Schedule F code 76F fixed $2,000 refundable credit with fail-closed evidence for event year, claimant named as mother, and reviewed fetal-death certificate.
- Focused Louisiana suite with source-pin checks: 58 passed, 41 subtests. The official IT-540 source pins are verified by `tests/test_state_la_credits_cli.py`; checklist 11.3 remains PARTIAL.
- Full suite after this change: 2,410 passed, 1,598 subtests passed, 2 environment failures: Tcl/Tk UI initialization and the return-evidence P: drive requirement while this worktree is on C:.

### Louisiana Schedule C credit for taxes paid to another state
- Implemented the 2025 instructions' lesser-of formula per state: actual net income tax paid, or Louisiana income tax liability multiplied by the fraction of Louisiana taxable income attributable to that state. Inputs require explicit review for filed return, withholding excluded, qualifying-state reciprocity, and supporting payment/income records; unknown/duplicate jurisdictions and unsupported cases fail closed. Output is a Schedule C line 1B candidate, not a complete R-10606 attachment.
- Hand case: $2,000 Louisiana liability × $25,000/$100,000 = $500 limit; with $1,000 paid, credit is $500; with $100 paid, credit is $100. Zero attributable income gives zero credit.
- Focused Louisiana suite with source-pin tests: 61 passed, 50 subtests. Form R-10606 completion and full return integration remain open; Checklist 11.3 stays PARTIAL.

### Louisiana IT-540 Lines 13 and 18-22 settlement
- Added `taxora/state_la.py::it540_credit_settlement`: Line 13 = Line 11 - Line 12 (floor 0); Line 18 = Lines 14, 15, 16 and 17; Lines 19/20 settle tax against refundable credits; Line 21 is Schedule J limited to Line 19; Line 22 = Line 19 - Line 21. Lines 12, 14-17 and 21 are reviewed inputs from their own worksheets.
- Source: IT-540 instructions 2025 `IT540i-WEB-2025.pdf`, SHA-256 `79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643` (downloaded from dam.ldr.la.gov and matched). The IT-540 form PDF served now hashes `e6b029c3...`, not the pinned `4a500da8...`, so form-based line checks are not verified.
- Five hand-checked cases plus refusal and switch-off tests in `tests/test_state_la.py`: 29 passed with and without `TAXORA_STATES=1`.
- Full suite: the same 121 failing tests occur on the base commit (tkinter missing, HOA and 1118 tests, TN FAE170 gate and value), so no new failures.
- Full suite after this addition: 2,413 passed, 1,607 subtests passed, 2 environment failures (missing Tcl/Tk files and P: drive database policy in a C: worktree).

## Batch: Correct Form 1120 reconciliation checklist status
- Verified the official 2025 Form 1120 hash and inspected printed Schedule M-1/M-2 lines. Existing code computes M-1 lines 1-10 and ties line 10 to page 1 line 28; M-2 computes lines 1-8 and ties to Schedule L line 25. Existing tests cover arithmetic, missing/negative inputs, and tie diagnostics.
- Changed checklist item 7.3 from TODO to PARTIAL, recording existing source-pinned work and explicitly retaining full M-3 and complete Schedule L account preparation as open.
- Schedule M-3 Parts I-III are not represented as fully implemented; only the recorded line 11 / line 30 tie-outs and draft Part II/III arithmetic are present.

## Batch: Form 3800 Part III/IV detail reconciliation
- Added Part III detail aggregation across current-year source-credit rows, including the distinction between passive credit before and after its limitation, nonpassive credit, passive/nonpassive transfer amounts, EPE, amount applied, and computed columns (g)/(j). Registration numbers, credit-entity EINs, and item counts are retained; multiple identifiers flag the need for Part V detail.
- Added Part IV vintage aggregation across printed rows, with columns (a)-(i), latest origin year, optional Part VI item counts and pass-through EINs, and reconciliation of Part I lines 2, 4 and 5 inputs. A 2026 carryback to 2025 requires an explicit carryback flag. Inputs for passive limitations, applied credit, and adjustments/recapture remain reviewed facts. Added digest-bound, non-fileable CLI mode `--form3800-detail`.
- Sources verified against local official IRS files: `references/federal/irs/2025/f3800--2025.pdf`, SHA-256 `cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555`; `i3800--2025.pdf`, SHA-256 `97e4570dab8ffdfad85f43c1582f4167d05fce5a86033f60570d0a39a49a146e`.
- Hand traces: Part III line 1c combines passive $125 + nonpassive $200 − transfer-out $20 = column (g) $305; EPE $75 and amount applied $175 produce column (j) $75. Part IV line 1c includes passive carryover $100 before limitation/$80 after, plus $60 nonpassive; applied $60 and adjusted $10 leave $70 for 2026. Explicit $75 nonpassive 2026 carryback reports in 2025 Part IV and Part I line 5.
- Focused verification: `python -m pytest tests/test_form3800_part3_carryforward.py tests/test_form3800_detail_cli.py tests/test_form3800.py tests/test_form3800_sections_bcd.py -q`: 32 passed, 3 subtests passed. Latest full suite: 2,356 passed, 1 skipped, 2 environment failures: `tests/test_hoa_screen_ui.py::HoaScreenWidgetTests::test_empty_screen_is_blocked_and_shows_the_missing_items_error` could not initialize the incomplete local Tcl/Tk installation, and `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay` requires a P: drive database while this worktree is on C:.
- Checklist 10.5 remains PARTIAL for complete Part I/II cross-part ordering, source-credit calculations, Parts V/VI, carryback calculations, output and review path.

### Follow-up source reconciliation
- Correction to the previous note: the 2025 Form 3800 itself and its instructions say Part I line 2 includes passive carryover amounts from Part IV line 6, column (d), the pre-limitation amount. Column (e) is the after-limitation amount and is not the line 2 input. The existing `part_iv_detail` implementation routes column (d) correctly; no code correction was required. The earlier claim that a column (e) correction had been made was inaccurate.
- Regression coverage in `tests/test_form3800_part3_carryforward.py::test_part_i_line2_uses_passive_carryovers_before_limitation` checks a $100 pre-limit / $80 after-limit vintage and asserts line 2 receives $100. The neighboring test checks separate nonpassive carryforward and 2026 carryback routing.
- Source review used the pinned IRS 2025 Form 3800 (`f3800--2025.pdf`, SHA-256 `cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555`) and Instructions (`i3800--2025.pdf`, SHA-256 `97e4570dab8ffdfad85f43c1582f4167d05fce5a86033f60570d0a39a49a146e`). Focused test: `python -m pytest tests/test_form3800_part3_carryforward.py tests/test_form3800_detail_cli.py -q`.

### OpenTaxSolver coverage check for HOA and corporate work
- Inventoried all 284 entries in the retained `OpenTaxSolver2025_23.07_mswin.zip` (SHA-256 `f3616b521f2a95df73950914806e958acb67d4674fe6eb586da7e43e1e96794d`). It contains individual-return solver sources but no Form 1120-H, Form 1120, Form 3800, Form 4136, or Form 1118 calculation modules. There is no relevant OTS implementation to port into the current HOA or regular-corporate work; this coverage finding is recorded in `docs/upstream-evaluation.md`. OTS remains a targeted individual-return reference, subject to the separate license audit and IRS fixture checks.
- Verification after the Form 3800 source-note correction: `python -m pytest tests/test_form3800_part3_carryforward.py tests/test_form3800_detail_cli.py tests/test_form3800.py tests/test_form3800_sections_bcd.py tests/test_hoa_3800.py -q`: 46 passed, 12 subtests passed. `git diff --check` clean.

## Batch: Form 8990 partnership-specific EBIE carryforward
- Added a multi-year Schedule A roll keyed to a stable partnership ID. Each partnership's prior-year column (i) becomes its own next-year column (d); balances remain tracked if a partnership has no new current-year row. Current EBIE, ETI, EBII, treated-as-paid additions and basis reductions are explicit reviewed inputs. The roll is exposed as an optional subworkpaper through the existing digest-bound `--form8990` carryforward mode.
- Source: `references/federal/irs/2025/i8990--122025.pdf`, SHA-256 `001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3`; Schedule A instructions state column (d) carries prior-year column (i), column (h) is limited by partnership-specific ETI plus EBII with specified reviewed additions, and column (i) is remaining EBIE less qualifying basis reduction.
- Hand trace: 2024 current EBIE $1,000 with ETI/EBII $250 gives column (h) $250 and (i) $750. In 2025 the same partnership reports $300 current EBIE and $300 ETI/EBII; column (e) $1,050, (h) $300, less a reviewed $25 basis adjustment gives (i) $725.
- Focused verification: `python -m pytest tests/test_business_interest_8990_reviewed.py tests/test_business_interest_8990_carryforward.py tests/test_business_interest_8990_schedules.py tests/test_business_interest_8990_part2.py tests/test_business_interest_8990.py -q`: 52 passed. Latest full suite: 2,360 passed, 1 skipped, 1 environment failure; `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay` requires P: while this isolated worktree is on C:.
- Checklist 10.4 remains PARTIAL for source/entity integration, exceptional cases, cross-return K-1/basis linkage, other CFC/business rules, and final print/review gates.

## Batch: Form 4970 accumulation-distribution tax arithmetic
- Added `taxora/form4970.py` for Form 4970 lines 1-28 using explicit reviewed beneficiary prior-year taxable incomes, tax-on-recomputed-income values, baseline pre-credit taxes, credit changes, AMT changes, Schedule J allocations, and trust tax. The engine does not approximate historical tax tables or recompute prior credits/AMT; those values must come from reviewed prior-year records. It selects the middle three of 2020-2024, refuses tied extreme incomes needing human review, computes lines 1-28 and retains review-only status.
- Corrected the Schedule J bridge: Form 4970 line 28, not the sum of Schedule J Part III trust-level line 25 values, is the relevant Schedule G line 8 candidate for a trust/estate beneficiary. Schedule G line 8 is now accepted in the Form 1041 chain and included in line 9 total tax.
- Sources: `references/federal/irs/2025/f4970--2025.pdf`, SHA-256 `ca60bf19f34733d0e9e899c2c04e60f87f6fbe3f0415293ab203de9f1044de65`; `i1041--2025.pdf`, SHA-256 `46b0412208e267bc26c3fd1542983a9a376c2685279286f5e285773b3196ffbb`; `f1041sj--2025.pdf`, SHA-256 `a00364036815a65c05f1ed8d934ce918c6536a3a10c3885d09c83288c5e41ef3`. Pinned source test covers Form 4970.
- Hand case: distribution $12,000, pre-age exclusion $0, allocated trust tax $300, exempt interest $600, 3 throwback years; Form 4970 line 3 $12,000; line 7 $11,700; line 10 $1,000; line 11 3; line 12 $3,900. For middle years 2021-2023, line 19 each $2,000, line 20 credit adjustment $100 in 2021, line 22 AMT adjustment $50 in 2022; lines 23 sum $5,950; line 25 $1,983.33; line 26 $5,949.99; line 28 $5,649.99.
- Verification: `python -m pytest tests/test_form4970.py tests/test_form1041_chain.py tests/test_form1041_schedule_j.py tests/test_source_pins_business.py -q`: 49 passed, 7 subtests. Checklist 8.1 remains PARTIAL due historical tax sourcing, approvals, other tax forms and complete return/print gates.

## Batch: Form 1120-S Schedule K income/deduction subtotal boundary
- Expanded the existing Schedule K income/deduction subtotal to require every printed income subline for lines 1-10, including lines 3a/3b, 5b, 8b and 8c. Renamed the helper from `k_line18` to `k_income_deduction_subtotal`: the printed line 18 also requires credit lines 13a-13g/13z, tax-exempt income 16a and nondeductible expense 16c, which this subtotal does not compute. It rejects unknown and missing inputs rather than implying the full line 18 is supported.
- Source: 2025 Form 1120-S, Schedule K, lines 1-18, `references/federal/irs/2025/f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`. Source PDFs are ignored local files in this checkout; expected hash is covered by the source pin test.
- Hand calculation of the subtotal: $100,000 + $100 + $50 + $500 + $200 + $75 + $1,000 + $25 + $10 − $3,000 − $700 − $50 = $98,210. Omission tests cover each newly required split line.
- Focused verification before the accurate naming correction: Schedule K/M-1/M-2/L tests 19 passed, 11 subtests; source-pin test passed. Item 6.3 remains PARTIAL; Schedule K line 18 and Schedule K/K-1 source/output/review support are not complete.

## Batch: Mississippi 2025 resident Form 80-105 tax workpaper
- Replaced the synthetic-only Mississippi individual rate prototype with a bounded 2025 resident 80-105 workpaper. It calculates line 10 age/blindness/dependent exemptions, status-specific line 11 exemption, line 12 total, line 14 standard deduction, line 16 taxable income, progressive line 17 tax (0% through $10,000, 4.4% excess, whole-dollar half-up), line 20, and basic payment/refund/balance lines from independently reviewed line 13 AGI.
- It does not compute line 49 income or line 65 adjustments and does not accept any credit amounts. Nonresident/part-year returns, combined/separate spouse allocation, itemized deductions, Form 80-160, other credits, consumer use tax, catastrophe savings tax, penalties/interest, print/review and filing remain unsupported. The state registry remains unsupported for MS 2025; corporate is incomplete.
- Inspected official MDoR 2025 resident Form 80-105 `80105258.pdf` (Rev. 09/25), SHA-256 `57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa`; instructions `80100251.pdf` (Rev. 12/25), SHA-256 `f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824`. Form/instructions specify status exemptions and standard deductions, $1,500 per dependent/age/blindness exemption, 0% first $10,000 and 4.4% excess, whole-dollar rounding, and three other-state-credit limits.
- Hand check: single AGI $50,000 − $2,300 standard deduction − $6,000 exemption = taxable $41,700; ($41,700 − $10,000) × 4.4% = $1,394.80 → $1,395. With $1,300 payments, balance due is $95. Another check: head-of-family with one dependent, AGI $20,000 − $3,400 − ($8,000+$1,500) = $7,100 taxable, $0 income tax. Source review corrected the printed line mapping: line 9 is the exemption count, line 10 its $1,500 amount, line 11 filing-status exemption, line 12 total.
- Checklist 11.2 remains PARTIAL; source schedule integration, remaining 80-105 paths, complete output/review, and corporate return work remain open.

## Batch: Form 1120 vintage-aware NOL deduction
- Corrected Form 1120 Schedule J line 29a validation to apply the 2025 pre-2018/post-2017 split from Instructions line 29a. The 80% base is Form 1120 line 28 before line 29a NOL and line 29b special deductions (including section 250), and post-2017 NOLs are limited to 80% of the excess over pre-2018 NOLs. The pre-2018 deduction is capped at current taxable income. The caller may supply both vintage balances; they must reconcile exactly to reported line 29a. If omitted, the reported amount is treated as post-2017 and still checked against the limit.
- Hand cases: line 28 $398,000; $10,000 pre-2018 plus $500,000 post-2017 carryover; 80% × ($398,000 - $10,000) = $310,400 post-2017 allowed, total line 29a $320,400. A separate $10,000 line 29b special deduction then yields line 30 $67,600. Mismatching declared line 29a is refused.
- Sources: `references/federal/irs/2025/i1120--2025.pdf`, SHA-256 `49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358`; `f1120--2025.pdf`, SHA-256 `016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e`. Added the printed 2025 Form 1120 PDF to the source-pin suite.
- Verification: `python -m pytest tests/test_form1120_chain.py tests/test_corporate_nol_2025.py tests/test_corporate_nol_roll.py tests/test_form1120_print.py tests/test_corporate_nodes_limits.py tests/test_source_pins_business.py tests/test_source_registry.py -q`: 163 passed, 59 subtests; `git diff --check` clean. Checklist items 7.1 and 7.2 remain PARTIAL for missing source-form computations, AMT/credits, other tax and full output/review coverage.

## Batch: Form 7203 basis increases on lines 3j, 3l and 3m
- Extended the bounded shareholder-basis workpaper to accept reviewed amounts for every printed Form 7203 Part I increase line 3a-3m. Lines 3j (excess non-oil/gas depletion), 3l (business-credit recapture) and 3m (other basis increases) now enter line 4 and the existing stock/debt basis roll-forward; independent income-total control includes all three. Linked K-1 basis reviews carry these inputs but do not infer them from unsupported K-1 boxes.
- Hand check: reviewed line 3j $100 + 3l $200 + 3m $300 produces line 4 $600 and line 5 $1,600 from $1,000 opening basis; distributions $200 and nondeductibles $100 produce line 7 $1,400 and stock basis before loss reduction $1,300; $600 income permits $200 debt-basis restoration after distribution/nondeductible adjustments under current bounded model; ending stock basis $1,100.
- Source: 2025 Form 7203 `references/federal/irs/2025/f7203--2025.pdf`, SHA-256 `e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d`; instructions [Instructions for Form 7203](https://www.irs.gov/instructions/i7203) describe line 3j as excess non-oil/gas depletion and lines 3a-3m as increases included in line 4. Lines 3l and 3m remain explicit reviewed inputs because their supporting source documents and category eligibility require reviewer classification.
- Focused verification: `python -m pytest tests/test_shareholder_basis.py tests/test_business_workpapers.py tests/test_workpaper_viewer.py tests/test_linked_k1.py tests/test_linked_k1_integration.py tests/test_linked_k1_loss.py tests/test_linked_k1_loss_integration.py tests/test_linked_k1_nol.py tests/test_linked_k1_nol_integration.py tests/test_linked_k1_income.py tests/test_linked_k1_tax.py tests/test_source_pins_business.py -q`: 137 passed, 76 subtests. Full suite: 2,412 passed, 3 skipped, 1 failed, 1,607 subtests passed; the sole failure is `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay`, which requires the project P: drive and cannot pass from this C: worktree. `git -c core.whitespace=cr-at-eol diff --check` is clean. Item 6.1 remains PARTIAL; exact scope and remaining gaps are in `BACKEND_CHECKLIST.md`.

## Batch: Form 4562 MACRS source trace clarification
- Corrected the Form 4562 Part III docstring and checklist 9.2: `taxora/macrs.py` table values are tested against Publication 946 (2025), Appendix A Tables A-1 to A-5, and the official IRS URL is cited. The PDF is absent from the local 2025 reference folder, so this does not close the required local source hash pin. No MACRS rates or tax calculations changed.
- Source: [IRS Publication 946 (2025)](https://www.irs.gov/pub/irs-pdf/p946.pdf); exact Table A-1 rates and representative mid-quarter rates are checked in `tests/test_macrs.py`. Source-cache hash and verification against the acquired local PDF remain open.

## Batch: Form 1120-S page-one validation and source pins
- Hardened the 2025 S-corporation page-one chain: gross receipts, returns/allowances, COGS, all deduction lines, payments/credits and estimated penalty must be nonnegative. Signed loss-capable lines 4 and 5 remain supported. Existing excess net passive income and built-in-gains calculations still require their dedicated worksheet inputs; unsupported LIFO recapture and Form 4255 remain refused.
- Corrected the stale Schedule D (Form 1120-S) source hash after checking the canonical PDF: `f1120ssd--2025.pdf` SHA-256 `8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078`. Also pinned the 2025 Form 1120-S and instructions hashes in the business source-pin test.
- Sources: `f1120s--2025.pdf` `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`; `i1120s--2025.pdf` `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`; `f1120ssd--2025.pdf` `8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078`.
- Verification: `python -m pytest tests/test_form1120s_chain.py tests/test_form1120s_enpi.py tests/test_form1120s_builtin_gains.py tests/test_form1120s_schedules.py tests/test_form1120s_print.py tests/test_form7203_stock_basis.py tests/test_source_pins_business.py -q`: 81 passed, 13 subtests; diff check clean. Checklist 6.2 remains PARTIAL for source-form integrations, other corporate taxes and complete review/print gates.

## Batch: Form 1065 ordinary income chain validation and source pins
- Form 1065 page 1 line 10 guaranteed payments now reject negative amounts. Existing line 1c-23 calculations, net depreciation line 16c, Form 7205 building aggregation and independent line 20 reconciliation are documented as a PARTIAL backend scope in checklist 5.2.
- Added source hash checks for the 2025 Form 1065 and instructions: `f1065--2025.pdf` SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`; `i1065--2025.pdf` SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`.
- Verification: `python -m pytest tests/test_form1065_chain.py tests/test_form1065_chain_print.py tests/test_form1065_schedules.py tests/test_partnership_workpapers.py tests/test_form7205.py tests/test_source_pins_business.py -q`: 98 passed, 37 subtests; `git diff --check` clean. Item 5.2 remains PARTIAL for upstream form calculations, full schedules/allocations, and final return gates.

## 2026-12-14 - Business branches combined; GPL-3.0; AI tool approvals and organizers

- Base: this branch now starts from `taxora/hoa-2025` merged with `codex/taxora-biz-gate-close` (48 business commits that were only on the codex branch). Conflicts kept both sides' safeguards: verified-source checks from hoa-2025 and the fixed arithmetic context and input checks from codex. Where codex rewrote a function (Form 8990 Schedule A and carryforward rolls, Form 3800 vintage roll) its version is kept and three hoa-2025 tests now use its inputs; Form 1120-S chain and schedules keep the fuller hoa-2025 version with codex's names as aliases; Form 8990 Part II still refuses a negative line 31.
- Earlier work on this branch had been started from `main` by mistake and mostly repeated existing modules; it was removed in this merge. Kept and ported: `taxora/agent_tools.py` (permission-scoped AI tools: scopes, grants, human approval bound to the exact arguments, expiry, audit log) and `taxora/engagements.py` (engagement letters from complete templates only, signature evidence, organizers built from the prior year).
- License: GPL-3.0-or-later (`LICENSE`, `pyproject.toml`, README). Alex left the choice open; GPL-3.0 keeps Taxora free and lets GPL-compatible engines be reused under their own terms.
- Verification in a Linux checkout without tkinter or the D: reference library: 2,419 passed, 15 skipped; the 40 failures are the same environment-only ones seen on `taxora/hoa-2025` alone (IRS PDFs only on D:, scratch `.artifacts` folders, no Tk), and 19 Tk-only test modules were not collected. No checklist gate is marked complete by this entry.

## 2026-12-14 - Form 1065 varying-interest allocation (partial)

- Source: Treas. Reg. 1.706-4 (https://www.law.cornell.edu/cfr/text/26/1.706-4): interim closing is the default (a)(3)(iii); the proration method needs a dated written agreement kept with the books by the return due date including extensions (f); the calendar day convention treats a variation as made at the end of its day (c)(1)(i); with no interim closing the year is one segment (a)(3)(vi) and items are prorated across proration periods (a)(3)(ix); extraordinary items may not be prorated (e)(1).
- `taxora/partnership_workpapers.py` accepts `VARYING_SCHEMA` (`taxora/reviewed-partnership-varying-allocation/1`): reviewed interest periods covering 2025 without gaps, units per partner per period, and the proration agreement. Each item is allocated by exact day-weighted fractions with the existing largest-remainder cent rule, and the result carries the periods and agreement as evidence. The linked outside-basis workpaper accepts it as a source. The fixed schema is unchanged.
- Hand case: A 60%/B 40% for 181 days, then A 40%/B 40%/C 20% for 184 days; line 1 of 40,000.00 gives A 19,967.12, B 16,000.00, C 4,032.88 (C gets the leftover cent). 9 new tests; 29 existing partnership tests unchanged.
- Out of scope and refused through required scope attestations: interim closing method, extraordinary items, special allocations, section 704(c).

## 2026-12-14 - Schedule K-1 (Form 1065) coded boxes (partial)

- New `taxora/form1065_k1_codes.py`: code captions for K-1 boxes 11, 13, 14, 18 and 19, taken from the code headings of the 2025 Partner's Instructions for Schedule K-1 (Form 1065) web page (read 2026-12-14). Codes whose headings were not read (box 11 G, H, T-X; box 13 Q, T, U, AF-AJ; box 19 E-G; every box 15, 17 and 20 code) are refused, not guessed.
- `form1065_schedules.build_k1_print` accepts coded keys such as `13A` and `19D`, refuses a bare coded box (`13`), refuses negative amounts for box 13, 18, 19 and codes 14B/14C, and orders rows by box and then by the instructions' code order. The chain print bridge prints coded rows in place of the bare box line, and `build_k1_print_from_allocation` previews one partner's K-1 straight from the reviewed allocation workpaper's box candidates.
- Verification: `python -m pytest tests/test_form1065_k1_codes.py tests/test_form1065_chain_print.py tests/test_form1065_schedules.py -q` - 73 passed (one environment-only failure: the pinned D: drive instructions PDF is not present in this container).
- Full suite (Tk modules ignored, no tkinter for Python 3.13 here): 40 failed, 2438 passed, 15 skipped. The 40 failures are the same environment-only set as the baseline (D: drive PDFs, `.artifacts` scratch, Tk).
- Checklist 5.3 stays PARTIAL.

## 2026-12-14 - Form 1065 Schedules L, M-1, M-2 text previews

- New `taxora/form1065_schedule_print.py`: text previews of Schedule L (beginning and end of year laid out in printed columns (a)-(d), contra lines carrying the net), Schedule M-1 and Schedule M-2. Captions are quoted from Form 1065 (2025) as printed in the IRS Assurance Testing System copy (https://www.irs.gov/pub/irs-wi/ty25-f1065-ats-scenario-a.pdf, read 2026-12-14). Amounts come only from the existing `schedule_l_1065`, `m1_1065` and `m2_1065`; unknown or missing inputs are refused. `--form1065-print` gains modes `schedule_l`, `schedule_m1` and `schedule_m2`.
- Verification: `python -m pytest tests/test_form1065_schedule_print.py -q` - 8 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2446 passed, 15 skipped.
- Checklist 5.3 stays PARTIAL (M-3 Part I questions, Parts II/III and complete K/K-1 output remain).

## 2026-12-14 - Schedule M-3 (Form 1065) Parts II and III

- New `taxora/form1065_m3_part23.py`: every printed Part II input line (1-22 with 21a-21g, and 25) and Part III line (1-30 with 23a/23b) is required with columns (a)-(d). Computes Part III line 31, Part II line 23, line 24 (line 31 with signs reversed, as the form says) and line 26; checks a+b+c=d on every row, that line 25 has no (b)/(c) amounts, that reserved Part III line 22 is zero, and that line 26 column (a) equals Part I line 11 and column (d) equals Analysis of Net Income (Loss) line 1. Captions are quoted from Schedule M-3 (Form 1065) (Rev. December 2021) in the IRS ATS 2025 Form 1065 packet (https://www.irs.gov/pub/irs-wi/TY25-F1065-ats-scenario03.pdf, read 2026-12-14).
- Not checked: which cells the printed form shades. Part I questions 1a-3b remain open.
- Verification: `python -m pytest tests/test_form1065_m3_part23.py -q` - 4 passed (hand case: book 47,800, tax 47,000; line 26 (b)+(c) = -800). Full suite (Tk modules ignored): 40 failed (same environment-only set), 2450 passed, 15 skipped.

## 2026-12-14 - Form 1120-H line 21 and line 22 supporting detail

- New `taxora/hoa_credit_support.py`: line 21 credits must come from reviewed, source-linked Form 1118 or Form 3800 rows that add up to the entered line 21 (investment credit refused, other forms refused as not listed in the 2025 instructions). Line 22 recapture rows must be LIHTC, QEV or NMTC with a matching support form (4255, 8611, 8874, 8874-B) and add up to the entered recapture; each kind produces the printed notation, for example "LIHTC recapture 1000.00". Excessive elective payment recapture is refused because the instructions give no label for it. Source: Instructions for Form 1120-H (2025), lines 21 and 22 (https://www.irs.gov/instructions/i1120h, read 2026-12-14).
- Verification: `python -m pytest tests/test_hoa_credit_support.py -q` - 5 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2455 passed, 15 skipped. Checklist 3.5 stays PARTIAL until the detail is wired into the HOA screen and PDF.

## 2026-12-14 - Form 1065 interim closing allocation

- `taxora/partnership_workpapers.py` accepts `INTERIM_SCHEMA` (`taxora/reviewed-partnership-interim-closing-allocation/1`): reviewed segments covering 2025, each with its own closed-books amounts for every pro-rata K-1 box and the partners' units for that segment. Each segment is allocated on its own with the existing largest-remainder cent rule, and segment totals must equal Schedule K. Without an agreement the calendar day convention applies and a segment ends only when an interest varies; a dated written agreement (by the return due date) allows the semi-monthly or monthly convention and regular closings, and segment ends are checked against the convention. Source: Treas. Reg. 1.706-4(a)(3)(iii), (vii), (c)(1), (c)(3)(i), (d)(1), (f) (https://www.law.cornell.edu/cfr/text/26/1.706-4).
- Hand case: line 1 of 10,000 in the first half at 60/40 and 30,000 in the second at 40/40/20 gives A 18,000, B 16,000, C 6,000 (the proration method gives A 19,967.12 on the same year).
- Verification: `python -m pytest tests/test_partnership_interim_closing.py -q` - 8 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2463 passed, 15 skipped. Extraordinary items, special allocations and section 704(c) remain open (checklist 5.1 PARTIAL).

## 2026-12-14 - Extraordinary items under the proration method

- The varying-interest (proration) allocation accepts an optional `extraordinary_items` list with the `VARYING_EI_SCOPE` attestations. Each reviewed item names its K-1 box, amount, date and Treas. Reg. 1.706-4(e)(2) paragraph (i-xiii); it is allocated by the units held during the interest period containing its date, and only the rest of that box is prorated by day. An item on a day an interest varies is refused, because 1.706-4(e)(1) allocates by the time of day it occurred. Source: https://www.law.cornell.edu/cfr/text/26/1.706-4.
- Hand case: a 5,000 section 1231 gain on March 1 (A 60 / B 40) gives A 3,000, B 2,000, C 0; prorating it would have given A 2,495.89.
- Verification: `python -m pytest tests/test_partnership_extraordinary_items.py -q` - 4 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2467 passed, 15 skipped.

## 2026-12-14 - Special allocations in the Form 1065 allocation workpaper

- The fixed allocation accepts an optional `special_allocations` list with the `SPECIAL_SCOPE` attestations: each reviewed row names the K-1 boxes, the partners' units for those boxes and the agreement source. Those boxes use their own ratios; every other box keeps the standard ratio. Ordinary and qualified dividends must share one special allocation, and a box can have only one. Whether the allocation has substantial economic effect under section 704(b) stays a reviewed attestation, not a computation.
- Verification: `python -m pytest tests/test_partnership_special_allocations.py -q` - 4 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2471 passed, 15 skipped.

## 2026-12-14 - Schedule M-3 (Form 1065) Part I questions

- `taxora/form1065_m3.py` gains `part1_questions`: lines 1a-1c follow the printed skip pattern (1a Yes skips 1b and 1c; 1b Yes skips 1c; 1c No skips lines 2-3b and line 4a becomes net income per books and records), line 2 needs a period ending in 2025, a Yes on 3a or 3b needs an attached restatement statement, and line 4a needs one of the five printed accounting standards (Other needs a description). Wording read from Schedule M-3 (Form 1065) (Rev. December 2021) in the IRS ATS 2025 packet.
- Verification: `python -m pytest tests/test_form1065_m3.py -q` - 10 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2473 passed, 15 skipped.

## 2026-12-14 - Section 704(c) traditional method

- New `taxora/section704c_traditional.py`: `traditional_year` allocates one year's book and tax depreciation for one contributed property, and a sale if any. Noncontributing partners get tax depreciation equal to their book depreciation as far as the partnership's tax depreciation allows (ceiling rule), and the contributor takes the built-in gain or loss on sale. Rules read from Treas. Reg. 1.704-3(a)(3)(ii), (b)(1) and (b)(2) Example 1 (Cornell LII). Curative and remedial methods and wiring into the allocation workpaper are still open.
- Verification: `python -m pytest tests/test_section704c_traditional.py -q` - 5 passed (Example 1 year 1 depreciation of $400 all to B; sale at $9,000 gives $5,400 to A; sale at $10,000 gives $5,900 to A and $500 to B).
  Full suite (Tk modules ignored): 40 failed (same environment-only set), 2478 passed, 15 skipped.

## 2026-12-14 - Section 704(c) in the Form 1065 allocation workpaper

- The fixed allocation schema in `taxora/partnership_workpapers.py` takes an optional reviewed `section_704c_properties` list with `SECTION_704C_SCOPE`. For each property, its tax depreciation (part of box 1) and any sale gain (box 1, 9a or 10) are taken out of the box, the rest is shared by units, and the property amounts are added back as `taxora/section704c_traditional.py` allocates them. Property tax depreciation cannot exceed page 1 tax depreciation; special allocations together with 704(c) properties are refused as not built. The result lists each property under `section_704c` and cites Treas. Reg. 1.704-3.
- Verification: `python -m pytest tests/test_partnership_section704c.py -q` - 4 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2482 passed, 15 skipped.

## 2026-12-14 - Schedule K-1 (Form 1065) boxes 15, 17 and 20 by code

- `taxora/form1065_k1_codes.py` adds code captions for box 15 (credits), box 17 (AMT items) and box 20 (other information), read from the code headings of the Partner's Instructions for Schedule K-1 (Form 1065) (2025) on irs.gov. Codes that share a heading without their own caption (box 15 C, D, P, AN and BD-BG; box 17 D and E; box 20 F, G and BA-BD) stay refused. The K-1 print bridge prints these rows in place of the bare box and refuses a bare 15, 17 or 20.
- Verification: `python -m pytest tests/test_form1065_k1_codes.py tests/test_form1065_chain_print.py -q` passes. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2484 passed, 15 skipped.

## 2026-12-14 - Schedules K-2 and K-3 domestic filing exception

- New `taxora/k2k3_filing_exception.py`: `domestic_filing_exception` checks the four criteria in the 2025 Partnership Instructions for Schedules K-2 and K-3 (no or limited passive foreign activity with at most $300 of creditable foreign taxes on a payee statement; direct partner kinds (a)-(h); notice to each partner by the time its K-1 is furnished; no Schedule K-3 request on or before the 1-month date), refuses a QDD or foreign partnership, and gives the 1-month deadline for a Schedule K-3 asked for after the 1-month date. The weekend roll of the 1-month date is inferred from the instructions' August 17, 2026 example and flagged for review; legal holidays are not modeled.
- Verification: `python -m pytest tests/test_k2k3_filing_exception.py -q` - 7 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2491 passed, 15 skipped.

## 2026-12-14 - Schedules K-2 and K-3 Form 1116 exemption exception

- `taxora/k2k3_filing_exception.py` gains `form1116_exemption_exception`: partners whose notice of Form 1116 exemption eligibility arrives by the 1-month date get no Schedule K-3; when every partner sent one, Schedules K-2 and K-3 need not be completed; a partner without a timely notice is presumed to need Form 1116. A notice after the 1-month date is treated as no notice and flagged for review (the instructions' wording on late notices was read only in summary).
- Verification: `python -m pytest tests/test_k2k3_filing_exception.py -q` - 9 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2493 passed, 15 skipped.

## 2026-12-14 - Special allocations with varying interests

- The varying-interest (proration) schema in `taxora/partnership_workpapers.py` takes an optional `special_allocations` list with `VARYING_SPECIAL_SCOPE`. Each allocation gives agreed units for every interest period, in order; a box is shared by day-weighting each period's ratio, and units for a partner holding no interest in that period are refused (section 706(d)). Combining it with extraordinary items is refused as not built.
- Verification: `python -m pytest tests/test_partnership_varying_special.py -q` - 3 passed (box 12 of $6,000: B $4,487.67, C $1,512.33). Full suite (Tk modules ignored): 40 failed (same environment-only set), 2496 passed, 15 skipped.

## 2026-12-14 - Extraordinary items under the interim closing method

- The interim closing schema in `taxora/partnership_workpapers.py` takes an optional `extraordinary_items` list with `INTERIM_EI_SCOPE`. Each item names its box, amount, date, Treas. Reg. 1.706-4(e)(2) category and the reviewed holdings at the time of day it occurred; it stays in its segment's closed-books amount but is taken out of that segment's pool and shared by those holdings, whatever the convention (1.706-4(e)(1)). An item larger than its segment's amount for a box that can't be negative is refused.
- Verification: `python -m pytest tests/test_partnership_interim_extraordinary.py tests/test_partnership_interim_closing.py -q` - 10 passed (a $5,000 gain on June 25 under the monthly convention goes A $2,000, B $2,000, C $1,000 instead of the first segment's 60/40). Full suite (Tk modules ignored): 40 failed (same environment-only set), 2498 passed, 15 skipped.

## 2026-12-14 - Audit pass: Schedule M-3 (Form 1065) lines 21a-21g

- Audit of `taxora/form1065_m3_part23.py` against the Instructions for Schedule M-3 (Form 1065) (Rev. November 2023) on irs.gov: line 21a column (a) holds all income statement gains and losses on dispositions and is reversed in column (b) or (c); lines 21b-21g report the tax amounts. Added blockers when line 21a column (d) or lines 21b-21g column (a) carry an amount. The per-row a+b+c=d identity was confirmed to hold on these lines.
- Verification: `python -m pytest tests/test_form1065_m3_part23.py -q` - 5 passed.

## 2026-12-14 - Audit pass: Form 1120-H line 22 and extraordinary items

- `taxora/hoa_credit_support.py`: re-read the 2025 Form 1120-H instructions for line 22. They name Form 4255 for every kind, Form 8611 for the low-income housing credit, Regulations section 1.30-1 for the qualified electric vehicle credit, and Forms 8874/8874-B for the new markets credit. A QEV row may now rest on a Regulations section 1.30-1 statement (no QEV form is named); the docstring quotes the instructions exactly.
- `taxora/partnership_workpapers.py`: under the proration method, extraordinary items in a box that can't be negative may no longer exceed the Schedule K amount (that left a negative prorated remainder). A test comment that called a box 9a amount a section 1231 sale now calls it a capital gain.
- Verification: `python -m pytest tests/test_hoa_credit_support.py tests/test_partnership_extraordinary_items.py -q` - 11 passed. Full suite (Tk modules ignored): 40 failed (same environment-only set), 2501 passed, 15 skipped.

## 2026-12-14 - Section 704(c) remedial method

- `taxora/section704c_traditional.py`: `traditional_year(..., method="remedial")` adds remedial allocations under Treas. Reg. 1.704-3(d): a noncontributing partner whose tax item the ceiling rule limits gets a remedial item for the shortfall, and the contributor an equal offsetting item (income for depreciation, gain for a loss, loss for a gain). Book depreciation under (d)(2) stays a reviewed input. Curative allocations are refused as not built.
- The Form 1065 workpaper's `section_704c_properties` rows now name their method; remedial items go into box 1 (depreciation) or the sale's gain box and net to zero across partners ((d)(4)).
- Verification: `python -m pytest tests/test_section704c_traditional.py tests/test_partnership_section704c.py -q` - 14 passed, including (d)(7) Example 1 (years 1-4 tax depreciation $800 to M and $200 to L with no remedial items; year 5 a $300 remedial deduction to M and $300 offsetting income to L). Full suite (Tk modules ignored): 40 failed (same environment-only set), 2506 passed, 15 skipped.

## 2026-12-14 - Section 704(c) curative allocations

- `taxora/section704c_traditional.py`: `method="curative"` with a reviewed `curative_income` amount moves income from each noncontributing partner to the contributor, by no more than that partner's ceiling-rule shortfall in depreciation and its book share of the income (Treas. Reg. 1.704-3(c)(3)(i)). Curative allocations on a sale and prior-year catch-up are refused as not built.
- In the Form 1065 workpaper, a curative property uses box 1 ordinary income as the curative item, capped by net box 1 income; whether it has the same effect as income from the property stays the reviewed section 704(c) attestation.
- Verification: `python -m pytest tests/test_section704c_traditional.py tests/test_partnership_section704c.py -q` - 18 passed, including (c)(4) Example 1 ($100 of inventory income moved from F to E). Full suite (Tk modules ignored): 40 failed (same environment-only set), 2510 passed, 15 skipped.

## 2026-12-14 - Schedule K-1 box 20 code Z: section 199A statement

- `taxora/partnership_199a_statement.py`: builds each partner's section 199A statement from reviewed inputs. For each trade or business the partnership conducts directly it reports the partner's share of QBI, W-2 wages and UBIA and the SSTB flag (26 CFR 1.199A-6(b)(3)(i)); W-2 wages follow the reviewed wage expense allocation (1.199A-2(b)(4)) and UBIA the year-end depreciation allocation (1.199A-2(a)(3)(ii)). Items reported by a lower-tier RPE, qualified REIT dividends and qualified PTP income go on the same attachment ((b)(3)(ii)). An aggregated business needs two or more trades, can't be an SSTB (1.199A-4(b)(1)(iv)), and produces the (c)(4)(i) disclosure with each trade's description, entity name, EIN and any change during the year.
- Form 1065 page 1 line 4 routing of PTP, rental and portfolio amounts stays refused: the 2025 line 4 instruction text could not be read from this environment.
- Verification: `python -m pytest tests/test_partnership_199a_statement.py -q` - 7 passed.

## 2026-12-14 - Section 743(b) adjustment and section 755 allocation

- `taxora/section743b.py`: for a 2025 transfer with a section 754 election (or a substantial built-in loss), computes the transferee's previously taxed capital from the hypothetical sale, adds its share of liabilities, and takes the section 743(b) adjustment as its basis in the interest less that share (26 CFR 1.743-1(b), (d)). Allocates the adjustment under 1.755-1: ordinary income property gets the transferee's hypothetical income or loss from that class, capital gain property the rest; a class decrease beyond capital gain basis moves to ordinary income property by fair market value; within capital gain property each item gets its gain less its FMV share of (class gain minus class adjustment), and an item's decrease is capped at its basis with the excess spread by basis. Reports the (k)(2) notice due date (30 days after a sale, one year after a death) and whether the notice came in time.
- Verification: `python -m pytest tests/test_section743b.py -q` - 8 passed, including 1.743-1(d)(3) Examples 1 and 2 and 1.755-1(b)(2)(ii) and (b)(3)(iv) Examples 1 and 2 (Example 2 in cents: $33,603.90 and $2,646.10 where the regulation rounds to $33,604 and $2,646).

## 2026-12-14 - Audit pass two (work since audit pass one)

- Reviewed: section 704(c) workpaper wiring (traditional, remedial, curative), interim-closing extraordinary items, special allocations with varying interests, the section 199A statement and the section 743(b) module, each against the regulation text read today.
- Fix: two or more curative section 704(c) properties would each have drawn on the full box 1 income, so a partner could give up more income than it had. The workpaper now refuses more than one curative property (not built) instead of overstating the shift. New test.
- No other changes: the interim extraordinary item uses the holdings at the time it occurred under 1.706-4(e)(1); varying-interest special allocations keep 706(d) (no units to a partner holding no interest in that period); the 199A and 743(b) results match the regulation rules and examples.
- Verification: `python -m pytest tests/test_partnership_section704c.py -q` - 7 passed.

## 2026-12-14 - Section 734(b) adjustment after a distribution

- `taxora/section734b.py`: with a section 754 election, or a substantial basis reduction (section 731(a)(2) loss plus the 734(b)(2)(B) excess above $250,000), adjusts undistributed property by the distributee's section 731 gain or loss and by the difference between the partnership's and the distributee's basis in each distributed asset (26 USC 734). Allocates under 26 CFR 1.755-1(c): gain or loss only to capital gain property, basis differences to property of the same character; an increase first to appreciated property by appreciation and the rest by fair market value; a decrease first to depreciated property by depreciation and the rest by adjusted basis, never below zero, with any remainder carried over until property of that character is acquired. Increases and decreases in the same class are netted, which the result flags for review.
- Verification: `python -m pytest tests/test_section734b.py -q` - 6 passed, including the 1.755-1(c)(6) example ($18,518.52 and $6,481.48 in cents where the regulation rounds to $18,519 and $6,481).

## 2026-12-14 - Partnership distributions: sections 731, 732 and 733

- `taxora/partnership_distribution.py`: gain when money (including marketable securities) exceeds the partner's basis in the interest (26 USC 731(a)(1)); loss on a liquidation of only money, receivables and inventory (731(a)(2)); distributed property basis under 732(a) (capped at basis less money) or 732(b) (basis less money in a liquidation), placed by 732(c): receivables and inventory first up to the partnership's basis, then other property, with increases to appreciated property first and then by fair market value, and decreases to depreciated property first and then by adjusted basis; basis left in the interest under 733. The result carries the inputs `taxora/section734b.py` needs. Sections 751(b), 737, 704(c)(1)(B) and 732(d) are attested as not involved.
- Verification: `python -m pytest tests/test_partnership_distribution.py -q` - 7 passed (hand-computed cases).

## 2026-12-14 - Section 743(b) recovery and sale effect

- `taxora/section743b_recovery.py`: recovers a positive 2025 section 743(b) adjustment as newly purchased recovery property placed in service at the transfer (26 CFR 1.743-1(j)(4)(i)), using the MACRS GDS tables in `taxora/macrs.py` with a reviewed recovery period and convention, and reports the first-year amount as additional depreciation to the transferee. On a sale, the transferee's gain or loss is its share of the partnership's gain or loss less the remaining positive adjustment ((j)(3)(i)). Negative adjustments, bonus depreciation, section 179 and other methods are refused as not built.
- Verification: `python -m pytest tests/test_section743b_recovery.py -q` - 3 passed.

## 2026-12-14 - Schedule K-2/K-3 Part I check boxes

- Retried the paused items. The printed 2025 Schedule K-2 (irs.gov prior-year PDF) shows Part I box 7 and box 12 as "Reserved for future use", which settles the gap in the instructions. `taxora/k2k3.py` `part_i` validates checked boxes: reserved boxes are refused, each box lists the attachment the 2025 instructions name (box 11's attachment isn't named in the text read, so it is a reviewed statement), and on Schedule K-3 boxes 1-5, 10 and 11 are flagged as carrying the partner's distributive share.
- Form 1065 page 1 line 4 routing stays paused: the HTML and PDF 2025 instructions both stop before the line 4 text in this environment, and only older years' copies were found.
- Verification: `python -m pytest tests/test_k2k3_part1.py tests/test_k2k3.py -q` - 22 passed.

## 2026-12-14 - Form 7217 and marketable securities in distributions

- `taxora/partnership_distribution.py` now produces Form 7217 (Partner's Report of Property Distributed by a Partnership, Rev. December 2024) Part I lines 1 and 3-10 and Part II columns (b), (d) and (e), from the form and its instructions on irs.gov. Fix found while reading them: marketable securities count as money for the section 731(a)(1) gain test (line 5b) but do not reduce the basis available for property (line 9 subtracts cash only), so they are now a separate input and are listed as distributed property. Line 10 is checked against the column (e) total except when a section 731(a)(2) loss applies.
- The partner basis worksheet in `partnership_workpapers.basis` still handles cash distributions only; its line captions for property distributions were not found in a readable source, so property distributions are not wired into it yet.
- Verification: `python -m pytest tests/test_partnership_distribution.py tests/test_section734b.py -q` - 16 passed.

## 2026-12-14 - Recovery of a negative section 743(b) adjustment

- `taxora/section743b_recovery.py` now recovers a decrease under Treas. Reg. 1.743-1(j)(4)(ii): the amount recovered in the year is the decrease times the partnership's basis recovered that year over its basis at the transfer (rounded half up to the cent); it reduces the transferee's share of depreciation from the property, then its reviewed share from other partnership property, and any rest is ordinary income. The regulation names no order among other properties, so only the total is reported.
- Checked against (j)(4)(ii) Examples 1-3 (read 2026-12-14 at law.cornell.edu). A sale after a decrease increases the transferee's gain by the unrecovered decrease ((j)(3)(i)).
- New root input `other_property_depreciation_share` (None unless a decrease is recovered). Tests: 6 in `tests/test_section743b_recovery.py`.

## 2026-12-14 - Section 743(b) on Schedule K-1

- New `taxora/section743b_k1.py`: nets each partner's 2025 section 743(b) income adjustments into box 11 code F (net positive) or box 13 code V (net negative), totals the adjustment left at year end in box 20 code U, and gives the statement by reviewed asset grouping and by the partnership item adjusted. Sources: 2025 Partner's Instructions for Schedule K-1 (Form 1065) codes 11F, 13V and the section 743(b) adjustments paragraph; IRS "Clarifications for disregarded entity reporting and Section 743(b) reporting" Examples Q4-2, Q4-3 and FAQ 6 (read 2026-12-14).
- `items_from_recovery` turns a `section743b_recovery` result into K-1 items (recovery, recovered decrease, sale effect). Tests: 5 in `tests/test_section743b_k1.py`; `k1_amounts` feeds 11F, 13V and 20U to the existing K-1 print model.

## 2026-12-14 - Schedule K-1 items M and N

- New `taxora/k1_items_mn.py`: item M "Yes" when the partner contributed property with a built-in gain or loss during the tax year, with the statement of property, date and built-in gain or loss (FMV less adjusted basis at contribution), or the count and total gain and total loss for a date with more than 10 properties; item N beginning and ending net unrecognized section 704(c) gain or loss as the aggregate of reviewed per-property balances under a named reasonable method. `item_n_from_traditional` gives one property's balance from a `section704c_traditional` result.
- Source: 2025 Partner's Instructions for Schedule K-1 (Form 1065), items M and N (read 2026-12-14). Tests: 5 in `tests/test_k1_items_mn.py`.

## 2026-12-14 - Sections 704(c)(1)(B) and 737

- New `taxora/section737.py`: for one contributing partner and a 2025 distribution, the 704(c)(1)(B) gain or loss on its contributed property going to another partner (reviewed 704(c) amount on a sale at FMV) and the basis increase applied first (1.704-4(e)(1)), then section 737: the excess distribution (FMV of property received, other than its own contributed property, over basis less money, not below zero), net precontribution gain from its property contributed within 7 years (5 years if contributed on or before June 8, 1997; property contributed on or before October 3, 1989 left out), the lesser of the two, character in proportion to the positive net categories, and the basis for section 732.
- Sources: 26 U.S.C. 737 and its 1997 amendment note; 26 CFR 1.737-1 and 1.704-4 (law.cornell.edu, read 2026-12-14). The regulation text still says five years; the statute governs. Tests: 5 in `tests/test_section737.py` (1.737-1(e) Examples 1, 3, 4 reproduced).

## 2026-12-14 - Form 1065 Schedule B question 10

- New `taxora/form1065_schedule_b10.py`: question 10a (section 754 election and its effective date), 10b and 10c (optional 743(b) and 734(b) adjustments: net positive and net negative totals, netted per partner and per property following the printed words), 10d (mandatory adjustments for a substantial built-in loss or substantial basis reduction, total), 10e reserved. Takes the results of `section743b` and `section734b`.
- Printed wording read 2026-12-14 from the IRS ATS copy of Form 1065 (2025). The instructions' netting text was not readable here, so netting is flagged for review. Tests: 3 in `tests/test_form1065_schedule_b10.py`.

## 2026-12-14 - Form 1065 Schedule B, questions 1-33

- New `taxora/form1065_schedule_b.py`: every Schedule B question with its printed wording (IRS ATS copy of Form 1065 (2025), read 2026-12-14 through a text extraction and flagged to check against the printed form), answer validation (Yes/No, checkboxes, counts, percentages, EINs), the entries a "Yes" calls for (3a/3b tables, foreign country, Forms 8805 count, 16b, 267A amount, 8996 amount, 7874 percentages, Schedule B-2 total), the attachments the answers call for, the partnership representative flag when question 33 is No, and a plain-text preview. Question 10 comes from `form1065_schedule_b10`. Tests: 3 in `tests/test_form1065_schedule_b.py`.

## 2026-12-14 - Form 1065 page 1 header

- New `taxora/form1065_header.py`: items A-J (business activity, product, six-digit code, EIN, start date, total assets, item G's five boxes, item H accounting method with "Other", item I counted from the list of everyone who was a partner during the year, item J) and the caution above line 1a, with a text preview. Printed wording from the IRS ATS copy of Form 1065 (2025), read 2026-12-14. Tests: 3 in `tests/test_form1065_header.py`. Checklist 5.5 moves from TODO to PARTIAL.

## 2026-12-14 - Assembled Form 1065 text set

- New `taxora/form1065_package.py`: assembles the header, page 1, Schedule B, Schedules L/M-1/M-2 and one K-1 per partner into one text preview. Item I and the K-1s must match the partner list; without a Yes to Schedule B question 4, Schedules L, M-1 and M-2 are required. Schedule K and the Analysis of Net Income (Loss) are listed as open, so the set is reported incomplete until they are printed. Tests: 3 in `tests/test_form1065_package.py`.

## 2026-12-14 - Schedule K print and Analysis of Net Income (Loss)

- New `taxora/form1065_schedule_k_print.py`: Schedule K lines 1-21 with printed captions (IRS ATS copy of Form 1065 (2025)), 3c and 4c checked or filled from their parts, types required on lines 11, 13e and 15d-15f when nonzero, checkboxes 16a/16b (not both); the Analysis of Net Income (Loss) per Return line 1 (lines 1, 2, 3c, 4c, 5, 6a, 7, 8, 9a, 10, 11 less 12, 13a-13e and 21) and line 2 by partner type, which must add up to line 1. A nonzero line 6c is refused for the analysis because the instructions on it were not readable here.
- `taxora/form1065_package.py` now prints both and checks Schedule M-1 line 9 against analysis line 1. Tests: 3 new in `tests/test_form1065_schedule_k_print.py`, 1 new in `tests/test_form1065_package.py`.

## 2026-12-14 - Schedule B-1 (Form 1065)

- New `taxora/form1065_schedule_b1.py`: Part I (entities owning 50% or more, Schedule B question 2a) and Part II (individuals or estates, question 2b) with column headings from the IRS draft of Schedule B-1 (Rev. August 2019). Rows must match the 2a/2b answers; maximum percentages are 50-100 and may total over 100% because they include indirect ownership (Example 1 in the instructions); a disregarded entity is refused so its owner is listed instead; duplicates are refused. The wording is flagged for a check against the final printed form.
- `taxora/form1065_package.py` lists Schedule B-1 as open after a Yes to 2a or 2b and prints it when attached. Tests: 3 new in `tests/test_form1065_schedule_b1.py`, 1 new in `tests/test_form1065_package.py`.

## 2026-12-14 - Schedule B-2 (Form 1065) election out

- New `taxora/form1065_schedule_b2.py`: eligibility for the election out of the centralized partnership audit regime from 26 CFR 301.6221(b)-1 and the December 2018 Schedule B-2 instructions. Counts every Schedule K-1 the partnership furnishes plus each S corporation partner's shareholder statements (Example 4: 51 + 50 = 101 is ineligible), refuses partnerships, trusts, disregarded entities, nominees, QSubs, other estates and non-corporate foreign entities as partners, requires U.S. TINs, splits Parts I/IV at 15 and II/V at 12 rows, ties Part III line 3 to Schedule B question 33, and gives the 30-day partner notice date.
- `taxora/form1065_package.py` lists Schedule B-2 as open after a Yes to question 33 and checks Part III line 1 against item I. Tests: 3 new in `tests/test_form1065_schedule_b2.py`, 1 new in `tests/test_form1065_package.py`.

## 2026-12-14 - Form 8825 rental real estate

- New `taxora/form8825.py` (digest-bound, review-only): Form 8825 (Rev. December 2025) for a partnership or S corporation. Each property's lines 2a-19 with type and column (c) codes, Schedule A (Form 8825) for filers with a Schedule M-3 requirement, reserved lines 15-16 refused, pages of four properties, lines 20a, 20b, 21 (Form 4797 Part II line 17 gain by activity), 22a/22b (pass-through amounts with name and EIN) and line 23 for Schedule K line 2 of Form 1065 or 1120-S. The per-activity statement is built when there is more than one rental activity. Review flags: section 280A personal use (greater of 14 days or 10% of fair rental days), line 8 interest and Form 8990, line 14 and Form 4562. Captions come from the IRS draft of the form and the December 2025 instructions. Tests: 4 in `tests/test_form8825.py`.
- `taxora/form1065_package.py` now takes the Form 8825 model, ties Schedule K line 2 to line 23, and lists Form 8825 as open when line 2 is nonzero without it (1 new package test).

## 2026-12-14 - Schedule D (Form 1065)

- New `taxora/form1065_schedule_d.py` (digest-bound, review-only): Schedule D (Form 1065) 2025 lines 1a-15 with columns (d), (e), (g), (h); Form 8949 box totals A-L placed on lines 1b-3 and 8b-10 (digital asset boxes G-L per the 2025 instructions); lines 1a/8a refuse adjustments; a QOF disposal needs Form 8949 totals; line 7 goes to Schedule K line 8 and line 15 to 9a, or each to line 11 as its own described item with a reviewed reason. Captions for lines 1a-3 and 8a-10 come from the IRS 2026 draft, which matches the 2025 instructions; the rest from the 2024 form. Tests: 3 in `tests/test_form1065_schedule_d.py`.
- `taxora/form1065_package.py` ties Schedule K lines 8 and 9a to it and lists it as open when those lines are nonzero without it (1 new package test).

## 2026-12-14 - Schedule K-1 Parts I and II

- New `taxora/k1_parts_1_2.py`: Schedule K-1 (Form 1065) 2025 items A-D and E-K3 with the printed wording from the IRS ATS K-1 and rules from the 2025 Partner's Instructions (item E for disregarded entities, item J for partners admitted or leaving during the year and the zero capital percentage, item K1 beginning and ending liabilities). Checks that item J percentages add up to 100%, that the ending capital percentage is zero when item L ending capital is not positive, and that Sale or Exchange is checked only for a decrease. Tests: 4 in `tests/test_k1_parts_1_2.py`.

## 2026-12-14 - Section 752 liability shares

- New `taxora/section752.py` (digest-bound): each partner's share of recourse liabilities by reviewed economic risk of loss, and of nonrecourse liabilities and qualified nonrecourse financing by the three tiers of Treas. Reg. 1.752-3(a) (reviewed minimum gain and section 704(c) gain, then the excess by profits, a significant item or expected deductions, optionally first up to remaining built-in gain). Reproduces 1.752-3(c) Example 1. `k1_liabilities` builds K-1 item K1 rows from the beginning and ending results. Tests: 4 in `tests/test_section752.py`.

## 2026-12-14 - Form 8804 and 8805 section 1446 tax

- New `taxora/form8804.py` (digest-bound): Form 8804 Part III lines 4a-13 and each foreign partner's Form 8805 line 10. Corporate partners at 21%; non-corporate ECTI at 37%, 28%, 25% or 20% by type, with no preferential rates for a publicly traded partnership; reviewed state and local and Form 8804-C reductions that cannot exceed the ECTI; payments, the Schedule A penalty, balance due, overpayment and the amount allocated to partners. Reports any rounding difference between the Forms 8805 and line 5f. Captions come from the IRS Rev. 12-2026 draft and instructions; they still need checking against the form used for 2025. Tests: 3 in `tests/test_form8804.py`.

## 2026-12-14 - Partnership minimum gain

- Added `taxora/minimum_gain.py` (digest-bound): minimum gain per nonrecourse liability, nonrecourse deductions from the net increase less proceeds distributions, the minimum gain chargeback on a net decrease by prior-year shares with reviewed (f)(2)-(5) exceptions, and each partner's rolled-forward share; `tier1_by_liability` gives a reviewable spread for section 752 tier 1.
- Source: 26 CFR 1.704-2 read on law.cornell.edu on 2026-12-14. Tested against 1.704-2(m) Example 1 and its (iv) variation.
- Verification: `python3 -m pytest -q tests/test_minimum_gain.py` (3 passed).
- Added `calculate_partner_nonrecourse` for partner nonrecourse debt (1.704-2(b)(4), (i)): deductions follow the economic risk of loss, chargebacks follow start-of-year shares, checked against 1.704-2(f)(7) Example 2 (6 tests in the file now pass).
- Not covered: the (d)(2) priority rules for several liabilities on one property, and the (e) test itself (a reviewed confirmation).

## 2026-12-14 - Section 1446 installments (Form 8813)

- Added `taxora/form1446_installments.py` (digest-bound): required installments under the annualized method (standard periods, or options 1 and 2 with Form 8842) or the prior-year safe harbor, per-partner payments, due dates and shortfalls.
- Sources: 26 CFR 1.1446-3(b) and (d)(1)(ii) (ecfr.gov), 26 U.S.C. 6655(e)(2)(B)(ii), and the Instructions for Form 8804-W (2027) for the annualization periods. Checked against 1.1446-3(e)(4)(i) Example 1 ($37 of tax, $9.25 a quarter).
- Verification: `python3 -m pytest -q tests/test_form1446_installments.py` (3 passed).
- Not covered: the adjusted seasonal method, extraordinary items, 1.1446-6 certificates and state and local tax reductions, PTPs (1.1446-4), short years, and the Schedule A addition to tax.

## 2026-12-14 - Form 4797 Part III and Part IV

- Added `taxora/form4797_part3.py` (digest-bound) with the printed 2025 captions (f4797--2025.pdf, created 4/16/25, read on irs.gov) and the 2025 instructions' rules for lines 26b, 26f and 27b.
- Verification: `python3 -m pytest -q tests/test_form4797_part3.py tests/test_form4797.py` (13 passed).
- Not covered: the S corporation section 291 case (flagged for review). `form4797()` now accepts line 6 from Part III line 32, with line 13 from line 31 (test added).

## 2026-12-14 - Return due dates and Form 7004 extensions

- Added `taxora/return_due_dates.py`: original due dates, the Form 7004 due date and extended due dates for Forms 1065, 1120-S, 8804, 1120, 1120-H and 1041, with weekends, federal holidays and DC holidays (26 U.S.C. 7503), the June 30 year-end rules and the 1120-H June short-year rule.
- Sources: IRS Form 7004 Due Dates chart PY2025 (dated 11/03/2025), Instructions for Form 7004 (12/2025), Instructions for Form 1120-H (2025).
- Verification: `python3 -m pytest -q tests/test_return_due_dates.py` (4 passed; 14 chart rows reproduced).
- Not covered: the 1.6081-5 additional extension, foreign corporations, Form 1120-POL and disaster postponements.

## 2026-12-14 - Form 1065 penalty estimates

- Added `taxora/form1065_penalties.py`: section 6698 late filing ($255 per partner per month, 12 months at most) and the Schedule K-1/K-3 furnishing penalty ($340 each, yearly maximums, intentional rule per statement), from the 2025 Instructions for Form 1065, Penalties.
- Verification: `python3 -m pytest -q tests/test_form1065_penalties.py` (3 passed).

## 2026-12-14 - Form 1120-H penalty estimates

- Added `taxora/hoa_penalties.py`: late filing (5% a month, 25% at most, $525 minimum after 60 days) and late payment (1/2% a month, 25% at most) estimates for 2025 Forms 1120-H, with the 6651(c)(1) overlap reduction. The instructions also confirm that estimated tax does not apply to an association electing Form 1120-H.
- Verification: `python3 -m pytest -q tests/test_hoa_penalties.py` (4 passed).

## 2026-12-14 - Section 751(a) sale of a partnership interest

- Added `taxora/section751_sale.py` (digest-bound): the selling partner's ordinary income from section 751 property, the residual capital gain or loss, look-through amounts and the 1.751-1(a)(3) statement. Source: 26 CFR 1.751-1 (law.cornell.edu, read 2026-12-14); reproduces Example 1 ($7,000 ordinary, $1,000 capital loss).
- Verification: `python3 -m pytest -q tests/test_section751_sale.py` (3 passed).

## 2026-12-14 - Form 8308 Part IV

- Added `taxora/form8308.py`: Part IV rows, K-1 box 20 codes AB/AC/AD, and the notice, furnishing and attachment dates from the Instructions for Form 8308 (11/2025) and the 2025 Partner's Instructions for Schedule K-1.
- Verification: `python3 -m pytest -q tests/test_form8308.py` (2 passed). Parts I-III (names, addresses, interest type boxes) are not modeled.

## 2026-12-14 - Section 736 payments

- Added `taxora/section736.py` (digest-bound): yearly 736(a)/736(b) split for fixed, non-fixed and agreed payments, with section 731 gain or loss or the 1.736-1(b)(6) election. Source: 26 CFR 1.736-1 (law.cornell.edu, read 2026-12-14); reproduces Examples 1-3.
- Verification: `python3 -m pytest -q tests/test_section736.py` (3 passed). Not covered: a fixed-payment shortfall carried forward, section 751(b), and property distributions.

## 2026-12-14 - Section 754 election statement

- Added `taxora/section754_statement.py`: the 1.754-1(b)(1) statement and its timing check. Source: 26 CFR 1.754-1 (law.cornell.edu, read 2026-12-14). Verification: `python3 -m pytest -q tests/test_section754_statement.py` (2 passed).

## 2026-12-14 - Like-kind reduction and basis adjustments under 704(c)(1)(B)

- `taxora/section737.py` now takes `like_kind_property` (26 U.S.C. 704(c)(2); 26 CFR 1.704-4(d)(3)) and reports each property's partnership basis adjustment before the distribution (1.704-4(e)). A new scope item attests that no 1.704-4(c) exception applies. Sources read 2026-12-14 at law.cornell.edu.
- Verification: `python3 -m pytest -q tests/test_section737.py` (7 passed; reproduces 1.704-4(d)(4) and (e)(4) Examples).

## 2026-12-14 - Curative allocations: catch-up and sale

- `taxora/section704c_traditional.py`: `prior_shortfall`, `catch_up_agreement`, `curative_cap` and `sale_gain_cures_depreciation` (Treas. Reg. 1.704-3(c)(3)(i)-(iii), law.cornell.edu, read 2026-12-14). Reproduces (c)(4) Example 3(ii)(C); a synthetic sale case checks curative gain for current and prior shortfalls.
- Verification: `python3 -m pytest -q tests/test_section704c_traditional.py` (14 passed). Wired into the allocation workpaper as optional `curative_terms` (`python3 -m pytest -q tests/test_partnership_section704c.py`, 8 passed).

## 2026-12-14 - Bonus depreciation on a 743(b) increase

- `taxora/section743b_recovery.py`: recovery method `macrs_gds_with_bonus` with the 1.168(k)-2(b)(3)(iv)(D) conditions as reviewed attestations, the 2025 rate by transfer date, the transitional 40%/60% election and the class election out; MACRS covers the rest. Source: 26 CFR 1.168(k)-2 (law.cornell.edu, read 2026-12-14).
- Verification: `python3 -m pytest -q tests/test_section743b_recovery.py` (7 passed).

## 2026-12-14 - 743(b) increase on remedial-method property

- `taxora/section743b_recovery.py`: recovery method `remedial_704c` (26 CFR 1.743-1(j)(4)(i)(B)(2), read 2026-12-14), using (j)(4)(i)(C) Example 2's $320,000 adjustment; the yearly recovery ratio is a reviewed input.
- Verification: `python3 -m pytest -q tests/test_section743b_recovery.py` (8 passed).

## 2026-12-14 - Schedule A (Form 8804)

- Added `taxora/form8804_schedule_a.py` (digest-bound): the 2025 underpayment penalty for estimated section 1446 tax, lines 1-13 and 44-65. Sources: f8804sa--2025.pdf and i8804sa--2025.pdf (irs.gov, read 2026-12-14). Part VII is cross-checked against Part III line 12.
- Verification: `python3 -m pytest -q tests/test_form8804_schedule_a.py` (8 passed). Part V/VI annualized lines 30-43 are in `annualized`; Part IV (adjusted seasonal) is not computed and its line 43 is a reviewed entry.

## 2026-12-14 - Form 7004 application

- Added `taxora/form7004.py` (digest-bound): lines 1-8 and the due and extended dates. Sources: IRS draft f7004 (Rev. December 2025) and the Instructions for Form 7004 (12/2025), read 2026-12-14. Verification: `python3 -m pytest -q tests/test_form7004.py` (4 passed).

## 2026-12-14 - ECTI allocable to foreign partners

- Added `taxora/form8804_ecti.py` (digest-bound): 26 CFR 1.1446-2 and 1.1446-3(a)(2) (law.cornell.edu, read 2026-12-14), feeding `taxora/form8804.py`. Verification: `python3 -m pytest -q tests/test_form8804_ecti.py` (4 passed; Examples 1-3 of 1.1446-2(b)(5)).

## 2026-12-14 - Form 8805 statements

- Added `taxora/form8805_print.py` with 2 tests: Form 8805 (Rev. November 2019) statements built from a `form8804` result and reviewed identity details. Line 9 is ECTI before state and local and Form 8804-C reductions, line 10 is the partner's credit, line 7 stays blank when line 6 is SAME, Schedule T is only for trust or estate partners and cannot exceed lines 9 and 10.
- Verified: `python3 -m pytest -q tests/test_form8805_print.py` (2 passed).

## 2026-12-14 - Form 8804-C certificates

- Added `taxora/form8804c.py` with 5 tests from 26 CFR 1.1446-6: the 90% state and local reduction, certified deductions and losses with the net operating loss limit, the received-date rule, partial consideration, the $1,000 rule, reviewed splits by rate category, and output used directly by `form8804`.
- Verified: `python3 -m pytest -q tests/test_form8804c.py` (5 passed).
- Section 1446 installments now take the `form8804c` reductions per installment, subtracted at their full amount from annualized ECTI (1.1446-6(e) Example 4), and the $1,000 rule; `tests/test_form1446_installments.py` 4 passed.

## 2026-12-14 - Special allocations under interim closing

- `taxora/partnership_workpapers.py`: optional `special_allocations` on the interim closing schema with `INTERIM_SPECIAL_SCOPE`; each segment's closed-books items in a named box follow that segment's agreed units, only among partners holding an interest then (section 706(d)); combined with extraordinary items it is refused.
- Verified: `tests/test_partnership_interim_special.py` (2 passed); partnership, 704(c) and K-1 tests 311 passed, 1 failing only for the D: drive instructions PDF.

## 2026-12-14 - Extraordinary items with special allocations

- `taxora/partnership_workpapers.py`: under the proration method, extraordinary items and special allocations may be used together (`VARYING_EI_SPECIAL_SCOPE`). An item in a specially allocated box follows that interest period's agreed ratio (1.706-4(e)(1), interests "in the partnership item"); other boxes keep the holdings on the item's date. Under interim closing the pairing is still refused.
- Verified: `tests/test_partnership_extraordinary_special.py` (1 passed, figures checked by hand); partnership, 704(c) and K-1 tests pass apart from the D: drive PDF check.

## 2026-12-14 - Section 704(c) with special allocations

- `taxora/partnership_workpapers.py`: the fixed schema accepts `section_704c_properties` and `special_allocations` together (`SPECIAL_704C_SCOPE`). Book shares for the 704(c) computation follow the box 1 special ratio; a sale is refused unless its gain box shares that ratio.
- Verified: `tests/test_partnership_special_704c.py` (2 passed, figures checked by hand); partnership, 704(c) and K-1 tests 314 passed, 1 failing only for the D: drive PDF.

## 2026-12-14 - Section 704(c) with varying interests

- `taxora/partnership_workpapers.py`: the proration schema accepts `section_704c_properties` (`VARYING_704C_SCOPE`); book shares for the ceiling rule are the day-weighted interests, and a contributor who does not hold an interest in every period is refused.
- Verified: `tests/test_partnership_varying_704c.py` (2 passed, ceiling-rule split checked by hand).
- Form 8804: optional `de_minimis_certificate` per partner leaves that partner out of line 4 and gives -0- on Form 8805 line 10, with a review note to attach the Form 8804-C (Instructions for Forms 8804, 8805 and 8813). `form8804c` now says the category split follows the section 1(h) netting rules and Notice 97-59. Verified: 27 section 1446 tests passed.
- `form8804c`: reviewed choice to apply state and local and certified deductions in the 26 U.S.C. 1(h)(1) order (ordinary, unrecaptured section 1250, 28% rate, adjusted net capital gain) when no capital losses are certified, as the Form 8804 instructions direct for lines 4c-4s. Verified: `tests/test_form8804c.py` 6 passed.

## 2026-12-14 - Section 731(c) marketable securities

- Added `taxora/section731c.py` with 4 tests from Treas. Reg. 1.731-2 (T.D. 8707): amount treated as money after the net-gain reduction, the section 731(c) share of 731(a) gain, basis of distributed securities (section 732 basis plus that gain by appreciation), outside basis under section 733 without it, and the (d)(1) exceptions. Examples 1-3 reproduced.
- Verified: `python3 -m pytest -q tests/test_section731c.py` (4 passed).

## 2026-12-14 - Section 732(d) special basis for a transferee

- `taxora/partnership_distribution.py`: optional `section_732d` block (election within 2 years of the transfer with no section 754 election, or mandatory when all three 1.732-1(d)(4) conditions held). Each listed asset's reviewed special adjustment is added to the partnership's basis before the 732(a)-(c) rules; Form 7217 column (b) and line 3 include it and column (c)(i) is checked. Like-property carryover (1.732-1(d)(1)(v)) is refused, and the section 734(b) inputs are withheld with a review note.
- Audited the Form 8804 Schedule A Part VII payment application and Parts V-VI; no errors found.
- Verified: `tests/test_partnership_distribution_732d.py` (6 passed; 1.732-1(d)(1)(vi) example: inventory 4,000, X 5,111.11, Y 6,388.89) and `tests/test_partnership_distribution.py` (9 passed).

## 2026-12-14 - Imputed underpayment (section 6225)

- Added `taxora/imputed_underpayment.py` from 26 CFR 301.6225-1 (read at law.cornell.edu): groupings, subgroupings, netting within a subgroup, the highest-rate multiplication, credit-grouping additions and subtractions, creditable foreign tax expenditures, adjustments that do not result in an imputed underpayment, and the (f)(3) chapter 1 net negative rule. A rate other than 37% for 2018-2025 gets a review note.
- Verified: `tests/test_imputed_underpayment.py` (9 passed; 301.6225-1(h) Examples 1-4, 8, 9, 12-15 at the examples' 40% rate).
- Added `taxora/form8986.py` (Instructions for Form 8986, read 2026-12-14): Part II items D-G and each partner's Part V columns (d), (f), (g), (h), with the partners' shares tied to the partnership's adjustment by line and code, the 60-day section 6226 deadline, and the AAR note. Verified: `tests/test_form8986.py` (3 passed).
- Added `taxora/form8082_aar.py` (Instructions for Form 8082 (10/2025)): BBA AAR items B, C1, C2, E, Part II pages, the payment schedule to Form 1065 line 26 and the AAR filing window. Verified: `tests/test_form8082_aar.py` (4 passed).
- Added `form8986.form8985`: Form 8985 Part I items C and E, Part II items D-G and Part IV totals by K-1 line and code (Instructions for Form 8985 and 8985-V). Verified: `tests/test_form8986.py` (4 passed).

## 2026-12-14 - Form 4562 Part V Section A

- `taxora/form4562_listed_property.py`: `section_a` figures columns (c)-(i) and lines 25-29 for 2025 listed property (Instructions for Form 4562 (2025) Part V, read 2026-12-14; Rev. Proc. 2025-16 Tables 1 and 2). `part_v_totals` now adds line 25 into line 28 as the printed line says.
- Verified: `tests/test_form4562_part_v.py` (11 passed; the instructions' 60% truck limit of $7,320 reproduced).
- `taxora/imputed_underpayment.py`: optional `modifications` (26 CFR 301.6225-2(d)(2)-(4)): amended-return and tax-exempt amounts leave the total netted partnership adjustment; rate modification at 21% (C corporations) or 20% (individuals' capital gain and qualified dividends). Form 8082 item E and the Form 8980 attachment follow from it. Verified: `tests/test_imputed_underpayment.py` 13 passed (301.6225-2(f) Examples 2-4, 6), `tests/test_form8082_aar.py` 5 passed.

## 2026-12-14 - Form 8978 for push-out partners

- `taxora/form8978.py`: Form 8978 (Rev. January 2023) Parts I-III and Schedule A from the Instructions for Form 8978 (Rev. December 2024, read 2026-12-14). Reporting year must include the Form 8986 furnishing date; columns run from the first affected year and end before the reporting year; lines 5 and 11 accept a statement figure only when it differs from the arithmetic; no interest on a line 13 decrease; penalties and interest need statement ids. `schedule_a_rows` builds Schedule A from a `form8986.statements` result using column (g); the instructions name column (h), which on the December 2024 Form 8986 is the corrected total, so this is flagged in the review notes.
- Verified: `tests/test_form8978.py` (6 passed; Examples 3 and 4 reproduced), with `tests/test_form8986.py` 10 passed together.

## 2026-12-14 - Property distributions on the partner basis worksheet

- `taxora/partnership_workpapers.py`: optional `property_distributions` on every allocation schema (the cash-only scope key is swapped for `PROPERTY_SCOPE_KEY`), listed per partner; `basis` then fills worksheet lines 8c, 8d, 10 and 11a (captions read from i1065sk1--2025.pdf on 2026-12-14) with each property at the partnership's adjusted basis limited by section 732(a)(2) after actual and deemed money; property never creates line 11b gain; several properties over the limit are refused toward the 732(c) workpaper. Box 19 code C and Schedule K line 19b stay open.
- Verified: `tests/test_partnership_property_distributions.py` 6 passed; partnership/basis/1065/linked selection 432 passed, with only the three D: drive source-hash tests failing as before.

## 2026-12-14 - Daily compounded underpayment interest

- `taxora/irs_interest.py`: interest under sections 6601, 6621 and 6622 from reviewed quarterly rates (Rev. Rul. 2025-07 read 2026-12-14 for the daily compounding and its factor tables), with amounts due and payments by date and a segment list. The 366-day factor for leap-year days is Taxora's reading and is flagged.
- Verified: `tests/test_irs_interest.py` 5 passed (table factors for 1 and 2 days at 0.5% reproduced; quarter, year and payment cases checked against the formula).

## 2026-12-14 - Section 732(d) like property

- `taxora/partnership_distribution.py`: `distributed_property_is_the_adjusted_property` now also takes `like_property_with_relinquished_interest` (26 CFR 1.732-1(d)(1)(v), read 2026-12-14): the special adjustment applies to the like property received, with a review note on the likeness and the relinquished interest.
- Verified: `tests/test_partnership_distribution_732d.py` and `tests/test_partnership_distribution.py` 16 passed.

## 2026-12-14 - Batch audit after the BBA, 8978, distribution and interest work

- Full suite: 2,734 passed, 15 skipped, 40 failed. Every failure is environmental: the D: drive reference PDFs and source hashes, the missing `.artifacts` folder used by the return store and migration tests, and `tkinter` for the desktop viewer. None touches the modules added in this batch.
- Spot checks against the sources: Form 8978 Schedule A uses Form 8986 column (g) (Example 4 only works that way); the 732(a)(2) limit and money-first order on the basis worksheet; the daily compound factor matches the Rev. Rul. 2025-07 table; the 1.732-1(d)(1)(v) like-property rule needs the relinquishment.

## 2026-12-14 - Core first: one partnership return path

- Change of approach (Alex): core items first. Checked whether a simple partnership and a simple HOA reach a finished printed return; the gap list is in `CORE_GAPS.md`.
- `taxora/form1065_return.py` (`build`): page 1, page 1 lines 24-32a, the reviewed allocation (same line 23 and partners as header item I), Schedule K from the allocation's figures on printed line numbers, one K-1 per partner, Schedule B, the Analysis of Net Income (Loss), Schedules L, M-1 and M-2 (with the L line 21 to M-2 ties) and the package. What it can't finish yet is listed as open items; `can_file` stays False.
- `tax_and_payment` in `taxora/form1065_chain_print.py`: line 28 and lines 31/32a from the printed line text; nonzero lines 24-27 and 29 refused until their forms are joined.
- K-1 boxes with nothing to report can be marked reviewed "none" (`none_reported`).
- 10 tests in `tests/test_form1065_return.py`; existing 1065 print, chain and package tests still pass.
- Section 199A in the return path: optional `section_199a` (the reviewed box 20 code Z statement workpaper); the K-1s print box 20 code Z as STMT and each partner's statement is printed after the set. With it, the simple limited-partner case reaches a complete set with no open items (`ready_for_review` True, `can_file` still False). 12 tests in `tests/test_form1065_return.py`.
- K-1 Parts I and II in the return path: optional `k1_parts` runs `taxora/k1_parts_1_2.py` and adds items M and N (2025 wording from the IRS ATS copy); item A must be the header EIN, item K1 must equal the allocation's opening and closing liability shares, and the ending capital used for item J must be item L's. Items M Yes, N nonzero and K3 are left as open items. 18 tests across `tests/test_form1065_return.py` and `tests/test_k1_parts_1_2.py`.
- Paused: self-employment (Schedule K 14a worksheet) — the 2025 Instructions for Form 1065 section is beyond the readable part of the IRS page from this copy.
- `--form1065-return REVIEWED_JSON --review-digest DIGEST` prints the assembled set and its gates (complete, ready for review, can file: no, open items). Synthetic example `examples/1065-return-2025-synthetic.json` reaches complete and ready for review.
- Schedules K-2/K-3 domestic filing exception in the return path (optional `k2k3_exception`): when met, Schedule K line 16b is checked and K-1 box 16 is "none"; otherwise K-2/K-3 stay open. The package now prints Schedule K lines 16a and 16b. 16 tests in `tests/test_form1065_return.py`.
- HOA from data to a printed return here: the checks in `taxora/hoa_pdf.py` moved into `prepare` (eligibility, section 528 qualification, the calculation, Schedule D, Forms 4562 and 4797, statements, payments, identity), so they run without the pinned IRS PDF. `review_text` prints lines 1-25 with gates; `--hoa-return INPUT_JSON` prints it. The PDF export runs the same `prepare`. 5 tests in `tests/test_hoa_return.py`; the PDF tests still need the pinned form on Alex's computer.
- Audit of the core batch: the return path now also flags item F against Schedule L line 14 column (d), Schedule M-2 line 3 against Schedule M-1 line 9 and Schedule M-2 line 9 against the total of the partners' item L ending capital (both as kept from the 2025 instructions in `taxora/form1065_schedules.py`; an earlier unsourced books-income tie was replaced; item F's instruction text was read from the IRS PDF), and a missing item L when K-1 Parts I and II are given (Schedule M-1 line 9 to the Analysis line 1 was already enforced by the package). Full suite: 2755+ passed; the 40 failures are the same before and after and come from the D: drive reference PDFs, tkinter and the missing local .artifacts folder.
- Self-employment in the return path: optional `self_employment` takes the preparer's reviewed K-1 box 14 codes A-C per partner (not computed; the 2025 line 14a worksheet is still unreadable here). Schedule K lines 14a-14c are their totals and must not also be given in `schedule_k_other_lines`; a review note says they were entered. A simple general partnership now reaches complete and ready for review. It stays open without it when there are individual general partners or guaranteed payments. 19 tests in `tests/test_form1065_return.py`.
- HOA text copy: lines 23a-23f, backup withholding and the line 26 split (same checks as the PDF's `refund_fields`; bank details are not printed). An overpayment without a line 26 split is an open item and `--hoa-return` lists open items. 6 tests in `tests/test_hoa_return.py`.
- New `KNOWN_ISSUES.md` (Alex asked that every open issue be noted): one running list of rules left open because the IRS text was unreadable here, hand-entered amounts, refused cases, environment-only test failures, uncollected test modules, the three tests changed in the codex merge, and why neither return can be filed yet; each with why it is open and what closes it.
- Return path attachments: optional `form8825` and `schedule_d` (reviewed workpaper and digest) and `schedule_b1`/`schedule_b2` go to the package, which ties Form 8825 line 23 to Schedule K line 2, Schedule D to lines 8 and 9a, and B-1/B-2 to Schedule B. A rental or capital-gain partnership can now finish. 22 tests in `tests/test_form1065_return.py`. New known issue: lines 9b/9c are not carried by the allocation.
- Page 1 support in the return path: new `taxora/form1065_other_deductions.py` (reviewed line 21 statement, printed after the set) and optional `depreciation` (Form 4562 from `taxora/corporate_4562.py` tied to line 16a, or a reviewed "not required"). Without them a nonzero line 21 or 16a is an open item. Partnership section 179 on Form 4562 is refused (it belongs on Schedule K line 12). 24 tests in `tests/test_form1065_return.py`; the synthetic example now carries its line 21 statement.
- Partnership section 179: 2025 Instructions for Form 4562, line 22 (read from irs.gov 2026-12-14): "A partnership or S corporation does not include any section 179 expense deduction (line 12) on this line". The return path now takes line 22 less line 12 for page 1 line 16a and requires Schedule K line 12 to equal Form 4562 line 12; a nonzero line 12 without the Form 4562 is an open item. Line 11 for partnerships (smaller of line 5 or the partnership's active trade or business section 702(a) items) is the reviewed `active_income`. 25 tests.
- Schedule K lines 9b/9c in the return path: optional `capital_gain_detail` takes the preparer's reviewed per-partner amounts (not computed); Schedule K takes their totals, the K-1s print them and a review note says they were entered. 26 tests.
- HOA text copy attachments: `review_text` now prints the line 7 and line 15 statements and a summary line for each attached Form 4562 (line 22 to line 14), Form 4797 (Part II line 17 to line 6) and Schedule D (line 18 to line 5); the checks are the same `prepare` checks as the PDF. Tests in `tests/test_hoa_return.py` (8 pass). The pdf-based HOA tests still fail here only for lack of the D: drive PDFs, same count as before.
- Audit of this session's partnership and HOA work: the section 179, Form 4562, line 21, 8825/Schedule D/B-1/B-2, self-employment and 9b/9c pieces were reread against their sources; no rule changes. Two findings: (1) Schedule K line 20a/20b investment income was silently zero for a partnership with interest income, so the return path now takes preparer-entered box 20 codes A/B (`investment_income`) and stays open without them when Schedule K lines 5, 6a or 7 are not zero (the line 20a rules aren't readable here); (2) the Schedule M-2 line 9 = item L tie could not be reread here (IRS's 2025 ATS scenario 3 agrees with it). Both, and the unrun IRS ATS test returns, are in KNOWN_ISSUES.md. 29 return-path tests pass.
- Schedule K line 17a in the return path: optional `amt_depreciation` takes the preparer's reviewed K-1 box 17 code A per partner (signed; not computed); without it a nonzero page 1 line 16a leaves the return open. Tests in `tests/test_form1065_return.py` (31 pass). Noted in KNOWN_ISSUES.md.
- Bug fix, Form 4797 on pass-through returns: `taxora/form4797.form4797(..., pass_through=True)` skips lines 8, 9, 11 and 12 as the 2025 Form 4797 line 7 says for partnerships and S corporations (line 8 and 18a refused), so a section 1231 gain or loss no longer lands on Form 1065 page 1 line 6 or Form 1120-S line 4. Both chains use it. The Form 1065 return path ties Schedule K line 10 to Form 4797 line 7 and leaves a nonzero line 10 open without Form 4797. Tests updated and added (full suite: 2776 passed, the same 40 environment-only failures).
- 2026-12-14: Form 1065 self-employment worksheet (2025 i1065 pp. 44-45, read from the full PDF now
  that irs.gov is reachable) in `taxora/partnership_self_employment.py`, wired into the return path
  as optional `self_employment_worksheet`; it fills Schedule K 14a-14c and K-1 box 14 and prints
  the worksheet. 10 new tests; tests/test_form1065_return.py and the new file pass (39).
- 2026-12-14: Schedule K line 19a now includes K-1 box 19 code D (2025 i1065 p. 50: line 19a
  combines codes A, D and F). Page 1 line 4 rule read from the full instructions; the existing
  line 4 workpaper matches it, and routing PTP/portfolio/rental amounts stays listed in
  KNOWN_ISSUES. 1 new test.
- 2026-12-14: Schedule K line 20a/20b computed (2025 i1065 p. 51): code A is each partner's share
  of lines 5, 6a and 7, code B zero while lines 11 and 13e must be zero; an entered
  investment_income must agree. M-2 line 9 tie and the line 6c text checked against the full
  instructions; KNOWN_ISSUES updated.
- 2026-12-14: Reference PDFs now resolve through `taxora/reference_files.py` (TAXORA_REFERENCES,
  D: drive, or the gitignored `references/` folder). With the IRS PDFs downloaded from irs.gov
  (all matching their pins), the full suite here is 2813 passed, 6 failed (tkinter only), down
  from 40 failed; the HOA PDF tests now run against the official Form 1120-H here too.
- 2026-12-14: `taxora/form1065_pdf.py` and `--form1065-pdf` fill the pinned official 2025 Form 1065
  (page 1, Schedule K, Analysis, L, M-1, M-2) and one Schedule K-1 per partner (Parts I-III)
  from the built return, flattened and marked draft; `build()` now returns the form models under
  "forms". 7 new tests read the printed text back from the filled pages. Schedule B and the
  preparer block are listed in KNOWN_ISSUES.
- 2026-12-14: Checked the Form 1065 return path against IRS ATS scenario 2 (Jennings Boats LLC).
  `tests/test_form1065_ats.py` (4 tests) builds it from entered data; page 1, Schedule K lines 1
  and 19a, the Analysis, M-1 and each K-1's box 1, 19A and item L match the IRS copy. The
  scenario's own M-2 doesn't tie to its L or item L, and the gates flag that. New known issues:
  27 (other scenarios), 28 (whole-dollar rounding for e-file).
- 2026-12-14 audit of this session's additions (self-employment worksheet, K 19a code D,
  K 20a/20b, reference paths, Form 1065/K-1 PDFs) against i1065 pp. 44-45, 50-51 and a filled
  scenario 2 PDF: no code changes needed. One open question noted (known issue 29, partnership
  partners on the self-employment worksheet).
- 2026-12-14: Schedule B question 13b now follows the final 2025 form (reserved; the ATS draft
  asked for Form 8964 counts). Added the Designation of Partnership Representative: when question
  33 is No, schedule_b.partnership_representative (name, U.S. address, phone, and a designated
  individual for an entity PR) is checked, and its absence is an open item (i1065 p. 29).
- 2026-12-14: The Form 1065 PDF now fills Schedule B (pages 2-4) and the Designation of
  Partnership Representative from the built return; checked by reading the filled pages back
  (tests/test_form1065_pdf.py, 9 tests).
- 2026-12-14: The Form 1065 PDF now ends with statement pages: page 1 line 21 other deductions,
  Schedule B 3a/3b rows past five, and K-1 coded-box overflow (tests/test_form1065_pdf.py, 11).
- 2026-12-14: Each partner's Schedule K-1 in the PDF is now followed by that partner's statements
  (box 20 code Z Section 199A information and coded-box overflow).

- 2026-12-14: Paid preparer block on Form 1065 page 1. New `taxora/form1065_preparer.py`
  validates the `preparer` input (paid preparer name, PTIN, self-employed box, firm name and EIN,
  address, phone, or none when self-prepared, plus the may-the-IRS-discuss answer); the return
  lists it as an open item when missing, and `form1065_pdf.py` fills the block. Signatures and
  dates stay for the signers. Suite: 2836 passed, 6 failed (tkinter only), 15 skipped.

- 2026-12-14: Whole-dollar printing for Form 1065. `"whole_dollars": true` rounds every printed
  amount half up (i1065 "Rounding Off to Whole Dollars"), and `form1065_pdf.whole_dollar_k1s`
  spreads each K-1 line's rounding so the partners still add up. IRS ATS scenario 2's K-1 box 1
  now matches the IRS copy to the dollar. KNOWN_ISSUES 28 narrowed to the 199A statement text and
  the MeF schema check.

- 2026-12-14: Form 1120-H checked against IRS ATS scenario 10 (Lurker Oaks HOA, IRS test data):
  lines 8 through 25 match (`tests/test_form1120h_ats.py`); the review path refuses the scenario
  on qualification because its items B to D are blank. The HOA text copy now prints the 2025
  form's own captions for lines 23a-23f (KNOWN_ISSUES 13 closed). Rates (30%, 32% timeshare),
  the $100 specific deduction, the line 20 floor at zero and the 60%/90% tests were re-read in
  i1120h--2025 and agree with the code.

- 2026-12-14: IRS ATS scenario 3 (Eastland Quarries) runs through the core Form 1065 path:
  page 1 with Form 1125-A, Form 4797 and the line 7 and 21 statements, Schedule K, the Analysis
  and the whole-dollar K-1s match. Fixed a bug it found: K line 20a / box 20 code A was forced to
  equal the partners' share of lines 5, 6a and 7; the instructions allow less, so an entered
  amount from zero up to that share is now accepted. Gaps it shows are in KNOWN_ISSUES 27.

- 2026-12-17: Schedule K lines 17b-17f (AMT adjusted gain or loss, depletion, oil and gas gross
  income and deductions, other AMT items) can now be entered per partner as reviewed amounts
  (`amt_items`). Line 17f needs the item type; the K-1 shows code F* and both Form 1065 and each
  K-1 get a statement with the type, as i1065 lines 17f says. IRS ATS scenario 3 now also checks
  Schedule K lines 17a, 17b, 17c and 17f. Taxora still does not compute AMT amounts.

- 2026-12-17: Audit of the 2026-12-14 to 12-17 batch (preparer block, whole dollars, line 20a,
  AMT items, HOA captions) against i1065/i1120h 2025. Fixes: the line 20a review note now says
  when the amount was entered; nonzero Schedule K lines 17d/17e are refused because their oil
  and gas / geothermal statement isn't built (i1065 lines 17d-17e). New KNOWN_ISSUES 31-33
  (17d/17e statement, item L footing after rounding, e-file needs an IRS developer setup).
- 2026-12-15: Added `taxora/hoa_passive_8810.py` for the Form 8810 corporate passive-credit
  limit used by eligible 1120-H filers. It computes the tax attributable to passive and active
  income, Form 8810 lines 5a-9, and the credit allowed/unallowed totals from reviewed workpaper
  amounts. Hand traces: $10,000 residential taxable income with $4,000 net passive income yields
  $1,200 tax attributable; with $3,000 net active income and $200 nonpassive credits, line 7 is
  $1,900; $1,500 passive credits against $1,200 line 7 yields $300 unallowed and $1,200 allowed.
  Entire-disposition loss adjustment, including the 2025 closely held corporation line 7 zero rule when the loss equals or exceeds net income on line 3, and the 32% timeshare tax rate are covered. Form and
  instructions are pinned at `f8810--2025.pdf` SHA-256
  `54c7216971125a9108298f5ac6d6cc5ee438593471c33a3e01ac25a5d1bc0c98` and `i8810--2025.pdf`
  SHA-256 `f96c40cfc833011eff70802e9caa7917f648221ecdbd4a04aa97584794d7d8f1` (archived IRS 2025 instructions; the prior current-year URL had advanced to 2026).
  Verification: `python -m pytest tests/test_hoa_passive_8810.py tests/test_source_pins_business.py
  tests/test_hoa_3800.py tests/test_hoa_pdf.py tests/test_hoa_saved.py -q`: 45 passed, 28
  subtests passed. This is a calculation primitive only:
  association eligibility, activity income computation, per-activity credit allocation,
  Form 8810 printing, and integration into HOA Form 3800 remain open. Keep checklist 3.5 PARTIAL.
- Form 1118 follow-up review: corrected the foreign-branch category code to the official `FB` and added malformed-code and line 9 cap regressions against the printed form. Verification: `python -m pytest tests/test_form1118.py tests/test_source_registry.py -q` — 24 passed, 140 subtests passed.
- HOA assessed-penalty interest: added an optional calculation for section 6651(a)(2) late-payment penalties, using the actual reviewed IRS notice deadline, penalty-specific allocated payments, and reviewed quarterly interest rates. It follows section 6601(e)(2)'s notice grace period; section 6651(a)(1) late-filing additions are excluded. General payment allocation ordering remains open. Sources: 26 U.S.C. §§6601(a), 6601(e)(2), 6651(a)(1)-(2); 26 C.F.R. §301.6601-1(f). Verification: `python -m pytest tests/test_hoa_penalties.py -q` — 14 passed, 2 subtests passed.
- HOA Form 4136 aviation gasoline: implemented 2025 line 2b for reviewed qualifying types 1/2/9/10/11/13/14/15 at $0.193 per gallon; the engine reconciles the credit to HOA line 23e, prints the type/gallons/cost/credit on Form 4136 and each activity Schedule A, and preserves review through the HOA editor and save/reopen. Other aviation-gasoline lines and other Form 4136 fuels remain incomplete. Sources: pinned f4136--2025.pdf p. 1 and i4136--2025.pdf p. 3. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py -q` — 54 passed, 6 subtests passed.
- HOA Form 4136 follow-up: added exported aviation gasoline line 2c at $0.194 per gallon for type 3, requiring reviewed export proof. Rechecked line 2b PDF field mapping and corrected gallons to the actual qualified-gallons fields on Form 4136 and Schedule A (not the narrow rate field). Both aviation claim lines reconcile into line 23e, print and persist through editor/save/reopen. Remaining aviation line 2a/d and other Form 4136 fuels are open. Sources: pinned f4136--2025.pdf p. 1 and i4136--2025.pdf pp. 2-3. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py -q` — 56 passed, 6 subtests passed.
- HOA Form 4136 aviation line 2d: implemented foreign-trade LUST tax at $0.001 per gallon, with explicit reviewed foreign-trade and tax-paid attestation. Amount reconciles to HOA line 23e and prints in the official line 2d fields on Form 4136 and each activity Schedule A; it survives the editor and save/reopen. Remaining: line 2a and other fuel types. Sources: pinned f4136--2025.pdf p. 1, i4136--2025.pdf p. 3. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py -q` — 59 passed, 6 subtests passed.
- HOA Form 4136 aviation line 2a: added the 2025 commercial-aviation gasoline credit at $0.15 per gallon for use other than foreign trade. Reviewed commercial-use eligibility, line 23e reconciliation, official Form 4136/Schedule A fields and save/reopen/editor paths are covered. The aviation lines 2a-2d are now supported; other Form 4136 fuel types remain open. Sources: pinned f4136--2025.pdf p. 1 and i4136--2025.pdf p. 3. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py -q` — 60 passed, 6 subtests passed.
- HOA Form 4136 exports: added type 3 gasoline line 1d at $0.184/gallon and undyed diesel line 3e at $0.244/gallon. Both require reviewed proof of exportation, reconcile to line 23e, populate the official main-form and activity Schedule A fields, and survive review save/reopen. Other Form 4136 fuel categories remain open. Sources: pinned f4136--2025.pdf p. 1 and i4136--2025.pdf pp. 2-4. Verification: `python -m pytest tests/test_hoa_4136.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py -q` — 61 passed, 8 subtests passed.
- Form 8810 suspended-loss handoff: Worksheet 4 now yields a reviewed next-year package, keyed by activity and Worksheet 1 return line, included in the text preview and printed in the HOA review PDF. A matching 2024 package imports into 2025 reviewed activities; wrong tax years, unmatched activities, unreconciled amounts and pre-existing balances are rejected. This does not make 2026 calculation available; the 1120-H engine is still pinned to 2025. Sources: pinned 2025 Form 8810 and Instructions, especially i8810 pp. 9-11 (Worksheets 2-4). Verification: `python -m pytest tests/test_hoa_passive_8810.py tests/test_hoa_pdf.py tests/test_hoa_saved.py tests/test_hoa_3800.py tests/test_source_pins_business.py -q` — 70 passed, 28 subtests passed.
- Form 1118 Schedule A ordinary rows now compute columns 12, 13(k), 14-17 from reviewed source/country income, allocable deductions, apportioned deductions and NOL; the calculator requires each Schedule A category line 17 to tie to Schedule B, and the PDF/text review show the row details. Reviewed Schedule A input persists through HOA save/reopen. This is not the full Schedule A/Schedule H/J calculation: special aggregation, allocation/apportionment, and Schedule J loss treatments remain unsupported. Sources: pinned f1118--2025.pdf p. 1 and i1118--2025.pdf pp. 9-12. Verification: `python -m pytest tests/test_form1118_schedule_a.py tests/test_form1118.py tests/test_hoa_pdf.py tests/test_hoa_saved.py tests/test_hoa_3800.py tests/test_source_pins_business.py -q` — 66 passed, 25 subtests passed.
- Form 1118 Schedule K for 2025 now reconciles reviewed line 8 carryover vintages, applies source-backed balance adjustments, uses oldest carryovers first against excess limitation, expires the tenth preceding year after use, computes this year's excess tax, and calculates a reviewed one-year carryback bounded by prior-year excess limitation. Schedule K line 4 ties to Schedule B line 5. The HOA PDF prints the vintage ledger, and the preview exposes line 8 as a structured next-year package. Incoming carrybacks from a later year and automatic 2026 import remain open. For nonzero carryforward categories, the HOA PDF now attaches both flattened pages of the pinned official Schedule K with vintage balances, current excess taxes, carryback and ending totals; zero-balance schedules are omitted. Lines 2a, 2b and up to five separately described line 2c-g adjustments are now mapped to their vintage columns. Line 8 vintage amounts are preserved in the official schedule where fillable and in a separate reviewed continuation for a complete origin-year reconciliation. Sources: pinned Schedule K and instructions, Rev. Dec. 2018, plus 2025 Form 1118 instructions. Verification: `python -m pytest tests/test_form1118_schedule_k.py tests/test_form1118.py tests/test_hoa_pdf.py tests/test_hoa_saved.py tests/test_hoa_3800.py tests/test_source_registry.py tests/test_source_pins_business.py -q` — 83 passed, 172 subtests passed; `git diff --check` clean.
- HOA Form 3800 Part IV/VI carryover review now accepts reviewed prior-year line, year, EIN, source-item count, and passive-before/after amounts; maps the form columns and year/EIN continuation rows, selects the largest source EIN for the summary row, applies carryovers oldest-first against reviewed class limits, and includes validated credit-history statements in the packet. The editor carries these fields through saved review. This uses reviewed passive-after values; it does not compute prior-year passive limitations, and carrybacks, transfers and related special rules remain open. Sources: pinned f3800--2025.pdf pp. 5–7, 9 and i3800--2025.pdf pp. 11–13. Verification: `python -m pytest tests/test_hoa_3800.py tests/test_form3800_part3_carryforward.py tests/test_hoa_screen_ui.py tests/test_hoa_pdf.py tests/test_hoa_saved.py tests/test_source_pins_business.py -q` — 99 passed, 28 subtests passed; `python -m compileall -q taxora tests` and `git diff --check` clean. Checklist 3.5 remains PARTIAL.
- HOA passive-credit vintage integration: prior-year Form 8810 credits now require the originating Form 3800 Part IV line, retain that line through the reviewed carryforward bundle, and flow from Worksheet 6 into Part IV columns (d)/(e). Current-year allowed passive credits remain in Part III; the gate reconciles each separately and Form 3800 applies prior carryovers before current credits, preventing duplicate claims. The Part IV column (c) source EIN/count are preserved when a single reviewed source is provided; ambiguous multi-entity vintages do not infer an EIN. Sources: pinned f3800--2025.pdf pp. 1, 5–7 and i3800--2025.pdf pp. 11–13; pinned 2025 Form 8810/Instructions Worksheet 6. Verification: `python -m pytest tests/test_hoa_passive_8810.py tests/test_hoa_pdf.py tests/test_hoa_3800.py tests/test_form3800_part3_carryforward.py tests/test_hoa_saved.py tests/test_hoa_screen_ui.py tests/test_source_pins_business.py -q` — 121 passed, 31 subtests passed. Form 3800 carryforward history statements for automatically imported Form 8810 vintages and broader credits remain open; checklist 3.5 remains PARTIAL.
- Form 3800 carryforward history is now preserved with Form 8810 passive-credit vintages through Worksheet 6 and attached as the required IRS history statement when supplied. The ledger carries the original credit, annual allowed amounts, and the reviewed changed-from-original flag; its total must reconcile to the entering carryover balance. Same-line/year passive vintages aggregate for Part IV while retaining separate source histories. Missing or inconsistent history remains an explicit open item. Verification: focused HOA credit/source/save/UI suite — 122 passed, 31 subtests passed; `python -m compileall -q taxora tests` and `git diff --check` clean. Sources: pinned 2025 Instructions for Form 3800 pp. 11–12.

- Form 1118 Schedule H Part II asset-based noninterest deductions: added a reviewed calculator for columns (c)-(e) across PAS/GEN/FB and the U.S. residual, with separate nonfinancial/financial asset totals, tax-book/alternative-tax-book method review, statutory exclusions, section 245A asset split, Schedule A column 14 reconciliation, and an HOA PDF workpaper. Schedule A PDF puts the apportioned amount on each category Totals row, and the section 245A amount flows into Schedule B line 8b. The screen editor and save/reopen path for these inputs are not verified. Interest columns and Schedule H Parts I/III remain open; checklist 3.5 stays PARTIAL. Sources: pinned 2025 Form 1118 p. 11 and Instructions pp. 28-30. Verification: python -m pytest tests/test_form1118_schedule_h_assets.py tests/test_form1118.py tests/test_form1118_schedule_a_pdf.py tests/test_hoa_pdf.py tests/test_hoa_saved.py tests/test_source_pins_business.py -q — 58 passed, 16 subtests passed; python -m compileall -q taxora tests and git diff --check clean.

- HOA Form 1118 Schedule H Part II PDF output: added a pinned official page with fungible financial/nonfinancial interest columns (b)(iii)-(iv), noninterest columns (c)-(e), the line 4 section 245A total, and the selected asset valuation method; wired it into the HOA packet. Direct mapping checks cover official grouping and total fields plus flattened output. Fungible interest is allocated separately for financial and nonfinancial assets and flows into Schedule A; specific line 1b/c allocations remain unsupported. Source: pinned 2025 Form 1118 p. 11. Verification: tests/test_form1118_schedule_h_assets.py, tests/test_form1118_schedule_h_assets_pdf.py, tests/test_form1118.py, tests/test_form1118_schedule_a_pdf.py, tests/test_hoa_pdf.py, tests/test_hoa_saved.py, tests/test_source_pins_business.py and tests/test_source_registry.py — 77 passed, 167 subtests passed; compileall and git diff checks clean.

- Form 1118 Schedule H Part II related-party interest (line 1b): the reviewed calculator now reconciles line 1b related-party asset values by statutory/residual grouping, allocates associated interest by those asset values, excludes it from fungible line 2 interest, sends statutory non-245A allocations to Schedule A column 13(j), and includes 245A allocations in the Schedule B line 8b adjustment. The official Schedule H and Schedule A pages and HOA review summary show the computed amounts; unsupported line 1c direct-income interest still fails closed. Sources: pinned 2025 Form 1118 p. 11 and Instructions p. 29. Verification: HOA Form 1118, save/reopen, screen, Form 3800/8810, and source-pin suites - 156 passed, 179 subtests passed; compileall and git diff checks clean.

- 2026-12-17 (Claude, branch claude/taxora-progress-h51t5h): merged Alex's taxora/hoa-review-2025
  (93 commits). Fetched the IRS PDFs the merged code reads into the gitignored references folder
  (272 manifest files and 69 registry pins, every SHA-256 matched). Full suite: 3,053 passed; the
  remaining failures are the Tk desktop tests (no tkinter here) and the manifest leaving out five
  PDFs the code reads (KNOWN_ISSUES 34-35).
- Form 1120-S Schedule M-2 columns (a) and (d) derived from Schedule K
  (`taxora/form1120s_m2_derive.py`, 17 tests): the 2025 instructions' AAA ordering (income, then
  decreases with any net negative adjustment held back, distributions not below zero, then the
  adjustment), the OAA from tax-exempt income less related expenses, distributions left over
  kept off M-2, and itemized line 3/5 statements. Hand-checked against the Schedule M-2
  Worksheet example (i1120s--2025.pdf pp. 50-51) and IRS ATS 1120-S scenario 5 (its line 3
  disagrees with its own Schedule K by 50; KNOWN_ISSUES 36).
- Form 1120-S return set from entered data (`taxora/form1120s_return.py`, 16 tests): page 1,
  per-share-per-day K-1s with the other pro rata lines spread by the same daily weights,
  Schedule K lines 1-17 and line 18, Schedule M-1 tie, Schedule L ties, Schedule M-2 derived from
  Schedule K, item F, and a printed review set. IRS ATS 1120-S scenario 5 matches as printed.
  `render_schedule_k_1120s` now prints lines 5b, 8b and 8c instead of refusing them.
- Whole-dollar K-1s for the Form 1120-S return set (`whole_dollars` option): page 1 and Schedule K
  must already be whole dollars; each K-1 box is taken down to the dollar and the missing dollars
  go to the largest dropped fractions, so boxes still add up to Schedule K (i1120s 2025, "Rounding
  Off to Whole Dollars"). IRS ATS 1120-S scenario 5's printed K-1 splits match (box 2 1,788/1,787,
  box 11 5,732/5,731, 16D 17,993/17,994). 3 new tests.
- Form 1120-S K-1 boxes 10, 12 and 13 by code (`taxora/form1120s_k1_codes.py`, `coded_items` in the
  return set): codes transcribed from the i1120ssk 2025 List of Codes, each tied to the Schedule K
  line i1120s 2025 says it comes from (12a: A, B; 12b: C-F; 12c: H; 12d: J; 12e: I, L, M, O, W-Z,
  AA-AC, ZZ; 13a-13f: C-G, I; 13g: the rest); codes must add up to their line and are spread by
  the daily weights. Box 12 code G is refused (statement only). 6 new hand-checked tests.
- Checklist rule changed (Alex, 2026-12-17): backend calculation items are DONE when the 2025
  calculation is complete, cited and hand-checked; screens and printouts moved to sections 14-15
  (items 3.6, 3.9, 4.9, 4.10, 6.4 marked UI-LATER; new 14.6 and 15.4). No item newly qualified as
  DONE: every remaining PARTIAL item still has open calculation work.
- Form 1120 return set, calculation only (`taxora/form1120_return.py`, 13 tests): page 1, Schedule C
  and J, line 34 with lines 35/36, Schedule L totals tied at both dates, item D, Schedule M-1 tie
  or Schedule M-3 required at $10 million of assets, Schedule M-2 tied to Schedule L line 25. IRS
  ATS Form 1120 scenario 1 matches page 1, Schedule J, Schedule L and item D.
- Form 1120 Schedule J completed to the 2025 line layout (`taxora/form1120_chain.py`): lines
  1b-1z and line 3 (CAMT) now feed lines 2 and 4; line 11b is entered and line 11c is computed
  by the i1120 four steps (Schedule J again without the LIFO recapture amount, 75% of the
  difference), line 12 = 11a - 11b - 11c. Two fixes against f1120--2025: line 15 (Form 4466
  refund, printed in parentheses) is now subtracted in line 19 instead of added, and page 1
  line 32 (first installment of section 1062 tax, Form 1062 line 15) now counts with lines 31
  and 34 in lines 35/36 (the 1120 return set's docstring had quoted lines "31 and 34"; the form
  says "31, 32, and 34"). Changed test: `test_deferred_taxes_refused_when_nonzero` became
  `test_line11c_entered_directly_refused` because lines 11b/11c are now built. 14 new hand-checked
  tests. Verification: `python -m pytest tests/test_form1120_chain.py tests/test_form1120_return.py
  tests/test_form1120_print.py tests/test_form1120_deferred_lifo.py -q` — 97 passed.
- Form 1120 Schedule K question 13 (`taxora/form1120_return.py`): total receipts (page 1 line 1a
  plus lines 4-10) and end-of-year total assets are compared with $250,000 (strictly less, per
  f1120--2025); on "Yes" the return may leave Schedules L, M-1 and M-2 out and enter item D and
  the question 13 amount (cash plus book value of property distributions) instead, as i1120 2025
  allows. When the schedules are given, the amount comes from Schedule M-2 lines 5a and 5c.
  6 hand-checked tests (`ScheduleKQuestion13`); 20 tests in the file pass.
- Form 1120 whole-dollar returns (`whole_dollars: true` in `taxora/form1120_return.py`, passed to
  `schedule_j` in `taxora/form1120_chain.py`): i1120 2025 "Rounding Off to Whole Dollars" lets the
  corporation use whole dollars for every amount or cents for every amount; lines 1a and 11c round
  half up to the dollar ($8.40 to $8, $8.50 to $9) and any amount left with cents is refused by
  line. Hand checks: line 30 100,001 gives 1a 21,000; 100,003 gives 21,001; without the flag
  21,000.21 is kept. 6 new tests.
- Form 1120 Schedule M-3 in the return set (`taxora/form1120_return.py`, reusing
  `schedule_m3_draft.part1_line11` and `schedule_m3_part23.part2_totals`): Part I line 11, Part II
  rows 1-25 and 28, Part III rows 1-38, line 39 reversed into Part II line 27, lines 26-30 with the
  form's two ties (30(a) = Part I line 11; 30(d) = page 1 line 28), each row (a)+(b)+(c)=(d) as in
  every i1120sm3 2025 worked example, and line 28 with nothing in columns (b) and (c). Required at
  $10 million of total assets (the old open item is gone) or filed voluntarily instead of
  Schedule M-1. Hand check: IRS ATS Form 1120 scenario 1's printed Schedule M-3 (lines 26, 27, 29a,
  30 and Part III line 39 in all four columns) matches, and with whole dollars the printed tax
  (Schedule J 1a 29,177,160, line 31 29,160,804, line 36 839,196) matches too. 6 new tests plus
  6 subtests; 111 Form 1120 tests pass.
- Form 1041 Schedule G Parts I-II, Form 8960 lines 18a-21 for estates and trusts, and page 1
  lines 24-30 (`taxora/form1041_schedule_g.py`): line 1a from page 1 taxable income, lines 1b-1d,
  credits 2a-2d with line 3 floored at zero, line 5 from Form 8960 line 21 (2025 line 19b
  threshold $15,650; QFT threshold times contracts over it), 6a-8, Part II line 12 = 10 - 11
  (Form 1041-T can't exceed line 10) and line 19 through 18c, and page 1 lines 28/29 against
  24 + 25a + 25b + 27 with line 30a capped at line 29. Hand checks: i8960 2025 QFT example
  ($37,000, two contracts, $216.60); complex trust NIIT $355.30; Schedule G line 9 $4,382.30 and
  line 28 $92.30; end-to-end complex trust (interest $20,000, fees $2,000: tax $4,609.50, NIIT
  $85.50, line 24 $4,695, line 28 $695). ESBT line 4 refused (KNOWN_ISSUES 41). 13 new tests;
  `python -m pytest tests/test_form1041_schedule_g.py tests/test_form1041_chain.py -q` 44 passed.
- Schedule D (Form 1041) Parts I-V and the Capital Loss Carryover Worksheet
  (`taxora/form1041_schedule_d.py`), wired into `compute_page1` with an optional `schedule_d`
  result: page 1 line 4 must equal Part III line 19 column (3) gain or the Part IV loss (smaller
  of the loss or $3,000), and Schedule G line 1a uses Part V, the existing Schedule D Tax
  Worksheet or the rate schedule by the i1041 2025 line 1a and i1041sd 2025 conditions. Column
  (1) beneficiaries' shares can't be negative, more than the total, or set when the total is a
  loss (i1041sd "Line 17, Column (1)"). Hand checks: gain netting 19,500/-2,000 with a 5,000
  beneficiaries' share; -5,500 limited to 3,000 with 1,000 short and 1,500 long carryovers (and
  3,400/1,500 when line 23 is a loss); Part V $1,912.50, $7,664 and $262.50, equal to the Schedule
  D Tax Worksheet in five cases; page 1 capital-gain trust line 24 $2,037.50. Audit found and
  fixed Part V line 32 (the form subtracts line 30 from line 26, not line 31). Existing Form 1041
  tests unchanged. `python -m pytest tests/test_form1041_schedule_d.py tests/test_form1041_chain.py
  tests/test_form1041_schedule_g.py tests/test_form1041_schedule_j.py -q` 76 passed.
- Schedule K-1 (Form 1041) beneficiary shares (`taxora/form1041_k1.py`): the i1041 2025 two-tier
  rule (income required currently first, then other amounts, each limited to DNI and shared in
  proportion), character by class into boxes 1-8 with 2b, 4b, 4c and 14A, last-beneficiary cent
  adjustment so each box adds up, box 13A checked against Schedule G line 11, and Schedule B
  line 12 when tax-exempt interest is the only tax-exempt income. The K-1 taxable total must equal
  Schedule B line 15. Hand checks: DNI 40,000 (interest 10,000, dividends 20,000 with 15,000
  qualified, tax-exempt 10,000) with tiers 20,000/10,000 and 20,000 (tier 2 gets 10,000); a
  12,000 distribution (30%, line 12 3,000, line 15 9,000); tier 1 of 50,000 split 60/40; three-way
  cent split. 7 new tests; gaps in KNOWN_ISSUES 43.
- Schedule I (Form 1041) AMT for estates and trusts (`taxora/form1041_schedule_i.py`): Part I
  lines 1-23 (section 199A deduction on line 21 as a negative, NOL added back, ATNOLD limited to
  90% of AMTI without it), Part II lines 28-42 (line 28 loss rules, line 39 tax-exempt fraction),
  Part III lines 43-54 and Part IV lines 55-83 with the 2025 amounts from f1041si. Hand checks: ISO
  adjustment above $225,300 (line 50 $96,018, AMT $42,568.50); phase-out (line 49 $143,675, AMT
  $7,855.50); distributions and estate tax deduction (AMT $3,658); Part IV 0/15/20/25% bands
  ($23,000, $8,055, $8,305, $11,562.50); a capital gain trust tied to Schedule D Part V (regular
  $36,449.50, AMT $48,768.50). 18 new tests; gaps in KNOWN_ISSUES 44.

## 2026-12-17: Form 1041 return set

- Added `taxora/form1041_return.py`: one calculation path from entries to page 1 lines 1-30,
  Schedule B, Schedule D, Schedule I (line 1 from page 1 line 17, line 54 into Schedule G 1c),
  Form 8960 (Schedule G line 5), Schedule G and K-1 shares, with cross-checks (K-1 tier 1 vs
  Schedule B line 9, box 2b vs line 2b(1), box 13A vs Schedule G line 11). Carried lines
  can't be entered by hand.
- Schedule B line 1 now follows i1041 2025 (`schedule_b_line1`): the loss rules and the
  simple-trust subtraction for dividends allocable to corpus. An entered line 1 must agree.
- Fixed Schedule I line 47 to round to cents (it carried four decimal places into Part IV).
- Tests: tests/test_form1041_return.py, 11 hand-checked tests. Form 1041 suite 112 passed,
  16 subtests. No existing tests changed.
- IRS ATS 2025 scenario 1 doesn't add up as a tax computation; noted in KNOWN_ISSUES 45.

## 2026-12-17: Form 1040 workpapers wired into the line chain

- Added `taxora/form1040_return.py`: runs the reviewed income-tax-settlement workpapers,
  feeds their source lines into `taxora/form1040_chain.py`, and refuses the return unless
  every computed line agrees to the cent (11b = 11a; 35a no more than 34).
- Tests: tests/test_form1040_return.py, 4 tests (hand-checked lines 9, 14, 15, 24, 33, 34;
  a disagreement and a stale record are refused). No existing tests changed.

## 2026-12-17: Form 1040-NR Schedule NEC and lines 11b-37

- Added `taxora/form1040nr_return.py`: Schedule NEC lines 1-18 (85% social security,
  183-day rule for gains, Canada gambling, column (d) rate) and Form 1040-NR lines 11b-37
  for individuals, line 16 from the 2025 Tax Table or the QDCGT worksheet.
- Tests: tests/test_form1040nr_return.py, 8 hand-checked tests. Checklist 8.4 moved from
  TODO to PARTIAL. Gaps in KNOWN_ISSUES 46. No existing tests changed.

## 2026-12-17: Form 1120 items 7.1, 7.2 and 7.4 (C corporation core)
- Line 34: Form 2220 (2025) Parts I-IV and Schedule A (`taxora/form2220.py`), tied to Schedule J lines 8, 9c/9d, 13, 14, 17 and 20b; Part IV rates 7%/6%/7%/7%/8% from the form and Rev. Ruls. 2026-5, 2026-10, 2026-15, 2026-25. Sources f2220--2025.pdf, i2220--2025.pdf.
- Schedule J line 5c from Form 3800 Part II with the corporate rules and line 5d from Form 8827 (Rev. 12-2025) (`taxora/form1120_credits.py`). Sources f3800--2025.pdf, i3800--2025.pdf, f8827--2025.pdf, i1120--2025.pdf.
- Page 1 lines 2, 8, 9, 19 and 20 from Form 1125-A, Schedule D, Form 4797, the charitable limit and Form 4562 (`taxora/form1120_sources.py`).
- Schedule K questions 1-12 and 14-31 tied to the return (`taxora/form1120_schedule_k.py`).
- Checklist: 7.1, 7.2 and 7.4 DONE under the calculation rule; 7.1b (Form 1118 into line 5a) PARTIAL; what stays entered is in KNOWN_ISSUES C-1 to C-3.
- Verification: `python -m pytest tests/test_form2220.py tests/test_form1120_credits.py tests/test_form1120_sources.py tests/test_form1120_schedule_k.py tests/test_form1120_return.py tests/test_form1120_chain.py -q` — 114 passed, 17 subtests passed. A wider run of the 1120/HOA-related tests shows the same 72 failures before and after these changes (missing reference PDFs and Tk in this environment), and no new ones.
## 2026-12-17: Form 7203 from the K-1 (S corp and partnership track)

- Scope from Alex (01:12Z): this track does Form 1120-S and Form 1065 core only. The Form 990-T
  draft started before that was parked outside the repo, not committed.
- Added `taxora/form7203.py`: Form 7203 Parts I-III from a 2025 Schedule K-1 (Form 1120-S),
  any number of loans, debt restoration and reductions per Regs. 1.1367-2, Part III pro rata.
- Tests: tests/test_form7203.py, 8 hand-checked tests. Checklist 6.1 text updated (PARTIAL).
  Gaps in KNOWN_ISSUES 47. No existing tests changed.

## 2026-12-17: Form 1065 core close-out (checklist 5.1-5.3)

- Schedule K lines 11, 13b, 13d, 13e, 20b and 21 shared to the K-1s by code from `coded_lines`
  (largest-remainder cents, ties by partner id; Schedule K type is the code's caption or "See
  statement"); line 20a code A now includes each partner's share of positive line 11 code A.
- Schedule K line 19b and K-1 box 19 code C from the allocation's property distributions, at the
  partnership's adjusted basis (2025 i1065 line 19b), after a reviewed code C / no-services check.
- Page 1 line 4: PTP ordinary income routed to Schedule K line 11 code ZZ, rental real estate to
  Form 8825 line 22a, other rental to Schedule K line 3a and portfolio amounts by Schedule K line
  (2025 i1065 p. 19); the return set lists any route it can't match. A rental or portfolio loss
  now needs the basis review too.
- Changed existing tests: `test_unbuilt_box_refused` (tests/test_form1065_schedules.py) no longer
  lists box 21, which is now built; `test_ptp_rental_and_portfolio_income_refused_on_line4`
  (tests/test_form1065_other_pass_through.py) is replaced by routing and refusal tests, since
  those amounts are now routed rather than refused.
- Audit of the new code: added a check that the allocation fractions add up to 1 before sharing
  coded lines, and the loss basis check above. Form 7203 read through with no changes.
- Checklist 5.1, 5.2 and 5.3 marked DONE for the core; the niche rules left out are KNOWN_ISSUES
  item 48. KNOWN_ISSUES 3 closed and 8 updated. Partnership and 7203 tests: 401 passed.

## 2026-12-17: Form 1120-S core close-out (checklist 6.1, 6.2, 6.3, 6.5)

- Scope from Alex (05:59Z, "finish the rest of the core code"): this track did the S corporation
  core. Work was pushed to `claude/taxora-progress-h51t5h` after merging
  `claude/project-thread-tffkoe` into it.
- Page 1 lines 2, 7 and 14 from Form 1125-A, Form 1125-E and Form 4562 (`taxora/form1120s_sources.py`);
  total receipts for the $500,000 Form 1125-E test (2025 i1120s line 7). The C corporation track
  added `taxora/form1125e.py` at the same time; its version is kept as the one engine and the
  1120-S receipts test was added to it.
- Page 1 item I and K-1 items D, F2, F3, G, H and I (`taxora/form1120s_k1_parts.py`), checked
  against the instructions' item G and H example and ATS scenario 5.
- Schedule B (`taxora/form1120s_schedule_b.py`) and the Schedules K-2/K-3 filing exceptions
  (`taxora/form1120s_k2k3_exception.py`, the three examples in the 2025 S corporation K-2/K-3
  instructions), both joined to the return set.
- Form 7203: open account debt over $25,000 listed for formal-note tracking next year.
- Changed existing tests (fixtures only, no assertions): `ats5()` in tests/test_form1120s_return.py
  now gives page 1 lines 2 and 7 through `sources` (scenario 5's own Form 1125-A and Form 1125-E)
  instead of entering them, and adds scenario 5's Schedule B answers and synthetic K-2/K-3 facts;
  `OwnershipChange.setUp` marks shareholders A, B and C as notified. My own new
  tests/test_form1120s_sources.py moved to the shared Form 1125-E input shape.
- Audit of the new code: Schedule B rows now check the EIN entry, and a Yes to question 11 with
  Schedule K line 2 income is an open item, since Form 8825 receipts aren't joined yet.
- Checklist 6.1, 6.2, 6.3 and 6.5 marked DONE for the core; what stays open is KNOWN_ISSUES S-1,
  with items 37 and 47 updated.

## 2026-12-17: C corporation and HOA core close-out (checklist 10.3, 10.4, 10.5, 3.5)

- Scope from Alex (05:59Z, "finish the rest of the core code"): NOL, Form 8990, Form 3800 core,
  the core hand-entered Form 1120 lines and the core of HOA item 3.5.
- Form 1120: line 18 from Form 8990 (`taxora/form1120_interest.py`), line 12 from Form 1125-E
  (`taxora/form1125e.py`), line 29a figured from NOL vintages, Form 3800 Part I and credit use
  (`taxora/form1120_gbc.py`), Form 8827 line 9 zero for a corporation that isn't an applicable
  corporation.
- Form 1040: Schedule 1 line 8a from the 2025 NOL limit (`taxora/individual_nol_2025.py`).
- Form 1120-H: Form 3800 column (i) and line 21 figured (`hoa_3800.figure_credit_use`).
- Changed test: test_special_deductions_reduce_nol_base (KNOWN_ISSUES C-3).
- Audit (code review of the new commits): fixed an entered NOL on the Form 8990 line 6 page, the
  binding-limit check ignoring the carryforward, Schedule C/Form 8993 checks on the line 6 page,
  a figured NOL with Schedule C, QBI and AGI-limited adjustments with the individual NOL, and a
  NaN percentage on Form 1125-E.
- Checklist 10.3, 10.4, 10.5 and 3.5 DONE for the core; left-out cases in KNOWN_ISSUES C-1 to C-5.
- Verification: focused Form 1120/1040/HOA/NOL tests 138 passed; full suite 3,257 passed with the
  same 145 failures and 19 collection errors as before (missing reference PDFs and Tk).

## 2026-12-17: Partnership K-2/K-3 foreign tax credit parts (checklist 5.4, still PARTIAL)

- Merged the personal-return work (PR #4) into this branch; full suite 3,506 passed with the same 7
  environment-only failures (no Tk, no IRS PDF archive).
- New `taxora/k2_part2.py` and `taxora/k2_part3_taxes.py`: Schedule K-2 Part II and Part III
  Section 4 with each partner's Schedule K-3 share, exact to the cent; optional `k2` input on the
  Form 1065 return. Source: 2025 Schedule K-2 (Form 1065) and i1065s23--2025.pdf (SHA-256
  7136d3cc7372c4a5d0bc66cab28473aa971299d4fdbff8bf8ba7bf8147fa59af), Examples 9, 10 and 12.
- Test changes: one test added to tests/test_form1065_return.py; no existing test changed. The
  return's open-item wording for a required K-2/K-3 now reads "their parts aren't given (k2)".
- Stopped at Alex's request before 5.6 and 5.7; what's left is in KNOWN_ISSUES item S-2.

## 2026-12-17: Form 1041 ESBT S-portion tax (Schedule G line 4)
- Added `taxora/form1041_esbt_s_portion.py`: ESBT Tax Worksheet lines 1-17 for ordinary S-portion income, 37% of S-portion taxable income (i1041 2025 "ESBT (S Portion Only)"; no exemption, no rate schedule). Refuses qualified dividends and capital gain (maximum tax not built), requires every entry explicitly, and refuses credits above line 14c.
- `taxora/form1041_schedule_g.py`: `schedule_g` and `compute` accept `esbt_s_portion`; line 4 takes worksheet line 17. Without it a nonzero line 4 is still refused.
- Sources: i1041--2025.pdf and f1041--2025.pdf fetched from irs.gov/pub/irs-prior and matched to the SHA-256 pins in data/irs-2025-pdf-sha256.json.
- Tests: tests/test_form1041_esbt_s_portion.py, 15 hand-checked tests. Full suite 3561 run; failures and errors identical to the Linux baseline (3546 run), which comes from missing gitignored references/ PDFs and tkinter, not this change.

## 2026-12-17: Niche backend slices (1040-NR, 1041, 990, 706/709, K-3)
All sources are the pinned 2025 IRS PDFs (SHA-256 match against data/irs-2025-pdf-sha256.json). Each module
refuses missing entries, negative amounts and unreviewed input sets; tests use synthetic, hand-checked values.
- 1040-NR: `form1040nr_schedule_a.py` (lines 1a-8, joined to `form1040nr_return.py` line 12; the line 11b phase-down above $500,000 is refused, formula not in the pinned text).
- 1041: `form1041_rate_gain_worksheets.py` (Schedule D unrecaptured section 1250 and 28% rate gain worksheets), `form1041_k1_direct_boxes.py` (K-1 boxes 9-11).
- 709: `form709_schedule_a_part4.py` (non-spouse gifts, lines 1-3 and 8-11). Table, exclusion ($19,000), basic exclusion and credit checked against i709--2025.
- 706: `form706_gross_estate.py` (Schedules A-I totals into Part V items 1-9, alternate valuation columns), `form706_schedule_m.py` (marital deduction, item 21), `form706_part2_credits.py` (Part II lines 13-23a; line 12 from `estate_tax` is rounded half-up to cents), `form706_schedule_q.py` (prior transfers credit), `form706_schedule_u.py` (conservation easement exclusion), `form706_schedule_r.py` (GST tax).
- 709: also `form709_schedule_a_deductions.py` (marital and charitable lines 4-7), `form709_schedules_b_c.py` (prior periods, DSUE), `form709_schedule_d.py` (GST tax).
- 990: `form990_core.py` (Part I, X, XI ties), `form990_part4.py` (schedule checklist), `form990_part7.py` (compensation), `form990_part5_part6.py`, `form990_part8.py` (revenue), `form990_part9.py` (functional expenses).
- K-3: `k2k3_part3_factors.py` (Part III Sections 2-3 arithmetic), `k2k3_part3_sections_1_5.py` (Sections 1 and 5), `k3_parts_4_9_10.py` (Part IV 14F, Part IX line 19, Part X totals), `k3_part6.py` (CFC inclusion totals).
- 990 (more): `form990_part8.py` (revenue), `form990_part9.py` (functional expenses).
- Still open (KNOWN_ISSUES): 990 Part XII, narratives and Schedules A-R; 706 Schedules P, T, W and assembly; 709 split gifts and the printed return; K-2/K-3 Parts V, VII, VIII, XI-XIII; 1041 Schedule I refiguring and S-portion dividends/capital gain.
- Blocked: Form 8980 (XFA form, no readable instructions found), Forms 8805/8813 for 2025 (only Rev. December 2026 served), 706 Schedule P (no form PDF), 990 Schedule R (2025 file is a placeholder).
- Also: `form990_sched_a_part2.py`, `form990_sched_a_part3.py` (Schedule A public support), `form990_schedule_m.py`, `form990t_core.py` (990-T Parts I-III), `form990pf_core.py` (990-PF Parts V, IX, X, XI), `form1040nr_schedule_p.py`, `form1040nr_schedule_oi.py`.
- Full suite 3,768 tests: the failure set is identical to the Linux baseline (161: missing reference PDFs, no Tk); no new failures.

### 2026-12-17 (later pass)
- BBA: `bba_pass_through_payment.py` (Form 8985 pass-through payment: IU, penalty, daily compounded interest; reproduces the instructions' $11,408 example). Source pins in `data/irs-bba-pdf-sha256.json`.
- 706: `form706_schedule_t.py` (2032A column totals, 1,420,000 ceiling, 50% and 25% tests), `form706_schedule_w.py` (continuation totals).
- K-3: `k3_part5.py` (Part V), `k3_parts_11_12_13.py` (Parts XI, XII, XIII), `k3_part8_deemed_paid.py` (section 960(a) deemed paid, both IRS examples).
- 990: `form990_part12.py`, `form990_schedule_c_part2a.py` (lobbying limits table and 4-year averaging), `form990_schedule_n.py`, `form990_schedule_h_parts1_3.py`.
- Foreign partner withholding: `form1446_adjusted_seasonal.py` (6655(e)(3) via 1.1446-3(b)(1)).
- 1040-NR: `substantial_presence_test.py` (7701(b) residency).
- Full suite 3,817 tests: failure set identical to the Linux baseline (161 environmental); no new failures.
- Deferred by the owner to a later session (probably Codex): Form 8980 and Form 706 Schedule P (see KNOWN_ISSUES.md DEFERRED-1).

## v1.0 forms pass (2026-12-17)
Built and pushed to draft PR #8 (each module has a header with pinned sources, refusals and gaps; hand-checked tests):
Form 8962, 8941, 8814, 8801 (Parts I-II), 5695, 4684 Section A, 8615, 2210 (regular method, 7% all periods), 8283 routing, 8606 Part III,
6781, 2441, 4868, 1040-X, 1120-X, 7004. New pins: `data/irs-v1-sources-sha256.json` (71 files), `data/irs-v1b-sources-sha256.json` (26 files).
Blocked: Form 4972 (Tax Rate Schedule is in instructions the IRS no longer serves), Form 6765 (only a Dec 2024 form), Forms 8805/8813
(only Dec 2026), Form 8980 and 706 Schedule P (deferred to Codex).
Full suite: 3,929 tests, same 161 environment-only failures as the baseline (`/home/user/b0.txt`), no new failures.

## v1.0 forms pass, part 2 (2026-12-17)
Added: Form 1116 (Parts III-IV), Alabama Form 40 (lines 10-17, tables generated and verified from the pinned booklet), Alabama Forms 20S
and 65 (page 1 arithmetic). Sources: `data/al-2025-sources-sha256.json` (4 files). Full suite after this pass: see `/home/user/after10-tests.log`
(same 161 environment-only failures as the baseline, no new ones). Still open for v1.0: federal 8582/6252/8936/8911/8908/8933/8864/8396/8859/1045/1139
audits and builds, 1120-W, 2553, 8832, 851/1122, 3115, 8594; Alabama credits and schedules, Form 20C/BPT; other southern states; printing and
PDF field mapping; storage; UI; installer.


- 2026-12-17: Form 8396 and Form 8859 added (11 tests); see KNOWN_ISSUES V1-8396, V1-8859.
- 2026-12-17: Forms 8911 and 8908 added (8 tests); see KNOWN_ISSUES V1-8911, V1-8908.
- 2026-12-17: Form 8864 added (4 tests); 6252 and 8582 audited as already built; 1045 recorded as blocked (needs prior-year engine and instructions).
- 2026-12-17: Form 8594 added (6 tests); see KNOWN_ISSUES V1-8594.
- 2026-12-17: Form 3115 Part IV 481(a) spread added (6 tests).
- 2026-12-17: generated field-map pipeline added; Form 1040 2025 mapped (56 lines, visually checked); 7 tests.\n- 2026-12-17: COMPLETION_CHECKLIST 13-15 corrected from TODO to PARTIAL with evidence (storage, encrypted storage, backup, client list, UI screens, copies, print preview already exist). Earlier estimate of 0% for UI/printing/storage was wrong.
- 2026-12-17: Mississippi Form 84-105 lines 1-22 added (5 tests); MS pass-through sources pinned.
- 2026-12-17: Mississippi Forms 84-110 and 84-122 added (10 tests).
- 2026-12-17: Form 6765 (Rev. 12-2024) added per owner approval (7 tests).
- 2026-12-17: Georgia Form 500 resident lines 7c-31 added (7 tests).
- 2026-12-17: Georgia net worth tax added (7 tests). Full suite 4,035 tests, 0 new failures before this module.
- 2026-12-17: Florida F-1120 lines 1-17 added (6 tests).

- 2026-12-17: Tennessee FAE 170 (franchise, excise, total due) built with 7 hand-checked tests; see KNOWN_ISSUES V1-TNFAE170.

- 2026-12-17: North Carolina D-400 (lines 6-19) built with 7 hand-checked tests; see KNOWN_ISSUES V1-NCD400.

- 2026-12-17: South Carolina SC1040 (lines 1-15, full table verified) built with 7 tests; Kentucky blocked by 403 on all DOR files; see KNOWN_ISSUES.

- 2026-12-17: Virginia Form 760 (lines 3-18) built with 7 tests; table-range caveat in KNOWN_ISSUES V1-VA760.

- 2026-12-17: West Virginia IT-140 (lines 1-10, full table verified) built with 7 tests.

- 2026-12-17: Arkansas AR1000F (lines 25-30, printed Regular table) built with 6 tests.

- 2026-12-17: Oklahoma Form 511 blocked (2025 packet returns 404 at every URL); Arkansas and West Virginia built. See KNOWN_ISSUES V1-OK-BLOCKED.

- 2026-12-17: Georgia Schedule 1 (additions, subtractions, retirement and military exclusions) built with 6 tests and wired to Form 500 line 9.

- 2026-12-17: Georgia Form 600S blocked (no printed 2025 form available); see KNOWN_ISSUES V1-GA600S-BLOCKED.

- 2026-12-17: Mississippi 84-401 credit summary built with 3 tests (per-credit limits not built).

- 2026-12-17: Mississippi 84-161 (credit for tax paid by an electing pass-through entity) built with 3 tests.

- 2026-12-17: Form 8990 Part I audited against the 2025 form and Dec 2025 instructions; no discrepancies (KNOWN_ISSUES V1-8990-AUDIT).

- 2026-12-17: Schedule 3, Schedule F, Form 6251 and Form 8960 field maps visually checked and enabled (KNOWN_ISSUES V1-FIELDMAP-3).

- 2026-12-17: Schedule C, Form 4562 and Form 8990 field maps visually checked and enabled (KNOWN_ISSUES V1-FIELDMAP-4).

- 2026-12-17: Schedules B, D and E field maps visually checked and enabled (KNOWN_ISSUES V1-FIELDMAP-5).

- 2026-12-17: fixed leaf-name collision bug in pdf_fill (Form 8825); 4797, 8995, 8995-A, 8825 field maps visually checked (KNOWN_ISSUES V1-PDFFILL-BUG, V1-FIELDMAP-6).

- 2026-12-17: scanned 31 official PDFs for repeated leaf field names; 1120-H and 1118 templates still unchecked (KNOWN_ISSUES V1-PDFFILL-BUG-SCAN).
- 2026-12-18 V1-8829: Form 8829 home office lines 1-44 built (6 tests); 2025 source pins for 8839, 4137, 8919 recorded.
- 2026-12-18 V1-8839: Form 8839 adoption credit and employer benefits built (8 tests).
- 2026-12-18 V1-4137-8919: Forms 4137 and 8919 built (7 tests).
- 2026-12-18 V1-1118-WIRE: Form 1118 wired to Schedule J line 5a; computing tests need references/.
- 2026-12-18 V1-STORAGE2: storage schema v2 (persisted audit log, real-data acknowledgement, v1 migration), 5 tests.
- 2026-12-18 V1-BACKUP2: backup_store/restore_store end to end with validation and restore audit entry (4 tests).
- 2026-12-18 V1-DIAG: diagnostic_adapter turns module refusals into panel diagnostics with jump targets (6 tests).
- 2026-12-18 V1-BONUS-ELIG: special depreciation eligibility and category rates (3 tests).
- 2026-12-18 V1-SCREENS/V1-PRINTSET: entry screens for all 17+ checked forms from printed captions; print set assembler in IRS sequence order.
- 2026-12-18 V1-WSVIEW: preparer workspace window (7 screens) over a tested controller; view not run in real Tk.

- 2026-12-18: Schedule K-1 (Form 1065) field map built and visually checked (88 fields, tests/test_k1_map.py).

- 2026-12-18: Schedule K-1 (Form 1120-S) field map built and visually checked (104 fields).

- 2026-12-18: Form 8949 field map built and visually checked (188 fields); entry screens support text fields; K-1/8949 screens available.

- 2026-12-18: Check boxes print (pdf_fill X strokes; 8949 and both K-1s mapped); Form 8949 continuation sheets and repeated forms in the print set.

- 2026-12-18: All 313 check boxes on the checked pages mapped (cb keys, radio groups by on-state); screens show them as X choices.

- 2026-12-18: Schedule L, M-1, M-2 maps for 1065, 1120, 1120-S (visually checked); Analysis line 2 on 1065.

- 2026-12-18: Remaining pages of 1065, 1120, 1120-S, 3800, 8825, 8990 mapped (positional keys + check boxes).

- 2026-12-18: 34 more forms mapped (all pages inspected); every text box on the 28 earlier forms keyed; calculation results flow to entry screens and the print set (print_from_calc, Workspace.apply_calculation, print instances).

- 2026-12-18: Form 4562 Part V passenger-automobile limit now cuts back column (h) after elected section 179 and the allowance (2 tests); 179 plus allowance over the limit is still refused (instructions do not say which gives way).
- 2026-12-18: Form 4797 lines 3 (Form 4684 line 39 gain) and 5 (Form 8824 section 1231 gain or loss) now enter line 7 (3 tests); the matching calculation modules for Forms 4684 Section B and 8824 are not built, so both are entered.
- 2026-12-18: Form 8824 Part III lines 12-25 for real property (taxora/form8824_part3.py, 5 tests; reproduces the instructions' Taylor example: lines 21/22/23/24/25 = 35,000/5,000/40,000/80,000/170,000 and the 50,000 recapture variant). Refuses 1250/1252/1254/1255 recapture, installment, home, related party; lines 25a-25c not built.
- 2026-12-18: Form 4684 Section B Part I lines 19-28 and Part II lines 29-39 for individual filers (taxora/form4684_section_b.py, 4 tests; hand-checked). Refuses Section C Ponzi losses, partnerships/S corporations/estates, recapture on long-held gains. Output feeds Form 4797 lines 3 and 14 and Schedule A line 16 as entered amounts; not yet chained.
- 2026-12-18: Form library (bundled, import, download with hash verification), Settings controls, clear missing-PDF print error; first scripted run of the Tk UI under Xvfb found and fixed the stale-widget overwrite.
- 2026-12-18: capital_leaves routes Form 8824 (line 21 to 4797 line 16, section 1231 line 22 to line 5) and Form 4684 Section B (lines 31+38a to 4797 line 14, 39 to line 3, Schedule A line 16 returned) into Form 4797, Schedule D and Schedule 1 (3 tests). A capital 8824 gain is refused, not guessed. The data-driven 1040 (form1040_from_data) does not yet take the module results; form4797_inputs now accepts line3/line5/line14/line16 directly.
- 2026-12-18: Fixed lost check marks when text and several check boxes share a page (pdf_fill draw order); Form 1040-ES pages 8-11 visually checked and its link buttons unmapped.
- 2026-12-18: Installer spec fixed and Linux-built: launcher entry point, run-time data bundled, form library fetched at build time and copied on first run; all-forms check box scan test.
- 2026-12-18: App now opens the preparer workspace by default; default client folder P:\Taxora (Windows) or ~/Taxora (installed).
- 2026-12-18: PR #8 description and checklist statuses refreshed; entry-screen layout fixed so input boxes are visible.
- 2026-12-18: Hand-written captions for the Form 1040 page 1 header and dependents; problems screen verified with a real bad entry.
- 2026-12-18: Hand-written captions for all 1040 page 2 positional fields and the page 1 line-item check boxes (all but p1:cb20 and p1:w50).
- Session: hand-written captions for Schedule B (1040sb): payer and amount rows, 7b countries, Yes/No boxes; full suite 0 new failures vs baseline.
- Session: hand-written captions for Schedule E (1040se), both pages: 146 boxes; 29a/29b and 34a/34b shaded cells marked; full suite 0 new failures vs baseline.
- Session: hand-written captions for Schedules SE, 1, 2, 3 and A; full suite 0 new failures vs baseline.
- Session: hand-written captions for Schedules C, D and F (Schedule D shaded adjustment cells marked); full suite 0 new failures vs baseline.
- Session: hand-written captions for Form 1120 (pages 1, 2, 4, 5: 223 boxes; Schedule C columns assigned by box position and checked against the render); full suite 0 new failures vs baseline.
- Session: hand-written captions for Form 1065 (204 boxes) and Form 1120-S (138 boxes); question rows assigned by box position and checked against renders; full suite 0 new failures vs baseline.
- Session: hand-written captions for Form 4562 (pages 1-3, 254 boxes); preprinted one-point fields and shaded cells marked; full suite 0 new failures vs baseline.
- Session: per-partner Schedule K-1 (1065) printing from an allocation workpaper (k1_print, Workspace.set_k1_from_allocation, Print screen button); Workspace.forms() now lists instance-only forms; full suite 0 new failures vs baseline.
- Session: hand-written captions for Forms 8582 (189 boxes) and 4797 (136 boxes); full suite 0 new failures vs baseline.
- Session: hand-written captions for Forms 2210 (152 boxes) and 8962 (127 boxes); full suite 0 new failures vs baseline.
- Session: hand-written captions for Forms 8825 (176), 8908 (225) and 4684 (114); full suite 0 new failures vs baseline.
- Session: hand-written captions for Forms 5695 (109 boxes, pages 1-4) and 8283 (117 boxes); full suite 0 new failures vs baseline.
- 2026-12-18: hand-written captions for Forms 8933 (all 4 pages) and 8990 (3 pages incl. Schedules A and B tables); 0 positional left; suite 0 new failures vs baseline.
- 2026-12-18: hand-written captions for Forms 1116, 8839, 8863; 0 positional left on each; suite 0 new failures vs baseline.
- 2026-12-18: hand-written captions for Forms 8995-A, 2441, 1120-H, 1120 Schedule D, 1065 Schedule D; 0 positional left on each; suite 0 new failures vs baseline.
- 2026-12-18: hand-written captions for Forms 8919, 8824, 4137, 7004, 6252, 8864; 0 positional left on each; suite 0 new failures vs baseline.
- 2026-12-18: hand-written captions for Forms 8995, 4868, 8606, 8829, 8888 and the rest of 1040 page 1; CORRECTED mislabelled 1040 dependents table captions (V1-CAPFIX-1040DEP); suite 0 new failures vs baseline.
- 2026-12-18: hand-written captions for 8615, 8880, 8814, Schedule 8812, 8396, 8941, 6251, 8949, 8960, 4952, 8801, 8911, 8936, 8959 and the K-1 date boxes; only 3800 and 1040-ES left positional; suite 0 new failures vs baseline.
- 2026-12-18: hand-written captions for Form 1040-ES (worksheet, payment record, four vouchers); only Form 3800 left positional; suite 0 new failures vs baseline.
- 2026-12-18: Form 3800 captions (1,872 table boxes generated from geometry, labels and shading; visually spot-checked) plus its header; ZERO positional captions remain on any form; suite 0 new failures vs baseline.
- 2026-12-18: 1120-S K-1 loader (k1_print.scorp_k1_instances, Workspace.set_scorp_k1_from_allocation, Print screen button handles both allocation types), 1120-S K-1 box/item captions; visually checked on a filled K-1; suite 0 new failures vs baseline.
- 2026-12-18: 1065 K-1 box and item captions (no bare 'Line X' left on either K-1); automated column-consistency scan of table captions (4797, 8825, 4684, 8839, 1040 dependents) found no mislabelled columns; suite 0 new failures vs baseline.
- 2026-12-18: Form 4562 Part V later recovery years (section_a_later, 2004-2024 placed in service); 7 hand-checked tests; suite 0 new failures vs baseline.
- 2026-12-18: caption spot-check by filling boxes with their own captions and viewing the render: Schedule C p2, Schedule E p1, 8962 p1, 2210 p1, 8582 p1 all match the printed rows/columns (no mislabels found). Not yet re-checked this way: 4562 pages, 1040sc p1, 1040se p2, 8582 p2-3, 8962 p2, 2210 p2+.
- 2026-12-18: 1065 K-1 print headers: Item J percentages (validated 0-100, 6 decimals), Item K liabilities and Item N amounts as header amount lines; D, G, H, M and boxes 16/22/23 checks verified on a render; 3 tests. Still not built: 20Z statement entries, K-1 screen prompts for these items in the Load button.
- 2026-12-18: removed the D:/P: drive requirements from the launcher, build script, app and return-database check (owner decision: the app runs from any drive; client folder defaults to %USERPROFILE%\Taxora, override with --workspace or TAXORA_WORKSPACE). Developer-only reference-acquisition scripts still check drives.

## 2026-12-18 v1.0 remaining-work pass: 1040 capital wiring and K-1 loader prompts
- Form 1040 calculation wiring: `form1040_from_data` now accepts `capital.form8824` (list of Form 8824 Part III results) and `capital.form4684_b` (Form 4684 Section B Part II result) directly, passes them to `capital_leaves`, exposes `schedule_a_line16`, and accepts an itemized `schedule_a` result to supply Form 1040 line 12e from Schedule A line 17 and Schedule A line 7. When both `schedule_a` and a Form 4684 Section B result are present, Schedule A line 16 must equal the Form 4684 amount; a capital-character Form 8824 line 22 gain is still refused because it needs manual routing. `individual_schedule_a.calculate` and `calculate_with_deductions` now accept the reviewed Form 4684 Section B Part II result as `casualty_loss`, put its income-producing loss on Schedule A line 16, and include it in line 17; negative, non-cent or malformed inputs are refused.
- Schedule K-1 Load button: the Print screen now asks one optional `key=value` answer per partner after item F. `taxora/k1_prompt.py` maps J.profit/J.loss/J.capital, K.nonrecourse/K.qualified/K.recourse, N portfolio income, D/G/H/M and boxes 16/22/23 to the mapped K-1 header lines already supported by `k1_print`; S-corporation explicit header lines also pass through. Invalid answers show an error and load nothing. 20Z statement entries remain open.
- Verification: focused `tests.test_form1040_from_data`, `tests.test_individual_schedule_a`, `tests.test_capital_leaves_chain`, `tests.test_form4684_section_b`, `tests.test_form8824_part3`, `tests.test_k1_prompt` passed. Full `python3 -B -m unittest discover -s tests -q`: 3,812 tests run, 1 failure and 112 errors, all environmental (missing `references/` PDFs and missing `cryptography`, `pypdf`, `pytest` packages in this container; same 113 cases as the 3,806-test baseline, no new failures). The Tk view test (`tests/test_ui_k1_button.py`) is skipped here because Tk is unavailable; the parser is covered by non-Tk tests and the view was syntax-checked.

## 2026-12-18 remaining-work pass: Form 6765 map, 4562 Part VI/Section C, 1120-S allocation, 4797 section 291

- Form 6765: generated `data/pdf_field_maps/6765-2025.json` (pages 1-2, from the IRS Rev. December 2024 `f6765.pdf`, sha256 `55cbe3ac...`), captions and overrides; added the Form 6765 screen title and percentage line, and attachment sequence 676 in `data/pdf_print/attachment_sequences-2025.json`. Rendered pages 1-2 and checked the mapped boxes; Section G pages 3-4 are not mapped. Map built from PyMuPDF word geometry because `pdftotext`/poppler is unavailable here (the normal map builder still uses `pdftotext`).
- Form 4562: new `taxora/form4562_amortization.py` with Part VI amortization (lines 42-44) and Section C employer exceptions (lines 37-41); 10 tests in `tests/test_form4562_part_vi.py` passed. Also in `taxora/form4562_listed_property.py`: the passenger automobile limit order from Publication 946 (2025) chapter 5 worksheet (section 179 capped at line 9 and refused above it; special allowance limited to line 9 minus section 179; regular depreciation gets the rest), with 2 new tests in `tests/test_form4562_part_v.py`. Part VI/Section C are not yet wired into the form-level return paths.
- Form 1120-S: `scorp_allocation.py` now allocates Schedule K lines 8b, 8c, 10, 12a-12e, 13a-13g, 15a-15f, 16f, 17a, 17b and `form1120s_return.py` takes every K-1 box from the allocation result; manual Schedule K lines are only 3a, 3b and 17c. Schedule K line 18 does not include boxes 8b/8c (subset information). `tests/test_form1120s_return.py` and `tests/test_scorp_allocation.py` updated and passed. `linked_basis.py` now accepts the extra zero-valued boxes and refuses a nonzero unsupported box.
- Form 4797 Part III: the S corporation section 291 case (line 26f) is computed with the optional reviewed flag `s_corp_c_corp_3_years`; false or missing leaves a review note; tests passed.
- New end-to-end print set test `tests/test_e2e_print_set.py` builds Form 1120-S and Form 6765 from entered data into the client PDF set (passed).
- Downloaded pinned reference PDFs into gitignored `references/` and filled `data/form_library/` (64 of 64 verified), including `p510--2025.pdf`, `i1118sk--2018.pdf`, `i8993--2025.pdf`, and the Mississippi forms/instructions. Installed `pypdf`, `pymupdf`, `pypdfium2`, `cryptography`, `pytest` and `pillow` locally; no `tkinter`, no display, no `pdftotext`/poppler and no root.
- Verification: full `python3 -B -m unittest discover -s tests -q` ran 4,298 tests: 0 failures, 25 errors (all `ModuleNotFoundError: No module named 'tkinter'`), 25 skipped. Tool gaps recorded in `REMAINING_WORK.md` section A4 and reflected in `COMPLETION_CHECKLIST.md`.

## 2026-12-19 remaining-work pass: printing, K-2/K-3, 20Z, diagnostics/captions, storage, niche forms, states

- Printing and return sets: `print_set.build_return_set` refuses missing/empty required attachments and records `required_forms`; `taxora/form1120s_pdf.py` builds the 1120-S PDF set (page 1, Schedule K, Schedule L beginning/end columns, K-1s; requires Form 4797/4562 when derived); `taxora/form1120_pdf.py` builds Form 1120 (page 1, Schedule J, Schedule L; requires Form 8990 when supplied). Tests `test_form1120s_pdf.py` (7) and `test_form1120_pdf.py` (4). 1120-S/1120 M-1/M-2 and 1120 Schedule C/M-3 PDF placement are still open.
- K-2/K-3: `k2_part3_factors.py`, `k2_part5.py`, `k2_part6.py` implemented with cent-exact partner K-3 shares and Form 1065 return wiring; K-3 Part III column mapping corrected. 164 focused K-2/K-3/1065 tests passed. Still open: K-2 Parts IV and VII-XIII, Part III Section 4 detail, K-3 VII/VIII remaining lines, tested-income/960(d), printed K-2/K-3.
- K-1 20Z: `20Z=yes` prompt, `STMT` marker in K-1 box 20 rows, numeric 20Z refused; `k1_print`, `k1_prompt`, `form1065_chain_print` updated; 83 focused tests passed. Separate statement pages in the PDF set remain open.
- Diagnostics and captions: `form_screens.screen_key/resolve_target` and `diagnostics_panel_model.resolve_target` map form/line targets for every mapped form; `ui/workspace.jump()` reports missing screens; over 3,000 fields tested. Rendered caption checks in `tests/test_render_caption_checks.py` cover 4562, 1040sc, 1040se, 8582, 8962, 2210, 3800, 1040, 8824 and 4684; fixed Schedule C `p1:w5`; 117 fallback "Line N" fields recorded. HOA screen and visual readability remain open.
- Storage/version: `autosave_draft`, `get_revision`, `restore_revision`, `revision_history` in `taxora/storage.py` (5 tests in `test_autosave_revisions.py`); stale autosave refused, restore creates a new revision, failed writes roll back. Version bumped to 1.0.0; spec renamed to `packaging/taxora-1.0.0.spec`. 66 storage/version tests passed. Tk autosave wiring not verified.
- Form 1041: ESBT NIIT added (`form1041_schedule_g.niit_esbt`), wired to Schedule G line 5 and return; K-1 coded boxes 9, 12, 13, 14 allocated (`form1041_k1_coded_boxes.py`) and integrated into `form1041_k1_direct_boxes` and `form1041_return`. 161 Form 1041 tests passed.
- Form 990 family: `form990_schedule_o.py` Schedule O explanation builder with 10 tests; not yet integrated into a 990 return/PDF path.
- Forms 706/709: `form706_return.py` and `form709_return.py` assemblers added (6 tests each; all 105 706/709 tests passed). Schedule P still lacks a 2025 source; PDF output open.
- 1040-NR / 8804: line 1k ties to Schedule OI item L; India student line 12 deduction; `form8804_schedule_a_part4.py` Part IV adjusted seasonal method and required installments (6 tests; 76 focused tests passed). 2025 Form 8813/8804-8805 instructions are not served (404), so Form 8813 stays unbuilt.
- Form 1120 foreign tax: reviewed Form 1118 result feeds Schedule J line 5a, moves to top-level `form_1118`, refuses duplicate manual line 5a, and prints an attachment citation; 125 focused 1120 tests passed. Full A/B/H/K path remains open.
- States: Virginia Form 760 lines 19-36 (payments, overpayment, refund, penalties, use tax) with 5 new tests; 46 focused state tests passed. PDFs present locally cover AL, FL, GA, MS, NC and VA; KY 740, OK 511, GA 600/600S and AL 20C/BPT remain unobtainable (HTTP 403/404 or no printed PDF).
- Verification: full `python3 -B -m unittest discover -s tests -q` ran 4,408 tests: 0 failures, 25 errors (all `ModuleNotFoundError: No module named 'tkinter'`), 25 skipped. Focused suites above also passed, and `py_compile`/`git diff --check` passed on the changed modules.

## 2026-12-19 state and local returns pass
- Alabama Form 40 lines 18-35 (additional taxes, campaign contributions, payments, penalties, overpayment, credit and refund) with 3 new tests; North Carolina D-400 lines 20-34 (withholding, estimated/extension/entity payments, amended lines, penalties, overpayment, designations and refund) with 4 new tests; West Virginia IT-140 lines 11-28 and South Carolina SC1040 lines 16-34 with 3 new tests each; Mississippi Form 80-105 page 2 lines 38-66 with 4 new tests; Georgia Form 500 lines 32-46 and Florida F-1120 lines 14(a)-(d)/16(a)-(b)/18-19 with 3 new tests each.
- Sources: pinned 2025 Alabama booklet/form, NC D-400/D-401, Georgia IT-511, Florida F-1120/F-1120N, Mississippi 80-105/80-100; official 2025 West Virginia and South Carolina PDFs downloaded into gitignored `references/state-local/` and matched to pinned SHA-256 hashes.
- Verification: all state test files (`tests/test_state_*.py`) plus registry passed; exact focused counts: AL 20, NC/registry 17, WV/SC/VA/registry 38, MS/registry 29, GA/FL 32, VA/registry 8. Still open: see COMPLETION_CHECKLIST 11.6-11.10 and KNOWN_ISSUES state update; Kentucky 740, Oklahoma 511, Georgia 600/600S and Alabama 20C/BPT source PDFs remain unobtainable; Arkansas, Tennessee, Louisiana, Texas and remaining Virginia work were not completed in this pass.

## 2026-12-19 second pass: items 4-9 (printing, import, review gate, security, release upkeep, practice management)

- Item 4 printing: `taxora/form1040_pdf.py` builds the 2025 Form 1040 official PDF set with mapped schedules, caption/reconciliation validation, required line-triggered attachments and `build_return_set` ordering (4 tests, including pinned-template client set). Focused print/PDF suite 50 tests OK (2 skipped).
- Item 5 import: `taxora/prior_year_rollover.py` (strict prior-year package to unposted next-year opening package with digest; 6 tests) and `taxora/data_import.py` (W-2, 1099-INT/DIV and trial-balance CSV/JSON proposals with source evidence for `import_validation`; 8 tests). 25 focused import/engagement tests OK.
- Item 6 review gate: `taxora/filing_readiness.py` (blocker aggregation, required attachments, reviewer sign-off bound to revision, batch preflight, deterministic digest, `can_efile` always false) and `taxora/return_review.py` (checklist and headless review workspace model following the project design system); 17 tests; 41 focused review/diagnostic/package tests OK.
- Item 7 security/firm use: `taxora/firm_access.py` (role permission matrix and `GuardedStore` with actor-aware audit) and `taxora/autosave.py` (`AutosaveCoordinator` with revision acknowledgement, conflict refusal, resolution); `storage.py` methods accept optional `actor`; 9 new tests and 88 storage/security tests OK.
- Item 8 distribution/upkeep: `taxora/support_bundle.py` (redacted diagnostics), `taxora/update_check.py` (HTTPS manifest and SHA-256 verifier, review-only no auto-install), `scripts/release_check.py` (version/spec/notes/workflow/pins check, passes on repo); 19 tests OK.
- Item 9 practice management: `taxora/practice.py` (workflow statuses/transitions, assignments, due dates/extensions, document requests, billing/AR aging, e-signature evidence, summary, headless view model); 16 tests OK.
- Verification: focused suites 192 tests OK (2 skipped) plus 35 tests OK; `scripts/release_check.py` exit 0; `py_compile`/`git diff --check` OK. Full `python3 -B -m unittest discover -s tests -q` ran 4,510 tests: 0 failures, 25 errors (all `ModuleNotFoundError: No module named 'tkinter'`), 25 skipped.

## 2026-12-19 third pass: missing-feature research and closures (parallel workstreams)

- Printing / Form 1125-A and 1125-E: new hash-pinned field maps `data/pdf_field_maps/1125a-2025.json` (25 fields) and `1125e-2025.json` (125 fields) built from the pinned 2025 IRS PDFs; `taxora/form1125a_pdf.py` and `taxora/form1125e_pdf.py` validate/reconcile the built results (line 6 = 1-5, line 8 = 6-7; 1125-E line 2 = column (f), line 4 = 2-3, at most 20 officers) and fill the official forms. `form1120_pdf.py` and `form1120s_pdf.py` now attach them when the return sources include them; attachment sequence table records no printed sequence. Tests: `tests/test_form1125_pdf.py` 12 tests, included in 44 focused tests OK.
- Printing / Form 1120-S page 5: the positional p5 keys in `data/pdf_field_maps/1120s-2025.json` were replaced with verified semantic keys (M1.1-M1.8, detail rows 3a/3b/5a/6a with `.r1`/`.r2` continuation rows, and M2.<a-d>.<1-8> for all 32 Schedule M-2 cells). `taxora/form1120s_pdf.py` now prints Schedule M-1 lines 1-8 (detail 3a/3b only when the printed detail inputs were given) and Schedule M-2 lines 1-8 columns (a)-(d). Verified by rendering the filled page 5: every amount landed in its printed box. `taxora/form_screens.py` titles and tests updated.
- Printing / Form 1065 official set: `taxora/form1065_pdf.py` adds `build_1065_pdf`, which builds Form 1065 pages 1-6, one K-1 per partner and derived required attachments (4562, 4797, 8825, Schedule D for 1065, K-1s) through `build_return_set` and `pdf_fill`, with IRS sequence ordering, whole-dollar rounding and refusals for missing/empty required attachments; unprinted attachments/statements are listed in the manifest. Tests: `tests/test_form1065_pdf_set.py` 11 tests; combined 1065/1040 print run 98 tests OK (2 skipped).
- State / Alabama Form 40: income lines 5a-10 added from the pinned 2025 Form 40 (line 7 = page 2 Part I lines 1-7; line 9 = Part II lines 1a-15; line 8 = 5b+6+7; line 10 = 8-9), line 5a withholding feeds line 22, negative AGI and mismatched totals refused. Tests: 4 added in `tests/test_state_al_form40.py`.
- State / Georgia other-state credit: new `taxora/state_ga_other_state_credit.py` implements the IT-511 page 34 Worksheet for Other State(s) Tax Credit (full-year lines 1-11, part-year 1-9, 5.19% rounded to whole dollars, fail-closed refusals); not yet wired to Form 500 line 18. Tests: `tests/test_state_ga_other_state_credit.py` 3 tests. All state tests: 320 OK (1 skipped).
- Import / .taxora direct read: `taxora/storage.py` adds `ClientStore.open_readonly` (SQLite mode=ro; validates app id, schema, integrity, audit chain and draft history without migrating or writing). `taxora/data_import.py` adds `read_taxora_client`, `extract_prior_year_from_taxora` (strict prior-year package through `prior_year_rollover`) and `read_documents_from_taxora` (refuses clearly: schema v2 has no W-2/1099 document table). Tests: 6 added in `tests/test_data_import.py` including byte-for-byte no-write checks.
- Form 1040-NR: `taxora/form1040nr_schedule_a.py` result now carries `filing_status` and `line11b`; `form1040nr_return.tax_lines` validates a supplied Schedule A result (filing status, line 11b tie, line 8 = 1b+5+6+7, complete dict) before it feeds line 12, keeping the India-student standard deduction and duplicate-line-12 refusals. Tests: 5 added in `tests/test_form1040nr_return.py`.
- Firm persistence: new `taxora/firm_directory.py` (SQLite `*.taxora-firm`: firm name, users with id/name/role/active flag, revision counter, hash-chained audit log, `MANAGE_USERS` actor checks, duplicate and last-owner protection, `guarded_store` helper; no credentials stored - authentication is out of scope) and `taxora/practice_store.py` (SQLite `*.taxora-practice`: saved/loaded `PracticeManager`, schema version, canonical digest, hash-chained audit, transactional rollback). Tests: `tests/test_firm_directory_practice_store.py` 13 tests.
- Verification: focused run across all changed areas 247 tests OK (2 skipped) plus later map/screen run 170 tests OK (1 skipped); filled 1120-S page 5 and page 5 labels rendered and inspected. Full-suite verification: 0 failures; 25 errors, all `ModuleNotFoundError: No module named 'tkinter'`; Ran 4,568 tests with 0 failures, 25 errors (all tkinter), 25 skipped.

- Final verification (third pass): focused print/map/screen run 95 OK (2 skipped), state tests 320 OK (1 skipped), import/NR/storage 54 + 58 OK, firm/practice 64 OK, release check exit 0. New research summary: `docs/missing-features-research.md`.

## 2026-12-19 tax year 2024 pass

- Sources: 198 official 2024 IRS PDFs downloaded to gitignored `references/federal/irs/2024/` and pinned in `data/irs-2024-pdf-sha256.json` (77 names returned 404 and are listed as failed, not pinned); `tests/test_source_pins_2024.py`.
- Individual 2024: `taxora/year_rules.py` (2024/2025 cited values); generated `tax_table_2024.py` (2,062 rows) and `eic_table_2024.py` (1,337 rows) from pinned `i1040gi--2024.pdf`; `eic_2024.py`; year=2024 paths in regular tax, AMT (`amt_2024`), standard deduction (2024 Schedule 1-A refused), Schedule SE ($168,600 wage base), NIIT; credits/limits for 8863, Schedule 8812 (CTC $2,000), EIC, Section 179 ($1,220,000/$3,050,000/$30,500), bonus depreciation 60%, listed property, Form 4562 Part VI/Section C and Form 4797 Part III/IV. `form1040_from_data(..., tax_year=2024)` uses the 2024 table, QBI, AMT, 8863, 8812 and EIC; refuses 2024-absent/unsupported items.
- 1040 PDF: 2024 maps for 1040, Schedules 1/2/3/A/B/C/D/E/SE/8, 8949, 6251, 8960, 8863, 8995, 8995-A, 4562, 4797 (with 2024 captions), `form1040_print_2024.py`, and `build_1040_pdf(..., year=2024)`.
- Business 2024: Form 1120 chain/return/PDF (21%, 80% NOL, 2024 Schedule J shape; 2025-only workpapers refused); Form 1120-S chain/return/PDF (366-day leap-year allocation, 2024 Schedule K/L/M-1/M-2/K-1/Schedule B text); Form 1065 chain/return/PDF (2024 page 1 line 32 and schedules); 2024 maps for 1120, 1120-S, 1120-S K-1, 1065, 1065 K-1, 1125-A, 1125-E; 1120-H 2024 was already present. Refused for 2024: varying-interest/interim-closing/special allocations/704(c)/property distributions, K-2/K-3, 8825, Schedule D for 1065, 4562 workpaper and 2025-only workpapers.
- Coverage: five 2024 partial packages added (individual-deductions, regular-income-tax, qualified-dividends-capital-gain-tax, individual-tax-chain, 8995); registry partial count is 61, updated in the registry tests.
- Verification: focused 2024 and touched 2025 suite 341 tests OK (2 skipped); full suite ran 4,699 tests: 0 failures, 25 errors (all `No module named 'tkinter'`), 25 skipped. Release check exit 0. Not done for 2024: state returns, niche federal returns, 1041/990/706/709/1040-NR, the 1040 Schedule D/A/8889/8995-A paths, 2024 Schedule D Tax Worksheet, Schedule EIC 2024 filer/child tests, and UI verification. See `YEAR_2024_STATUS.md`.

## 2026-12-19 whole-program audit, UI/UX polish and Windows release build

- Audit scope: calculation bugs, 2024/2026 coverage, workspace and entry-screen UI/theme, synthetic example chains, packaging, workflow and release docs. Tk and Xvfb were installed under `/tmp` only (not in the repo) so real-window UI tests and screenshots could run; no Windows or Wine is available here.
- Core fixes: `form1040_from_data.py` QSS QBI simplified thresholds corrected (`QBI_SIMPLE_LIMIT` MFJ 39,460.00 and `QBI_SIMPLE_LIMIT_2024` MFJ 38,390.00) with tests in `test_year_2024_from_data.py`, `test_year_2026_from_data.py` and `test_form1040_from_data.py`; `coverage.py` adds five 2026 partial entries; five 2024/2026/2027 coverage expectations and the 2026 scope in `test_regular_tax_cli.py` updated.
- UI fixes: `ui_theme.py` adds header/sidebar/status and nav/button/input styles; `ui/workspace.py` now has branded header/status/sidebar with active navigation, settings persistence (`workspace-settings.json`), Light/Dark plus Green/Blue themes, Ctrl+N/O/F/S and F6/Shift+F6 shortcuts, form search filter, selected-form title, autosave (1800 ms debounce), close guard, restore overwrite prompt, broader error guard and styled client/library/settings screens; `ui/return_entry_screen.py` adds palette/change callbacks, field refresh, severity colors, right-aligned money entries, caption wrapping and a scrollbar, and fixes Form 709 donee enable/disable plus dead code. `tests/test_ui_workspace_wiring.py` updated for the new entry constructor.
- Example fixtures: `examples/1120-s-allocations-2025-synthetic.json` and the eight linked K-1 example chains now include every Schedule K line (`ALL_LINES`) with zero amounts, reviewed flags and source ids; nested allocation/basis/loss/NOL/income/tax digests and top-level `review_digest`/`sha256` in `taxora/workpaper_viewer.py` recomputed. `test_workpaper_viewer`, all linked-K1 integration modules and `test_business_workpapers` pass.
- Windows packaging: `packaging/taxora.ico` added (7 sizes); `packaging/taxora-1.0.0.spec` uses the icon, `console=False`, and bundles `taxora/_corporate_nodes/rule_packages`; `packaging/taxora_launcher.py` gives windowless builds safe stdout/stderr sinks; `.github/workflows/windows-exe.yml` adds a `release_tag` dispatch input, release version check, focused tests, windowed `--version` startup smoke test, and create-or-update release attachment. Docs updated: `RELEASE_NOTES.md` (v1.0.0), `docs/release-notes.md`, `README.md`, `ROADMAP.md`, `REMAINING_WORK.md`, `YEAR_2026_STATUS.md`.
- Verification: focused suite 158 tests OK; real Tk/Xvfb UI run opened a synthetic client, filtered to Schedule C (Form 1040), verified wrapped captions and the status bar (`Opened Smith, Jane.`), and saved a fresh screenshot at `.artifacts/final-ui.png` (gitignored); focused UI/coverage rerun 28 tests OK. Full suite with Tk/Xvfb: `Ran 4906 tests in 371.080s - OK (skipped=15)`. `python -B -m compileall -q taxora packaging scripts tests`, `git diff --check` and `python -B scripts/release_check.py` passed.
- Not verified: Windows exe build/startup and real-window click-through on Windows (workflow runs on GitHub Actions); code signing and owner judgment calls remain open in `REMAINING_WORK.md`.

## 2026-12-19 tax year 2026 Schedule EIC and Form 6251 AMT

- Added `taxora/schedule_eic_2026.py`: 2026 Schedule EIC child tests (2026 age cutoffs, residency exception and field names) and EIC Steps 1, 3 and 4, using `eic_2026`; wired the filer/child path into `form1040_from_data(tax_year=2026)` while keeping the direct-input EIC path.
- Added 2026 Form 6251 AMT: `taxora/year_rules.py` 2026 AMT values (exemptions $90,100 / $140,200 / $70,100; 50% phase-out over $500,000 / $1,000,000 / $500,000; 26/28% bracket $244,500 / $122,250 with $4,890 / $2,445 subtraction; Part III line 19/25 amounts) and `taxora/amt_6251.py` `amt_2026` with Schedule 1-A line 43 in line 1a, line 2b refund from Schedule 1 line 1 or 8z, and a refusal for MFS line 4 over $640,200 until the 2026 instructions are posted. Wired AMT into `form1040_from_data(tax_year=2026)` so it flows to Schedule 2 line 2 and Form 1040 lines 17-18; user-entered 2026 Schedule 2/3 lines and nonzero Schedule 1-A line 43 stay refused.
- Tests: new `tests/test_schedule_eic_2026.py` (2026 dates, credits from the 2026 EIC Table, eligibility stops); 2026 AMT cases in `tests/test_amt_6251.py` and `tests/test_year_2026_from_data.py`; 2026 rules checks in `tests/test_year_2026_individual.py`. Updated docs `YEAR_2026_STATUS.md`, `KNOWN_ISSUES.md`, `RELEASE_NOTES.md`, `docs/release-notes.md`, `README.md`, `ROADMAP.md`, `REMAINING_WORK.md`, `COMPLETION_CHECKLIST.md`.
- Version 1.0.1: `taxora/__version__.py`, `packaging/taxora-1.0.1.spec` (renamed from 1.0.0), `tests/test_version.py`, and release notes updated.
- Verification: focused suite `test_schedule_eic_2026 test_schedule_eic_2025 test_year_2026_from_data test_year_2026_individual test_amt_6251 test_form1040_from_data test_version test_release_check test_regular_tax_cli test_year_2024_from_data`: `Ran 154 tests - OK`; `python -B scripts/release_check.py`, `python -B -m compileall -q taxora packaging scripts tests` and `git diff --check` passed. Full suite was not rerun for this incremental change.
- Not verified: Windows exe build/startup and real-window click-through on Windows (the release workflow runs on GitHub Actions); no native Windows/Wine here.

## Session: 2025 unverified forms and 1120-S refusals
- Forms 8867, 5472, 8858 and 8938: no 2025 revision is published. Per owner decision they use the 2026 reference copies (sha256 matches the pins in `data/irs-v1-sources-sha256.json`). Outputs carry "2026 form revision used for tax year 2025 - unverified"; the coverage registry marks them partial with that note; `KNOWN_ISSUES.md` lists each one. Covered by `tests/test_unsupported_forms_2025.py`.
- Form 1120-S line 5, line 20 and schedule refusals (`form1120s_other_income`, `form1120s_other_deductions`, `form1120s_schedules`) now use `diagnostics.refuse` with form, line and fix. 43 plain refusals converted; 119 plain `ValueError` sites remain reachable from the four return entry points.
- Full suite: the same 139 pre-existing failures and 21 collection errors as base 01d7a49 (missing tkinter, reference PDFs and pypdf). No new failures.
- 2026 Form 8995-A (fail closed): `taxora/form8995a.py` takes `tax_year` (default 2025) and refuses other years, because the 2026 Form 8995-A and i8995a are not pinned in `data/irs-2026-pdf-sha256.json`. `form1040_from_data.py` passes the year through. Tests: 2026/2024 refusal and 2025 default in `tests/test_form8995a.py`. Focused run: test_form8995a, test_form1040_from_data, test_year_2026_from_data, test_source_pins_2026, test_coverage: 54 passed, 1 skipped. Full suite: 4744 passed; 138 failures and 21 collection errors are missing gitignored `references/` PDFs and missing `tkinter` in this worktree, unrelated.
- 2026-12-22 (1.2 item 8.1): S-portion ESBT Schedule I built for ESBT Tax Worksheet line 14b (`s_portion_schedule_i`, `schedule_i(esbt=True)`, `s_portion_tax_with_schedule_i`, Schedule G `esbt_s_portion['schedule_i']`). Pinned sources: f1041si--2025.pdf and i1041si--2025.pdf (hashes in data/irs-2025-pdf-sha256.json, verified); i1041--2025.pdf ESBT Tax Worksheet. Hand-checked tests in tests/test_form1041_esbt_s_portion.py and tests/test_form1041_schedule_i.py; 117 focused 1041 tests pass. Full suite: 140 failures and 21 collection errors, all from missing references/ PDFs and tkinter in this worktree, none in 1041 files.
- 2026-12-22 (v1.0 verification): Schedule M-3 (Form 1120) 2025 revision checked. The pinned `f1120sm3-2025.pdf` (sha256 2e53aa4f...) is Rev. December 2019 and is byte-identical to the current irs.gov/pub/irs-pdf/f1120sm3.pdf. The IRS 2025 instructions (i1120sm3--2025.pdf, sha256 0bf816d0..., Rev. June 2025) say "For use with the December 2019 revision of Schedule M-3". No newer 2025 form revision exists, so the pins and `data/pdf_field_maps/1120sm3-2025.json` are unchanged. Test `tests/test_schedule_m3_2025_revision.py` (6 tests; 4 skip when references/ PDFs are absent; all pass with them present).
- 2026-12-22 (post-1.0 state work, Mississippi 80-105): lines 21 and 22 built in `taxora/state_ms_use_catastrophe.py` (consumer use tax 7%, catastrophe savings tax 2.5% with the two alternative exemptions) and fed into line 23 by `prepare_resident_2025` (optional reviewed results; default unchanged). Sources: `80105258.pdf` and `80100251.pdf` downloaded from dor.ms.gov into gitignored `references/state-local/US-MS/2025/`; SHA-256 match `data/ms-2025-sources-sha256.json`. Tests: `tests/test_state_ms_use_catastrophe.py` (11 tests: 9 hand-checked and refusal, the hand-checked ones skip without TAXORA_STATES=1, gate refusal always). Lines 18, 19, 26, 30, 36 and Schedule N and itemized deduction remain open (KNOWN_ISSUES V1-MS80105-21-22).

- 2026-12-22 (LA instruction pin reconciled): the former IT-540 instruction pin `79a918...` matched neither downloaded 2025 file. Repointed to `IT540i-WEB-2025-Revised-7-26.pdf`, SHA-256 `b301af5be15b42c50f92c8849f36ab251ed84ca509858927775857f84967fbe2`, whose printed Line 13 and Lines 18-22 text matches the rules. No tax figure changed. KNOWN_ISSUES item 1 closed.

## 2026-12-22 document intake (basic OCR pipeline, review-only)
- Added `taxora/document_intake/`: `text_source.py` (PyMuPDF text layer; OCR adapters for tesseract and PaddleOCR used only on pages with no text layer; "OCR backend unavailable" refusal per page when none is installed), `extractor.py` (deterministic: W-2 boxes 1 and 2, 1099-INT box 1, 1099-DIV box 1a, 1099-NEC box 1; Decimal strings; high/medium confidence; ambiguous or missing matches produce no value), `checks.py` (tax year, recipient/payer identifier and repeated-hash flags; flag only), `llm_hook.py` (interface only; disabled by default), `pipeline.py` (`run_intake` returns an `IntakeReport` with `needs_review` proposals; `written` is always False).
- Proposals map to existing reviewed line keys: W-2 box 1 to 1040 line 1a, W-2 box 2 to 1040 line 25a, 1099-INT box 1 to 1040 line 2b, 1099-DIV box 1a to 1040 line 3b, 1099-NEC box 1 to 1040sc line 1. Any other target reads "no mapped line yet".
- Fixtures: synthetic text pages in `tests/fixtures/document_intake/` (fake SSNs 900-00-000x, EIN 98-7654321). PDFs are generated in the tests, since `*.pdf` is gitignored.
- Tests: `tests/test_document_intake.py`, 26 tests (extraction, missing, ambiguous, confidence, wrong-year and identity flags, duplicate hash, no-OCR refusal, fake OCR backend, mapping, disabled LLM hook). `python -m pytest tests/test_document_intake.py`: 26 passed.
- Not built: real OCR (neither tesseract nor PaddleOCR installed here; adapters untested), a real LLM adapter, real form layouts beyond the synthetic text, and any write path into a return.

## 2026-12-22 draft staging for intake proposals
- Added `taxora/draft_entries.py`: intake proposals with a mapped line are written as DRAFT entries (line key, Decimal string value, source document SHA-256, page, matched text, confidence, flags, status `draft`, reviewer `none`) to one JSON file per return (`DraftStore`). Default directory is `<return data path>/draft_entries` when that path exists; otherwise an explicit directory is required. Unmapped proposals are skipped and reported.
- Re-import (`stage_report`) replaces only drafts with the same source document hash. `finalize` needs a named reviewer (not blank or "none") and a bool approve flag per entry; unknown ids or non-bool flags refuse with nothing written. Approved entries move to a separate `finalized` list with status `final`. Nothing finalizes automatically.
- Vision extractor: `VisionExtractor` Protocol and `DisabledVisionExtractor` default (not available; refuses). `propose_with` only proposes and never writes. No model is called.
- No `taxora` module imports `draft_entries`; a test checks this, and checks that 1040 figures are identical with and without drafts. Finalized values are not written into any return.
- Tests: `tests/test_draft_entries.py` (17 tests, synthetic hashes and values). `python -m pytest tests/test_draft_entries.py tests/test_document_intake.py`: 43 passed.
- Mississippi 2025 Form 80-105 lines 18 and 26 (UNVERIFIED): `taxora/state_ms_individual_credits.py` computes Form 80-160 (credit for tax paid to up to three states) and Form 80-161 line 3D, fed through `prepare_resident_2025` and refused unless `allow_unverified_credits=True`. Form 80-160/80-161 2025 are not pinned (official copies print Rev. 09/25 without a 2025 text; rules from pinned instructions 80100251.pdf). 19 hand-checked tests in `tests/test_state_ms_individual_credits.py` (TAXORA_STATES=1). Blockers and unblock steps: KNOWN_ISSUES.md V1-MS80160-161.
- K-3 Part IV partner's share, Sections 1-3 (2025, pinned f1065sk3 and i1065s23): `taxora/k3_part4_partner_share.py`, 15 hand-checked tests in `tests/test_k3_part4_partner_share.py` (with the Section 1-3 tests, 48 pass: `python -m unittest`). Pro rata by distributive share; line 14 copied at 10% or more, refused below; non-exact-cent shares refused (no pinned rounding rule). Blockers: KNOWN_ISSUES.md S-11.

- Schedule P (Form 1040-NR) 2025 return wiring (2026-12-22): `form1040nr_schedule_p.return_lines()` and `compute_income(schedule_p=...)` route Part II lines 8-18 to Form 1040-NR lines 7a and 8 per the pinned i1040nr text. Nonzero routed amounts are refused (Form 4797, 8949 and Schedule D not built); zero amounts add nothing. No Schedule P amount reaches a return line. Lines wired with amounts: none. Tests: `python -m pytest tests/test_form1040nr_schedule_p.py tests/test_form1040nr_chain.py tests/test_refusal_audit.py` 46 passed (plus 8 new). Full suite: 139 failures and 21 errors, the same failing tests as the base commit (tkinter missing here); the refusal audit report was regenerated for the new refusal sites. Pinned sources matched: i1040nr, f1040nrp, f1040nr (2025).

## 2026-12-22 encryption at rest and encrypted backups (v1.1)
- Existing AES-GCM code was hardened, not replaced. Password containers are now version 2 (KDF parameters in an authenticated header, scrypt n=2^17, new salt and nonce on every write); version 1 files and backups are still read, and v1 files are upgraded on next save. The raw-key formats are unchanged.
- Fixed: a failed save in `close()` discarded the session's edits; a leftover `.tmp` file blocked saving; `create_backup` was not atomic and could overwrite its source.
- Added: verified `migrate_to_encrypted` and `decrypt_to_plaintext`, CLI `--encrypt-client` / `--decrypt-client`, and a clear error when a plain open hits an encrypted file. `cryptography` was already a declared dependency.
- Tests: `tests/test_encryption_at_rest.py` (11 tests, synthetic data). Limits, including that a lost password means lost data: KNOWN_ISSUES.md.

## 2026-12-22: state units, second pass (branch work/state-units-2)

VA worksheets, AL 20C Schedules B/C/D-1/E, GA Form 600, FL F-1120 Schedules I-IV, SC and WV worksheets, NC Schedule A, AR lines 7 and 33-51; new pinned packages IL-1040 and PA-40. All gated by require_state_package. Evidence: `tests/test_state_*.py` 510 passed, 9 skipped with TAXORA_STATES=1; 82 skipped with the switch off (with audit tests), no failures. Open items are in KNOWN_ISSUES.md.
## 2026-12-22 2026 Form 1040 review-copy printing
- Mapped and visually checked the 2026 Form 1040 and Schedules 1, 2, 3 and 8812; added `taxora/form1040_print_2026.py`. Review copy only; returns needing Schedule 3-A are refused. Details: YEAR_2026_STATUS.md, KNOWN_ISSUES.md.
## 2026-12-22 encrypted clients in the preparer window and CLI backup/restore
- Preparer window: encrypted clients listed as ENCRYPTED, opened through a masked password dialog (`taxora/ui/password_dialog.py`), written to disk on each save/autosave/print/backup; "Encrypt selected..." and an offer after creating a real client. Encrypted clients back up under their password; restore keeps them encrypted. A failed close keeps the window open.
- CLI: `--backup-client CLIENT ARCHIVE` and `--restore-client ARCHIVE NEW_CLIENT` (password prompt for encrypted clients, `--backup-key` for plain ones). No new cryptography.
- Tests: `tests/test_encryption_ui.py` (8, under xvfb, synthetic data); dialog screenshots checked in light and dark. Limits: KNOWN_ISSUES.md.

## 2026-12-22 Local MCP server for the Atlas AI accountant

- `taxora/mcp_server/` (standard library only): Streamable HTTP with JSON responses on 127.0.0.1 with a bearer token and Host/Origin checks, plus `--stdio`. Six tools: list_clients, get_return, list_drafts, propose_line_values, propose_categorizations, search_official_sources. None approves, applies, deletes or exports; client files are opened read-only.
- Assistant entries are drafts marked `from_assistant` with the reason; approval needs explicit acceptance (CLI `--accept-flags`, GUI confirmation that repeats the reason) and an assistant value is never summed with another approved value. `draft_entries.py` now holds a lock file across each change.
- Tests: `tests/test_mcp_server.py` (synthetic data). Not tested: Atlas's own client, Windows, a real model. Setup and limits: docs/ATLAS_CONNECTION.md, KNOWN_ISSUES.md MCP-1.

## 2026-12-22 local vision-model adapter for scanned pages (branch work/ocr-real)
- Owner decision: a vision model reads scanned pages; the Tesseract work was dropped.
- `taxora/document_intake/vision.py`: off by default, `http://127.0.0.1:PORT` only, direct connection (no proxy, no redirects). Pages without a text layer go to it. Values carry page, the model's source text and its stated confidence (refused below 0.90), are flagged `from_vision_model`, and stay drafts until approved with the flag accepted.
- Intake now reads and renders with `pypdfium2` (a declared dependency) instead of PyMuPDF, which was not declared, so an install from `pyproject.toml` (the Windows exe build) would not have had it. PNG, JPEG and TIFF files are read with Pillow. The exe has not been rebuilt or run.
- Tests: `tests/test_vision_intake.py` (fake local server, synthetic pages). No real model was run; accuracy is unmeasured. Limits: KNOWN_ISSUES.md DI-1, DI-10 to DI-12.
## 2026-12-22: state resident returns, batch 3A (branch work/states-batch3a)

Added gated 2025 resident returns for AZ, CA, CO, CT, IA, ID, KS, MA, MT, ND, NE, NJ, NY (with New York City tax) and OR, each with pinned official sources and hand-checked tests. Printed tax table rows were checked in full by script for OR, CA and NY during the session (the script and extracted rows are not in the repository; the tests carry samples). UT is blocked (403). Open items: KNOWN_ISSUES.md STATE-3A and STATE-UT-1.
- 2026-12-22: Michigan MI-1040 bounded resident return built from third-party copies, labeled UNVERIFIED (not pinned, registry unsupported). See KNOWN_ISSUES MI-UNVERIFIED.

- 2026-12-22: Kentucky Form 740 bounded resident return built from third-party copies, labeled UNVERIFIED (not pinned, registry unsupported). See KNOWN_ISSUES KY-UNVERIFIED.

- 2026-12-22: Vermont IN-111 bounded resident return built from third-party copies, labeled UNVERIFIED (not pinned, registry unsupported). See KNOWN_ISSUES VT-UNVERIFIED.

- 2026-12-22: Maine 1040ME bounded resident return built from third-party copies, labeled UNVERIFIED (not pinned, registry unsupported). See KNOWN_ISSUES ME-UNVERIFIED.

- 2026-12-22: Rhode Island RI-1040 bounded resident return built from third-party copies, labeled UNVERIFIED (not pinned, registry unsupported). See KNOWN_ISSUES RI-UNVERIFIED.

- 2026-12-22: Utah TC-40 bounded resident return built from third-party copies, labeled UNVERIFIED (not pinned, registry unsupported). See KNOWN_ISSUES UT-UNVERIFIED.

## 2026-12-22 — Tax years 2018-2023: Form 1040 core (work/years-2018-2023)

Added `taxora/prior_years/` (Form 1040, Schedules 1-3 (1-5 for 2018), B, C, SE, standard deduction, Tax Table, computation and qualified dividend worksheets), one commit per year, each from that year's own IRS PDFs pinned in `data/irs-2018-2023-pdf-sha256.json`; tests `tests/test_prior_years_20YY.py` (25). Full suite with the reference archive linked: 5,837 passed, 220 skipped, 1 failed (`test_irs_manifest`: the shared local archive holds an unmanifested `f6765--2025.pdf`). Calculation only; scope and gaps are in KNOWN_ISSUES.md.

## 2026-12-22: niche corporate and entity calculations (branch work/niche-corp)

Added 2025 calculations from reviewed entries for Forms 4626, 1120-C, 1120-REIT, 1120-RIC, 1120-L, 1120-PC, 4720, 5227 and 1120-F, each with pinned IRS sources and hand-checked synthetic tests. None prints, has an entry screen or a coverage-registry row, or has been checked by a person. Open items: KNOWN_ISSUES.md NC-4626 to NC-1120F.

## 2026-12-22: niche international and remaining forms (branch work/niche-intl)

Added calculation or record modules for every remaining inventory row without one, except the corporate, 4626, 4720 and 5227 rows owned by another branch, 8813 (no 2025-era revision served), and 706 Schedule P and 8980 (deferred by owner). Pins for Forms 56, 8288 (and instructions) and 8979 are in `data/irs-niche2-2025-pdf-sha256.json`. Synthetic hand-checked tests only; no printing or screens. Limits: KNOWN_ISSUES.md NICHE-4 and NICHE-4B.

## 2026-12-22: corporate packages, Section G screen, passwords, approved values (branch work/f25-assembly)

- `taxora/corporate_books.py` and `--corporate-package`: 1120-C, F, L, PC, REIT, RIC with balance sheets and reconciliations (review copy).
- Form 6765 Section G entry dialog and printing of pages 3-4.
- Change and remove the password of an encrypted client (Clients screen and command line).
- Approved values now cover more 1040 lines and page 1 of 1065, 1120 and 1120-S.
- The two new interface pieces follow design-system/taxora/MASTER.md and the existing ttk theme; the UI UX Pro Max search was not run. Not checked by a person or on Windows. Open items: KNOWN_ISSUES.md ASM-1, V1-6765-SG.
## 2026-12-22: state depth pass (branch work/state-depth)

Added 2025 part-year or nonresident calculations (CA 540NR, NY IT-203, PA, IL Schedule NR, NC Schedule PN, VA 763, NJ-1040NR) and credits or schedules (NY IT-213 and IT-215 State part, PA Schedule SP, IL ICR and IL-E/EITC, OH Schedule of Credits lines, NC other-state credit) from official pinned sources. Calculation only, gated, no UI or printing, no second-person review. Open items: KNOWN_ISSUES.md "State depth pass" and STATE-* entries after it. Full suite with the local reference archive linked: 5,970 passed, 264 skipped, 1 failed (test_irs_manifest, unmanifested local PDF, pre-existing).

## 2026-12-23: supporting 2025 forms, screens and printing (branch work/r7-f25, stopped early for the state priority)

Added checked maps, captions, screens and print order for 21 supporting forms of the 1040, 1120, 1120-S and 1065 (list: COMPLETION_CHECKLIST.md 15.2a). Nothing calculates from these screens yet. The rest of the federal 2025 pass was not started.

Where to pick up:
1. `taxora/form_calcs.py` adapters for the new screens whose modules exist: 1-A (`individual_deductions`), 5329, 6781, 7203, 8889, 8993, 1040-X, 1120-X. Column cells are keyed `<line>.<column>` (for example `1.B`, `47.e`); `taxora/print_from_calc.py` accepts only plain line ids, so extend `_LINE_KEY` and `_lines_of` first.
2. New modules for Schedules H, R and J (sources pinned: f/i1040sh, f/i1040sr, f/i1040sj --2025).
3. Draft the remaining maps with `scripts/build_niche_maps.py <references folder> <form>`: 1065x 1045 1139 4136 8810 1118, then 1120f 1120l 1120pc 1120rei 1120ric 1120fsc 1120icd 4626 4720 5227 5471 8865 3468 1041a 1041v 8872 5768 8971 8979 8288 8288a 56 2848 8821 8822 8822b 8233 8833 706ce 5884c 7205 2439 8826. All drafted without error on 2026-12-23 and every source URL returned the pinned hash; the drafts were not committed because their pages were not looked at. Look at the render, then approve.

## 2026-12-25: batch 2 of 10+ checklist gaps (federal 2025 calculations, ledger, print maps)

- Schedule 1-A (Form 1040): `taxora/schedule_1a_1040.py` lines 1-38 from the pinned f1040s1a--2025.pdf; whole-dollar lines 11/19/28, MFS refusals and reviewed senior eligibility flags; 24 tests.
- Schedule H (Form 1040): `taxora/schedule_h_1040.py` screening A-C, lines 1-27, Section A/B state rows, Worksheet 1 late contributions and Worksheet 2 credit-reduction rows; 21 tests.
- Schedule J (Form 1040): `taxora/schedule_j_1040.py` lines 1-23 with the 2022-2025 tax rate schedules from the 2025 instructions; QSS treated as MFJ; the Schedule D Tax Worksheet path returns a review note when line 2b/2c is nonzero; 22 tests. One printed 2023 MFJ 24% base in the PDF text layer is $32,528.00 but the mathematically consistent value $32,580.00 is used (matches the next bracket $74,208.00); documented in the module and tests.
- Schedule N (Form 1120): `taxora/form1120_schedule_n.py` page 1 answers, attachment counts, line 6b country and line 7b/7c cross-checks, attachment list and schedule-required flag; 9 tests.
- Forms 1045 and 1139: `taxora/form1045.py` lines 10-34 and `taxora/form1139.py` lines 11-29 with 1-3 carryback year columns, claim lines, skip rules and overpayment lines; 19 tests (24 subtests).
- Fixed-asset ledger: `taxora/fixed_asset_ledger.py` now builds ADS straight-line recovery (`method: "ADS"`, `ads_recovery_years`) and mid-month real property (27.5/39/30/40 years or `property_kind: "residential_rental"`/`"nonresidential_real"`), including mid-month disposal fractions; 48 ledger tests with 23 subtests. Still open there: state schedules, section 280F recapture and partial-use dispositions.
- Calculate buttons: `taxora/support_calcs.py` and `taxora/form_calcs.py` now wire `1040s1a`, `1040sh`, `1040sj` and `1120sn` (24 Calculate forms in total). Schedule H Section B JSON row fields and text questions were added to the UI question widget path; tests in `tests/test_new_support_calcs.py`.
- Print maps: Forms 1045 and 1139 maps/captions/screens added from the pinned 2025 PDFs with claim lines and per-year before/after keys (`<line>.y<n><b|a>`), line 33 / line 29, and the applicable line 31/32 (1045) and 27/28 (1139) columns; reserved 1045 line 28 stays unmapped. `taxora/form_screens.py` lists both forms; `taxora/print_from_calc.py` has `form1045_lines` and `form1139_lines`; 7 map/flatten/PDF-fill tests. The pages were rendered and looked at; header and remaining boxes stay positional.
- Tooling: `scripts/build_field_maps.py` and `scripts/render_map.py` fall back to pypdfium2 when poppler is absent; `scripts/build_niche_maps.py` carries local caption helpers so it does not need pymupdf; `scripts/build_1045_1139_maps.py` rebuilds the semantic maps from the pinned PDFs.
- Verification: focused new/affected suites 134 + 19 adapter/Schedule N + 7 print map tests passed; combined run with existing Calculate/support tests passed 74 with 1 skipped (missing pinned PDF in that test); `python3 -B scripts/audit_refusals.py` regenerated `docs/REFUSAL_AUDIT.md` (7,613 sites), `--check`, `scripts/release_check.py` and `git diff --check` passed. Not verified: Tk real-window run, Windows, and a person's second review. Not built: Schedule J Schedule D Tax Worksheet path, Form 1045/1139 eligibility/direct deposit/letter detail.

## PR 25 review supplement v5
Includes v4 corporate and capital rollforwards rebased to PR 25. Adds 2025 issuer controls, per-owner review statements, Schedule E and passive loss links, and W-2 withholding transfers for selected state drafts. See docs/OWNER_FLOW_V5.md for scope and reproduction.

## PR 25 cumulative v6
Linked reviewed assets to rental expenses and passive losses. Added eight supplemental review routes with PDF output and nine synthetic requests. Focused tests exercised successful and refused requests including state warnings. See docs/SUPPLEMENTS_V6.md.

## Cumulative review v7
Added limited 2025 fiduciary and estate tax calculations, multi-country K-2/K-3 and foreign credit controls, reviewed wage pairs, rental bonus elections, a marked single-rental Schedule E draft, state packet workspace access and a Windows script. The 35 focused v6 and v7 tests passed on Linux with the IRS template available. See docs/EXPANDED_V7.md.

## 2026-12-30: business return printing and review fixes (branch claude/peaceful-fermi-49aqjv)

Added approval and filing copies for 1120 and 1120-H, draft stamps, page 1 addresses and statement pages; fixed Schedule L columns, K-1 identity boxes, screen labels, the emulator crash check and tracebacks in the filing command. A separate review found the first 1120-S/1120 gates unsafe; they now refuse what the printer cannot finish. Full suite: 8,853 passed, 47 skipped. Not verified: Windows, a real device, a qualified tax review.

## 2026-12-30: simple individual filing copies (1040, MS 80-105/80-107, LA IT-540)

Draft, approval and filing copy for wage-earner returns, with identity boxes printed. Texas blocked on the 2026 report forms. Not verified: Windows, a qualified tax review.

## 2026-12-30: approve-then-print for state forms; app names

Any 2025 state form with a print map can be approved and printed unstamped (8965 tests passed before the app rename). Android apps renamed. Verified 2026 IRS pins are current. Not verified: Windows, a real device, a qualified tax review.

## 2026-12-30: filing copies in the web and Android app

More > Filing copies, and an approve step on state forms. Verified: 8970 Python tests, web browser test, Chromium at 390px. Not verified: a real phone, Android emulator locally, Windows.
