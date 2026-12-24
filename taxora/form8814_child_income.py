"""Form 8814 (2025), Parents' Election To Report Child's Interest and Dividends: lines 1a-15 for one child.

Sources (pinned): f8814--2025 and i8814 (data/irs-v1-sources-sha256.json).
  line 4 = 1a + 2a + 3: $2,700 or less skips lines 5-12; $13,500 or more means the form can't be filed (refused).
  line 5 = 2,700; line 6 = 4 - 5; if 2b and 3 are both zero, line 11 = 0 and line 12 = line 6;
  line 7 = 2b / 4 and line 8 = 3 / 4 (decimals to 6 places); line 9 = 6 x 7; line 10 = 6 x 8 (cent, half up); line 11 = 9 + 10;
  line 12 = 6 - 11 (to Schedule 1 line 8z); line 13 = 1,350; line 14 = 4 - 13, not below zero;
  line 15 = 14 x 10% when 14 is less than 1,350, otherwise 135 (tax for Form 1040 line 16, box 1).
Line C (more than one Form 8814): one form per child; `elections` adds the line 12 and line 15 amounts of all of them
(i8814 2025, Lines 12 and 15).
Refused (ValueError): line 4 of $13,500 or more; 2b above 2a; negative amounts; the line 1a difference from 1099 reporting (entered as given); an unreviewed input.
Not built: nominee reporting adjustments, Alaska Permanent Fund detail, foreign tax credit and the Form 1040 line 16 box handling.
"""
from decimal import Decimal

from taxora.money import CENT, money

ZERO = Decimal("0.00")
BASE = Decimal("2700.00")
UNTAXED = Decimal("1350.00")
LIMIT = Decimal("13500.00")
FRAC = Decimal("0.000001")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 8814 {label} cannot be negative.")
    return m


def _c(x):
    return x.quantize(CENT, rounding="ROUND_HALF_UP")


def election(*, taxable_interest, tax_exempt_interest="0", ordinary_dividends="0", qualified_dividends="0",
             capital_gain_distributions="0", more_than_one_form=False, reviewed):
    if reviewed is not True:
        raise ValueError("Form 8814 requires an explicitly reviewed input set.")
    if type(more_than_one_form) is not bool:
        raise ValueError("Form 8814 line C: more_than_one_form must be True or False.")
    l1a, l1b = _a("line 1a", taxable_interest), _a("line 1b", tax_exempt_interest)
    l2a, l2b, l3 = _a("line 2a", ordinary_dividends), _a("line 2b", qualified_dividends), _a("line 3", capital_gain_distributions)
    if l2b > l2a:
        raise ValueError("Form 8814 line 2b can't exceed line 2a.")
    l4 = l1a + l2a + l3
    if l4 >= LIMIT:
        raise ValueError("Form 8814 line 4 is $13,500 or more: do not file; the child files a return.")
    r = {"line1a": l1a, "line1b": l1b, "line4": l4}
    if l4 <= BASE:
        r["line12"] = ZERO
    else:
        l6 = l4 - BASE
        r["line6"] = l6
        if l2b == 0 and l3 == 0:
            r.update(line11=ZERO, line12=l6)
        else:
            l7, l8 = (l2b / l4).quantize(FRAC), (l3 / l4).quantize(FRAC)
            l9, l10 = _c(l6 * l7), _c(l6 * l8)
            r.update(line7=l7, line8=l8, line9=l9, line10=l10, line11=l9 + l10, line12=l6 - (l9 + l10))
    l14 = max(ZERO, l4 - UNTAXED)
    r["line14"] = l14
    r["line15"] = _c(l14 * Decimal("0.10")) if l14 < UNTAXED else Decimal("135.00")
    return r


def elections(children):
    """One Form 8814 per child (line C checked when there is more than one). Returns the forms and the totals of
    lines 9, 10, 12 and 15 that go to the parents' return (i8814 2025: lines 12 and 15 are added across the forms)."""
    if not isinstance(children, (list, tuple)) or not children:
        raise ValueError("Form 8814: list one entry for each child.")
    many = len(children) > 1
    forms = []
    for n, kid in enumerate(children, 1):
        if not isinstance(kid, dict):
            raise ValueError(f"Form 8814 child {n}: give that child's Form 8814 entries.")
        if "more_than_one_form" in kid and kid["more_than_one_form"] is not many:
            raise ValueError(f"Form 8814 child {n}: line C must be checked exactly when more than one form is filed.")
        forms.append(election(**{**kid, "more_than_one_form": many}))
    totals = {k: sum((f.get(k, ZERO) for f in forms), ZERO) for k in ("line9", "line10", "line12", "line15")}
    return {"forms": forms, "line_c": many, "totals": totals}
