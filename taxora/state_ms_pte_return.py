"""Mississippi 2025 Form 84-105 Pass-Through Entity Tax Return, page 1 lines 1-22 (franchise, composite/electing income tax, payments, balance).

Sources (pinned): Form 84-105-25 (Rev. 10/25) `84105258.pdf` and the 2025 PTE instructions (Form 84-100, Rev. 01/26)
`2025 PTE INSTRUCTIONS 84-100 - Final 01.14.2026.pdf`; SHA-256 values in data/ms-2025-sources-sha256.json.
  S corporation franchise tax: line 2 = $0.75 per $1,000 (or fraction) of taxable capital over $100,000, $25 minimum (shared with Form 83-105);
  line 4 = line 2 - line 3, not below zero. Composite/electing pass-through income tax: line 6 = 0% on the first $5,000, 4% on the next $5,000, 5% above
  $10,000 (same bands as Form 83-105); line 8 = line 6 - line 7, not below zero. Line 9 = line 4 + line 8; line 13 = lines 10 + 11 + 12.
  Line 14 = line 9 - line 13 (zero when payments cover it). Line 19 (when line 9 exceeds line 13) = lines 14 through 18. Line 20 (when line 13 exceeds
  line 9) = line 13 - line 9 - line 15. Line 21 is the part of line 20 carried forward; line 22 = line 20 - line 21.
  Every printed amount is rounded to the nearest dollar (half up) as the form directs.
Partnerships file the information return only unless they are composite or electing: lines 1-4 are blank for them.
Refused (ValueError): negative amounts; the fee-in-lieu election; a fiscal year spanning two calendar years with different rates; late charges
(lines 16-18) alongside an overpayment; line 21 above line 20; an unreviewed input; a partnership with taxable capital.
Entered, not computed: taxable capital (Form 84-110 line 18), Form 84-122 income (line 5), credits (Forms 84-401), the Form 84-161 credit, the
Form 83-305/80-320 underestimate charge (line 15), and late interest and penalties (lines 16-18).
Not built: Forms 84-110, 84-122, 84-401, 84-161, 83-305, Schedules of K-1s, composite agreements.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.state_ms_corporate import corporate_income_tax_2025, franchise_tax_2025
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0")
DOLLAR = Decimal("1")


def _d(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('State MS Pte Return', 'n/a', f"Form 84-105 {label} cannot be negative.", f"Form 84-105 {label} cannot be negative.")
    return m.quantize(DOLLAR, rounding=ROUND_HALF_UP)


def compute_84_105(*, entity, taxable_capital="0", franchise_credit="0", net_taxable_income="0", income_tax_credits="0",
                   prior_overpayment="0", estimated_payments="0", pte_credit="0", underestimate_charge="0",
                   late_interest="0", late_payment_penalty="0", late_filing_penalty="0", overpayment_credited="0",
                   fee_in_lieu=False, fiscal_year_rate_change=False, reviewed=False):
    require_state_package("MS")
    if not reviewed:
        raise refuse('State MS Pte Return', 'n/a', "Form 84-105 input must be reviewed.", "Form 84-105 input must be reviewed.")
    if entity not in ("s_corporation", "partnership"):
        raise refuse('State MS Pte Return', 'n/a', "Form 84-105 entity must be s_corporation or partnership.", "Form 84-105 entity must be s_corporation or partnership.")
    if fee_in_lieu:
        raise refuse('State MS Pte Return', 'n/a', "Form 84-105 fee-in-lieu is not supported.", "Form 84-105 fee-in-lieu is not supported.")
    if fiscal_year_rate_change:
        raise refuse('State MS Pte Return', 'n/a', "Form 84-105 fiscal years spanning two rate years need the instructions' split computation; not supported.", "Form 84-105 fiscal years spanning two rate years need the instructions' split computation; not supported.")
    l1 = _d("line 1", taxable_capital)
    if entity == "partnership" and l1 != 0:
        raise refuse('State MS Pte Return', 'n/a', "Form 84-105 franchise tax applies to S corporations only.", "Form 84-105 franchise tax applies to S corporations only.")
    out = {}
    if entity == "s_corporation":
        l2 = franchise_tax_2025(Decimal(l1)).quantize(DOLLAR, rounding=ROUND_HALF_UP)
        l3 = _d("line 3", franchise_credit)
        l4 = max(ZERO, l2 - l3)
        out.update({"line1": l1, "line2": l2, "line3": l3, "line4": l4})
    else:
        if _d("line 3", franchise_credit) != 0:
            raise refuse('State MS Pte Return', 'n/a', "Form 84-105 franchise credit applies to S corporations only.", "Form 84-105 franchise credit applies to S corporations only.")
        l4 = ZERO
    l5 = _d("line 5", net_taxable_income)
    l6 = corporate_income_tax_2025(Decimal(l5)).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    l7 = _d("line 7", income_tax_credits)
    l8 = max(ZERO, l6 - l7)
    l9 = l4 + l8
    l10, l11, l12 = _d("line 10", prior_overpayment), _d("line 11", estimated_payments), _d("line 12", pte_credit)
    l13 = l10 + l11 + l12
    l14 = max(ZERO, l9 - l13)
    l15, l16, l17, l18 = (_d("line 15", underestimate_charge), _d("line 16", late_interest),
                          _d("line 17", late_payment_penalty), _d("line 18", late_filing_penalty))
    out.update({"line5": l5, "line6": l6, "line7": l7, "line8": l8, "line9": l9, "line10": l10, "line11": l11,
                "line12": l12, "line13": l13, "line14": l14, "line15": l15, "line16": l16, "line17": l17, "line18": l18})
    if l9 > l13:
        out["line19"] = l14 + l15 + l16 + l17 + l18
        out.update({"line20": ZERO, "line21": ZERO, "line22": ZERO})
        if _d("line 21", overpayment_credited) != 0:
            raise refuse('State MS Pte Return', '21', "Form 84-105 line 21 needs an overpayment on line 20.", "Form 84-105 line 21 needs an overpayment on line 20.")
    else:
        l20 = max(ZERO, l13 - l9 - l15)
        if l16 + l17 + l18 != 0:
            raise refuse('State MS Pte Return', '16', "Form 84-105 late charges on lines 16-18 alongside an overpayment are not supported.", "Form 84-105 late charges on lines 16-18 alongside an overpayment are not supported.")
        l21 = _d("line 21", overpayment_credited)
        if l21 > l20:
            raise refuse('State MS Pte Return', '21', "Form 84-105 line 21 cannot exceed line 20.", "Form 84-105 line 21 cannot exceed line 20.")
        out.update({"line19": ZERO, "line20": l20, "line21": l21, "line22": l20 - l21})
    return out
