"""Form 1120-IC-DISC (Rev. December 2025): taxable income and the Schedule J deemed distributions.

Source (pinned, data/irs-2025-pdf-sha256.json): f1120icd--2025.pdf (page 1 lines 1-7, Schedule E total,
Schedule J Parts I and II) and i1120icd--2025.pdf (line 9, the one-seventeenth distribution).

Gross income, special deductions, earnings and profits and the line 7 income attributable to receipts over
the $10 million maximum are reviewed entries. Not built: Schedules B, C, L, M, N, O, P and Q, Form 8404
interest and printing.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-IC-DISC"
SOURCES = {
    "f1120icd--2025.pdf": "f67984a0b27d54a422697b76a8d89a490761edf0800dfe9ecfdc63529fddce73",
    "i1120icd--2025.pdf": "d9cd941a059d89164acf5be84e9d11a5a72bef3c598fc16a91a4168d986556f8",
}
PAGE1 = ("1", "2", "4", "6a", "6b")
PART1 = ("1", "2", "3", "4", "10", "11", "14", "17a", "17b")


def _cents(value):
    return value.quantize(ZERO, ROUND_HALF_UP)


def taxable_income(entries, *, reviewed):
    require_reviewed(FORM, "1", reviewed)
    v = lines(FORM, entries, PAGE1)
    v["3"] = v["1"] - v["2"]
    v["5"] = v["3"] - v["4"]
    v["6c"] = v["6a"] + v["6b"]
    v["7"] = v["5"] - v["6c"]
    return {"lines": v, "sources": dict(SOURCES)}


def excess_receipts(*, export_receipts, days_in_year, income_attributable, reviewed, group_share="10000000"):
    """Part II. days_in_year: days in the tax year (365 or more counts as a full year)."""
    require_reviewed(FORM, "J-II-1", reviewed)
    if isinstance(days_in_year, bool) or not isinstance(days_in_year, int) or not 1 <= days_in_year <= 366:
        raise refuse(FORM, "J-II-4", "Days in the tax year are from 1 to 366.", "Count the days.")
    receipts = amount(FORM, "J-II-1", "qualified export receipts", export_receipts)
    maximum = amount(FORM, "J-II-3", "statutory maximum share", group_share)
    if maximum > 10000000:
        raise refuse(FORM, "J-II-3", "A member's share is at most $10,000,000.", "Correct line 3.")
    fraction = Decimal(1) if days_in_year >= 365 else Decimal(days_in_year) / 365
    five = _cents(maximum * fraction)
    six = max(receipts - five, ZERO)
    seven = amount(FORM, "J-II-7", "income on excess receipts", income_attributable) if six else ZERO
    return {"5": five, "6": six, "7": seven, "sources": dict(SOURCES)}


def deemed_distributions(entries, *, taxable_income_line7, excess_income, c_corporation_percent, reviewed):
    require_reviewed(FORM, "J-1", reviewed)
    v = lines(FORM, entries, PART1, signed=("14",))
    share = Decimal(str(c_corporation_percent))
    if not 0 <= share <= 100:
        raise refuse(FORM, "J-21", "The C corporation percentage is from 0 to 100.", "Correct line 21.")
    v["5"] = amount(FORM, "J-5", "excess receipts income", excess_income)
    v["6"] = amount(FORM, "J-6", "taxable income", taxable_income_line7, signed=True)
    v["7"] = v["1"] + v["2"] + v["3"] + v["4"] + v["5"]
    v["8"] = max(v["6"] - v["7"], ZERO)
    v["9"] = _cents(v["8"] * Decimal("0.0588235")) if share else ZERO
    v["12"] = v["7"] + v["10"] + v["11"]
    v["13"] = v["7"] + v["9"] + v["10"] + v["11"]
    earnings = max(v["14"], ZERO)
    v["15"], v["16"] = min(v["12"], earnings), min(v["13"], earnings)
    v["18"], v["19"] = v["15"] + v["17a"], v["16"] + v["17b"]
    v["20"], v["21"] = 100 - share, share
    v["22"] = _cents(v["18"] * v["20"] / 100)
    v["23"] = _cents(v["19"] * v["21"] / 100)
    v["24"] = v["22"] + v["23"]
    return {"lines": v, "sources": dict(SOURCES)}
