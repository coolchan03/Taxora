"""Missouri 2025 Form MO-1040 (full-year resident), lines 1-56.

Sources (pinned in data/mo-2025-sources-sha256.json): MO-1040 Print Only_2025.pdf and MO-1040 Instructions_2025.pdf.
Whole dollars (instructions: 50 cents through 99 cents round up).
  5 = 1 + 2 - 4 per spouse column; 6 = 5Y + 5S; 7 = each column's share rounded to a whole percent, the spouse column is
  100% less the filer's. 12 = federal tax percentage by line 6: 35% to $25,000, 25% to $50,000, 15% to $100,000,
  5% to $125,000, 0% above; 13 = line 11 x line 12, at most $5,000 ($10,000 married filing combined).
  14 = $15,750 single or married separate, $23,625 head of household, $31,500 combined or widow(er), plus $2,000
  (single, head of household) or $1,600 (others) per 65-or-older or blind box; itemized amounts are entered instead.
  15 = $1,400 for head of household and widow(er). 25 = 8 + 13 through 24; 26 = 6 - 25; 27 = 26 x line 7;
  29 = 27 - 28; 30 = Tax Rate Chart (page 21); 32 = MO-NRI percentage; 33 = 30 - 31, or 30 x 32; 35 = 33 + 34; 36 = 35Y + 35S; 45 = 37..44; 49 or 54.
  With one negative line 5 column, line 7 is 0% for it and 100% for the other (instructions, line 7).
Refused: a part-year or nonresident return without a MO-NRI percentage, both a percentage and a resident credit in one column, unreviewed input, unknown status, a person claimed as a
dependent, a negative line 6, a spouse column unless filing combined, box counts above the people entered.
Entered, not computed: MO-A (lines 2, 4, 8, itemized deductions), federal tax on line 11, other deductions 16-24,
line 28, MO-CR credit (line 31), other taxes, credits 39-44, MO-2210 penalty, donations.
MO-A, MO-NRI, MO-CR, MO-PTS and MO-WFTC are in state_mo_schedules.py. Not built: MO-2210, MO-TC.
"""
from decimal import Decimal

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole
from .diagnostics import refuse

STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
STANDARD = {"single": 15750, "mfs": 15750, "hoh": 23625, "mfj": 31500, "widowed": 31500}
# (over, tax at the bracket floor, rate)
CHART = ((9191, 256, "0.047"), (7878, 197, "0.045"), (6565, 144, "0.04"), (5252, 98, "0.035"),
         (3939, 59, "0.03"), (2626, 26, "0.025"), (1313, 0, "0.02"))


def tax(taxable_income):
    """Line 30 for one column."""
    require_state_package("MO")
    t = amount("Missouri MO-1040", "line 29", taxable_income)
    for over, base, rate in CHART:
        if t > over:
            return whole(Decimal(base) + (t - over) * Decimal(rate))
    return ZERO


def federal_tax_deduction(filing_status, missouri_agi, federal_tax):
    require_state_package("MO")
    if filing_status not in STATUSES:
        raise refuse('State MO 1040', 'n/a', "Missouri MO-1040 filing status must be one of " + ", ".join(STATUSES) + ".", "Missouri MO-1040 filing status must be one of " + ", ".join(STATUSES) + ".")
    agi = signed(missouri_agi)
    pct = 35 if agi <= 25000 else 25 if agi <= 50000 else 15 if agi <= 100000 else 5 if agi <= 125000 else 0
    cap = Decimal(10000 if filing_status == "mfj" else 5000)
    return min(cap, whole(amount("Missouri MO-1040", "line 11", federal_tax) * pct / 100))


