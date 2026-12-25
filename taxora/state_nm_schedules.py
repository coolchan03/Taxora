"""New Mexico 2025 PIT-ADJ, PIT-RC, PIT-B, PIT-CR, the child day care worksheet and the PIT-1 line 20 worksheet.

Source (pinned in data/nm-2025-sources-sha256.json): "2025 PIT Packet_Final.pdf", form pages 61, 63-66, 69 and 77, instruction pages ADJ-1 to ADJ-8,
RC-4 to RC-11, B-1 to B-9 and PIT-1-28 to PIT-1-31. Whole dollars. Filing statuses as on PIT-1 ("3" is married filing separately, which halves most limits).
  PIT-ADJ 13 (65 or older, or blind): $8,000 a person, $1,000 less for each income step of $3,000 (joint group), $1,500 (single, separate); Table 1.
  18 = $3,000 with $28,000 of medical expenses at 65 or older; 19 up to $10,000; 23 up to $50,000; 24 up to $30,000 a retiree; 25 only up to federal
  adjusted gross income of $100,000 single, $75,000 separate, $150,000 others; 27 up to $1,000 a teacher.
  PIT-RC: Tables 1 to 4 copied below. Child day care: 40% of days x at most $8, at most $480 a child and $1,200 in all.
  PIT-B: 12 = New Mexico income / total income, a percent with four decimals, 0 to 100; 14 = line 12 x (tax on PIT-1 line 17 + line 19).
Refused: unreviewed input, unknown status, amounts over the limits above, rebates above the income limits or without statements A to D.
Entered, not computed: PIT-ADJ 1-12, 14-17, 20-22, 26; PIT-B allocations and the line 10 column 2 worksheet; every PIT-CR credit.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, whole
from taxora._state_sheet import REQUIRED, at_most, ratio, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_nm_pit1 import STATUSES, tax
from .diagnostics import refuse

ENTRY_CHOICES = {"county": ("", "Los Alamos", "Santa Fe", "Dona Ana", "Bernalillo")}
# Table 1: income over, then the rebate for 1, 2, 3, 4, 5 and 6 or more exemptions.
REBATE = ((0, 224, 298, 373, 448, 522, 597), (1000, 252, 362, 465, 580, 655, 775), (1500, 252, 362, 465, 580, 655, 810), (2500, 252, 362, 465, 580, 655, 839),
          (7500, 235, 356, 448, 568, 660, 839), (8000, 212, 327, 431, 551, 660, 804), (9000, 195, 287, 390, 488, 586, 764), (10000, 166, 241, 316, 413, 511, 689),
          (11500, 149, 212, 270, 339, 419, 551), (13000, 132, 195, 252, 316, 362, 448), (14500, 120, 178, 212, 270, 327, 385), (16500, 114, 149, 189, 241, 287, 344),
          (18000, 103, 132, 166, 206, 252, 298), (19500, 91, 120, 160, 189, 212, 264), (21000, 91, 120, 160, 189, 212, 264), (23000, 86, 114, 137, 166, 195, 224),
          (24500, 74, 103, 132, 160, 178, 206), (26000, 63, 91, 120, 149, 160, 195), (27500, 57, 86, 114, 132, 149, 178), (29500, 45, 63, 91, 114, 132, 149),
          (31000, 40, 57, 74, 91, 114, 120), (32500, 28, 45, 57, 74, 91, 103), (34000, 17, 40, 45, 63, 74, 86))
PROPERTY = (20, 25, 30, 35, 40, 45, 50, 55, 60, 75, 90, 105, 120, 135, 150, 180)                       # Table 2, one row for each $1,000
COUNTY = ((0, 75), (8000, 70), (10000, 65), (12000, 60), (14000, 55), (16000, 50), (18000, 45), (20000, 40), (22000, 35))   # Table 3
CHILD = ((0, 637), (25000, 424), (50000, 212), (75000, 106), (100000, 79), (200000, 53), (350000, 26))                      # Table 4


def _row(table, amount):
    return [row for row in table if amount > row[0] or row is table[0]][-1]


def _status(p, filing_status):
    if filing_status not in STATUSES:
        raise refuse('State NM Schedules', 'n/a', f"{p} filing status must be one of {', '.join(STATUSES)}.", f"{p} filing status must be one of {', '.join(STATUSES)}.")
    return 2 if filing_status == "3" else 1


@sheet("NM", "New Mexico PIT-ADJ", "1 tax exempt interest and dividends; 2 federal net operating loss; 3 529 refunds and rollovers; 4 land donation deduction; "
       "5 pass through withholding; 7 new mexico tax exempt interest; 8 new mexico net operating loss; 9 us government interest; 10 railroad retirement; "
       "11 tribal income; 12 income of persons 100 or older; 14 medical care savings account; 15 529 contributions; 16 net capital gains deduction; "
       "17 active duty pay; 19 organ donation expenses; 20 national guard insurance; 21 state tax refunds; 22 public health service pay; "
       "23 liquor license lessor; 24 armed forces retirement; 25 social security in agi; 26 cannabis expenses; 27 teacher school supplies",
       filing_status=REQUIRED, federal_agi=REQUIRED, people_65_or_blind_count=0, medical_expenses_28000_and_age_65=False, armed_forces_retirees_count=1, teachers_count=1)
def compute_pit_adj(l, filing_status, federal_agi, people_65_or_blind_count, medical_expenses_28000_and_age_65, armed_forces_retirees_count, teachers_count):
    """6 goes to PIT-1 line 11, 28 to line 15."""
    require_state_package("NM")
    p = "New Mexico PIT-ADJ"
    half = _status(p, filing_status)
    agi = Decimal(str(federal_agi).replace(",", ""))
    people = count(p, "people 65 or older or blind", people_65_or_blind_count, 2 if filing_status == "2" else 1)
    if people and l["12"]:
        raise refuse('State NM Schedules', '12', f"{p} lines 12 and 13 cannot both be claimed.", f"{p} lines 12 and 13 cannot both be claimed.")
    l["6"] = total(l, "1", "2", "3", "4", "5")
    start, step = {"1": (18000, 1500), "3": (15000, 1500)}.get(filing_status, (30000, 3000))
    steps = 0 if agi <= start else int(((agi - start) / step).to_integral_value(rounding="ROUND_CEILING"))
    l["13"] = Decimal(max(0, 8000 - 1000 * steps) * people)
    l["18"] = Decimal(3000) if medical_expenses_28000_and_age_65 else ZERO
    at_most(p, l, "19", 10000 // half, "organ donation limit")
    at_most(p, l, "23", 50000 // half, "liquor license lessor limit")
    at_most(p, l, "24", 30000 * count(p, "armed forces retirees", armed_forces_retirees_count, 2), "$30,000 for each retiree")
    at_most(p, l, "27", 1000 * count(p, "teachers", teachers_count, 2), "$1,000 for each teacher")
    if l["25"] and agi > {"1": 100000, "3": 75000}.get(filing_status, 150000):
        raise refuse('State NM Schedules', '25', f"{p} line 25 is not available: federal adjusted gross income is above the Table 2 limit.", f"{p} line 25 is not available: federal adjusted gross income is above the Table 2 limit.")
    l["28"] = total(l, *(str(n) for n in range(7, 28)))


@sheet("NM", "New Mexico PIT-RC", "4 wages; 5 social security pensions annuities; 6 unemployment and workers compensation; 7 public assistance and ssi; "
       "8 business farm or rental profit; 9 capital gains; 10 gifts; 11 all other income; 2h exemptions on spouse separate pit rc; 15 property tax billed home owned; "
       "16a rent paid; 18a property tax billed county rebate; g day care worksheet column g total; 21 federal child care credit used",
       filing_status=REQUIRED, federal_agi=REQUIRED, exemptions=1, household_members_not_qualifying_count=0, blind_count=0, you_are_65=False, spouse_is_65=False,
       statements_a_to_d_true=False, county="", child_care_dependents=0, medical_expenses_28000_and_age_65=False, special_needs_adopted_count=0,
       qualifying_children_count=0)
def compute_pit_rc(l, filing_status, federal_agi, exemptions, household_members_not_qualifying_count, blind_count, you_are_65, spouse_is_65, statements_a_to_d_true,
                   county, child_care_dependents, medical_expenses_28000_and_age_65, special_needs_adopted_count, qualifying_children_count):
    """26 goes to PIT-1 line 24. Statements A to D are about residency, six months in the state, not a dependent, not an inmate."""
    require_state_package("NM")
    p = "New Mexico PIT-RC"
    half = _status(p, filing_status)
    joint = filing_status == "2"
    if county not in ENTRY_CHOICES["county"]:
        raise refuse('State NM Schedules', 'n/a', f"{p} section 4 is only for Los Alamos, Santa Fe, Dona Ana or Bernalillo county.", f"{p} section 4 is only for Los Alamos, Santa Fe, Dona Ana or Bernalillo county.")
    if spouse_is_65 and not joint:
        raise refuse('State NM Schedules', '2f', f"{p} line 2f is only for a joint return.", f"{p} line 2f is only for a joint return.")
    if l["2h"] and half == 1:
        raise refuse('State NM Schedules', '2h', f"{p} line 2h is only for married filing separately.", f"{p} line 2h is only for married filing separately.")
    l["1"] = Decimal(count(p, "exemptions", exemptions))
    l["2a"] = Decimal(count(p, "household members who do not qualify", household_members_not_qualifying_count, int(l["1"])))
    l["2b"] = l["1"] - l["2a"]
    l["2c"] = Decimal(count(p, "blind", blind_count, 2 if joint else 1))
    l["2d"] = l["2b"] + l["2c"]
    l["2e"], l["2f"] = Decimal(2 if you_are_65 else 0), Decimal(2 if spouse_is_65 else 0)
    l["2g"] = l["2d"] + l["2e"] + l["2f"]
    l["3"] = l["13a"] = max(ZERO, l["2g"] - l["2h"])
    l["12"] = l["13"] = income = total(l, "4", "5", "6", "7", "8", "9", "10", "11")
    if income < Decimal(str(federal_agi).replace(",", "")):
        raise refuse('State NM Schedules', '12', f"{p} line 12 must be at least the federal adjusted gross income on PIT-1 line 9. Enter all income, without losses.", f"{p} line 12 must be at least the federal adjusted gross income on PIT-1 line 9. Enter all income, without losses.")

    def section(used, limit, name):
        if used and not statements_a_to_d_true:
            raise refuse('State NM Schedules', 'n/a', f"{p} {name} needs statements A to D to be true.", f"{p} {name} needs statements A to D to be true.")
        if used and income > limit:
            raise refuse('State NM Schedules', 'n/a', f"{p} {name} is not available: modified gross income is over ${limit:,}.", f"{p} {name} is not available: modified gross income is over ${limit:,}.")
        return used
    l["14"] = ZERO
    if statements_a_to_d_true and income <= 36000 and l["13a"]:
        l["14"] = whole(Decimal(_row(REBATE, income)[min(6, int(l["13a"]))]) / half)
    if section(l["15"] or l["16a"], 16000, "the property tax rebate"):
        if not (you_are_65 or spouse_is_65):
            raise refuse('State NM Schedules', 'n/a', f"{p} the property tax rebate is only for a person 65 or older.", f"{p} the property tax rebate is only for a person 65 or older.")
        l["16c"] = whole(l["16a"] * Decimal("0.06"))
        l["17a"] = l["15"] + l["16c"]
        l["17b"] = Decimal(PROPERTY[max(0, int((income - 1) // 1000))])
        l["17c"] = min(Decimal(250 // half), whole(max(ZERO, l["17a"] - l["17b"]) / half))
    if section(l["18a"], 24000, "the county property tax rebate"):
        if not county:
            raise refuse('State NM Schedules', 'n/a', f"{p} choose the county for section 4.", f"{p} choose the county for section 4.")
        l["18b"] = Decimal(_row(COUNTY, income)[1])
        l["18c"] = min(Decimal(350 // half), whole(l["18a"] * l["18b"] / 100 / half))
    if section(l["g"], 30160, "the child day care credit"):
        l["19"] = min(Decimal(1200), l["g"])
        l["20"] = Decimal(count(p, "child care dependents", child_care_dependents))
        l["22"] = whole(max(ZERO, l["19"] - l["21"]) / half)
    l["23"] = Decimal(2800 // half) if medical_expenses_28000_and_age_65 else ZERO
    l["24"] = Decimal(1500 // half * count(p, "special needs adopted children", special_needs_adopted_count))
    children = count(p, "qualifying children", qualifying_children_count)
    l["25"] = whole(Decimal(_row(CHILD, Decimal(str(federal_agi).replace(",", "")))[1] * children) / half)
    l["26"] = sum((l.get(n, ZERO) for n in ("14", "17c", "18c", "22", "23", "24", "25")), ZERO)


@sheet("NM", "New Mexico child day care worksheet", "; ".join(f"c{n} days of care row {n}; d{n} paid per day row {n}" for n in range(1, 8)), cents=True)
def compute_child_day_care(l):
    """One row a child. The total goes to PIT-RC (column G). Rates for one child split over rows are limited row by row, so check $480 a child."""
    require_state_package("NM")
    for n in range(1, 8):
        l[f"d{n}"] = min(Decimal(8), l[f"d{n}"])
        l[f"e{n}"] = whole(l[f"c{n}"] * l[f"d{n}"])
        l[f"g{n}"] = min(Decimal(480), whole(l[f"e{n}"] * Decimal("0.40")))
    l["g8"] = total(l, *(f"g{n}" for n in range(1, 8)))


_B = {"1": "wages", "2": "nonbusiness interest and dividends", "3": "pensions and social security", "4": "rents and royalties", "5": "gains or losses",
      "6": "pass through income", "7": "other income", "8": "business and farm income", "10": "federal adjustments"}
_F = {"1": "property", "2": "payroll", "3": "sales"}


@sheet("NM", "New Mexico PIT-B", "; ".join(f"{n}a total {w}; {n}b new mexico {w}" for n, w in _B.items() if n != "8") + "; 8a total business and farm income; "
       "8o new mexico business income from other worksheets; " + "; ".join(f"w{n}a {w} everywhere; w{n}b {w} new mexico" for n, w in _F.items())
       + "; t17 pit 1 line 17; t19 pit 1 line 19", signed=" ".join(f"{n}{c}" for n in range(1, 9) for c in "ab") + " 8o", filing_status=REQUIRED)
def compute_pit_b(l, filing_status):
    """Page 2 apportions line 8 column 1. With several businesses enter the other worksheets' New Mexico total. 14 goes to PIT-1 line 18."""
    require_state_package("NM")
    _status("New Mexico PIT-B", filing_status)
    factors = []
    for n in "123":
        if l[f"w{n}b"] > l[f"w{n}a"]:
            raise refuse('State NM Schedules', 'n/a', "New Mexico PIT-B page 2: the New Mexico amount cannot be more than the amount everywhere.", "New Mexico PIT-B page 2: the New Mexico amount cannot be more than the amount everywhere.")
        if l[f"w{n}a"]:
            l[f"w{n}c"] = ratio(l[f"w{n}b"], l[f"w{n}a"], 6) * 100
            factors.append(l[f"w{n}c"])
    if factors:
        l["w4"], l["w4a"] = sum(factors, ZERO), Decimal(len(factors))
        l["w5"] = (l["w4"] / len(factors)).quantize(Decimal("0.0001"), rounding="ROUND_HALF_UP")
        l["8b"] = whole(l["8a"] * l["w5"] / 100) + l["8o"]
    else:
        l["8b"] = l["8o"]
    for c in "ab":
        l["9" + c] = total(l, *(f"{n}{c}" for n in range(1, 9)))
        l["11" + c] = l["9" + c] - l["10" + c]
    l["12"] = ratio(l["11b"], l["11a"], 6) * 100
    l["13"] = tax(filing_status, str(l["t17"])) + l["t19"]
    l["14"] = whole(l["13"] * l["12"] / 100)


