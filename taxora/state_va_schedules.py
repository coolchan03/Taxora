"""Virginia 2025 Schedule ADJ (Forms 760, 763 and 760PY), Schedule OSC and the shared worksheets.

Sources (pinned in data/va-2025-sources-sha256.json): Schedule ADJ, 763 ADJ, 760PY ADJ, Schedule OSC and the three booklets.
  ADJ 3 = 1 + 2a-2c; 7 = 4-6d; 9 = 8a-8c. Low-income credit: family income at or below the 2025 poverty guideline ($15,650 plus
  $5,500 a person) gives $300 an exemption. Earned income credit: 20% of the federal credit. Form 760 takes the larger of the
  refundable 20% and the nonrefundable $300 credit; Forms 763 and 760PY take the larger amount, limited to line 18 less OSC.
  OSC 8 = 3 / 4 (Form 763: 4 / 3) to one decimal place, 0.1% to 100%; 9 = 7 x 8 (763: 5 x 8); 10 = lesser of 5 (763: 7) and 9.
Refused: a low-income or earned income credit with an age deduction or an age 65 or blind exemption, more than two states,
  the border-state computation, a Form 763 credit for a state other than AZ, CA, DC or OR.
Not checked: the other disqualifying subtractions (codes 28, 38 and 39); the preparer confirms them.
"""
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, detail, form_lines, nonneg, whole
from taxora.entry_state_tables import Box, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

POVERTY_FIRST, POVERTY_EACH = 15650, 5500
CLAIMS = rows(Box("state", "Line 6: other state", "text", True), Box("income", "Line 3: income taxed by it", "text", True),
              Box("tax", "Line 5: tax paid to it", "text", True), ("status", "Line 1: filing status code there"),
              ("person", "Line 2: 1 you, 2 spouse, 3 both"), ("virginia_income", "Line 4, if not the whole return"),
              ("virginia_tax", "Line 7, if not the whole return"), limit=2)
ADDITIONS = form_lines("1 Interest on other states' obligations; 2a Conformity addition; 2b Other addition; 2c Other addition")
SUBTRACTIONS = form_lines("4 U.S. obligation income; 5a Your disability income; 5b Spouse disability income; "
                          "6a Conformity subtraction; 6b Other subtraction; 6c Other subtraction; 6d Other subtraction")
DEDUCTIONS = form_lines("8a Deduction; 8b Deduction; 8c Deduction")


def adjustments(prefix, additions, subtractions, deductions, out, suffix=""):
    """Schedule ADJ lines 1-9 into `out`; each argument is a typed total or {line: amount}. Returns the three totals."""
    require_state_package("VA")
    out["3" + suffix] = detail(prefix, "additions", additions, ("1", "2a", "2b", "2c"), out, suffix)
    out["7" + suffix] = detail(prefix, "subtractions", subtractions, ("4", "5a", "5b", "6a", "6b", "6c", "6d"), out, suffix)
    out["9" + suffix] = detail(prefix, "deductions", deductions, ("8a", "8b", "8c"), out, suffix, negative=("8a", "8b", "8c"))
    return out["3" + suffix], out["7" + suffix], out["9" + suffix]


def family_credit(prefix, form, out, *, family_income, family_size, exemptions, federal_eic, tax, disqualified):
    """Schedule ADJ lines 10-17: the low-income credit or the Virginia earned income credit. `tax` is line 18 less OSC."""
    require_state_package("VA")
    eic = nonneg(prefix, "federal earned income credit", federal_eic)
    if family_income is None and not eic:
        return ZERO
    if disqualified:
        raise refuse('State VA Schedules', '23', f"{prefix} line 23 cannot be claimed with an age deduction, an age 65 or blind exemption, or as a dependent.", f"{prefix} line 23 cannot be claimed with an age deduction, an age 65 or blind exemption, or as a dependent.")
    out["13"] = ZERO
    if family_income is not None:
        size = count(prefix, "family size", family_size)
        if size < 1:
            raise refuse('State VA Schedules', 'n/a', f"{prefix} the low-income credit needs the number of people in the family.", f"{prefix} the low-income credit needs the number of people in the family.")
        out["10"], out["11"] = whole(Decimal(str(family_income))), Decimal(size)
        if out["10"] <= POVERTY_FIRST + POVERTY_EACH * (size - 1):
            out["12"] = Decimal(exemptions)
            out["13"] = 300 * out["12"]
    out["14"] = eic
    earned = whole(eic * Decimal("0.20"))
    if form == "760":
        out["16b"] = earned
        out["17"] = max(earned, min(out["13"], max(ZERO, tax)))
    else:
        out["15"], out["16"] = earned, max(out["13"], earned)
        out["17"] = min(out["16"], max(ZERO, tax))
    return out["17"]


def other_state_credit(prefix, form, claims, virginia_income, virginia_tax):
    """Schedule OSC lines 1-21. Returns its lines; line 21 is the credit."""
    require_state_package("VA")
    if len(claims) > 2:
        raise refuse('State VA Schedules', 'n/a', f"{prefix} Schedule OSC takes two states; more need another schedule.", f"{prefix} Schedule OSC takes two states; more need another schedule.")
    l = {"21": ZERO}
    for start, claim in zip((0, 10), claims):
        state = str(claim.get("state", "")).strip().upper()
        if len(state) != 2 or not state.isalpha():
            raise refuse('State VA Schedules', '6', f"{prefix} Schedule OSC line 6 needs the two-letter state code.", f"{prefix} Schedule OSC line 6 needs the two-letter state code.")
        if form == "763" and state not in ("AZ", "CA", "DC", "OR"):
            raise refuse('State VA Schedules', 'n/a', f"{prefix} a nonresident may claim the credit only for AZ, CA, DC or OR.", f"{prefix} a nonresident may claim the credit only for AZ, CA, DC or OR.")
        k = lambda i: str(start + i)
        given = lambda name, default: default if not str(claim.get(name) or "").strip() else nonneg(prefix, "OSC", claim[name])
        l[k(1)], l[k(2)] = (Decimal(count(prefix, "OSC code", claim.get(n) or "1", 6)) for n in ("status", "person"))
        l[k(3)], l[k(5)] = nonneg(prefix, "OSC line 3", claim["income"]), nonneg(prefix, "OSC line 5", claim["tax"])
        l[k(4)], l[k(7)] = given("virginia_income", virginia_income), given("virginia_tax", virginia_tax)
        top, bottom = (l[k(4)], l[k(3)]) if form == "763" else (l[k(3)], l[k(4)])
        if top <= 0 or bottom <= 0:
            raise refuse('State VA Schedules', 'n/a', f"{prefix} Schedule OSC needs income taxed by both states.", f"{prefix} Schedule OSC needs income taxed by both states.")
        share = (top / bottom * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        l[k(8)] = min(Decimal("100.0"), max(Decimal("0.1"), share))
        l[k(8) + "-digits"] = l[k(8)] * 10                   # the form preprints the point
        l[k(9)] = whole((l[k(5)] if form == "763" else l[k(7)]) * l[k(8)] / 100)
        l[k(10)] = min(l[k(7)] if form == "763" else l[k(5)], l[k(9)])
        l["21"] += l[k(10)]
    return l


def birthday(prefix, value):
    """A date, "1955-03-01" or "03/01/1955"; None when blank."""
    require_state_package("VA")
    if value is None or isinstance(value, date):
        return value
    for style in ("%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(value.strip(), style).date()
        except ValueError:
            pass
    raise refuse('State VA Schedules', 'n/a', f"{prefix} dates are typed as MM/DD/YYYY.", f"{prefix} dates are typed as MM/DD/YYYY.")
