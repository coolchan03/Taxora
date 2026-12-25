"""Florida 2025 Form F-1120 Schedules I-IV (standard three-factor taxpayers).

Sources (pinned in data/fl-2025-sources-sha256.json): f1120.pdf (R. 01/26) pages 3-5 and f1120n.pdf, "Apportionment of Adjusted Federal Income",
"Florida Net Operating Loss Carryover Deductions" and "Schedule IV".
  Schedule I line 26 = lines 1-25 (page 1 line 3). Schedule II line 13 = lines 1-12 (page 1 line 5).
  Schedule III-B: 6 = (beginning + end) / 2 of lines 1-4; 7 = 8 x net annual rent; 8 = 6 + 7.
  Schedule III-A: each factor = within Florida / everywhere to six decimals; weighted to six decimals at property 25%, payroll 25%, sales 50%.
    Property or payroll everywhere zero: the other is 33-1/3% and sales 66-2/3%; sales zero: property and payroll 50% each; two zero: the
    remaining factor is 100%.
  Schedule IV: 3 = line 1 x line 2; line 4 NOL: other carryovers (lines 5-7) apply first, then pre-2018 losses against 100%, then post-2017
    losses against 80% of what remains; 8 = 4 + 5 + 6 + 7; 9 = 3 - 8.
Readings: whole dollars, halves rounded up in size. A negative line 3 takes no carryover deduction.
Refused (ValueError): unreviewed input, unknown schedule lines, a Florida amount above everywhere, all three denominators zero, insurance or
transportation apportionment (Schedule III-D), carryovers (lines 5-7) above line 3.
Entered, not computed: each Schedule I and II line, carryover balances and their expiry (pre-2018 losses last 20 years), lines 5-7.
Not built: Schedules III-D, V, R, the consolidated computations and the special industry formulas.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
SIX = Decimal("0.000001")
PROPERTY_LINES = ("1", "2", "3", "4")


def _reviewed(label, reviewed):
    if not reviewed:
        raise refuse('State FL F1120 Schedules', 'n/a', f"Florida F-1120 {label} input must be reviewed.", f"Florida F-1120 {label} input must be reviewed.")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v, signed=False):
    m = _w(money(v if isinstance(v, str) else str(v)))
    if m < 0 and not signed:
        raise refuse('State FL F1120 Schedules', 'n/a', f"Florida F-1120 {label} cannot be negative.", f"Florida F-1120 {label} cannot be negative.")
    return m


def _sum_schedule(name, entered, count):
    allowed = [str(n) for n in range(1, count + 1)]
    unknown = sorted(set(entered) - set(allowed))
    if unknown:
        raise refuse('State FL F1120 Schedules', 'see message', f"Florida F-1120 {name} has no enterable line {', '.join(unknown)}.", f"Florida F-1120 {name} has no enterable line {', '.join(unknown)}.")
    lines = {k: _a(f"{name} line {k}", entered.get(k, "0"), signed=True) for k in allowed}
    return lines, sum(lines.values(), ZERO)


def schedules_i_ii(*, schedule_i=None, schedule_ii=None, reviewed=False):
    require_state_package("FL")
    _reviewed("Schedules I and II", reviewed)
    s1, t1 = _sum_schedule("Schedule I", dict(schedule_i or {}), 25)
    s2, t2 = _sum_schedule("Schedule II", dict(schedule_ii or {}), 12)
    s1["26"], s2["13"] = t1, t2
    return {"schedule_i": s1, "schedule_ii": s2}


def property_factor_amounts(*, florida_beginning, florida_end, everywhere_beginning, everywhere_end,
                            florida_annual_rent="0", everywhere_annual_rent="0", reviewed=False):
    """Schedule III-B; each beginning/end argument maps lines '1'-'4' to original cost."""
    require_state_package("FL")
    _reviewed("Schedule III-B", reviewed)
    out = {}
    for key, beg, end, rent in (("a", florida_beginning, florida_end, florida_annual_rent),
                                ("b", everywhere_beginning, everywhere_end, everywhere_annual_rent)):
        totals = []
        for data in (beg, end):
            unknown = sorted(set(data) - set(PROPERTY_LINES))
            if unknown:
                raise refuse('State FL F1120 Schedules', 'see message', f"Florida F-1120 Schedule III-B has no enterable line {', '.join(unknown)}.", f"Florida F-1120 Schedule III-B has no enterable line {', '.join(unknown)}.")
            totals.append(sum((_a("Schedule III-B property", data.get(k, "0")) for k in PROPERTY_LINES), ZERO))
        out["6" + key] = _w(sum(totals, ZERO) / 2)
        out["7" + key] = _a("Schedule III-B rent", rent) * 8
        out["8" + key] = out["6" + key] + out["7" + key]
    if out["8a"] > out["8b"]:
        raise refuse('State FL F1120 Schedules', 'n/a', "Florida F-1120 Schedule III-B Florida property cannot exceed everywhere property.", "Florida F-1120 Schedule III-B Florida property cannot exceed everywhere property.")
    return out


def apportionment_fraction(*, property_florida, property_everywhere, payroll_florida, payroll_everywhere,
                           sales_florida, sales_everywhere, insurance_or_transportation=False, reviewed=False):
    require_state_package("FL")
    _reviewed("Schedule III-A", reviewed)
    if insurance_or_transportation:
        raise refuse('State FL F1120 Schedules', 'n/a', "Florida F-1120 Schedule III-D special apportionment fractions are not supported.", "Florida F-1120 Schedule III-D special apportionment fractions are not supported.")
    pairs = {}
    for name, num, den in (("property", property_florida, property_everywhere), ("payroll", payroll_florida, payroll_everywhere),
                           ("sales", sales_florida, sales_everywhere)):
        n, d = _a(f"{name} factor Florida", num), _a(f"{name} factor everywhere", den)
        if n > d:
            raise refuse('State FL F1120 Schedules', 'n/a', f"Florida F-1120 Schedule III-A {name} Florida amount cannot exceed everywhere.", f"Florida F-1120 Schedule III-A {name} Florida amount cannot exceed everywhere.")
        pairs[name] = (n, d)
    present = [k for k, (_, d) in pairs.items() if d]
    if not present:
        raise refuse('State FL F1120 Schedules', 'n/a', "Florida F-1120 Schedule III-A all three denominators are zero; no fraction can be figured.", "Florida F-1120 Schedule III-A all three denominators are zero; no fraction can be figured.")
    one = Decimal(1)
    if len(present) == 3:
        weights = {"property": Decimal("0.25"), "payroll": Decimal("0.25"), "sales": Decimal("0.5")}
    elif len(present) == 1:
        weights = {present[0]: one}
    elif "sales" in present:
        other = present[0] if present[0] != "sales" else present[1]
        weights = {other: one / 3, "sales": one * 2 / 3}
    else:
        weights = {"property": Decimal("0.5"), "payroll": Decimal("0.5")}
    out = {}
    for name, (n, d) in pairs.items():
        factor = (n / d).quantize(SIX, rounding=ROUND_HALF_UP) if d else ZERO
        out[name] = factor
        out[name + "_weighted"] = (factor * weights.get(name, ZERO)).quantize(SIX, rounding=ROUND_HALF_UP)
    out["line4"] = sum((out[k + "_weighted"] for k in pairs), ZERO)
    return out


def schedule_iv(*, adjusted_federal_income, apportionment, nol_pre_2018="0", nol_post_2017="0", capital_loss="0",
                charitable="0", benefit_plan="0", reviewed=False):
    require_state_package("FL")
    _reviewed("Schedule IV", reviewed)
    fraction = Decimal(str(apportionment))
    if not fraction.is_finite() or not 0 <= fraction <= 1:
        raise refuse('State FL F1120 Schedules', '2', "Florida F-1120 Schedule IV line 2 fraction must be 0 to 1.", "Florida F-1120 Schedule IV line 2 fraction must be 0 to 1.")
    l1 = _a("Schedule IV line 1", adjusted_federal_income, signed=True)
    l3 = _w(l1 * fraction)
    l5, l6, l7 = _a("line 5", capital_loss), _a("line 6", charitable), _a("line 7", benefit_plan)
    other = l5 + l6 + l7
    if other > max(ZERO, l3):
        raise refuse('State FL F1120 Schedules', '5', "Florida F-1120 Schedule IV lines 5-7 cannot exceed line 3.", "Florida F-1120 Schedule IV lines 5-7 cannot exceed line 3.")
    remaining = max(ZERO, l3) - other
    pre = min(_a("pre-2018 NOL", nol_pre_2018), remaining)
    post = min(_a("post-2017 NOL", nol_post_2017), _w((remaining - pre) * Decimal("0.8")))
    l4 = pre + post
    l8 = l4 + other
    return {"line1": l1, "line2": fraction, "line3": l3, "line4": l4, "line4_pre_2018": pre, "line4_post_2017": post,
            "line5": l5, "line6": l6, "line7": l7, "line8": l8, "line9": l3 - l8}
