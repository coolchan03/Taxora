"""Form 1120-S (2025) page 1 lines figured from their supporting forms (calculation only).

2025 Instructions for Form 1120-S (i1120s--2025.pdf):
  - line 2: "Enter on line 2 the amount from Form 1125-A, line 8" (`taxora/form1125a.py`);
  - line 7: when total receipts are $500,000 or more, "Enter on Form 1120-S, line 7, the amount
    from Form 1125-E, line 4" (`taxora/form1125e.py`);
  - line 4: Form 4797 line 17, and Schedule K line 9: Form 4797 line 7 (f4797--2025.pdf line 7;
    `taxora/corporate_4797.py`, reviewed direct sales of section 1245 equipment);
  - Schedule K lines 7 and 8a: Schedule D (Form 1120-S) lines 7 and 15 (f1120ssd--2025.pdf), from
    direct sales with basis reported to the IRS and no adjustments, and capital gain distributions;
  - line 14: depreciation from Form 4562 less depreciation reported elsewhere, and "Don't include
    any section 179 expense deduction on this line ... it is passed through to the shareholders
    in box 11 of Schedule K-1"; Schedule K line 11: "show the total section 179 expense deduction
    on Schedule K, line 11" (`taxora/corporate_4562.py`, reviewed GDS equipment; line 14 is Form
    4562 line 22 less its line 12 section 179 deduction).
A page 1 line figured here may not also be entered.
"""
from decimal import Decimal

from taxora import corporate_4562, corporate_4797, corporate_schedule_d, form1125e
from taxora.form1125a import cost_of_goods_sold
from taxora.diagnostics import refuse

ZERO = Decimal("0.00")
KEYS = {"form_1125a", "form_4562", "form_1125e", "form_4797", "schedule_d"}
FIELD = {"form_1125a": "cost_of_goods_sold", "form_4562": "depreciation", "form_1125e": "compensation_officers",
         "form_4797": "gain_form_4797"}


def apply(page1, sources):
    """Fill page 1 lines from reviewed supporting-form inputs; returns (page1, detail)."""
    if type(sources) is not dict or not sources or set(sources) - KEYS:
        raise refuse("Form 1120-S", "supporting forms", f"sources may give: {', '.join(sorted(KEYS))}.",
                     "Give only the supporting-form inputs listed, as a non-empty dict.")
    page = dict(page1)
    for key in sources:
        if FIELD.get(key) in page:
            raise refuse("Form 1120-S", "page 1", f"Page 1 {FIELD[key]} is figured from {key}; don't enter it too.",
                         f"Remove {FIELD[key]} from the page 1 inputs, or remove {key} from the supporting forms.")
    detail = {}
    if "form_1125a" in sources:
        raw = sources["form_1125a"]
        if type(raw) is not dict or set(raw) != {"line1", "line2", "line3", "line4", "line5", "line7"}:
            raise refuse("Form 1120-S", "supporting form 1125-A", "form_1125a needs lines 1-5 and 7.",
                         "Enter Form 1125-A lines 1, 2, 3, 4, 5 and 7 and nothing else.")
        cogs = cost_of_goods_sold(**raw)
        detail["form_1125a"] = cogs
        page["cost_of_goods_sold"] = f"{cogs['8']:.2f}"
    if "form_4562" in sources:
        fields, line22, _ = corporate_4562.prepare(sources["form_4562"])
        section179 = fields.get(20, ZERO)
        detail["form_4562"] = {"12": section179, "22": line22, "page1_14": line22 - section179}
        page["depreciation"] = f"{line22 - section179:.2f}"
    if "form_4797" in sources:
        if "form4797_inputs" in page:
            raise refuse("Form 1120-S", "4", "form_4797 already gives the Form 4797 amounts; don't enter "
                         "form4797_inputs too.", "Remove form4797_inputs from page 1.")
        sales = corporate_4797.compute(sources["form_4797"], pass_through=True)
        detail["form_4797"] = {"7": sales.line7, "17": sales.ordinary}
        page["gain_form_4797"] = f"{sales.ordinary:.2f}"
        # Only lines 7 and 17 carry on: line 5 and line 10 are the signed ways in to each.
        page["form4797_inputs"] = {"part1": [], "line5": f"{sales.line7:.2f}", "line10": f"{sales.ordinary:.2f}"}
    if "schedule_d" in sources:
        gains = corporate_schedule_d.figure(sources["schedule_d"])
        detail["schedule_d"] = {key: gains[key] for key in ("7", "15", "form_8949") if key in gains}
    if "form_1125e" in sources:
        comp = form1125e.compute(sources["form_1125e"])
        detail["form_1125e"] = comp
        page["compensation_officers"] = f"{comp['4']:.2f}"
    return page, detail
