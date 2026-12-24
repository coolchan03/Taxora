"""District of Columbia 2025 Form D-40 (full-year, statutory and part-year residents).

Source (pinned in data/dc-2025-sources-sha256.json): the 2025 D-40 booklet (2025_D40_Book_082026_v1.pdf, forms revised
11/2025). Whole dollars ("Round cents to the nearest dollar").
  7 = 4 + 5 + 6; 15 = 8 through 14; 16 = 7 - 15; 19 = 16 - 18 (may be a loss). Schedules S, I, U and H are in taxora/state_dc_schedules.py.
  20: under $100,000 the tax table ($50 rows at the midpoint; row 0-49 is zero), from $100,000 the rate schedule
  4/6/6.5/8.5/9.25/9.75/10.75%. The printed table rows above $60,000 equal $3,499 (not the schedule's $3,500) plus 8.5%
  of the midpoint excess; the table is followed (all 1,999 matched rows, checked 2026-12-22).
  21 = 32% of the federal child and dependent care credit; 23 = 21 + 22; 24 = 20 - 23 (not below zero);
  26 = 24 + 25; 27d earned income credit with a qualifying child = 100% of the federal credit; 30 = 27 + 28 + 29;
  36 = 30 + 31 + 32 + 33; 37 = 26 - 36; 38 = 36 - 26; 42 = 37 + 40 + 41; 43 = 38 - 39 - 40 - 41;
  40 from the D-2210 when given as d2210 (state_dc_d2210).
  Part-year residents: days in DC / 365 to four decimals (booklet page 19 example) applied to the standard deduction and the
  earned income credits; the other amounts are entered for the DC period.
Refused: nonresidents (Form D-40B is a refund request), unreviewed input, unknown status, box counts above the people entered, Schedule H for a
part-year resident, contributions or an applied amount above the overpayment, separate columns that do not add up to the return.
Entered, not computed: HSR payment (unless Schedule HSR is given as schedule_hsr, state_dc_hsr), Schedules N and ELC (unless given as schedule_n, state_dc_schedule_n, or
schedule_elc, state_dc_elc), D-2210 interest, Form D-2441 line 5 of a part-year resident.
Not built: amended-return lines 34-35. Losses print with a minus sign; the loss ovals are not marked.
"""
from decimal import Decimal

from taxora import state_dc_schedules as sch
from taxora._state_lines import count, detail, form_lines, ratio, status
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed, whole

_P = "DC D-40"
STATUSES = ("single", "mfj", "mfs", "widowed", "hoh", "dependent", "mfs-same")
# (over, tax at the floor in the schedule, rate)
SCHEDULE = ((1000000, 91525, "0.1075"), (500000, 42775, "0.0975"), (250000, 19650, "0.0925"), (60000, 3500, "0.085"),
            (40000, 2200, "0.065"), (10000, 400, "0.06"), (0, 0, "0.04"))


def tax(taxable_income):
    """Line 20."""
    require_state_package("DC")
    t = max(ZERO, signed(taxable_income))
    table = t < 100000
    if table:
        if t < 50:
            return ZERO
        t = t // 50 * 50 + 25
    for over, base, rate in SCHEDULE:
        if t > over:
            if table and over == 60000:
                base = 3499
            return whole(Decimal(base) + (t - over) * Decimal(rate))
    return ZERO


RESIDENCY = ("resident", "part-year")
SUBTRACTIONS = form_lines("8 Part-year: income while outside DC; 9 State and local tax refunds; 10 Taxable social security, tier 1 railroad; "
                          "11 Income taxed on a DC franchise or fiduciary return; 12 DC and federal survivor benefits; 13 Unemployment benefits")
