"""Hawaii 2025 Form N-11 (full-year resident).

Sources (pinned in data/hi-2025-sources-sha256.json): n11_i.pdf (Form N-11, Rev. 2025) and n11ins.pdf (instructions).
Whole dollars (form "ROUND TO THE NEAREST DOLLAR").
  12 = 7 + 8 + 9 + 10; 20 = 12 - 19; 24 = 20 - itemized (line 22) or standard deduction (line 23): $4,400 (statuses 1
  and 3), $8,800 (2 and 5), $6,424 (4); 25 = $1,144 x exemptions on line 6e (an age-65 oval counts as an exemption);
  26 = 24 - 25 (not below zero).
  27: under $100,000 the Tax Table ($50 rows at the midpoint), else the Tax Rate Schedules (page 48; Schedule I for
  statuses 1 and 3, II for 2 and 5, III for 4). The schedule base amounts reproduce the printed table rows
  (checked 2026-12-22).
  34 = 27 - 33; 36 = 34 - 35; 41 = 37 + 38 + 39 + 40; 42 = 41 - 36; 45 = 42 - 44; 47a = 45 - 46; 48 = 36 - 41.
Refused: part-year and nonresident (N-15), a person claimed as a dependent, the blind/deaf/disabled exemption,
unreviewed input, unknown filing status.
Entered, not computed: additions and subtractions, itemized deductions (lines 21-22, including the income limit),
refundable and nonrefundable credits, contributions, estimated-tax penalty.
Not built: capital gains alternative tax worksheet (the regular tax is computed), Schedules X and CR, N-210.
"""
from decimal import Decimal

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole

STATUSES = ("1", "2", "3", "4", "5")
STANDARD = {"1": 4400, "2": 8800, "3": 4400, "4": 6424, "5": 8800}
RATES = ("0.014", "0.032", "0.055", "0.064", "0.068", "0.072", "0.076", "0.079", "0.0825", "0.09", "0.10", "0.11")
SINGLE = ((0, 9600, 14400, 19200, 24000, 36000, 48000, 125000, 175000, 225000, 275000, 325000),
          (0, 134, 288, 552, 859, 1675, 2539, 8391, 12341, 16466, 20966, 25966))
JOINT = ((0, 19200, 28800, 38400, 48000, 72000, 96000, 250000, 350000, 450000, 550000, 650000),
         (0, 269, 576, 1104, 1718, 3350, 5078, 16782, 24682, 32932, 41932, 51932))
HOH = ((0, 14400, 21600, 28800, 36000, 54000, 72000, 187500, 262500, 337500, 412500, 487500),
       (0, 202, 432, 828, 1289, 2513, 3809, 12587, 18512, 24699, 31449, 38949))
SCHEDULES = {"1": SINGLE, "3": SINGLE, "2": JOINT, "5": JOINT, "4": HOH}


def tax(filing_status, taxable_income):
    """Line 27 (regular tax)."""
    require_state_package("HI")
    if filing_status not in STATUSES:
        raise ValueError("Hawaii N-11 filing status must be one of " + ", ".join(STATUSES) + ".")
    t = amount("Hawaii N-11", "line 26", taxable_income)
    if t < 100000:
        if t < 50:
            return ZERO
        t = t // 50 * 50 + 25
    floors, bases = SCHEDULES[filing_status]
    for over, base, rate in reversed(tuple(zip(floors, bases, RATES))):
        if t > over:
            return whole(Decimal(base) + (t - over) * Decimal(rate))
    return ZERO


def compute_n11(*, filing_status, federal_agi, exemptions, additions="0", subtractions="0", itemized_deductions=None,
                refundable_credits="0", nonrefundable_credits="0", withholding="0", estimated_payments="0",
                prior_year_applied="0", extension_payment="0", contributions="0", carry_to_estimated="0",
                claimed_as_dependent=False, disability_exemption=False, part_year_or_nonresident=False,
                reviewed=False):
    require_state_package("HI")
    check_common("Hawaii N-11", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    if claimed_as_dependent:
        raise ValueError("Hawaii N-11 returns of a person claimed as a dependent are not supported.")
    if disability_exemption:
        raise ValueError("Hawaii N-11 blind, deaf or disabled exemption is not supported.")
    n = count("Hawaii N-11", "exemptions", exemptions)
    a = lambda label, v: amount("Hawaii N-11", label, v)
    l = {"7": signed(federal_agi), "11": a("line 11", additions)}
    l["12"] = l["7"] + l["11"]
    l["19"] = a("line 19", subtractions)
    l["20"] = l["12"] - l["19"]
    if itemized_deductions is None:
        l["23"] = Decimal(STANDARD[filing_status])
        deduction = l["23"]
    else:
        l["22"] = deduction = a("line 22", itemized_deductions)
    l["24"] = l["20"] - deduction
    l["25"] = Decimal(1144 * n)
    l["26"] = max(ZERO, l["24"] - l["25"])
    l["27"] = tax(filing_status, str(l["26"]))
    l["33"] = a("line 33", refundable_credits)
    l["34"] = l["27"] - l["33"]
    l["35"] = a("line 35", nonrefundable_credits)
    # nonrefundable credits cannot take a positive liability below zero
    l["36"] = l["34"] - min(l["35"], max(ZERO, l["34"]))
    l["41"] = sum((a("lines 37-40", v) for v in (withholding, estimated_payments, prior_year_applied,
                                                  extension_payment)), ZERO)
    l["42"] = max(ZERO, l["41"] - l["36"])
    l["44"] = a("line 44", contributions)
    if l["44"] > l["42"]:
        raise ValueError("Hawaii N-11 line 44 contributions cannot exceed the line 42 overpayment.")
    l["45"] = l["42"] - l["44"]
    l["46"] = a("line 46", carry_to_estimated)
    if l["46"] > l["45"]:
        raise ValueError("Hawaii N-11 line 46 cannot exceed line 45.")
    l["47a"] = l["45"] - l["46"]
    l["48"] = max(ZERO, l["36"] - l["41"])
    return l
