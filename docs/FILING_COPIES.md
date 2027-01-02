# Printing a copy to mail

Every filing copy is two steps: make a stamped draft, review it, then approve that exact draft.

**In the web or Android app:** More > Filing copies (to mail) for 1040, 1065, 1120, 1120-H, Mississippi and
Louisiana; More > State returns, under the state form, for other states. No digest is typed.

**From the terminal (Windows):**

```
python -m taxora.filing_approval --form FORM input.json draft.pdf
python -m taxora.filing_approval --form FORM input.json final.pdf --reviewer "NAME" --digest DIGEST
```

`examples/1040-filing-2025-synthetic.json` is a sample 1040 input.

The first command prints the digest. If anything in the input changes, the old digest no longer works.

| FORM | What it covers |
|---|---|
| `1065`, `1120`, `1120s`, `1120h` | Federal business returns within the printer's limits |
| `1040` | Single, joint, separate or head of household: wages, interest, dividends, pensions, IRA distributions, Social Security; standard deduction; up to four dependents |
| `ms-80-105`, `la-it540` | Simple resident wage returns, with identity boxes printed |
| `state` | Any other 2025 state form with a checked print map |

## Married filing separately

Use `"filing_status": "mfs"` and add `"mfs": {"spouse_name", "spouse_ssn", "spouse_itemizes", "lived_apart_all_year"}`.
Not on a separate return: the earned income credit, the student loan deduction and the senior deduction. Social
Security benefits need `lived_apart_all_year`. Income over $125,000 is refused. Community property splitting is not
figured: in a community property state, enter your share.

## Education credits

Add `"education": {"students": [...], "no_refundable_aoc": false}`. Each student (up to four, one Form 8863 Part III
page each) is you, your spouse or a listed dependent: `{"ssn", "credit": "aoc" or "llc", "expenses", "institution":
{"name", "address", "ein", "received_1098t", "prior_1098t_box7"}}`, plus `"answers"` to Form 8863 lines 23-26 for
`aoc`. Without Form 1098-T, set `no_1098t_exception` only after checking the instructions. For 2026 only the
nonrefundable credit can be printed, and filer and student need a work-valid social security number.

## Tax year 2026 Form 1040

Put `"tax_year": 2026` and `"citizen_or_work_authorized": {"taxpayer": true}` (add `"spouse"` on a joint return)
in the return file, or pick 2026 on the fill-in form. Amounts use the 2026 standard deduction, child tax credit and
the Publication 1040 (2026) tax table, on the official 2026 forms.

Covered: single, joint, separate and head of household; wages, interest, dividends (Schedule B), pensions, IRA
distributions, Social Security, unemployment, educator expenses and student loan interest (Schedule 1), one profitable self-employment
business (Schedules C, SE and 2, Form 8995), stock sales with reported basis (Schedule D);
standard deduction, including age 65 and the senior deduction (Schedule 1-A); up to four dependents with the child
tax credit that reduces tax (Schedule 8812).
Use `born_before_1962` in place of `born_before_1961`.

Not yet, and refused with the reason:

- Earned income credit and the refundable child tax credit (both go through Schedule 3-A, not posted). A filer who
  qualifies for the earned income credit can set `"decline_earned_income_credit": true` to give it up.
- Itemized deductions (no 2026 Schedule A).
- Business losses, inventory, vehicle or home-office expenses and depreciation, as for 2025.

The 2026 Form 1040 instructions were not posted on 2027-01-01. Check the copy against them when they are, before
mailing.

## Extra entries for 1120-S

`mailing.irs_center` (Ogden, UT / Kansas City, MO / e-file), `shareholder_addresses`
(`{"SH1": {"street", "city", "state", "zip"}}`) and, when there is business income, `section_199a`
(`{"trade", "sstb", "qbi", "w2_wages", "ubia"}` for the whole corporation, split by the K-1 percentage, or
`{"none": true}`). A K-1 code that needs its own statement is refused.

## Dependents on the 1040

