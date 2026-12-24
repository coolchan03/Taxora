"""Form 4972 (2025): 20% capital gain election and 10-year tax option for one recipient.

Source (pinned, data/irs-2025-pdf-sha256.json): f4972--2025.pdf (lines 1-30, the instructions printed on
pages 2-4 and the Tax Rate Schedule for lines 24 and 27). Line 20 is rounded to four places (the form says
at least three).

Not built: multiple recipients, the NUA and death benefit worksheets (enter their results on lines 6, 8
and 9) and printing.

tax_year=2026: f4972--2026.pdf (sha256 2968f25a...): the same lines 1-30 and the same Tax Rate Schedule, printed on that file.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, require_reviewed

FORM = "Form 4972"
SOURCES = {
    "f4972--2025.pdf": "d3e05491dca9f7783b31e26148f9da02502ddc895e9ec80e4849e2b9796404ab",
}
SOURCES_2026 = {
    "f4972--2026.pdf": "2968f25a528882666de3dab99ed9cf48ea8841e0fdbf6f409a71a4b419d4aa99",
}
# (over, tax at that amount, rate on the excess)
SCHEDULE = tuple((Decimal(a), Decimal(b), Decimal(c)) for a, b, c in (
    ("0", "0", "0.11"), ("1190", "130.90", "0.12"), ("2270", "260.50", "0.14"), ("4530", "576.90", "0.15"),
    ("6690", "900.90", "0.16"), ("9170", "1297.70", "0.18"), ("11440", "1706.30", "0.20"),
    ("13710", "2160.30", "0.23"), ("17160", "2953.80", "0.26"), ("22880", "4441.00", "0.30"),
    ("28600", "6157.00", "0.34"), ("34320", "8101.80", "0.38"), ("42300", "11134.20", "0.42"),
    ("57190", "17388.00", "0.48"), ("85790", "31116.00", "0.50")))


def _cents(value):
    return value.quantize(ZERO, ROUND_HALF_UP)


def schedule_tax(value):
    over, base, rate = next(row for row in reversed(SCHEDULE) if value > row[0] or row[0] == 0)
    return _cents(base + (value - over) * rate)


def figure(*, entire_balance, rolled_over, born_before_1936_qualifies, used_before, reviewed,
           capital_gain="0", use_10_year, ordinary="0", death_benefit_exclusion="0", annuity_value="0",
           estate_tax="0", tax_year=2025):
    """born_before_1936_qualifies: a yes on line 3 or 4. ordinary is line 8."""
    if tax_year not in (2025, 2026):
        raise refuse(FORM, "1", "Form 4972 is built for 2025 and 2026.", "Use tax year 2025 or 2026.")
    require_reviewed(FORM, "1", reviewed)
    for line, ok, fix in (("1", entire_balance is True, "entire balance"), ("2", rolled_over is False, "rollover"),
                          ("4", born_before_1936_qualifies is True, "birth date and 5-year tests"),
                          ("5a", used_before is False, "earlier use")):
        if not ok:
            raise refuse(FORM, line, f"Part I ({fix}) does not allow Form 4972.", "Report it on the return instead.")
    v = {name: amount(FORM, name, f"line {name}", value) for name, value in
         (("6", capital_gain), ("8", ordinary), ("9", death_benefit_exclusion), ("11", annuity_value),
          ("18", estate_tax))}
    v["7"] = _cents(v["6"] * Decimal("0.20"))
    v["29"] = ZERO
    if use_10_year:
        if v["9"] > min(v["8"], Decimal(5000)):
            raise refuse(FORM, "9", "The death benefit exclusion is at most $5,000 and line 8.", "Correct line 9.")
        v["10"] = v["8"] - v["9"]
        v["12"] = v["10"] + v["11"]
        if v["12"] < 70000:
            v["13"] = min(_cents(v["12"] / 2), Decimal(10000))
            v["14"] = max(v["12"] - 20000, ZERO)
            v["15"] = _cents(v["14"] * Decimal("0.20"))
            v["16"] = v["13"] - v["15"]
        else:
            v["16"] = ZERO
        v["17"] = v["12"] - v["16"]
        v["19"] = max(v["17"] - v["18"], ZERO)
        v["23"] = _cents(v["19"] * Decimal("0.10"))
        v["24"] = schedule_tax(v["23"])
        v["25"] = v["24"] * 10
        v["29"] = v["25"]
        if v["11"]:
            v["20"] = (v["11"] / v["12"]).quantize(Decimal("0.0001"), ROUND_HALF_UP)
            v["21"] = _cents(v["16"] * v["20"])
            v["22"] = v["11"] - v["21"]
            v["26"] = _cents(v["22"] * Decimal("0.10"))
            v["27"] = schedule_tax(v["26"])
            v["28"] = v["27"] * 10
            v["29"] = max(v["25"] - v["28"], ZERO)
    v["30"] = v["7"] + v["29"]
    sources = dict(SOURCES) if tax_year == 2025 else dict(SOURCES_2026)
    return {"lines": v, "tax_year": tax_year, "sources": sources}
