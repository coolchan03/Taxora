"""Rhode Island 2025 Form RI-1040 (full-year resident): lines 1-18, bounded. UNVERIFIED.

UNVERIFIED SECONDARY SOURCE: tax.ri.gov answered HTTP 403, so every rule below comes from third-party copies.
It is not pinned, not counted as verified, and must not be presented as final. Official sources control.
  https://www.incometaxpro.com/forms/2025/ri/ri-1040-form.pdf (prints "2025 Form RI-1040", revised 07/2025)
  https://www.incometaxpro.com/forms/2025/ri/ri-1040-instructions.pdf (2025 resident instructions)
  https://ftp.zillionforms.com/2025/I2556001050.PDF (2025 instructions with worksheets and tax table)

Rules read: standard deduction $10,900 single/MFS, $21,800 MFJ/qualifying widow(er), $16,350 HOH; exemption $5,100 each
(zero when claimed by another). Over $254,250 of line 3 both are reduced: 80/60/40/20% for each started $7,250 of
excess, zero above $29,000 of excess. 7 = 3 - 4 - 6, not below zero. Line 8 under $100,000: printed table ($50 rows,
tax at the row midpoint, $0 for the first row; all other rows of the copy were checked against this); $100,000 and
over: computation worksheet (3.75%, 4.75% less $799, 5.99% less $3,051.46). 9a = lesser of line 8 and 25% of the
federal child care credit.
Whole dollars, 50 cents and over rounds up (rounding rule not located in the copies).
Refused: unreviewed input, part-year and nonresident filers (use RI-1040NR), amended returns, missing use tax or mandate penalty.
Schedule II (line 9b), Schedule EIC, Form RI-1040H and Form RI-1040NR are in taxora/state_ri_schedules.py.
Entered, not computed: lines 2, 9c, 10b, 11, 12a, 12b, 14a-14c, 14e, 14f, 15b. Not built: Schedules M, CR, U, RI-6238, RI-2210.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora._state_lines import count
from taxora.entry_state_tables import record
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
STANDARD = {"single": 10900, "mfj": 21800, "qw": 21800, "mfs": 10900, "hoh": 16350}
UNVERIFIED = ("UNVERIFIED: built from third-party copies of the 2025 Rhode Island RI-1040 form and instructions "
              "(official site refused access). Not final; check against the official 2025 forms before any use.")
SOURCES = ("https://www.incometaxpro.com/forms/2025/ri/ri-1040-form.pdf",
           "https://www.incometaxpro.com/forms/2025/ri/ri-1040-instructions.pdf",
           "https://ftp.zillionforms.com/2025/I2556001050.PDF")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise refuse('State RI 1040', 'n/a', f"Rhode Island RI-1040 {label} cannot be negative.", f"Rhode Island RI-1040 {label} cannot be negative.")
    return m


def _phase(amount, agi):
    excess = agi - 254250
    if excess <= 0:
        return amount
    if excess > 29000:
        return ZERO
    steps = int((excess / 7250).to_integral_value(rounding=ROUND_CEILING))
    return _w(amount * (5 - steps) / 5)


def tax_on_income(taxable_income):
    """Line 8 tax from the table (under $100,000) or the computation worksheet."""
    require_state_package("RI")
    x = _a("taxable income", taxable_income)
    if x < 50:
        return ZERO
    if x < 100000:
        x = (x // 50) * 50 + 25
    if x <= 79900:
        return _w(x * Decimal("0.0375"))
    if x <= 181650:
        return _w(x * Decimal("0.0475") - Decimal(799))
    return _w(x * Decimal("0.0599") - Decimal("3051.46"))


ENTRY_TABLES = {"other_state": record(("state", "Line 28: state", "text"), ("income", "Line 24: income taxed there"), ("tax", "Line 28: tax paid"))}
ENTRY_CAPTIONS = {
    "federal_agi": "Line 1: federal AGI", "exemptions": "Line 6: exemptions", "modifications": "Line 2: modifications, Schedule M",
    "claimed_as_dependent": "Can be claimed as a dependent", "federal_care_credit": "Line 20: federal child care credit",
    "other_state": "Schedule II: tax paid to another state", "other_state_credit": "Line 9b, if already figured", "other_credits": "Line 9c: Schedule CR credits",
    "recapture": "Line 10b: recapture", "contributions": "Line 11: contributions", "use_tax": "Line 12a: use tax (0 if none)",
    "mandate_penalty": "Line 12b: mandate penalty (0 if none)", "withholding": "Line 14a: RI tax withheld", "estimated_payments": "Line 14b: estimated payments",
    "property_tax_relief": "Line 14c: property tax relief, RI-1040H", "federal_eitc": "Schedule EIC: federal credit", "earned_income_credit": "Line 14d, if already figured",
    "lead_paint_credit": "Line 14e: lead paint credit", "other_payments": "Line 14f: other payments", "underestimating_interest": "Line 15b: RI-2210 interest",
    "credit_to_estimated": "Line 18: applied to 2026",
}


def compute_ri1040(*, filing_status, federal_agi, exemptions, modifications="0", claimed_as_dependent=False,
                   federal_care_credit="0", other_state=None, federal_eitc="0", other_state_credit="0", other_credits="0", recapture="0",
                   contributions="0", use_tax=None, mandate_penalty=None, withholding="0", estimated_payments="0",
                   property_tax_relief="0", earned_income_credit="0", lead_paint_credit="0", other_payments="0",
                   underestimating_interest="0", credit_to_estimated="0", part_year_or_nonresident=False,
                   amended=False, reviewed=False):
    require_state_package("RI")
    from taxora import state_ri_schedules as sch
    if not reviewed:
        raise refuse('State RI 1040', 'n/a', "Rhode Island RI-1040 input must be reviewed.", "Rhode Island RI-1040 input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('State RI 1040', 'n/a', "Rhode Island part-year and nonresident returns go on Form RI-1040NR, not RI-1040.", "Rhode Island part-year and nonresident returns go on Form RI-1040NR, not RI-1040.")
    if amended:
        raise refuse('State RI 1040', 'n/a', "Rhode Island RI-1040 amended returns are not supported.", "Rhode Island RI-1040 amended returns are not supported.")
    if filing_status not in STANDARD:
        raise refuse('State RI 1040', 'n/a', "Rhode Island RI-1040 filing status must be one of " + ", ".join(STANDARD) + ".", "Rhode Island RI-1040 filing status must be one of " + ", ".join(STANDARD) + ".")
    if use_tax is None or mandate_penalty is None:
        raise refuse('State RI 1040', '12a', "Rhode Island RI-1040 lines 12a use tax and 12b mandate penalty must be entered "
                         "(enter 0 when none is owed).", "Rhode Island RI-1040 lines 12a use tax and 12b mandate penalty must be entered "
                         "(enter 0 when none is owed).")
    exemptions = count("Rhode Island RI-1040", "line 6 exemptions", exemptions)
    if claimed_as_dependent and exemptions:
        raise refuse('State RI 1040', 'n/a', "Rhode Island RI-1040 exemptions must be 0 when the filer can be claimed by another.", "Rhode Island RI-1040 exemptions must be 0 when the filer can be claimed by another.")
    l = {"1": _w(money(federal_agi)), "2": _w(money(modifications))}
    l["3"] = l["1"] + l["2"]
    l["4"] = _phase(Decimal(STANDARD[filing_status]), l["3"])
    l["5"] = max(ZERO, l["3"] - l["4"])
    l["6"] = _phase(Decimal(5100 * exemptions), l["3"])
    l["7"] = max(ZERO, l["5"] - l["6"])
    l["8"] = tax_on_income(str(l["7"]))
    l["9a"] = min(l["8"], _w(_a("federal child care credit", federal_care_credit) * Decimal("0.25")))
    l["9b"], l["9c"] = _a("line 9b", other_state_credit), _a("line 9c", other_credits)
    if other_state:
        if l["9b"]:
            raise refuse('State RI 1040', '9b', "Rhode Island RI-1040 line 9b: enter Schedule II or the credit, not both.", "Rhode Island RI-1040 line 9b: enter Schedule II or the credit, not both.")
        l["9b"] = sch.other_state_credit("Rhode Island RI-1040", other_state, tax=l["8"] - l["9a"], modified_agi=l["3"])
    l["9d"] = l["9a"] + l["9b"] + l["9c"]
    l["10a"] = max(ZERO, l["8"] - l["9d"])
    l["10b"], l["11"] = _a("line 10b", recapture), _a("line 11", contributions)
    l["12a"], l["12b"] = _a("line 12a", use_tax), _a("line 12b", mandate_penalty)
    l["13a"] = l["10a"] + l["10b"] + l["11"] + l["12a"] + l["12b"]
    for line, value in (("14a", withholding), ("14b", estimated_payments), ("14c", property_tax_relief),
                        ("14d", earned_income_credit), ("14e", lead_paint_credit), ("14f", other_payments)):
        l[line] = _a(f"line {line}", value)
    if money(federal_eitc):
        if l["14d"]:
            raise refuse('State RI 1040', '14d', "Rhode Island RI-1040 line 14d: enter the federal credit or the Rhode Island credit, not both.", "Rhode Island RI-1040 line 14d: enter the federal credit or the Rhode Island credit, not both.")
        l["14d"] = sch.earned_income_credit("Rhode Island RI-1040", federal_eitc)
    l["14g"] = sum((l[k] for k in ("14a", "14b", "14c", "14d", "14e", "14f")), ZERO)
    l["14i"] = l["14g"]
    l["15a"] = max(ZERO, l["13a"] - l["14i"])
    l["15b"] = _a("line 15b", underestimating_interest)
    over = l["14i"] - l["13a"]
    l["16"] = max(ZERO, over - l["15b"])
    l["15c"] = max(ZERO, l["13a"] - l["14i"] + l["15b"])
    l["18"] = _a("line 18", credit_to_estimated)
    if l["18"] > l["16"]:
        raise refuse('State RI 1040', '18', "Rhode Island RI-1040 line 18 cannot exceed the line 16 overpayment.", "Rhode Island RI-1040 line 18 cannot exceed the line 16 overpayment.")
    l["17"] = l["16"] - l["18"]
    l["verification"], l["sources"] = UNVERIFIED, SOURCES
    return l
