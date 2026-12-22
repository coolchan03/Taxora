"""Minnesota 2025 Form M1 (full-year resident).

Sources (pinned in data/mn-2025-sources-sha256.json): m1-25.pdf and m1-inst-25.pdf. Whole dollars (instructions:
"Round the dollar amounts to the nearest dollar").
  Line 4 standard deduction: table by status and 65-or-older/blind boxes; AGI (line 1) above $238,950 ($119,475 married
  filing separately) reduces it (Worksheet A: 3% of the excess up to $330,300, plus 10% above $330,300, never more than
  80% of it; Worksheet B above $1,083,150 leaves 20%). Itemized deductions (Schedule M1SA) are entered instead.
  Line 5 exemptions: $5,200 per dependent, reduced 2% per $2,500 ($1,250 MFS) or part of it of AGI above $358,550 joint,
  $239,050 single, $298,800 head of household, $179,275 MFS; zero when the excess is above $122,500 ($61,250).
  3 = 1 + 2; 8 = 4 + 5 + 6 + 7; 9 = 3 - 8 (zero if not positive).
  10: line 9 under $86,800 uses the tax table ($100 rows at the midpoint; rows 0-20 and 20-100 as printed), else the
  rate schedules (5.35/6.80/7.85/9.85%). The formula reproduces the printed table rows (checked 2026-12-22).
  12 = 10 + 11; 13 = 12 (resident); 15 = 13 + 14a + 14b; 17 = 15 - 16; 19 = 17 + 18; 23 = 20 + 21 + 22.
Refused: part-year and nonresident (M1NR), unreviewed input, unknown status, a person claimed as a dependent
(dependent standard deduction worksheet), married filing separately when the spouse itemizes without itemized input.
Entered, not computed: Schedules M1M, M1MB, M1SA, M1MT, M1C, M1REF, other taxes, penalties.
Not built: those schedules, renter's credit, child and working family credits, M15.
"""
from decimal import Decimal, ROUND_CEILING

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole

STATUSES = ("single", "mfj", "widowed", "mfs", "hoh")
# status: (table base, step per 65/blind box, most boxes)
STANDARD = {"single": (14950, 2000, 2), "mfj": (29900, 1550, 4), "widowed": (29900, 1550, 2),
            "mfs": (14950, 1550, 4), "hoh": (22500, 2000, 2)}
BRACKETS = {"single": (32570, 106990, 198630), "mfj": (47620, 189180, 330410), "widowed": (47620, 189180, 330410),
            "mfs": (23810, 94590, 165205), "hoh": (40100, 161130, 264050)}
EXEMPTION_THRESHOLD = {"mfj": 358550, "widowed": 358550, "single": 239050, "hoh": 298800, "mfs": 179275}


def _status(filing_status):
    if filing_status not in STATUSES:
        raise ValueError("Minnesota M1 filing status must be one of " + ", ".join(STATUSES) + ".")


def standard_deduction(filing_status, federal_agi, age_or_blind_boxes=0):
    require_state_package("MN")
    _status(filing_status)
    base, step, most = STANDARD[filing_status]
    n = count("Minnesota M1", "65 or older or blind boxes", age_or_blind_boxes, most)
    table = Decimal(base + step * n)
    agi = signed(federal_agi)
    half = filing_status == "mfs"
    start, second = (119475, 165150) if half else (238950, 330300)
    cap = 45675 if half else 91350
    if agi <= start:
        return table
    if agi > 1083150:
        return table - whole(table * Decimal("0.8"))
    step2 = min(agi - start, Decimal(cap))
    step6 = whole(step2 * Decimal("0.03")) + whole(max(ZERO, agi - second) * Decimal("0.10"))
    return table - min(step6, whole(table * Decimal("0.8")))


def dependent_exemptions(filing_status, federal_agi, dependents):
    require_state_package("MN")
    _status(filing_status)
    full = Decimal(5200 * count("Minnesota M1", "dependents", dependents))
    excess = signed(federal_agi) - EXEMPTION_THRESHOLD[filing_status]
    if excess <= 0:
        return full
    mfs = filing_status == "mfs"
    if excess > (61250 if mfs else 122500):
        return ZERO
    steps = (excess / (1250 if mfs else 2500)).to_integral_value(rounding=ROUND_CEILING)
    return full - whole(full * steps * Decimal("0.02"))


def tax(filing_status, taxable_income):
    """Line 10."""
    require_state_package("MN")
    _status(filing_status)
    t = amount("Minnesota M1", "line 9", taxable_income)
    if t < 86800:
        if t < 100:
            return Decimal(0 if t < 20 else 3)
        t = t // 100 * 100 + 50
    a, b, c = BRACKETS[filing_status]
    out = min(t, Decimal(a)) * Decimal("0.0535")
    out += min(max(ZERO, t - a), Decimal(b - a)) * Decimal("0.068")
    out += min(max(ZERO, t - b), Decimal(c - b)) * Decimal("0.0785")
    out += max(ZERO, t - c) * Decimal("0.0985")
    return whole(out)


def compute_m1(*, filing_status, federal_agi, additions="0", itemized_deductions=None, age_or_blind_boxes=0,
               dependents=0, state_refund="0", subtractions="0", amt="0", other_taxes="0", advance_ctc_repayment="0",
               nonrefundable_credits="0", nongame_contribution="0", withholding="0", estimated_payments="0",
               refundable_credits="0", spouse_itemizes=False, claimed_as_dependent=False,
               part_year_or_nonresident=False, reviewed=False):
    require_state_package("MN")
    check_common("Minnesota M1", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    if claimed_as_dependent:
        raise ValueError("Minnesota M1 dependent standard deduction worksheet is not supported.")
    if spouse_itemizes and filing_status == "mfs" and itemized_deductions is None:
        raise ValueError("Minnesota M1 no standard deduction when the separate-filing spouse itemizes.")
    a = lambda label, v: amount("Minnesota M1", label, v)
    l = {"1": signed(federal_agi), "2": a("line 2", additions)}
    l["3"] = l["1"] + l["2"]
    l["4"] = (standard_deduction(filing_status, str(l["1"]), age_or_blind_boxes)
              if itemized_deductions is None else a("line 4", itemized_deductions))
    l["5"] = dependent_exemptions(filing_status, str(l["1"]), dependents)
    l["6"], l["7"] = a("line 6", state_refund), a("line 7", subtractions)
    l["8"] = l["4"] + l["5"] + l["6"] + l["7"]
    l["9"] = max(ZERO, l["3"] - l["8"])
    l["10"] = tax(filing_status, str(l["9"]))
    l["11"] = a("line 11", amt)
    l["12"] = l["10"] + l["11"]
    l["13"] = l["12"]
    l["14a"], l["14b"] = a("line 14a", other_taxes), a("line 14b", advance_ctc_repayment)
    l["15"] = l["13"] + l["14a"] + l["14b"]
    l["16"] = a("line 16", nonrefundable_credits)
    l["17"] = max(ZERO, l["15"] - l["16"])
    l["18"] = a("line 18", nongame_contribution)
    l["19"] = l["17"] + l["18"]
    l["20"], l["21"] = a("line 20", withholding), a("line 21", estimated_payments)
    l["22"] = a("line 22", refundable_credits)
    l["23"] = l["20"] + l["21"] + l["22"]
    l["24"] = max(ZERO, l["23"] - l["19"])
    l["26"] = max(ZERO, l["19"] - l["23"])
    return l
