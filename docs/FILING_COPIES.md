# Printing a copy to mail

Every filing copy is two steps: make a stamped draft, review it, then approve that exact draft.

**In the web or Android app:** More > Filing copies (to mail) for 1040, 1065, 1120, 1120-H, Mississippi and
Louisiana; More > State returns, under the state form, for other states. No digest is typed.

**From the terminal (Windows):**

```
python -m taxora.filing_approval --form FORM input.json draft.pdf
python -m taxora.filing_approval --form FORM input.json final.pdf --reviewer "NAME" --digest DIGEST
```

`examples/1040-filing-2025-synthetic.json` and `examples/1040-family-filing-2025-synthetic.json` are sample 1040 inputs.

The first command prints the digest. If anything in the input changes, the old digest no longer works.

| FORM | What it covers |
|---|---|
| `1065`, `1120`, `1120h` | Federal business returns within the printer's limits (see Form 1120-S below) |
| `1040` | Single, joint or head of household wage earners and retirees, standard or itemized deductions (see Form 1040 below) |
| `1040`, tax year 2026 | Simple returns with the standard deduction (see Form 1040 for 2026 below) |
| `ms-80-105`, `la-it540` | Simple resident wage returns, with identity boxes printed |
| `state` | Any other 2025 state form with a checked print map |

## Form 1040

In the web and Android apps, **More > Filing copies** asks for everything below on a typed form, and saves and loads it as
a return file. The Windows app has the same questions: open Filing copies and choose **Type a 2025 Form 1040...**.

