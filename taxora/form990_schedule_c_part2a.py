"""Schedule C (Form 990) 2025 Part II-A, Limits on Lobbying Expenditures (section 501(h) election): lines 1a-1i and the
4-year averaging period lines 2a-2f.

Sources (pinned): f990sc--2025.pdf (Part II-A) and i990sc--2025.pdf (Instructions for Schedule C (Form 990), Part II-A
line 2 notes: lines 2a, 2c, 2d, 2f carry each year's Part II-A lines 1f, 1c, 1g, 1a; column (e) holds the totals).
  1c = 1a + 1b; 1e = 1c + 1d;
  1f lobbying nontaxable amount by the form's table: not over 500,000: 20% of 1e; over 500,000 to 1,000,000:
    100,000 + 15% of the excess over 500,000; over 1,000,000 to 1,500,000: 175,000 + 10% of the excess over
    1,000,000; over 1,500,000 to 17,000,000: 225,000 + 5% of the excess over 1,500,000; over 17,000,000: 1,000,000;
  1g grassroots nontaxable = 25% of 1f; 1h = 1a - 1g and 1i = 1c - 1f, each floored at zero;
  2b lobbying ceiling = 150% of column (e) of 2a; 2e grassroots ceiling = 150% of column (e) of 2d; the organization
    satisfies the averaging tests only if column (e) of 2c is at most 2b and column (e) of 2f is at most 2e.
Percentages are applied to cents and rounded half-up. The affiliated group column (b) uses the same arithmetic on the
group totals: call this once per column.
Refused (ValueError): a negative amount; an averaging period that isn't the four years 2022-2025 each with all four
amounts; line 1j's Form 4720 answer missing when line 1h or 1i is above zero (or given when both are zero); an
unreviewed input set.
Not built: affiliated-group "limited control" apportionment, the exceptions that skip lines 2a-2f (a first-year
election or a first-year organization), Parts I, III and IV, and Part II-B.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
YEARS = (2022, 2023, 2024, 2025)


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 990', 'n/a', f"Schedule C Part II-A {label} cannot be negative.", f"Schedule C Part II-A {label} cannot be negative.")
    return m


def _r(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def nontaxable_amount(line1e):
    e = Decimal(line1e)
    if e <= 500000:
        return _r(e * Decimal("0.20"))
    if e <= 1000000:
        return _r(Decimal(100000) + (e - 500000) * Decimal("0.15"))
    if e <= 1500000:
        return _r(Decimal(175000) + (e - 1000000) * Decimal("0.10"))
    if e <= 17000000:
        return _r(Decimal(225000) + (e - 1500000) * Decimal("0.05"))
    return Decimal("1000000.00")


def part2a_limits(*, line1a, line1b, line1d, form4720_filed_4911, reviewed):
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule C Part II-A requires an explicitly reviewed input set.", "Schedule C Part II-A requires an explicitly reviewed input set.")
    a, b, d = _a("line 1a", line1a), _a("line 1b", line1b), _a("line 1d", line1d)
    c = a + b
    e = c + d
    f = nontaxable_amount(e)
    g = _r(f * Decimal("0.25"))
    h, i = max(ZERO, a - g), max(ZERO, c - f)
    if (h > 0 or i > 0) != (form4720_filed_4911 is not None):
        raise refuse('Form 990', '1j', "Schedule C line 1j (Form 4720 for section 4911 tax) is answered only when line 1h or 1i "
                         "is above zero.", "Schedule C line 1j (Form 4720 for section 4911 tax) is answered only when line 1h or 1i "
                         "is above zero.")
    if form4720_filed_4911 is not None and not isinstance(form4720_filed_4911, bool):
        raise refuse('Form 990', '1j', "Schedule C line 1j needs a Yes/No answer.", "Schedule C line 1j needs a Yes/No answer.")
    return {"1c": c, "1e": e, "1f": f, "1g": g, "1h": h, "1i": i, "excess_lobbying": i > 0,
            "excess_grassroots": h > 0}


def part2a_averaging(*, years, reviewed):
    """years: {2022: {"2a": amount, "2c": ..., "2d": ..., "2f": ...}, ...} for each of 2022-2025."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule C Part II-A requires an explicitly reviewed input set.", "Schedule C Part II-A requires an explicitly reviewed input set.")
    if tuple(sorted(years)) != YEARS:
        raise refuse('Form 990', '2a', "Schedule C lines 2a-2f need the four years 2022, 2023, 2024 and 2025.", "Schedule C lines 2a-2f need the four years 2022, 2023, 2024 and 2025.")
    tot = {k: ZERO for k in ("2a", "2c", "2d", "2f")}
    for y in YEARS:
        for k in tot:
            if k not in years[y]:
                raise refuse('Form 990', 'see message', f"Schedule C line {k} is missing for {y}; enter 0 if none.", f"Schedule C line {k} is missing for {y}; enter 0 if none.")
            tot[k] += _a(f"line {k} {y}", years[y][k])
    b, e = _r(tot["2a"] * Decimal("1.5")), _r(tot["2d"] * Decimal("1.5"))
    return {"column_e": tot, "2b": b, "2e": e, "lobbying_test_met": tot["2c"] <= b,
            "grassroots_test_met": tot["2f"] <= e}