@sheet("NM", "New Mexico PIT-CR", "; ".join(f"{n}c credit {n} applied to tax; {n}d credit {n} to refund" for n in range(1, 6))
       + "; t pit 1 lines 18 and 19 tax; o pit 1 line 20 credit for tax paid to another state")
def compute_pit_cr(l):
    """a goes to PIT-1 line 21, b to line 26. Credit codes and approval numbers are written on the form."""
    require_state_package("NM")
    l["a"], l["b"] = (total(l, *(f"{n}{c}" for n in range(1, 6))) for c in "cd")
    if l["a"] + l["o"] > l["t"]:
        raise refuse('State NM Schedules', '18', "New Mexico PIT-CR credits with the other-state credit cannot be more than the PIT-1 line 18 and 19 tax.", "New Mexico PIT-CR credits with the other-state credit cannot be more than the PIT-1 line 18 and 19 tax.")


@sheet("NM", "New Mexico other-state credit worksheet", "1a new mexico tax; 1b other state tax; 2a new mexico taxable income; 2b other state taxable income; "
       "4 income taxed by both states")
def compute_other_state_credit(l):
    """6 goes to PIT-1 line 20. One copy for each state."""
    require_state_package("NM")
    for c in "ab":
        l["3" + c] = ratio(l["1" + c], l["2" + c], 4)
        l["5" + c] = whole(l["3" + c] * min(l["4"], l["2" + c]))
    l["6"] = min(l["5a"], l["5b"], l["1a"])
