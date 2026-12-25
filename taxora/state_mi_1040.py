"""Michigan 2025 Form MI-1040 (full-year resident): lines 9-39, bounded. UNVERIFIED.

UNVERIFIED SECONDARY SOURCE: michigan.gov answered HTTP 403, so every rule below comes from third-party copies.
It is not pinned, not counted as verified, and must not be presented as final. Official sources control.
  https://www.incometaxpro.com/forms/2025/mi/mi-1040-form.pdf (prints "2025 MICHIGAN", Rev. 06-25)
  https://www.incometaxpro.com/forms/2025/mi/mi-1040-instructions.pdf (prints "MICHIGAN 2025" forms and instructions)

Rules read: 9a $5,800 each (0 when claimed as a dependent, with $1,500 on 9e), 9b $3,400, 9c $500, 9d $5,800;
12 = 10 + 11; 14 = 12 - 13 and 16 = 14 - 15, not below zero; 17 = 4.25% of 16; 21 = 17 - (18b + 19b + 20b), not below zero;
25 = 21 + 22 + 23 + 24; 28b = 30% of 28a; 34 = 26 + 27 + 28b + 29 + 30 + 31 + 32; 36/37 = the difference; 39 = 37 - 38.
Whole dollars, 50 cents and over rounds up.
Refused: unreviewed input, part-year and nonresident (Schedule NR), amended returns, missing use tax, bad counts.
Schedule 1, line 18 and Form MI-1040CR are in taxora/state_mi_schedules.py. 20b = 20a up to $10,000.
Entered, not computed: lines 19b, 22-24, 27, 29-32. Not built: Schedules W and NR, interest and penalty on line 36.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import state_mi_schedules as sch
from taxora._state_lines import count
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
RATE = Decimal("0.0425")
UNVERIFIED = ("UNVERIFIED: built from third-party copies of the 2025 Michigan MI-1040 form and instructions "
              "(official site refused access). Not final; check against the official 2025 forms before any use.")
SOURCES = ("https://www.incometaxpro.com/forms/2025/mi/mi-1040-form.pdf",
           "https://www.incometaxpro.com/forms/2025/mi/mi-1040-instructions.pdf",
           "https://www.incometaxpro.com/forms/2025/mi/mi-1040cr-form.pdf", "https://ftp.zillionforms.com/2025/I2542800996.PDF")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise refuse('State MI 1040', 'n/a', f"Michigan MI-1040 {label} cannot be negative.", f"Michigan MI-1040 {label} cannot be negative.")
    return m


ENTRY_TABLES = {"schedule_1_additions": sch.ADDITIONS, "schedule_1_subtractions": sch.SUBTRACTIONS, "standard_deduction": sch.STANDARD,
                "senior_investment": sch.INVESTMENT, "other_states": sch.OTHER_STATES, "property_tax_claim": sch.PROPERTY_TAX}
ENTRY_CAPTIONS = {
    "federal_agi": "Line 10: federal AGI", "exemptions": "Line 9a: exemptions", "special_exemptions": "Line 9b: special exemptions",
    "disabled_veterans": "Line 9c: disabled veterans", "stillbirths": "Line 9d: stillbirth certificates", "claimed_as_dependent": "Line 9e: claimed as a dependent",
    "additions": "Line 11, if no Schedule 1", "subtractions": "Line 13, if no Schedule 1", "schedule_1_additions": "Schedule 1: additions",
    "schedule_1_subtractions": "Schedule 1: subtractions", "standard_deduction": "Schedule 1 lines 25-26: Michigan standard deduction",
    "senior_investment": "Schedule 1 line 28: born before 1946", "joint": "Joint return", "other_states": "Line 18: tax paid to other states",
    "other_government_credit": "Line 18b, if already figured", "historic_credit": "Line 19b: historic preservation", "organ_donation_credit": "Line 20a: organ donation expenses",
    "contributions": "Line 22: contributions", "home_buyer_penalty": "Line 23: Form 5792 penalty", "use_tax": "Line 24: use tax (0 if none)",
    "property_tax_claim": "MI-1040CR: homestead property tax credit", "senior": "MI-1040CR line 5a: age 65 or older", "disabled": "MI-1040CR line 5b: disabled",
    "farmland": "MI-1040CR line 8: includes farmland", "property_tax_credit": "Line 26, if no MI-1040CR", "farmland_credit": "Line 27: farmland preservation",
    "federal_eitc": "Line 28a: federal earned income credit", "refundable_historic_credit": "Line 29: refundable historic", "flow_through_credit": "Line 30: flow-through entity tax",
    "withholding": "Line 31: Michigan tax withheld", "estimated_payments": "Line 32: estimated payments", "credit_forward": "Line 38: applied to 2026",
}


def compute_mi1040(*, federal_agi, exemptions, joint=False, claimed_as_dependent=False, special_exemptions=0,
                   disabled_veterans=0, stillbirths=0, additions="0", subtractions="0", schedule_1_additions=None,
                   schedule_1_subtractions=None, standard_deduction=None, senior_investment=None, other_states=(), property_tax_claim=None,
                   senior=False, disabled=False, farmland=False, other_government_credit="0",
                   historic_credit="0", organ_donation_credit="0", contributions="0", home_buyer_penalty="0",
                   use_tax=None, property_tax_credit="0", farmland_credit="0", federal_eitc="0",
                   refundable_historic_credit="0", flow_through_credit="0", withholding="0", estimated_payments="0",
                   credit_forward="0", part_year_or_nonresident=False, amended=False, reviewed=False):
    require_state_package("MI")
    if not reviewed:
        raise refuse('State MI 1040', 'n/a', "Michigan MI-1040 input must be reviewed.", "Michigan MI-1040 input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('State MI 1040', 'n/a', "Michigan MI-1040 part-year and nonresident returns (Schedule NR) are not supported.", "Michigan MI-1040 part-year and nonresident returns (Schedule NR) are not supported.")
    if amended:
        raise refuse('State MI 1040', 'n/a', "Michigan MI-1040 amended returns are not supported.", "Michigan MI-1040 amended returns are not supported.")
    if use_tax is None:
        raise refuse('State MI 1040', '24', "Michigan MI-1040 line 24 use tax must be entered (enter 0 when none is owed).", "Michigan MI-1040 line 24 use tax must be entered (enter 0 when none is owed).")
    for n, label in ((exemptions, "line 9a"), (special_exemptions, "line 9b"), (disabled_veterans, "line 9c"),
                     (stillbirths, "line 9d")):
        count("Michigan MI-1040", label + " count", n)
    exemptions, special_exemptions, disabled_veterans, stillbirths = (int(v) for v in (exemptions, special_exemptions, disabled_veterans, stillbirths))
    if claimed_as_dependent and exemptions:
        raise refuse('State MI 1040', '9a', "Michigan MI-1040 line 9a must be 0 when the filer can be claimed as a dependent.", "Michigan MI-1040 line 9a must be 0 when the filer can be claimed as a dependent.")
    l = {"9a": Decimal(5800) * exemptions, "9b": Decimal(3400) * special_exemptions,
         "9c": Decimal(500) * disabled_veterans, "9d": Decimal(5800) * stillbirths,
         "9e": Decimal(1500) if claimed_as_dependent else ZERO}
    l["9f"] = sum(l.values(), ZERO)
    l["10"] = _w(money(federal_agi))
    l["11"] = _a("line 11", additions)
    l["13"] = _a("line 13", subtractions)
    nested = {}
    if schedule_1_additions or schedule_1_subtractions or standard_deduction or senior_investment:
        if l["11"] or l["13"]:
            raise refuse('State MI 1040', '11', "Michigan MI-1040 lines 11 and 13: enter Schedule 1 or the totals, not both.", "Michigan MI-1040 lines 11 and 13: enter Schedule 1 or the totals, not both.")
        nested["schedule_1"] = one = sch.schedule_1("Michigan MI-1040", schedule_1_additions or dict(), schedule_1_subtractions or dict(), joint=joint,
                                                    exemptions=l["9a"] + l["9d"], standard=standard_deduction, investment=senior_investment)
        l["11"], l["13"] = one["9"], one["31"]
    l["12"] = l["10"] + l["11"]
    l["14"] = max(ZERO, l["12"] - l["13"])
    l["15"] = l["9f"]
    l["16"] = max(ZERO, l["14"] - l["15"])
    l["17"] = _w(l["16"] * RATE)
    l["18b"] = _a("line 18b", other_government_credit)
    l["19b"] = _a("line 19b", historic_credit)
    if other_states:
        if l["18b"]:
            raise refuse('State MI 1040', '18', "Michigan MI-1040 line 18: enter the other states or the credit, not both.", "Michigan MI-1040 line 18: enter the other states or the credit, not both.")
        found = [sch.other_state_credit("Michigan MI-1040", row, income=l["14"], tax=l["17"]) for row in other_states]
        l["18a"], l["18b"] = (sum((f[i] for f in found), ZERO) for i in (0, 1))
    l["20a"] = _a("line 20a", organ_donation_credit)
    l["20b"] = min(l["20a"], Decimal(10000))
    l["21"] = max(ZERO, l["17"] - l["18b"] - l["19b"] - l["20b"])
    l["22"] = _a("line 22", contributions)
    l["23"] = _a("line 23", home_buyer_penalty)
    l["24"] = _a("line 24", use_tax)
    l["25"] = l["21"] + l["22"] + l["23"] + l["24"]
    l["26"], l["27"] = _a("line 26", property_tax_credit), _a("line 27", farmland_credit)
    if property_tax_claim:
        if l["26"]:
            raise refuse('State MI 1040', '26', "Michigan MI-1040 line 26: enter MI-1040CR or the credit, not both.", "Michigan MI-1040 line 26: enter MI-1040CR or the credit, not both.")
        nested["mi1040cr"] = sch.property_tax_credit("Michigan", property_tax_claim, senior=senior, disabled=disabled, farmland=farmland)
        l["26"] = nested["mi1040cr"]["44"]
    l["28a"] = _a("line 28a", federal_eitc)
    l["28b"] = _w(l["28a"] * Decimal("0.30"))
    l["29"], l["30"] = _a("line 29", refundable_historic_credit), _a("line 30", flow_through_credit)
    l["31"], l["32"] = _a("line 31", withholding), _a("line 32", estimated_payments)
    l["34"] = sum((l[k] for k in ("26", "27", "28b", "29", "30", "31", "32")), ZERO)
    l["36"] = max(ZERO, l["25"] - l["34"])
    l["37"] = max(ZERO, l["34"] - l["25"])
    l["38"] = _a("line 38", credit_forward)
    if l["38"] > l["37"]:
        raise refuse('State MI 1040', '38', "Michigan MI-1040 line 38 credit forward cannot exceed the line 37 overpayment.", "Michigan MI-1040 line 38 credit forward cannot exceed the line 37 overpayment.")
    l["39"] = l["37"] - l["38"]
    l["verification"], l["sources"] = UNVERIFIED, SOURCES
    return {**l, **nested}
