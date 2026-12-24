"""Form 8996 (Rev. December 2021), Qualified Opportunity Fund: the 90% investment standard and the penalty.

Sources: Form 8996 (Rev. 12-2021), https://www.irs.gov/pub/irs-pdf/f8996.pdf, and the Instructions for
Form 8996 (Rev. December 2024), https://www.irs.gov/pub/irs-pdf/i8996.pdf (both read 2026-12-24):
  - Part VI line 2 (6-month test QOZ property) = Part V columns (b) and (c) + Part VI column (c); line 3
    (year-end test) = Part V columns (d) and (e) + Part VI column (f); Part VII continues Part VI, so its
    rows are given with Part VI's;
  - Part II lines 9 and 12: line 7 / line 8 and line 10 / line 11 "as a decimal to two places", third
    place 5 or more rounding up (Example 6: 0.895 enters as 0.90); "Enter -0- if lines 7 and 8 are
    blank" (the first QOF year when the 6-month period starting with the line 4 month ends after the
    tax year, Example 5);
  - Part III line 13 = 9 + 12; line 14 = line 13 / 2.0, or line 13 when lines 7-9 are blank, to two
    places; line 15: zero when line 14 is 0.90 or more, otherwise the Part IV penalty;
  - Part IV, for each month the fund was a QOF (Month 1 is the line 4 month in the first year): line 2 =
    total assets x 0.90; line 4 = line 2 - QOZ property, not below zero; line 6 = line 4 x the
    underpayment rate for the month's quarter (line 5, the annual rate); line 7 = line 6 / 12.0
    ("Round up to two decimal places", printed form; read as rounding up to the cent); line 8 adds the
    line 7 amounts.
The underpayment rate for each month is entered (instructions, Part IV line 5: published quarterly).
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora.individual_payroll import guided
from taxora.money import money
from taxora.source_registry import require_verified

ZERO = Decimal("0.00")
HUNDREDTH = Decimal("0.01")
NINETY = Decimal("0.90")


def _fail(line, message, fix):
    raise guided("Form 8996", line, message, fix)


def _amt(line, value):
    if isinstance(value, bool) or value is None:
        _fail(line, f"Line {line} needs an amount.", f"Enter line {line}.")
    try:
        v = money(str(value) if isinstance(value, Decimal) else value)
    except Exception:
        _fail(line, f"Line {line} must be an amount in dollars and cents.", f"Enter line {line} as an amount.")
    if v < 0:
        _fail(line, f"Line {line} can't be negative.", "Enter zero or more.")
    return v


def _ratio(num, den, line):
    if den == 0:
        _fail(line, f"Line {line}: total assets can't be zero when QOZ property is entered.", "Enter the total assets.")
    return (num / den).quantize(HUNDREDTH, ROUND_HALF_UP)


def qoz_property(part5, part6):
    """part5: [{qoz, b, c, d, e}] owned/leased QOZ business property; part6: [{qoz, ein, c, f}] QOZ stock or
    partnership interests (Part VII rows included). Returns Part VI lines 2 and 3."""
    for rows, keys, part in ((part5, {"qoz", "b", "c", "d", "e"}, "Part V"), (part6, {"qoz", "ein", "c", "f"}, "Part VI")):
        if type(rows) is not list or any(type(r) is not dict or set(r) != keys for r in rows):
            _fail(part, f"{part} rows need " + ", ".join(sorted(keys)) + ".", f"Give each {part} row those keys.")
    six = sum((_amt("Part V (b)", r["b"]) + _amt("Part V (c)", r["c"]) for r in part5), ZERO) \
        + sum((_amt("Part VI (c)", r["c"]) for r in part6), ZERO)
    year_end = sum((_amt("Part V (d)", r["d"]) + _amt("Part V (e)", r["e"]) for r in part5), ZERO) \
        + sum((_amt("Part VI (f)", r["f"]) for r in part6), ZERO)
    return {"2": six, "3": year_end}


def calculate(*, part5, part6, line8_total_assets_6m, line11_total_assets_ye, six_month_test_applies=True,
              months=None):
    """six_month_test_applies: False in a first QOF year whose 6-month period ends after the tax year (lines 7-9
    blank). months: [{"total_assets": amount, "qoz_property": amount, "rate": annual percent}] for Part IV, one
    per month the fund was a QOF in the tax year, needed only when line 14 is below 0.90."""
    require_verified("f8996", 2025)
    require_verified("i8996", 2025)
    vi = qoz_property(part5, part6)
    lines = {}
    if six_month_test_applies:
        lines["7"], lines["8"] = vi["2"], _amt("8", line8_total_assets_6m)
        lines["9"] = _ratio(lines["7"], lines["8"], "9")
    else:
        if vi["2"] or line8_total_assets_6m not in (None, "0", "0.00", ZERO):
            _fail("7-9", "Lines 7 through 9 are blank when the first 6-month period doesn't end in the tax year.",
                  "Leave the 6-month amounts out.")
        lines["7"] = lines["8"] = None
        lines["9"] = ZERO
    lines["10"], lines["11"] = vi["3"], _amt("11", line11_total_assets_ye)
    lines["12"] = _ratio(lines["10"], lines["11"], "12")
    lines["13"] = lines["9"] + lines["12"]
    lines["14"] = (lines["13"] / 2 if six_month_test_applies else lines["13"]).quantize(HUNDREDTH, ROUND_HALF_UP)
    met = lines["14"] >= NINETY
    part4 = None
    if met:
        lines["15"] = ZERO
    else:
        if type(months) is not list or not 1 <= len(months) <= 12:
            _fail("15", "Line 14 is below 0.90, so Part IV needs each month the fund was a QOF (1 to 12).",
                  "Give months with total_assets, qoz_property and rate for each month.")
        part4 = []
        for i, m in enumerate(months, 1):
            if type(m) is not dict or set(m) != {"total_assets", "qoz_property", "rate"}:
                _fail(f"Part IV month {i}", "Each month needs total_assets, qoz_property and rate.", "Give those keys.")
            l1, l3 = _amt(f"Part IV month {i} line 1", m["total_assets"]), _amt(f"Part IV month {i} line 3", m["qoz_property"])
            try:
                rate = Decimal(str(m["rate"]))
            except Exception:
                rate = Decimal("-1")
            if not ZERO < rate < 100:
                _fail(f"Part IV month {i} line 5", "Line 5 is the annual underpayment rate as a percent, such as 7.",
                      "Enter the rate for the month's quarter.")
            l2 = (l1 * NINETY).quantize(HUNDREDTH, ROUND_HALF_UP)
            l4 = max(l2 - l3, ZERO)
            l6 = (l4 * rate / 100).quantize(HUNDREDTH, ROUND_HALF_UP)
            l7 = (l6 / 12).quantize(HUNDREDTH, ROUND_CEILING)
            part4.append({"1": l1, "2": l2, "3": l3, "4": l4, "5": rate, "6": l6, "7": l7})
        lines["15"] = sum((m["7"] for m in part4), ZERO)
    return {"lines": lines, "part6": vi, "part4": part4, "met_90_percent": met,
            "source": "Form 8996 (Rev. 12-2021); Instructions for Form 8996 (Rev. 12-2024)"}
