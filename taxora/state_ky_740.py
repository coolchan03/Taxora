"""Kentucky 2025 Form 740 (full-year resident): lines 5-41, one column, bounded.

Official pinned sources (references/state-local/US-KY/2025/, SHA-256 in data/ky-2025-sources-sha256.json; revenue.ky.gov):
  740-2025.pdf (42A740 (10-25)), 740-packet-instructions-2025.pdf, 740-schedule-A-2025.pdf,
  schedule-M-2025.pdf, schedule-ITC-2025.pdf, schedule-P-2025.pdf, schedule-J-2025.pdf, 2210-K-2025.pdf.

Rules read: standard deduction $3,270 (one per single, joint or separate return, instructions page 1); 7 = 5 + 6;
9 = 7 - 8; 11 = 9 - 10; 12 = 4% of 11; 14 = 12 + 13; 16 = 14 - 15 and 18 = 16 - 17, not below zero; 19 = 18 (page 1
column total); 21 = 19 x family size decimal; 24 = 20% of the federal child care credit (line 24 instruction); 26 = 22 - 23
- 24, not below zero; 28 = 26 + 27; 31a-31g refundable credits; 32 = 31a-31g; 33/36/37 = lines 30 and 35 against 32;
39-41 contributions and credit forward. Family size thresholds: $15,650, $21,150, $26,650, $32,150 (family size 1-4);
the printed Family Size Tax Credit Table (Schedule ITC page 2) gives the percentages and upper bounds, which step
up by a rounded whole-dollar limit (for example 127% of $15,650 is $19,876). Whole dollars, 50 cents and over rounds up.
Negative line 11 is taken as zero.
Refused: unreviewed input, part-year and nonresident (740-NP), filing status 2 (combined columns), amended returns,
missing use tax. Status 2 and Form 740-NP are in taxora/state_ky_schedules.py with Schedules M, A, ITC, P, J and Form 8863-K.
Entered, not computed: lines 6, 8, 10, 13, 15, 17, 23, 34a-34d. Form 2210-K is in taxora/state_ky_2210k.py.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
RATE = Decimal("0.04")
STANDARD = Decimal(3270)
STATUSES = ("single", "mfj", "mfs")
FAMILY_THRESHOLD = {1: 15650, 2: 21150, 3: 26650, 4: 32150}
FAMILY_STEPS = ((100, 100), (104, 90), (108, 80), (112, 70), (116, 60), (120, 50), (124, 40), (127, 30), (130, 20), (133, 10))
SOURCES = (
    "https://revenue.ky.gov/Forms/740%20(2025).pdf",
    "https://revenue.ky.gov/Forms/740%20Packet%20Instructions.pdf",
    "https://revenue.ky.gov/Forms/740%20Schedule%20A%20(2025).pdf",
    "https://revenue.ky.gov/Forms/Schedule%20M%20(2025).pdf",
    "https://revenue.ky.gov/Forms/Schedule%20ITC%20%282025%29.pdf",
    "https://revenue.ky.gov/Forms/Schedule%20P%20(2025).pdf",
    "https://revenue.ky.gov/Forms/Schedule%20J%20(2025).pdf",
    "https://revenue.ky.gov/Forms/2210-K%20%282025%29.pdf",
)
VERIFICATION = "Official pinned 2025 Kentucky Form 740, instructions packet and Schedules A, M, ITC, P, J and Form 2210-K (revenue.ky.gov)."


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise refuse('State KY 740', 'n/a', f"Kentucky Form 740 {label} cannot be negative.", f"Kentucky Form 740 {label} cannot be negative.")
    return m


def modified_gross_income(federal, kentucky, spouse_federal=ZERO, spouse_kentucky=ZERO, exempt_interest=ZERO, lump_sum=ZERO):
    """Schedule ITC worksheet (a)-(j): the greater of federal or Kentucky income, each person's loss counted as zero."""
    require_state_package("KY")
    return max(max(ZERO, federal) + max(ZERO, spouse_federal) + exempt_interest, max(ZERO, kentucky) + max(ZERO, spouse_kentucky)) + lump_sum


def family_size_decimal(modified, family_size):
    """Family Size Tax Credit Table (Schedule ITC page 2): 100% up to the threshold, then the printed steps.

    Each printed upper bound is the threshold times the percentage rounded up to the next whole dollar
    (127% of $15,650 is $19,876; 133% of $32,150 is $42,760).
    """
    require_state_package("KY")
    for limit, percent in FAMILY_STEPS:
        upper = (FAMILY_THRESHOLD[family_size] * limit + 99) // 100
        if modified <= upper:
            return Decimal(percent) / 100
    return ZERO


