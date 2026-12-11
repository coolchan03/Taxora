"""Mississippi business income apportionment, Form 83-125 (2025) (state item 2 draft).

Source: references/state-local/US-MS/2025/83125258.pdf (Form 83-125-25, Rev. 10/25): Part I property
factor (line 1g = Mississippi average value over everywhere average value, rental property x 8), payroll
factor (line 2), sales factor (line 3); Part II methods: retailing or service sales factor only (line 4),
manufacturers selling principally at retail (line 5g = ((property + payroll) / 2 + sales) / 2),
wholesale/financial/pipelines (line 6e = (property + payroll + sales) / 3). Ratios are rounded to four
decimal places (form header). Airlines and other special formulas (line 7) are refused.
Source of the instruction wording: references/state-local/US-MS/2025/2025 CIT INSTRUCTIONS 83-100.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money


class MsApportionmentError(ValueError):
    pass


def _ratio(num, den, name):
    if den <= 0:
        raise MsApportionmentError(f"{name}: everywhere amount must be positive.")
    if num < 0:
        raise MsApportionmentError(f"{name}: Mississippi amount cannot be negative.")
    return (num / den).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _avg_property(begin, end, rental):
    begin, end, rental = money(begin), money(end), money(rental)
    return (begin + end) / Decimal("2") + rental * Decimal("8")


def apportionment(*, method, ms_property_begin, ms_property_end, ms_rental,
                  everywhere_property_begin, everywhere_property_end, everywhere_rental,
                  ms_payroll, everywhere_payroll, ms_sales, everywhere_sales) -> dict:
    """Return the Part I factors and the Part II ratio for a method.

    method: "sales_only" (line 4), "retail_manufacturer" (line 5g), "wholesale_financial" (line 6e).
    Property is (beginning, end, rental) per column; the Form 83-125 line 1d and 1e formulas apply.
    """
    if method not in ("sales_only", "retail_manufacturer", "wholesale_financial"):
        raise MsApportionmentError("Method must be sales_only, retail_manufacturer or wholesale_financial.")
    prop = _ratio(_avg_property(ms_property_begin, ms_property_end, ms_rental),
                  _avg_property(everywhere_property_begin, everywhere_property_end, everywhere_rental),
                  "property (line 1g)")
    pay = _ratio(money(ms_payroll), money(everywhere_payroll), "payroll (line 2)")
    sales = _ratio(money(ms_sales), money(everywhere_sales), "sales (line 3)")
    if method == "sales_only":
        ratio = sales
    elif method == "retail_manufacturer":
        ratio = (((prop + pay) / Decimal("2")) + sales) / Decimal("2")
        ratio = ratio.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    else:
        ratio = ((prop + pay + sales) / Decimal("3")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return {"property_factor": str(prop), "payroll_factor": str(pay), "sales_factor": str(sales),
            "method": method, "ratio": str(ratio)}
