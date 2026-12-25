"""Form 1120 (2025) page 1 lines figured from their supporting forms (calculation only).

i1120--2025.pdf (sha256 49476a6f...0743358) line instructions:
  - line 2 cost of goods sold = Form 1125-A line 8 (`taxora/form1125a.py`);
  - line 8 capital gain net income = Schedule D (Form 1120) line 18 (`taxora/corporate_schedule_d.py`,
    direct sales and capital gain distributions only);
  - line 9 net gain or (loss) = Form 4797 Part II line 17, with the section 1231 gain that Form
    4797 sends to Schedule D line 11 (`taxora/corporate_4797.py`, direct equipment sales);
  - line 19 charitable contributions: 10% of taxable income figured without the contributions,
    the line 29b special deductions, the section 249 deduction, NOL carrybacks and capital loss
    carrybacks, with the excess carried over 5 years (`taxora/corporate_charitable.py`);
  - line 12 compensation of officers = Form 1125-E line 4 (`taxora/form1125e.py`; the form is
    required when total receipts, line 1a plus lines 4-10, are $500,000 or more);
  - line 20 depreciation = Form 4562 line 22 not claimed on Form 1125-A or elsewhere
    (`taxora/corporate_4562.py`, reviewed GDS equipment; leave assets whose depreciation is in
    cost of goods sold out of the Form 4562 inventory given here).
A page 1 line figured here may not also be entered. Line 19 is refused with a line 29a NOL
deduction, because the 80% NOL limit and the 10% charitable limit then depend on each other;
enter line 19 reviewed in that case (KNOWN_ISSUES C-3).
"""
from decimal import Decimal

from taxora import corporate_4562, corporate_4797, corporate_schedule_d, form1125e
from taxora.corporate_charitable import charitable_limit
from taxora.form1125a import cost_of_goods_sold
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
KEYS = {"form_1125a", "form_1125e", "schedule_d", "form_4797", "form_4562", "charitable"}
FIELD = {"form_1125a": "cost_of_goods_sold", "form_1125e": "officer_compensation", "schedule_d": "capital_gain_net_income",
         "form_4797": "gain_4797", "form_4562": "depreciation",
         "charitable": "charitable_contributions"}
INCOME = ("dividends", "interest", "gross_rents", "gross_royalties", "capital_gain_net_income",
          "gain_4797", "other_income")
DEDUCTIONS = ("officer_compensation", "salaries", "repairs", "bad_debts", "rents",
              "taxes_licenses", "interest_expense", "depreciation", "depletion", "advertising",
              "pension_plans", "employee_benefits", "energy_efficient_buildings", "other_deductions")


def _text(value):
    return f"{value:.2f}"


def _money(page, key):
    return money(page.get(key, "0"))