def compute_mo1040(*, filing_status, federal_agi, spouse_federal_agi=None, additions=("0", "0"),
                   subtractions=("0", "0"), pension_exemption="0", federal_tax="0", itemized_deductions=None,
                   age_or_blind_boxes=0, other_deductions="0", modification=("0", "0"), resident_credit=("0", "0"),
                   other_taxes=("0", "0"), withholding="0", estimated_payments="0", other_payments="0", penalty="0",
                   claimed_as_dependent=False, part_year_or_nonresident=False, mo_nri_percent_you=None, mo_nri_percent_spouse=None,
                   reviewed=False):
    require_state_package("MO")
    mo_nri_percent = (mo_nri_percent_you, mo_nri_percent_spouse)
    if part_year_or_nonresident and all(p in (None, "") for p in mo_nri_percent):
        raise refuse('State MO 1040', 'n/a', "Missouri MO-1040 a part-year or nonresident return needs the MO-NRI Part C percentage.", "Missouri MO-1040 a part-year or nonresident return needs the MO-NRI Part C percentage.")
    check_common("Missouri MO-1040", reviewed=reviewed, part_year_or_nonresident=False,
                 filing_status=filing_status, statuses=STATUSES)
    if claimed_as_dependent:
        raise refuse('State MO 1040', 'n/a', "Missouri MO-1040 returns of a person claimed as a dependent are not supported.", "Missouri MO-1040 returns of a person claimed as a dependent are not supported.")
    joint = filing_status == "mfj"
    if spouse_federal_agi is not None and not joint:
        raise refuse('State MO 1040', 'n/a', "Missouri MO-1040 spouse column is only for married filing combined.", "Missouri MO-1040 spouse column is only for married filing combined.")
    people = 2 if joint else 1
    boxes = count("Missouri MO-1040", "65 or older or blind boxes", age_or_blind_boxes, people * 2)
    a = lambda label, v: amount("Missouri MO-1040", label, v)
    l = {}
    for column, agi, i in (("Y", federal_agi, 0), ("S", spouse_federal_agi or "0", 1)):
        l["1" + column] = signed(agi)
        l["5" + column] = l["1" + column] + a("line 2", additions[i]) - a("line 4", subtractions[i])
    l["6"] = l["5Y"] + l["5S"]
    if l["6"] < 0:
        raise refuse('State MO 1040', '6', "Missouri MO-1040 a negative line 6 is not supported.", "Missouri MO-1040 a negative line 6 is not supported.")
    l["7Y"] = min(Decimal(100), max(ZERO, whole(l["5Y"] * 100 / l["6"]))) if l["6"] else Decimal(100)
    l["7S"] = Decimal(100) - l["7Y"]
    l["8"] = a("line 8", pension_exemption)
    l["11"] = a("line 11", federal_tax)
    l["13"] = federal_tax_deduction(filing_status, str(l["6"]), str(l["11"]))
    if itemized_deductions is None:
        step = 2000 if filing_status in ("single", "hoh") else 1600
        l["14"] = Decimal(STANDARD[filing_status] + step * boxes)
    else:
        l["14"] = a("line 14", itemized_deductions)
    l["15"] = Decimal(1400) if filing_status in ("hoh", "widowed") else ZERO
    l["25"] = l["8"] + l["13"] + l["14"] + l["15"] + a("lines 16-24", other_deductions)
    l["26"] = max(ZERO, l["6"] - l["25"])
    for column, i in (("Y", 0), ("S", 1)):
        l["27" + column] = whole(l["26"] * l["7" + column] / 100)
        l["29" + column] = max(ZERO, l["27" + column] - a("line 28", modification[i]))
        l["30" + column] = tax(str(l["29" + column]))
        l["31" + column] = a("line 31", resident_credit[i])
        if mo_nri_percent[i] in (None, ""):
            l["33" + column] = max(ZERO, l["30" + column] - l["31" + column])
        else:
            percent = Decimal(str(mo_nri_percent[i]))
            if not 0 <= percent <= 100:
                raise refuse('State MO 1040', '32', "Missouri MO-1040 line 32 must be from 0 to 100 percent.", "Missouri MO-1040 line 32 must be from 0 to 100 percent.")
            if l["31" + column]:
                raise refuse('State MO 1040', 'n/a', "Missouri MO-1040: use the resident credit or the income percentage for one person, not both.", "Missouri MO-1040: use the resident credit or the income percentage for one person, not both.")
            l["32" + column] = percent
            l["33" + column] = whole(l["30" + column] * percent / 100)
        l["35" + column] = l["33" + column] + a("line 34", other_taxes[i])
    l["36"] = l["35Y"] + l["35S"]
    l["37"], l["38"] = a("line 37", withholding), a("line 38", estimated_payments)
    l["45"] = l["37"] + l["38"] + a("lines 39-44", other_payments)
    l["49"] = max(ZERO, l["45"] - l["36"])
    l["54"] = max(ZERO, l["36"] - l["45"])
    l["55"] = a("line 55", penalty)
    l["56"] = l["54"] + l["55"] if l["54"] else ZERO
    return l
