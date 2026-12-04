"""Form 1120 page 1 income, deductions and tax chain (flat corporate rate).

Printed lines: 1c = 1a - 1b; 3 = 1c - 2; 11 = 3 through 10; 27 = 12 through 26;
28 = 11 - 27; 29c = 29a + 29b; 30 = 28 - 29c; 31 = tax on line 30; 35 owed; 36 overpayment.
Scope: page 1 only, one flat rate. No AMT, credits, Schedule J detail, or state items yet.
RATE: 21% flat under IRC 11(b). Verify the Schedule J instruction text before marking DONE.
Exact Decimal money. Blank input is refused. Negative taxable income yields zero tax.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

CORPORATE_RATE = Decimal("0.21")
CENT = Decimal("0.01")

INCOME_FIELDS = ("dividends", "interest", "other_income")  # lines 4, 5, 10
DEDUCTION_FIELDS = ("salaries", "taxes_licenses", "depreciation", "advertising",
                    "other_deductions")  # lines 13, 17, 20, 22, 26


def _req(name, value):
    if value is None:
        raise ValueError(f"Missing Form 1120 input: {name}.")
    return money(value)


def compute(*, gross_receipts, returns_allowances, cost_of_goods_sold, payments,
            nol_deduction, special_deductions, **amounts) -> dict:
    gross = _req("line 1a gross receipts", gross_receipts)
    returns = _req("line 1b returns and allowances", returns_allowances)
    cogs = _req("line 2 cost of goods sold", cost_of_goods_sold)
    paid = _req("line 33 total payments", payments)
    nol = _req("line 29a net operating loss deduction", nol_deduction)
    special = _req("line 29b special deductions", special_deductions)

    income_items = {k: _req(k, amounts.get(k)) for k in INCOME_FIELDS}
    deduction_items = {k: _req(k, amounts.get(k)) for k in DEDUCTION_FIELDS}

    l1c = gross - returns
    l3 = l1c - cogs
    l11 = l3 + sum(income_items.values(), Decimal("0.00"))
    l27 = sum(deduction_items.values(), Decimal("0.00"))
    l28 = l11 - l27
    l29c = nol + special
    l30 = l28 - l29c
    l31 = (max(l30, Decimal("0.00")) * CORPORATE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    l35 = max(l31 - paid, Decimal("0.00"))
    l36 = max(paid - l31, Decimal("0.00"))
    return {"1c": l1c, "3": l3, "11": l11, "27": l27, "28": l28,
            "29c": l29c, "30": l30, "31": l31, "35": l35, "36": l36}
