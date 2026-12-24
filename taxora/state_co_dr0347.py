"""Colorado 2025 Form DR 0347, Child and Dependent Care Expenses Credit (and the Low-Income Child Care Expenses
credit), lines 2e-14, to DR 0104CR line 2.

Source (pinned in data/co-2025-sources-sha256.json): DR0347_2025.pdf (DR 0347 09/10/25, sha256 90720aaf...), read
2026-12-24:
  Not allowed for a nonresident or married filing separately. 2e = qualified expenses of the listed children (for
  the low-income credit, children over 12 are left out); 3 = the smallest of 2e, 2f (your earned income) and, on a
  joint return, 2g; 4 = federal AGI, over $60,000 gives no credit; 5 = federal Form 2441 line 9a (recorded);
  6 = federal Form 1040 line 18.
  Part III (a federal care credit was claimed, line 6 over zero, AGI $60,000 or less): 8 = Form 2441 line 11,
    9 = 8 x 0.50.
  Part IV (line 6 zero and AGI $25,000 or less): 11 = 3 x 0.25; 12 = the smaller of 11 and Table A ($500 for one
    qualifying child, $1,000 for two or more).
  Part V (part-year): 13 = DR 0104PN line 34 (at most 100%); 14 = 9 or 12 x 13.
Whole dollars, 50 cents up. A child is under 13 at the end of 2025 when born in 2013 or later.
Refused: an unreviewed input, more than four children (the form says to file electronically).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "Colorado DR 0347"
ZERO = Decimal("0")


def _whole(x):
    return Decimal(x).quantize(Decimal("1"), ROUND_HALF_UP)


def _amount(label, v, allow_none=False):
    if v in (None, "") and allow_none:
        return None
    try:
        x = Decimal(str(v if v not in (None, "") else "0").replace(",", ""))
    except Exception:
        raise ValueError(f"{_P} {label}: enter an amount.") from None
    if not x.is_finite() or x < 0:
        raise ValueError(f"{_P} {label}: enter an amount of zero or more.")
    return _whole(x)


def compute_dr0347(*, federal_agi, children, earned_income, spouse_earned_income=None, joint=False,
                   married_filing_separately=False, nonresident=False, federal_2441_line9a="0",
                   federal_2441_line11="0", federal_1040_line18="0", part_year_percentage=None, reviewed=False):
    require_state_package("CO")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    if not isinstance(children, (list, tuple)) or not children:
        raise ValueError(f"{_P} Part II takes the qualifying children or dependents.")
    if len(children) > 4:
        raise ValueError(f"{_P}: more than four qualifying persons are filed electronically; not supported.")
    l = {"not_allowed": bool(nonresident or married_filing_separately)}
    rows = []
    for n, ch in enumerate(children, 1):
        ch = dict(ch)
        if set(ch) - {"year_of_birth", "expenses"}:
            raise ValueError(f"{_P} line 2 child {n}: give year_of_birth and expenses.")
        try:
            born = int(ch.get("year_of_birth"))
        except (TypeError, ValueError):
            raise ValueError(f"{_P} line 2 child {n}: enter the year of birth.") from None
        rows.append((born, _amount(f"line 2 child {n} expenses", ch.get("expenses"))))
    l["2f"] = _amount("line 2(f)", earned_income)
    if joint:
        l["2g"] = _amount("line 2(g)", spouse_earned_income)
    l["4"] = _whole(Decimal(str(federal_agi).replace(",", "")))
    l["5"], l["6"] = _amount("line 5", federal_2441_line9a), _amount("line 6", federal_1040_line18)
    l["8_federal_2441_line11"] = _amount("line 8", federal_2441_line11)
    credit = ZERO
    low_income = l["6"] == 0 and l["4"] <= 25000 and not l["8_federal_2441_line11"]
    kept = [(b, e) for b, e in rows if b >= 2013] if low_income else rows
    l["2e"] = sum((e for _, e in kept), ZERO)
    l["3"] = min([l["2e"], l["2f"]] + ([l["2g"]] if joint else []))
    if l["not_allowed"] or l["4"] > 60000:
        pass
    elif l["8_federal_2441_line11"] and l["6"] > 0:
        l["7"], l["8"] = Decimal("0.50"), l["8_federal_2441_line11"]
        credit = l["9"] = _whole(l["8"] * l["7"])
    elif low_income:
        l["10"] = Decimal("0.25")
        l["11"] = _whole(l["3"] * l["10"])
        l["table_a"] = Decimal(1000 if len(kept) >= 2 else 500 if kept else 0)
        credit = l["12"] = min(l["11"], l["table_a"])
    if part_year_percentage not in (None, ""):
        pct = min(Decimal(str(part_year_percentage)), Decimal(100))
        if pct < 0:
            raise ValueError(f"{_P} line 13: the percentage cannot be negative.")
        l["13"] = pct
        credit = l["14"] = _whole(credit * pct / 100)
    l["credit"] = credit
    return l