INCOME = form_lines("a Wages, unemployment, tips; b Business income or loss; c Capital gain or loss; d Rental, royalties, partnerships")
ENTRY_CHOICES = {"filing_status": STATUSES, "residency": RESIDENCY}
ENTRY_TABLES = {
    "income_information": INCOME, "subtractions": SUBTRACTIONS, "schedule_i_additions": sch.ADDITIONS, "schedule_i_subtractions": sch.SUBTRACTIONS,
    "itemized": sch.ITEMIZED, "separate_amounts": sch.SEPARATE, "other_states": sch.OTHER_STATES, "alternative_fuel": sch.FUEL,
    "contributions": sch.CONTRIBUTIONS}
ENTRY_CAPTIONS = {
    "income_information": "Lines a-d: income information", "federal_agi": "Line 4: federal AGI", "residency_days": "Line 2: days in DC, if part-year",
    "franchise_tax": "Line 5: franchise tax deducted", "additions": "Line 6: other additions, if no Schedule I", "schedule_i_additions": "Schedule I Calculation A: additions",
    "subtractions": "Lines 8-13: subtractions", "schedule_i_subtractions": "Schedule I Calculation B: subtractions",
    "itemized_deductions": "Line 18: itemized, if already figured", "itemized": "Calculation F or D: itemized deductions",
    "age_or_blind_boxes": "Calculation G-1: age 65 and blind boxes", "married_dependent": "Calculation G-1: married, but claimed as a dependent",
    "dependents": "Schedule S: number of dependents", "separate_amounts": "Calculation J: separate on the same return",
    "federal_child_care_credit": "Line 21: federal child care credit", "part_year_child_care": "Line 21: Form D-2441 line 5 (part-year)",
    "other_states": "Schedule U line 1: tax paid to other states", "alternative_fuel": "Schedule U line 3: alternative fuel credits",
    "housing_credit": "Schedule U line 5: low-income housing credit", "rental_provider_credit": "Schedule U line 6: housing provider credit",
    "other_nonrefundable": "Line 22, if no Schedule U", "health_payment": "Line 25: Schedule HSR payment", "eic_children": "Line 27a: qualifying children",
    "earned_income": "Line 27b: earned income", "federal_eic_with_child": "Line 27c: federal earned income credit, with a child",
    "childless_eic": "Line 27e: claim the credit without a child", "eic_without_child": "Line 27e, if already figured",
    "rent_paid": "Schedule H line 2: rent paid", "property_tax_bill": "Schedule H line 6: property tax bill", "age_70": "Schedule H: age 70 or older",
    "property_tax_credit": "Line 28, if no Schedule H entries", "noncustodial_eic": "Schedule U Part 1b: Schedule N credit",
    "child_care_affordable": "Schedule U Part 1b: Schedule ELC credit", "other_refundable": "Line 29, if no Schedule U",
    "withholding": "Line 31: DC tax withheld", "estimated_payments": "Line 32: estimated payments", "extension_payment": "Line 33: paid with extension",
    "apply_to_estimates": "Line 39: applied to 2026", "underpayment_interest": "Line 40: D-2210 interest", "contributions": "Schedule U Part II: contributions",
}