Add `dependents`, a list of `{"first", "last", "ssn", "relationship", "birth_date", "lived_with_you_over_half_year",
"lived_in_us", "full_time_student", "disabled", "us_citizen_or_resident", "meets_dependent_tests"}`, and answer
`confirm.has_dependents` true. Head of household is `"filing_status": "hoh"` with
`"paid_over_half_cost_of_home": true`. With three or more children under 17 add `income.ss_medicare_withheld`
(W-2 boxes 4 plus 6). Schedule 8812 prints with the return. Returns low enough for the earned income credit are
still refused.

## Earned income credit and unemployment

- Add `"earned_income_credit": {"taxpayer_birth_date", "spouse_birth_date", "could_be_qualifying_child_of_another",
  "no_prior_disallowance"}` and answer `confirm.claims_earned_income_credit` true. Each child then needs
  `months_in_home` (months lived with you in the United States). Schedule EIC prints when there is a qualifying child.
- `income.unemployment` (1099-G box 1) prints on Schedule 1.

## Itemized deductions

Add `"itemized": {"medical", "state_income_taxes", "real_estate_taxes", "personal_property_taxes",
"mortgage_interest", "mortgage_average_balance", "cash_gifts"}` and answer `confirm.itemizes` true. Refused: a
mortgage over $750,000, cash gifts over 60% of income, sales tax in place of income tax, noncash gifts, and
itemizing when the standard deduction is larger.

## Stock sales

`income.short_term_proceeds` / `short_term_cost` and `long_term_proceeds` / `long_term_cost` are totals from
1099-B sales **with basis reported to the IRS and no adjustments** (Schedule D lines 1a and 8a).
`capital_gain_distributions` is 1099-DIV box 2a. Wash sales, unreported basis and other Form 8949 sales are not
covered, and loss carryovers are not figured.

## Self-employment

Add `"business": {"who", "description", "code", "name", "ein", "gross_receipts", "returns", "expenses",
"materially_participated": true, "made_1099_payments": false}`; `expenses` maps Schedule C line numbers to
amounts. Prints Schedules C, SE, 1 and 2 and Form 8995. One profitable cash-method business only. Refused: losses,
inventory, car or home-office expenses, depreciation, and wages plus profit over $176,100.

## Educator expenses and student loan interest

`"adjustments": {"educator_expenses", "spouse_educator_expenses", "student_loan_interest"}`. The $300 and $2,500
limits and the student loan phase-out are applied for you.

## Filling in a 1040 on screen

You don't have to write the JSON file. On the desktop choose **Filing copies > Fill in a 1040 instead...**; on the
web and Android open **More > Filing copies > Fill in a Form 1040 here**. Both save the same return file.

## Age 65 or blind, retirement income and Schedule B

- Add `"born_before_1961": true` (born before January 2, 1961) or `"blind": true` to `taxpayer` or `spouse`, and answer
  `confirm.age_65_or_blind` true. Schedule 1-A prints the senior deduction.
- `income` also takes `pensions` and `pensions_taxable`, `ira_distributions` and `ira_taxable` (Form 1099-R boxes 1
  and 2a) and `social_security` (SSA-1099 box 5). Withholding from those forms goes in
  `payments.form1099_withholding`.
- Over $1,500 of interest or dividends, add `interest_payers` or `dividend_payers`, a list of `["payer", "amount"]`
  that adds up to the income. Schedule B prints with them.

## `--form state`

Input: `{"form": "IL IL-1040", "values": {"filing_status": "...", "federal_agi": "50000", "use_tax": "0", "reviewed": "1"}}`.
The entry names are the ones on that state's screen. Official blanks are read from `references/state-local/`,
or from `--blanks FOLDER`.

Taxora prints its computed amounts only. **Before mailing, fill in names, SSN or EIN, address, check boxes and
signature.** Where the official form is fillable they can be typed in a PDF reader; otherwise write them.
The command lists any figured amount that no box received. Unlike the dedicated forms above, this route does
not check that the return is complete, that attachments are included or whether interest or penalty is due.
That review is yours.
