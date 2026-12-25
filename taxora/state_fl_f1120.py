"""Florida 2025 Form F-1120 Corporate Income/Franchise Tax Return, Schedule I and II result lines 1-17 (tax computation and balance due).

Sources (pinned): Instructions for Form F-1120 (F-1120N, R. 01/26, for taxable years beginning on or after January 1, 2025) and the current F-1120 form,
SHA-256 in data/fl-2025-sources-sha256.json. The printed form line 11 reads "Tax due: 5.5% of Line 10".
  line 4 = 1 + 2 + 3; line 6 = 4 - 5; line 7 = line 6 for a corporation doing business only in Florida (otherwise Schedule IV line 9, entered);
  line 9 exemption = the lesser of $50,000 or (line 7 + line 8), not below zero; a short year prorates the $50,000 by days / 365;
  line 10 = line 7 + line 8 - line 9, not below zero; line 11 = 5.5% of line 10; line 12 credits may not exceed line 11 and cannot create a refund;
  line 13 = line 11 - line 12; line 14 = 14(a) F-2220 penalty + 14(b) other penalty + 14(c) F-2220 interest + 14(d) other interest
  (or the legacy combined `penalty_and_interest` amount); line 15 = 13 + 14; line 16 = 16(a) estimated payments + 16(b) tentative tax paid
  (or the legacy combined `payments` amount); line 17 = line 15 - line 16 when positive; line 18 credits part of the overpayment to 2026
  (not above the overpayment, irrevocable per Rule 12C-1.034(8)); line 19 = overpayment - line 18 refund.
  Whole-dollar rounding: amounts under 50 cents drop, 50 to 99 cents round up, applied here to every entered amount and to the tax.
Refused (ValueError): controlled groups (the one $50,000 exemption must be split among members listed on Question G-1); credits above tax; negative amounts
where a positive is required; days outside 1-365 (366 for a leap-year period is accepted as 365 per the instruction); an unreviewed input.
Entered, not computed: federal taxable income, state income taxes deducted, Schedule I additions, Schedule II subtractions including the NOL deduction
(its 100%/80% limits depend on the tentative apportioned income and are not built), Schedule IV apportioned income, nonbusiness income, credits (Schedule V),
penalty and interest line 14(a)-(d) amounts (Form F-2220 and other amounts are reviewed entries), estimated payments and extension payment line 16(a)/(b).
Not built: Schedules I-V, Schedule R, apportionment, F-1120X, F-2220, F-7004.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0")
DOLLAR = Decimal("1")
RATE = Decimal("0.055")
EXEMPTION = Decimal("50000")


def _s(label, v):
    return money(v if isinstance(v, str) else str(v)).quantize(DOLLAR, rounding=ROUND_HALF_UP)


def _p(label, v):
    m = _s(label, v)
    if m < 0:
        raise refuse('State FL F1120', 'n/a', f"Florida F-1120 {label} cannot be negative.", f"Florida F-1120 {label} cannot be negative.")
    return m


def compute_f1120(*, federal_taxable_income, state_income_taxes_deducted="0", additions="0", subtractions="0",
                  business_only_in_florida=True, apportioned_income=None, nonbusiness_income_allocated="0",
                  days_in_tax_year=365, credits="0", penalty_and_interest="0", payments="0", controlled_group=False,
                  penalty_f2220="0", penalty_other="0", interest_f2220="0", interest_other="0",
                  estimated_tax_payments="0", tentative_tax_payment="0", credit_to_next_year="0",
                  reviewed=False):
    require_state_package("FL")
    if not reviewed:
        raise refuse('State FL F1120', 'n/a', "Florida F-1120 input must be reviewed.", "Florida F-1120 input must be reviewed.")
    if controlled_group:
        raise refuse('State FL F1120', 'n/a', "Florida F-1120 controlled groups share one $50,000 exemption; the member allocation is not supported.", "Florida F-1120 controlled groups share one $50,000 exemption; the member allocation is not supported.")
    if isinstance(days_in_tax_year, bool) or not isinstance(days_in_tax_year, int) or not 1 <= days_in_tax_year <= 366:
        raise refuse('State FL F1120', 'n/a', "Florida F-1120 days in the tax year must be a whole number from 1 through 366.", "Florida F-1120 days in the tax year must be a whole number from 1 through 366.")
    l1 = _s("line 1", federal_taxable_income)
    l2, l3 = _p("line 2", state_income_taxes_deducted), _p("line 3", additions)
    l4 = l1 + l2 + l3
    l5 = _p("line 5", subtractions)
    l6 = l4 - l5
    if business_only_in_florida:
        if apportioned_income is not None:
            raise refuse('State FL F1120', '6', "Florida F-1120 a Florida-only corporation enters line 6 on line 7; do not give apportioned income.", "Florida F-1120 a Florida-only corporation enters line 6 on line 7; do not give apportioned income.")
        l7 = l6
        l8 = ZERO
        if _s("line 8", nonbusiness_income_allocated) != 0:
            raise refuse('State FL F1120', '8', "Florida F-1120 line 8 is zero for a Florida-only corporation.", "Florida F-1120 line 8 is zero for a Florida-only corporation.")
    else:
        if apportioned_income is None:
            raise refuse('State FL F1120', '7', "Florida F-1120 line 7 needs Schedule IV line 9 for a multistate corporation.", "Florida F-1120 line 7 needs Schedule IV line 9 for a multistate corporation.")
        l7 = _s("line 7", apportioned_income)
        l8 = _s("line 8", nonbusiness_income_allocated)
    ceiling = EXEMPTION if days_in_tax_year >= 365 else (EXEMPTION * days_in_tax_year / Decimal(365)).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    base = l7 + l8
    l9 = max(ZERO, min(ceiling, base))
    l10 = max(ZERO, base - l9)
    l11 = (l10 * RATE).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    l12 = _p("line 12", credits)
    if l12 > l11:
        raise refuse('State FL F1120', '12', "Florida F-1120 credits against the tax (line 12) cannot exceed line 11.", "Florida F-1120 credits against the tax (line 12) cannot exceed line 11.")
    l13 = l11 - l12
    p14 = (_p("line 14(a)", penalty_f2220), _p("line 14(b)", penalty_other),
           _p("line 14(c)", interest_f2220), _p("line 14(d)", interest_other))
    legacy14 = _p("line 14", penalty_and_interest)
    if legacy14 and any(p14):
        raise refuse('State FL F1120', '14(a)', "Florida F-1120 give either penalty_and_interest or the line 14(a)-(d) parts, not both.", "Florida F-1120 give either penalty_and_interest or the line 14(a)-(d) parts, not both.")
    l14 = legacy14 if legacy14 else sum(p14, ZERO)
    l15 = l13 + l14
    p16 = (_p("line 16(a)", estimated_tax_payments), _p("line 16(b)", tentative_tax_payment))
    legacy16 = _p("line 16", payments)
    if legacy16 and any(p16):
        raise refuse('State FL F1120', '16(a)', "Florida F-1120 give either payments or the line 16(a)/(b) parts, not both.", "Florida F-1120 give either payments or the line 16(a)/(b) parts, not both.")
    l16 = legacy16 if legacy16 else sum(p16, ZERO)
    overpayment = max(ZERO, l16 - l15)
    l18 = _p("line 18", credit_to_next_year)
    if l18 > overpayment:
        raise refuse('State FL F1120', '18', "Florida F-1120 line 18 credit cannot exceed the overpayment (line 16 less line 15).", "Florida F-1120 line 18 credit cannot exceed the overpayment (line 16 less line 15).")
    l19 = overpayment - l18
    return {"line1": l1, "line2": l2, "line3": l3, "line4": l4, "line5": l5, "line6": l6, "line7": l7, "line8": l8, "line9": l9, "line10": l10, "line11": l11, "line12": l12,
            "line13": l13, "line14a": p14[0], "line14b": p14[1], "line14c": p14[2], "line14d": p14[3], "line14": l14,
            "line15": l15, "line16a": p16[0], "line16b": p16[1], "line16": l16,
            "line17": max(ZERO, l15 - l16), "overpayment": overpayment, "line18": l18, "line19": l19}
