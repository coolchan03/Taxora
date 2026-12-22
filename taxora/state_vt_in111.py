"""Vermont 2025 Form IN-111 (full-year resident): lines 1-32, bounded. UNVERIFIED.

UNVERIFIED SECONDARY SOURCE: tax.vermont.gov answered HTTP 403, so every rule below comes from third-party copies.
It is not pinned, not counted as verified, and must not be presented as final. Official sources control.
  https://www.incometaxpro.com/forms/2025/vt/in-111-form.pdf (Rev. 10/25, prints "2025 Form IN-111")
  https://www.incometaxpro.com/forms/2025/vt/in-111-instructions.pdf (2025 booklet with tax tables and schedules)

Rules read: standard deduction $7,650 single/MFS, $15,300 MFJ/qualifying widow(er), $11,450 HOH, plus $1,250 per age
or blind box; exemption $5,300 each; 7 = 3 - 6, not below zero. Line 8 under $75,000 of taxable income follows the
printed table ($100 rows, tax at the row midpoint; $0 for the first row; all 750 rows of the copy were checked against
this); $75,000 and over uses the rate schedule. When line 1 is over $150,000, line 8 is the greater of 3% of line 1
less U.S. obligation interest and the rate schedule on line 7. 12 = 5% of line 11; 13 = lesser of 12 and $1,000.
Whole dollars, nearest.
Refused: unreviewed input, part-year and nonresident (IN-113), amended returns, missing use tax, more boxes than the
filing status allows.
Entered, not computed: lines 2, 9, 17, 18, 21, 22, 24e, 26a-26d, 31.
Not built: Schedules IN-112, IN-113, IN-117, IN-119, the worksheets.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package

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
UNVERIFIED = ("UNVERIFIED: built from third-party copies of the 2025 Vermont IN-111 form and instructions "
              "(official site refused access). Not final; check against the official 2025 forms before any use.")
SOURCES = ("https://www.incometaxpro.com/forms/2025/vt/in-111-form.pdf",
           "https://www.incometaxpro.com/forms/2025/vt/in-111-instructions.pdf")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise ValueError(f"Vermont IN-111 {label} cannot be negative.")
    return m


def tax_on_income(filing_status, taxable_income, *, use_schedule=False):
    """Line 8 tax from the table (under $75,000) or the rate schedule."""
    require_state_package("VT")
    if filing_status not in STATUSES:
        raise ValueError("Vermont IN-111 filing status must be one of " + ", ".join(STATUSES) + ".")
    x = _a("taxable income", taxable_income)
    if x < 75000 and not use_schedule:
        if x < 100:
            return ZERO
        x = (x // 100) * 100 + 50
    for over, base, rate in SCHEDULES[filing_status]:
        if x > over or over == 0:
            return _w(base + (x - over) * Decimal(rate))


def compute_in111(*, filing_status, federal_agi, modifications="0", age_blind_boxes=0, self_exemption=True,
                  spouse_exemption=False, dependents=0, us_obligation_interest="0", tax_adjustment="0",
                  charitable_contributions="0", other_state_credit="0", vermont_credits="0",
                  child_care_contribution="0", use_tax=None, contributions="0", withholding="0",
                  estimated_payments="0", refundable_credits="0", real_estate_withholding="0",
                  credit_to_estimated="0", credit_to_property_tax="0", estimated_tax_charge="0",
                  part_year_or_nonresident=False, amended=False, reviewed=False):
    require_state_package("VT")
    if not reviewed:
        raise ValueError("Vermont IN-111 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("Vermont IN-111 part-year and nonresident returns (Schedule IN-113) are not supported.")
    if amended:
        raise ValueError("Vermont IN-111 amended returns are not supported.")
    if filing_status not in STATUSES:
        raise ValueError("Vermont IN-111 filing status must be one of " + ", ".join(STATUSES) + ".")
    if use_tax is None:
        raise ValueError("Vermont IN-111 line 22 use tax must be entered (enter 0 when none is owed).")
    standard, max_boxes = STATUSES[filing_status]
    if type(age_blind_boxes) is not int or not 0 <= age_blind_boxes <= max_boxes:
        raise ValueError(f"Vermont IN-111 age and blind boxes must be 0 to {max_boxes}.")
    if type(dependents) is not int or dependents < 0:
        raise ValueError("Vermont IN-111 line 5c must be a whole number, zero or more.")
    if spouse_exemption and filing_status != "mfj":
        raise ValueError("Vermont IN-111 line 5b is allowed only on a joint return.")
    l = {"1": _w(money(federal_agi)), "2": _w(money(modifications))}
    l["3"] = l["1"] + l["2"]
    l["4"] = Decimal(standard + 1250 * age_blind_boxes)
    l["5d"] = Decimal(bool(self_exemption) + bool(spouse_exemption) + dependents)
    l["5e"] = l["5d"] * 5300
    l["6"] = l["4"] + l["5e"]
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
    l["16"] = l["14"]
    l["17"], l["18"] = _a("line 17", other_state_credit), _a("line 18", vermont_credits)
    l["19"] = l["17"] + l["18"]
    l["20"] = max(ZERO, l["16"] - l["19"])
    l["21"], l["22"] = _a("line 21", child_care_contribution), _a("line 22", use_tax)
    l["23"] = l["20"] + l["21"] + l["22"]
    l["24e"] = _a("line 24e", contributions)
    l["25"] = l["23"] + l["24e"]
    l["26a"], l["26b"] = _a("line 26a", withholding), _a("line 26b", estimated_payments)
    l["26c"], l["26d"] = _a("line 26c", refundable_credits), _a("line 26d", real_estate_withholding)
    l["26f"] = l["26a"] + l["26b"] + l["26c"] + l["26d"]
    l["27"] = max(ZERO, l["26f"] - l["25"])
    l["28a"], l["28b"] = _a("line 28a", credit_to_estimated), _a("line 28b", credit_to_property_tax)
    if l["28a"] + l["28b"] > l["27"]:
        raise ValueError("Vermont IN-111 lines 28a and 28b cannot exceed the line 27 overpayment.")
    l["29"] = l["27"] - l["28a"] - l["28b"]
    l["30"] = max(ZERO, l["25"] - l["26f"])
    l["31"] = _a("line 31", estimated_tax_charge)
    if l["31"] and l["27"]:
        raise ValueError("Vermont IN-111 line 31 with an overpayment is not supported.")
    l["32"] = l["30"] + l["31"]
    l["verification"], l["sources"] = UNVERIFIED, SOURCES
    return l
