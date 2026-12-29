"""Kentucky 2025 Form 2210-K (underpayment of estimated tax by individuals), Parts I-III.

Official pinned sources (references/state-local/US-KY/2025/, SHA-256 in data/ky-2025-sources-sha256.json; revenue.ky.gov):
  2210-K-2025.pdf (42A740-S1 (10-25), 4 pages) and the Instructions for Form 2210-K in 740-packet-instructions-2025.pdf
  (pages 33-34) and 740-NP-packet-instructions-2025.pdf.

Rules read: Part I lines 1-8 (tax after withholding and refundable credits; stop when line 5 is $500 or less;
90% of 2025 tax, or 66 2/3% for farmers and fishermen; the smaller of that or 2024 tax; 110% of 2024 tax when 2024
Kentucky AGI was over $150,000, or $75,000 for married filing separately on a combined or separate return).
Part II lines 9-18 in four columns with payment due dates 4/15/25, 6/15/25, 9/15/25 and 1/15/26: line 9 is 25% of
line 8; line 10 is estimated payments and withholding (withholding total x 25% in each column; a credit forward
from a prior-year return goes in column A only); lines 11-18 carry the overpayment and underpayment to the next
column. Lines 19-23: the penalty runs from each due date to line 19's date (6/15/25, 9/15/25, 1/15/26, 4/15/26) or
the actual payment date if earlier; the annual rate is 10% for calendar 2025 and 9% for calendar 2026, so column C
uses both rates (instructions page 34, line 21). Whole dollars, 50 cents and over rounds up.
The annualized income installment method (Part III) is not wired; annualized inputs are refused.
Refused: unreviewed input, negative amounts, a payment date before its due date, an exception that does not hold.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
COLUMNS = ("A", "B", "C", "D")
DUE_DATES = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
NEXT_DATES = (date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15), date(2026, 4, 15))
RATE_2025 = Decimal("0.10")
RATE_2026 = Decimal("0.09")
SOURCES = (
    "https://revenue.ky.gov/Forms/2210-K%20%282025%29.pdf",
    "https://revenue.ky.gov/Forms/740%20Packet%20Instructions.pdf",
    "https://revenue.ky.gov/Forms/740-NP%20Packet%20Instructions%20%282025%29.pdf",
)
VERIFICATION = "Official pinned 2025 Kentucky Form 2210-K and the Form 2210-K instructions in the 740 and 740-NP packets (revenue.ky.gov)."


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _n(label, value):
    m = _w(money(value if value not in (None, "") else "0"))
    if m < 0:
        raise refuse('State KY 2210-K', 'n/a', f"Kentucky Form 2210-K {label} cannot be negative.", f"Kentucky Form 2210-K {label} cannot be negative.")
    return m


def _date(text, label):
    if text in (None, ""):
        return None
    try:
        return date.fromisoformat(str(text).strip())
    except ValueError:
        raise refuse('State KY 2210-K', 'n/a', f"Kentucky Form 2210-K {label} must be a date as YYYY-MM-DD.", f"Kentucky Form 2210-K {label} must be a date as YYYY-MM-DD.") from None


def compute_2210k(*, tax_liability, prior_year_liability, withholding="0", refundable_credits="0",
                  nonresident_withholding="0", estimated_a="0", estimated_b="0", estimated_c="0", estimated_d="0",
                  credit_forward="0", prior_year_ky_agi="0", prior_year_mfs=False, farmer_fishing=False,
                  payment_date_a="", payment_date_b="", payment_date_c="", payment_date_d="",
                  exception_prepaid_prior_year=False, exception_farming_filing=False,
                  exception_decedent_estate=False, exception_decedent_trust=False, annualized=False, reviewed=False):
    """Compute Form 2210-K Parts I and II (regular installment method) and lines 19-23 penalty.

    tax_liability is 2025 Form 740/740-NP line 26 (or Form 741 line 19). prior_year_liability is the 2024 tax
    (Form 740/740-NP page 2 line 26 or Form 741 line 19) for a 12-month year. estimated_a-d are the payments made
    by each payment due date; withholding is the 2025 Kentucky withholding total (25% goes in each column);
    credit_forward is a prior-year credit forward and goes in column A only. payment_date_x is the date the
    underpayment was paid when it is earlier than line 19's printed date. prior_year_ky_agi and prior_year_mfs
    decide the 110% rule. farmer_fishing uses 66 2/3% for line 6.
    """
    require_state_package("KY")
    if not reviewed:
        raise refuse('State KY 2210-K', 'n/a', "Kentucky Form 2210-K input must be reviewed.", "Kentucky Form 2210-K input must be reviewed.")
    if annualized:
        raise refuse('State KY 2210-K', 'Part III', "The annualized income installment method (Part III) is not wired.", "Use the regular installment method (Part II), or complete Part III by hand.")
    one = _n("line 1", tax_liability)
    two = _n("line 2 withholding", withholding) + _n("line 2 refundable credits", refundable_credits)
    three = _n("line 3", nonresident_withholding)
    four = two + three
    line5 = one - four
    out = {"1": one, "2": two, "3": three, "4": four, "5": line5}
    prior = _n("line 7 prior year liability", prior_year_liability)
    prior_agi = _n("prior year Kentucky AGI", prior_year_ky_agi)
    higher_income = prior_agi > (Decimal(75000) if prior_year_mfs else Decimal(150000))
    line7 = _w(prior * Decimal("1.10")) if higher_income else prior
    line6 = _w(one * (Decimal(2) / Decimal(3))) if farmer_fishing else _w(one * Decimal("0.90"))
    line8 = min(line6, line7)
    out["6"], out["7"], out["8"] = line6, line7, line8
    out["higher_income_110_percent"] = higher_income

    estimated = [_n(f"line 10 column {c}", v) for c, v in zip(COLUMNS, (estimated_a, estimated_b, estimated_c, estimated_d))]
    credit = _n("credit forward", credit_forward)
    paid_by_exception = four + sum(estimated) + credit
    if exception_prepaid_prior_year and paid_by_exception < prior:
        raise refuse('State KY 2210-K', '1', "The prior-year prepaid exception needs line 1(b) to equal or exceed line 1(a).", "Enter the actual prepayments, or remove the prior-year exception.")
    if exception_farming_filing and not farmer_fishing:
        raise refuse('State KY 2210-K', '2', "The farming and fishing exception needs two thirds of gross income from farming or fishing.", "Mark farmer or fisherman, or remove that exception.")
    exception = bool(exception_prepaid_prior_year or exception_farming_filing or exception_decedent_estate or exception_decedent_trust)
    penalty_required = (not exception) and line5 > 500
    out["penalty_required"] = penalty_required
    out["exception_claimed"] = exception

    dates = [_date(v, f"payment date column {c}") for c, v in zip(COLUMNS, (payment_date_a, payment_date_b, payment_date_c, payment_date_d))]
    withholding_share = _w(_n("line 10 withholding", withholding) * Decimal("0.25"))
    line9 = _w(line8 * Decimal("0.25"))
    prev_over = ZERO
    prev_under = ZERO
    total_penalty = ZERO
    for i, c in enumerate(COLUMNS):
        line10 = withholding_share + estimated[i] + (credit if c == "A" else ZERO)
        line11 = prev_over
        line12 = line10 + line11
        line13 = prev_under
        line14 = line10 if c == "A" else max(ZERO, line12 - line13)
        line15 = (line13 - line12) if line14 == 0 else ZERO
        line16 = (line9 - line14) if line9 >= line14 else ZERO
        line17 = line15 + line16
        line18 = (line14 - line9) if line14 > line9 else ZERO
        prev_over, prev_under = line18, line17
        for n, v in ((9, line9), (10, line10), (11, line11), (12, line12), (13, line13), (14, line14),
                     (15, line15), (16, line16), (17, line17), (18, line18)):
            out[f"{n}_{c}"] = v
        due = DUE_DATES[i]
        printed_end = NEXT_DATES[i]
        if dates[i] is not None and dates[i] < due:
            raise refuse('State KY 2210-K', '19', f"Payment date in column {c} is before its due date {due.isoformat()}.", "Use the date the underpayment was paid, on or after the due date.")
        end = min(dates[i], printed_end) if dates[i] is not None else printed_end
        days = (end - due).days
        if due < date(2026, 1, 1):
            end_2025 = min(end, date(2025, 12, 31))
            days_2025 = max(0, (end_2025 - due).days)
        else:
            days_2025 = 0
        days_2026 = days - days_2025
        penalty = ZERO
        if penalty_required and line17 > 0:
            factor = (Decimal(days_2025) * RATE_2025 + Decimal(days_2026) * RATE_2026) / Decimal(365)
            penalty = _w(Decimal(line17) * factor)
        out[f"20_{c}"] = days
        out[f"21a_{c}"] = Decimal(days_2025)
        out[f"21b_{c}"] = Decimal(days_2026)
        out[f"22_{c}"] = penalty
        total_penalty += penalty
    out["23"] = total_penalty
    out["verification"], out["sources"] = VERIFICATION, SOURCES
    return out
