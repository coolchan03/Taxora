"""Maine 2025 Form 1040ME (full-year resident): lines 14-35, bounded.

Official pinned sources (references/state-local/US-ME/2025/, SHA-256 in data/me-2025-sources-sha256.json; maine.gov/revenue):
  25_1040ME_fillable.pdf (lines 14-35), 25_1040me_gen_instr_w_cover_pg.pdf, 25_tax_tables.pdf,
  ind_tax_rate_sched_2025.pdf, 25_item_stand_ded_phaseout_wksht.pdf, 25_pers_exempt_phaseout_wksht.pdf,
  25_1040me_sch_ptfc_fillable.pdf, 25_dependent_exemption_tx_cr_fillable.pdf, 25_child_care_tx_cr_fillable.pdf,
  25_adult_dep_care_cred_wksht_fillable.pdf, 25_earned_income_cred_fillable.pdf,
  25_cred_tax_pd_othr_juris_fillable.pdf, 25_1040_sch_a_fillable.pdf.

Rules read: standard deduction chart by status and age/blind count; exemption $5,150 each; both phase out by the
printed worksheets (ratio to four decimals, at most 1); 16 = 14 + 15a - 15b; 19 = 16 - 17 - 18, not below zero.
Line 20: under $52,000 the printed table ($100 rows; the first row 0-100 gives $3 and every parsed row was checked
against this); $52,000 and over, the rate schedule (5.8%, 6.75%, 7.15%). Whole dollars, nearest.
Lines 15a, 15b, 21 (Schedule NR), 25c (Schedule A refundable credits), 25d (Schedule PTFC/STFC line 16) and 25e
(Schedule PTFC/STFC line 17) can be figured from their schedules in taxora/state_me_schedules.py. 22 = 20 + 20a - 21;
line 23 is Schedule A line 23 (the smaller of the credits or line 22).
Refused: unreviewed input, Schedule NRH, amended returns, filers who can be claimed as a dependent, missing use tax.
Entered, not computed: itemized deductions (Schedule 2), 20a, 23 other credits, 25a-25c (direct amounts), 25d/25e
direct amounts, 30, 30a, 31, 32 (Form 2210ME). Not built: Schedules A lines 5-20, CP, NRH, Form 2210ME.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import state_me_schedules as sch
from taxora._state_lines import count
from taxora.entry_state_tables import record
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
EXEMPTION = 5150
# status: (standard deduction by age/blind count, maximum exemptions, deduction phaseout start and range,
#          exemption phaseout start and range, rate schedule over/base pairs highest first)
MARRIED = (30000, 31600, 33200, 34800, 36400)
STATUSES = {
    "single": ((15000, 17000, 19000), 1, (100000, 75000), (333450, 125000), ((63450, 4028), (26800, 1554))),
    "mfj": (MARRIED, 2, (200050, 150000), (400100, 125000), ((126900, 8057), (53600, 3109))),
    "mfs": ((15000, 16600, 18200, 19800, 21400), 2, (100000, 75000), (200050, 62500),
            ((63450, 4028), (26800, 1554))),
    "hoh": ((22500, 24500, 26500), 1, (150000, 112500), (366750, 125000), ((95150, 6041), (40200, 2332))),
    "qw": (MARRIED[:3], 1, (200050, 150000), (400100, 125000), ((126900, 8057), (53600, 3109))),
}
SOURCES = (
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040ME_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040me_gen_instr_w_cover_pg.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_tax_tables.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/ind_tax_rate_sched_2025.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_item_stand_%20ded_phaseout_wksht.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040es_pers_exempt_phaseout_wksht.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040me_sch_ptfc_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_dependent_exemption_tx_cr_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_child_care_tx_cr_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_adult_dep_care_cred_wksht_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_earned_income_cred_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_cred_tax_pd_othr_juris_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040_sch_a_fillable.pdf",
)
VERIFICATION = "Official pinned 2025 Maine Form 1040ME, instructions, tax tables, rate schedules and credit worksheets (maine.gov/revenue)."


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise refuse('State ME 1040Me', 'n/a', f"Maine 1040ME {label} cannot be negative.", f"Maine 1040ME {label} cannot be negative.")
    return m


def _phase(amount, agi, start, span):
    if agi <= start:
        return amount
    ratio = min(Decimal(1), ((agi - start) / span).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
    return amount - _w(amount * ratio)


def tax_on_income(filing_status, taxable_income):
    """Line 20 tax from the table (under $52,000) or the rate schedule."""
    require_state_package("ME")
    if filing_status not in STATUSES:
        raise refuse('State ME 1040Me', 'n/a', "Maine 1040ME filing status must be one of " + ", ".join(STATUSES) + ".", "Maine 1040ME filing status must be one of " + ", ".join(STATUSES) + ".")
    x = _a("taxable income", taxable_income)
    if x < 52000:
        # The printed table's first row (0 to 100) gives $3; every row uses the midpoint of its $100 band.
        x = (x // 100) * 100 + 50
    for over, base in STATUSES[filing_status][4]:
        if x >= over:
            rate = "0.0715" if over == STATUSES[filing_status][4][0][0] else "0.0675"
            return _w(base + (x - over) * Decimal(rate))
    return _w(x * Decimal("0.058"))


RESIDENCY = ("resident", "part-year", "nonresident", "safe harbor")
ENTRY_TABLES = {"schedule_1a": sch.ADDITIONS, "schedule_1s": sch.SUBTRACTIONS, "pensions": sch.PENSIONS, "schedule_nr": sch.NR, "other_jurisdictions": sch.OTHER,
                "sales_tax_fairness": sch.FAIRNESS, "property_tax_fairness": sch.PTFC, "child_care": sch.CHILD_CARE,
                "adult_care": record(("expenses", "Line 2: expenses"), ("people", "Qualifying adults", "count"))}
ENTRY_CHOICES = {"residency": RESIDENCY}
ENTRY_CAPTIONS = {
    "residency": "Lines 8-11a: residency", "federal_agi": "Line 14: federal AGI", "exemptions": "Line 13: exemptions", "age_blind_count": "Line 12: 65 and blind boxes",
    "schedule_1a": "Schedule 1A: additions", "schedule_1s": "Schedule 1S: subtractions", "pensions": "Schedule 1S line 4: pension deduction",
    "additions": "Line 15a, if no Schedule 1A", "subtractions": "Line 15b, if no Schedule 1S", "itemized_deductions": "Line 17: Maine itemized (blank: standard)",
    "recapture": "Line 20a: credit recapture", "schedule_nr": "Schedule NR: income by source", "other_jurisdictions": "Schedule A line 14: other jurisdictions",
    "dependents": "Line 13a: dependents (Schedule A line 1 credit)", "dependents_under_six": "Dependents under age 6",
    "adult_care": "Schedule A lines 3, 12: adult dependent care", "nonrefundable_credits": "Line 23: other nonrefundable credits", "withholding": "Line 25a: Maine tax withheld",
    "estimated_payments": "Line 25b: estimated payments", "refundable_credits": "Line 25c: other refundable credits", "property_tax_credit": "Line 25d: property tax fairness",
    "sales_tax_fairness": "Line 25e: sales tax fairness", "sales_tax_credit": "Line 25e, if already figured",
    "property_tax_fairness": "Line 25d: Schedule PTFC/STFC property tax fairness", "child_care": "Child Care Credit Worksheet",
    "federal_eitc": "Schedule A line 4: federal earned income credit", "eitc_has_qualifying_child": "Federal EIC with a qualifying child",
    "use_tax": "Line 30: use tax (0 if none)",
    "rental_sales_tax": "Line 30a: sales tax on rentals", "contributions": "Line 31: contributions, Schedule CP", "estimated_tax_penalty": "Line 32: penalty, 2210ME",
    "credit_forward": "Line 34a: applied to 2026", "claimed_as_dependent": "Can be claimed as a dependent",
}


def compute_1040me(*, filing_status, federal_agi, exemptions, residency="resident", schedule_1a=None, schedule_1s=None, pensions=(), schedule_nr=None,
                   other_jurisdictions=(), adult_care=None, sales_tax_fairness=None, property_tax_fairness=None, child_care=None,
                   federal_eitc=None, eitc_has_qualifying_child=True,
                   dependents=0, dependents_under_six=0, age_blind_count=0, additions="0", subtractions="0",
                   itemized_deductions=None, recapture="0", nonrefundable_credits="0", withholding="0",
                   estimated_payments="0", refundable_credits="0", property_tax_credit="0", sales_tax_credit="0",
                   use_tax=None, rental_sales_tax="0", contributions="0", estimated_tax_penalty="0",
                   credit_forward="0", claimed_as_dependent=False, amended=False,
                   reviewed=False):
    require_state_package("ME")
    if not reviewed:
        raise refuse('State ME 1040Me', 'n/a', "Maine 1040ME input must be reviewed.", "Maine 1040ME input must be reviewed.")
    if residency not in RESIDENCY:
        raise refuse('State ME 1040Me', 'n/a', "Maine 1040ME residency must be one of " + ", ".join(RESIDENCY) + ".", "Maine 1040ME residency must be one of " + ", ".join(RESIDENCY) + ".")
    if (residency == "resident") == bool(schedule_nr):
        raise refuse('State ME 1040Me', 'n/a', "Maine 1040ME: part-year, nonresident and safe harbor filers, and only they, complete Schedule NR.", "Maine 1040ME: part-year, nonresident and safe harbor filers, and only they, complete Schedule NR.")
    if residency != "resident" and (other_jurisdictions or sales_tax_fairness or property_tax_fairness or child_care or federal_eitc or adult_care or dependents):
        raise refuse('State ME 1040Me', 'n/a', "Maine 1040ME: the other-jurisdiction, adult care, child care, dependent exemption, earned income and fairness schedules are figured here for full-year residents only (enter direct credit amounts for other residency statuses).", "Maine 1040ME: the other-jurisdiction, adult care, child care, dependent exemption, earned income and fairness schedules are figured here for full-year residents only (enter direct credit amounts for other residency statuses).")
    if amended:
        raise refuse('State ME 1040Me', 'n/a', "Maine 1040ME amended returns are not supported.", "Maine 1040ME amended returns are not supported.")
    if claimed_as_dependent:
        raise refuse('State ME 1040Me', 'n/a', "Maine 1040ME filers who can be claimed as a dependent are not supported.", "Maine 1040ME filers who can be claimed as a dependent are not supported.")
    if filing_status not in STATUSES:
        raise refuse('State ME 1040Me', 'n/a', "Maine 1040ME filing status must be one of " + ", ".join(STATUSES) + ".", "Maine 1040ME filing status must be one of " + ", ".join(STATUSES) + ".")
    if use_tax is None:
        raise refuse('State ME 1040Me', '30', "Maine 1040ME line 30 use tax must be entered (enter 0 when none is owed).", "Maine 1040ME line 30 use tax must be entered (enter 0 when none is owed).")
    chart, max_exemptions, ded_phase, ex_phase, _ = STATUSES[filing_status]
    exemptions = count("Maine 1040ME", "line 13 exemptions", exemptions, max_exemptions)
    age_blind_count = count("Maine 1040ME", "age and blind count", age_blind_count, len(chart) - 1)
    l = {"14": _w(money(federal_agi)), "15a": _a("line 15a", additions), "15b": _a("line 15b", subtractions)}
    nested = {}
    if schedule_1a or schedule_1s or pensions:
        if l["15a"] or l["15b"]:
            raise refuse('State ME 1040Me', '15a', "Maine 1040ME lines 15a and 15b: enter Schedules 1A and 1S or the totals, not both.", "Maine 1040ME lines 15a and 15b: enter Schedules 1A and 1S or the totals, not both.")
        nested["schedule_1"] = one = sch.schedules_1(schedule_1a or dict(), schedule_1s or dict(), pensions,
                                                      filing_status=filing_status, federal_agi=str(l["14"]))
        l["15a"], l["15b"] = one["A11"], one["S27"]
    l["16"] = l["14"] + l["15a"] - l["15b"]
    deduction = (Decimal(chart[age_blind_count]) if itemized_deductions is None
                 else _a("line 17", itemized_deductions))
    l["17"] = _phase(deduction, l["16"], *ded_phase)
    l["18"] = _phase(Decimal(EXEMPTION * exemptions), l["16"], *ex_phase)
    l["19"] = max(ZERO, l["16"] - l["17"] - l["18"])
    l["20"] = tax_on_income(filing_status, str(l["19"]))
    l["20a"] = _a("line 20a", recapture)
    l["21"] = ZERO
    if schedule_nr:
        nested["schedule_nr"] = sch.schedule_nr(schedule_nr, maine_agi=l["16"], tax=l["20"])
        l["21"] = nested["schedule_nr"]["9"]
    l["22"] = l["20"] + l["20a"] - l["21"]
    l["23"] = _a("line 23", nonrefundable_credits)
    care = sch.adult_dependent_care(adult_care.get("expenses") or "0", adult_care.get("people") or 0, federal_agi=l["14"]) if adult_care else (ZERO, ZERO)
    l["A3"], l["A12"] = care
    l["A14"] = sch.other_jurisdiction_credit(other_jurisdictions, maine_agi=l["16"], tax=l["20"]) if other_jurisdictions else ZERO
    care_sheet = sch.child_care_credit(child_care.get("total_expenses") or "0", child_care.get("regular_expenses") or "0",
                                      child_care.get("star5_expenses") or "0", child_care.get("federal_credit") or "0") if child_care else None
    if care_sheet:
        nested["child_care"] = care_sheet
    l["23"] += l["A12"] + l["A14"] + (care_sheet["6"] if care_sheet else ZERO)
    l["23"] = min(l["23"], l["22"])            # Schedule A line 23: the smaller of line 21 and line 22
    l["24"] = l["22"] - l["23"]
    for line, value in (("25a", withholding), ("25b", estimated_payments), ("25c", refundable_credits),
                        ("25d", property_tax_credit), ("25e", sales_tax_credit)):
        l[line] = _a(f"line {line}", value)
    l["A1"] = sch.dependent_exemption_credit(filing_status, dependents, dependents_under_six, maine_agi=l["16"])
    eitc = sch.earned_income_credit(federal_eitc, eitc_has_qualifying_child) if federal_eitc is not None and money(federal_eitc) else ZERO
    if federal_eitc is not None and money(federal_eitc):
        nested["earned_income_credit"] = {"1": money(federal_eitc), "credit": eitc}
    l["25c"] += l["A1"] + l["A3"] + (care_sheet["5"] if care_sheet else ZERO) + eitc
    if sales_tax_fairness:
        if l["25e"]:
            raise refuse('State ME 1040Me', '25e', "Maine 1040ME line 25e: enter the schedule or the credit, not both.", "Maine 1040ME line 25e: enter the schedule or the credit, not both.")
        l["25e"] = sch.sales_tax_fairness_credit(filing_status, sales_tax_fairness)
    if property_tax_fairness:
        if l["25d"]:
            raise refuse('State ME 1040Me', '25d', "Maine 1040ME line 25d: enter Schedule PTFC/STFC or the credit, not both.", "Maine 1040ME line 25d: enter Schedule PTFC/STFC or the credit, not both.")
        nested["property_tax_fairness"] = sch.property_tax_fairness_credit(filing_status, property_tax_fairness)
        l["25d"] = nested["property_tax_fairness"]["16"]
    l["25f"] = sum((l[k] for k in ("25a", "25b", "25c", "25d", "25e")), ZERO)
    l["27"] = l["25f"]
    l["28"], l["29"] = max(ZERO, l["27"] - l["24"]), max(ZERO, l["24"] - l["27"])
    l["30"], l["30a"] = _a("line 30", use_tax), _a("line 30a", rental_sales_tax)
    l["31"], l["32"] = _a("line 31", contributions), _a("line 32", estimated_tax_penalty)
    other = l["30"] + l["30a"] + l["31"] + l["32"]
    l["33"] = max(ZERO, l["28"] - other)
    l["34a"] = _a("line 34a", credit_forward)
    if l["34a"] > l["33"]:
        raise refuse('State ME 1040Me', '34a', "Maine 1040ME line 34a cannot exceed the line 33 net overpayment.", "Maine 1040ME line 34a cannot exceed the line 33 net overpayment.")
    l["34b"] = l["33"] - l["34a"]
    l["35"] = max(ZERO, l["29"] + other - l["28"])
    l["verification"], l["sources"] = VERIFICATION, SOURCES
    return {**l, **nested}
