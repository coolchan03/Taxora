"""Maine 2025 Form 1040ME (full-year resident): lines 14-35, bounded. UNVERIFIED.

UNVERIFIED SECONDARY SOURCE: www.maine.gov/revenue answered HTTP 403, so every rule below comes from third-party
copies. It is not pinned, not counted as verified, and must not be presented as final. Official sources control.
  https://www.incometaxpro.com/forms/2025/me/1040me-form.pdf (prints "2025 ... FORM 1040ME")
  https://www.incometaxpro.com/forms/2025/me/1040me-instructions.pdf (2025 instructions, tax table, rate schedules)

Rules read: standard deduction chart by status and age/blind count; exemption $5,150 each; both phase out by the
printed worksheets (ratio to four decimals, at most 1); 16 = 14 + 15a - 15b; 19 = 16 - 17 - 18, not below zero.
Line 20: under $52,000 the printed table ($100 rows, tax at the row midpoint; the copy's first two rows are $0 and
$3; all other rows of the copy were checked against this); $52,000 and over, the rate schedule (5.8%, 6.75%, 7.15%).
Whole dollars, nearest.
Lines 15a, 15b, 21 (Schedule NR), 25e and three credits can be figured from their schedules in taxora/state_me_schedules.py. 22 = 20 + 20a - 21.
Refused: unreviewed input, Schedule NRH, amended returns, filers who can be claimed as a dependent, missing use tax.
Entered, not computed: itemized deductions, 20a, 23, 25a-25d, 30, 30a, 31, 32. Not built: Schedules 2, A, CP, PTFC, NRH, Form 2210ME.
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
UNVERIFIED = ("UNVERIFIED: built from third-party copies of the 2025 Maine 1040ME form and instructions "
              "(official site refused access). Not final; check against the official 2025 forms before any use.")
SOURCES = ("https://www.incometaxpro.com/forms/2025/me/1040me-form.pdf",
           "https://www.incometaxpro.com/forms/2025/me/1040me-instructions.pdf",
           "https://www.zillionforms.com/2025/I2542800998.PDF", "https://ftp.zillionforms.com/2025/I8584000619.PDF")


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
        if x < 50:
            return ZERO
        if x < 100:
            return Decimal(3)
        x = (x // 100) * 100 + 50
    for over, base in STATUSES[filing_status][4]:
        if x >= over:
            rate = "0.0715" if over == STATUSES[filing_status][4][0][0] else "0.0675"
            return _w(base + (x - over) * Decimal(rate))
    return _w(x * Decimal("0.058"))


RESIDENCY = ("resident", "part-year", "nonresident", "safe harbor")
ENTRY_TABLES = {"schedule_1a": sch.ADDITIONS, "schedule_1s": sch.SUBTRACTIONS, "pensions": sch.PENSIONS, "schedule_nr": sch.NR, "other_jurisdictions": sch.OTHER,
                "sales_tax_fairness": sch.FAIRNESS, "adult_care": record(("expenses", "Line 2: expenses"), ("people", "Qualifying adults", "count"))}
ENTRY_CHOICES = {"residency": RESIDENCY}
ENTRY_CAPTIONS = {
    "residency": "Lines 8-11a: residency", "federal_agi": "Line 14: federal AGI", "exemptions": "Line 13: exemptions", "age_blind_count": "Line 12: 65 and blind boxes",
    "schedule_1a": "Schedule 1A: additions", "schedule_1s": "Schedule 1S: subtractions", "pensions": "Schedule 1S line 4: pension deduction",
    "additions": "Line 15a, if no Schedule 1A", "subtractions": "Line 15b, if no Schedule 1S", "itemized_deductions": "Line 17: Maine itemized (blank: standard)",
    "recapture": "Line 20a: credit recapture", "schedule_nr": "Schedule NR: income by source", "other_jurisdictions": "Schedule A line 14: other jurisdictions",
    "dependents": "Line 13a: dependents (Schedule A line 1 credit)", "dependents_under_six": "Dependents under age 6",
    "adult_care": "Schedule A lines 3, 12: adult dependent care", "nonrefundable_credits": "Line 23: other nonrefundable credits", "withholding": "Line 25a: Maine tax withheld",
    "estimated_payments": "Line 25b: estimated payments", "refundable_credits": "Line 25c: other refundable credits", "property_tax_credit": "Line 25d: property tax fairness",
    "sales_tax_fairness": "Line 25e: sales tax fairness", "sales_tax_credit": "Line 25e, if already figured", "use_tax": "Line 30: use tax (0 if none)",
    "rental_sales_tax": "Line 30a: sales tax on rentals", "contributions": "Line 31: contributions, Schedule CP", "estimated_tax_penalty": "Line 32: penalty, 2210ME",
    "credit_forward": "Line 34a: applied to 2026", "claimed_as_dependent": "Can be claimed as a dependent",
}


def compute_1040me(*, filing_status, federal_agi, exemptions, residency="resident", schedule_1a=None, schedule_1s=None, pensions=(), schedule_nr=None,
                   other_jurisdictions=(), adult_care=None, sales_tax_fairness=None, dependents=0, dependents_under_six=0, age_blind_count=0, additions="0", subtractions="0",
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
    if residency != "resident" and (other_jurisdictions or sales_tax_fairness or adult_care or dependents):
        raise refuse('State ME 1040Me', 'n/a', "Maine 1040ME: the other-jurisdiction, adult care, dependent exemption and sales tax fairness schedules are figured here for full-year residents only.", "Maine 1040ME: the other-jurisdiction, adult care, dependent exemption and sales tax fairness schedules are figured here for full-year residents only.")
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
        nested["schedule_1"] = one = sch.schedules_1(schedule_1a or dict(), schedule_1s or dict(), pensions)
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
    l["23"] += l["A12"] + l["A14"]
    l["24"] = max(ZERO, l["22"] - l["23"])
    for line, value in (("25a", withholding), ("25b", estimated_payments), ("25c", refundable_credits),
                        ("25d", property_tax_credit), ("25e", sales_tax_credit)):
        l[line] = _a(f"line {line}", value)
    l["A1"] = sch.dependent_exemption_credit(filing_status, dependents, dependents_under_six, maine_agi=l["16"])
    l["25c"] += l["A1"] + l["A3"]
    if sales_tax_fairness:
        if l["25e"]:
            raise refuse('State ME 1040Me', '25e', "Maine 1040ME line 25e: enter the schedule or the credit, not both.", "Maine 1040ME line 25e: enter the schedule or the credit, not both.")
        l["25e"] = sch.sales_tax_fairness_credit(filing_status, sales_tax_fairness)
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
    l["verification"], l["sources"] = UNVERIFIED, SOURCES
    return {**l, **nested}