| Entry | What it does |
|---|---|
| `dependents` | Up to ten, with those past the fourth on a statement page at the end. Each has names, SSN, relationship, `birth_date` and seven yes or no facts. Prints the dependents rows and Schedule 8812 with the child tax credit, the credit for other dependents and the refundable part. A qualifying child who lived mainly with the other parent also needs `form_8332` true, and that parent's signed form attached |
| `claims` | Needed with dependents or head of household. `form_8867` is `"not a paid preparer"` or `"prepared by hand"`: a paid preparer must attach that form |
| `released_children` | Up to three of the filer's own children who lived with the filer but whom the other parent claims with a signed Form 8332. They count for head of household, where the child's name prints below the filing status, and for the earned income credit with Schedule EIC. They are not dependents |
| `payroll_taxes_withheld` | W-2 box 4 (`social_security`) and box 6 (`medicare`) totals, and three `facts`. Needed for Schedule 8812 Part II-B, with three or more children under 17 and little earned income |
| `home_person` | Head of household through a listed dependent: `kind` is `parent` or `relative`, `dependent` is its number, and `facts` are the Publication 501 tests. A parent need not live with the filer |
| `filing_status: "hoh"` | Only for an unmarried filer with a listed qualifying child who lived with them |
| `filing_status: "mfs"` | With `separate`: the spouse's `first`, `last` and `ssn`, `spouse_itemizes`, `lived_apart_all_year`, `lived_apart_last_six_months` and two `facts` that must be true. Refused in community property states. Rentals, depreciation, tips, overtime, IRA deductions, HSAs, and the child care, education, saver's and earned income credits are not taken on a separate return |
| `filing_status: "qss"` | With `surviving_spouse`: five facts that must be true. Needs a listed qualifying child who lived with the filer |
| `other_income` | Schedule 1: `unemployment`, `taxable_state_refund`, `gambling_winnings`, `prizes`, `jury_duty_pay`, `alaska_dividends` and three `facts` that must be true. `confirm.other_income` stays false; it is about income not entered here |
| `tax_exempt` | `interest` for line 2a, and one fact in `facts` that must be true. Set `confirm.tax_exempt_interest` to true with it |
| `identity_pins` | The six-digit IRS PIN of the `taxpayer`, the `spouse` or both. Set `confirm.identity_protection_pin` to true with it |
| `age_blind` | For each filer: `born_before_1961_01_02`, `blind`, `ssn_valid_for_work`. Adds to the standard deduction and prints Schedule 1-A for the deduction for seniors. Set `confirm.age_65_or_blind` to true with it |
| `retirement` | `ira` and `pension` (each `gross` and `taxable`), `social_security` (net benefits, box 5) and five `facts` that must be true, including that no disability pension was paid before minimum retirement age. The taxable part of social security is figured |
| `earned_income_credit` | `birth_dates` of each filer, `months_lived_with_you` (one number for each dependent), `filer_ssns_valid_for_work`, `could_be_qualifying_child_of_another`, `form_8867` and six `facts` that must be true. Figures line 27a from the EIC Table and prints Schedule EIC. Needed when income is low enough for the credit, even if none is due. `confirm.claims_earned_income_credit` must match the result |
| `direct_deposit` | `routing_number`, `account_number` and `account_type` (checking or savings) for lines 35b to 35d. Without it the lines stay blank, and the IRS holds the refund and sends notice CP53E; a check may follow after about six weeks ([Taxpayer Advocate Service, January 2026](https://www.taxpayeradvocate.irs.gov/news/tax-tips/direct-deposit-changes-for-2026-could-affect-how-and-when-you-get-your-refund/2026/01/)) |
| `business` | One sole proprietorship. With a loss, `loss_all_at_risk` must be true, and the other income must be at least as large. `owner`, `profession`, `code`, `name`, `ein`, `address` (or `"same as the return"`), `accounting_method`, `started_in_2025`, `made_1099_payments` (and then `will_file_1099s`), `gross_receipts`, `returns`, `expenses` by Schedule C line number, `other_expenses`, `vehicle` with line 9, the owner's `social_security_wages` (W-2 boxes 3 and 7) and eight `facts` that must be true. `home_office` is the simplified method ($5 a square foot, up to 300): `home_square_feet`, `office_square_feet`, `months_used`, `gross_income_from_home` and six `facts`; `home_expenses` is actual expenses on Form 8829 instead, with the standard deduction only: the two areas, `first_used`, `owns_home`, `gross_income_from_home`, `indirect` and `direct` costs by form line, `carryover_operating`, `carryover_depreciation`, `home_basis`, `land_value` and eight `facts`. With either one, `no_home_office` is false. `sep` (`contribution` and three `facts`) and `health_insurance` (`premiums` and five `facts`) go on Schedule 1 lines 16 and 17; `no_health_insurance_or_retirement_plan_deduction` is then false. Enter meals after the 50% limit. Prints Schedules C, SE, 1 and 2 and Form 8995. A business that sells goods has `inventory`: `method` (`cost` or `lower`), `beginning`, `purchases`, `labor`, `materials`, `other_costs`, `ending` and two `facts` that must be true; set the fact `no_inventory_or_cost_of_goods` to false with it |
| `depreciation` | Equipment of that business: `equipment_2025` (rows with `description`, `acquired`, `placed_in_service`, `recovery_years`, `cost`, `section_179`), `older_equipment` (rows with `description`, `placed_in_service`, `recovery_years`, `basis`, `convention`), `section_179_carryover` and six `facts` that must be true; `no_depreciation_or_form_4562` is then false. Every 2025 item takes the special allowance (100%, or 40% if acquired before January 20, 2025). Prints line 13 and Form 4562; older items alone need no Form 4562. `vehicle` is a car or truck first used in 2025 (`description`, `acquired`, `cost`, `passenger_automobile`, `uses_actual_expenses`), or one first used in 2018 to 2024 (with `depreciable_basis`, `earlier_depreciation`, `first_year_business_percent`, `method` and `convention` in place of `acquired`), figured in Part V from the miles in `business.vehicle` |
| `adjustments` | Schedule 1 Part II: `student_loan_interest`, `educator_taxpayer`, `educator_spouse`, `early_withdrawal_penalty` and two `facts` that must be true. Taxora applies the limits |
| `ira_deduction` | For each filer: `contribution`, `covered_by_plan_at_work`, `age_50_by_end_of_2025`; and two `facts` that must be true. Refused unless the whole contribution can be deducted |
| `rentals` | Schedule E Part I: one to three `properties` (`address`, `type` 1, 2 or 4, `fair_rental_days`, `rents`, expense lines `5` to `19`, and `prior_unallowed_loss`), `made_1099_payments`, `will_file_1099s`, `other_expense` and ten `facts` that must be true. Line 18 is your own depreciation figure, except for a building first rented in 2025: give `building_first_rented` and `building_basis` and Taxora fills Form 4562. `new_appliances` is the cost of appliances, carpets and furniture bought after January 19, 2025, deducted in full. Form 8582 is attached when a loss is limited or carried over; its Part VIII column (b) is what carries to 2026 |
| `high_income` | Needed when Medicare wages and business earnings are over $200,000, or income is over $200,000 ($250,000 on a joint return): `medicare_tax_withheld` (box 6 of every W-2), `state_tax_on_investment_income` (part of the Schedule A amount, or 0) and three `facts` that must be true. Prints Forms 8959 and 8960 and Schedule 2 lines 11 and 12 |
| `business_deduction` | Needed with a `business` when taxable income before the deduction is over $197,300 ($394,600 on a joint return): `specified_service`, `w2_wages` the business paid its employees, `property_basis` (original cost of its depreciable property) and four `facts` that must be true. Prints Form 8995-A instead of Form 8995, and its Schedule A for a specified service business in the phase-in range |
| `income.section_199a_dividends` | Box 5 of every Form 1099-DIV, part of `dividends` and never part of `qualified_dividends`. Adds to the deduction on Form 8995 or 8995-A, with or without a `business` |
| `savers_credit` | Form 8880: `ira` and `deferrals` for each filer, `distributions` (retirement withdrawals since January 1, 2023, both filers' together on a joint return) and four `facts` that must be true. The credit goes on Schedule 3 line 4, after the child care and education credits |
| `foreign_accounts` | With `confirm.foreign_accounts` true: `fbar_required` (whether FinCEN Form 114 must be filed), `countries` separated by commas when it must, and three `facts` that must be true. Fills Schedule B Part III, even without interest or dividends |
| `marketplace` | With `confirm.marketplace_insurance` true: `region` (`48`, `AK` or `HI`), `same_every_month`, then `annual` (`premiums`, `benchmark` and `advance` from Form 1095-A line 33, columns A, B and C) or `months` (rows with `month` 1 to 12 and the same three amounts), and seven `facts` that must be true. Prints Form 8962; a credit goes on Schedule 3 line 9 and a repayment on Schedule 2 line 1a |
| `home_energy` | Costs (`solar_electric`, `solar_water`, `small_wind`, `geothermal`, `battery`, `insulation`, `audit`) and `carryforward_2024`, each `"0"` for none; `products` rows of `kind`, `qmid` (the maker's four characters) and `cost`; ten `facts` that must be true. Prints Form 5695, with the credits on Schedule 3 lines 5a and 5b |
| `land_exchange` | One swap of investment land for other land (Form 8824): `gave_up` and `received` (what and where), the dates `acquired`, `transferred`, `identified` and `received_on`, `basis`, `value_received`, `cash_received`, `cash_paid`, `debt_given_up`, `debt_taken_on`, `exchange_costs`, and `facts`. A taxed gain goes to Schedule D line 4 or 11 |
| `installment_sales` | One to five `sales` of property that was never depreciated, with `description`, `personal_use`, `acquired`, `sold`, `selling_price`, `debts_assumed`, `basis`, `selling_expenses`, `payments_this_year` and `payments_earlier`; and `facts`. Prints a Form 6252 for each sale and Schedule D line 4 or 11 |
| `child_income` | 2025 only. The parents' election to report a child's income: one to six `children` with `name`, `ssn`, `interest`, `ordinary_dividends`, `qualified_dividends` and `capital_gain_distributions`; and `facts`. Prints a Form 8814 for each child, Schedule 1 line 8z and Form 1040 line 16. Not with `earned_income_credit`, `high_income`, `marketplace`, `foreign_tax` or `claimed_by_another` |
| `adoption` | 2025 only. One to three `children` with `first`, `last`, `birth_year`, `ssn` (or ATIN or ITIN), `disabled`, `special_needs`, `foreign`, `final` (`2025`, `before_2025` or `no`), `expenses` and, if Form 8839 was filed for the child before, `used_before`; `carryforward_from_2024`; and `facts`. Prints Form 8839, Schedule 3 line 6c and Form 1040 line 30 |
| `uncollected_tax_wages` | Pay from a firm that withheld no social security or Medicare tax (Form 8919): up to five `firms` for each filer, with `who`, `firm`, `ein`, `reason` (A, C, G or H), `form_1099`, `wages` and, for reasons A and C, `letter_date`; `social_security_wages` for each filer; and `facts`. Not with a business, a farm, a Schedule K-1, `high_income` or `unreported_tips` |
| `unreported_tips` | Tips an employer wasn't told about (Form 4137): `employers` rows of `who`, `employer`, `ein`, `received` and `reported`; for each filer `under_20_in_a_month` and `social_security_wages`; and `facts`. Not with a business, a farm, a Schedule K-1, `high_income`, `tips` or `tips_by_employer` |
| `farm_rental` | One farm rented for a share of the crops or livestock, with a profit (Form 4835): `actively_participated`, `ein` if any, `income` and `expenses` by Form 4835 line, up to seven `other_expenses` rows of `name` and `amount`, and `facts`. Prints Schedule E lines 40 to 42. Not with `rentals` or `k1_income` |
| `farm` | One cash-method farm: `owner`, `activity`, `code`, `ein` if any, `made_1099_payments` (and `will_file_1099s` when true), `income` and `expenses` by Schedule F line, up to six `other_expenses` rows of `name` and `amount`, the owner's `social_security_wages`, `loss_all_at_risk` (true) exactly when there is a loss, and `facts`. Not with a business, a Schedule K-1 or `business_deduction` |
| `claimed_by_another` | For a single filer someone else can claim, with `confirm.claimed_as_dependent` true. Holds `form_8615_not_needed`, true or false, which matters only when more than $2,700 of the income isn't earned. When it is false and the income is over that, a 2025 return also needs `parent`, which prints Form 8615: `name`, `ssn`, `filing_status`, `taxable_income`, `tax` (Form 1040 line 16), `other_children_line_5` and two `facts`. The standard deduction becomes earned income plus $450, at least $1,350. Refused with it: dependents, Schedules K-1, student loan interest, HSAs, Marketplace coverage, and the earned income, education and saver's credits |
| `excess_social_security` | `employers`, rows of `who` (`taxpayer` or `spouse`), `employer` and `withheld` (W-2 box 4), for each person whose two or more employers together withheld more than $10,918.20 ($11,439 for 2026); and one fact, `no_railroad_retirement_tax_withheld`. Goes on Schedule 3 line 11 |
| `extension_payment` | The amount paid with Form 4868. Goes on Schedule 3 line 10 |
| `foreign_tax` | `tax_paid` from Forms 1099-DIV box 7 and 1099-INT box 6, up to $300 ($600 joint), and five `facts` that must be true. Goes on Schedule 3 line 1, without Form 1116 |
| `ira_basis` | For `taxpayer`, and `spouse` on a joint return: `nondeductible`, `paid_in_2026`, `earlier_basis`, `year_end_value`, `distributions`, `converted`, `roth_distributions` and `roth_contributions`, each `"0"` for none; and six `facts` that must be true. `retirement.ira` covers all the withdrawals and conversions, and its taxable amount must agree. Prints a Form 8606 for each filer who needs one |
| `household` | With `confirm.household_employment` true: `employer`, `ein`, `paid_one_employee_2800` (then `wages`), `income_tax_withheld`, `paid_1000_in_a_quarter` (then `unemployment`: `state`, `contributions`, `federal_unemployment_wages` and three `facts`) and three `facts` that must be true. Prints Schedule H; the tax goes on Schedule 2 line 9 |
| `second_business` | A second sole proprietorship, of the same owner or the other spouse, with the entries of `business` except `home_office`, `home_expenses`, `sep` and `health_insurance`. All eight `facts` must be true. Prints a second Schedule C, and a second Schedule SE when the owners differ |
| `rollovers` | `ira` and `pension` money rolled over, `"0"` for none, and three `facts` that must be true. Checks the Rollover box on line 4c or 5c |
| `charitable_ira_gifts` | Gifts an IRA paid to charity (QCD) for `taxpayer`, and `spouse` on a joint return, up to $108,000 each, and five `facts` that must be true. Checks the QCD box on line 4c |
| `public_safety_premiums` | The `amount` of a retired public safety officer's premiums, up to $3,000, and four `facts` that must be true. Checks the PSO box on line 5c. With any of these three, set the retirement fact `no_rollover_qcd_or_pso` to false; the gross amounts in `retirement` include the money and the taxable ones don't |
| `k1_income` | `schedules`, one row for each Schedule K-1: `kind` (`partnership`, `s_corporation` or `trust`), `owner`, `name`, `ein`, `business_income`, `rental_income`, `other_rental_income`, `takes_part`, `qualified_business_income` and `amt_adjustment`, with `"0"` for none; `guaranteed_payments` and `self_employment_earnings` for a partnership; `distributions` for an S corporation, and when there is one, `beginning_basis`, `contributions`, `interest`, `dividends`, `capital_gains`, `nondeductible_expenses` and `stock_acquired` (`original`, `purchased`, `inherited` or `gift`); `social_security_wages` (the partner's W-2 boxes 3 and 7) with any self-employment earnings; and six `facts` that must be true. Prints Schedule E page 2, Schedule SE for a partner's earnings, and Form 7203 for a distribution |
| `hsa` | Form 8889 for one health savings account: `owner`, `same_coverage_all_year`, then `coverage` (`self` or `family`) or `part_year` (`self_only_months`, `family_months` and `december`: `self`, `family` or `none`), `age_55_by_end_of_2025`, `contributions`, `employer` (W-2 box 12 code W), `distributions`, `medical_expenses`, `free_of_the_20_percent_tax` when some of the money was not spent on medical costs, and seven `facts` that must be true. When more than the limit was put in and stays there, `excess_left_in_the_account` (`account_value` on December 31, 2025, and the fact `none_over_the_limit_from_2024`) fills Form 5329 Part VII; it works the same in `second_hsa`. The deduction goes on Schedule 1 line 13, taxable money on line 8f, and the 20% tax on Schedule 2 line 17c. `confirm.dependent_care_or_employer_hsa` stays false; it is about anything not entered here |
| `second_hsa` | The other spouse's Form 8889 on a joint return: `coverage`, `family_limit_share` (that spouse's part of the $8,550 on line 6, with family coverage), `age_55_by_end_of_2025`, the four amounts and `free_of_the_20_percent_tax` as in `hsa`. The `hsa` fact `only_one_filer_has_an_hsa` is then false. Both spouses need the same coverage all year |
| `early_withdrawals` | IRA or pension money taken out before age 59½: for `taxpayer` (and `spouse` on a joint return) the taxable `amount`, the part `excepted` from the 10% tax and the Form 5329 `exception` number or `none`; `code_1_on_every_1099r`; and three `facts` that must be true. Set the retirement fact `no_early_distribution_tax` to false. Prints Form 5329 for each filer, unless every Form 1099-R shows code 1 and nothing is excepted |
| `tips_by_employer` | In place of `tips` when there was more than one job (count both spouses): `employers`, two to ten of `employer` and `amount`, and its own `facts`. Line 4c is the total. UNVERIFIED until compared with the 2025 instructions |
| `tips`, `overtime`, `car_loans` | Schedule 1-A Parts II to IV, each with its own `facts` that must be true. `tips` has an `amount` from box 7 of one W-2; `overtime` an `amount`, only the extra half-time pay that federal law requires; `car_loans` one or two `vehicles` (`vin` and `interest`), and Taxora checks the VIN's check digit. Set `confirm.tips_overtime_or_car_loan_deduction` to true with any of them |
| `child_care` | Form 2441: one to three `providers` (`name`, `address`, `tin`, `amount`), one to three `children` (`dependent`, the number of the row in `dependents`, and `expenses`), `earned_income` of `taxpayer` and `spouse` on a joint return, and six `facts` that must be true. The credit goes on Schedule 3 line 2. With a W-2 box 10, `benefits` (`w2_box_10`, `forfeited_or_carried_to_2026`, `plan_maximum`, `expenses_incurred` and four `facts`) fills Part III, the fact `no_dependent_care_benefits_from_an_employer` is false, and each child's `expenses` leave out what the benefits paid |
| `education` | Form 8863: one to six `students`, each with `student` (`taxpayer`, `spouse` or a dependent's number), `credit` (`aoc` or `llc`), `expenses`, the school's `school`, `school_address` and `school_ein`, two Form 1098-T answers and the four answers for lines 23 to 26; `refundable_part_not_allowed` (the under-24 rule on line 7), `form_8867` and six `facts` that must be true. Each extra student adds another page 2 |
| `capital_gains` | `sales` (rows with the Form 8949 `box`, `description`, `acquired`, `sold`, `proceeds`, `cost`, `adjustment`, `code` and `reviewed`), `capital_gain_distributions`, `carryover` (`short_term` and `long_term` from 2024) and four `facts` that must be true. Prints Form 8949 and Schedule D, or the line 7b box when there are only distributions. Gains on Schedules K-1 go in an optional `schedule_k1` with `short_term`, `long_term` or both |
| `itemized` | Schedule A: `medical`, `state_income_tax` or `sales_tax`, `real_estate_tax`, `personal_property_tax`, `mortgage_interest_1098` (the full amount paid) with `mortgage_average_balance`, and over $750,000 of debt ($375,000 separate) also `mortgage_before_december_16_2017`, the part of that balance from older loans, so that the limit in Publication 936 can be figured; `seller_interest` with `seller_name`, `seller_id` and `seller_address` for interest paid to the person who sold the home (line 8b); `cash_gifts`, `gambling_losses` (no more than `other_income.gambling_winnings`), and four `facts` that must be true. Set `confirm.itemizes` to true with it. Refused when the total isn't more than the standard deduction |
| `donated_goods` | Schedule A line 12, with `itemized`: `total`, `items` and five `facts` that must be true. Over $500 in all, up to four `items` (`charity`, `charity_address`, `description`, `given`, `value`, `method`, and for a gift over $500 `acquired`, `how_acquired`, `cost`) fill Form 8283 Section A |
| `interest_payers`, `dividend_payers`, `foreign_trust` | Schedule B. Needed when interest or ordinary dividends are over $1,500 |

Refused: a land exchange with buildings, a related party, other property, cash both paid and received, or money received when it ends the next year, a farm rental with a loss, depreciation, car or conservation costs, or cooperative distributions, installment sales of depreciated or business property, to a related party, of a main home with excluded gain, or over $5,000,000, qualified dividends or capital gain distributions on Form 8814 when the child's income is over $2,700, employer adoption benefits, the adoption credit beside solar, wind, geothermal or battery credits or on a separate return, two HSAs when coverage changed during the year, HSA money an employer put in over the limit or left over it from 2024, tips earned in a business, from more than one kind of work, the tips deduction beside Form 4137, overtime on a Form 1099, a credit that comes to nothing, care for someone who isn't a dependent on the return, dependent care benefits that are taxable, from a filer's own business, used from 2024 or given as care at work, a care provider who is the filers' household employee, the earned income a student or disabled spouse is treated as having, a second school for one student, a child for the earned income credit who has no SSN valid for work or whom someone else could claim, a business loss over $200,000, over the other income or not all at risk, inventory that needs an explanation attached, actual home office expenses with itemized deductions, an owned home first used for business in 2025, depreciation of a vehicle first used before 2018 or whose business use changed after a special allowance or section 179 deduction, after its recovery period, or to 50% or less from the faster method, a section 179 deduction on a vehicle, building improvements, amortization, equipment sold or retired, elections out of the special allowance, more than two section 179 items, yearly depreciation in the year a business started, Schedule K-1 losses, guaranteed payments together with qualified business income, points that no Form 1098 reports, mortgages not used only for the home, cash gifts over 60% of income, donated goods over $5,000, worth more than they cost, or over 30% of income together with cash gifts, other Schedule A items, income over $500,000, Schedule K-1 business income when taxable income calls for Form 8995-A, a child who lived with the other parent without a signed Form 8332,
a credit that was disallowed before (Form 8862), and Schedule 8812 Part II-B when Additional Medicare Tax or railroad retirement tax was paid.

## Form 1120-S

The return needs three print-only parts: `mailing`, `statements` and `filing`. `examples/1120s-filing-2025-synthetic.json`
shows all of them.

| `filing` entry | Where it prints |
|---|---|
| `electing` | Item G. `true` also needs `form_2553_filed: true` |
| `item_h` | Final return, name change, address change; `[]` for none |
| `irs_center` | Schedule K-1 item C |
| `credited_to_2026` | Line 28a; the rest of the overpayment prints on line 28b. Needed only with an overpayment |
| `shareholder_addresses` | Schedule K-1 item F1 |
| `gross_receipts_448c` | Box 17 code AC: an amount, or `"not required"`. Check the instructions; Taxora can't tell you which |
| `section_199a` | Box 17 code V and a statement for each shareholder. List every trade or business |

Statements are needed for Schedule L lines that say "attach statement" (`p4:L18.d`) and for Schedule M-1 lines 2, 5 and 6
(`p5:M1.5`). Their rows must add up to the line. These entries print their own forms:

| Entry | Form |
|---|---|
| `sources.form_4562` | Form 4562 |
| `sources.form_4797` | Form 4797. Confirm `no_section_179`: property expensed under section 179 is reported on each Schedule K-1 instead |
| `sources.schedule_d` | Schedule D: sales with basis reported to the IRS and no adjustments, and fund distributions. List other sales under its `form_8949` |
| `form8825` | Form 8825, one rental activity and up to eight properties. With depreciation, `filing.rental_form_4562` must be `"not required"` |

A return that needs a form this set doesn't print is refused, and the
message names the line. The signature, preparer and direct deposit boxes stay blank.

## Form 1065 and Form 1120: attached forms

| Return | Entry | Form |
|---|---|---|
| 1065 | `depreciation.form4562`, `form4562_amortization` | Form 4562. Line 22 leaves out section 179, which goes on the Schedules K-1 |
| 1065 | `form_4797` | Form 4797, from the list of property sold. Also enter line 17 as `page1.net_gain_4797`. Confirm `no_section_179` |
| 1065 | `schedule_d` | Schedule D: sales on lines 1a and 8a, Form 8949 box totals, and fund distributions |
| 1065 | `form_8949` | Form 8949. The sales must add up to the box totals in `schedule_d` |
| 1065 | `form8825` | Form 8825, one rental activity and up to eight properties. With rental depreciation, `depreciation` must be `{"form4562_required": false}` |
| 1120 | `sources.schedule_d` | Schedule D, with the section 1231 gain from `sources.form_4797` on line 11. List Form 8949 sales under its `form_8949` |

Each Form 8949 sale has `box`, `description`, `acquired`, `sold`, `proceeds`, `cost`, `adjustment`, `code` and
`reviewed`. Dates are MM/DD/YYYY; `acquired` may also be `VARIOUS` or `INHERITED`.

## Form 1120-H for 2026

Use the 2025 return file with `"tax_year": 2026`, as in `examples/1120h-filing-2026-synthetic.json`. The copy is the
official 2026 page, with a statement page each for line 7 (other income) and line 15 (other deductions). An
overpayment needs `overpayment` with `credit` and `refund`, and can have a `deposit`.

Refused: capital gains, Form 4797 gains, depreciation, tax credits, credit recapture, fuel credits, elective payments and
backup withholding, because the 2026 forms behind them are not printed. Calendar years only.

UNVERIFIED: the 2026 instructions were not posted on 2027-01-02, so the income types and the 60% and 90% tests follow
the 2025 instructions. Every draft and copy says so in the app.

## Form 1040 for 2026, and return files from versions 1.0.15 to 1.0.22

A 2026 return uses a shorter return file, described in this section. Versions 1.0.15 to 1.0.22 used the same file
for 2025. Those 2025 files still draft and approve as they are; Taxora tells the two kinds apart by their entries.
The typed 2025 screen can't open them, so choose them as the return file. For a new 2025 return use the section above,
which covers much more.

You don't have to write the file. On the desktop choose **Filing copies > Type a 2026 Form 1040...**. On the web and
Android open **More > Filing copies** and set **How to enter it** to **Type a 2026 return**.

### Married filing separately

Use `"filing_status": "mfs"` and add `"mfs": {"spouse_name", "spouse_ssn", "spouse_itemizes", "lived_apart_all_year"}`.
On a separate or head of household return add `"lived_apart_last_six_months": true` when that is so, for the box under the dependents.
Not on a separate return: the earned income credit, the student loan deduction and the senior deduction. Social
Security benefits need `lived_apart_all_year`. Income over $125,000 is refused. Community property splitting is not
figured: in a community property state, enter your share.

### Education credits

Add `"education": {"students": [...], "no_refundable_aoc": false}`. Each student (up to four, one Form 8863 Part III
page each) is you, your spouse or a listed dependent: `{"ssn", "credit": "aoc" or "llc", "expenses", "institution":
{"name", "address", "ein", "received_1098t", "prior_1098t_box7"}}`, plus `"answers"` to Form 8863 lines 23-26 for
`aoc`. Without Form 1098-T, set `no_1098t_exception` only after checking the instructions. For 2026 only the
nonrefundable credit can be printed, and filer and student need a work-valid social security number.

### Tax year 2026

Put `"tax_year": 2026` and `"citizen_or_work_authorized": {"taxpayer": true}` (add `"spouse"` on a joint return)
in the return file, or pick 2026 on the fill-in form. Amounts use the 2026 standard deduction, child tax credit and
the Publication 1040 (2026) tax table, on the official 2026 forms.

Covered: single, joint, separate, head of household and qualifying surviving spouse; wages, interest, dividends (Schedule B), pensions, IRA
distributions, Social Security, unemployment, educator expenses and student loan interest (Schedule 1), one or two self-employment
businesses with a profit or a loss (Schedules C, SE and 2, Form 8995), stock sales with reported basis (Schedule D);
standard deduction, including age 65 and the senior deduction (Schedule 1-A); up to ten dependents (the fifth and later ones print on a statement page, and the fill-in form takes eight) with the child
tax credit that reduces tax (Schedule 8812); the child and dependent care credit (Form 2441); the
retirement savings credit (Form 8880); W-2 tips, W-2 overtime and car loan interest (Schedule 1-A);
health savings accounts (Form 8889) within the limit; a home office by the simplified method or actual costs (Form 8829); the owner's SEP contribution and health insurance;
high Medicare wages (Form 8959); up to three rental properties (Schedule E, Form 8582); traditional IRA contributions, and Roth conversions (Form 8606); early withdrawals (Form 5329); income on up to four Schedules K-1 from partnerships and S corporations and two from estates and trusts (Schedule E, Schedule SE, Form 7203); section 199A dividends (Form 8995); foreign tax up to $300, or $600 on a joint return (Schedule 3); a capital loss carried over from 2025 (Schedule D); rollovers, IRA gifts to charity and public safety officers' premiums (Form 1040 lines 4c and 5c); foreign accounts (Schedule B Part III); a home energy credit carried over from 2025 (Form 5695). Income can be up to $250,000 on a joint return, $125,000 on a separate one and $200,000 on others.
Use `born_before_1962` in place of `born_before_1961`.

`child_care` holds one to three `providers` (`name`, `street`, `city`, `state`, `zip`, `tin`, `amount`, and `apt` if any), one to
three `children` (`dependent`, the number of the row in `dependents`, and `expenses`), `earned_income` of `taxpayer` and `spouse` on
a joint return, and six `facts` that must be true: `care_was_so_the_filers_could_work`,
`care_was_before_age_13_or_for_a_disabled_dependent`,
`providers_were_not_the_spouse_a_parent_a_dependent_or_the_filers_child_under_19`, `no_dependent_care_benefits_from_an_employer`,
`no_2025_expenses_paid_in_2026` and `no_household_employee`.

On a 2026 file, `ira_deduction` has the same shape as in 2025, with `age_50_by_end_of_2026` and the fact
`traditional_ira_paid_by_april_15_2027`. `ira_basis` has the same shape too, with `paid_in_2027`; the IRA gross and taxable amounts are
`ira_distributions` and `ira_taxable` under `income`.

A 2026 file with taxable IRA or pension money needs `no_early_withdrawals` set to true, or `early_withdrawals` in the same shape as in 2025,
unless every filer was born before 1962.

On a 2026 file, `rentals` has the same shape as in 2025, with these differences. Each property gives `street`, `city`, `state`, `zip` and, if
any, `apt` in place of `address`; other interest is line `13b`; and new buildings and appliances are refused, because they need the 2026
Form 4562. Two facts have new names: `nothing_first_depreciated_in_2026_and_no_section_179_or_amortization` and
`no_rental_property_sold_in_2026`.

On a 2026 file, `k1_income` has the same shape as in 2025, and also needs `qbi_loss_from_2025` (the business loss carried from line 16 of the 2025 Form
8995, `"0"` if none) unless `business` has it. Capital gains on a Schedule K-1 go in `income` as `k1_short_term_gains` and `k1_long_term_gains`. Passive income beside `rentals`, and every loss are refused.

On a 2026 file, `income` also takes `section_199a_dividends` (with `reit_ptp_loss_from_2025`, from line 17 of the 2025 Form 8995, `"0"` if none), and `short_term_loss_carryover` and `long_term_loss_carryover` from 2025 as positive
amounts. `foreign_tax`, `foreign_accounts`, `rollovers`, `charitable_ira_gifts` (up to $111,000 each) and `public_safety_premiums` have the same shape as in 2025,
and the totals are in `income`.

On a 2026 file, `other_income` (without `unemployment`, which goes in `income`), `tax_exempt`, `direct_deposit` and `identity_pins` have the
same shape as in 2025, and `adjustments` can hold `early_withdrawal_penalty`.

On a 2026 file, the filing status `qss` needs `surviving_spouse`, with the facts of 2025 moved on by one year, and a listed `Son`, `Daughter` or
`Stepchild` who lived with the filer. `released_children` has the same shape as in 2025, with
`lived_with_you_in_us_over_half_of_2026` and `form_8332_signed_for_2026`. A dependent can have `form_8332` true when the other parent, with whom
the child lived, signed that form; attach it to the return.

On a 2026 file, `second_business` has the fields of `business`, without `qbi_loss_from_2025`, a home office, a SEP or health insurance, which go
with the first. Two businesses of one owner share a Schedule SE; spouses with one each file two. A business also takes
`social_security_wages`, its owner's own W-2 boxes 3 and 7. It is needed on a joint return with wages, and when wages and profit pass $184,500.

On a 2026 file, `unreported_tips`, `farm`, `farm_rental` (other interest is line 19c), `claimed_by_another` (without `parent`), `excess_social_security` and `extension_payment` have the same shape as in 2025.

On a 2026 file, `energy_credit_from_2025` is the amount on line 16 of the 2025 Form 5695. With the child tax credit on the return, it is
refused when the tax has no room for both, because the 2026 worksheet that settles the order is not posted.

On a 2026 file, `child_care` can hold `benefits`, as in 2025, with the years in its names moved on by one, such as
`forfeited_or_carried_to_2027`. Benefits that are taxable are refused.

On a 2026 file, `installment_sales` and `land_exchange` have the same shape as in 2025.

On a 2026 file, `high_income` holds `medicare_tax_withheld` and one fact, `no_railroad_pay_form_4137_or_form_8919`.

On a 2026 file, `business` can hold `home_office` or `home_expenses`, in the same shape as in 2025, with the fact `used_through_the_end_of_2026`, and `sep` and `health_insurance`, in the same shape as in 2025.

On a 2026 file, `hsa` and `second_hsa` have the same shape as in 2025, but the names with a year in them move on by one:
`age_55_by_end_of_2026`, `contributions_made_by_april_15_2027` and `no_testing_period_failed_in_2026`. Contributions over the limit are refused.

On a 2026 file, `tips` and `overtime` each hold one to five `employers` with `name`, `ein` and `amount`, and their `facts`. The amounts
are W-2 box 12 codes TP and TT. `car_loans` holds one or two `vehicles` with `vin` and `interest`, and its `facts`. The facts are
listed in `taxora/individual_additional_2026.py` and `taxora/individual_filing_1a.py`. Tips or overtime on a Form 1099, Form 4137,
and interest partly deducted on another schedule are refused.

`savers_credit` holds `taxpayer` (and `spouse` on a joint return) with `ira`, which also takes ABLE contributions, and `deferrals`;
`distributions`, for both spouses together; and four `facts` that must be true:
`no_contributor_was_a_student_or_born_after_january_1_2009`, `rollovers_and_employer_contributions_left_out`,
`all_distributions_after_2023_entered` and `distributions_on_a_joint_return_came_in_years_filed_jointly`.

Not yet, and refused with the reason:

- Earned income credit and the refundable child tax credit (both go through Schedule 3-A, not posted). A filer who
  qualifies for the earned income credit can set `"decline_earned_income_credit": true` to give it up.
- Itemized deductions (no 2026 Schedule A).
- Depreciation of business property, and more than two businesses.

The 2026 Form 1040 instructions were not posted on 2027-01-01. Check the copy against them when they are, before
mailing.

### Dependents on the 1040

Add `dependents`, a list of `{"first", "last", "ssn", "relationship", "birth_date", "lived_with_you_over_half_year",
"lived_in_us", "full_time_student", "disabled", "us_citizen_or_resident", "meets_dependent_tests"}`, and answer
`confirm.has_dependents` true. Head of household is `"filing_status": "hoh"` with
`"paid_over_half_cost_of_home": true`. With three or more children under 17 add `income.ss_medicare_withheld`
(W-2 boxes 4 plus 6). Schedule 8812 prints with the return. Returns low enough for the earned income credit are
still refused.

### Earned income credit and unemployment

- Add `"earned_income_credit": {"taxpayer_birth_date", "spouse_birth_date", "could_be_qualifying_child_of_another",
  "no_prior_disallowance"}` and answer `confirm.claims_earned_income_credit` true. Each child then needs
  `months_in_home` (months lived with you in the United States). Schedule EIC prints when there is a qualifying child.
- `income.unemployment` (1099-G box 1) prints on Schedule 1.

### Itemized deductions

Add `"itemized": {"medical", "state_income_taxes", "real_estate_taxes", "personal_property_taxes",
"mortgage_interest", "mortgage_average_balance", "cash_gifts"}` and answer `confirm.itemizes` true. Refused: a
mortgage over $750,000, cash gifts over 60% of income, sales tax in place of income tax, noncash gifts, and
itemizing when the standard deduction is larger.

### Stock sales

`income.short_term_proceeds` / `short_term_cost` and `long_term_proceeds` / `long_term_cost` are totals from
1099-B sales **with basis reported to the IRS and no adjustments** (Schedule D lines 1a and 8a).
`capital_gain_distributions` is 1099-DIV box 2a. Wash sales, unreported basis and other Form 8949 sales are not
covered, and loss carryovers are not figured.

### Self-employment

Add `"business": {"who", "description", "code", "name", "ein", "gross_receipts", "returns", "expenses",
"materially_participated": true, "made_1099_payments": false}`; `expenses` maps Schedule C line numbers to
amounts. Prints Schedules C, SE, 1 and 2 and Form 8995. One cash-method business only. A 2026 return also needs
`qbi_loss_from_2025` (the business loss carried from line 16 of the 2025 Form 8995, `"0"` if none), and takes a loss of up to
$200,000 that is not more than the other income, with `loss_all_at_risk` true. A 2026 return
also takes `inventory` and `vehicle` in the shape the 2025 return file uses (with line 9 in `expenses`), `other_expenses` as up
to nine rows of `[description, amount]`, and `made_1099_payments` true with `will_file_1099s`. The car amount is yours: the 2026
mileage rate is not checked. Refused: other losses, home-office expenses, depreciation, and for 2025 stock, a car or other expenses too, and wages plus profit over $176,100.

### Educator expenses and student loan interest

`"adjustments": {"educator_expenses", "spouse_educator_expenses", "student_loan_interest"}`. The $300 and $2,500
limits and the student loan phase-out are applied for you.

### Age 65 or blind, retirement income and Schedule B

- Add `"born_before_1961": true` (born before January 2, 1961) or `"blind": true` to `taxpayer` or `spouse`, and answer
  `confirm.age_65_or_blind` true. Schedule 1-A prints the senior deduction.
- `income` also takes `pensions` and `pensions_taxable`, `ira_distributions` and `ira_taxable` (Form 1099-R boxes 1
  and 2a) and `social_security` (SSA-1099 box 5). Withholding from those forms goes in
  `payments.form1099_withholding`.
- Over $1,500 of interest or dividends, add `interest_payers` or `dividend_payers`, a list of `["payer", "amount"]`
  that adds up to the income. Schedule B prints with them.

## Form 1120-S files from versions 1.0.15 to 1.0.22

Those versions kept `shareholder_addresses`, `section_199a` and `mailing.irs_center` outside `filing`. Taxora still
reads them. Approving such a file now also needs `electing`, `item_h`, `gross_receipts_448c` and `credited_to_2026`
in `filing`, because the earlier copies left those answers off the form. The service center must be a mailing address:
`e-file` is refused.

## `--form state`

Input: `{"form": "IL IL-1040", "values": {"filing_status": "...", "federal_agi": "50000", "use_tax": "0", "reviewed": "1"}}`.
The entry names are the ones on that state's screen. Official blanks are read from `references/state-local/`,
or from `--blanks FOLDER`.

Taxora prints its computed amounts only. **Before mailing, fill in names, SSN or EIN, address, check boxes and
signature.** Where the official form is fillable they can be typed in a PDF reader; otherwise write them.
The command lists any figured amount that no box received. Unlike the dedicated forms above, this route does
not check that the return is complete, that attachments are included or whether interest or penalty is due.
That review is yours.
