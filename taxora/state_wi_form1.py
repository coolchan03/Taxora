"""Wisconsin 2025 Form 1 (full-year resident).

Sources (pinned in data/wi-2025-sources-sha256.json): 2025-Form1.pdf and 2025-Form1-Inst.pdf. Whole dollars ("NO CENTS").
Data: data/wi-2025-standard-deduction.json is the printed 2025 Standard Deduction Table (pages 35-37).
  3 = 1 + 2; 5 = 3 + 4; 7 = 5 - 6; 8 = table on line 7; 9 = 7 - 8 (not below zero); 10a = $700 per exemption,
  10b = $250 per 65-or-older filer; 11 = 9 - 10c (not below zero).
  12: under $100,000 the Tax Table (rows of $100, tax at the row midpoint; rows 0-20, 20-40, 40-100 and 100-200 as
  printed), at $100,000 or more the Tax Computation Worksheet. The rates 3.50/4.40/5.30/7.65% and breakpoints
  reproduce every printed table row (checked 2026-12-22 against the pinned booklet).
  13 itemized deduction credit = 5% x (federal medical + interest + charity + casualty - line 8), if positive.
  18 married couple credit = 3% x the smaller spouse's qualified earned income, up to $16,000 ($480), joint only.
  22 = 12 - (13..20), not below zero; 25 = 33% of the federal retirement plan penalty; 27 = 22 + 23 + 24 + 25 + 26.
  8 for a dependent = the smaller of the table amount and earned income + $450 (at least $1,350).
  14, 16, 20 and 30: see state_wi_schedules. 15 = 50% of blind worker transportation expenses. 17 is never used on Form 1.
  37 = 28 through 36; 39 = 37 - 38; 40 = 39 - 27, less underpayment interest; 41 = 40 - 42; 43 = 27 - 39; 45 = 43 + 44.
Refused: part-year and nonresident (Form 1NPR), unreviewed input, unknown status, credit or exemption counts above the people
entered, married couple credit unless joint, any credit on lines 13-20 or 30-35 with the $24,000 retirement subtraction (SB 16),
school property tax credit with the veterans credit.
Entered, not computed: Schedule I total, Schedule CR credits, use tax, donations, other penalties, farmland, homestead (Schedule H
is its own workpaper), repayment and veterans credits, Schedule U interest (unless Schedule U is given as
schedule_u, state_wi_schedule_u).
"""
import json
from decimal import Decimal
from pathlib import Path

from taxora import state_wi_schedules as sch
from taxora.release_scope import require_state_package
from taxora._state_lines import count as _count
from taxora.whole_dollars import ZERO, amount, check_common, signed, whole

STATUSES = ("single", "hoh", "mfj", "mfs")
# status: (top of 3.50%, top of 4.40%, top of 5.30%) and the worksheet subtraction amounts
BRACKETS = {"single": (14680, 50480, 323290), "mfj": (19580, 67300, 431060), "mfs": (9790, 33650, 215530)}
ENTRY_TABLES = {
    "additions": sch.AD, "subtractions": sch.SB, "other_states": sch.OTHER_STATES, "child_care": sch.CHILD_CARE, "school_property": sch.SCHOOL,
    "earned_income_credit": sch.EIC, "married_couple": sch.SPOUSES, "itemized": sch.ITEMIZED,
}
ENTRY_CAPTIONS = {
    "additions": "Line 4: Schedule AD additions", "subtractions": "Line 6: Schedule SB subtractions", "itemized": "Schedule 1: itemized deduction credit",
    "married_couple": "Schedule 2: married couple credit", "child_care": "Line 14: Schedule WI-2441", "school_property": "Line 16: school property tax credit",
    "other_states": "Line 20: Schedule OS", "earned_income_credit": "Line 30: earned income credit", "schedule_i": "Line 2: Schedule I adjustments",
    "exemptions": "Line 10a: exemptions", "age_65_filers": "Line 10b: filers 65 or older", "blind_worker_expenses": "Line 15: qualifying expenses",
    "schedule_cr_nonrefundable": "Line 19: Schedule CR line 34", "retirement_penalty": "Line 25: federal retirement plan penalty",
    "farmland_schedule_fc": "Line 31a: Schedule FC", "farmland_schedule_fca": "Line 31b: Schedule FC-A", "repayment_credit": "Line 32: repayment credit",
    "homestead_credit": "Line 33: Schedule H line 19", "veterans_property_tax_credit": "Line 34: veterans property tax credit",
    "schedule_cr_refundable": "Line 35: Schedule CR line 40", "previously_paid": "Line 36: amended, previously paid",
    "previously_refunded": "Line 38: amended, previously refunded", "applied_to_next_year": "Line 42: applied to 2026 estimated tax",
    "underpayment_interest": "Line 44: Schedule U interest", "earned_income": "Your earned income, if claimed as a dependent",
    "separate_household": "Married filing as head of household",
}
_TABLE = Path(__file__).resolve().parent.parent / "data" / "wi-2025-standard-deduction.json"


