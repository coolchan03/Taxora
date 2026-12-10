"""Schedule 1 (Form 1040) 2025, rough draft: additional income (lines 1-10) and adjustments (11-26).

Printed captions checked against f1040s1--2025.pdf. Line 9 = lines 8a-8z; line 10 = lines 1-7 and 9
(Form 1040 line 8). Line 25 = lines 24a-24z; line 26 = lines 11-23 and 25 (Form 1040 line 10).
Caller supplies each amount. Refused: lines whose rules depend on other forms beyond the amount
supplied (for example 8889, 3903, 4797 detail, Schedule SE half-tax computation); those are amounts only.
Rough draft: not reviewed against an OpenTaxSolver routine (none for Schedule 1 in the 2025 package).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

INCOME_LINES = ("1", "2a", "3", "4", "5", "6", "7", "8a", "8b", "8c", "8d", "8e", "8f", "8g", "8h",
                "8i", "8j", "8k", "8l", "8m", "8n", "8o", "8p", "8q", "8r", "8s", "8t", "8u", "8v",
                "8w", "8x", "8y", "8z")
ADJUSTMENT_LINES = ("11", "12", "13", "14", "15", "16", "17", "18", "19a", "20", "21", "22", "23")
OTHER_ADJUSTMENT_LINES = tuple(f"24{c}" for c in "abcdefghijklmnopqrstuvwxyz")


class Schedule1Error(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Schedule1Error(f"Schedule 1 {label}: {exc}") from None
    if v < 0:
        raise Schedule1Error(f"Schedule 1 {label} cannot be negative (losses are not entered here).")
    return v


def _q(d):
    return d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def schedule1(income=None, adjustments=None, other_adjustments=None):
    income = dict(income or {})
    adjustments = dict(adjustments or {})
    other_adjustments = dict(other_adjustments or {})
    for label, given, allowed in (("income", income, INCOME_LINES), ("adjustment", adjustments, ADJUSTMENT_LINES),
                                  ("other adjustment", other_adjustments, OTHER_ADJUSTMENT_LINES)):
        bad = set(given) - set(allowed)
        if bad:
            raise Schedule1Error(f"Unknown Schedule 1 {label} line(s): {sorted(bad)}.")
    inc = {k: _amt(income.get(k, "0"), f"line {k}") for k in INCOME_LINES}
    adj = {k: _amt(adjustments.get(k, "0"), f"line {k}") for k in ADJUSTMENT_LINES}
    oth = {k: _amt(other_adjustments.get(k, "0"), f"line {k}") for k in OTHER_ADJUSTMENT_LINES}

    line9 = sum((inc[k] for k in INCOME_LINES if k.startswith("8")), Decimal("0"))
    line10 = sum((inc[k] for k in ("1", "2a", "3", "4", "5", "6", "7")), Decimal("0")) + line9
    line25 = sum(oth.values(), Decimal("0"))
    line26 = sum(adj.values(), Decimal("0")) + line25

    out = {f"income.{k}": _fmt(v) for k, v in inc.items()}
    out.update({f"adjustment.{k}": _fmt(v) for k, v in adj.items()})
    out.update({"9": _fmt(line9), "10": _fmt(line10), "25": _fmt(line25), "26": _fmt(line26),
                "form1040_line8": _fmt(line10), "form1040_line10": _fmt(line26),
                "schema": "taxora/schedule1-draft/2025", "can_file": False, "rough_draft": True})
    return out


def _fmt(d):
    return f"{_q(d):.2f}"
