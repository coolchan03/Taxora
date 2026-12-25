"""Wisconsin 2025 Form 1NPR (nonresident and part-year resident), Schedules 1, 2 and M.

Sources (pinned in data/wi-2025-sources-sha256.json): 2025-Form1NPR.pdf, 2025-Form1NPR-Inst.pdf, Schedule M, Schedule OS.
  16 = 1-15 and 29 = 17-28 in each column; 30 = 16b - 29b and 31 = 16a - 29a (not below zero); 32 = 30 / 31 to four places, 1.0000
  when either is zero or 30 is larger; 33 = the larger of 30 and 31, zero when 30 is zero; 34c = table on line 31;
  38 = tax on 37; 39 = 38 x 32; 40 = Schedule 1 credit x 32; 43c = school property credit x 32; 45 = 39 - 44.
  52 = 46 - 51; 55 = 33% of the federal penalty; 57 = 52-56; 67 = 58-66; 69 = 67 - 68; 70 = 69 - 57; 73 = 57 - 69.
  15b = Schedule M line 34 and 28b = Schedule M line 84 when their lines are entered.
Refused: unreviewed input, the school property or other-state credit for a nonresident, lines 47, 60, 61 and 63 unless one spouse on a joint return
is a full-year resident, any credit with the $24,000 retirement subtraction (Schedule M line 50).
Entered, not computed: working families credit, Schedule CR credits, use tax, donations, other penalties, farmland, homestead,
repayment and veterans credits, Schedule U interest. The preparer decides which income belongs in column B.
"""
from decimal import Decimal

from taxora import state_wi_schedules as sch
from taxora._state_lines import count, form_lines, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_wi_form1 import STATUSES, dependent_deduction, schedule_1, schedule_2, standard_deduction, tax
from .diagnostics import refuse

ZERO = Decimal(0)
_P = "Wisconsin Form 1NPR"
RESIDENCY = ("nonresident", "part-year")
_INCOME = ("1 Wages; 2 Taxable interest; 3 Ordinary dividends; {}5 Alimony received; 6 Business income (loss); 7 Capital gain (loss); "
           "8 Other gains (losses); 9 IRA distributions; 10 Pensions and annuities; 11 Rents, partnerships, S corporations, trusts; "
           "12 Farm income (loss); 13 Unemployment; {}{}")
_ADJUST = ("17 Educator expenses; 18 Reservists, performing artists, fee officials; 19 Health savings account; 20 Armed forces moving; "
           "21 Half of self-employment tax; 22 Self-employed plans; 23 Self-employed health insurance; 24 Early withdrawal penalty; "
           "25 Alimony paid; 26 IRA deduction; 27 Student loan interest; 28 Other adjustments")
ENTRY_CHOICES = {"residency": RESIDENCY}
ENTRY_TABLES = {
    "federal": form_lines(_INCOME.format("4 State tax refunds; ", "14 Social security; ", "15 Other income; ") + _ADJUST),
    "wisconsin": form_lines(_INCOME.format("", "", "15 Other income, if no Schedule M; ") + _ADJUST.replace(
        "28 Other adjustments", "28 Other adjustments, if no Schedule M")),
    "schedule_m_additions": sch.M_ADD, "schedule_m_subtractions": sch.M_SUB, "itemized": sch.ITEMIZED, "married_couple": sch.SPOUSES,
    "child_care": sch.CHILD_CARE, "school_property": sch.SCHOOL, "other_states": sch.OTHER_STATES, "earned_income_credit": sch.EIC,
}
ENTRY_CAPTIONS = {
    "federal": "Column A: federal amounts, lines 1-28", "wisconsin": "Column B: Wisconsin amounts, lines 1-28",
    "schedule_m_additions": "Line 15b: Schedule M additions", "schedule_m_subtractions": "Line 28b: Schedule M subtractions",
    "exemptions": "Line 36a: exemptions", "age_65_filers": "Line 36b: filers 65 or older", "itemized": "Schedule 1: itemized deduction credit",
    "married_couple": "Schedule 2: Wisconsin earned income", "child_care": "Line 41: Schedule WI-2441",
    "blind_worker_expenses": "Line 42: qualifying expenses", "school_property": "Line 43: school property tax credit",
    "separate_household": "Married filing as head of household", "full_year_spouse": "One spouse is a full-year resident (joint return)",
    "working_families_credit": "Line 47: working families credit", "schedule_cr_nonrefundable": "Line 49: Schedule CR line 34",
    "other_states": "Line 50: Schedule OS", "use_tax": "Line 53: sales and use tax", "donations": "Line 54: donations",
    "retirement_penalty": "Line 55: federal retirement plan penalty", "other_penalties": "Line 56: other penalties",
    "withholding": "Line 58: tax withheld", "estimated_payments": "Line 59: estimated tax", "earned_income_credit": "Line 60: earned income credit",
    "farmland_schedule_fc": "Line 61a: Schedule FC", "farmland_schedule_fca": "Line 61b: Schedule FC-A", "repayment_credit": "Line 62: repayment credit",
    "homestead_credit": "Line 63: homestead credit", "veterans_property_tax_credit": "Line 64: veterans property tax credit",
    "schedule_cr_refundable": "Line 65: Schedule CR line 40", "previously_paid": "Line 66: amended, previously paid",
    "previously_refunded": "Line 68: amended, previously refunded", "applied_to_next_year": "Line 72: applied to 2026 estimated tax",
    "underpayment_interest": "Line 74: Schedule U interest", "nonresident_alien": "Line 34b: alien, no standard deduction",
    "earned_income": "Your earned income, if claimed as a dependent",
}
_LOSS = ("6", "7", "8", "11", "12", "15")


