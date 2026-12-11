"""Mississippi corporate franchise and income tax settlement, Form 83-105 (2025) (state item 2 draft).

Source: references/state-local/US-MS/2025/83105258.pdf line captions: 1 taxable capital (from 83-110 line 18),
2 franchise tax (minimum $25), 3 franchise tax credit (83-401 line 1), 4 net franchise tax (2 minus 3), 5 MS net
taxable income (83-122 line 30 or 83-310), 6 income tax, 7 income tax credits, 8 net income tax (6 minus 7),
9 total franchise and income tax (4 plus 8), 10 overpayments from prior year, 11 estimated payments, 12 credit
for tax paid on an electing pass-through entity return, 13 total payments (10 + 11 + 12), 14 net total (9 minus 13),
15 underestimated-payment interest, 16 late payment interest, 17 late payment penalty, 18 late filing penalty,
19 total balance due, 20 total overpayment, 21 overpayment credited to next year, 22 overpayment refunded (20 minus 21).
Line 2 and line 6 come from the reviewed functions in taxora/state_ms_corporate.py (2025 franchise $0.75 per $1,000
over $100,000, $25 minimum; income tax bands 0/4/5%, per the 2025 83-100 instructions). Line 5 (taxable income
adjustments from 83-122 line 30) and credits are explicit inputs. Line 15 interest and 16-18 penalties are explicit.
"""
from decimal import Decimal
from taxora.money import money
from taxora.state_ms_corporate import franchise_tax_2025, corporate_income_tax_2025


class MsSettlementError(ValueError):
    pass


def settle(*, capital, line3_credit="0", line5_taxable_income, line7_credit="0", line10_prior_overpayment="0",
           line11_estimates="0", line12_pte_credit="0", line15_interest="0", line16_late_interest="0",
           line17_late_penalty="0", line18_late_filing="0", line21_credited_next_year="0") -> dict:
    cap = money(capital)
    if cap < 0:
        raise MsSettlementError("Line 1 taxable capital cannot be negative.")
    l2 = franchise_tax_2025(cap)
    l3 = money(line3_credit)
    l4 = max(Decimal("0"), l2 - l3)
    ti = money(line5_taxable_income)
    l6 = corporate_income_tax_2025(max(Decimal("0"), ti))
    l7 = money(line7_credit)
    l8 = l6 - l7
    l9 = l4 + l8
    l10 = money(line10_prior_overpayment)
    l11 = money(line11_estimates)
    l12 = money(line12_pte_credit)
    l13 = l10 + l11 + l12
    l14 = l9 - l13
    l15 = money(line15_interest)
    l16 = money(line16_late_interest)
    l17 = money(line17_late_penalty)
    l18 = money(line18_late_filing)
    for name, v in (("line 15", l15), ("line 16", l16), ("line 17", l17), ("line 18", l18)):
        if v < 0:
            raise MsSettlementError(f"{name} cannot be negative.")
    l19 = (l14 + l15 + l16 + l17 + l18) if l9 > l13 else Decimal("0")
    l20 = (l13 - (l9 + l15)) if l13 > (l9 + l15) else Decimal("0")
    l21 = money(line21_credited_next_year)
    if l21 > l20:
        raise MsSettlementError("Line 21 cannot exceed line 20.")
    l22 = l20 - l21
    f = lambda v: f"{v:.2f}"
    return {"line2": f(l2), "line4": f(l4), "line6": f(l6), "line8": f(l8), "line9": f(l9), "line13": f(l13),
            "line14": f(l14), "line19": f(l19), "line20": f(l20), "line22": f(l22)}
