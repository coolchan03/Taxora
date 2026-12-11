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
from taxora.state_ms_corporate import (
    FORM_SOURCE_EVIDENCE,
    SOURCE_EVIDENCE,
    MSCorporateError,
    corporate_return_2025,
)


MsSettlementError = MSCorporateError


def settle(*, capital, assessed_property_value=None, line3_credit, line5_taxable_income,
           line7_credit, line10_prior_overpayment, line11_estimates, line12_pte_credit,
           line15_interest, line16_late_interest, line17_late_penalty, line18_late_filing,
           line21_credited_next_year,
           months=12, initial_return=False, capital_exemption="0") -> dict:
    cap = money(capital)
    if cap < 0:
        raise MsSettlementError("Line 1 taxable capital cannot be negative.")
    if assessed_property_value is None:
        raise MsSettlementError("Reviewed Form 83-110 line 14 assessed property value is required.")
    result = corporate_return_2025(
        taxable_income=max(Decimal("0.00"), money(line5_taxable_income)),
        capital=cap, assessed_property_value=money(assessed_property_value),
        franchise_credit=money(line3_credit), income_credit=money(line7_credit),
        prior_overpayment=money(line10_prior_overpayment), estimated_payments=money(line11_estimates),
        pte_credit=money(line12_pte_credit), estimated_tax_penalty=money(line15_interest),
        interest=money(line16_late_interest), late_payment_penalty=money(line17_late_penalty),
        late_filing_penalty=money(line18_late_filing),
        overpayment_to_next_year=money(line21_credited_next_year), months=months,
        initial_return=initial_return, capital_exemption=money(capital_exemption))
    f = lambda value: f"{value:.2f}"
    return {f"line{number}": f(value) for number, value in result["lines"].items()} | {
        "source_evidence": {"instructions": SOURCE_EVIDENCE, "forms": FORM_SOURCE_EVIDENCE},
        "return_complete": False,
    }
