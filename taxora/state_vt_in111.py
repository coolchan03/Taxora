"""Vermont 2025 Form IN-111 (full-year resident): lines 1-32, bounded.

Official pinned sources (references/state-local/US-VT/2025/, SHA-256 in data/vt-2025-sources-sha256.json; tax.vermont.gov):
  IN-111-2025.pdf, IN-111-Instr-2025.pdf, TaxRateSched-2025.pdf, VermontTaxTables-2025.pdf,
  IN-112-2025.pdf and instructions, IN-113-2025.pdf and instructions, IN-152-2025.pdf.

Rules read: standard deduction $7,650 single/MFS, $15,300 MFJ/qualifying widow(er), $11,450 HOH, plus $1,250 per age
or blind box (at most two for single, HOH and QW; four for MFJ and MFS); exemption $5,300 each; 7 = 3 - 6, not below
zero. Line 8 under $75,000 of taxable income follows the printed table ($100 rows, tax at the row midpoint; the
first row 0-100 gives $0; the table rows were checked against the official table); $75,000 and over uses the rate
schedule. When line 1 is over $150,000, line 8 is the greater of 3% of (line 1 less U.S. obligation interest) and
the rate schedule on line 7. 12 = 5% of line 11; 13 = lesser of 12 and $1,000. Whole dollars, nearest. Line 16 =
line 14 x line 15 (100% unless Schedule IN-113 is completed); the IN-113 line 35 percentage carries four decimals.
Schedules IN-112 and IN-113 and the line 21 and 22 worksheets are in taxora/state_vt_schedules.py. Worksheet IN-152
is in taxora/state_vt_in152.py.
Refused: unreviewed input, a part-year or nonresident return without IN-113, amended returns, missing use tax, more boxes than the status allows.
Entered, not computed: lines 9, 17, 18, 24e, 26a, 26b, 26d, 26e, 31. Not built: Schedules IN-117, IN-119 and IN-153 (amounts typed).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import state_vt_schedules as sch
from taxora._state_lines import count
from taxora.entry_state_tables import record
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
# status: (standard deduction, maximum age/blind boxes)
STATUSES = {"single": (7650, 2), "mfj": (15300, 4), "mfs": (7650, 4), "hoh": (11450, 2), "qw": (15300, 2)}
SCHEDULES = {  # status: (over, base, rate), highest first
    "single": ((249700, 16175, "0.0875"), (119700, 6295, "0.076"), (75000, 3345, "0.066"),
               (49400, 1655, "0.066"), (0, 0, "0.0335")),
    "mfj": ((304000, 18428, "0.0875"), (199450, 10482, "0.076"), (82500, 2764, "0.066"),
            (75000, 2513, "0.0335"), (0, 0, "0.0335")),
    "mfs": ((152000, 9214, "0.0875"), (99725, 5241, "0.076"), (75000, 3609, "0.066"),
            (41250, 1382, "0.066"), (0, 0, "0.0335")),
    "hoh": ((276850, 17179, "0.0875"), (171000, 9135, "0.076"), (75000, 2799, "0.066"),
            (66200, 2218, "0.066"), (0, 0, "0.0335")),
}
SCHEDULES["qw"] = SCHEDULES["mfj"]
VERIFICATION = ("Official pinned 2025 Vermont IN-111, IN-112, IN-113, rate schedules, tax tables and instructions "
               "(tax.vermont.gov).")
SOURCES = ("https://tax.vermont.gov/sites/tax/files/documents/IN-111-2025.pdf",
           "https://tax.vermont.gov/sites/tax/files/documents/IN-111-Instr-2025.pdf",
           "https://tax.vermont.gov/sites/tax/files/documents/TaxRateSched-2025.pdf",
           "https://tax.vermont.gov/sites/tax/files/documents/VermontTaxTables-2025.pdf",
           "https://tax.vermont.gov/sites/tax/files/documents/IN-112-2025.pdf",
           "https://tax.vermont.gov/sites/tax/files/documents/IN-113-2025.pdf",
           "https://tax.vermont.gov/sites/tax/files/documents/IN-152-2025.pdf")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise refuse('State VT In111', 'n/a', f"Vermont IN-111 {label} cannot be negative.", f"Vermont IN-111 {label} cannot be negative.")
    return m


def tax_on_income(filing_status, taxable_income, *, use_schedule=False):
    """Line 8 tax from the table (under $75,000) or the rate schedule."""
    require_state_package("VT")
    if filing_status not in STATUSES:
        raise refuse('State VT In111', 'n/a', "Vermont IN-111 filing status must be one of " + ", ".join(STATUSES) + ".", "Vermont IN-111 filing status must be one of " + ", ".join(STATUSES) + ".")
    x = _a("taxable income", taxable_income)
    if x < 75000 and not use_schedule:
        if x < 100:
            return ZERO
        x = (x // 100) * 100 + 50
    for over, base, rate in SCHEDULES[filing_status]:
        if x > over or over == 0:
            return _w(base + (x - over) * Decimal(rate))


RESIDENCY = ("resident", "part-year", "nonresident")
ENTRY_TABLES = {"in112_additions": sch.ADDITIONS, "in112_subtractions": sch.SUBTRACTIONS, "in112_worksheets": sch.WORKSHEETS, "in112_credits": sch.CREDITS,
                "in113": sch.IN113, "military_pay": sch.MILITARY, "purchases": sch.PURCHASES,
                "self_employment": record(("total", "Schedule SE line 6"), ("outside", "Earned outside Vermont"))}
ENTRY_CHOICES = {"residency": RESIDENCY}
ENTRY_CAPTIONS = {
    "residency": "Residency in 2025", "federal_agi": "Line 1: federal AGI", "modifications": "Line 2, if no Schedule IN-112", "age_blind_boxes": "Line 4: age and blind boxes",
    "self_exemption": "Line 5a: yourself", "spouse_exemption": "Line 5b: spouse", "dependents": "Line 5c: other dependents",
    "us_obligation_interest": "Line 8: U.S. interest (AGI over $150,000)", "tax_adjustment": "Line 9: tax adjustments, IN-119", "charitable_contributions": "Line 11: charitable gifts",
    "in112_additions": "IN-112 Part I: additions", "in112_subtractions": "IN-112 Part I: subtractions", "in112_worksheets": "IN-112 lines 11-13 worksheets",
    "in112_credits": "IN-112 Part II: refundable credits", "in113": "IN-113 Part I: income by state", "military_pay": "IN-113 line 32: exempt military pay",
    "self_employment": "Line 21 worksheet", "purchases": "Line 22 worksheet: use tax", "other_state_credit": "Line 17: other state credit, IN-117",
    "vermont_credits": "Line 18: Vermont credits, IN-119", "child_care_contribution": "Line 21, if already figured", "use_tax": "Line 22: use tax (0 if none)",
    "contributions": "Line 24e: contributions", "withholding": "Line 26a: Vermont tax withheld", "estimated_payments": "Line 26b: estimated payments",
    "refundable_credits": "Line 26c, if no Schedule IN-112", "real_estate_withholding": "Line 26d: real estate withholding", "entity_payments": "Line 26e: paid by a business entity",
    "credit_to_estimated": "Line 28a: to 2026 estimated tax", "credit_to_property_tax": "Line 28b: to 2026 property tax", "estimated_tax_charge": "Line 31: underpayment charge, IN-152",
}


def compute_in111(*, filing_status, federal_agi, residency="resident", in112_additions=None, in112_subtractions=None, in112_worksheets=None, in112_credits=None,
                  in113=None, military_pay=None, self_employment=None, purchases=None, entity_payments="0", modifications="0", age_blind_boxes=0, self_exemption=True,
                  spouse_exemption=False, dependents=0, us_obligation_interest="0", tax_adjustment="0",
                  charitable_contributions="0", other_state_credit="0", vermont_credits="0",
                  child_care_contribution="0", use_tax=None, contributions="0", withholding="0",
                  estimated_payments="0", refundable_credits="0", real_estate_withholding="0",
                  credit_to_estimated="0", credit_to_property_tax="0", estimated_tax_charge="0", amended=False, reviewed=False):
    require_state_package("VT")
    if not reviewed:
        raise refuse('State VT In111', 'n/a', "Vermont IN-111 input must be reviewed.", "Vermont IN-111 input must be reviewed.")
    if residency not in RESIDENCY:
        raise refuse('State VT In111', 'n/a', "Vermont IN-111 residency must be one of " + ", ".join(RESIDENCY) + ".", "Vermont IN-111 residency must be one of " + ", ".join(RESIDENCY) + ".")
    if (residency == "resident") == bool(in113):
        raise refuse('State VT In111', 'n/a', "Vermont IN-111: part-year residents and nonresidents, and only they, complete Schedule IN-113 Part I.", "Vermont IN-111: part-year residents and nonresidents, and only they, complete Schedule IN-113 Part I.")
    if amended:
        raise refuse('State VT In111', 'n/a', "Vermont IN-111 amended returns are not supported.", "Vermont IN-111 amended returns are not supported.")
    if filing_status not in STATUSES:
        raise refuse('State VT In111', 'n/a', "Vermont IN-111 filing status must be one of " + ", ".join(STATUSES) + ".", "Vermont IN-111 filing status must be one of " + ", ".join(STATUSES) + ".")
    if use_tax is None and not purchases:
        raise refuse('State VT In111', '22', "Vermont IN-111 line 22 use tax must be entered (enter 0 when none is owed).", "Vermont IN-111 line 22 use tax must be entered (enter 0 when none is owed).")
    standard, max_boxes = STATUSES[filing_status]
    age_blind_boxes, dependents = count("Vermont IN-111", "age and blind boxes", age_blind_boxes, max_boxes), count("Vermont IN-111", "line 5c", dependents)
    if spouse_exemption and filing_status != "mfj":
        raise refuse('State VT In111', '5b', "Vermont IN-111 line 5b is allowed only on a joint return.", "Vermont IN-111 line 5b is allowed only on a joint return.")
    def once(line, typed, given):
        if given and money(typed or "0"):
            raise refuse('State VT In111', 'see message', f"Vermont IN-111 line {line}: enter the schedule or the amount, not both.", f"Vermont IN-111 line {line}: enter the schedule or the amount, not both.")

    l, nested = {"1": _w(money(federal_agi)), "2": _w(money(modifications))}, {}
    l["4"] = Decimal(standard + 1250 * age_blind_boxes)
    l["5d"] = Decimal(bool(self_exemption) + bool(spouse_exemption) + dependents)
    l["5e"] = l["5d"] * 5300
    l["6"] = l["4"] + l["5e"]
    if in112_additions or in112_subtractions or in112_worksheets:
        once("2", modifications, True)
        nested["in112"] = sch.modifications(agi=l["1"], joint=filing_status == "mfj", additions=in112_additions or dict(), subtractions=in112_subtractions or dict(),
                                            worksheets=in112_worksheets or dict(), standard_and_exemptions=l["6"])
        l["2"] = nested["in112"]["19"]
    l["3"] = l["1"] + l["2"]
    l["7"] = max(ZERO, l["3"] - l["6"])
    if l["1"] > 150000:
        minimum = _w((l["1"] - _a("U.S. obligation interest", us_obligation_interest)) * Decimal("0.03"))
        l["8"] = max(minimum, tax_on_income(filing_status, str(l["7"]), use_schedule=True))
    else:
        l["8"] = tax_on_income(filing_status, str(l["7"]))
    l["9"] = _w(money(tax_adjustment))
    l["10"] = max(ZERO, l["8"] + l["9"])
    l["11"] = _a("line 11", charitable_contributions)
    l["12"] = _w(l["11"] * Decimal("0.05"))
    l["13"] = min(l["12"], Decimal(1000))
    l["14"] = max(ZERO, l["10"] - l["13"])
    l["15"] = Decimal(100)
    if in113 or military_pay:
        nested["in113"] = sch.income_adjustment(agi=l["1"], columns=in113, military=military_pay)
        l["15"] = nested["in113"]["35"]
    l["16"] = _w(l["14"] * l["15"] / 100)
    l["17"], l["18"] = _a("line 17", other_state_credit), _a("line 18", vermont_credits)
    l["19"] = l["17"] + l["18"]
    l["20"] = max(ZERO, l["16"] - l["19"])
    once("21", child_care_contribution, self_employment)
    once("22", use_tax, purchases)
    l["21"] = (sch.child_care_contribution(self_employment.get("total") or "0", self_employment.get("outside") or "0") if self_employment
               else _a("line 21", child_care_contribution))
    l["22"] = sch.use_tax(l["1"], purchases) if purchases else _a("line 22", use_tax)
    l["23"] = l["20"] + l["21"] + l["22"]
    l["24e"] = _a("line 24e", contributions)
    l["25"] = l["23"] + l["24e"]
    l["26a"], l["26b"] = _a("line 26a", withholding), _a("line 26b", estimated_payments)
    l["26c"], l["26d"], l["26e"] = (_a("line " + k, v) for k, v in (("26c", refundable_credits), ("26d", real_estate_withholding), ("26e", entity_payments)))
    if in112_credits:
        once("26c", refundable_credits, True)
        if residency == "nonresident":
            raise refuse('State VT In111', 'n/a', "Vermont IN-112 Part II refundable credits are for residents and part-year residents.", "Vermont IN-112 Part II refundable credits are for residents and part-year residents.")
        part = {} if residency == "resident" else {"vermont_income": nested["in113"]["14B"], "total_income": nested["in113"]["14A"]}
        nested["in112_credits"] = sch.refundable_credits(in112_credits, agi=l["1"], **part)
        l["26c"] = nested["in112_credits"]["17"]
    l["26f"] = l["26a"] + l["26b"] + l["26c"] + l["26d"] + l["26e"]
    l["27"] = max(ZERO, l["26f"] - l["25"])
    l["28a"], l["28b"] = _a("line 28a", credit_to_estimated), _a("line 28b", credit_to_property_tax)
    if l["28a"] + l["28b"] > l["27"]:
        raise refuse('State VT In111', '28a', "Vermont IN-111 lines 28a and 28b cannot exceed the line 27 overpayment.", "Vermont IN-111 lines 28a and 28b cannot exceed the line 27 overpayment.")
    l["29"] = l["27"] - l["28a"] - l["28b"]
    l["30"] = max(ZERO, l["25"] - l["26f"])
    l["31"] = _a("line 31", estimated_tax_charge)
    if l["31"] and l["27"]:
        raise refuse('State VT In111', '31', "Vermont IN-111 line 31 with an overpayment is not supported.", "Vermont IN-111 line 31 with an overpayment is not supported.")
    l["32"] = l["30"] + l["31"]
    l["verification"], l["sources"] = VERIFICATION, SOURCES
    return {**l, **nested}
