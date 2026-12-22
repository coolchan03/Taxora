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
Refused: unreviewed input, part-year, nonresident and safe harbor (Schedules NR/NRH), amended returns, filers who can
be claimed as a dependent, missing use tax.
Entered, not computed: lines 15a, 15b, itemized deductions, 20a, 23, 25a-25e, 30, 30a, 31, 32.
Not built: Schedules 1A, 1S, 2, A, CP, PTFC/STFC, Form 2210ME.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package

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
           "https://www.incometaxpro.com/forms/2025/me/1040me-instructions.pdf")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise ValueError(f"Maine 1040ME {label} cannot be negative.")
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
        raise ValueError("Maine 1040ME filing status must be one of " + ", ".join(STATUSES) + ".")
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


def compute_1040me(*, filing_status, federal_agi, exemptions, age_blind_count=0, additions="0", subtractions="0",
                   itemized_deductions=None, recapture="0", nonrefundable_credits="0", withholding="0",
                   estimated_payments="0", refundable_credits="0", property_tax_credit="0", sales_tax_credit="0",
                   use_tax=None, rental_sales_tax="0", contributions="0", estimated_tax_penalty="0",
                   credit_forward="0", claimed_as_dependent=False, nonresident_or_part_year=False, amended=False,
                   reviewed=False):
    require_state_package("ME")
    if not reviewed:
        raise ValueError("Maine 1040ME input must be reviewed.")
    if nonresident_or_part_year:
        raise ValueError("Maine 1040ME part-year, nonresident and safe harbor returns are not supported.")
    if amended:
        raise ValueError("Maine 1040ME amended returns are not supported.")
    if claimed_as_dependent:
        raise ValueError("Maine 1040ME filers who can be claimed as a dependent are not supported.")
    if filing_status not in STATUSES:
        raise ValueError("Maine 1040ME filing status must be one of " + ", ".join(STATUSES) + ".")
    if use_tax is None:
        raise ValueError("Maine 1040ME line 30 use tax must be entered (enter 0 when none is owed).")
    chart, max_exemptions, ded_phase, ex_phase, _ = STATUSES[filing_status]
    if type(exemptions) is not int or not 0 <= exemptions <= max_exemptions:
        raise ValueError(f"Maine 1040ME line 13 exemptions must be 0 to {max_exemptions}.")
    if type(age_blind_count) is not int or not 0 <= age_blind_count < len(chart):
        raise ValueError(f"Maine 1040ME age and blind count must be 0 to {len(chart) - 1}.")
    l = {"14": _w(money(federal_agi)), "15a": _a("line 15a", additions), "15b": _a("line 15b", subtractions)}
    l["16"] = l["14"] + l["15a"] - l["15b"]
    deduction = (Decimal(chart[age_blind_count]) if itemized_deductions is None
                 else _a("line 17", itemized_deductions))
    l["17"] = _phase(deduction, l["16"], *ded_phase)
    l["18"] = _phase(Decimal(EXEMPTION * exemptions), l["16"], *ex_phase)
    l["19"] = max(ZERO, l["16"] - l["17"] - l["18"])
    l["20"] = tax_on_income(filing_status, str(l["19"]))
    l["20a"] = _a("line 20a", recapture)
    l["22"] = l["20"] + l["20a"]
    l["23"] = _a("line 23", nonrefundable_credits)
    l["24"] = max(ZERO, l["22"] - l["23"])
    for line, value in (("25a", withholding), ("25b", estimated_payments), ("25c", refundable_credits),
                        ("25d", property_tax_credit), ("25e", sales_tax_credit)):
        l[line] = _a(f"line {line}", value)
    l["25f"] = sum((l[k] for k in ("25a", "25b", "25c", "25d", "25e")), ZERO)
    l["27"] = l["25f"]
    l["28"], l["29"] = max(ZERO, l["27"] - l["24"]), max(ZERO, l["24"] - l["27"])
    l["30"], l["30a"] = _a("line 30", use_tax), _a("line 30a", rental_sales_tax)
    l["31"], l["32"] = _a("line 31", contributions), _a("line 32", estimated_tax_penalty)
    other = l["30"] + l["30a"] + l["31"] + l["32"]
    l["33"] = max(ZERO, l["28"] - other)
    l["34a"] = _a("line 34a", credit_forward)
    if l["34a"] > l["33"]:
        raise ValueError("Maine 1040ME line 34a cannot exceed the line 33 net overpayment.")
    l["34b"] = l["33"] - l["34a"]
    l["35"] = max(ZERO, l["29"] + other - l["28"])
    l["verification"], l["sources"] = UNVERIFIED, SOURCES
    return l
