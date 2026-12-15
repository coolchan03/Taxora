"""Form 1120 page 1 income, deductions, Schedule J tax and payment chain.

Printed lines: 1c = 1a - 1b; 3 = 1c - 2; 11 = 3 through 10; 27 = 12 through 26;
28 = 11 - 27; 29c = 29a + 29b; 30 = 28 - 29c; 31 = tax on line 30; 35 owed; 36 overpayment.
Scope: page 1 with one flat 21% rate and Schedule J lines 1a-12. Schedule J credit limits,
alternative minimum tax, deferred tax lines and Schedule J payments remain refused/explicit inputs.
Form 1120 line 29a uses the 2025 pre-2018/post-2017 NOL split; its 80% base is line 28 before
line 29b special deductions. Vintage eligibility and historical usage remain caller-reviewed.
RATE: 21% flat under IRC 11(b), verified in the 2025 Instructions for Form 1120.
Exact Decimal money. Blank input is refused. Negative taxable income yields zero tax.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.engine import evaluate
from taxora.generated_2025 import FORM_1120
from taxora.corporate_nol_roll import nol_deduction_2025
from taxora.hoa_form8611 import compute as compute_form8611
from taxora.form1120_schedule_c import compute as compute_schedule_c
from taxora.form8993 import compute as compute_form8993

CORPORATE_RATE = Decimal("0.21")
CENT = Decimal("0.01")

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
        raise ValueError(f"Missing Form 1120 input: {name}.")
    return money(value)


def compute(*, gross_receipts, returns_allowances, cost_of_goods_sold, payments,
            nol_deduction, special_deductions, schedule_j_inputs=None, schedule_c_inputs=None,
            form8993_inputs=None,
            **amounts) -> dict:
    gross = _req("line 1a gross receipts", gross_receipts)
    returns = _req("line 1b returns and allowances", returns_allowances)
    cogs = _req("line 2 cost of goods sold", cost_of_goods_sold)
    paid = _req("line 33 total payments", payments)
    nol = _req("line 29a net operating loss deduction", nol_deduction)
    special = _req("line 29b special deductions", special_deductions)

    page = {"1a": gross, "1b": returns, "2": cogs, "29a": nol, "29b": special}
    # Older records omit the entire expansion. Never accept a partially entered set.
    expanded = any(name in amounts for n, name in PAGE_ROWS.items() if n not in LEGACY_ROWS)
    for n, name in PAGE_ROWS.items():
        default = None if expanded or n in LEGACY_ROWS else 0
        page[str(n)] = _req(name, amounts.get(name, default))
    result = evaluate(FORM_1120, {n: str(value) for n, value in page.items()})
    if len(result.lines) != len(FORM_1120.rules):
        raise ValueError("Incomplete Form 1120 page 1 arithmetic.")
    calculated = {n: Decimal(value) for n, value in result.lines.items()}
    l28 = calculated["28"]
    schedule_c = None
    form8993 = None
    if schedule_c_inputs is not None:
        schedule_c = compute_schedule_c(workpaper=schedule_c_inputs, line28=f"{l28:.2f}",
                                        line4_dividends=f"{page['4']:.2f}",
                                        nol_deduction=f"{nol:.2f}")
        if form8993_inputs is not None:
            required_8993 = {"workpaper", "taxable_income_without_section250"}
            if type(form8993_inputs) is not dict or set(form8993_inputs) != required_8993:
                raise ValueError("Form 8993 inputs require its reviewed workpaper and line 24 taxable income.")
            taxable_without_250 = _req("Form 8993 line 24 taxable income without section 250",
                                        form8993_inputs["taxable_income_without_section250"])
            expected_without_250 = l28 - nol - schedule_c["line24"]
            if taxable_without_250 != expected_without_250:
                raise ValueError("Form 8993 line 24 must equal Form 1120 line 28 less line 29a and non-section-250 special deductions.")
            form8993 = compute_form8993(workpaper=form8993_inputs["workpaper"],
                                        form1120_line11=f"{calculated['11']:.2f}",
                                        taxable_income_without_section250=f"{taxable_without_250:.2f}")
            schedule_c = compute_schedule_c(workpaper=schedule_c_inputs, line28=f"{l28:.2f}",
                                            line4_dividends=f"{page['4']:.2f}",
                                            nol_deduction=f"{nol:.2f}",
                                            section250_deduction=f"{form8993['section250_deduction']:.2f}")
        elif schedule_c["line22"]:
            raise ValueError("Form 1120 Schedule C line 22 requires a computed Form 8993 workpaper.")
        if schedule_c["line24"] != special:
            raise ValueError("Form 1120 line 29b special deductions must match Schedule C line 24.")
        if form8993 is not None and calculated["30"] + schedule_c["line22"] != form8993["lines"][24]:
            raise ValueError("Form 8993 line 24 must reconcile to Form 1120 line 30 plus Schedule C line 22.")
    elif form8993_inputs is not None:
        raise ValueError("Form 8993 calculation requires the Form 1120 Schedule C workpaper.")
    has_pre = "pre2018_nol_carryover" in amounts
    has_post = "post2017_nol_carryover" in amounts
    if has_pre != has_post:
        raise ValueError("Both pre2018_nol_carryover and post2017_nol_carryover are required together.")
    pre_nol = _req("pre-2018 NOL carryover", amounts["pre2018_nol_carryover"] if has_pre else "0.00")
    post_nol = _req("post-2017 NOL carryover", amounts["post2017_nol_carryover"] if has_post else nol_deduction)
    # Form 1120 line 28 precedes line 29a NOL and line 29b special deductions;
    # section 250 and NOL deductions are excluded from the 80% limit base.
    nol_limit = nol_deduction_2025(
        taxable_income_without_nol_199a_250=f"{l28:.2f}",
        pre2018_carryover=f"{pre_nol:.2f}",
        post2017_carryover=f"{post_nol:.2f}",
    )
    if nol != nol_limit["deduction"]:
        raise ValueError("Reported line 29a NOL deduction does not match the reviewed vintage computation.")
    l30 = calculated["30"]
    if schedule_j_inputs is None:
        schedule_j_inputs = {}
    if type(schedule_j_inputs) is not dict:
        raise ValueError("Reviewed Schedule J inputs must be an object.")
    j = schedule_j(taxable_income=f"{l30:.2f}", **schedule_j_inputs)
    lihtc_8611 = j.pop("form_8611", [])
    if "23" in j and j["23"] != paid:
        raise ValueError("Form 1120 line 33 payments do not reconcile to Schedule J line 23.")
    l31 = j["12"]  # Form 1120 page 1 line 31 = Schedule J line 12.
    l35 = max(l31 - paid, Decimal("0.00"))
    l36 = max(paid - l31, Decimal("0.00"))
    page1_inputs = {"1a": gross, "1b": returns, "2": cogs,
                    **{str(line): page[str(line)] for line in PAGE_ROWS}}
    return {**page1_inputs, **calculated, "29a": nol, "29b": special,
            "31": l31, "35": l35, "36": l36,
            "schedule_j": j, "payments": paid, "form_8611": lihtc_8611,
            "schedule_c": schedule_c, "form_8993": form8993}


CREDIT_LINES = ("5a", "5b", "5c", "5d", "5e", "5f")  # Schedule J credits (printed 2025)
OTHER_TAX_LINES = ("9a", "9b", "9c", "9d", "9e", "9f", "9g", "9z")  # Schedule J other taxes


def schedule_j(*, taxable_income, credits="0.00", credit_lines=None, phc_tax="0.00",
               other_tax_lines=None, form_8611=None, deferred_11b="0.00", deferred_11c="0.00",
               payment_lines=None) -> dict:
    """Schedule J lines 1a through 12.

    1a = page 1 line 30 x 21% (printed 2025 Instructions for Form 1120, line 1a).
    credit_lines: dict of Schedule J lines 5a-5f (line 6 = their sum; line 7 = 4 - 6).
      Refused if line 6 exceeds line 4 (limitations not built: no guessing).
    phc_tax: Schedule J line 8 (Schedule PH); other_tax_lines: lines 9a-9z (line 10 = sum).
    deferred_11b / deferred_11c must be zero (not built). The legacy `credits` string
      argument is still refused when nonzero.
    """
    l30 = _req("page 1 line 30 taxable income", taxable_income)
    if money(credits) != 0:
        raise ValueError("Use credit_lines for Schedule J credits 5a-5f.")
    l1a = (max(l30, Decimal("0.00")) * CORPORATE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    l2 = l1a
    l4 = l2
    credit_lines = dict(credit_lines or {})
    for key in credit_lines:
        if key not in CREDIT_LINES:
            raise ValueError(f"Schedule J line {key} is not a credit line 5a-5f.")
    l6 = sum((_req(f"Schedule J line {k}", credit_lines.get(k, "0.00")) for k in CREDIT_LINES),
             Decimal("0.00"))
    if l6 < 0:
        raise ValueError("Schedule J credits cannot be negative.")
    if l6 > l4:
        raise ValueError("Schedule J line 6 credits exceed line 4 tax; credit limitation not built.")
    l7 = l4 - l6
    l8 = _req("Schedule J line 8 personal holding company tax", phc_tax)
    other_tax_lines = dict(other_tax_lines or {})
    lihtc_8611 = []
    if form_8611 is not None:
        if type(form_8611) is not list or not form_8611:
            raise ValueError("Form 8611 requires a nonempty list of reviewed building workpapers.")
        seen_buildings = set()
        for workpaper in form_8611:
            result = compute_form8611(workpaper)
            if result["building_id"] in seen_buildings:
                raise ValueError("Each Form 8611 workpaper must identify a different building.")
            seen_buildings.add(result["building_id"])
            lihtc_8611.append(result)
        computed_recapture = sum((form["lines"][14] for form in lihtc_8611), Decimal("0.00"))
        if "9b" in other_tax_lines:
            raise ValueError("Do not duplicate computed Form 8611 recapture in Schedule J line 9b.")
        other_tax_lines["9b"] = f"{computed_recapture:.2f}"
    for key in other_tax_lines:
        if key not in OTHER_TAX_LINES:
            raise ValueError(f"Schedule J line {key} is not an other-tax line 9a-9z.")
    l10 = sum((_req(f"Schedule J line {k}", other_tax_lines.get(k, "0.00")) for k in OTHER_TAX_LINES),
              Decimal("0.00"))
    if _req("Schedule J line 11b", deferred_11b) != 0 or _req("Schedule J line 11c", deferred_11c) != 0:
        raise ValueError("Schedule J lines 11b and 11c (deferred taxes) are not built; refusing.")
    l11a = l7 + l8 + l10
    l12 = l11a
    result = {"1a": l1a, "2": l2, "4": l4, "6": l6, "7": l7, "8": l8,
              **{line: _req(f"Schedule J line {line}", credit_lines.get(line, "0.00"))
                 for line in CREDIT_LINES},
              **{line: _req(f"Schedule J line {line}", other_tax_lines.get(line, "0.00"))
                 for line in OTHER_TAX_LINES},
              "10": l10, "11a": l11a, "12": l12}
    if lihtc_8611:
        result["form_8611"] = lihtc_8611
    if payment_lines is not None:
        required = {"13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b"}
        if type(payment_lines) is not dict or set(payment_lines) != required:
            raise ValueError("Schedule J payment lines require explicit reviewed amounts for lines 13-18, 20a-20z, and 22a-22b.")
        payments = {line: _req(f"Schedule J line {line}", value)
                    for line, value in payment_lines.items()}
        if any(value < 0 for value in payments.values()):
            raise ValueError("Schedule J payments and refundable credits cannot be negative.")
        if payments["16"] != 0:
            raise ValueError("Schedule J line 16 is reserved and must be zero.")
        l19 = sum((payments[str(line)] for line in range(13, 19)), Decimal("0.00"))
        l21 = sum((payments[key] for key in ("20a", "20b", "20c", "20z")), Decimal("0.00"))
        l23 = l19 + l21 + payments["22a"] + payments["22b"]
        result.update({**payments, "19": l19, "21": l21, "23": l23})
    return result