def compute_d40(*, filing_status, federal_agi, residency="resident", residency_days=365, income_information=None, franchise_tax="0", additions="0",
                schedule_i_additions=None, subtractions="0", schedule_i_subtractions=None, itemized_deductions=None, itemized=None,
                age_or_blind_boxes=0, married_dependent=False, dependents=0, separate_amounts=None, federal_child_care_credit="0",
                part_year_child_care="0", other_states=(), alternative_fuel=None, housing_credit="0", rental_provider_credit="0",
                other_nonrefundable="0", health_payment="0", eic_children=0, earned_income="0", federal_eic_with_child="0", childless_eic=False,
                eic_without_child="0", rent_paid="0", property_tax_bill="0", age_70=False, property_tax_credit="0", noncustodial_eic="0",
                child_care_affordable="0", other_refundable="0", withholding="0", estimated_payments="0", extension_payment="0",
                apply_to_estimates="0", underpayment_interest="0", contributions=None, d2210=None, schedule_elc=None, schedule_n=None, schedule_hsr=None, reviewed=False):
    require_state_package("DC")
    if not reviewed:
        raise ValueError(f"{_P} input must be reviewed.")
    status(_P, filing_status, STATUSES)
    status(f"{_P} residency:", residency, RESIDENCY)
    two = filing_status in ("mfj", "mfs-same")
    boxes = count(_P, "65 or older or blind boxes", age_or_blind_boxes, 4 if two else 2)
    days = count(_P, "days in DC", residency_days, 365)
    share = ratio(Decimal(days), Decimal(365), 4) if residency == "part-year" else Decimal(1)
    a = lambda label, v: amount(_P, label, v or "0")
    l, nested = {}, {}
    for line, v in (income_information or {}).items():
        l[line] = signed(v)
    l["4"], l["5"], l["6"] = signed(federal_agi), a("line 5", franchise_tax), a("line 6", additions)
    parts = {}
    l["15"] = detail(_P, "lines 8-13", subtractions, [b.name for b in SUBTRACTIONS.boxes], parts)
    l.update(parts)
    if l.get("8") and residency == "resident":
        raise ValueError(f"{_P} line 8 is for part-year residents.")
    if schedule_i_additions or schedule_i_subtractions:
        if l["6"]:
            raise ValueError(f"{_P} line 6: enter Schedule I or the total, not both.")
        nested["schedule_i"] = one = sch.schedule_i(_P, schedule_i_additions or dict(), schedule_i_subtractions or dict(), joint=two)
        l["6"], l["14"] = one["a9"], one["b16"]
        l["15"] += l["14"]
    l["7"] = l["4"] + l["5"] + l["6"]
    l["16"] = l["7"] - l["15"]
    if itemized and itemized_deductions not in (None, ""):
        raise ValueError(f"{_P} line 18: enter Calculation F or its result, not both.")
    if itemized:
        l["18"] = sch.itemized(_P, dc_agi=l["16"], separate=filing_status == "mfs", **itemized)
    elif itemized_deductions not in (None, ""):
        l["18"] = a("line 18", itemized_deductions)
    else:
        nested["schedule_s"] = std = sch.standard_deduction(filing_status, boxes, married_dependent=married_dependent)
        l["18"] = whole(std["h"] * share)
    l["19"] = l["16"] - l["18"]
    if filing_status == "mfs-same":
        nested["calculation_j"] = j = sch.calculation_j(_P, separate_amounts or {}, tax)
        for row, line, total in (("a", "4", l["4"]), ("b", "5 + 6", l["5"] + l["6"]), ("d", "15", l["15"]), ("f", "18", l["18"])):
            if j[row + "1"] + j[row + "2"] != total:
                raise ValueError(f"{_P} Calculation J line {row}: the two columns must add up to line {line} ({total}).")
        l["20"] = j["i"]
    elif separate_amounts:
        raise ValueError(f"{_P} Calculation J is for filing separately on the same return (status mfs-same).")
    else:
        l["20"] = tax(str(l["19"]))
    kids = count(_P, "Schedule S dependents", dependents, 30)
    if kids:
        nested.setdefault("schedule_s", {})["i"] = Decimal(kids)
    l["21-federal"] = a("federal child care credit", federal_child_care_credit)
    if residency == "part-year" and l["21-federal"]:
        raise ValueError(f"{_P} line 21: a part-year resident enters Form D-2441 line 5.")
    if residency == "resident" and a("D-2441", part_year_child_care):
        raise ValueError(f"{_P} line 21: Form D-2441 is for part-year residents.")
    l["21"] = whole(l["21-federal"] * Decimal("0.32")) + a("D-2441", part_year_child_care)
    l["22"], l["29"] = a("line 22", other_nonrefundable), a("line 29", other_refundable)
    l["41"] = ZERO
    if schedule_elc is not None:
        # Schedule ELC line 12 of each child to Schedule U Part 1b line 2; the income test is on line 19.
        from taxora.state_dc_elc import compute_elc
        if a("Schedule U Part 1b line 2", child_care_affordable):
            raise ValueError(f"{_P}: Schedule U Part 1b line 2 comes from Schedule ELC; don't enter it too.")
        nested["schedule_elc"] = elc = compute_elc(filing_status=filing_status, dc_taxable_income=str(l["19"]),
                                                   children=schedule_elc, reviewed=True)
        child_care_affordable = str(elc["total"])
    if schedule_n is not None:
        # Schedule N line 14 (federal EIC Table amount for line 4, prorated for a part-year resident) to Schedule U
        # Part 1b line 1.
        from taxora.state_dc_schedule_n import compute_schedule_n
        given = dict(schedule_n)
        if {"federal_agi", "mfj", "share", "reviewed"} & set(given):
            raise ValueError(f"{_P}: Schedule N takes federal AGI, the joint status and the days ratio from Form D-40.")
        if a("Schedule U Part 1b line 1", noncustodial_eic):
            raise ValueError(f"{_P}: Schedule U Part 1b line 1 comes from Schedule N; don't enter it too.")
        nested["schedule_n"] = sn = compute_schedule_n(federal_agi=str(l["4"]), mfj=filing_status == "mfj",
                                                       share=str(share), reviewed=True, **given)
        noncustodial_eic = str(sn["14"])
    if other_states or alternative_fuel or contributions or any(a("Schedule U", v) for v in (
            housing_credit, rental_provider_credit, noncustodial_eic, child_care_affordable)):
        if l["22"] or l["29"]:
            raise ValueError(f"{_P} lines 22 and 29: enter Schedule U or the totals, not both.")
        nested["schedule_u"] = u = sch.schedule_u(
            _P, dc_agi=l["16"], tax=l["20"], other_states=other_states, fuel=alternative_fuel, housing=housing_credit, rental=rental_provider_credit,
            noncustodial=noncustodial_eic, child_care=child_care_affordable, contributions=contributions)
        l["22"], l["29"], l["41"] = u["7"], u["r3"], u["c5"]
    l["23"] = l["21"] + l["22"]
    l["24"] = max(ZERO, l["20"] - l["23"])
    l["25"] = a("line 25", health_payment)
    if schedule_hsr is not None:
        # Schedule HSR Part IV line 17 to line 25 (federal AGI from line 4; a dependent filer answers Part II line 2).
        from taxora.state_dc_hsr import compute_hsr
        if l["25"]:
            raise ValueError(f"{_P} line 25 comes from Schedule HSR; don't enter health_payment too.")
        nested["schedule_hsr"] = hsr = compute_hsr(filing_status=filing_status, federal_agi=str(l["4"]),
                                                   members=schedule_hsr, claimed_as_dependent=filing_status == "dependent",
                                                   reviewed=True)
        l["25"] = hsr["17"]
    l["26"] = l["24"] + l["25"]
    l["27a"], l["27b"] = Decimal(count(_P, "qualifying children", eic_children, 20)), a("line 27b", earned_income)
    l["27c"] = whole(a("line 27c", federal_eic_with_child) * share)
    l["27d"] = l["27c"]
    l["27e"] = a("line 27e", eic_without_child)
    if childless_eic:
        if l["27e"]:
            raise ValueError(f"{_P} line 27e: enter the worksheet or its result, not both.")
        l["27e"] = whole(sch.childless_credit(_P, earned_income=earned_income, federal_agi=federal_agi) * share)
    if l["27d"] and l["27e"]:
        raise ValueError(f"{_P} enter line 27d or line 27e, not both.")
    if (l["27d"] or l["27e"]) and filing_status == "dependent":
        raise ValueError(f"{_P}: a dependent claimed by someone else cannot claim the earned income credit.")
    l["28"] = a("line 28", property_tax_credit)
    if a("rent", rent_paid) or a("property tax", property_tax_bill):
        if l["28"]:
            raise ValueError(f"{_P} line 28: enter Schedule H or the credit, not both.")
        if residency == "part-year":
            raise ValueError(f"{_P} Schedule H needs DC residence for all of 2025.")
        nested["schedule_h"] = h = sch.schedule_h(_P, federal_agi=federal_agi, rent=rent_paid, property_tax=property_tax_bill, age_70=age_70)
        l["28"] = h.get("3", h.get("7"))
    l["30"] = l["27d"] + l["27e"] + l["28"] + l["29"]
    l["31"], l["32"] = a("line 31", withholding), a("line 32", estimated_payments)
    l["33"] = a("line 33", extension_payment)
    l["36"] = l["30"] + l["31"] + l["32"] + l["33"]
    l["37"] = max(ZERO, l["26"] - l["36"])
    l["38"] = max(ZERO, l["36"] - l["26"])
    l["39"], l["40"] = a("line 39", apply_to_estimates), a("line 40", underpayment_interest)
    if d2210 is not None:
        from taxora.state_dc_d2210 import compute_d2210
        given = {**d2210}
        if set(given) & {"line1", "withholding", "estimated_payments_total"}:
            raise ValueError("District of Columbia D-2210 takes its tax, withholding and estimates from this D-40.")
        if l["40"]:
            raise ValueError(f"{_P} line 40: enter the interest or the D-2210, not both.")
        nested["d2210"] = form = compute_d2210(line1=l["24"] - l["30"], withholding=l["31"], estimated_payments_total=l["32"], **given)
        l["40"] = form["penalty"]
    if l["39"] > l["38"] or l["38"] and l["39"] + l["41"] > l["38"]:
        raise ValueError(f"{_P} lines 39 and 41 cannot be more than the line 38 overpayment.")
    net = l["38"] - l["39"] - l["40"] - l["41"] - l["37"]
    l["42"], l["43"] = max(ZERO, -net), max(ZERO, net)
    return {**l, **nested}


