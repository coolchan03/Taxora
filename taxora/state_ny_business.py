"""New York City 2025 business taxes: UBT (NYC-202S, NYC-202, NYC-204) and BCT (NYC-2, NYC-2S).

Official pinned sources (references/state-local/US-NY/2025/, SHA-256 in
data/ny-2025-sources-sha256.json; nyc.gov Department of Finance):
  nyc-202s_2025.pdf, nyc-202s-instr_2025.pdf  - Unincorporated Business Tax Return for Individuals (short form)
  nyc-202_2025.pdf, nyc-202-instr_2025.pdf    - Unincorporated Business Tax Return for Individuals and Single-Member LLCs
  nyc-204_2025.pdf, nyc-204-instr_2025.pdf    - Unincorporated Business Tax Return for Partnerships, including LLCs
  nyc-2_2025.pdf, nyc-2-instr_2025.pdf        - Business Corporation Tax Return (C corporations only, full return)
  nyc-2s_2025.pdf, nyc-2s_instr_2025.pdf      - Business Corporation Tax Return, Short Form (C corporations only)

Rules read from the pinned 2025 instructions:
  202S/202: Schedule B income lines; line 2 allowance for taxpayer's services = 20% of the
    balance or $10,000, whichever is lower (0 for a loss); $5,000 exemption, prorated at
    $416.67 per whole month or $13.70 per day for a short period (9 months = $3,750.03;
    263 days = $3,603.10); tax = 4% of taxable income; business tax credit = all of the tax
    when the tax is $3,400 or less, none when the tax is $5,400 or more, and
    tax x ($5,400 - tax) / $2,000 between them (the printed example: tax $3,900 gives a
    $2,925 credit and $975 UBT).
  204: Schedule A lines 1-21 from the reviewed Schedule B totals (business income line 31,
    investment income line 30); allowance for active partners' services = 20% of line 12 or
    $10,000 per active partner, whichever is lower; the same $5,000 specific exemption and
    the same business tax credit as above; UBT paid credit and lines 22a-22g other credits
    are entered from their claim forms. Lines 22-34.
  2S: Schedule B lines 1-13 (federal taxable income and City modifications); Schedule E
    rate: small corporation 6.50% under $1M, 6.50% + 2.35% x (income - $1M)/$500,000 from
    $1M to $1.5M, 8.85% at $1.5M or more; qualified New York manufacturing corporation
    4.425% under $10M, 4.425% + 4.425% x (income - $10M)/$10M from $10M to $20M, 8.85% at
    $20M or more; the rate percentage is rounded to three decimals. Schedule C capital
    base: net business capital (averages of beginning and end values) x 0.15%, plus
    cooperative housing capital x 0.04%, less the $10,000 exclusion, capped at $10,000,000;
    short period net business capital is prorated by months/12. Schedule A line 3 fixed
    dollar minimum from the printed table, annualized and reduced for a short period.
    Schedule A lines 1-15.
  2: Schedule B lines 1-38 (federal taxable income and City modifications, investment and
    other exempt income entered from Form NYC-2.1, prior NOL conversion and NOL
    deductions entered from Forms NYC-2.3 and NYC-2.4, allocation percentage from
    Schedule F rounded to four decimals of a percentage point); Schedule H lines 1-13
    (small corporation 6.50%/8.85% thresholds on unallocated and allocated business
    income, qualified New York manufacturing 4.425%/8.85% thresholds, financial
    corporation 9.00%, rates rounded to three decimals); Schedule C Part 1 lines 1-11
    from beginning and end values, Part 2 totals entered, and Part 3 capital base tax:
    general business capital x allocation x 0.15%, insurance and utility capital x
    0.075%, cooperative housing capital x 0.04%, less $10,000, with the $10,000,000
    maximum applied on Schedule A line 2. Short periods prorate Part 3 lines 1a, 2a and
    3a by months/12 and use the printed annualized fixed dollar minimum table (50% for
    not more than 6 months, 25% for more than 6 and not more than 9). Schedule A lines
    1-21, 23 and 24: largest of the three bases, UBT paid credit, REAP/real estate/
    LMREAP/biotechnology/beer/child care/RACE credits, prepayments from the page 2
    Composition of Prepayments schedule (lines A-F totaled; line H for amended returns),
    refund or credit split, and total remittance (line 14 plus charges over line 15).

Bounds (refused, never guessed): NYC-2S refuses a loss on Schedule B line 11 (the 2025
instructions require Form NYC-2); on NYC-202 and NYC-204 a loss year is reported with
taxable income clamped to zero and the loss before the exemption/allowance returned as
``nol_loss`` (a current-year UBT NOL; the NOL deduction forms are not built); on NYC-2 the
unused Schedule B loss is returned as ``nol_loss``; credits above the tax before credits are refused; Schedule B
modifications outside the listed lines are refused; provided NOL deductions (line 11 on
202/204) are entered from the NYC NOLD forms, not computed; interest, additional charges
and underpayment penalties are entered, not computed. NYC-2 does not compute the Schedule C
Part 2 liability attribution, Schedule D investment capital, Forms NYC-2.1 to NYC-2.5, the
combined return NYC-2A, estimated-tax penalty NYC-222 or amended-return attachments: the
reviewed Schedule C Part 2 totals, allocations and credit amounts are entered, and the
function refuses what the form does not support (cooperative housing corporations with
Part 2 totals, REIT/RIC capital, amended returns that also enter lines A-F, allocation
below 100% without NYC receipts). The NYC General Corporation Tax forms (NYC-1, 3L, 4S)
are not built here. Financial corporations are refused on NYC-2S and use the 9.00% rate
on NYC-2. The 202S eligibility conditions from the instructions (no
allocation, no investment capital, no depreciation modification, no NOL deduction, no
underpayment penalty, timely filing, only the business tax credit) are the caller's
responsibility; unsupported inputs are refused.

Amounts are exact decimal cents rounded half up; the NYC instructions state no dollar
rounding rule (only the allocation percentage is rounded to the nearest 0.01%).
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

from taxora.diagnostics import refuse
from taxora.money import CENT, arithmetic_context, money
from taxora.release_scope import require_state_package

ZERO = Decimal("0.00")
FULL_EXEMPTION = Decimal("5000.00")
EXEMPTION_MONTH = Decimal("416.67")
EXEMPTION_DAY = Decimal("13.70")

_CREDIT_PARTS = (
    ("credit_reap", "20a", "REAP credit (Form NYC-114.5)"),
    ("credit_real_estate", "20b", "Real estate tax escalation, employment opportunity relocation costs and IBZ credits (Form NYC-114.6)"),
    ("credit_lmreap", "20c", "LMREAP credit (Form NYC-114.8)"),
    ("credit_biotech", "20d", "Biotechnology credit (Form NYC-114.10)"),
    ("credit_beer", "20e", "Beer production credit (Form NYC-114.12)"),
    ("credit_child_care", "20f", "Child care credit"),
    ("credit_race", "20g", "RACE credit (Form NYC-114.13)"),
)
_CREDIT_PARTS_204 = (
    ("credit_reap", "22a", "REAP credit (Form NYC-114.5)"),
    ("credit_real_estate", "22b", "Real estate tax escalation, employment opportunity relocation costs and IBZ credits (Form NYC-114.6)"),
    ("credit_lmreap", "22c", "LMREAP credit (Form NYC-114.8)"),
    ("credit_biotech", "22d", "Biotechnology credit (Form NYC-114.10)"),
    ("credit_beer", "22e", "Beer production credit (Form NYC-114.12)"),
    ("credit_child_care", "22f", "Child care credit"),
    ("credit_race", "22g", "RACE credit (Form NYC-114.13)"),
)
_CREDIT_PARTS_2 = (
    ("credit_reap", "7", "REAP credit (Form NYC-9.5)"),
    ("credit_real_estate", "8", "Real estate tax escalation, employment opportunity relocation and IBZ credits (Form NYC-9.6)"),
    ("credit_lmreap", "9", "LMREAP credit (Form NYC-9.8)"),
    ("credit_biotech", "10", "Biotechnology credit (Form NYC-9.10)"),
    ("credit_beer", "11a", "Beer production credit (Form NYC-9.12)"),
    ("credit_child_care", "11b", "Child care credit (approval letter)"),
    ("credit_race", "11c", "RACE credit (Form NYC-9.13)"),
)
ENTRY_CAPTIONS = {
    "credit_reap": "REAP credit",
    "credit_real_estate": "Real estate tax escalation, relocation and IBZ credits",
    "credit_lmreap": "LMREAP credit",
    "credit_biotech": "Biotechnology credit",
    "credit_beer": "Beer production credit",
    "credit_child_care": "Child care credit",
    "credit_race": "RACE credit",
    "net_profit": "Schedule B line 1: federal Schedule C or F net profit (loss)",
    "other_business_income": "Schedule B line 2: other business income (loss)",
    "taxes_paid_addback": "Schedule B line 3: income and UBT paid this year, deducted on the federal return",
    "charitable_contributions": "Schedule B line 5: charitable contributions (not over 5% of line 4)",
    "business_income": "Schedule B line 27 / line 31: business income",
    "investment_income": "Schedule B line 26 / line 30: investment income",
    "nyc_real_property_income": "NYC real property income or loss (lines 3 and 6 / 3a)",
    "other_partnership_allocated": "Allocated business income or loss from other partnerships (line 3b)",
    "other_partnership_investment": "Allocated investment income or loss from other partnerships (line 7b)",
    "business_allocation_percent": "Business allocation percentage (0 to 100; enter 100 if none is allocated)",
    "investment_allocation_percent": "Investment allocation percentage (0 to 100)",
    "nol_deduction": "NYC net operating loss deduction from the NYC NOLD form (line 11)",
    "active_partners": "Number of active partners (line 13 box)",
    "ubt_paid_credit": "UBT paid credit (line 20, Form NYC-114.7)",
    "estimated_payments": "Payments of estimated tax, carryover and payment with extension",
    "short_period_months": "Short period: whole months in the tax year (leave blank for a full year)",
    "short_period_days": "Short period: days in the tax year (use only if not whole months)",
    "refund_requested": "Overpayment to refund (blank: refund the whole overpayment)",
    "credited_to_next_year": "Overpayment credited to the 2026 estimated tax",
    "federal_taxable_income": "Schedule B line 1: federal taxable income before NOL and special deductions",
    "tax_exempt_interest": "Schedule B line 2: interest on federal, state and municipal obligations",
    "federal_income_taxes": "Schedule B line 3: federal income taxes deducted on the federal return",
    "state_business_taxes": "Schedule B line 4: NYS franchise, MTA and other business taxes deducted",
    "nyc_taxes": "Schedule B line 5: NYC corporate taxes deducted on the federal return",
    "depreciation_addback": "Schedule B line 6: ACRS depreciation and adjustments",
    "tax_refunds": "Schedule B line 8: NYC and NYS tax refunds included in line 7",
    "depreciation_subtraction": "Schedule B line 9: pre-ACRS or pre-9/11/01 depreciation adjustment",
    "qualified_manufacturing": "Qualified New York manufacturing corporation (Schedule E line 4-6 rates)",
    "financial_corporation": "Financial corporation (9.00% rate on NYC-2; refused on NYC-2S)",
    "b2_alien_dividends": "Schedule B line 2: dividends and interest of alien corporations not on line 1",
    "b3_treaty_income": "Schedule B line 3: treaty-exempt income of alien corporations",
    "b4_dividends": "Schedule B line 4: dividends of non-alien corporations not on line 1",
    "b5_interest_obligations": "Schedule B line 5: interest on federal, state and municipal obligations not on line 1",
    "b6_federal_income_taxes": "Schedule B line 6: US income taxes deducted on the federal return",
    "b7_nys_franchise_taxes": "Schedule B line 7: NYS franchise, MTA and other business taxes deducted",
    "b8_nyc_taxes": "Schedule B line 8: NYC corporate taxes deducted on the federal return",
    "b9_relocation_ibz": "Schedule B line 9: employment opportunity relocation and IBZ credit adjustments",
    "b10_real_estate_escalation": "Schedule B line 10: real estate tax escalation credit adjustments",
    "b11_acrs_depreciation": "Schedule B line 11: ACRS depreciation and adjustments (Forms NYC-399/399Z)",
    "b12_intangibles_payment": "Schedule B line 12: payment for use of intangibles",
    "b14_other_additions": "Schedule B line 14: other additions (attach rider)",
    "b16_pre_1966_gain": "Schedule B line 16: gain on certain property acquired before 1/1/66",
    "b17_tax_refunds": "Schedule B line 17: NYC and NYS tax refunds included in line 15",
    "b18_280c_wages": "Schedule B line 18: wages subject to IRC 280C deduction disallowance",
    "b19_pre_acrs_depreciation": "Schedule B line 19: pre-ACRS or pre-9/11/01 depreciation adjustment",
    "b20_other_subtractions": "Schedule B line 20: other subtractions (attach rider)",
    "b23_qualified_banks": "Schedule B line 23: qualified bank and lender subtraction (Form NYC-2.2)",
    "b25_investment_income": "Schedule B line 25: investment and other exempt income (Form NYC-2.1)",
    "b27_excess_interest": "Schedule B line 27: excess interest deductions attributable to investment income (Form NYC-2.1)",
    "b29_investment_addback": "Schedule B line 29: addback of income previously reported as investment income",
    "b33_pnolc_subtraction": "Schedule B line 33: prior net operating loss conversion subtraction (Form NYC-2.3)",
    "b35_nol_deduction": "Schedule B line 35: net operating loss deduction (Form NYC-2.4)",
    "line_32b": "Schedule B line 32b: corrected allocated business income (if line 32a is not correct)",
    "unallocated_income_override": "Schedule H line Cb: corrected unallocated business income (if line Ca is not correct)",
    "total_assets_begin": "Schedule C line 1 column A: total assets at the beginning of the year",
    "total_assets_end": "Schedule C line 1 column B: total assets at the end of the year",
    "real_property_securities_begin": "Schedule C line 2 column A: real property and marketable securities included in line 1",
    "real_property_securities_end": "Schedule C line 2 column B: real property and marketable securities included in line 1",
    "real_property_fmv_begin": "Schedule C line 4 column A: real property and marketable securities at fair market value",
    "real_property_fmv_end": "Schedule C line 4 column B: real property and marketable securities at fair market value",
    "total_liabilities_begin": "Schedule C line 6 column A: total liabilities",
    "total_liabilities_end": "Schedule C line 6 column B: total liabilities",
    "investment_capital": "Schedule C line 8: investment capital (Schedule D line 4; zero or less enters zero)",
    "investment_capital_addback": "Schedule C line 10: addback of capital previously reported as investment capital (Schedule D line 5)",
    "general_business_capital": "Schedule C Part 2 line 22: net general business capital",
    "insurance_utility_capital": "Schedule C Part 2 line 20: allocated insurance and utility capital",
    "cooperative_housing": "Cooperative housing corporation (Part 3 line 3a from Part 1 line 11; do not complete Part 2)",
    "reit_or_ric": "REIT or RIC (Part 3 line 4 and Schedule A line 2 are zero)",
    "ubt_paid_credit": "Schedule A line 5: UBT paid credit (Form NYC-9.7C)",
    "first_installment": "Prepayments line A: mandatory first installment paid for tax year 2025",
    "nyc400_payment": "Prepayments line B: payment with declaration Form NYC-400",
    "estimated_notice_1": "Prepayments line C: payment with Notice of Estimated Tax Due",
    "estimated_notice_2": "Prepayments line D: payment with Notice of Estimated Tax Due",
    "extension_payment": "Prepayments line E: payment with extension Form NYC-EXT",
    "prior_year_overpayment": "Prepayments line F: overpayment from the preceding year credited to this year",
    "amended_return": "Amended return (use Composition of Prepayments line H)",
    "amended_payments": "Prepayments line H: total payments and credits at filing of this amended return",
    "nyc_receipts": "Schedule A line 3: New York City receipts from Schedule F (at 100% allocation only, gross receipts is used when blank and must then be the Schedule F NYC receipts figure; Schedule A line 23 still takes gross_receipts)",
}


def _q(value):
    """Exact decimal rounded half up to cents."""
    with localcontext(arithmetic_context()):
        return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _input(value, line, label, *, nonneg=False):
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise refuse("NYC business taxes", line, f"{label} must be a finite amount.", f"Enter an amount for {label}.")
        out = _q(value)
    elif isinstance(value, (str, int)) and not isinstance(value, bool):
        try:
            out = money(value)
        except ValueError:
            raise refuse("NYC business taxes", line, f"{label} must be a dollar amount with at most two cents digits.",
                         f"Enter {label} as an amount such as 1250.00.") from None
    else:
        raise refuse("NYC business taxes", line, f"{label} must be a dollar amount.", f"Enter {label} as an amount.")
    if nonneg and out < 0:
        raise refuse("NYC business taxes", line, f"{label} cannot be negative.", f"Enter {label} as zero or more.")
    return out


def _whole(value, line, label, *, low, high):
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if type(value) is not int or not low <= value <= high:
        raise refuse("NYC business taxes", line, f"{label} must be a whole number from {low} to {high}.",
                     f"Enter a whole number from {low} to {high} for {label}.")
    return value


def _percent(value, line, label):
    pct = _input(value, line, label, nonneg=True)
    if pct > 100:
        raise refuse("NYC business taxes", line, f"{label} cannot be more than 100%.", f"Enter {label} from 0 to 100.")
    return pct / Decimal(100)


def _allocation(value, line, label):
    """Schedule F Part 3 percentage rounded to four decimals of a percentage point, as a fraction."""
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise refuse("NYC-2", line, f"{label} must be a finite percentage.", f"Enter {label} from 0 to 100.")
        pct = value
    elif isinstance(value, (str, int)) and not isinstance(value, bool):
        try:
            pct = Decimal(str(value).strip())
        except InvalidOperation:
            raise refuse("NYC-2", line, f"{label} must be a percentage from 0 to 100.",
                         f"Enter {label} as a percentage such as 100 or 12.3456.") from None
        if not pct.is_finite():
            raise refuse("NYC-2", line, f"{label} must be a finite percentage.", f"Enter {label} from 0 to 100.")
    else:
        raise refuse("NYC-2", line, f"{label} must be a percentage from 0 to 100.",
                     f"Enter {label} as a percentage such as 100 or 12.3456.")
    if pct < 0:
        raise refuse("NYC-2", line, f"{label} cannot be negative.", f"Enter {label} from 0 to 100.")
    if pct > 100:
        raise refuse("NYC-2", line, f"{label} cannot be more than 100%.", f"Enter {label} from 0 to 100.")
    return pct.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP) / Decimal(100)


def _exemption(form, months, days):
    """$5,000 exemption with the printed short-period proration ($416.67/month or $13.70/day)."""
    if months is not None and days is not None:
        raise refuse(form, "Exemption", "Give short-period months or days, not both.",
                     "Enter only the whole months, or only the days, of the short period.")
    if months is not None:
        m = _whole(months, "Exemption", "short-period months", low=1, high=12)
        return FULL_EXEMPTION if m == 12 else _q(EXEMPTION_MONTH * m)
    if days is not None:
        d = _whole(days, "Exemption", "short-period days", low=1, high=365)
        return FULL_EXEMPTION if d == 365 else _q(EXEMPTION_DAY * d)
    return FULL_EXEMPTION


def _business_tax_credit(tax):
    """Printed formula: full credit at $3,400 or less, zero at $5,400 or more, tax x (5,400 - tax)/2,000 between."""
    if tax <= Decimal("3400.00"):
        return tax
    if tax >= Decimal("5400.00"):
        return ZERO
    return _q(tax * (Decimal("5400.00") - tax) / Decimal("2000"))


def _credits(form, parts, values, before_tax):
    """Sum entered credits; refuse credits above the tax before credits (no refundable treatment here)."""
    out, total = {}, ZERO
    for name, line, title in parts:
        out[line] = _input(values.get(name, "0"), line, title, nonneg=True)
        total += out[line]
    if total > before_tax:
        raise refuse(form, "Credits", "Credits exceed the tax before credits; refundable treatment is not supported here.",
                     "Enter the credits allowed against the tax, or use the claim form for any refundable part.")
    return out, total


def _split(form, overpayment, refund, credited):
    """Split the net overpayment between the refund (a) and the credit to 2026 (b)."""
    if overpayment <= 0:
        if _input(refund or "0", "Overpayment", "refund requested", nonneg=True) or _input(credited or "0", "Overpayment", "credited to next year", nonneg=True):
            raise refuse(form, "Overpayment", "There is no overpayment to refund or credit.",
                         "Leave the refund and credit amounts blank or zero.")
        return ZERO, ZERO
    if refund is None and credited is None:
        return overpayment, ZERO
    r = _input(refund or "0", "Overpayment", "refund requested", nonneg=True)
    c = _input(credited or "0", "Overpayment", "credited to next year", nonneg=True)
    if r + c != overpayment:
        raise refuse(form, "Overpayment", "The refund and 2026 credit must add up to the overpayment.",
                     f"Split {overpayment} between the refund and the credit to next year.")
    return r, c


def _remittance(balance_due, overpayment, charges):
    """Total remittance: balance due plus any charges not covered by the overpayment."""
    return balance_due + max(ZERO, charges - overpayment)


def compute_nyc_202s(*, net_profit, gross_receipts, other_business_income="0", taxes_paid_addback="0",
                     charitable_contributions="0", short_period_months=None, short_period_days=None,
                     estimated_payments="0", interest="0", refund_requested=None, credited_to_next_year=None,
                     reviewed=False):
    """NYC-202S Unincorporated Business Tax Return for Individuals (short form), tax year 2025."""
    require_state_package("NY")
    if not reviewed:
        raise refuse("NYC-202S", "n/a", "NYC-202S input must be reviewed.", "Review the entries and set reviewed.")
    b1 = _input(net_profit, "b1", "Schedule B line 1 net profit (loss)")
    b2 = _input(other_business_income, "b2", "Schedule B line 2 other business income (loss)")
    b3 = _input(taxes_paid_addback, "b3", "Schedule B line 3 taxes paid addback", nonneg=True)
    b4 = b1 + b2 + b3
    b5 = _input(charitable_contributions, "b5", "Schedule B line 5 charitable contributions", nonneg=True)
    limit = _q(max(ZERO, b4) * Decimal("0.05"))
    if b5 > limit:
        raise refuse("NYC-202S", "b5", f"Charitable contributions exceed 5% of Schedule B line 4 ({limit}).",
                     "Limit the contribution deduction to 5% of line 4.")
    b6 = b4 - b5
    l1 = b6
    l2 = ZERO if l1 <= 0 else min(_q(l1 * Decimal("0.20")), Decimal("10000.00"))
    l3 = l1 - l2
    l4 = _exemption("NYC-202S", short_period_months, short_period_days)
    raw5 = l3 - l4
    l5 = max(ZERO, raw5)
    l6 = _q(l5 * Decimal("0.04"))
    l7 = _business_tax_credit(l6)
    l8 = l6 - l7
    l9 = _input(estimated_payments, "9", "line 9 estimated payments", nonneg=True)
    l10 = max(ZERO, l8 - l9)
    l11 = max(ZERO, l9 - l8)
    l12 = _input(interest, "12", "line 12 interest", nonneg=True)
    l13a, l13b = _split("NYC-202S", l11, refund_requested, credited_to_next_year)
    l14 = l10 + l12                    # form line 14: line 10 plus line 12
    l15 = _input(gross_receipts, "15", "line 15 gross receipts", nonneg=True)
    out = {"b1": b1, "b2": b2, "b3": b3, "b4": b4, "b5": b5, "b6": b6,
           "1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l8, "9": l9,
           "10": l10, "11": l11, "12": l12, "13a": l13a, "13b": l13b, "14": l14, "15": l15}
    if l3 < 0:
        out["nol_loss"] = -l3
    return out


def compute_nyc_202(*, business_income, gross_receipts, investment_income="0", nyc_real_property_income="0",
                     business_allocation_percent="100", investment_allocation_percent="0", nol_deduction="0",
                     short_period_months=None, short_period_days=None, credit_reap="0", credit_real_estate="0",
                     credit_lmreap="0", credit_biotech="0", credit_beer="0", credit_child_care="0",
                     credit_race="0", estimated_payments="0", interest="0", additional_charges="0",
                     underpayment_penalty="0", refund_requested=None, credited_to_next_year=None,
                     nyc_rent="0", reviewed=False):
    """NYC-202 Unincorporated Business Tax Return for Individuals and Single-Member LLCs, tax year 2025.

    Schedule B (federal Schedule C/F lines and NYC modifications) is represented by its reviewed totals:
    ``business_income`` (line 27) and ``investment_income`` (line 26). Schedule C receipts factor is
    entered as the reviewed allocation percentage.
    """
    require_state_package("NY")
    if not reviewed:
        raise refuse("NYC-202", "n/a", "NYC-202 input must be reviewed.", "Review the entries and set reviewed.")
    l1 = _input(business_income, "1", "line 1 business income")
    l2 = ZERO
    l3 = _input(nyc_real_property_income, "3", "line 3 NYC real property income (loss)")
    b_alloc = _percent(business_allocation_percent, "5", "business allocation percentage")
    l4 = l1 - l3
    l5 = _q(l4 * b_alloc)
    l6 = l3
    l7 = _input(investment_income, "7", "line 7 investment income")
    l8 = ZERO
    i_alloc = _percent(investment_allocation_percent, "9", "investment allocation percentage")
    l9 = _q(l7 * i_alloc)
    l10 = l5 + l6 + l9
    l11 = _input(nol_deduction, "11", "line 11 NYC NOL deduction", nonneg=True)
    l12 = l10 - l11
    l13 = ZERO if l12 <= 0 else min(_q(l12 * Decimal("0.20")), Decimal("10000.00"))
    l14 = l12 - l13
    l15 = _exemption("NYC-202", short_period_months, short_period_days)
    raw16 = l14 - l15
    l16 = max(ZERO, raw16)
    l17 = _q(l16 * Decimal("0.04"))
    l18 = _business_tax_credit(l17)
    l19 = l17 - l18
    credits = {"credit_reap": credit_reap, "credit_real_estate": credit_real_estate, "credit_lmreap": credit_lmreap,
               "credit_biotech": credit_biotech, "credit_beer": credit_beer, "credit_child_care": credit_child_care,
               "credit_race": credit_race}
    parts, total = _credits("NYC-202", _CREDIT_PARTS, credits, l19)
    l21 = l19 - total
    l22 = _input(estimated_payments, "22", "line 22 estimated payments", nonneg=True)
    l23 = max(ZERO, l21 - l22)
    l24 = max(ZERO, l22 - l21)
    l25a = _input(interest, "25a", "line 25a interest", nonneg=True)
    l25b = _input(additional_charges, "25b", "line 25b additional charges", nonneg=True)
    l25c = _input(underpayment_penalty, "25c", "line 25c underpayment penalty", nonneg=True)
    l26 = l25a + l25b + l25c
    l27 = max(ZERO, l24 - l26)
    l28a, l28b = _split("NYC-202", l27, refund_requested, credited_to_next_year)
    l29 = _remittance(l23, l24, l26)
    l30 = _input(nyc_rent, "30", "line 30 NYC rent", nonneg=True)
    l31 = _input(gross_receipts, "31", "line 31 gross receipts", nonneg=True)
    out = {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l8, "9": l9, "10": l10,
           "11": l11, "12": l12, "13": l13, "14": l14, "15": l15, "16": l16, "17": l17, "18": l18, "19": l19,
           "20a": parts["20a"], "20b": parts["20b"], "20c": parts["20c"], "20d": parts["20d"], "20e": parts["20e"],
           "20f": parts["20f"], "20g": parts["20g"], "21": l21, "22": l22, "23": l23, "24": l24,
           "25a": l25a, "25b": l25b, "25c": l25c, "26": l26, "27": l27, "28a": l28a, "28b": l28b, "29": l29,
           "30": l30, "31": l31}
    if l10 < 0:
        out["nol_loss"] = -l10  # current-year loss before any prior-year NOL deduction or allowance
    return out


def compute_nyc_204(*, business_income, other_partnership_allocated="0", nyc_real_property_income="0",
                    business_allocation_percent="100", investment_income="0", other_partnership_investment="0",
                    investment_allocation_percent="0", nol_deduction="0", active_partners=0,
                    short_period_months=None, short_period_days=None, ubt_paid_credit="0",
                    credit_reap="0", credit_real_estate="0", credit_lmreap="0", credit_biotech="0",
                    credit_beer="0", credit_child_care="0", credit_race="0", estimated_payments="0",
                    interest="0", additional_charges="0", underpayment_penalty="0", refund_requested=None,
                    credited_to_next_year=None, nyc_rent="0", gross_receipts="0", total_assets="0",
                    reviewed=False):
    """NYC-204 Unincorporated Business Tax Return for Partnerships including LLCs, tax year 2025.

    Schedule B (partnership income) is represented by its reviewed totals: ``business_income`` (line 31)
    and ``investment_income`` (line 30). Schedule E Parts 1-3 is represented by the reviewed business and
    investment allocation percentages. Line 11 NOL is entered from Form NYC-NOLD-UBTP.
    """
    require_state_package("NY")
    if not reviewed:
        raise refuse("NYC-204", "n/a", "NYC-204 input must be reviewed.", "Review the entries and set reviewed.")
    l1 = _input(business_income, "1", "line 1 business income")
    l2 = ZERO
    l3a = _input(nyc_real_property_income, "3a", "line 3a NYC real property income (loss)")
    l3b = _input(other_partnership_allocated, "3b", "line 3b other partnership business income (loss)")
    b_alloc = _percent(business_allocation_percent, "5", "business allocation percentage")
    l4 = l1 - l3a
    l5 = _q(l4 * b_alloc)
    l6 = l3a + l3b
    l7a = _input(investment_income, "7a", "line 7a investment income")
    l7b = _input(other_partnership_investment, "7b", "line 7b other partnership investment income (loss)")
    l8 = ZERO
    i_alloc = _percent(investment_allocation_percent, "9", "investment allocation percentage")
    l9 = _q(l7a * i_alloc) + l7b
    l10 = l9 + l5 + l6
    l11 = _input(nol_deduction, "11", "line 11 NYC NOL deduction", nonneg=True)
    l12 = l10 - l11
    partners = _whole(active_partners, "13", "active partners", low=0, high=99)
    l13 = ZERO if l12 <= 0 or partners == 0 else min(_q(l12 * Decimal("0.20")), Decimal("10000.00") * partners)
    l14 = l12 - l13
    l15 = ZERO if l12 < 0 else _exemption("NYC-204", short_period_months, short_period_days)
    raw16 = l14 - l15
    l16 = max(ZERO, raw16)
    l17 = _q(l16 * Decimal("0.04"))
    l18 = _business_tax_credit(l17)
    l19 = l17 - l18
    l20 = _input(ubt_paid_credit, "20", "line 20 UBT paid credit", nonneg=True)
    l21 = max(ZERO, l19 - l20)
    credits = {"credit_reap": credit_reap, "credit_real_estate": credit_real_estate, "credit_lmreap": credit_lmreap,
               "credit_biotech": credit_biotech, "credit_beer": credit_beer, "credit_child_care": credit_child_care,
               "credit_race": credit_race}
    parts, total = _credits("NYC-204", _CREDIT_PARTS_204, credits, l21)
    l23 = l21 - total
    l24 = _input(estimated_payments, "24", "line 24 estimated payments", nonneg=True)
    l25 = max(ZERO, l23 - l24)
    l26 = max(ZERO, l24 - l23)
    l27a = _input(interest, "27a", "line 27a interest", nonneg=True)
    l27b = _input(additional_charges, "27b", "line 27b additional charges", nonneg=True)
    l27c = _input(underpayment_penalty, "27c", "line 27c underpayment penalty", nonneg=True)
    l28 = l27a + l27b + l27c
    l29 = max(ZERO, l26 - l28)
    l30a, l30b = _split("NYC-204", l29, refund_requested, credited_to_next_year)
    l31 = _remittance(l25, l26, l28)
    l32 = _input(nyc_rent, "32", "line 32 NYC rent", nonneg=True)
    l33 = _input(gross_receipts, "33", "line 33 gross receipts", nonneg=True)
    l34 = _input(total_assets, "34", "line 34 total assets", nonneg=True)
    out = {"1": l1, "2": l2, "3a": l3a, "3b": l3b, "4": l4, "5": l5, "6": l6, "7a": l7a, "7b": l7b, "8": l8,
           "9": l9, "10": l10, "11": l11, "12": l12, "13": l13, "14": l14, "15": l15, "16": l16, "17": l17,
           "18": l18, "19": l19, "20": l20, "21": l21, "22a": parts["22a"], "22b": parts["22b"],
           "22c": parts["22c"], "22d": parts["22d"], "22e": parts["22e"], "22f": parts["22f"],
           "22g": parts["22g"], "23": l23, "24": l24, "25": l25, "26": l26, "27a": l27a, "27b": l27b,
           "27c": l27c, "28": l28, "29": l29, "30a": l30a, "30b": l30b, "31": l31, "32": l32, "33": l33,
           "34": l34}
    if l10 < 0:
        out["nol_loss"] = -l10  # current-year loss before any prior-year NOL deduction or allowance
    return out


_FDM_TABLE = (
    (Decimal(100000), Decimal(25)), (Decimal(250000), Decimal(75)), (Decimal(500000), Decimal(175)),
    (Decimal(1000000), Decimal(500)), (Decimal(5000000), Decimal(1500)), (Decimal(25000000), Decimal(3500)),
    (Decimal(50000000), Decimal(5000)), (Decimal(100000000), Decimal(10000)), (Decimal(250000000), Decimal(20000)),
    (Decimal(500000000), Decimal(50000)), (Decimal(1000000000), Decimal(100000)),
)


def _fixed_dollar_minimum(receipts, months):
    """Printed fixed dollar minimum table, annualized and reduced for a short period."""
    annual = receipts if months in (None, 12) else _q(receipts * Decimal(12) / months)
    amount = Decimal(200000)
    for upper, value in _FDM_TABLE:
        if annual <= upper:
            amount = value
            break
    if months is not None and months < 12:
        if months <= 6:
            amount = amount * Decimal("0.5")
        elif months <= 9:
            amount = amount * Decimal("0.25")
    return _q(amount)


def _bct_rate(form, business_income, qualified_manufacturing):
    """Schedule E rate as a percentage rounded to three decimals; returns (rate percent, line number)."""
    if qualified_manufacturing:
        if business_income < Decimal("10000000"):
            return Decimal("4.425"), 4
        if business_income < Decimal("20000000"):
            extra = Decimal("4.425") * (business_income - Decimal("10000000")) / Decimal("10000000")
            return (Decimal("4.425") + extra).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP), 5
        return Decimal("8.850"), 6
    if business_income < Decimal("1000000"):
        return Decimal("6.500"), 1
    if business_income < Decimal("1500000"):
        extra = Decimal("2.35") * (business_income - Decimal("1000000")) / Decimal("500000")
        return (Decimal("6.50") + extra).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP), 2
    return Decimal("8.850"), 3


def compute_nyc_2s(*, federal_taxable_income, tax_exempt_interest="0", federal_income_taxes="0",
                   state_business_taxes="0", nyc_taxes="0", depreciation_addback="0", tax_refunds="0",
                   depreciation_subtraction="0", total_assets_begin="0", total_assets_end="0",
                   real_property_securities_begin="0", real_property_securities_end="0",
                   real_property_fmv_begin="0", real_property_fmv_end="0", total_liabilities_begin="0",
                   total_liabilities_end="0", coop_capital="0", short_period_months=None,
                   qualified_manufacturing=False, financial_corporation=False, prepayments="0", interest="0",
                   additional_charges="0", underpayment_penalty="0", refund_requested=None,
                   credited_to_next_year=None, nyc_rent="0", gross_receipts="0", nyc_receipts=None,
                   total_assets="0", reviewed=False):
    """NYC-2S Business Corporation Tax Return, Short Form (C corporations only), tax year 2025.

    The short form is for corporations with no business outside New York City (100% allocation), no
    investment or other exempt income, and no NOL deduction. Schedule B is computed from the listed
    additions and subtractions; Schedule C uses beginning and end values averaged, with net business
    capital prorated by months/12 for a short period; Schedule E rates cover general and qualified New
    York manufacturing corporations. Financial corporations (9% rate) are refused here. A loss on
    Schedule B line 11 is refused: the 2025 NYC-2S instructions require Form NYC-2.
    """
    require_state_package("NY")
    if not reviewed:
        raise refuse("NYC-2S", "n/a", "NYC-2S input must be reviewed.", "Review the entries and set reviewed.")
    if financial_corporation:
        raise refuse("NYC-2S", "Schedule E", "Financial corporations use a 9% rate and are not supported on NYC-2S.",
                     "Use the full NYC-2 return for a financial corporation.")
    months = None
    if short_period_months is not None:
        months = _whole(short_period_months, "Short period", "short-period months", low=1, high=11)
    b1 = _input(federal_taxable_income, "b1", "Schedule B line 1 federal taxable income")
    b2 = _input(tax_exempt_interest, "b2", "Schedule B line 2 tax-exempt interest", nonneg=True)
    b3 = _input(federal_income_taxes, "b3", "Schedule B line 3 federal income taxes", nonneg=True)
    b4 = _input(state_business_taxes, "b4", "Schedule B line 4 state business taxes", nonneg=True)
    b5 = _input(nyc_taxes, "b5", "Schedule B line 5 NYC taxes", nonneg=True)
    b6 = _input(depreciation_addback, "b6", "Schedule B line 6 depreciation addback", nonneg=True)
    b7 = b1 + b2 + b3 + b4 + b5 + b6
    b8 = _input(tax_refunds, "b8", "Schedule B line 8 tax refunds", nonneg=True)
    b9 = _input(depreciation_subtraction, "b9", "Schedule B line 9 depreciation subtraction", nonneg=True)
    b10 = b8 + b9
    b11 = b7 - b10
    if b11 < 0:
        raise refuse("NYC-2S", "b11", "Schedule B line 11 is a loss; a corporation with a loss must file Form NYC-2.",
                     "Use compute_nyc_2 (Form NYC-2).")
    rate_pct, rate_line = _bct_rate("NYC-2S", max(ZERO, b11), bool(qualified_manufacturing))
    b12 = rate_pct
    b13 = _q(max(ZERO, b11) * rate_pct / Decimal(100))

    def avg(begin, end, line, label):
        a = _input(begin, line, label + " beginning", nonneg=True)
        b = _input(end, line, label + " end", nonneg=True)
        return _q((a + b) / Decimal(2))

    c1 = avg(total_assets_begin, total_assets_end, "c1", "total assets")
    c2 = avg(real_property_securities_begin, real_property_securities_end, "c2", "real property and marketable securities")
    c3 = c1 - c2
    c4 = avg(real_property_fmv_begin, real_property_fmv_end, "c4", "real property and marketable securities at fair market value")
    c5 = c3 + c4
    c6 = avg(total_liabilities_begin, total_liabilities_end, "c6", "total liabilities")
    net_capital = c5 - c6
    if months is not None:
        net_capital = _q(net_capital * months / Decimal(12))
    c7 = net_capital
    coop = _input(coop_capital, "c8b", "cooperative housing capital", nonneg=True)
    base_a = max(ZERO, c7 - coop)
    c8a = _q(base_a * Decimal("0.0015"))
    c8b = _q(coop * Decimal("0.0004"))
    c9 = c8a + c8b
    c10 = min(max(ZERO, c9 - Decimal("10000")), Decimal("10000000"))
    l1 = b13
    l2 = c10
    receipts = _input(gross_receipts if nyc_receipts is None else nyc_receipts, "3", "NYC gross receipts", nonneg=True)
    l3 = _fixed_dollar_minimum(receipts, months)
    l4 = max(l1, l2, l3)
    l5 = _input(prepayments, "5", "line 5 prepayments", nonneg=True)
    l6 = max(ZERO, l4 - l5)
    l7 = max(ZERO, l5 - l4)
    l8a = _input(interest, "8a", "line 8a interest", nonneg=True)
    l8b = _input(additional_charges, "8b", "line 8b additional charges", nonneg=True)
    l8c = _input(underpayment_penalty, "8c", "line 8c underpayment penalty", nonneg=True)
    l9 = l8a + l8b + l8c
    l10 = max(ZERO, l7 - l9)
    l11a, l11b = _split("NYC-2S", l10, refund_requested, credited_to_next_year)
    l12 = _remittance(l6, l7, l9)
    l13 = _input(nyc_rent, "13", "line 13 NYC rent", nonneg=True)
    l14 = _input(gross_receipts, "14", "line 14 gross receipts", nonneg=True)
    l15 = _input(total_assets, "15", "line 15 total assets", nonneg=True)
    out = {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8a": l8a, "8b": l8b, "8c": l8c,
           "9": l9, "10": l10, "11a": l11a, "11b": l11b, "12": l12, "13": l13, "14": l14, "15": l15,
           "b1": b1, "b2": b2, "b3": b3, "b4": b4, "b5": b5, "b6": b6, "b7": b7, "b8": b8, "b9": b9,
           "b10": b10, "b11": b11, "b12": b12, "b13": b13, "c1": c1, "c2": c2, "c3": c3, "c4": c4,
           "c5": c5, "c6": c6, "c7": c7, "c8a": c8a, "c8b": c8b, "c9": c9, "c10": c10,
           "rate": rate_pct, "rate_line": rate_line}
    return out


def _rate_round(value):
    return value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def _nyc2_rate(unallocated, allocated, qualified_manufacturing, financial_corporation):
    """Schedule H lines 1-13 tax rate in percent (three decimals) and the printed line used.

    General corporations compare unallocated business income (Schedule B line 30 or line Cb) and
    allocated business income (line 32a, or 32b if used): 6.50% under both limits, 8.85% at the
    upper limits, and the printed phase-in formulas between them. Qualified New York manufacturing
    corporations use the 4.425%/8.85% thresholds; financial corporations use 9.00%.
    """
    if financial_corporation:
        return Decimal("9.000"), 13
    if qualified_manufacturing:
        m10, m20, m40 = Decimal("10000000"), Decimal("20000000"), Decimal("40000000")

        def alloc_formula():
            return Decimal("4.425") + Decimal("4.425") * (allocated - m10) / m10

        def unalloc_formula():
            return Decimal("4.425") + Decimal("4.425") * (unallocated - m20) / Decimal("20000000")

        if unallocated >= m40:
            return Decimal("8.850"), 8
        if allocated >= m20:
            return Decimal("8.850"), 9
        if unallocated < m20 and allocated < m10:
            return Decimal("4.425"), 7
        if m20 <= unallocated < m40 and allocated < m10:
            return _rate_round(unalloc_formula()), 10
        if unallocated < m20 and m10 <= allocated < m20:
            return _rate_round(alloc_formula()), 11
        return _rate_round(max(alloc_formula(), unalloc_formula())), 12
    m1, m1_5, m2, m3 = Decimal("1000000"), Decimal("1500000"), Decimal("2000000"), Decimal("3000000")

    def alloc_formula():
        return Decimal("6.50") + Decimal("2.35") * (allocated - m1) / Decimal("500000")

    def unalloc_formula():
        return Decimal("6.50") + Decimal("2.35") * (unallocated - m2) / m1

    if unallocated >= m3:
        return Decimal("8.850"), 2
    if allocated >= m1_5:
        return Decimal("8.850"), 3
    if unallocated < m2 and allocated < m1:
        return Decimal("6.500"), 1
    if m2 <= unallocated < m3 and allocated < m1:
        return _rate_round(unalloc_formula()), 4
    if unallocated < m2 and m1 <= allocated < m1_5:
        return _rate_round(alloc_formula()), 5
    return _rate_round(max(alloc_formula(), unalloc_formula())), 6


def compute_nyc_2(*, federal_taxable_income, gross_receipts,
                  b2_alien_dividends="0", b3_treaty_income="0", b4_dividends="0", b5_interest_obligations="0",
                  b6_federal_income_taxes="0", b7_nys_franchise_taxes="0", b8_nyc_taxes="0",
                  b9_relocation_ibz="0", b10_real_estate_escalation="0", b11_acrs_depreciation="0",
                  b12_intangibles_payment="0", b14_other_additions="0",
                  b16_pre_1966_gain="0", b17_tax_refunds="0", b18_280c_wages="0",
                  b19_pre_acrs_depreciation="0", b20_other_subtractions="0",
                  b23_qualified_banks="0", b25_investment_income="0", b27_excess_interest="0",
                  b29_investment_addback="0", b33_pnolc_subtraction="0", b35_nol_deduction="0",
                  business_allocation_percent="100", line_32b=None, unallocated_income_override=None,
                  qualified_manufacturing=False, financial_corporation=False,
                  total_assets_begin="0", total_assets_end="0",
                  real_property_securities_begin="0", real_property_securities_end="0",
                  real_property_fmv_begin="0", real_property_fmv_end="0",
                  total_liabilities_begin="0", total_liabilities_end="0",
                  investment_capital="0", investment_capital_addback="0",
                  general_business_capital="0", insurance_utility_capital="0",
                  cooperative_housing=False, reit_or_ric=False, short_period_months=None,
                  ubt_paid_credit="0", credit_reap="0", credit_real_estate="0", credit_lmreap="0",
                  credit_biotech="0", credit_beer="0", credit_child_care="0", credit_race="0",
                  first_installment="0", nyc400_payment="0", estimated_notice_1="0", estimated_notice_2="0",
                  extension_payment="0", prior_year_overpayment="0", amended_return=False,
                  amended_payments="0", interest="0", additional_charges="0", underpayment_penalty="0",
                  refund_requested=None, credited_to_next_year=None, nyc_receipts=None, nyc_rent="0",
                  total_assets="0", reviewed=False):
    """NYC-2 Business Corporation Tax Return (C corporations only), tax year 2025.

    Schedule B is computed from lines 1 and 2-30 (the attachment lines 23, 25, 27, 29, 33 and 35 are entered
    from Forms NYC-2.2, NYC-2.1, NYC-2.3 and NYC-2.4). Schedule H selects the 6.50%/8.85% small corporation
    rate, the 4.425%/8.85% qualified manufacturing rate or the 9.00% financial corporation rate from the
    unallocated (line 30, or line Cb when given) and allocated (line 32a, or line 32b if used) business
    income, rounded to three decimals. Schedule C Part 1 lines 1-11 come from the beginning and end values;
    Part 2 totals are entered (net general business capital line 22 and allocated insurance and utility
    capital line 20), and Part 3 computes the 0.15%/0.075%/0.04% taxes, prorating lines 1a, 2a and 3a by
    months/12 for a short period. Cooperative housing corporations use Part 1 line 11 for line 3a and do
    not complete Part 2. Schedule A applies the largest of the business income, capital (maximum $10,000,000)
    and fixed dollar minimum taxes, credits, the page 2 Composition of Prepayments schedule (lines A-F totaled,
    or line H for an amended return), charges, refund split and total remittance. Amounts are exact decimal
    cents rounded half up; the allocation percentage is rounded to 0.0001 of a percentage point and the tax
    rate to 0.001 percent, as the instructions state. Interest, additional charges and the NYC-222 underpayment
    penalty are entered, not computed; Schedule C Part 2, Schedule D and Forms NYC-2.1 to NYC-2.5 are entered
    as reviewed totals rather than calculated here.
    """
    require_state_package("NY")
    if not reviewed:
        raise refuse("NYC-2", "n/a", "NYC-2 input must be reviewed.", "Review the entries and set reviewed.")
    months = None
    if short_period_months is not None:
        months = _whole(short_period_months, "Short period", "short-period months", low=1, high=11)

    def sub(value, line, label):
        return _input(value, line, label, nonneg=True)

    b1 = _input(federal_taxable_income, "b1", "Schedule B line 1 federal taxable income")
    b2 = sub(b2_alien_dividends, "b2", "Schedule B line 2")
    b3 = sub(b3_treaty_income, "b3", "Schedule B line 3")
    b4 = sub(b4_dividends, "b4", "Schedule B line 4")
    b5 = sub(b5_interest_obligations, "b5", "Schedule B line 5")
    b6 = sub(b6_federal_income_taxes, "b6", "Schedule B line 6")
    b7 = sub(b7_nys_franchise_taxes, "b7", "Schedule B line 7")
    b8 = sub(b8_nyc_taxes, "b8", "Schedule B line 8")
    b9 = sub(b9_relocation_ibz, "b9", "Schedule B line 9")
    b10 = sub(b10_real_estate_escalation, "b10", "Schedule B line 10")
    b11 = sub(b11_acrs_depreciation, "b11", "Schedule B line 11")
    b12 = sub(b12_intangibles_payment, "b12", "Schedule B line 12")
    b14 = sub(b14_other_additions, "b14", "Schedule B line 14")
    b15 = b1 + b2 + b3 + b4 + b5 + b6 + b7 + b8 + b9 + b10 + b11 + b12 + b14
    b16 = sub(b16_pre_1966_gain, "b16", "Schedule B line 16")
    b17 = sub(b17_tax_refunds, "b17", "Schedule B line 17")
    b18 = sub(b18_280c_wages, "b18", "Schedule B line 18")
    b19 = sub(b19_pre_acrs_depreciation, "b19", "Schedule B line 19")
    b20 = sub(b20_other_subtractions, "b20", "Schedule B line 20")
    b21 = b16 + b17 + b18 + b19 + b20
    b22 = b15 - b21
    b23 = sub(b23_qualified_banks, "b23", "Schedule B line 23")
    b24 = b22 - b23
    b25 = sub(b25_investment_income, "b25", "Schedule B line 25")
    b26 = b24 - b25
    b27 = sub(b27_excess_interest, "b27", "Schedule B line 27")
    b28 = b26 + b27
    b29 = sub(b29_investment_addback, "b29", "Schedule B line 29")
    b30 = b28 + b29
    alloc_frac = _allocation(business_allocation_percent, "Schedule F", "business allocation percentage")
    b32a = _q(b30 * alloc_frac)
    b32b = None
    if line_32b is not None:
        b32b = _input(line_32b, "b32b", "Schedule B line 32b corrected allocated business income")
    allocated = b32a if b32b is None else b32b
    b33 = sub(b33_pnolc_subtraction, "b33", "Schedule B line 33")
    b34 = allocated - b33
    b35 = sub(b35_nol_deduction, "b35", "Schedule B line 35")
    b36 = b34 - b35

    h_ca = b30
    h_cb = None
    if unallocated_income_override is not None:
        h_cb = _input(unallocated_income_override, "Cb", "Schedule H line Cb corrected unallocated business income")
    rate_pct, rate_line = _nyc2_rate(h_ca if h_cb is None else h_cb, allocated,
                                      bool(qualified_manufacturing), bool(financial_corporation))
    b37 = rate_pct
    b38 = _q(max(ZERO, b36) * rate_pct / Decimal(100))

    def avg(begin, end, line, label):
        a = _input(begin, line, label + " beginning", nonneg=True)
        b = _input(end, line, label + " end", nonneg=True)
        return _q((a + b) / Decimal(2))

    k1 = avg(total_assets_begin, total_assets_end, "C1", "Schedule C line 1 total assets")
    k2 = avg(real_property_securities_begin, real_property_securities_end, "C2",
             "Schedule C line 2 real property and marketable securities")
    k3 = k1 - k2
    k4 = avg(real_property_fmv_begin, real_property_fmv_end, "C4", "Schedule C line 4 fair market value")
    k5 = k3 + k4
    k6 = avg(total_liabilities_begin, total_liabilities_end, "C6", "Schedule C line 6 total liabilities")
    k7 = k5 - k6
    k8 = max(ZERO, _input(investment_capital, "C8", "Schedule C line 8 investment capital"))
    k9 = k7 - k8
    k10 = max(ZERO, _input(investment_capital_addback, "C10", "Schedule C line 10 investment capital addback"))
    k11 = k9 + k10

    gbc = _input(general_business_capital, "C22", "Schedule C Part 2 line 22 net general business capital")
    iuc = _input(insurance_utility_capital, "C20", "Schedule C Part 2 line 20 allocated insurance and utility capital")
    if cooperative_housing and (gbc != 0 or iuc != 0):
        raise refuse("NYC-2", "Schedule C",
                     "Cooperative housing corporations do not complete Schedule C Part 2; leave general business "
                     "capital and insurance/utility capital at zero.",
                     "Enter the cooperative's assets and liabilities on Schedule C Part 1 lines 1-11 only.")
    prorate = (lambda value: value) if months is None else (lambda value: _q(value * Decimal(months) / Decimal(12)))
    if cooperative_housing:
        c1a = ZERO
        c2a = ZERO
        c3a = prorate(max(ZERO, _q(k11 * alloc_frac)))
    else:
        c1a = prorate(max(ZERO, _q(gbc * alloc_frac)))
        c2a = prorate(max(ZERO, iuc))
        c3a = ZERO
    c1b = _q(c1a * Decimal("0.0015"))
    c2b = _q(c2a * Decimal("0.00075"))
    c3b = _q(c3a * Decimal("0.0004"))
    c4 = ZERO if reit_or_ric else c1b + c2b + c3b
    c5 = max(ZERO, c4 - Decimal("10000"))

    l1 = b38
    l2 = min(c5, Decimal("10000000.00"))
    if nyc_receipts is None and alloc_frac != Decimal(1):
        raise refuse("NYC-2", "3", "Enter NYC receipts for Schedule A line 3 when you allocate less than 100%.",
                     "Enter the NYC receipts from Schedule F Part 1 column A line 1 or Part 2 column A line 2a.")
    receipts = _input(gross_receipts if nyc_receipts is None else nyc_receipts, "3", "NYC receipts", nonneg=True)
    l3 = _fixed_dollar_minimum(receipts, months)
    l4 = max(l1, l2, l3)
    l5 = sub(ubt_paid_credit, "5", "Schedule A line 5 UBT paid credit")
    if l5 > l4:
        raise refuse("NYC-2", "5", "UBT paid credit exceeds the tax on line 4.",
                     "Limit the UBT paid credit to the tax on line 4.")
    l6 = l4 - l5
    credits = {"credit_reap": credit_reap, "credit_real_estate": credit_real_estate, "credit_lmreap": credit_lmreap,
               "credit_biotech": credit_biotech, "credit_beer": credit_beer, "credit_child_care": credit_child_care,
               "credit_race": credit_race}
    parts, total = _credits("NYC-2", _CREDIT_PARTS_2, credits, l6)
    l12 = l6 - total
    pay_a = sub(first_installment, "A", "Prepayments line A mandatory first installment")
    pay_b = sub(nyc400_payment, "B", "Prepayments line B NYC-400 payment")
    pay_c = sub(estimated_notice_1, "C", "Prepayments line C estimated tax notice payment")
    pay_d = sub(estimated_notice_2, "D", "Prepayments line D estimated tax notice payment")
    pay_e = sub(extension_payment, "E", "Prepayments line E extension payment")
    pay_f = sub(prior_year_overpayment, "F", "Prepayments line F prior-year overpayment")
    amended_total = sub(amended_payments, "H", "Prepayments line H amended-return payments")
    if amended_return:
        if any((pay_a, pay_b, pay_c, pay_d, pay_e, pay_f)):
            raise refuse("NYC-2", "Prepayments", "For an amended return enter line H only; leave lines A through F blank.",
                         "Clear lines A through F and enter the line H total.")
        l13 = amended_total
    else:
        if amended_total:
            raise refuse("NYC-2", "Prepayments", "Line H is for amended returns only.",
                         "Leave line H blank or zero on an original return.")
        l13 = pay_a + pay_b + pay_c + pay_d + pay_e + pay_f
    l14 = max(ZERO, l12 - l13)
    l15 = max(ZERO, l13 - l12)
    l16a = sub(interest, "16a", "Schedule A line 16a interest")
    l16b = sub(additional_charges, "16b", "Schedule A line 16b additional charges")
    l16c = sub(underpayment_penalty, "16c", "Schedule A line 16c underpayment penalty")
    l17 = l16a + l16b + l16c
    l18 = max(ZERO, l15 - l17)
    l19a, l19b = _split("NYC-2", l18, refund_requested, credited_to_next_year)
    l20 = _remittance(l14, l15, l17)
    l21 = sub(nyc_rent, "21", "Schedule A line 21 NYC rent")
    l23 = sub(gross_receipts, "23", "Schedule A line 23 gross receipts")
    l24 = sub(total_assets, "24", "Schedule A line 24 total assets")

    out = {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6,
           "7": parts["7"], "8": parts["8"], "9": parts["9"], "10": parts["10"],
           "11a": parts["11a"], "11b": parts["11b"], "11c": parts["11c"], "12": l12,
           "13": l13, "14": l14, "15": l15, "16a": l16a, "16b": l16b, "16c": l16c,
           "17": l17, "18": l18, "19a": l19a, "19b": l19b, "20": l20, "21": l21, "23": l23, "24": l24,
           "b1": b1, "b2": b2, "b3": b3, "b4": b4, "b5": b5, "b6": b6, "b7": b7, "b8": b8, "b9": b9,
           "b10": b10, "b11": b11, "b12": b12, "b14": b14, "b15": b15, "b16": b16, "b17": b17,
           "b18": b18, "b19": b19, "b20": b20, "b21": b21, "b22": b22, "b23": b23, "b24": b24,
           "b25": b25, "b26": b26, "b27": b27, "b28": b28, "b29": b29, "b30": b30, "b32a": b32a,
           "b33": b33, "b34": b34, "b35": b35, "b36": b36, "b37": b37, "b38": b38,
           "rate": b37, "rate_line": rate_line,
           "ha": b37, "hb": rate_line, "hca": h_ca, "hd": allocated,
           "c1a": c1a, "c1b": c1b, "c2a": c2a, "c2b": c2b, "c3a": c3a, "c3b": c3b, "c4": c4, "c5": c5,
           "k1": k1, "k2": k2, "k3": k3, "k4": k4, "k5": k5, "k6": k6, "k7": k7, "k8": k8, "k9": k9,
           "k10": k10, "k11": k11}
    if b32b is not None:
        out["b32b"] = b32b
    if h_cb is not None:
        out["hcb"] = h_cb
    if b36 < 0:
        out["nol_loss"] = -b36
    return out
