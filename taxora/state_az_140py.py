"""Arizona 2025 Forms 140PY (part-year resident) and 140NR (nonresident), and Form 140 Schedule A.

Sources (pinned in data/az-2025-sources-sha256.json): 140py.pdf (2025 Form 140PY), 140nr.pdf (ADOR 10177 (25), 2025 Form 140NR),
140pyi.pdf and 140nri.pdf (the 2025 140PY and 140NR booklets) and scha.pdf (2025 Form 140 Schedule A). Whole dollars.
  27 Arizona income ratio = Arizona gross income / federal AGI, three decimals, at most 1.000. Instructions: Arizona income above zero with
  federal AGI at or below zero is 1.000; Arizona at or below zero with a positive federal AGI is 0.000; both zero is 1.000; Arizona zero with a
  negative federal AGI is 0.000; both negative is the quotient, at most 1.000.
  Exemptions x the ratio (line 51). Tax 2.5% of taxable income.
  140PY: the standard deduction and the 34% charitable increase are not prorated. 140NR: both are multiplied by the ratio.
  Dependent credit ($100 / $25) x the ratio, then the Table V cut above $200,000 ($400,000 joint). A part-year active duty member who began or
  gave up residency in 2025 uses 1.000.
  140PY also has the family income tax credit and the increased excise tax credit; 140NR has neither.
  Schedule A: 15 = federal itemized deductions + (3 + 5) - (4 + 6 + 7 + 8), not below zero.
Refused: unreviewed input, unknown status, negative amounts on lines that cannot be negative, credits forward above the overpayment, both an
itemized deduction and charitable gifts.
Entered, not computed: Schedule A(PY), A(PYN) and A(NR) itemized deductions, Forms 301, 308-I, 334, 349, 221 and the small business returns.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import REQUIRED, at_most, sheet, span, total
from taxora.release_scope import require_state_package
from taxora.state_az_140 import STANDARD, STATUSES, excise_credit, family_credit
from .diagnostics import refuse

_INCOME = ("wages", "interest", "dividends", "state tax refunds", "schedule c", "schedule d", "schedule e", "other income")
_COLUMNS = "; ".join(f"{n}a {w} federal; {n}b {w} arizona" for n, w in zip(range(15, 23), _INCOME)) + \
    "; 24a other adjustments federal; 24b other adjustments arizona"
_SIGNED = " ".join(f"{n}{c}" for n in (19, 20, 21, 22) for c in "ab")
_GIFTS = "; 1c gifts by cash or check; 2c gifts other than cash; 3c gifts carried from prior year; 5c gifts claimed as an arizona credit"


def income_ratio(arizona, federal):
    """Line 27 of Forms 140PY and 140NR."""
    require_state_package("AZ")
    if federal > 0:
        value = arizona / federal if arizona > 0 else ZERO
    elif arizona > 0 or (arizona == 0 and federal == 0):
        value = Decimal(1)
    elif arizona == 0:
        value = ZERO
    else:
        value = arizona / federal
    return min(Decimal(1), value.quantize(Decimal("0.001"), rounding="ROUND_HALF_UP"))


def prorated_dependent_credit(*, filing_status, federal_agi, ratio, under_17=0, age_17_up=0):
    """Tables I to V: the ratio first, then the high-income cut."""
    require_state_package("AZ")
    amount = whole(Decimal(100 * under_17 + 25 * age_17_up) * ratio)
    excess = federal_agi - (400000 if filing_status == "mfj" else 200000)
    if excess <= 0:
        return amount
    if excess > 19000:
        return ZERO
    return whole(amount * (1 - Decimal("0.05") * -(-int(excess) // 1000)))


def _start(name, l, filing_status, boxes):
    if filing_status not in STATUSES:
        raise refuse('State AZ 140Py', 'n/a', f"{name} filing status must be one of " + ", ".join(STATUSES) + ".", f"{name} filing status must be one of " + ", ".join(STATUSES) + ".")
    people = 2 if filing_status == "mfj" else 1
    for label, value in boxes.items():
        if type(value) is not int or value < 0 or (label in ("8", "9") and value > people):
            raise refuse('State AZ 140Py', 'n/a', f"{name} box {label} must be a whole number" + (f" from 0 to {people}." if label in ("8", "9") else "."), f"{name} box {label} must be a whole number" + (f" from 0 to {people}." if label in ("8", "9") else "."))
        l["box " + label] = Decimal(value)
    for c in "ab":
        l["23" + c] = sum((l[f"{n}{c}"] for n in range(15, 23)), ZERO)
    l["25"], l["26"] = l["23a"] - l["24a"], l["23b"] - l["24b"]
    l["27"] = income_ratio(l["26"], l["25"])
    l["29"] = l["26"] - l["28"]


def _gifts(name, l, itemized, prorate):
    l["4c"] = l["1c"] + l["2c"] + l["3c"]
    l["6c"] = max(ZERO, l["4c"] - l["5c"])
    l["7c"] = whole(l["6c"] * Decimal("0.34"))
    if itemized not in (None, "") and l["4c"]:
        raise refuse('State AZ 140Py', '54', f"{name}: the charitable increase on line 54 is only for the standard deduction.", f"{name}: the charitable increase on line 54 is only for the standard deduction.")
    if prorate:
        l["8c"], l["9c"] = l["27"], whole(l["7c"] * l["27"])
    return l["9c"] if prorate else l["7c"]


def _deduction(name, l, filing_status, itemized, ratio):
    if itemized in (None, ""):
        return whole(STANDARD[filing_status] * ratio)
    value = whole(Decimal(str(itemized)))
    if value < 0:
        raise refuse('State AZ 140Py', '53', f"{name} line 53 cannot be negative.", f"{name} line 53 cannot be negative.")
    return value


@sheet("AZ", "Arizona Form 140PY", _COLUMNS + "; 28 small business income; 30 total depreciation; 31 other additions; 34 short term gain or loss; "
       "35 long term gain or loss; 36 long term gain acquired after 2011; 38 qualified small business gain; 40 recalculated depreciation; "
       "41a contributions to 529; 41b contributions to able; 42 us interest; 43 social security or railroad; 44 other subtractions; 57 recapture; "
       "61 credits from form 301; 63 withholding; 64a estimated payments; 64b claim of right; 65 extension payment; 67 other refundable credits; "
       "71 applied to 2026 estimated tax; 73-83 voluntary gift; 85 estimated payment penalty" + _GIFTS, signed=_SIGNED + " 34 35",
       filing_status=REQUIRED, age_65_boxes=0, blind_boxes=0, under_17_dependents=0, age_17_up_dependents=0, parents_and_grandparents_count=0,
       other_exemptions=0, itemized_deduction=None, active_duty_military_part_year=False, excise_credit_eligible=False, excise_dependents=0)
def compute_140py(l, filing_status, age_65_boxes, blind_boxes, under_17_dependents, age_17_up_dependents, parents_and_grandparents_count, other_exemptions,
                  itemized_deduction, active_duty_military_part_year, excise_credit_eligible, excise_dependents):
    require_state_package("AZ")
    name = "Arizona Form 140PY"
    _start(name, l, filing_status, {"8": age_65_boxes, "9": blind_boxes, "10a": under_17_dependents, "10b": age_17_up_dependents,
                                    "11a": parents_and_grandparents_count, "48e": other_exemptions})
    l["32"] = total(l, "29", "30", "31")
    l["33"] = l["20b"]
    if l["34"] + l["35"] != l["33"]:
        raise refuse('State AZ 140Py', '34', f"{name}: lines 34 and 35 must add up to line 33 (line 20, Arizona column).", f"{name}: lines 34 and 35 must add up to line 33 (line 20, Arizona column).")
    at_most(name, l, "36", max(ZERO, l["35"]), "line 35")
    l["37"] = whole(l["36"] * Decimal("0.25"))
    l["39"] = l["32"] - l["37"] - l["38"]
    l["41c"] = l["41a"] + l["41b"]
    l["45"] = l["39"] - total(l, "40", "41c", "42", "43", "44")
    l["46"], l["47"] = 2100 * l["box 8"], 1500 * l["box 9"]
    l["48"], l["49"] = 2300 * l["box 48e"], 10000 * l["box 11a"]
    l["50"] = total(l, "46", "47", "48", "49")
    l["51"] = whole(l["50"] * l["27"])
    l["52"] = max(ZERO, l["45"] - l["51"])
    l["53"] = _deduction(name, l, filing_status, itemized_deduction, Decimal(1))
    l["54"] = _gifts(name, l, itemized_deduction, False)
    l["55"] = max(ZERO, l["52"] - l["53"] - l["54"])
    l["56"] = whole(l["55"] * Decimal("0.025"))
    l["58"] = l["56"] + l["57"]
    l["59"] = prorated_dependent_credit(filing_status=filing_status, federal_agi=l["25"], under_17=under_17_dependents, age_17_up=age_17_up_dependents,
                                        ratio=Decimal(1) if active_duty_military_part_year else l["27"])
    dependents = under_17_dependents + age_17_up_dependents
    l["60"] = family_credit(filing_status=filing_status, income=str(l["52"] + l["51"] + l["28"]), dependents=dependents)
    l["62"] = max(ZERO, l["58"] - l["59"] - l["60"] - l["61"])
    l["64c"] = l["64a"] + l["64b"]
    if excise_dependents > dependents + parents_and_grandparents_count:
        raise refuse('State AZ 140Py', 'n/a', f"{name}: the excise credit dependents cannot be more than the dependents claimed.", f"{name}: the excise credit dependents cannot be more than the dependents claimed.")
    l["66"] = excise_credit(filing_status=filing_status, federal_agi=str(l["25"]), dependents=excise_dependents, eligible=excise_credit_eligible)
    l["68"] = total(l, "63", "64c", "65", "66", "67")
    return _finish(name, l, tax="62", paid="68", due="69", over="70", forward="71", balance="72", gifts=("73", "83"), penalty="85", other="87",
                   refund="88", owed="89")


def _finish(name, l, *, tax, paid, due, over, forward, balance, gifts, penalty, other, refund, owed):
    l[due], l[over] = max(ZERO, l[tax] - l[paid]), max(ZERO, l[paid] - l[tax])
    at_most(name, l, forward, l[over], f"line {over}")
    l[balance] = l[over] - l[forward]
    l[other] = span(l, *gifts) + l[penalty]
    l[refund] = max(ZERO, l[balance] - l[other])
    l[owed] = l[due] + max(ZERO, l[other] - l[balance])
    return l


@sheet("AZ", "Arizona Form 140NR", _COLUMNS + "; 28 small business income; 30 total depreciation; 31 partnership adjustment; 32 other additions; "
       "35 short term gain or loss; 36 long term gain or loss; 37 long term gain acquired after 2011; 39 qualified small business gain; "
       "40 recalculated depreciation; 41 partnership subtraction; 43 us interest; 44 agricultural crops given; 45 other subtractions; 57 recapture; "
       "60 credits from form 301; 62 withholding; 63a estimated payments; 63b claim of right; 64 extension payment; 65 other refundable credits; "
       "69 applied to 2026 estimated tax; 71-81 voluntary gift; 83 estimated payment penalty" + _GIFTS, signed=_SIGNED + " 31 35 36 41",
       filing_status=REQUIRED, age_65_boxes=0, blind_boxes=0, under_17_dependents=0, age_17_up_dependents=0, other_exemptions=0,
       itemized_deduction_schedule_a_nr=None)
def compute_140nr(l, filing_status, age_65_boxes, blind_boxes, under_17_dependents, age_17_up_dependents, other_exemptions, itemized_deduction_schedule_a_nr):
    require_state_package("AZ")
    name = "Arizona Form 140NR"
    _start(name, l, filing_status, {"8": age_65_boxes, "9": blind_boxes, "10a": under_17_dependents, "10b": age_17_up_dependents, "49e": other_exemptions})
    l["33"] = total(l, "29", "30", "31", "32")
    l["34"] = l["20b"]
    if l["35"] + l["36"] != l["34"]:
        raise refuse('State AZ 140Py', '35', f"{name}: lines 35 and 36 must add up to line 34 (line 20, Arizona column).", f"{name}: lines 35 and 36 must add up to line 34 (line 20, Arizona column).")
    at_most(name, l, "37", max(ZERO, l["36"]), "line 36")
    l["38"] = whole(l["37"] * Decimal("0.25"))
    l["42"] = l["33"] - total(l, "38", "39", "40", "41")
    l["46"] = l["42"] - total(l, "43", "44", "45")
    l["47"], l["48"], l["49"] = 2100 * l["box 8"], 1500 * l["box 9"], 2300 * l["box 49e"]
    l["50"] = total(l, "47", "48", "49")
    l["51"] = whole(l["50"] * l["27"])
    l["52"] = max(ZERO, l["46"] - l["51"])
    l["53"] = _deduction(name, l, filing_status, itemized_deduction_schedule_a_nr, l["27"])
    l["54"] = _gifts(name, l, itemized_deduction_schedule_a_nr, True)
    l["55"] = max(ZERO, l["52"] - l["53"] - l["54"])
    l["56"] = whole(l["55"] * Decimal("0.025"))
    l["58"] = l["56"] + l["57"]
    l["59"] = prorated_dependent_credit(filing_status=filing_status, federal_agi=l["25"], under_17=under_17_dependents, age_17_up=age_17_up_dependents,
                                        ratio=l["27"])
    l["61"] = max(ZERO, l["58"] - l["59"] - l["60"])
    l["63c"] = l["63a"] + l["63b"]
    l["66"] = total(l, "62", "63c", "64", "65")
    return _finish(name, l, tax="61", paid="66", due="67", over="68", forward="69", balance="70", gifts=("71", "81"), penalty="83", other="85",
                   refund="86", owed="87")


@sheet("AZ", "Arizona Form 140 Schedule A", "1 medical expenses; 2 medical allowed federally; 5 mortgage certificate interest; 6 gifts claimed as an arizona credit; "
       "8 deductions for income not taxed by arizona; 11 federal itemized deductions; 21a state income taxes before the limit; "
       "22a part claimed as an arizona credit; 26a state income taxes claimed federally", married_filing_separately=False)
def compute_schedule_a(l, married_filing_separately):
    """The page 2 worksheet lines 1A, 2A and 6A are entered here as 21a, 22a and 26a."""
    require_state_package("AZ")
    work = {n: l.pop("2" + n) for n in ("1a", "2a", "6a")}
    l.update(work)
    if l["2a"] > l["1a"]:
        raise refuse('State AZ 140Py', '2A', "Arizona Schedule A worksheet line 2A cannot be more than line 1A.", "Arizona Schedule A worksheet line 2A cannot be more than line 1A.")
    l["3a"] = l["1a"] - l["2a"]
    l["4a"] = Decimal(20000 if married_filing_separately else 40000)
    l["5a"] = min(l["3a"], l["4a"])
    if l["6a"] > l["1a"]:
        raise refuse('State AZ 140Py', '6A', "Arizona Schedule A worksheet line 6A cannot be more than line 1A.", "Arizona Schedule A worksheet line 6A cannot be more than line 1A.")
    l["7"] = l["7a"] = max(ZERO, l["6a"] - l["5a"])
    l["3"], l["4"] = max(ZERO, l["1"] - l["2"]), max(ZERO, l["2"] - l["1"])
    l["9"] = l["12"] = l["3"] + l["5"]
    l["10"] = l["14"] = total(l, "4", "6", "7", "8")
    l["13"] = l["11"] + l["12"]
    l["15"] = max(ZERO, l["13"] - l["14"])
