"""West Virginia 2025 IT-140: Low-Income Earned Income Exclusion (line 5) and Family Tax Credit (Schedule FTC-1).

Sources (pinned in data/wv-2025-sources-sha256.json): the 2025 Personal Income Tax booklet, Schedule FTC-1, the 2025 Family Tax Credit
Tables (page 12) and the Low-Income Earned Income Exclusion Worksheet.
  Exclusion: available when federal AGI is $10,000 or less ($5,000 married filing separately); line D is the smaller of AGI, earned income
    and that maximum, not below zero. Earned income is wages and net Schedule C earnings.
  FTC-1: line 4 = federal AGI + IT-140 line 2 additions + tax-exempt interest not already in line 2; family size is the exemption count
    (table 8 for more). Both printed tables follow one pattern, checked row by row against page 12: 100% up to a threshold, then 10 points
    less for each further step. Table 1: threshold $15,650 + $5,500 per member over one, step $300. Table 2 (separate): $7,825 + $2,750,
    step $150. Line 8 = line 7 x percentage, whole dollars.
Refused (ValueError): unreviewed input, filing status outside 1-5, zero exemptions, federal alternative minimum tax payers, negative amounts
other than federal AGI. Entered, not computed: earned income, tax-exempt interest, exemption count.
Not built: the other IT-140 recap credits, Schedules M and SCTC-A.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = money(v)
    if m < 0:
        raise refuse('State WV It140 Worksheets', 'n/a', f"West Virginia IT-140 {label} cannot be negative.", f"West Virginia IT-140 {label} cannot be negative.")
    return m


def _status(filing_status):
    if filing_status not in (1, 2, 3, 4, 5):
        raise refuse('State WV It140 Worksheets', 'n/a', "West Virginia IT-140 filing status must be 1 to 5.", "West Virginia IT-140 filing status must be 1 to 5.")
    return filing_status == 4


def low_income_exclusion(*, filing_status, federal_agi, earned_income, reviewed=False):
    require_state_package("WV")
    if not reviewed:
        raise refuse('State WV It140 Worksheets', '5', "West Virginia IT-140 line 5 input must be reviewed.", "West Virginia IT-140 line 5 input must be reviewed.")
    cap = Decimal(5000 if _status(filing_status) else 10000)
    agi, earned = money(federal_agi), _a("earned income", earned_income)
    if agi > cap:
        return Decimal("0.00")
    return max(ZERO, _w(min(agi, earned, cap))).quantize(Decimal("0.00"))


def family_credit_percent(*, filing_status, modified_agi, family_size):
    require_state_package("WV")
    mfs = _status(filing_status)
    if type(family_size) is not int or family_size < 1:
        raise refuse('State WV It140 Worksheets', '5', "West Virginia FTC-1 line 5 family size must be at least 1 exemption.", "West Virginia FTC-1 line 5 family size must be at least 1 exemption.")
    n = min(family_size, 8)
    threshold = Decimal(7825 + 2750 * (n - 1)) if mfs else Decimal(15650 + 5500 * (n - 1))
    step = Decimal(150 if mfs else 300)
    over = (modified_agi if isinstance(modified_agi, Decimal) else money(modified_agi)) - threshold
    if over <= 0:
        return 100
    steps = int((over / step).to_integral_value(rounding="ROUND_CEILING"))
    return max(0, 100 - 10 * steps)


def family_tax_credit(*, filing_status, federal_agi, tax_line8, family_size, additions="0", tax_exempt_interest="0",
                      federal_amt=False, reviewed=False):
    require_state_package("WV")
    if not reviewed:
        raise refuse('State WV It140 Worksheets', 'n/a', "West Virginia FTC-1 input must be reviewed.", "West Virginia FTC-1 input must be reviewed.")
    if federal_amt:
        raise refuse('State WV It140 Worksheets', 'n/a', "West Virginia FTC-1 is not allowed to a person who pays the federal alternative minimum tax.", "West Virginia FTC-1 is not allowed to a person who pays the federal alternative minimum tax.")
    l4 = money(federal_agi) + _a("FTC-1 line 2", additions) + _a("FTC-1 line 3", tax_exempt_interest)
    pct = family_credit_percent(filing_status=filing_status, modified_agi=l4, family_size=family_size)
    l7 = _a("FTC-1 line 7", tax_line8)
    l8 = _w(l7 * pct / 100)
    return {"line1": money(federal_agi), "line2": money(additions), "line3": money(tax_exempt_interest), "line4": l4, "line5": family_size, "line6": pct, "line7": l7, "line8": l8}