def apply(page1, sources):
    """Fill page 1 lines from reviewed supporting-form inputs; returns (page1, detail)."""
    if type(sources) is not dict or not sources or set(sources) - KEYS:
        raise refuse('Form 1120', 'n/a', f"sources may give: {', '.join(sorted(KEYS))}.", f"sources may give: {', '.join(sorted(KEYS))}.")
    page = dict(page1)
    for key in sources:
        if FIELD[key] in page:
            raise refuse('Form 1120', 'n/a', f"Page 1 {FIELD[key]} is figured from {key}; don't enter it too.", f"Page 1 {FIELD[key]} is figured from {key}; don't enter it too.")
    newer = {"capital_gain_net_income", "gain_4797", "charitable_contributions"}
    older_layout = not any(k in page for k in ("gross_rents", "gross_royalties", "officer_compensation",
                                               "repairs", "bad_debts", "rents", "interest_expense",
                                               "depletion", "pension_plans", "employee_benefits",
                                               "energy_efficient_buildings"))
    if older_layout and newer & {FIELD[key] for key in sources}:
        raise refuse('Form 1120', '8', "schedule_d, form_4797 and charitable fill page 1 lines 8, 9 and 19, which need "
                         "the full 2025 page 1 entry (every line 4-26 field, zeros included).", "schedule_d, form_4797 and charitable fill page 1 lines 8, 9 and 19, which need "
                         "the full 2025 page 1 entry (every line 4-26 field, zeros included).")
    detail = {}
    if "form_1125a" in sources:
        raw = sources["form_1125a"]
        if type(raw) is not dict or set(raw) != {"line1", "line2", "line3", "line4", "line5", "line7"}:
            raise refuse('Form 1120', '1', "form_1125a needs lines 1-5 and 7.", "form_1125a needs lines 1-5 and 7.")
        cogs = cost_of_goods_sold(**raw)
        detail["form_1125a"] = cogs
        page["cost_of_goods_sold"] = _text(cogs["8"])
    transfer = ZERO
    if "form_4797" in sources:
        sales = corporate_4797.compute(sources["form_4797"])
        detail["form_4797"] = {"17": sales.ordinary, "schedule_d_11": sales.capital}
        page["gain_4797"] = _text(sales.ordinary)
        transfer = sales.capital
    if "schedule_d" in sources or transfer:
        if transfer and "schedule_d" not in sources:
            raise refuse('Form 1120', '11', "Form 4797 sends section 1231 gain to Schedule D line 11; give schedule_d "
                             "(null when there are no other capital transactions).", "Form 4797 sends section 1231 gain to Schedule D line 11; give schedule_d "
                             "(null when there are no other capital transactions).")
        capital = corporate_schedule_d.compute(sources["schedule_d"], equipment_gain=transfer)
        detail["schedule_d"] = capital
        page["capital_gain_net_income"] = _text(capital["18"])
    if "form_4562" in sources:
        _, line22, _ = corporate_4562.prepare(sources["form_4562"])
        detail["form_4562"] = {"22": line22}
        page["depreciation"] = _text(line22)
    if "form_1125e" in sources:
        officers = form1125e.compute(sources["form_1125e"])
        receipts = _money(page, "gross_receipts") + sum((_money(page, k) for k in INCOME), ZERO)
        detail["form_1125e"] = dict(officers, total_receipts=receipts,
                                    required=receipts >= form1125e.FILING_THRESHOLD and officers["4"] > 0)
        page["officer_compensation"] = _text(officers["4"])
    if "charitable" in sources:
        raw = sources["charitable"]
        if type(raw) is not dict or set(raw) != {"contributions", "carryforward_in", "section_249_deduction"}:
            raise refuse('Form 1120', 'n/a', "charitable needs contributions, carryforward_in and section_249_deduction.", "charitable needs contributions, carryforward_in and section_249_deduction.")
        figured_nol = page.get("nol_deduction") is None and "post2017_nol_carryover" in page and \
            money(page["post2017_nol_carryover"]) + money(page.get("pre2018_nol_carryover", "0")) != 0
        if figured_nol or money(page.get("nol_deduction") or "0") != 0:
            raise refuse('Form 1120', '29a', "With a line 29a NOL deduction, enter line 19 reviewed: the 80% NOL limit and "
                             "the 10% charitable limit depend on each other.", "With a line 29a NOL deduction, enter line 19 reviewed: the 80% NOL limit and "
                             "the 10% charitable limit depend on each other.")
        section_249 = money(raw["section_249_deduction"])
        if section_249 < 0:
            raise refuse('Form 1120', 'n/a', "The section 249 deduction cannot be negative.", "The section 249 deduction cannot be negative.")
        line1c = _money(page, "gross_receipts") - _money(page, "returns_allowances")
        line11 = line1c - _money(page, "cost_of_goods_sold") + sum((_money(page, k) for k in INCOME), ZERO)
        before = line11 - sum((_money(page, k) for k in DEDUCTIONS), ZERO) + section_249
        limit = charitable_limit(taxable_before_contributions=_text(before), nol_carryover="0",
                                 contributions=raw["contributions"],
                                 carryforward_in=raw["carryforward_in"])
        detail["charitable"] = dict(limit, taxable_income_before=before, line28_before=before - section_249)
        page["charitable_contributions"] = _text(limit["deductible"])
    return page, detail


def check(result, detail):
    """After the chain: line 28 plus line 19 must equal the base the 10% limit used."""
    if "charitable" in detail and result["28"] + result["19"] != detail["charitable"]["line28_before"]:
        raise refuse('Form 1120', '28', "Line 19 limit base doesn't match page 1 line 28 before contributions.", "Line 19 limit base doesn't match page 1 line 28 before contributions.")
