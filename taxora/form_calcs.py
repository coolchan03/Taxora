"""Connect entry screens to their calculation modules.

A Calc names the printed lines that are read from the screen, the extra reviewed facts that are not printed boxes, and the
module function that figures the form. run() returns a result that Workspace.apply_calculation puts back on the screen.
Every refusal is the calculation module's own ValueError; nothing is changed when one is raised. Calculation modules are
imported only when run, so opening the app loads none of them.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    key: str
    label: str
    kind: str = "money"          # "money", "choice" or "yesno"
    choices: tuple = ()


@dataclass(frozen=True)
class Calc:
    entry: tuple                 # printed line ids read from the screen, all on `page`
    run: object                  # run(entries {line: text}, answers {key: value}) -> result
    questions: tuple = ()
    page: int = 1                # page of the entry and result lines
    scope: str = ""


def _form4952(e, a):
    from taxora.form4952 import investment_interest
    if a.get("net_capital_gain"):
        e["net_capital_gain"] = a["net_capital_gain"]
    return investment_interest(entries=e, reviewed=True)


def _form1120pol(e, a):
    from taxora.form1120pol import DEDUCTIONS, INCOME, political_return
    pick = lambda keys: {k: e[k] for k in keys if k in e}
    return political_return(kind=a.get("kind") or None, income=pick(INCOME), deductions=pick(DEDUCTIONS),
                            credits=pick(("21a", "21b", "21c")), payments=pick(("23a", "23b", "23c", "23d")),
                            net_investment_income=a.get("net_investment_income") or None,
                            exempt_function_spent=a.get("exempt_function_spent") or None, reviewed=True)


def _form1120sf(e, a):
    from taxora.form1120sf import settlement_fund_return
    return settlement_fund_return(entries=e, reviewed=True)


def _form1120nd(e, a):
    from taxora.form1120nd import fund_return
    return fund_return(entries=e, reviewed=True)


def _form706a(e, a):
    from taxora.form706a import additional_estate_tax
    return additional_estate_tax(entries=e, replacement_cost=a.get("replacement_cost") or None,
                                 standing_timber=a.get("standing_timber") == "yes", reviewed=True)


def _form706qdt(e, a):
    from taxora.form706_qdt import qdot_return
    return qdot_return(entries=e, reviewed=True)


def _form4835(e, a):
    from taxora.farm_rental_4835 import EXPENSE_LINES, INCOME_LINES, farm_rental_4835
    return farm_rental_4835(income={k: v for k, v in e.items() if k in INCOME_LINES},
                            expenses={k: v for k, v in e.items() if k in EXPENSE_LINES})


def _form8868(e, a):
    from taxora.extension_forms import TAX_CODES, form8868
    kind = a.get("return_type")
    result = form8868(return_type=kind, tentative_tax=e.get("3a", "0"), payments=e.get("3b", "0"), reviewed=True)
    if kind not in TAX_CODES:          # lines 3a-3c are left blank for these returns
        result = {"code": result["code"]}
    return result


def _form4768(e, a):
    from taxora.extension_forms import form4768_payment
    return form4768_payment(form=a.get("form"), estimated_tax=e.get("1", "0"), cash_shortage=e.get("2", "0"),
                            reviewed=True)


def _form5329(e, a):
    from taxora.support_calcs import form5329
    return form5329(e, a)


def _form8859(e, a):
    from taxora.support_calcs import form8859
    return form8859(e, a)


def _form6781(e, a):
    from taxora.support_calcs import form6781
    return form6781(e, a)


def _form1040x(e, a):
    from taxora.support_calcs import form1040x
    return form1040x(e, a)


def _form1120x(e, a):
    from taxora.support_calcs import form1120x
    return form1120x(e, a)


def _form8995aa(e, a):
    from taxora.support_calcs import form8995aa
    return form8995aa(e, a)


def _form8995ad(e, a):
    from taxora.support_calcs import form8995ad
    return form8995ad(e, a)


def _form8825sa(e, a):
    from taxora.support_calcs import form8825sa
    return form8825sa(e, a)


def _form1120ssd(e, a):
    from taxora.support_calcs import form1120ssd
    return form1120ssd(e, a)


def _form1040sr(e, a):
    from taxora.support_calcs import form1040sr
    return form1040sr(e, a)


def _form1040es(e, a):
    from taxora.support_calcs import form1040es
    return form1040es(e, a)


def _form1040s1a(e, a):
    from taxora.support_calcs import form1040s1a
    return form1040s1a(e, a)


def _form1040sh(e, a):
    from taxora.support_calcs import form1040sh
    return form1040sh(e, a)


def _form1040sj(e, a):
    from taxora.support_calcs import form1040sj
    return form1040sj(e, a)


def _form1120sn(e, a):
    from taxora.support_calcs import form1120sn
    return form1120sn(e, a)


_RETURN_TYPES = ("990", "990-EZ", "990-PF", "990-T-401a", "990-T-trust", "990-T-corporation", "990-T-government",
                 "4720", "4720-individual", "1041-A", "5227", "6069", "8870")
_1040X_INPUT_LINES = ("1", "2", "4a", "4b", "6", "7", "10", "12", "13", "14", "15")
_1120X_INPUT_LINES = ("1", "2", "4", "5a", "5b", "5c", "5e", "5f", "5g")
_8995AA_INPUT_LINES = tuple(f"{line}.{col}" for line in ("2", "3", "4", "11", "12", "13", "16") for col in "ABC") \
    + ("5", "6", "7", "8", "9", "10", "17", "18", "19", "20", "21", "22", "23", "24")
_8995AD_INPUT_LINES = tuple(f"{line}.{col}" for line in ("2", "4") for col in "ABC")
_8825SA_INPUT_LINES = tuple(f"{row}.{col}" for row in tuple(str(n) for n in range(1, 21)) + ("30",) for col in "ABCD")
_1120SSD_COLUMNS = {"1a": "deh", "1b": "degh", "2": "degh", "3": "degh", "8a": "deh", "8b": "degh", "9": "degh", "10": "degh"}
_1120SSD_INPUT_LINES = tuple(
    f"{line}.{col}" if line in _1120SSD_COLUMNS else line
    for line in ("1a", "1b", "2", "3", "4", "5", "6", "7", "8a", "8b", "9", "10", "11", "12", "13", "14", "15",
                 "16", "17", "18", "19", "20", "21", "22", "23")
    for col in (_1120SSD_COLUMNS[line] if line in _1120SSD_COLUMNS else ("",)) if col != "" or line not in _1120SSD_COLUMNS)

_ES_INPUT_LINES = ("1", "2a", "2b", "5", "7", "9", "10", "11b", "13")
_S1A_INPUT_LINES = ("1", "2a", "2b", "2c", "2d", "4a", "4b", "4c", "5", "14a", "14b",
                    "22a.ii", "22a.iii", "22b.ii", "22b.iii")
_SH_INPUT_LINES = ("1", "3", "5", "7", "14", "15", "20")
_SJ_INPUT_LINES = ("1", "2a", "2b", "2c", "5", "9", "13", "19", "20", "21")
_SN_INPUT_LINES = ("7c", "w3", "w4", "w5", "w6", "w7", "w8", "w9")

CALCS = {
    "4952": Calc(("1", "2", "4a", "4b", "4d", "4g", "5"), _form4952,
                 (Question("net_capital_gain", "Net capital gain from dispositions of investment property (for line 4e)"),),
                 scope="Figures lines 3, 4c, 4e, 4f, 4h, 6, 7 and 8."),
    "1120pol": Calc(("1", "2", "3", "4", "5", "6", "7", "9", "10", "11", "12", "13", "14", "15", "21a", "21b", "21c",
                     "23a", "23b", "23c", "23d"), _form1120pol,
                    (Question("kind", "Kind of organization", "choice", ("political", "newsletter", "501c")),
                     Question("net_investment_income", "Section 501(c) only: net investment income (line 17a)"),
                     Question("exempt_function_spent", "Section 501(c) only: exempt function expenditures (line 17b)")),
                    scope="Figures the totals, taxable income, tax and balance on page 1. Calendar year 2025 only."),
    "1120sf": Calc(("1", "2", "3", "4", "5", "7", "8", "9", "10", "11", "12", "16a", "16b", "16c", "16e", "17"),
                   _form1120sf, scope="Figures page 1. Schedules D and L are not built."),
    "1120nd": Calc(("1", "2", "3", "5", "6", "7", "8", "11", "13b", "14a", "14b", "14c", "14e", "14f", "15"),
                   _form1120nd, scope="Figures Part I on page 1. Part II (self-dealing) and Schedules L and M are not built."),
    "706a": Calc(("1a", "1b", "2a", "2b", "3a", "3b", "6", "9", "12", "13", "20"), _form706a,
                 (Question("replacement_cost", "Replacement property cost (Schedule B total), blank if none"),
                  Question("standing_timber", "Standing timber on qualified woodland?", "yesno")),
                 page=None, scope="Figures Part II. Schedules A to C are not listed item by item."),
    "706qdt": Calc(("1", "2", "4", "6", "7", "10", "11", "13"), _form706qdt,
                   scope="Figures Part III. Lines 10 and 11 are your attached recomputations."),
    "4835": Calc(("1", "2b", "3b", "4c", "5b", "5d", "6", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17",
                  "18", "19a", "19b", "20", "21", "22a", "22b", "23", "24", "25", "26", "27", "28", "29", "30a", "30b",
                  "30c", "30d", "30e", "30f", "30g"), _form4835,
                 scope="Figures lines 7, 31 and 32. Loss limitations are not applied."),
    "8868": Calc(("3a", "3b"), _form8868,
                 (Question("return_type", "Return being extended", "choice", _RETURN_TYPES),),
                 scope="Figures line 3c. Enter the printed return code yourself."),
    "4768": Calc(("1", "2"), _form4768,
                 (Question("form", "Estate tax return being extended", "choice", ("706", "706-A", "706-NA", "706-QDT")),),
                 scope="Figures Part IV line 3."),
    "5329": Calc(("1", "2", "5", "6", "9", "10", "11", "12", "15", "18", "19", "20", "23",
                  "26", "27", "28", "31", "34", "35", "36", "39", "42", "43", "44", "47", "50",
                  "52a", "52b", "53a", "53b"), _form5329,
                 (Question("ira_value", "Part III: value of all traditional IRAs on December 31, 2025 (including 2025 contributions made in 2026)"),
                  Question("roth_value", "Part IV: value of all Roth IRAs on December 31, 2025 (including 2025 contributions made in 2026)"),
                  Question("coverdell_value", "Part V: value of all Coverdell ESAs on December 31, 2025 (including 2025 contributions made in 2026)"),
                  Question("msa_value", "Part VI: value of all Archer MSAs on December 31, 2025"),
                  Question("hsa_value", "Part VII: value of all HSAs on December 31, 2025"),
                  Question("able_value", "Part VIII: value of the ABLE account on December 31, 2025")),
                 page=None, scope="Figures Parts I-IX that have entries. A part runs when any of its input lines is filled; blank lines in that part count as zero. The year-end account value is a reviewed answer for Parts III-VIII. Form 5329 is review only."),
    "8859": Calc(("1",), _form8859,
                 (Question("tax_before_credits", "Tax Liability Limit Worksheet line 1: tax before credits (Form 1040 line 18)"),
                  Question("other_credits_total", "Tax Liability Limit Worksheet line 2: total of the credits and adjustments listed there")),
                 scope="Figures lines 2, 3 and 4 from line 1 and the Tax Liability Limit Worksheet answers. The worksheet total on line 2 is a reviewed answer; the credit flows to Schedule 3 line 6h."),
    "6781": Calc(("2.b", "2.c", "4", "6"), _form6781,
                 (Question("box_d", "Net section 1256 contracts loss election (box D) checked?", "yesno"),),
                 scope="Figures Part I lines 3, 5, 6, 7, 8 and 9 from lines 2.b, 2.c, 4 and 6. Part II lines 10-13b and Part III rows stay manual."),
    "1040x": Calc(tuple(f"{line}.{col}" for line in _1040X_INPUT_LINES for col in ("A", "C"))
                  + ("16", "18", "22", "23"), _form1040x,
                  scope="Figures lines 17, 19, 20 and 21 from columns A and C typed on the screen. Columns B and C for lines 3, 5, 8 and 11 stay typed because the screen map has one widget per column value."),
    "1120x": Calc(tuple(f"{line}.{col}" for line in _1120X_INPUT_LINES for col in ("a", "c"))
                  + ("6", "8", "12", "12.credited"), _form1120x,
                  scope="Figures lines 7, 9, 10 and 11 from columns (a) and (c) typed on the screen. The line 12 refunded and estimated-tax split stays as typed and must add to line 11."),
    "8995aa": Calc(_8995AA_INPUT_LINES, _form8995aa,
                    (Question("filing_status", "Filing status for the threshold and phase-in range (or type lines 6 and 8 / 19 and 21)", "choice", ("single", "mfj", "hoh", "mfs", "qss")),),
                    page=None, scope="Figures Part I lines 6-13 from lines 2-5 and Part II lines 17 and 19-24 from lines 16 and 18. The threshold and phase-in range come from the reviewed filing status or typed lines; PTP line 17 must be typed or entered on line 16."),
    "8995ad": Calc(_8995AD_INPUT_LINES, _form8995ad, page=None,
                   scope="Figures lines 3, 5 and 6 for each column A-C from lines 2 and 4. The nine percent and 50 percent factors and the smaller-of rule are the printed 2025 Schedule D arithmetic."),
    "8825sa": Calc(_8825SA_INPUT_LINES, _form8825sa, page=None,
                   scope="Figures line 31 total expenses for each column 1-4 (screen columns A-D) from rows 1-20 and 30 typed on the screen."),
    "1120ssd": Calc(_1120SSD_INPUT_LINES, _form1120ssd,
                    (Question("schedule_b_line8", "Schedule B line 8 (only when Part III built-in gains applies)"),),
                    page=None, scope="Figures column (h) gain or loss for lines 1a-3 and 8a-10, the line 7 and line 15 totals, and Part III lines 18, 20-23 with the reviewed Schedule B line 8 answer. Lines 4-6 and 11-14 stay typed."),
    "1040sr": Calc(tuple(f"cb{n}" for n in range(1, 10)) + ("13a", "13b", "14", "21"), _form1040sr,
                   (Question("part1_box", "Part I box if it is not ticked on the screen (1 through 9)", "choice", tuple(str(n) for n in range(1, 10))),
                    Question("taxable_disability_income", "Line 11: your taxable disability income (boxes 2, 4, 5 or 9)"),
                    Question("spouse_taxable_disability_income", "Line 11: your spouse's taxable disability income (box 5, or the under-65 spouse in box 6)")),
                   page=None, scope="Figures Part III lines 10-22 from the Part I box, line 13a, 13b, 14 (AGI) and 21 (Credit Limit Worksheet amount) typed on the screen, plus the disability income facts. The credit flows to Schedule 3 line 6d."),
    "1040es": Calc(_ES_INPUT_LINES, _form1040es,
                   (Question("filing_status", "Filing status for the 2025 tax rate schedule", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                    Question("has_preferential_income", "Qualified dividends, net capital gain or a foreign exclusion applies on line 4?", "yesno"),
                    Question("farmer_or_fisherman", "At least two-thirds of gross income is from farming or fishing?", "yesno"),
                    Question("line4_tax", "Reviewed line 4 tax figure (only when line 4 has preferential income or a foreign exclusion)"),
                    Question("prior_year_tax", "2024 tax on line 12b (leave blank if there was no 2024 return or a short 2024 year)"),
                    Question("prior_year_agi", "2024 AGI for the 110% prior-year safe harbor check"),
                    Question("prior_year_overpayment_applied", "2024 overpayment applied to the first 2025 installment (line 15)"),
                    Question("other_line16_taxes", "Other taxes you expect to include on Form 1040 line 16 (part of line 6)")),
                   page=8, scope="Figures lines 1-15 of the 2025 Estimated Tax Worksheet. Pub. 505 Worksheets 2-5/2-6 need a reviewed line 4 tax answer; the annualized income method and more than the first overpayment installment stay manual."),
    "1040s1a": Calc(_S1A_INPUT_LINES, _form1040s1a,
                    (Question("filing_status", "Filing status for the Schedule 1-A thresholds", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                     Question("senior_self_eligible", "Line 36a: valid SSN and born before January 2, 1961?", "yesno"),
                     Question("senior_spouse_eligible", "Line 36b: spouse has a valid SSN and was born before January 2, 1961?", "yesno")),
                    page=None, scope="Figures lines 1-38 of Schedule 1-A from the screen entries and the reviewed eligibility facts. Line 4c uses the larger of 4a and 4b unless 4c is typed on the screen."),
    "1040sh": Calc(_SH_INPUT_LINES, _form1040sh,
                   (Question("line_a", "Line A: paid any one household employee cash wages of $2,800 or more?", "yesno"),
                    Question("line_b", "Line B: withheld federal income tax for a household employee?", "yesno"),
                    Question("line_c", "Line C: paid total cash wages of $1,000 or more in any quarter?", "yesno"),
                    Question("line9", "Line 9: paid total cash wages of $1,000 or more in any quarter?", "yesno"),
                    Question("line10", "Line 10: paid unemployment contributions to only one state?", "yesno"),
                    Question("line11", "Line 11: paid all state unemployment contributions by April 15, 2026?", "yesno"),
                    Question("line12", "Line 12: were all FUTA-taxable wages also taxable for state unemployment tax?", "yesno"),
                    Question("line27_required_1040", "Line 27: are you required to file Form 1040?", "yesno"),
                    Question("section_a_state", "Section A line 13: two-letter state code", "text"),
                    Question("state_rows", "Section B line 17 rows as JSON list (state, wages, rate, contributions)", "text"),
                    Question("late_contributions", "Worksheet 1: state contributions paid after the Form 1040 due date", "money"),
                    Question("credit_reduction_rows", "Worksheet 2 rows as JSON list (state, futa_wages)", "text")),
                   page=None, scope="Figures Schedule H lines 1-27. Section A uses line 13-15; Section B needs the line 17 state rows as JSON. Worksheet 2 covers credit-reduction states. Line 17 rows and the worksheets are review workpapers only."),
    "1040sj": Calc(_SJ_INPUT_LINES, _form1040sj,
                   (Question("filing_status", "Filing status for the 2022-2025 tax rate schedules", "choice", ("single", "mfj", "mfs", "hoh", "qss")),),
                   page=None, scope="Figures Schedule J lines 1-23 using the printed 2022-2025 rate schedules. Prior-year lines 5, 9, 13, 19, 20 and 21 are reviewed entries. If line 2b or 2c is more than zero, the result carries a review note: the Schedule D Tax Worksheet path is not built."),
    "1120sn": Calc(_SN_INPUT_LINES, _form1120sn,
                   (Question("line_1a", "Line 1a: any foreign disregarded entity or foreign branch?", "yesno"),
                    Question("line_3", "Line 3: at least a 10% interest in another foreign partnership?", "yesno"),
                    Question("line_5", "Line 5: distribution from, grantor of, or transferor to a foreign trust?", "yesno"),
                    Question("line_6a", "Line 6a: foreign financial account interest or signature authority?", "yesno"),
                    Question("line_7a", "Line 7a: claiming the extraterritorial income exclusion?", "yesno"),
                    Question("line_8", "Line 8: specified domestic entity required to file Form 8938?", "yesno")),
                   page=None, scope="Checks Schedule N page 1 answers, counts and line 7c, and lists the forms or statements the answers call for. Counts and the country use the page 1 text boxes. The schedule is required when any answer is Yes or any count or line 7c is more than zero."),
}


def run(form, screen_values, answers, *, reviewed):
    """Figure a form from its screen values {field name: text}. Returns (result, page for apply_calculation)."""
    from taxora.diagnostics import refuse
    from taxora.form_screens import TITLES
    title = TITLES.get(form, str(form))
    calc = CALCS.get(form)
    if calc is None:
        raise refuse(title, "Calculate", f"{title} has no connected calculation.",
                     "Open a screen that shows a Calculate button, or enter the result by hand.")
    if reviewed is not True:
        raise refuse(title, "Review", "Review the entries and confirm before calculating.",
                     "Tick the box that confirms you checked the entries, then calculate again.")
    entries = {}
    for name, text in screen_values.items():
        _, page, line = name.split(":", 2)
        if line in calc.entry and (calc.page is None or page == f"p{calc.page}") and str(text).strip():
            entries[line] = str(text).strip()
    return calc.run(entries, dict(answers)), calc.page