def compute_ky740(*, filing_status, federal_agi, family_size=1, additions="0", subtractions="0",
                  itemized_deductions=None, other_tax="0", itc_credits="0", personal_credits="0",
                  spouse_federal_agi="0", spouse_kentucky_agi="0", lump_sum_income="0", tax_exempt_interest="0", education_credit="0", federal_care_credit="0",
                  use_tax=None, withholding="0", estimated_payments="0",
                  rehab_credit="0", entertainment_credit="0", development_area_credit="0", decontamination_credit="0", pte_credit="0",
                  estimated_tax_penalty="0", interest="0", late_payment_penalty="0", late_filing_penalty="0",
                  contributions="0", credit_forward="0",
                  part_year_or_nonresident=False, amended=False, reviewed=False):
    require_state_package("KY")
    if not reviewed:
        raise refuse('State KY 740', 'n/a', "Kentucky Form 740 input must be reviewed.", "Kentucky Form 740 input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('State KY 740', 'n/a', "Kentucky Form 740-NP part-year and nonresident returns are not supported on Form 740; use Form 740-NP.", "Kentucky Form 740-NP part-year and nonresident returns are not supported on Form 740; use Form 740-NP.")
    if amended:
        raise refuse('State KY 740', 'n/a', "Kentucky Form 740 amended returns are not supported.", "Kentucky Form 740 amended returns are not supported.")
    if filing_status not in STATUSES:
        raise refuse('State KY 740', 'n/a', "Kentucky Form 740 filing status must be one of " + ", ".join(STATUSES)
                         + " (combined filing status 2 is not supported).", "Kentucky Form 740 filing status must be one of " + ", ".join(STATUSES)
                         + " (combined filing status 2 is not supported).")
    if use_tax is None:
        raise refuse('State KY 740', '27', "Kentucky Form 740 line 27 use tax must be entered (enter 0 when none is owed).", "Kentucky Form 740 line 27 use tax must be entered (enter 0 when none is owed).")
    if type(family_size) is not int or not 1 <= family_size <= 4:
        raise refuse('State KY 740', 'n/a', "Kentucky Form 740 family size must be 1 to 4.", "Kentucky Form 740 family size must be 1 to 4.")
    if filing_status != "mfs" and (money(spouse_federal_agi) or money(spouse_kentucky_agi)):
        raise refuse('State KY 740', 'n/a', "Kentucky Form 740: enter the spouse's income only for married filing separately in the same household.", "Kentucky Form 740: enter the spouse's income only for married filing separately in the same household.")
    l = {"5": _w(money(federal_agi)), "6": _a("line 6", additions)}
    l["7"] = l["5"] + l["6"]
    l["8"] = _a("line 8", subtractions)
    l["9"] = l["7"] - l["8"]
    l["10"] = STANDARD if itemized_deductions is None else _a("line 10", itemized_deductions)
    l["11"] = max(ZERO, l["9"] - l["10"])
    l["12"] = _w(l["11"] * RATE)
    l["13"] = _a("line 13", other_tax)
    l["14"] = l["12"] + l["13"]
    l["15"] = _a("line 15", itc_credits)
    l["16"] = max(ZERO, l["14"] - l["15"])
    l["17"] = _a("line 17", personal_credits)
    l["18"] = max(ZERO, l["16"] - l["17"])
    l["19"] = l["18"]
    modified = modified_gross_income(l["5"], l["9"], _w(money(spouse_federal_agi)), _w(money(spouse_kentucky_agi)),
                                     _a("tax-exempt interest", tax_exempt_interest), _a("lump-sum income", lump_sum_income))
    l["modified_gross_income"], l["family_size_decimal"] = modified, family_size_decimal(modified, family_size)
    decimal = l["family_size_decimal"]
    l["21"] = _w(l["19"] * decimal)
    l["22"] = l["19"] - l["21"]
    l["23"] = _a("line 23", education_credit)
    l["24"] = _w(_a("line 24 federal credit", federal_care_credit) * Decimal("0.20"))
    l["26"] = max(ZERO, l["22"] - l["23"] - l["24"])
    l["27"] = _a("line 27", use_tax)
    l["28"] = l["26"] + l["27"]
    l["30"] = l["28"]
    l["31a"], l["31b"] = _a("line 31a", withholding), _a("line 31b", estimated_payments)
    l["31c"] = _a("line 31c", rehab_credit)
    l["31d"] = _a("line 31d", entertainment_credit)
    l["31e"] = _a("line 31e", development_area_credit)
    l["31f"] = _a("line 31f", decontamination_credit)
    l["31g"] = _a("line 31g", pte_credit)
    l["32"] = l["31a"] + l["31b"] + l["31c"] + l["31d"] + l["31e"] + l["31f"] + l["31g"]
    l["33"] = max(ZERO, l["30"] - l["32"])
    l["34a"] = _a("line 34a", estimated_tax_penalty)
    l["34b"] = _a("line 34b", interest)
    l["34c"] = _a("line 34c", late_payment_penalty)
    l["34d"] = _a("line 34d", late_filing_penalty)
    l["35"] = l["34a"] + l["34b"] + l["34c"] + l["34d"]
    l["36"] = max(ZERO, l["30"] + l["35"] - l["32"])
    l["37"] = max(ZERO, l["32"] - l["30"] - l["35"])
    l["39"], l["40"] = _a("line 39", contributions), _a("line 40", credit_forward)
    if l["39"] + l["40"] > l["37"]:
        raise refuse('State KY 740', '39', "Kentucky Form 740 lines 39 and 40 cannot exceed the line 37 overpayment.", "Kentucky Form 740 lines 39 and 40 cannot exceed the line 37 overpayment.")
    l["41"] = l["37"] - l["39"] - l["40"]
    l["verification"], l["sources"] = VERIFICATION, SOURCES
    return l
