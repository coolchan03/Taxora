"""Schedule A (Form 990) 2025 Part III Support Schedule for Organizations Described in Section 509(a)(2):
Sections A-D (public support, total support, public support and investment income percentages, 33 1/3%
tests).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f990sa--2025.pdf Part III;
i990sa--2025.pdf (line 7a: amounts on lines 1, 2 and 3 from disqualified persons; line 7b: gross receipts on
lines 2 and 3 from a person or a government bureau other than a disqualified person that exceed the greater
of $5,000 or 1% of line 13 for the year, the excess is entered; line 11: a net loss is entered as 0; line 15
and 16: round to the nearest hundredth; line 17 and 18: round to the nearest whole percentage).
  6 = 1 + 2 + 3 + 4 + 5; 7c = 7a + 7b; 8 = 6 - 7c; 9 = 6; 10c = 10a + 10b; 13 = 9 + 10c + 11 + 12 (each
  year and column (f) = sum of the years); 15 = 8 (f) / 13 (f) to hundredths; 17 = 10c (f) / 13 (f) to a whole
  percent; 19a: line 15 above 33 1/3% and line 17 at most 33 1/3%; 19b: the 2024 percentages in the same way;
  otherwise line 20 (private foundation, see instructions).
Line 7a is entered per year (the list of disqualified persons stays with the organization). Line 7b is
computed from the payors listed per year: excess over the greater of $5,000 or 1% of that year's line 13.
Lines 15 and 17 are the rounded figures; "more than 33 1/3%" means the rounded 15 times 3 is above 100, and
"not more than" means the rounded 17 times 3 is at most 100.

Refused (ValueError): a missing or negative entry; line 13 column (f) of zero; a negative line 8; an
unreviewed input set.
Not built: Part II, Part I status, Parts IV-V, the line 12 "other income" explanation, and the identification
of disqualified persons.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
YEARS = (2021, 2022, 2023, 2024, 2025)
HUNDRED = Decimal("100")
FLOOR_7B = Decimal("5000.00")
ONE_PERCENT = Decimal("0.01")


def _amt(label, value):
    if value is None:
        raise refuse('Form 990', 'n/a', f"Missing Schedule A Part III entry: {label}; enter 0 if none.", f"Missing Schedule A Part III entry: {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('Form 990', 'n/a', f"Schedule A Part III {label} can't be negative.", f"Schedule A Part III {label} can't be negative.")
    return amount


def _row(label, cols):
    if set(cols) != set(YEARS):
        raise refuse('Form 990', 'n/a', f"Schedule A Part III {label}: enter all five years 2021-2025.", f"Schedule A Part III {label}: enter all five years 2021-2025.")
    vals = {y: _amt(f"{label} ({y})", cols[y]) for y in YEARS}
    return {**vals, "f": sum(vals.values(), ZERO)}


def part3(*, rows, payors_7b, first_five_years, line16_prior_public, line18_prior_investment,
          reviewed):
    """rows: {"1","2","3","4","5","7a","10a","10b","11","12": {year: amount}};
    payors_7b: [{"name", "years": {year: amount}}] (lines 2 and 3 receipts from other than
    disqualified persons)."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule A Part III requires an explicitly reviewed input set.", "Schedule A Part III requires an explicitly reviewed input set.")
    need = ("1", "2", "3", "4", "5", "7a", "10a", "10b", "11", "12")
    r = {k: _row(f"line {k}", rows[k]) for k in need}
    l6 = {y: sum((r[k][y] for k in ("1", "2", "3", "4", "5")), ZERO) for y in YEARS}
    l10c = {y: r["10a"][y] + r["10b"][y] for y in YEARS}
    l13 = {y: l6[y] + l10c[y] + r["11"][y] + r["12"][y] for y in YEARS}
    for d in (l6, l10c, l13):
        d["f"] = sum((d[y] for y in YEARS), ZERO)
    if l13["f"] <= 0:
        raise refuse('Form 990', '13', "Schedule A Part III line 13 column (f) must be above zero.", "Schedule A Part III line 13 column (f) must be above zero.")
    l7b = {y: ZERO for y in YEARS}
    for p in payors_7b:
        row = _row(f"payor {p.get('name')}", p["years"])
        for y in YEARS:
            threshold = max(FLOOR_7B, (l13[y] * ONE_PERCENT).quantize(Decimal("0.01"),
                                                                       rounding=ROUND_HALF_UP))
            l7b[y] += max(row[y] - threshold, ZERO)
    l7b["f"] = sum((l7b[y] for y in YEARS), ZERO)
    l7c = {y: r["7a"][y] + l7b[y] for y in YEARS}
    l7c["f"] = r["7a"]["f"] + l7b["f"]
    l8 = {y: l6[y] - l7c[y] for y in YEARS}
    l8["f"] = l6["f"] - l7c["f"]
    if any(v < 0 for v in l8.values()):
        raise refuse('Form 990', '8', "Schedule A Part III line 8 is below zero; lines 7a and 7b exceed line 6.", "Schedule A Part III line 8 is below zero; lines 7a and 7b exceed line 6.")
    out = {"6": l6, "7b": l7b, "7c": l7c, "8": l8, "10c": l10c, "13": l13}
    if first_five_years is True:
        out["status"] = "line 14: first five years; stop"
        return out
    l15 = (l8["f"] / l13["f"] * HUNDRED).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    l17 = (l10c["f"] / l13["f"] * HUNDRED).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    l16 = _amt("line 16", line16_prior_public)
    l18 = _amt("line 18", line18_prior_investment)
    out.update({"15": l15, "17": l17, "16": l16, "18": l18})
    if l15 * 3 > HUNDRED and l17 * 3 <= HUNDRED:
        out["status"] = "line 19a: 33 1/3% support tests, 2025"
    elif l16 * 3 > HUNDRED and l18 * 3 <= HUNDRED:
        out["status"] = "line 19b: 33 1/3% support tests, 2024"
    else:
        out["status"] = "line 20: private foundation (see instructions) unless Part II qualifies"
    return out
