"""Iowa 2025 IA 1040 with Schedule 1, IA 126 (nonresidents and part-year residents) and IA 130.

Sources (pinned in data/ia-2025-sources-sha256.json): IA 1040 (41-001, media/4400), 2025 expanded instructions
(media/4435) and the 2025 Income Tax Reduction Worksheet 41-146 (media/4387).
  Step 3: $40 per personal credit (2 for joint or HOH), $20 per age-65/blind box, $40 per dependent.
  4 = 2 + 3, floored at zero for tax; 5 = 3.8% of line 4, or the alternate tax (all but single: 4.3% of worksheet
  line 1g less $13,500, $32,000 when 65 or older; married separate prorated to the nearest tenth of a percent).
  Low-income exemption (instructions, Line 4): single not claimed $9,000 ($24,000 at 65); claimed dependent: line 4
  under $5,000; separate: own total $9,000 and combined $13,500; others $13,500 ($32,000 at 65), not a dependent.
  Worksheet line 1g = line 4 + deduction (line 1d, limited to line 1c) + 1f + 1e + NOL carryover + lump sum.
  9 = 25% of up to $2,000 per dependent of tuition and textbooks; 11 = 8 + 9 + 10; 12 = 7 - 11, not below zero,
  then worksheet 41-146 for single non-dependents; 14, 16, 18 = balances; 19 = 18 x surtax rate; 20 = 18 + 19;
  22 = 20 + 21; 25 = 15% of the federal EITC; 30 = 23..29; 31a/34 = difference; 37 = 34 + 35 + 36.
  Rounding: under 50 cents drops.
  3 = Schedule 1 line 21; 13 = IA 126 line 34; 15 = all IA 130s, not over line 14; 19 = the 41-027 rate for the county and district.
  Volunteer credit: $250 x months / 12.
Refused: unreviewed input, unknown status, surtax or an IA 130 for a nonresident, IA 126 entries for a resident, negative amounts other than lines 1a,
1c, 2 and 3, a surtax rate outside 0-20%, line 33 above line 31a, penalties with an overpayment.
Entered, not computed: 6 (25% of the federal Form 4972 tax), 17, 21, 23, 24, 26, 27, 29, 35 (unless the IA 2210 is given as ia2210, state_ia_2210), 36, lump sum, and the amounts of the schedules
(see taxora/state_ia_schedules.py). A typed line 3 and a typed surtax percent stay possible.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import state_ia_schedules as sch
from taxora._state_lines import ZERO, count, nonneg, signed, status, whole
from taxora.entry_state_tables import values
from taxora.money import money
from taxora.release_scope import require_state_package

_P = "Iowa IA 1040"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
RATE = Decimal("0.038")

RESIDENCY = ("resident", "part-year", "nonresident")
ENTRY_CHOICES = {"residency": RESIDENCY}
ENTRY_TABLES = {
    "tuition_expenses": values("Tuition and textbook expense, one row per dependent"), "additions": sch.ADDITIONS, "subtractions": sch.SUBTRACTIONS,
    "deductions": sch.DEDUCTIONS, "iowa_income": sch.IOWA_INCOME, "all_adjustments": sch.ADJUSTMENTS, "iowa_adjustments": sch.ADJUSTMENTS,
    "other_states": sch.OTHER_STATES,
}
ENTRY_CAPTIONS = {
    "federal_total_income": "Line 1a: federal total income", "federal_agi": "Line 1c: federal adjusted gross income",
    "deduction_1d": "Line 1d: standard or itemized deduction", "qbi_1e": "Line 1e: qualified business income deduction",
    "senior_1f": "Line 1f: enhanced deduction for seniors", "federal_taxable_income": "Line 2: federal taxable income",
    "modifications": "Line 3: net modifications, if no Schedule 1 entries", "additions": "Schedule 1 column A: additions",
    "subtractions": "Schedule 1 column B: subtractions", "deductions": "Schedule 1 lines 14-19: deductions",
    "nol_carryover": "NOL carryover for the income tests, if not on Schedule 1", "lump_sum_income": "Form 4972 lump-sum income",
    "aged_65": "You or your spouse is 65 or older", "age_blind_boxes": "Step 3b: age 65 and blind boxes checked", "dependents": "Step 3c: dependents",
    "claimed_as_dependent": "Someone can claim you", "spouse_line4": "Separate filers: spouse's line 4", "spouse_total": "Separate filers: spouse's income for the tests",
    "lump_sum_tax": "Line 6: 25% of federal Form 4972 tax", "tuition_expenses": "Line 9: K-12 tuition and textbooks",
    "volunteer_months": "Line 10: months as a volunteer (one person)", "volunteer_credit": "Line 10: volunteer credit, other amounts",
    "iowa_income": "IA 126 lines 1-12: Iowa income", "all_adjustments": "IA 126 column A: all-source adjustments",
    "iowa_adjustments": "IA 126 column B: Iowa adjustments", "spouse_iowa_net": "Separate filers: spouse's IA 126 line 27",
    "other_states": "Line 15: IA 130, one column per jurisdiction", "other_credits": "Line 17: IA 148 nonrefundable credits",
    "county": "Line 19: Iowa county", "school_district": "Line 19: school district name or number", "surtax_percent": "Line 19: surtax percent, if no district",
    "contributions": "Line 21: contributions", "fuel_credit": "Line 23: IA 4136", "child_care_credit": "Line 24: child care or early childhood credit",
    "federal_eitc": "Line 25: federal earned income credit", "other_refundable": "Line 26: IA 148 refundable credits",
    "composite_credit": "Line 27: Schedule CC", "withholding": "Line 28: Iowa tax withheld", "estimated_payments": "Line 29: estimated and other payments",
    "apply_to_estimates": "Line 33: applied to 2026", "estimate_penalty": "Line 35: IA 2210 penalty", "penalty": "Line 36a: penalty",
    "penalty_interest": "Line 36b: interest",
}


def tuition_credit(expenses=()):
    require_state_package("IA")
    spent = [nonneg(_P, "tuition expense", e) for e in expenses]
    return whole(sum((min(e, Decimal(2000)) for e in spent), ZERO) * Decimal("0.25"))


def compute_ia1040(*, filing_status, residency="resident", federal_total_income="", federal_agi, federal_taxable_income, deduction_1d="0", qbi_1e="0",
                   senior_1f="0", additions=None, subtractions=None, deductions=None, modifications="0", nol_carryover="0", lump_sum_income="0", aged_65=False,
                   age_blind_boxes=0, dependents=0, claimed_as_dependent=False, spouse_line4="0", spouse_total="0",
                   lump_sum_tax="0", tuition_expenses=(), volunteer_months=0, volunteer_credit="0",
                   iowa_income=None, all_adjustments=None, iowa_adjustments=None, spouse_iowa_net="0", other_states=None,
                   other_credits="0", county="", school_district="", surtax_percent="0", contributions="0", fuel_credit="0", child_care_credit="0",
                   federal_eitc="0", other_refundable="0", composite_credit="0", withholding="0",
                   estimated_payments="0", apply_to_estimates="0", estimate_penalty="0", penalty="0",
                   penalty_interest="0", ia2210=None, reviewed=False):
    require_state_package("IA")
    if not reviewed:
        raise ValueError(f"{_P} input must be reviewed.")
    status(_P, filing_status, STATUSES)
    status(f"{_P} residency:", residency, RESIDENCY)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    couple = filing_status == "mfj"
    l = {"1c": signed(federal_agi), "1d": n("1d", deduction_1d), "1e": n("1e", qbi_1e), "1f": n("1f", senior_1f),
         "2": signed(federal_taxable_income), "3": signed(modifications)}
    if str(federal_total_income or "").strip():
        l["1a"] = signed(federal_total_income)
        l["1b"] = l["1a"] - l["1c"]
    elif residency != "resident" or other_states:
        raise ValueError(f"{_P} line 1a federal total income is needed for the IA 126 and IA 130.")
    one = sch.schedule_1(_P, additions, subtractions, deductions)
    if additions or subtractions or deductions:
        if l["3"]:
            raise ValueError(f"{_P} line 3: enter Schedule 1 or the net amount, not both.")
        l["3"] = one["21"]
    l["4"] = max(ZERO, l["2"] + l["3"])
    total = l["4"] + min(l["1d"], max(ZERO, l["1c"])) + l["1f"] + l["1e"] + n("NOL", nol_carryover) + one.get("17", ZERO) \
        + n("lump sum", lump_sum_income)
    tax = whole(l["4"] * RATE)
    l["5"], l["alternate"], l["exempt"] = tax, False, False
    spouse4, spouse_g = n("spouse line 4", spouse_line4), n("spouse total", spouse_total)
    if filing_status == "single":
        exempt = l["4"] < 5000 if claimed_as_dependent else total <= (24000 if aged_65 else 9000)
    elif claimed_as_dependent:
        exempt = False
    elif filing_status == "mfs":
        exempt = total <= 9000 and total + spouse_g <= 13500
    else:
        exempt = total <= (32000 if aged_65 else 13500)
    if filing_status == "mfs":
        l["s2-3"] = spouse4
    if exempt:
        l["5"], l["exempt"] = ZERO, True
    elif filing_status != "single":
        limit = 32000 if aged_65 else 13500
        combined_g = total + (spouse_g if filing_status == "mfs" else 0)
        alternate = whole(max(ZERO, combined_g - limit) * Decimal("0.043"))
        regular = tax + (whole(spouse4 * RATE) if filing_status == "mfs" else 0)
        if alternate < regular:
            l["alternate"] = True
            if filing_status == "mfs":
                share = (total / combined_g).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
                l["5"] = whole(alternate * share)
            else:
                l["5"] = alternate
    l["6"] = n("6", lump_sum_tax)
    l["7"] = l["5"] + l["6"]
    people = 2 if filing_status in ("mfj", "hoh") else 1
    boxes = count(_P, "age/blind boxes", age_blind_boxes, 4 if couple else 2)
    kids = count(_P, "dependents", dependents)
    l.update({"s3a-n": Decimal(people), "s3b-n": Decimal(boxes), "s3c-n": Decimal(kids), "s3a": Decimal(40 * people), "s3b": Decimal(20 * boxes),
              "s3c": Decimal(40 * kids)})
    l["s3d"] = l["8"] = l["s3a"] + l["s3b"] + l["s3c"]
    l["9"] = tuition_credit(tuition_expenses)
    l["10"] = n("10", volunteer_credit) + whole(Decimal(250 * count(_P, "volunteer months", volunteer_months, 12)) / 12)
    l["11"] = l["8"] + l["9"] + l["10"]
    l["12"] = max(ZERO, l["7"] - l["11"])
    if filing_status == "single" and not claimed_as_dependent and not l["exempt"]:
        limit = max(ZERO, total - (24000 if aged_65 else 9000))
        l["reduced"], l["12"] = limit < l["12"], min(l["12"], limit)
    nested = {"schedule_1": one} if additions or subtractions or deductions else {}
    l["13"] = ZERO
    if residency != "resident":
        after = l["12"] if l.get("reduced") else max(ZERO, l["5"] - l["11"])
        nested["ia126"] = nr = sch.ia126(_P, iowa_income=iowa_income, all_adjustments=all_adjustments, iowa_adjustments=iowa_adjustments, one=one,
                                         total_income=l["1a"], tax=l["5"], credits=l["11"], tax_after_credits=after, lump_sum=l["6"],
                                         spouse_iowa=spouse_iowa_net if filing_status == "mfs" else "0")
        l["13"] = min(l["12"], nr["34"])
    elif iowa_income or all_adjustments or iowa_adjustments:
        raise ValueError(f"{_P}: the IA 126 is for nonresidents and part-year residents.")
    l["14"] = l["12"] - l["13"]
    if other_states and residency == "nonresident":
        raise ValueError(f"{_P} line 15: a nonresident cannot claim the out-of-state tax credit.")
    l["15"] = ZERO
    known = {} if residency == "part-year" else {"14": l.get("1a", ZERO), "15": one["13"] - one.get("10a", ZERO)}
    income = sum(known.values(), ZERO) if known else nested["ia126"]["13"]
    by_state = {}
    for line, columns in (other_states or {}).items():
        for c, v in columns.items():
            by_state.setdefault(c, {})[line] = v
    for i, row in enumerate((by_state[c] for c in sorted(by_state)), 1):
        nested["ia130" + ("" if i == 1 else f"_{i}")], credit = sch.ia130(_P, row, part_year=residency == "part-year", total_income=income, resident_lines=known,
                                                                                 balance=max(ZERO, l["14"] - l["6"]))
        l["15"] = min(l["14"], l["15"] + credit)
    l["16"] = l["14"] - l["15"]
    l["17"] = n("17", other_credits)
    l["18"] = max(ZERO, l["16"] - l["17"])
    rate = money(surtax_percent)
    if str(school_district).strip():
        if rate:
            raise ValueError(f"{_P} line 19: enter the school district or the percent, not both.")
        rate = sch.surtax_rate(_P, county, school_district)
    if rate and residency == "nonresident":
        raise ValueError(f"{_P} line 19: a nonresident does not owe the school district surtax.")
    if not 0 <= rate <= 20:
        raise ValueError(f"{_P} line 19 surtax percent must be 0 to 20.")
    l["19"] = whole(l["18"] * rate / 100)
    l["20"] = l["18"] + l["19"]
    l["21"] = n("21", contributions)
    l["22"] = l["20"] + l["21"]
    l["23"], l["24"] = n("23", fuel_credit), n("24", child_care_credit)
    l["25"] = whole(n("25 federal EITC", federal_eitc) * Decimal("0.15"))
    for line, value in (("26", other_refundable), ("27", composite_credit), ("28", withholding),
                        ("29", estimated_payments)):
        l[line] = n(line, value)
    l["30"] = sum((l[str(i)] for i in range(23, 30)), ZERO)
    l["31a"], l["34"] = max(ZERO, l["30"] - l["22"]), max(ZERO, l["22"] - l["30"])
    l["33"] = n("33", apply_to_estimates)
    if l["33"] > l["31a"]:
        raise ValueError(f"{_P} line 33 cannot exceed the line 31a overpayment.")
    l["32"] = l["31a"] - l["33"]
    l["35"], l["36a"], l["36b"] = n("35", estimate_penalty), n("36a", penalty), n("36b", penalty_interest)
    if ia2210 is not None:
        from taxora.state_ia_2210 import compute_ia2210
        given = {**ia2210}
        if set(given) & {"line1", "line2", "line5", "line29"}:
            raise ValueError("Iowa IA 2210 takes its tax, credits, withholding and estimates from this IA 1040.")
        if l["35"]:
            raise ValueError(f"{_P} line 35: enter the penalty or the IA 2210, not both.")
        nested["ia2210"] = form = compute_ia2210(line1=l["18"], line2=sum((l[str(i)] for i in range(23, 28)), ZERO),
                                                 line5=l["28"], line29=l["29"], **given)
        l["35"] = form["penalty"]
    l["36"] = l["36a"] + l["36b"]
    if l["31a"] and (l["35"] or l["36"]):
        raise ValueError(f"{_P} lines 35 and 36 with an overpayment are not supported.")
    l["37"] = l["34"] + l["35"] + l["36"]
    return {**l, **nested}


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS = _record(("a", "April 30, 2025"), ("b", "June 30, 2025"), ("c", "September 30, 2025"), ("d", "January 31, 2026"))
ENTRY_TABLES = {**ENTRY_TABLES, "ia2210": _record(
    ("prior_year_tax", "Line 7: 2024 tax less its credits (blank with no 2024 return)"),
    ("prior_year_agi", "2024 federal AGI plus Iowa net modifications"),
    ("married_filing_separately", "Married filing separately", "bool"),
    ("farmer", "Farmer or fisher (two-thirds of gross income)", "bool"),
    ("farmer_exempt", "Farmer or fisher who filed and paid by March 1 or paid the estimate by January 15", "bool"),
    ("farmer_paid_by_january_15", "IA 2210F line 7: withheld and paid by January 15, 2026 (blank: lines 28 and 29)"),
    ("farmer_payment_date", "IA 2210F line 9: date the rest was paid (YYYY-MM-DD)"),
    ("installments", "Installments required (1-4)", "count"),
    ("short_method", "Optional short method", _record(("equal_payments", "Same estimate on each due date", "bool"),
                                                        ("full_payment", "Full payment amount"),
                                                        ("full_payment_date", "Full payment date (YYYY-MM-DD)"))),
    ("regular_method", "Regular method", _record(
        ("estimated_payments", "Estimates paid on each due date", _COLS),
        ("withheld", "Line 20: withholding by date, if not equal", _COLS),
        ("annualized_installments", "Line 18: annualized installments", _COLS),
        ("later_payments", "Payments after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))))))}
