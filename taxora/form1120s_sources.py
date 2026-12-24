"""Form 1120-S (2025) page 1 lines figured from their supporting forms (calculation only).

2025 Instructions for Form 1120-S (i1120s--2025.pdf):
  - line 2: "Enter on line 2 the amount from Form 1125-A, line 8" (`taxora/form1125a.py`);
  - line 7: when total receipts are $500,000 or more, "Enter on Form 1120-S, line 7, the amount
    from Form 1125-E, line 4" (`taxora/form1125e.py`);
  - line 14: depreciation from Form 4562 less depreciation reported elsewhere, and "Don't include
    any section 179 expense deduction on this line ... it is passed through to the shareholders
    in box 11 of Schedule K-1"; Schedule K line 11: "show the total section 179 expense deduction
    on Schedule K, line 11" (`taxora/corporate_4562.py`, reviewed GDS equipment; line 14 is Form
    4562 line 22 less its line 12 section 179 deduction).
A page 1 line figured here may not also be entered.
"""
from decimal import Decimal

from taxora import corporate_4562, form1125e
from taxora.form1125a import cost_of_goods_sold
from taxora.diagnostics import refuse

ZERO = Decimal("0.00")
KEYS = {"form_1125a", "form_4562", "form_1125e"}
FIELD = {"form_1125a": "cost_of_goods_sold", "form_4562": "depreciation", "form_1125e": "compensation_officers"}


def apply(page1, sources, tax_year=2025):
    """Fill page 1 lines from reviewed supporting-form inputs; returns (page1, detail).

    tax_year 2024 figures Form 4562 with the 2024 section 179 limits, special allowance and listed
    property limits (`corporate_4562.prepare` and `part_v_for_return` take the year); Forms 1125-A
    (Rev. November 2024) and 1125-E (Rev. October 2016) are the current revisions for both years."""
    if type(sources) is not dict or not sources or set(sources) - KEYS:
        raise refuse("Form 1120-S", "supporting forms", f"sources may give: {', '.join(sorted(KEYS))}.",
                     "Give only the supporting-form inputs listed, as a non-empty dict.")
    page = dict(page1)
    for key in sources:
        if FIELD[key] in page:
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
        raw = sources["form_4562"]
        listed = raw.get("listed_property") if type(raw) is dict else None
        if listed is not None:
            raw = {k: v for k, v in raw.items() if k != "listed_property"}
        line21 = ZERO
        part_v = None
        if listed is not None:
            part_v = _listed_property(listed, tax_year)
            line21 = part_v["21"]
        s179_listed = None
        if part_v is not None and part_v["29"] != ZERO:
            s179_listed = {"cost": part_v["section179_cost"], "line29": part_v["29"]}
        try:
            fields, line22, _ = corporate_4562.prepare(raw, listed=s179_listed, tax_year=tax_year)
        except ValueError as exc:
            raise refuse("Form 4562", "Part I", str(exc), "Correct the Form 4562 input named in the message.") from None
        section179 = fields.get(20, ZERO)
        line22 += line21
        detail["form_4562"] = {"12": section179, "21": line21, "22": line22, "page1_14": line22 - section179,
                               "part_v": part_v}
        page["depreciation"] = f"{line22 - section179:.2f}"
    if "form_1125e" in sources:
        comp = form1125e.compute(sources["form_1125e"])
        detail["form_1125e"] = comp
        page["compensation_officers"] = f"{comp['4']:.2f}"
    return page, detail



def _listed_property(listed, tax_year=2025):
    from taxora.form4562_listed_property import part_v_for_return
    return part_v_for_return(listed, tax_year)