def standard_deduction(filing_status, wisconsin_income):
    require_state_package("WI")
    if filing_status not in STATUSES:
        raise ValueError("Wisconsin Form 1 filing status must be one of " + ", ".join(STATUSES) + ".")
    income = max(ZERO, signed(wisconsin_income))
    column = {"single": 2, "mfj": 3, "mfs": 4, "hoh": 5}[filing_status]
    for row in json.loads(_TABLE.read_text(encoding="utf-8"))["rows"]:
        if row[0] <= income < row[1]:
            return Decimal(row[column])
    return ZERO


def tax(filing_status, taxable_income):
    """Line 12."""
    require_state_package("WI")
    if filing_status not in STATUSES:
        raise ValueError("Wisconsin Form 1 filing status must be one of " + ", ".join(STATUSES) + ".")
    t = amount("Wisconsin Form 1", "line 11", taxable_income)
    a, b, c = BRACKETS["single" if filing_status == "hoh" else filing_status]
    if t < 100000:
        if t < 100:
            return Decimal(0 if t < 20 else 1 if t < 40 else 2)
        t = Decimal(150) if t < 200 else t // 100 * 100 + 50
    low, mid = Decimal(a), Decimal(b - a)
    parts = min(t, low) * Decimal("0.035")
    parts += min(max(ZERO, t - a), mid) * Decimal("0.044")
    parts += min(max(ZERO, t - b), Decimal(c - b)) * Decimal("0.053")
    parts += max(ZERO, t - c) * Decimal("0.0765")
    return whole(parts)


def dependent_deduction(table_amount, earned_income):
    """The standard deduction worksheet for a person claimed as a dependent."""
    require_state_package("WI")
    return min(table_amount, max(Decimal(1350), amount("Wisconsin", "earned income", earned_income) + 450))


def schedule_1(prefix, value, standard):
    """Schedule 1 lines 1-9 (itemized deduction credit). `value` is the record of four amounts."""
    require_state_package("WI")
    s = {str(i): amount(prefix, f"Schedule 1 line {i}", value.get(k) or "0")
         for i, k in enumerate(("medical", "interest", "charity", "casualty"), 1)}
    s["5"], s["6"] = sum(s.values(), ZERO), standard
    s["7"] = max(ZERO, s["5"] - s["6"])
    s["9"] = whole(s["7"] * Decimal("0.05"))
    return s


def schedule_2(prefix, joint, value):
    """Schedule 2 lines 1-8 (married couple credit). `value` is the record of both spouses' amounts."""
    require_state_package("WI")
    if not joint:
        raise ValueError(f"{prefix} Schedule 2 needs a joint return and both spouses' qualified earned income.")
    s = {}
    for c, who in (("a", ""), ("b", "spouse_")):
        s["1" + c] = amount(prefix, "Schedule 2 line 1", value.get(who + "wages") or "0")
        s["2" + c] = signed(value.get(who + "business") or "0")
        s["3" + c] = s["1" + c] + s["2" + c]
        s["4" + c] = amount(prefix, "Schedule 2 line 4", value.get(who + "adjustments") or "0")
        s["5" + c] = max(ZERO, s["3" + c] - s["4" + c])
    s["6"] = min(s["5a"], s["5b"], Decimal(16000))
    s["8"] = whole(s["6"] * Decimal("0.03"))
    return s


