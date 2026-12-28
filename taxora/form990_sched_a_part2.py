"""Schedule A (Form 990) 2025 Part II Support Schedule for Organizations Described in Sections
170(b)(1)(A)(iv) and 170(b)(1)(A)(vi): Sections A-C (public support, total support, percentage tests).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f990sa--2025.pdf Part II and
i990sa--2025.pdf (Line 5: contributions by each person over 2% of line 11 column (f), the worked example
with $12,000 and a $127,000 total; Line 14: rounded to the nearest hundredth of a percent, 58.3456% is
58.35%; 33 1/3% and 10% tests).
  4 = 1 + 2 + 3 (each column); 5 (column f) = sum over the listed donors of the donor's five-year total
  less 2% of line 11 column (f) when positive (no 2% limit for governmental units and publicly supported
  organizations: those donors are entered flagged); 6 (f) = 4 (f) - 5; 7 = 4; 11 = 7 + 8 + 9 + 10;
  14 = 6 (f) / 11 (f) as a percentage to two decimals (half-up); 33 1/3% needs line 14 at least 33.34
  after rounding (33.33 is below 100/3); 10% facts-and-circumstances needs the entered determination.
Columns are (a) 2021 through (e) 2025 and (f) total. Line 12 gross receipts is entered; line 15 is the
2024 Schedule A line 14 as filed. Test order follows the form: 13 (first five years), 16a, 16b, 17a, 17b,
then 18 (private foundation).

Refused (ValueError): a missing or negative entry; a donor with a year outside 2021-2025; line 11 column
(f) of zero (no percentage); a donor list whose total exceeds line 1 column (f); a donor without a stated 2% treatment; an unreviewed input set.
Not built: Part III (509(a)(2)), the Part I status and Part IV-V supporting organization schedules, and
the donor aggregation rules for related persons (donors are entered already aggregated).
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
YEARS = (2021, 2022, 2023, 2024, 2025)
TWO_PERCENT = Decimal("0.02")
HUNDRED = Decimal("100")


def _amt(label, value):
    if value is None:
        raise refuse('Form 990', 'n/a', f"Missing Schedule A Part II entry: {label}; enter 0 if none.", f"Missing Schedule A Part II entry: {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('Form 990', 'n/a', f"Schedule A Part II {label} can't be negative.", f"Schedule A Part II {label} can't be negative.")
    return amount


def _row(label, cols):
    if set(cols) != set(YEARS):
        raise refuse('Form 990', 'n/a', f"Schedule A Part II {label}: enter all five years 2021-2025.", f"Schedule A Part II {label}: enter all five years 2021-2025.")
    vals = {y: _amt(f"{label} ({y})", cols[y]) for y in YEARS}
    return {**vals, "f": sum(vals.values(), ZERO)}


def _pct(numer, denom):
    return (numer / denom * HUNDRED).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def part2(*, lines_1_2_3, lines_8_9_10, donors, line12, first_five_years,
          line15_prior_percentage, meets_10_percent_facts_2025, meets_10_percent_facts_2024,
          reviewed):
    """lines_1_2_3: {"1","2","3": {year: amount}}; lines_8_9_10 likewise; donors: [{"name",
    "years": {year: amount}, "exempt_from_2_percent": bool}]."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule A Part II requires an explicitly reviewed input set.", "Schedule A Part II requires an explicitly reviewed input set.")
    r = {k: _row(f"line {k}", lines_1_2_3[k]) for k in ("1", "2", "3")}
    r.update({k: _row(f"line {k}", lines_8_9_10[k]) for k in ("8", "9", "10")})
    l4 = {y: r["1"][y] + r["2"][y] + r["3"][y] for y in YEARS}
    l4["f"] = r["1"]["f"] + r["2"]["f"] + r["3"]["f"]
    l11 = {y: l4[y] + r["8"][y] + r["9"][y] + r["10"][y] for y in YEARS}
    l11["f"] = l4["f"] + r["8"]["f"] + r["9"]["f"] + r["10"]["f"]
    if l11["f"] <= 0:
        raise refuse('Form 990', '11', "Schedule A Part II line 11 column (f) must be above zero.", "Schedule A Part II line 11 column (f) must be above zero.")
    limit = (l11["f"] * TWO_PERCENT).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    l5 = ZERO
    listed = ZERO
    for d in donors:
        row = _row(f"donor {d.get('name')}", d["years"])
        listed += row["f"]
        if d.get("exempt_from_2_percent") is True:
            continue
        if d.get("exempt_from_2_percent") is not False:
            raise refuse('Form 990', 'n/a', f"Schedule A Part II donor {d.get('name')}: state whether the "
                             "2% limitation applies.", f"Schedule A Part II donor {d.get('name')}: state whether the "
                             "2% limitation applies.")
        l5 += max(row["f"] - limit, ZERO)
    if listed > r["1"]["f"]:
        raise refuse('Form 990', '1', "Schedule A Part II donors listed total more than line 1 column (f).", "Schedule A Part II donors listed total more than line 1 column (f).")
    l6 = l4["f"] - l5
    out = {"4": l4, "5": l5, "6": l6, "11": l11, "2_percent_limit": limit,
           "12": _amt("line 12", line12)}
    if first_five_years is True:
        out["status"] = "line 13: first five years; stop"
        return out
    l14 = _pct(l6, l11["f"])
    l15 = _amt("line 15", line15_prior_percentage)
    out["14"], out["15"] = l14, l15
    third = l14 * 3 >= HUNDRED
    third_prior = l15 * 3 >= HUNDRED
    if third:
        out["status"] = "line 16a: 33 1/3% support test, 2025"
    elif third_prior:
        out["status"] = "line 16b: 33 1/3% support test, 2024"
    elif l14 >= 10 and meets_10_percent_facts_2025 is True:
        out["status"] = "line 17a: 10% facts-and-circumstances test, 2025"
    elif l15 >= 10 and meets_10_percent_facts_2024 is True:
        out["status"] = "line 17b: 10% facts-and-circumstances test, 2024"
    else:
        out["status"] = "line 18: private foundation (see instructions) unless Part III qualifies"
    return out