from taxora.entry_state_tables import record as _record  # noqa: E402

_PERIODS = _record(("a", "1st period (04/15/25)"), ("b", "2nd period (06/15/25)"), ("c", "3rd period (09/15/25)"), ("d", "4th period (01/15/26)"))
from taxora.entry_state_tables import rows as _rows  # noqa: E402

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ENTRY_TABLES = {**ENTRY_TABLES, "schedule_hsr": _rows(
    ("adult", "18 or older on 12/31/2025", "bool"),
    *((f"m{n}", f"{name}: no coverage or exemption", "bool") for n, name in enumerate(_MONTHS, 1))),
    "schedule_n": _record(
    ("children", "Line 1: qualifying children (three or more counts as three)", "count"),
    ("dc_resident", "2: DC resident during the year", "bool"), ("age_18_to_30", "3: age 18 to 30 on 12/31/2025", "bool"),
    ("parent_of_minor_living_elsewhere", "4: parent of a minor child living elsewhere", "bool"),
    ("court_ordered_support", "5: under a court order for child support", "bool"),
    ("order_in_effect_183_days", "6: order in effect 183 days or more", "bool"),
    ("paid_through_government_unit", "7: paid through a government collection unit", "bool"),
    ("paid_all_support_due", "8: paid all support due for 2025", "bool")), "schedule_elc": _rows(
    ("amount_paid", "Line 10: paid in 2025 to the licensed facility"),
    ("claimed_as_your_dependent", "Claimed as your dependent", "bool"),
    ("under_4_on_sept_30", "Line 1b: under age 4 on 09/30/2025", "bool"),
    ("licensed_facility", "DC-licensed facility (or federal)", "bool"),
    ("subsidized_care", "Line 1a: in DC subsidized child care", "bool"),
    ("other_claimant", "Someone else claims the child or this credit", "bool"), limit=0), "d2210": _record(
    ("prior_year_tax", "Line 3: 2024 D-40 line 24 minus line 30 (blank with no 2024 DC return)"),
    ("resident_all_of_2024", "DC resident all of 2024", "bool"),
    ("estimated_payments", "Line 8: estimated tax paid in each period", _PERIODS),
    ("withheld", "Line 8: DC tax withheld in each period, if not equal", _PERIODS),
    ("annualized_amounts", "Line 7: annualized income method, running totals", _PERIODS))}
