"""Alabama 2025 Form 20C: page 1 lines 1-19 and the Schedule A totals.

Sources (pinned in data/al-2025-sources-sha256.json): 25f20c.pdf (form), 25f20cinstr.pdf (instructions).
  Schedule A: line 6c = 6a - 6b; line 11 = lines 1-5 + 6c + 7-10; line 25 = lines 12-24; line 26 = 11 - 25 (page 1 line 3).
  Line 4 = 1 + 2 + 3 (line 2 is the federal NOL deduction included in line 1, added back).
  Line 5 is Schedule C column E: nonbusiness income is negative, nonbusiness loss positive. Line 6 = 4 + 5.
  Line 8 = 6 x line 7 (apportionment percentage). Line 9 is Schedule C column F: income positive, loss negative.
  Line 10 = 8 + 9; line 12 = 10 - 11a - 11b; line 13 NOL, not to exceed line 12 (instructions); line 14 = 12 - 13.
  Line 15 = 6.5% x line 14; line 16 LIFO deferral, not to exceed line 15 (instructions); line 17 = 15 - 16; line 19 = 17 - 18.
Readings: a line 14 loss carries no tax. The instructions state no rounding rule, so lines 8 and 15 round half away
from zero to the cent.
Refused (ValueError): line 13 above line 12 (or any NOL on a loss), line 16 above line 15, line 18 above line 17
(nonrefundable credits), Schedule A line 6b above 6a, negative entries where the line has no sign, a factor outside
0 to 100, unreviewed input.
Entered, not computed: lines 1, 2, 5, 7 (Schedule D-1), 9, 11a (Schedule E), 11b, 13 (Schedule B), 16, 18 (Schedule BC)
and each Schedule A line.
Not built: lines 20-22, Schedules AB, B, B-1, C, D, E, BC, the Business Privilege Tax.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")
RATE = Decimal("0.065")
ADDITIONS = ("1", "2", "3", "4", "5", "6a", "6b", "7", "8", "9", "10")
DEDUCTIONS = tuple(str(n) for n in range(12, 25))


def _signed(label, value):
    if isinstance(value, str) and value.startswith("-"):
        return -_nonneg(label, value[1:])
    if type(value) is int and value < 0:
        return -_nonneg(label, -value)
    return _nonneg(label, value)


def _nonneg(label, value):
    try:
        amount = money(value)
    except ValueError:
        amount = None
    if amount is None or amount < 0:
        raise refuse('State AL Form20C', 'n/a', f"Alabama Form 20C {label} must be a non-negative amount with at most two decimals.", f"Alabama Form 20C {label} must be a non-negative amount with at most two decimals.")
    return amount


def _cents(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_20c(*, line1_federal_taxable_income, apportionment_percent, schedule_a=None, line2_federal_nol="0",
                line5_nonbusiness_everywhere="0", line9_nonbusiness_alabama="0", line11a_federal_tax="0",
                line11b_health_premiums="0", line13_nol="0", line16_lifo_deferral="0", line18_credits="0",
                reviewed=False):
    """Return page 1 lines 1-19 keyed by line, with Schedule A under 'A'."""
    require_state_package("AL")
    if not reviewed:
        raise refuse('State AL Form20C', 'n/a', "Alabama Form 20C input must be reviewed.", "Alabama Form 20C input must be reviewed.")
    entered = dict(schedule_a or {})
    unknown = sorted(set(entered) - set(ADDITIONS) - set(DEDUCTIONS))
    if unknown:
        raise refuse('State AL Form20C', 'see message', f"Alabama Form 20C Schedule A has no enterable line {', '.join(unknown)}.", f"Alabama Form 20C Schedule A has no enterable line {', '.join(unknown)}.")
    a = {k: _nonneg(f"Schedule A line {k}", entered.get(k, "0")) for k in ADDITIONS + DEDUCTIONS}
    if a["6b"] > a["6a"]:
        raise refuse('State AL Form20C', '6b', "Alabama Form 20C Schedule A line 6b exempt amount cannot exceed line 6a.", "Alabama Form 20C Schedule A line 6b exempt amount cannot exceed line 6a.")
    a["6c"] = a["6a"] - a["6b"]
    a["11"] = sum((a[k] for k in ADDITIONS if k not in ("6a", "6b")), ZERO) + a["6c"]
    a["25"] = sum((a[k] for k in DEDUCTIONS), ZERO)
    a["26"] = a["11"] - a["25"]

    try:
        percent = Decimal(str(apportionment_percent)) if not isinstance(apportionment_percent, (bool, float)) else None
    except ArithmeticError:
        percent = None
    if percent is None or not percent.is_finite() or not 0 <= percent <= 100:
        raise refuse('State AL Form20C', '7', "Alabama Form 20C line 7 apportionment factor must be a percentage from 0 to 100.", "Alabama Form 20C line 7 apportionment factor must be a percentage from 0 to 100.")

    out = {"A": a, "1": _signed("line 1", line1_federal_taxable_income), "2": _nonneg("line 2", line2_federal_nol),
           "3": a["26"], "5": _signed("line 5", line5_nonbusiness_everywhere), "7": percent,
           "9": _signed("line 9", line9_nonbusiness_alabama), "11a": _signed("line 11a", line11a_federal_tax),
           "11b": _nonneg("line 11b", line11b_health_premiums), "13": _nonneg("line 13", line13_nol),
           "16": _nonneg("line 16", line16_lifo_deferral), "18": _nonneg("line 18", line18_credits)}
    out["4"] = out["1"] + out["2"] + out["3"]
    out["6"] = out["4"] + out["5"]
    out["8"] = _cents(out["6"] * percent / 100)
    out["10"] = out["8"] + out["9"]
    out["12"] = out["10"] - out["11a"] - out["11b"]
    if out["13"] > max(out["12"], ZERO):
        raise refuse('State AL Form20C', '13', "Alabama Form 20C line 13 NOL deduction cannot exceed line 12.", "Alabama Form 20C line 13 NOL deduction cannot exceed line 12.")
    out["14"] = out["12"] - out["13"]
    out["15"] = _cents(max(out["14"], ZERO) * RATE)
    if out["16"] > out["15"]:
        raise refuse('State AL Form20C', '16', "Alabama Form 20C line 16 LIFO deferral cannot exceed line 15.", "Alabama Form 20C line 16 LIFO deferral cannot exceed line 15.")
    out["17"] = out["15"] - out["16"]
    if out["18"] > out["17"]:
        raise refuse('State AL Form20C', '18', "Alabama Form 20C line 18 nonrefundable credits cannot exceed line 17.", "Alabama Form 20C line 18 nonrefundable credits cannot exceed line 17.")
    out["19"] = out["17"] - out["18"]
    return out
