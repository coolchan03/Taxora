"""Denver occupational privilege tax for 2025: the business's own yearly total, by the city's Business Tax FAQ page (read 2026-12-23).

The city's return is filed online; this is a worksheet for the amounts, not a printed form.
Employee part: 5.75 dollars for each month in which an employee earned 500 dollars or more in Denver, withheld from pay.
Business part: 4 dollars for each of those months, and for each month of each owner, partner or manager working in Denver, whatever they earned.
Aurora ended its tax for 2025. Glendale, Greenwood Village and Sheridan have their own returns, which are not built.
"""
from decimal import Decimal

from taxora._state_sheet import sheet
from taxora.release_scope import require_state_package
from .diagnostics import refuse

EMPLOYEE = Decimal("5.75")
BUSINESS = Decimal("4")


@sheet("CO", "Denver occupational tax worksheet", "1 employee months at 500 or more; 2 owner partner and manager months; 6 already paid", cents=True)
def compute(l):
    """Months are counted per person: two employees for the whole year are 24."""
    require_state_package("CO")
    for n in "12":
        if l[n] != l[n].to_integral_value():
            raise refuse('State CO Denver', 'see message', f"Denver occupational tax worksheet line {n}: enter whole months.", f"Denver occupational tax worksheet line {n}: enter whole months.")
    l["3"] = l["1"] * EMPLOYEE
    l["4"] = (l["1"] + l["2"]) * BUSINESS
    l["5"] = l["3"] + l["4"]
    if l["6"] > l["5"]:
        raise refuse('State CO Denver', '6', "Denver occupational tax worksheet line 6: payments are more than the tax; ask the city for a refund.", "Denver occupational tax worksheet line 6: payments are more than the tax; ask the city for a refund.")
    l["7"] = l["5"] - l["6"]
