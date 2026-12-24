"""Form 1120 page 1 income, deductions, Schedule J tax and payment chain.

Printed lines: 1c = 1a - 1b; 3 = 1c - 2; 11 = 3 through 10; 27 = 12 through 26;
28 = 11 - 27; 29c = 29a + 29b; 30 = 28 - 29c; 31 = tax on line 30; 32 = Form 1062 line 15;
35 owed and 36 overpayment against lines 31 + 32 (f1120--2025).
Scope: page 1 with one flat 21% rate and Schedule J lines 1a-12. Schedule J credit limits,
alternative minimum tax, deferred tax lines and Schedule J payments remain refused/explicit inputs.
Form 1120 line 29a uses the 2025 pre-2018/post-2017 NOL split; its 80% base is line 28 less the
line 29b special deductions other than section 250, and it can't exceed line 28 less line 29b. Vintage eligibility and historical usage remain caller-reviewed.
RATE: 21% flat under IRC 11(b), verified in the 2025 Instructions for Form 1120.
Exact Decimal money. Blank input is refused. Negative taxable income yields zero tax.
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.engine import evaluate
from taxora.generated_2025 import FORM_1120
from taxora.model import Package, Source
from taxora.form1120_year_sources import business_source, form_facts, validate_business_year
from taxora.corporate_nol_roll import nol_deduction_2025
from taxora.hoa_form8611 import compute as compute_form8611
from taxora.form1120_schedule_c import compute as compute_schedule_c
from taxora.form8993 import compute as compute_form8993
from taxora.form1120_credits import form3800_corporate, form8827

from taxora.diagnostics import refuse

FORM = "Form 1120"


def _line(label):
    match = re.search(r"\bline\s+([0-9]+[A-Za-z]?)", str(label))
    return match.group(1) if match else "n/a"

CORPORATE_RATE = Decimal("0.21")
CENT = Decimal("0.01")


def _package(tax_year):
    """Form 1120 page 1 package for the requested year (2024 or 2025 only)."""
    validate_business_year(tax_year)
    if tax_year == 2025:
        return FORM_1120
    source = business_source("f1120", 2024)
    return Package(2024, "federal", "1120", "2024-p1-v1", FORM_1120.inputs, FORM_1120.rules,
                   (Source("1120", "2024 Form 1120", source["url"], 2024, "Page 1", source["sha256"]),))

INCOME_FIELDS = ("dividends", "interest", "gross_rents", "gross_royalties",
                 "capital_gain_net_income", "gain_4797", "other_income")
DEDUCTION_FIELDS = ("officer_compensation", "salaries", "repairs", "bad_debts", "rents",
                    "taxes_licenses", "interest_expense", "charitable_contributions",
                    "depreciation", "depletion", "advertising", "pension_plans",
                    "employee_benefits", "energy_efficient_buildings", "other_deductions")
PAGE_ROWS = dict(enumerate(INCOME_FIELDS, 4)) | dict(enumerate(DEDUCTION_FIELDS, 12))
LEGACY_ROWS = {4, 5, 10, 13, 17, 20, 22, 26}


def _req(name, value):
    if value is None:
        raise refuse('Form 1120', _line(name), f"Missing Form 1120 input: {name}.", f"Enter {name} on the Form 1120 workpaper; enter 0 if none.")
    return money(value)


def compute(*, gross_receipts, returns_allowances, cost_of_goods_sold, payments,
            nol_deduction=None, special_deductions, schedule_j_inputs=None, schedule_c_inputs=None,
            form8993_inputs=None, section1062_installment="0.00", tax_year=2025,
            schedule_ph_inputs=None, **amounts) -> dict:
    validate_business_year(tax_year)
    facts = form_facts(tax_year)
    if tax_year == 2024 and (schedule_c_inputs is not None or form8993_inputs is not None):
        raise refuse('Form 1120', '4', "Form 1120 Schedule C and Form 8993 workpapers are not verified for 2024; "
                         "enter lines 4 and 29b as reviewed amounts.", 'Enter lines 4 and 29b as reviewed amounts for 2024.')
    package = _package(tax_year)
    gross = _req("line 1a gross receipts", gross_receipts)
    returns = _req("line 1b returns and allowances", returns_allowances)
    cogs = _req("line 2 cost of goods sold", cost_of_goods_sold)
    paid = _req("line 33 total payments", payments)
    special = _req("line 29b special deductions", special_deductions)
    # Line 29a may be left out (None) when both carryover vintages are given: it is then figured
    # from line 28 (i1120 2025, line 29a and line 30 "Net operating loss (NOL)").
    figure_nol = nol_deduction is None
    if figure_nol and not ("pre2018_nol_carryover" in amounts and "post2017_nol_carryover" in amounts):
        raise refuse('Form 1120', '29a', "Missing Form 1120 input: line 29a net operating loss deduction "
                         "(or give pre2018_nol_carryover and post2017_nol_carryover to figure it).", 'Enter line 29a, or give both pre2018_nol_carryover and post2017_nol_carryover.')
    nol = Decimal("0.00") if figure_nol else _req("line 29a net operating loss deduction", nol_deduction)
    if figure_nol and type(schedule_c_inputs) is dict and "section247" in schedule_c_inputs:
        # Section 247's limit is figured after the NOL deduction while the 80% base is after section 247.
        raise refuse('Form 1120', '29a', "Figuring line 29a with a Schedule C line 21 (section 247) deduction "
                     "isn't built.", 'Enter line 29a as a reviewed amount.')

    page = {"1a": gross, "1b": returns, "2": cogs, "29a": nol, "29b": special}
    # Older records omit the entire expansion. Never accept a partially entered set.
    expanded = any(name in amounts for n, name in PAGE_ROWS.items() if n not in LEGACY_ROWS)
    for n, name in PAGE_ROWS.items():
        default = None if expanded or n in LEGACY_ROWS else 0
        page[str(n)] = _req(name, amounts.get(name, default))
    result = evaluate(package, {n: str(value) for n, value in page.items()})
    if len(result.lines) != len(package.rules):
        raise refuse('Form 1120', 'n/a', "Incomplete Form 1120 page 1 arithmetic.", 'Fill every page 1 input line, then calculate again.')
    calculated = {n: Decimal(value) for n, value in result.lines.items()}
    l28 = calculated["28"]
    if figure_nol:
        # Line 28 comes before line 29a, so the first pass gives the NOL base; special deductions
        # are an input here (no Schedule C or Form 8993 workpaper, so no section 250 amount).
        # With a Form 8993 workpaper line 29b holds the section 250 deduction, which section 250(a)(2)
        # limits after the NOL deduction; the 80% base leaves it out (section 172(a)(2)(B)(ii)(I)).
        # The non-section-250 special deductions come from a first Schedule C pass with no section 250.
        base_special = special
        if schedule_c_inputs is not None and form8993_inputs is not None:
            base_special = compute_schedule_c(workpaper=schedule_c_inputs, line28=f"{l28:.2f}",
                                              line4_dividends=f"{page['4']:.2f}")["line24"]
        nol = _corporate_nol(l28, special, special - base_special, amounts)["deduction"]
        page["29a"] = nol
        result = evaluate(package, {n: str(value) for n, value in page.items()})
        calculated = {n: Decimal(value) for n, value in result.lines.items()}
    schedule_c = None
    form8993 = None
    if schedule_c_inputs is not None:
        schedule_c = compute_schedule_c(workpaper=schedule_c_inputs, line28=f"{l28:.2f}",
                                        line4_dividends=f"{page['4']:.2f}",
                                        nol_deduction=f"{nol:.2f}")
        if form8993_inputs is not None:
            required_8993 = {"workpaper", "taxable_income_without_section250"}
            if type(form8993_inputs) is not dict or set(form8993_inputs) != required_8993:
                raise refuse('Form 8993', '24', "Form 8993 inputs require its reviewed workpaper and line 24 taxable income.", 'Give the reviewed Form 8993 workpaper with line 24 taxable income.')
            taxable_without_250 = _req("Form 8993 line 24 taxable income without section 250",
                                        form8993_inputs["taxable_income_without_section250"])
            expected_without_250 = l28 - nol - schedule_c["line24"]
            if taxable_without_250 != expected_without_250:
                raise refuse('Form 1120', '24', "Form 8993 line 24 must equal Form 1120 line 28 less line 29a and non-section-250 special deductions.", 'Correct the entries so line 24 equals Form 1120 line 28 less line 29a and non-section-250 special deductions.')
            form8993 = compute_form8993(workpaper=form8993_inputs["workpaper"],
                                        form1120_line11=f"{calculated['11']:.2f}",
                                        taxable_income_without_section250=f"{taxable_without_250:.2f}")
            schedule_c = compute_schedule_c(workpaper=schedule_c_inputs, line28=f"{l28:.2f}",
                                            line4_dividends=f"{page['4']:.2f}",
                                            nol_deduction=f"{nol:.2f}",
                                            section250_deduction=f"{form8993['section250_deduction']:.2f}")
            ws = schedule_c["worksheet"]
            if figure_nol and ws is not None and schedule_c["line22"] and (ws[8] is None or ws[21] is None):
                # The section 246(b) worksheet then splits a limit (its 65% or 50% tier) between the
                # dividends-received deductions and section 250, so each depends on the other through the
                # NOL; the final section 250 regulations give no order.
                raise refuse('Form 1120', '29a', "Figuring line 29a when the section 246(b) limit splits between "
                             "dividends and section 250 isn't built.", 'Enter line 29a as a reviewed amount.')
        elif schedule_c["line22"]:
            raise refuse('Form 1120', '22', "Form 1120 Schedule C line 22 requires a computed Form 8993 workpaper.", 'Check the entry meets: a computed Form 8993 workpaper.')
        if schedule_c["line24"] != special:
            raise refuse('Form 1120', '29b', "Form 1120 line 29b special deductions must match Schedule C line 24.", 'Correct the entries so line 29b special deductions match Schedule C line 24.')
        if form8993 is not None and calculated["30"] + schedule_c["line22"] != form8993["lines"][24]:
            raise refuse('Form 1120', '24', "Form 8993 line 24 must reconcile to Form 1120 line 30 plus Schedule C line 22.", 'Correct the entries so line 24 reconciles to Form 1120 line 30 plus Schedule C line 22.')
    elif form8993_inputs is not None:
        raise refuse('Form 1120', 'n/a', "Form 8993 calculation requires the Form 1120 Schedule C workpaper.", 'Check the entry meets: the Form 1120 Schedule C workpaper.')
    nol_detail = _corporate_nol(l28, special, schedule_c["line22"] if schedule_c else Decimal("0.00"),
                                amounts, nol_given=nol)
    if nol != nol_detail["deduction"]:
        raise refuse('Form 1120', '29a', "Reported line 29a NOL deduction does not match the reviewed vintage computation.", 'Correct the entries so the reported line 29a NOL deduction matches the reviewed vintage computation.')
    l30 = calculated["30"]
    if schedule_j_inputs is None:
        schedule_j_inputs = {}
    if type(schedule_j_inputs) is not dict:
        raise refuse('Form 1120', 'n/a', "Reviewed Schedule J inputs must be an object.", 'Give the Schedule J inputs as an object.')
    schedule_ph = None
    if schedule_ph_inputs is not None:
        # Schedule PH (Form 1120): Part I line 1 is page 1 line 28 and line 2 is page 1 line 19; line 26
        # goes to Schedule J line 8 (f1120sph Rev. 11-2015).
        from taxora.form1120_schedule_ph import schedule_ph as compute_schedule_ph
        if tax_year != 2025:
            raise refuse('Form 1120', '8', "Schedule PH is wired for 2025 only.", 'Enter Schedule J line 8 as a reviewed amount for other years.')
        if "phc_tax" in schedule_j_inputs:
            raise refuse('Form 1120', '8', "Schedule J line 8 is figured from Schedule PH; don't enter phc_tax too.", 'Remove phc_tax from the Schedule J inputs.')
        ph_in = dict(schedule_ph_inputs) if type(schedule_ph_inputs) is dict else None
        if ph_in is None or type(ph_in.get("part1")) is not dict or {"1", "2"} & set(ph_in["part1"]) \
                or "reviewed" in ph_in:
            raise refuse('Form 1120', '8', "Schedule PH inputs need part1 without lines 1 and 2 (they come from page 1 lines 28 and 19) and no reviewed flag of their own.", 'Leave Schedule PH Part I lines 1 and 2 out; they are figured.')
        ph_in["part1"] = dict(ph_in["part1"], **{"1": f"{l28:.2f}", "2": f"{page['19']:.2f}"})
        schedule_ph = compute_schedule_ph(**ph_in, reviewed=True)
        schedule_j_inputs = dict(schedule_j_inputs, phc_tax=f"{schedule_ph['26']:.2f}")
    j = schedule_j(taxable_income=f"{l30:.2f}", tax_year=tax_year, **schedule_j_inputs)
    lihtc_8611 = j.pop("form_8611", [])
    form_1118 = j.pop("form_1118", None)
    if "23" in j and j["23"] != paid:
        raise refuse('Form 1120', '33', "Form 1120 line 33 payments do not reconcile to Schedule J line 23.", 'Correct the entries so line 33 payments reconcile to Schedule J line 23.')
    l31 = j["12"]  # Form 1120 page 1 line 31 = Schedule J line 12.
    # Line 32: first installment of section 1062 applicable net tax liability (Form 1062
    # line 15). 2025 lines 35/36 measure line 33 against lines 31 and 32 (and 34, added by
    # form1120_return when a penalty is entered).
    if not facts["section_1062_on_1120_page1"]:
        if _req("line 32 first installment of section 1062 net tax liability", section1062_installment) != 0:
            raise refuse('Form 1120', '32', "Form 1120 line 32 is reserved for future use on the 2024 form and must be zero.", 'Set line 32 to zero; the 2024 form reserves it.')
        l32 = Decimal("0.00")
    else:
        l32 = _req("line 32 first installment of section 1062 net tax liability", section1062_installment)
    if l32 < 0:
        raise refuse('Form 1120', '32', "Form 1120 line 32 cannot be negative.", 'Enter Form 1120 line 32 as zero or more.')
    l35 = max(l31 + l32 - paid, Decimal("0.00"))
    l36 = max(paid - l31 - l32, Decimal("0.00"))
    page1_inputs = {"1a": gross, "1b": returns, "2": cogs,
                    **{str(line): page[str(line)] for line in PAGE_ROWS}}
    result = {**page1_inputs, **calculated, "29a": nol, "29b": special,
              "31": l31, "32": l32, "35": l35, "36": l36,
              "schedule_j": j, "payments": paid, "form_8611": lihtc_8611,
              "schedule_c": schedule_c, "form_8993": form8993, "nol": nol_detail}
    if form_1118 is not None:
        result["form_1118"] = form_1118
    if schedule_ph is not None:
        result["schedule_ph"] = schedule_ph
    return result


def _corporate_nol(l28, special, section250, amounts, nol_given=None):
    """Line 29a with the 2025 pre-2018 / post-2017 split and the carryover to 2026.

    i1120 2025, line 29a: enter the NOL carryovers "but do not enter more than the corporation's
    taxable income (after special deductions)"; line 30: the 2025 deduction can't exceed pre-2018
    NOLs plus the lesser of post-2017 NOLs or 80% of taxable income figured without the section
    172, 199A and 250 deductions (so after the other line 29b special deductions). A line 30 of
    zero or less is this year's NOL, a post-2017 loss carried forward (farming and insurance
    carrybacks are not built). Without carryover inputs, line 29a is the entered amount and
    both carryovers are taken as that amount, as before.
    """
    has_pre = "pre2018_nol_carryover" in amounts
    has_post = "post2017_nol_carryover" in amounts
    if has_pre != has_post:
        raise refuse('Form 1120', 'n/a', "Both pre2018_nol_carryover and post2017_nol_carryover are required together.", 'Enter both pre2018_nol_carryover and post2017_nol_carryover, or neither.')
    pre = _req("pre-2018 NOL carryover", amounts["pre2018_nol_carryover"] if has_pre else "0.00")
    post = _req("post-2017 NOL carryover",
                amounts["post2017_nol_carryover"] if has_post else f"{nol_given:.2f}")
    base = l28 - (special - section250)
    limit = nol_deduction_2025(taxable_income_without_nol_199a_250=f"{base:.2f}",
                               pre2018_carryover=f"{pre:.2f}", post2017_carryover=f"{post:.2f}")
    pre_used, post_used = limit["pre2018_used"], limit["post2017_used"]
    room = max(l28 - special, Decimal("0.00"))
    if pre_used + post_used > room:
        post_used = max(room - pre_used, Decimal("0.00"))
        pre_used = min(pre_used, room)
    deduction = pre_used + post_used
    generated = max(-(l28 - special), Decimal("0.00")) if deduction == 0 else Decimal("0.00")
    return {"base_80pct": base, "limit_80pct": limit["limit_80pct"], "pre2018_used": pre_used,
            "post2017_used": post_used, "deduction": deduction, "generated_2025": generated,
            "pre2018_carryover_out": pre - pre_used,
            "post2017_carryover_out": post - post_used + generated}


TAX_LINES = ("1b", "1c", "1d", "1e", "1f", "1g", "1z")  # Schedule J chapter 1 taxes (printed 2025)
CREDIT_LINES = ("5a", "5b", "5c", "5d", "5e", "5f")  # Schedule J credits (printed 2025)
DEFERRED_LIFO_SHARE = Decimal("0.75")  # i1120 2025, line 11c Step 4
OTHER_TAX_LINES = ("9a", "9b", "9c", "9d", "9e", "9f", "9g", "9z")  # Schedule J other taxes


def schedule_j(*, taxable_income, credits="0.00", credit_lines=None, phc_tax="0.00",
               other_tax_lines=None, form_8611=None, deferred_11b="0.00", deferred_11c="0.00",
               payment_lines=None, tax_lines=None, camt="0.00", lifo_recapture_amount="0.00",
               whole_dollars=False, form_3800=None, form_8827=None, form_1118=None,
               form_4626=None, tax_year=2025) -> dict:
    """Schedule J lines 1a through 12.

    1a = page 1 line 30 x 21% (printed 2025 Instructions for Form 1120, line 1a).
    tax_lines: reviewed Schedule J lines 1b-1z (Form 1120-L, 8621, 8978 increase, 197(f),
      8991, 4255 column (q), other chapter 1 tax); line 2 = 1a through 1z.
    camt: line 3, Form 4626 Part II line 13; line 4 = 2 + 3.
    form_4626: reviewed Form 4626 entries (keyword arguments of taxora.form4626.corporate_amt
      without ``reviewed``); line 3 is then figured and may not also be entered as camt. Part II
      line 10 is Schedule J line 1a less the foreign tax credit on line 5a, and line 11 is
      Schedule J line 1f (i4626--2025, Part II lines 10 and 11, which name line 1a, not line 2);
      the caller leaves both out. The LIFO step 2 run figures Form 4626 again at its income.
    credit_lines: dict of Schedule J lines 5a-5f (line 6 = their sum; line 7 = 4 - 6).
      Refused if line 6 exceeds line 4.
    form_3800: reviewed Form 3800 amounts (taxora.form1120_credits.form3800_corporate); line 5c
      is then Form 3800 Part II line 38 and may not also be entered in credit_lines.
    form_8827: reviewed Form 8827 amounts (taxora.form1120_credits.form8827); line 5d is then
      Form 8827 line 11 and may not also be entered in credit_lines.
    form_1118: reviewed Form 1118 input set (taxora.form1118.compute); line 5a is then Part III line 10
      and may not also be entered in credit_lines. Its U.S. tax liability may not exceed line 4.
    phc_tax: Schedule J line 8 (Schedule PH); other_tax_lines: lines 9a-9z (line 10 = sum).
    deferred_11b: line 11b deferred QEF tax (Form 8621 Part III), entered.
    lifo_recapture_amount: the LIFO recapture amount included in line 30 (i1120 2025 line 10
      and line 11c). Line 11c follows the four steps: Step 1 is this Schedule J (lines 7 + 8
      + 10); Step 2 completes Schedule J again with line 30 less the LIFO recapture amount and
      the same other entries; Step 3 is the difference (the LIFO recapture tax); Step 4,
      line 11c = 75% of Step 3. Entering line 11c directly (deferred_11c) is refused.
      Line 12 = 11a - (11b + 11c).
    whole_dollars: the corporation rounds every amount to whole dollars (i1120 2025 "Rounding
      Off to Whole Dollars": drop under 50 cents, raise 50-99 cents); the computed lines 1a and
      11c are then rounded to the dollar. Entered amounts with cents are left for the caller to
      refuse.
    payment_lines: line 15 (Form 4466 refund) is printed in parentheses and subtracted in
      line 19 ("Combine lines 13 through 18"). The legacy `credits` string
      argument is still refused when nonzero.
    """
    validate_business_year(tax_year)
    facts = form_facts(tax_year)
    if tax_year == 2024 and any(x is not None for x in (form_8611, form_3800, form_8827, form_1118, form_4626)):
        raise refuse('Form 1118', 'n/a', "Form 1118, Form 3800, Form 8827, Form 8611 and Form 4626 are not verified for tax year 2024; "
                         "enter the reviewed Schedule J credit lines directly.", 'Enter the Schedule J credit lines as reviewed amounts for 2024.')
    l30 = _req("page 1 line 30 taxable income", taxable_income)
    if money(credits) != 0:
        raise refuse('Form 1120', 'n/a', "Use credit_lines for Schedule J credits 5a-5f.", 'Use credit_lines for Schedule J credits 5a-5f.')
    if type(whole_dollars) is not bool:
        raise refuse('Form 1120', 'n/a', "whole_dollars must be true or false.", 'Set whole_dollars to true or false.')
    unit = Decimal("1") if whole_dollars else CENT
    l1a = (max(l30, Decimal("0.00")) * CORPORATE_RATE).quantize(unit, rounding=ROUND_HALF_UP)
    tax_lines = dict(tax_lines or {})
    for key in tax_lines:
        if key not in TAX_LINES:
            raise refuse('Schedule J (Form 1120)', 'n/a', f"Schedule J line {key} is not a chapter 1 tax line 1b-1z.", 'Enter a chapter 1 tax line from 1b through 1z.')
    taxes = {k: _req(f"Schedule J line {k}", tax_lines.get(k, "0.00")) for k in TAX_LINES}
    if any(v < 0 for v in taxes.values()):
        raise refuse('Schedule J (Form 1120)', '1b', "Schedule J lines 1b-1z cannot be negative (a Form 8978 decrease goes on line 5f).", 'Enter Schedule J lines 1b-1z as zero or more.')
    l2 = l1a + sum(taxes.values(), Decimal("0.00"))
    credit_lines = dict(credit_lines or {})
    for key in credit_lines:
        if key not in CREDIT_LINES:
            raise refuse('Schedule J (Form 1120)', 'n/a', f"Schedule J line {key} is not a credit line 5a-5f.", 'Enter a credit line from 5a through 5f.')
    figured = {}
    camt_entered = camt
    if form_1118 is not None:
        from . import form1118 as _f1118
        if type(form_1118) is not dict:
            raise refuse('Form 1118', 'n/a', "Form 1118 entries must be a dict.", 'Enter the reviewed Form 1118 input set.')
        if "5a" in credit_lines:
            raise refuse('Schedule J (Form 1120)', '5a', "Schedule J line 5a is figured from Form 1118; don't enter it too.", 'Remove line 5a from the entered credits; Form 1118 figures it.')
        # Form 1118 Schedule B line 8a is "taxable income from the corporation's tax return" (page 1
        # line 30) and line 10 is the regular tax liability of section 26(b): Schedule J line 2
        # less lines 1c, 1e and 1f, the same corporate regular tax Form 8827 line 4 uses. Left out
        # (None), they are filled from this Schedule J; entered, they must agree.
        regular_26b = l2 - taxes["1c"] - taxes["1e"] - taxes["1f"]
        form_1118 = dict(form_1118)
        if form_1118.get("us_tax_liability") is None:
            form_1118["us_tax_liability"] = f"{regular_26b:.2f}"
        elif _req("Form 1118 line 10", form_1118["us_tax_liability"]).quantize(unit, rounding=ROUND_HALF_UP) != regular_26b:
            raise refuse('Form 1118', '10', "Form 1118 line 10 must equal the regular tax on Schedule J (line 2 less lines 1c, 1e and 1f).", 'Leave Form 1118 line 10 out so it is taken from Schedule J, or correct it.')
        if type(form_1118.get("categories")) is list:
            cats = []
            for cat in form_1118["categories"]:
                cat = dict(cat) if type(cat) is dict else cat
                if type(cat) is dict:
                    if cat.get("worldwide_taxable_income") is None:
                        cat["worldwide_taxable_income"] = f"{l30:.2f}"
                    elif _req("Form 1118 line 8a", cat["worldwide_taxable_income"]).quantize(unit, rounding=ROUND_HALF_UP) != l30.quantize(unit, rounding=ROUND_HALF_UP):
                        raise refuse('Form 1118', '8a', "Form 1118 line 8a must equal Form 1120 page 1 line 30 taxable income.", 'Leave Form 1118 line 8a out so it is taken from line 30, or correct it.')
                cats.append(cat)
            form_1118["categories"] = cats
        figured["form_1118"] = _f1118.compute(form_1118)
        credit_lines["5a"] = f"{figured['form_1118']['part_iii_line10']:.2f}"
    if form_4626 is not None:
        from . import form4626 as _f4626
        if _req("Schedule J line 3 corporate alternative minimum tax", camt) != 0:
            raise refuse('Schedule J (Form 1120)', '3', "Schedule J line 3 is figured from Form 4626; don't enter camt too.", 'Leave camt at zero; Form 4626 figures line 3.')
        if type(form_4626) is not dict:
            raise refuse('Form 4626', '1', "Form 4626 entries must be a dict.", 'Enter the Form 4626 answers and Part II amounts.')
        part_ii = form_4626.get("part_ii")
        if part_ii is not None and ("regular_tax" in part_ii or "base_erosion_tax" in part_ii):
            raise refuse('Form 4626', '10', "Form 4626 Part II lines 10 and 11 come from Schedule J; don't enter them.", 'Remove regular_tax and base_erosion_tax from the Part II entries.')
        ftc = _req("Schedule J line 5a", credit_lines.get("5a", "0.00"))
        if part_ii is not None:
            part_ii = {**part_ii, "regular_tax": f"{max(l1a - ftc, Decimal('0.00')):.2f}",
                       "base_erosion_tax": f"{taxes['1f']:.2f}"}
        figured["form_4626"] = _f4626.corporate_amt(**{**form_4626, "part_ii": part_ii}, reviewed=True)
        camt_part_ii = figured["form_4626"]["part_ii"]
        camt = f"{(camt_part_ii['13'] if camt_part_ii else Decimal('0.00')):.2f}"
    l3 = _req("Schedule J line 3 corporate alternative minimum tax", camt)
    if l3 < 0:
        raise refuse('Schedule J (Form 1120)', '3', "Schedule J line 3 corporate alternative minimum tax cannot be negative.", 'Enter Schedule J line 3 corporate alternative minimum tax as zero or more.')
    l4 = l2 + l3
    if form_1118 is not None and _req("Form 1118 U.S. tax liability", form_1118["us_tax_liability"]) > l4:
        raise refuse('Form 1118', '4', "Form 1118 U.S. tax liability cannot exceed Schedule J line 4.", 'Reduce Form 1118 U.S. tax liability so it is not more than Schedule J line 4.')
    if form_3800 is not None or form_8827 is not None:
        base = {k: _req(f"Schedule J line {k}", credit_lines.get(k, "0.00")) for k in CREDIT_LINES}
        if any(v < 0 for v in base.values()):
            raise refuse('Schedule J (Form 1120)', 'n/a', "Schedule J credits cannot be negative.", 'Enter Schedule J credits as zero or more.')
        base.update({"1c": taxes["1c"], "1e": taxes["1e"], "1f": taxes["1f"], "2": l2, "3": l3})
        if form_3800 is not None:
            if "5c" in credit_lines:
                raise refuse('Schedule J (Form 1120)', '5c', "Schedule J line 5c is figured from Form 3800; don't enter it too.", 'Remove line 5c from the entered credits; Form 3800 figures it.')
            figured["form_3800"] = form3800_corporate(base, form_3800, unit=unit)
            base["5c"] = figured["form_3800"]["38"]
            credit_lines["5c"] = f"{base['5c']:.2f}"
        if form_8827 is not None:
            if "5d" in credit_lines:
                raise refuse('Schedule J (Form 1120)', '5d', "Schedule J line 5d is figured from Form 8827; don't enter it too.", 'Remove line 5d from the entered credits; Form 8827 figures it.')
            figured["form_8827"] = form8827(base, form_8827)
            credit_lines["5d"] = f"{figured['form_8827']['11']:.2f}"
    l6 = sum((_req(f"Schedule J line {k}", credit_lines.get(k, "0.00")) for k in CREDIT_LINES),
             Decimal("0.00"))
    if l6 < 0:
        raise refuse('Schedule J (Form 1120)', 'n/a', "Schedule J credits cannot be negative.", 'Enter Schedule J credits as zero or more.')
    if l6 > l4:
        raise refuse('Schedule J (Form 1120)', '6', "Schedule J line 6 credits exceed line 4 tax; check the entered credits.", 'Reduce the Schedule J line 6 credits to line 4 tax or less.')
    l7 = l4 - l6
    l8 = _req("Schedule J line 8 personal holding company tax", phc_tax)
    other_tax_lines = dict(other_tax_lines or {})
    lihtc_8611 = []
    if form_8611 is not None:
        if type(form_8611) is not list or not form_8611:
            raise refuse('Form 8611', 'n/a', "Form 8611 requires a nonempty list of reviewed building workpapers.", 'Check the entry meets: a nonempty list of reviewed building workpapers.')
        seen_buildings = set()
        for workpaper in form_8611:
            result = compute_form8611(workpaper)
            if result["building_id"] in seen_buildings:
                raise refuse('Form 1120', 'n/a', "Each Form 8611 workpaper must identify a different building.", 'Give each Form 8611 workpaper its own building identifier.')
            seen_buildings.add(result["building_id"])
            lihtc_8611.append(result)
        computed_recapture = sum((form["lines"][14] for form in lihtc_8611), Decimal("0.00"))
        if "9b" in other_tax_lines:
            raise refuse('Form 1120', '9b', "Do not duplicate computed Form 8611 recapture in Schedule J line 9b.", 'Do not duplicate computed Form 8611 recapture in Schedule J line 9b.')
        other_tax_lines["9b"] = f"{computed_recapture:.2f}"
    for key in other_tax_lines:
        if key not in OTHER_TAX_LINES:
            raise refuse('Schedule J (Form 1120)', 'n/a', f"Schedule J line {key} is not an other-tax line 9a-9z.", 'Enter an other-tax line from 9a through 9z.')
    l10 = sum((_req(f"Schedule J line {k}", other_tax_lines.get(k, "0.00")) for k in OTHER_TAX_LINES),
              Decimal("0.00"))
    if _req("Schedule J line 11c", deferred_11c) != 0:
        raise refuse('Form 1120', '11c', "Enter the LIFO recapture amount (lifo_recapture_amount); line 11c is computed from it.", 'Enter the LIFO recapture amount (lifo_recapture_amount); line 11c is computed from it.')
    l11b = _req("Schedule J line 11b", deferred_11b)
    lifo_amount = _req("LIFO recapture amount", lifo_recapture_amount)
    if l11b < 0 or lifo_amount < 0:
        raise refuse('Schedule J (Form 1120)', 'n/a', "Schedule J deferred taxes and the LIFO recapture amount cannot be negative.", 'Enter Schedule J deferred taxes and the LIFO recapture amount as zero or more.')
    l11a = l7 + l8 + l10
    lifo_tax = Decimal("0.00")
    if lifo_amount:
        if lifo_amount > l30:
            raise refuse('Form 1120', '30', "The LIFO recapture amount cannot exceed page 1 line 30.", 'Reduce The LIFO recapture amount so it is not more than page 1 line 30.')
        entered = {k: v for k, v in credit_lines.items()
                   if not (k == "5c" and form_3800 is not None)
                   and not (k == "5d" and form_8827 is not None)}
        step2 = schedule_j(taxable_income=f"{l30 - lifo_amount:.2f}", credit_lines=entered,
                           phc_tax=phc_tax, other_tax_lines=other_tax_lines, tax_lines=tax_lines,
                           camt=camt_entered, whole_dollars=whole_dollars, form_3800=form_3800,
                           form_8827=form_8827, form_4626=form_4626, tax_year=tax_year)
        lifo_tax = l11a - step2["11a"]  # Step 3 (Step 1 is this computation)
    l11c = (lifo_tax * DEFERRED_LIFO_SHARE).quantize(unit, rounding=ROUND_HALF_UP)  # Step 4
    l12 = l11a - l11b - l11c
    if l12 < 0:
        raise refuse('Schedule J (Form 1120)', '12', "Schedule J line 12 cannot be negative: lines 11b and 11c exceed line 11a.", 'Enter Schedule J line 12 as zero or more.')
    result = {"1a": l1a, **taxes, "2": l2, "3": l3, "4": l4, "6": l6, "7": l7, "8": l8,
              **{line: _req(f"Schedule J line {line}", credit_lines.get(line, "0.00"))
                 for line in CREDIT_LINES},
              **{line: _req(f"Schedule J line {line}", other_tax_lines.get(line, "0.00"))
                 for line in OTHER_TAX_LINES},
              "10": l10, "11a": l11a, "11b": l11b, "11c": l11c, "12": l12}
    if lifo_amount:
        result["lifo_recapture_tax"] = lifo_tax
    result.update(figured)
    if lihtc_8611:
        result["form_8611"] = lihtc_8611
    if payment_lines is not None:
        required = set(facts["schedule_j_payment_lines"])
        if type(payment_lines) is not dict or set(payment_lines) != required:
            listed = ", ".join(facts["schedule_j_payment_lines"])
            raise refuse('Schedule J (Form 1120)', 'n/a', f"Schedule J payment lines require explicit reviewed amounts for {tax_year}: {listed}.", 'Enter a reviewed amount for each payment line listed in the message.')
        payments = {line: _req(f"Schedule J line {line}", value)
                    for line, value in payment_lines.items()}
        if any(value < 0 for value in payments.values()):
            raise refuse('Schedule J (Form 1120)', 'n/a', "Schedule J payments and refundable credits cannot be negative.", 'Enter Schedule J payments and refundable credits as zero or more.')
        if payments["16"] != 0:
            raise refuse('Schedule J (Form 1120)', '16', "Schedule J line 16 is reserved and must be zero.", 'Set Schedule J line 16 to zero.')
        # Line 15 is printed in parentheses: "Combine lines 13 through 18" subtracts it.
        l19 = sum((payments[str(line)] for line in (13, 14, 17, 18)), Decimal("0.00")) - payments["15"]
        if l19 < 0:
            raise refuse('Schedule J (Form 1120)', '15', "Schedule J line 15 Form 4466 refund cannot exceed lines 13, 14, 17 and 18.", 'Reduce Schedule J line 15 Form 4466 refund so it is not more than lines 13, 14, 17 and 18.')
        l21 = sum((payments[key] for key in ("20a", "20b", "20c", "20z")), Decimal("0.00"))
        elective = payments[facts["schedule_j_elective_payment_line"]]
        l23 = l19 + l21 + elective + payments.get("22b", Decimal("0.00"))
        result.update({**payments, "19": l19, "21": l21, "23": l23})
    return result