def _column(value, suffix, blocked, l):
    for line, v in value.items():
        line = str(line).lower().removeprefix("line").strip(" _")
        if not line.isdigit() or not 1 <= int(line) <= 28 or int(line) == 16 or line in blocked:
            raise refuse('State WI Form1Npr', 'see message', f"{_P} column {suffix.upper()} has no line {line}.", f"{_P} column {suffix.upper()} has no line {line}.")
        l[line + suffix] = signed(v) if line in _LOSS else nonneg(_P, f"line {line}{suffix}", v)
    return None


def compute_form1npr(*, filing_status, residency, federal, wisconsin, exemptions, age_65_filers=0, schedule_m_additions=None,
                     schedule_m_subtractions=None, claimed_as_dependent=False, earned_income="0", nonresident_alien=False, itemized=None,
                     married_couple=None, child_care=None, blind_worker_expenses="0", school_property=None, separate_household=False,
                     full_year_spouse=False, working_families_credit="0", schedule_cr_nonrefundable="0", other_states=(), use_tax=None,
                     donations="0", retirement_penalty="0", other_penalties="0", withholding="0", estimated_payments="0",
                     earned_income_credit=None, farmland_schedule_fc="0", farmland_schedule_fca="0", repayment_credit="0",
                     homestead_credit="0", veterans_property_tax_credit="0", schedule_cr_refundable="0", previously_paid="0",
                     previously_refunded="0", applied_to_next_year="0", underpayment_interest="0", reviewed=False):
    require_state_package("WI")
    if not reviewed:
        raise refuse('State WI Form1Npr', 'n/a', f"{_P} input must be reviewed.", f"{_P} input must be reviewed.")
    status(_P, filing_status, STATUSES)
    status(f"{_P} residency:", residency, RESIDENCY)
    if use_tax is None:
        raise refuse('State WI Form1Npr', '53', f"{_P} line 53 use tax must be entered (enter 0 when none is owed).", f"{_P} line 53 use tax must be entered (enter 0 when none is owed).")
    joint = filing_status == "mfj"
    if full_year_spouse and not joint:
        raise refuse('State WI Form1Npr', 'n/a', f"{_P}: a full-year resident spouse applies only to a joint return.", f"{_P}: a full-year resident spouse applies only to a joint return.")
    a = lambda line, v: nonneg(_P, "line " + line, v)
    l, m = {}, {}
    _column(federal, "a", (), l)
    _column(wisconsin, "b", ("4", "14"), l)
    for line, which, given, name in (("15b", "M-ADD", schedule_m_additions, "additions"), ("28b", "M-SUB", schedule_m_subtractions, "subtractions")):
        if given:
            if line in l:
                raise refuse('State WI Form1Npr', 'see message', f"{_P} line {line}: enter the Schedule M {name} or the amount, not both.", f"{_P} line {line}: enter the Schedule M {name} or the amount, not both.")
            l[line] = sch.income_schedule(_P, which, given, m)
    for c in "ab":
        l["16" + c] = sum((v for k, v in l.items() if k.endswith(c) and int(k[:-1]) < 16), ZERO)
        l["29" + c] = sum((v for k, v in l.items() if k.endswith(c) and 17 <= int(k[:-1]) <= 28), ZERO)
    l["30"], l["31"] = max(ZERO, l["16b"] - l["29b"]), max(ZERO, l["16a"] - l["29a"])
    l["32"] = sch.ratio(l["30"], l["31"]) if l["30"] and l["31"] else sch.ONE
    l["33"] = max(l["30"], l["31"]) if l["30"] else ZERO
    l["34c"] = ZERO if nonresident_alien else standard_deduction(filing_status, str(l["31"]))
    if claimed_as_dependent and not nonresident_alien:
        l["34c"] = dependent_deduction(l["34c"], earned_income)
    l["35"] = max(ZERO, l["33"] - l["34c"])
    n, old = count(_P, "exemptions", exemptions), count(_P, "65 or older filers", age_65_filers, 2 if joint else 1)
    if old > n:
        raise refuse('State WI Form1Npr', '36b', f"{_P} line 36b needs a line 36a exemption for each 65 or older filer.", f"{_P} line 36b needs a line 36a exemption for each 65 or older filer.")
    l["36a"], l["36b"] = Decimal(700 * n), Decimal(250 * old)
    l["36c"] = l["36a"] + l["36b"]
    l["37"] = max(ZERO, l["35"] - l["36c"])
    l["38"] = tax(filing_status, str(l["37"]))
    l["39"] = whole(l["38"] * l["32"])
    if itemized:
        one = schedule_1(_P, itemized, l["34c"])
        one["10"], one["11"] = l["32"], whole(one["9"] * l["32"])
        l.update({"s1-" + k: v for k, v in one.items()})
    l["40"] = l.get("s1-11", ZERO)
    care = sch.child_care(_P, joint, **child_care) if child_care else {}
    l["41"], l["42"] = care.get("14", ZERO), whole(a("42", blind_worker_expenses) / 2)
    l["64"] = a("64", veterans_property_tax_credit)
    l["43c"] = ZERO
    if school_property:
        if residency == "nonresident" and not full_year_spouse:
            raise refuse('State WI Form1Npr', '43', f"{_P} line 43: a nonresident is not eligible for the school property tax credit.", f"{_P} line 43: a nonresident is not eligible for the school property tax credit.")
        if l["64"]:
            raise refuse('State WI Form1Npr', '43', f"{_P} lines 43 and 64: the school property and veterans property tax credits cannot both be claimed.", f"{_P} lines 43 and 64: the school property and veterans property tax credits cannot both be claimed.")
        l["43a"], _, both = sch.school_property(_P, filing_status == "mfs" or separate_household, **school_property)
        l["43b"], l["43c"] = both - l["43a"], whole(both * l["32"])
    l["44"] = l["40"] + l["41"] + l["42"] + l["43c"]
    l["45"] = l["46"] = max(ZERO, l["39"] - l["44"])
    l["47"], l["49"] = a("47", working_families_credit), a("49", schedule_cr_nonrefundable)
    l["48"] = ZERO
    if married_couple:
        two = schedule_2(_P, joint, married_couple)
        l["48"] = two["8"]
        l.update({"s2-" + k: v for k, v in two.items()})
    if other_states and residency == "nonresident" and not full_year_spouse:
        raise refuse('State WI Form1Npr', '50', f"{_P} line 50: a nonresident cannot claim credit for tax paid to another state.", f"{_P} line 50: a nonresident cannot claim credit for tax paid to another state.")
    osc = sch.other_state_tax(_P, other_states, l["30"], l["46"] - l["47"] - l["48"] - l["49"]) if other_states else {}
    l["50"] = osc.get("41", ZERO)
    l["51"] = l["47"] + l["48"] + l["49"] + l["50"]
    l["52"] = max(ZERO, l["46"] - l["51"])
    l["53"], l["54"], l["56"] = a("53", use_tax), a("54", donations), a("56", other_penalties)
    l["55"] = whole(a("55", retirement_penalty) * Decimal("0.33"))
    l["57"] = sum((l[str(i)] for i in range(52, 57)), ZERO)
    l["58"], l["59"], l["60"] = a("58", withholding), a("59", estimated_payments), ZERO
    if earned_income_credit:
        l["60-rate"], l["60"] = sch.earned_income_credit(_P, **earned_income_credit)
        l["60-federal"] = a("60", earned_income_credit.get("federal_credit") or "0")
    for line, v in (("61a", farmland_schedule_fc), ("61b", farmland_schedule_fca), ("62", repayment_credit), ("63", homestead_credit),
                    ("65", schedule_cr_refundable), ("66", previously_paid), ("68", previously_refunded)):
        l[line] = a(line, v)
    if not full_year_spouse and any(l[k] for k in ("47", "60", "61a", "61b", "63")):
        raise refuse('State WI Form1Npr', '47', f"{_P} lines 47, 60, 61 and 63 are only for a joint return with a full-year resident spouse.", f"{_P} lines 47, 60, 61 and 63 are only for a joint return with a full-year resident spouse.")
    credits = sum((l[k] for k in ("60", "61a", "61b", "62", "63", "64", "65")), ZERO)
    if m.get("50") and (l["44"] or l["51"] or credits):
        raise refuse('State WI Form1Npr', '50', f"{_P}: the retirement income subtraction on Schedule M line 50 is not allowed with any credit.", f"{_P}: the retirement income subtraction on Schedule M line 50 is not allowed with any credit.")
    l["67"] = l["58"] + l["59"] + credits + l["66"]
    l["69"] = l["67"] - l["68"]
    sch.settle(_P, l, "57", "69", ("70", "71", "72", "73", "74", "75"), applied_to_next_year, underpayment_interest)
    sch.typed(l, "42", "43", "55", blind_worker_expenses, school_property, retirement_penalty)
    l["32-digits"] = l["32"] * 10000                         # one digit a box; the point is printed
    if "s1-10" in l:
        l["s1-10-digits"] = l["32-digits"]
    for name, found in (("schedule_m", m), ("schedule_os", osc), ("schedule_wi2441", care)):
        if found:
            l[name] = found
    return l