def compute_form1(*, filing_status, federal_agi, exemptions, schedule_i="0", additions="0", subtractions="0",
                  age_65_filers=0, itemized=None, itemized_medical="0", itemized_interest="0", itemized_charity="0",
                  itemized_casualty="0", married_couple=None, spouse_earned_income=None, child_care=None,
                  blind_worker_expenses="0", school_property=None, separate_household=False, schedule_cr_nonrefundable="0",
                  other_states=(), other_nonrefundable_credits="0", use_tax=None,
                  donations="0", retirement_penalty="0", other_penalties="0", withholding="0", estimated_payments="0",
                  earned_income_credit=None, farmland_schedule_fc="0", farmland_schedule_fca="0", repayment_credit="0",
                  homestead_credit="0", veterans_property_tax_credit="0", schedule_cr_refundable="0", previously_paid="0",
                  previously_refunded="0", other_refundable="0", applied_to_next_year="0", underpayment_interest="0",
                  claimed_as_dependent=False, earned_income="0", part_year_or_nonresident=False, schedule_u=None, reviewed=False):
    require_state_package("WI")
    p = "Wisconsin Form 1"
    check_common(p, reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    if use_tax is None:
        raise ValueError("Wisconsin Form 1 line 23 use tax must be entered (enter 0 when none is owed).")
    joint, people = filing_status == "mfj", 2 if filing_status == "mfj" else 1
    n = _count(p, "exemptions", exemptions)
    old = _count(p, "65 or older filers", age_65_filers, people)
    if old > n:
        raise ValueError("Wisconsin Form 1 line 10b needs a line 10a exemption for each 65 or older filer.")
    a = lambda label, v: amount(p, label, v)
    ad, sb = {}, {}
    l = {"1": signed(federal_agi), "2": signed(schedule_i)}
    l["3"] = l["1"] + l["2"]
    l["4"] = sch.income_schedule(p, "AD", additions, ad)
    l["6"] = sch.income_schedule(p, "SB", subtractions, sb)
    l["5"] = l["3"] + l["4"]
    l["7"] = l["5"] - l["6"]
    l["8"] = standard_deduction(filing_status, str(l["7"]))
    if claimed_as_dependent:
        l["8"] = dependent_deduction(l["8"], earned_income)
    l["9"] = max(ZERO, l["7"] - l["8"])
    l["10a"], l["10b"] = Decimal(700 * n), Decimal(250 * old)
    l["10c"] = l["10a"] + l["10b"]
    l["11"] = max(ZERO, l["9"] - l["10c"])
    l["12"] = tax(filing_status, str(l["11"]))
    one = schedule_1(p, itemized or {"medical": itemized_medical, "interest": itemized_interest, "charity": itemized_charity,
                                     "casualty": itemized_casualty}, l["8"])
    l["13"] = one["9"]
    two, care, osc = {}, {}, {}
    if married_couple:
        two = schedule_2(p, joint, married_couple)
    elif spouse_earned_income is not None:
        if len(spouse_earned_income) != 2:
            raise ValueError("Wisconsin Schedule 2 needs a joint return and both spouses' qualified earned income.")
        two = schedule_2(p, joint, {"wages": spouse_earned_income[0], "spouse_wages": spouse_earned_income[1]})
    if child_care:
        care = sch.child_care(p, joint, **child_care)
    l["14"], l["15"] = care.get("14", ZERO), whole(a("line 15", blind_worker_expenses) / 2)
    l["34"] = a("line 34", veterans_property_tax_credit)
    l["16a"] = l["16b"] = school = ZERO
    if school_property:
        if l["34"]:
            raise ValueError(f"{p} lines 16 and 34: the school property and veterans property tax credits cannot both be claimed.")
        l["16a"], l["16b"], school = sch.school_property(p, filing_status == "mfs" or separate_household, **school_property)
        l["16b"] = school - l["16a"]
    l["18"], l["19"] = two.get("8", ZERO), a("line 19", schedule_cr_nonrefundable)
    before = l["13"] + l["14"] + l["15"] + school + l["18"] + l["19"]
    if other_states:
        osc = sch.other_state_tax(p, other_states, l["7"], l["12"] - before)
    l["20"] = osc.get("41", ZERO)
    l["21"] = before + l["20"] + a("lines 14-20", other_nonrefundable_credits)
    l["22"] = max(ZERO, l["12"] - l["21"])
    l["23"], l["24"] = a("line 23", use_tax), a("line 24", donations)
    l["25"] = whole(a("line 25", retirement_penalty) * Decimal("0.33"))
    l["26"] = a("line 26", other_penalties)
    l["27"] = sum((l[str(i)] for i in range(22, 27)), ZERO)
    l["28"], l["29"] = a("line 28", withholding), a("line 29", estimated_payments)
    l["30"] = ZERO
    if earned_income_credit:
        l["30-rate"], l["30"] = sch.earned_income_credit(p, **earned_income_credit)
        l["30-federal"] = a("line 30", earned_income_credit.get("federal_credit") or "0")
    for line, v in (("31a", farmland_schedule_fc), ("31b", farmland_schedule_fca), ("32", repayment_credit), ("33", homestead_credit),
                    ("35", schedule_cr_refundable), ("36", previously_paid), ("38", previously_refunded)):
        l[line] = a("line " + line, v)
    if l["33"] and (l["34"] or l["31a"] or l["31b"]):
        raise ValueError(f"{p} line 33 homestead credit cannot be claimed with the farmland or veterans property tax credit.")
    refundable = sum((l[k] for k in ("30", "31a", "31b", "32", "33", "34", "35")), ZERO) + a("lines 30-35", other_refundable)
    if sb.get("16") and (l["21"] or refundable):
        raise ValueError(f"{p}: the retirement income subtraction on Schedule SB line 16 is not allowed with any credit on lines "
                         "13-20 or 30-35.")
    l["37"] = l["28"] + l["29"] + refundable + l["36"]
    l["39"] = l["37"] - l["38"]
    if schedule_u is not None:
        from taxora.state_wi_schedule_u import compute_schedule_u
        given = dict(schedule_u)
        if a("line 44", underpayment_interest) or {"net_tax", "refundable_credits", "withholding"} & set(given):
            raise ValueError(f"{p}: Schedule U takes lines 1, 2 and 5 from Form 1 and fills line 44; clear the typed interest.")
        l["schedule_u"] = compute_schedule_u(net_tax=str(l["22"]), refundable_credits=str(refundable),
                                             withholding=str(l["28"]), **given)
        underpayment_interest = str(l["schedule_u"]["interest"])
    sch.settle(p, l, "27", "39", ("40", "41", "42", "43", "44", "45"), applied_to_next_year, underpayment_interest)
    sch.typed(l, "15", "16", "25", blind_worker_expenses, school_property, retirement_penalty)
    for name, found in (("schedule_ad", ad), ("schedule_sb", sb), ("schedule_os", osc), ("schedule_wi2441", care)):
        if found:
            l[name] = found
    if one["5"]:
        l.update({"s1-" + k: v for k, v in one.items()})
    l.update({"s2-" + k: v for k, v in two.items()})
    return l


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "Column A"), ("b", "Column B"), ("c", "Column C"), ("d", "Column D"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "schedule_u": _record(
    ("prior_year_tax", "Schedule U line 7: 2024 tax (blank when not used)"), ("farmer", "Farmer or fisher", "bool"),
    ("short_method", "Part II, short method", _record(("estimated_payments", "Estimated tax paid"), ("days_paid_early", "Days the underpayment was paid before April 15, 2026", "count"))),
    ("regular_method", "Part III, regular method", _record(
        ("estimated_payments", "Line 17: estimated tax paid", _COLS4), ("withheld", "Line 18: tax actually withheld", _COLS4),
        ("late_payments", "Payments after January 15, 2026", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))), ("balance_paid", "Date the balance was paid (YYYY-MM-DD)"),
        ("annualized_line16", "Line 16 from Part IV (annualized)", _COLS4))))}
