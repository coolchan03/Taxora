"""Kentucky 2025 Form 740 (full-year resident): lines 5-41, one column, bounded. UNVERIFIED.

UNVERIFIED SECONDARY SOURCE: revenue.ky.gov answered HTTP 403, so every rule below comes from third-party copies.
It is not pinned, not counted as verified, and must not be presented as final. Official sources control.
  https://www.incometaxpro.com/forms/2025/ky/740-form.pdf (42A740 (10-25), prints 2025)
  https://www.incometaxpro.com/forms/2025/ky/740-instructions.pdf (2025 instructions packet)

Rules read: standard deduction $3,270 (one per single, joint or separate return); 7 = 5 + 6; 9 = 7 - 8; 11 = 9 - 10;
12 = 4% of 11; 14 = 12 + 13; 16 = 14 - 15 and 18 = 16 - 17, not below zero; 21 = 19 x family size decimal; 24 = 20% of the
federal credit; 26 = 22 - 23 - 24, not below zero; 28 = 26 + 27; 32 = 31a-31g; 36/37 = line 30 + 35 against 32.
Family size credit: KRS 141.066(3) percentages (100% down to 10%) up to 133% of $15,650, $21,150, $26,650, $32,150 (family size 1-4), read from
the official statute at https://apps.legislature.ky.gov/law/statutes/statute.aspx?id=49188; the 4% rate is confirmed by KRS 141.020(2)(e) (id=56339).
Negative line 11 is taken as zero. Whole dollars, 50 cents and over rounds up (rounding rule not located in the copy).
Refused: unreviewed input, part-year and nonresident (740-NP), filing status 2 (combined columns), amended returns,
missing use tax. Status 2 and Form 740-NP are in taxora/state_ky_schedules.py with Schedules M, A, ITC and Form 8863-K.
Entered, not computed: lines 6, 8, 10, 13, 15, 17, 23, 31, 34, 38 total (line 39).
Not built: Schedule J, Form 2210-K.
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
UNVERIFIED = ("UNVERIFIED: built from third-party copies of the 2025 Kentucky Form 740 and instructions "
              "(official site refused access). Not final; check against the official 2025 forms before any use.")
SOURCES = ("https://www.incometaxpro.com/forms/2025/ky/740-form.pdf",
           "https://www.incometaxpro.com/forms/2025/ky/740-instructions.pdf")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise refuse('State KY 740', 'n/a', f"Kentucky Form 740 {label} cannot be negative.", f"Kentucky Form 740 {label} cannot be negative.")
    return m


def modified_gross_income(federal, kentucky, spouse_federal=ZERO, spouse_kentucky=ZERO, exempt_interest=ZERO, lump_sum=ZERO):
    """Worksheet (a)-(j): the greater of federal or Kentucky income, each person's loss counted as zero."""
    require_state_package("KY")
    return max(max(ZERO, federal) + max(ZERO, spouse_federal) + exempt_interest, max(ZERO, kentucky) + max(ZERO, spouse_kentucky)) + lump_sum


def family_size_decimal(modified, family_size):
    """KRS 141.066(3): 100% up to the threshold, then the steps in FAMILY_STEPS up to 133%."""
    require_state_package("KY")
    for limit, percent in FAMILY_STEPS:
        if modified * 100 <= FAMILY_THRESHOLD[family_size] * limit:
            return Decimal(percent) / 100
    return ZERO


def compute_ky740(*, filing_status, federal_agi, family_size=1, additions="0", subtractions="0",
                  itemized_deductions=None, other_tax="0", itc_credits="0", personal_credits="0",
                  spouse_federal_agi="0", spouse_kentucky_agi="0", lump_sum_income="0", tax_exempt_interest="0", education_credit="0", federal_care_credit="0",
                  use_tax=None, withholding="0", estimated_payments="0", other_refundable_credits="0",
                  penalties_and_interest="0", contributions="0", credit_forward="0",
                  part_year_or_nonresident=False, amended=False, reviewed=False):
    require_state_package("KY")
    if not reviewed:
        raise refuse('State KY 740', 'n/a', "Kentucky Form 740 input must be reviewed.", "Kentucky Form 740 input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('State KY 740', 'n/a', "Kentucky Form 740-NP part-year and nonresident returns are not supported.", "Kentucky Form 740-NP part-year and nonresident returns are not supported.")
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
    l["31c-g"] = _a("lines 31c-31g", other_refundable_credits)
    l["32"] = l["31a"] + l["31b"] + l["31c-g"]
    l["33"] = max(ZERO, l["30"] - l["32"])
    l["35"] = _a("line 35", penalties_and_interest)
    l["36"] = max(ZERO, l["30"] + l["35"] - l["32"])
    l["37"] = max(ZERO, l["32"] - l["30"] - l["35"])
    l["39"], l["40"] = _a("line 39", contributions), _a("line 40", credit_forward)
    if l["39"] + l["40"] > l["37"]:
        raise refuse('State KY 740', '39', "Kentucky Form 740 lines 39 and 40 cannot exceed the line 37 overpayment.", "Kentucky Form 740 lines 39 and 40 cannot exceed the line 37 overpayment.")
    l["41"] = l["37"] - l["39"] - l["40"]
    l["verification"], l["sources"] = UNVERIFIED, SOURCES
    return l
