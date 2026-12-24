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


def apply(page1, sources):
    """Fill page 1 lines from reviewed supporting-form inputs; returns (page1, detail)."""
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
            part_v = _listed_property(listed)
            line21 = part_v["21"]
        s179_listed = None
        if part_v is not None and part_v["29"] != ZERO:
            s179_listed = {"cost": part_v["section179_cost"], "line29": part_v["29"]}
        try:
            fields, line22, _ = corporate_4562.prepare(raw, listed=s179_listed)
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


def _listed_property(listed):
    """Form 4562 Part V Section A (taxora/form4562_listed_property.py): line 28 goes to line 21 (2025
    Form 4562, line 21: "Listed property. Enter amount from line 28") and line 29 to line 7 (Part I). Line 2
    includes "the cost of ... Any listed property from Part V" (i4562 (2025), line 2), read here as the
    business-use cost (column (d) x column (c)) of the 2025 listed property used more than 50% in a
    qualified business use, the only listed property that can take section 179."""
    from taxora import form4562_listed_property as lp
    if type(listed) is not dict or not listed or set(listed) - {"placed_2025", "placed_earlier"}:
        raise refuse("Form 4562", "Part V", "listed_property takes placed_2025 and/or placed_earlier rows.",
                     "Give the Section A rows under placed_2025 (first year) and placed_earlier.")
    out = {"21": ZERO, "29": ZERO, "section179_cost": ZERO}
    if "placed_2025" in listed:
        first = lp.section_a(listed["placed_2025"], tax_year=2025)
        out["placed_2025"] = first
        out["21"] += Decimal(first["line28"])
        out["29"] = Decimal(first["line29"])
        out["section179_cost"] = sum(
            ((Decimal(str(a["cost"])) * Decimal(str(a["business_investment_pct"])) / 100).quantize(Decimal("0.01"))
             for a in listed["placed_2025"] if Decimal(str(a["qualified_business_pct"])) > 50), ZERO)
    if "placed_earlier" in listed:
        later = lp.section_a_later(listed["placed_earlier"], tax_year=2025)
        out["placed_earlier"] = later
        out["21"] += Decimal(later["line28"])
    return out

