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
MO-A, MO-NRI, MO-CR, MO-PTS and MO-WFTC are in state_mo_schedules.py; line 55 is computed from MO-2210 when given as mo2210
(state_mo_2210). Not built: MO-TC.
"""
from decimal import Decimal

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole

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
        raise ValueError("Missouri MO-1040 filing status must be one of " + ", ".join(STATUSES) + ".")
    agi = signed(missouri_agi)
    pct = 35 if agi <= 25000 else 25 if agi <= 50000 else 15 if agi <= 100000 else 5 if agi <= 125000 else 0
    cap = Decimal(10000 if filing_status == "mfj" else 5000)
    return min(cap, whole(amount("Missouri MO-1040", "line 11", federal_tax) * pct / 100))


def compute_mo1040(*, filing_status, federal_agi, spouse_federal_agi=None, additions=("0", "0"),
                   subtractions=("0", "0"), pension_exemption="0", federal_tax="0", itemized_deductions=None,
                   age_or_blind_boxes=0, other_deductions="0", modification=("0", "0"), resident_credit=("0", "0"),
                   other_taxes=("0", "0"), withholding="0", estimated_payments="0", other_payments="0", penalty="0",
                   claimed_as_dependent=False, part_year_or_nonresident=False, mo_nri_percent_you=None, mo_nri_percent_spouse=None,
                   mo2210=None, reviewed=False):
    require_state_package("MO")
    mo_nri_percent = (mo_nri_percent_you, mo_nri_percent_spouse)
    if part_year_or_nonresident and all(p in (None, "") for p in mo_nri_percent):
        raise ValueError("Missouri MO-1040 a part-year or nonresident return needs the MO-NRI Part C percentage.")
    check_common("Missouri MO-1040", reviewed=reviewed, part_year_or_nonresident=False,
                 filing_status=filing_status, statuses=STATUSES)
    if claimed_as_dependent:
        raise ValueError("Missouri MO-1040 returns of a person claimed as a dependent are not supported.")
    joint = filing_status == "mfj"
    if spouse_federal_agi is not None and not joint:
        raise ValueError("Missouri MO-1040 spouse column is only for married filing combined.")
    people = 2 if joint else 1
    boxes = count("Missouri MO-1040", "65 or older or blind boxes", age_or_blind_boxes, people * 2)
    a = lambda label, v: amount("Missouri MO-1040", label, v)
    l = {}
    for column, agi, i in (("Y", federal_agi, 0), ("S", spouse_federal_agi or "0", 1)):
        l["1" + column] = signed(agi)
        l["5" + column] = l["1" + column] + a("line 2", additions[i]) - a("line 4", subtractions[i])
    l["6"] = l["5Y"] + l["5S"]
    if l["6"] < 0:
        raise ValueError("Missouri MO-1040 a negative line 6 is not supported.")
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
                raise ValueError("Missouri MO-1040 line 32 must be from 0 to 100 percent.")
            if l["31" + column]:
                raise ValueError("Missouri MO-1040: use the resident credit or the income percentage for one person, not both.")
            l["32" + column] = percent
            l["33" + column] = whole(l["30" + column] * percent / 100)
        l["35" + column] = l["33" + column] + a("line 34", other_taxes[i])
    l["36"] = l["35Y"] + l["35S"]
    l["37"], l["38"] = a("line 37", withholding), a("line 38", estimated_payments)
    l["45"] = l["37"] + l["38"] + a("lines 39-44", other_payments)
    l["49"] = max(ZERO, l["45"] - l["36"])
    l["54"] = max(ZERO, l["36"] - l["45"])
    l["55"] = a("line 55", penalty)
    if mo2210 is not None:
        from taxora.state_mo_2210 import compute_mo2210
        given = {**mo2210}
        if set(given) & {"line1", "line3"}:
            raise ValueError("Missouri MO-2210 takes its tax and withholding from this MO-1040.")
        if l["55"]:
            raise ValueError("Missouri MO-1040 line 55 cannot be both entered and computed from Form MO-2210.")
        credits = a("MO-2210 credits on lines 42-44", given.pop("credits_42_44", "0"))
        if credits > l["45"] - l["37"] - l["38"]:
            raise ValueError("Missouri MO-1040: the credits on lines 42-44 are part of lines 39-44 and cannot exceed them.")
        l["mo2210"] = compute_mo2210(line1=max(ZERO, l["36"] - credits), line3=l["37"], **given)
        l["55"] = l["mo2210"]["penalty"]
    l["56"] = l["54"] + l["55"] if l["54"] else ZERO
    return l


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "April 15"), ("b", "June 15"), ("c", "September 15"), ("d", "January 15"))
_COLS3 = _record(("a", "Through March 31"), ("b", "Through May 31"), ("c", "Through August 31"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "mo2210": _record(
    ("credits_42_44", "MO-2210 line 1: the credits on MO-1040 lines 42, 43 and 44"),
    ("prior_year_tax", "Line 5: 2024 tax (blank with no 2024 Missouri return)"),
    ("farmer", "Qualified farmer (two-thirds)", "bool"),
    ("farmer_paid_by_march_1", "Farmer who filed and paid by March 1, 2026", "bool"),
    ("balance_paid_by_january_31", "Return filed and balance paid by January 31, 2026", "bool"),
    ("installments", "Installments required (1-4)", "count"),
    ("short_method", "Part II, short method", _record(("estimated_payments", "Line 8: estimated tax paid"),
                                                     ("equal_payments", "Paid equally throughout the year", "bool"),
                                                     ("days_paid_early", "Days the line 10 amount was paid before 04/15/26", "count"))),
    ("regular_method", "Part III, regular method", _record(
        ("estimated_payments", "Line 16: estimated tax paid for each period", _COLS4),
        ("withheld", "Line 16: withholding actually withheld each period", _COLS4),
        ("later_payments", "Payments after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))))),
    ("exception2_tax", "Exception 2: tax on 2024 income at 2025 rates"),
    ("exception3_tax", "Exception 3: tax on annualized income", _COLS3),
    ("exception4_tax", "Exception 4: tax on actual income", _COLS3))}
