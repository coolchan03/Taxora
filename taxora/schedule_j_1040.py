"""Schedule J (Form 1040) 2025, Income Averaging for Individuals With Income From Farming or Fishing, lines 1-23.

Sources (pinned, data/irs-2025-pdf-sha256.json):
- f1040sj--2025.pdf, sha256 5c888d02d8f12d997a6f3bcfc07896e28a6914f99b5732610619d60e49dc821f:
  printed line captions and arithmetic for lines 1-23.
- i1040sj--2025.pdf, sha256 c5152385331a2ed517245a89a1ba597f0493b240dfe57edec1416e16baa3f870:
  2022, 2023 and 2024 tax rate schedules printed on pages 4, 8 and 12; line 6 is line 2a divided
  by 3.0; line 7 and line 11 rules; line 12 and line 16 use zero when the income line is zero or
  less; lines 19-21 are the prior-year tax figures and line 23 is line 18 minus line 22.
- 2025 tax rate schedules match the reviewed 2025 rules in taxora/year_rules.py and the 2025
  Form 1040 instructions (i1040gi--2025.pdf, sha256
  482e9c487c608f1bbeaceef35bc3c0933e8b35443cfff447e4279d590468364a).

The 2023 joint-schedule base tax at $190,750 is $32,580.00. The 2025 Schedule J PDF text
layer shows $32,528.00 there, but $32,580.00 is the amount required for the next printed
bracket ($74,208.00 at $364,200) and agrees with the pinned 2023 tax computation worksheet in
taxora/prior_years/y2023.py. The table below uses $32,580.00.

The module figures the printed rate-schedule path. If line 2b or 2c is more than zero, the
instructions require the 2022/2023/2024/2025 Schedule D Tax Worksheet (with one third of the
capital gain allocated to each base year) instead of the ordinary rate schedules. Those
worksheets are not built here; the result carries a review note so the caller does not treat
the rate-schedule tax as final for that case. Form 2555 filers and the Tax Table or Qualified
Dividends and Capital Gain Tax Worksheet alternatives are likewise outside this module.

Amounts are exact Decimal cents rounded half-up. All facts are caller inputs.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context, money

FORM = "Schedule J (Form 1040)"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
THREE = Decimal("3.0")
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
TAX_YEARS = (2022, 2023, 2024, 2025)

SOURCES = {
    "form": "Schedule J (Form 1040) 2025, Income Averaging for Individuals With Income From Farming or Fishing",
    "form_url": "https://www.irs.gov/pub/irs-prior/f1040sj--2025.pdf",
    "form_sha256": "5c888d02d8f12d997a6f3bcfc07896e28a6914f99b5732610619d60e49dc821f",
    "instructions": "Instructions for Schedule J (Form 1040) 2025",
    "instructions_url": "https://www.irs.gov/pub/irs-prior/i1040sj--2025.pdf",
    "instructions_sha256": "c5152385331a2ed517245a89a1ba597f0493b240dfe57edec1416e16baa3f870",
    "form_1040_instructions": "2025 Instructions for Form 1040 (2025 tax rate schedules)",
    "form_1040_instructions_url": "https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",
    "form_1040_instructions_sha256": "482e9c487c608f1bbeaceef35bc3c0933e8b35443cfff447e4279d590468364a",
    "note": ("2023 joint base at 190,750 is 32,580.00, which agrees with the next printed base 74,208.00 "
             "and the pinned 2023 tax computation worksheet; the 2025 Schedule J PDF text extraction "
             "shows 32,528.00, which does not add up."),
}


def _row(upper, base, rate, over):
    """One printed rate-schedule row: upper bound (None for the last row), base tax, rate, amount over."""
    return (None if upper is None else Decimal(str(upper)), Decimal(str(base)), Decimal(str(rate)),
            Decimal(str(over)))


# Each row: (upper, base tax, rate percent, amount over). Printed on i1040sj--2025.pdf.
_RATES = {
    2022: {
        "single": (
            _row(10275, "0", 10, 0), _row(41775, "1027.50", 12, 10275),
            _row(89075, "4807.50", 22, 41775), _row(170050, "15213.50", 24, 89075),
            _row(215950, "34647.50", 32, 170050), _row(539900, "49335.50", 35, 215950),
            _row(None, "162718", 37, 539900),
        ),
        "mfj": (
            _row(20550, "0", 10, 0), _row(83550, "2055", 12, 20550),
            _row(178150, "9615", 22, 83550), _row(340100, "30427", 24, 178150),
            _row(431900, "69295", 32, 340100), _row(647850, "98671", 35, 431900),
            _row(None, "174253.50", 37, 647850),
        ),
        "mfs": (
            _row(10275, "0", 10, 0), _row(41775, "1027.50", 12, 10275),
            _row(89075, "4807.50", 22, 41775), _row(170050, "15213.50", 24, 89075),
            _row(215950, "34647.50", 32, 170050), _row(323925, "49335.50", 35, 215950),
            _row(None, "87126.75", 37, 323925),
        ),
        "hoh": (
            _row(14650, "0", 10, 0), _row(55900, "1465", 12, 14650),
            _row(89050, "6415", 22, 55900), _row(170050, "13708", 24, 89050),
            _row(215950, "33148", 32, 170050), _row(539900, "47836", 35, 215950),
            _row(None, "161218.50", 37, 539900),
        ),
    },
    2023: {
        "single": (
            _row(11000, "0", 10, 0), _row(44725, "1100", 12, 11000),
            _row(95375, "5147", 22, 44725), _row(182100, "16290", 24, 95375),
            _row(231250, "37104", 32, 182100), _row(578125, "52832", 35, 231250),
            _row(None, "174238.25", 37, 578125),
        ),
        "mfj": (
            _row(22000, "0", 10, 0), _row(89450, "2200", 12, 22000),
            _row(190750, "10294", 22, 89450), _row(364200, "32580", 24, 190750),
            _row(462500, "74208", 32, 364200), _row(693750, "105664", 35, 462500),
            _row(None, "186601.50", 37, 693750),
        ),
        "mfs": (
            _row(11000, "0", 10, 0), _row(44725, "1100", 12, 11000),
            _row(95375, "5147", 22, 44725), _row(182100, "16290", 24, 95375),
            _row(231250, "37104", 32, 182100), _row(346875, "52832", 35, 231250),
            _row(None, "93300.75", 37, 346875),
        ),
        "hoh": (
            _row(15700, "0", 10, 0), _row(59850, "1570", 12, 15700),
            _row(95350, "6868", 22, 59850), _row(182100, "14678", 24, 95350),
            _row(231250, "35498", 32, 182100), _row(578100, "51226", 35, 231250),
            _row(None, "172623.50", 37, 578100),
        ),
    },
    2024: {
        "single": (
            _row(11600, "0", 10, 0), _row(47150, "1160", 12, 11600),
            _row(100525, "5426", 22, 47150), _row(191950, "17168.50", 24, 100525),
            _row(243725, "39110.50", 32, 191950), _row(609350, "55678.50", 35, 243725),
            _row(None, "183647.25", 37, 609350),
        ),
        "mfj": (
            _row(23200, "0", 10, 0), _row(94300, "2320", 12, 23200),
            _row(201050, "10852", 22, 94300), _row(383900, "34337", 24, 201050),
            _row(487450, "78221", 32, 383900), _row(731200, "111357", 35, 487450),
            _row(None, "196669.50", 37, 731200),
        ),
        "mfs": (
            _row(11600, "0", 10, 0), _row(47150, "1160", 12, 11600),
            _row(100525, "5426", 22, 47150), _row(191950, "17168.50", 24, 100525),
            _row(243725, "39110.50", 32, 191950), _row(365600, "55678.50", 35, 243725),
            _row(None, "98334.75", 37, 365600),
        ),
        "hoh": (
            _row(16550, "0", 10, 0), _row(63100, "1655", 12, 16550),
            _row(100500, "7241", 22, 63100), _row(191950, "15469", 24, 100500),
            _row(243700, "37417", 32, 191950), _row(609350, "53977", 35, 243700),
            _row(None, "181954.50", 37, 609350),
        ),
    },
    2025: {
        "single": (
            _row(11925, "0", 10, 0), _row(48475, "1192.50", 12, 11925),
            _row(103350, "5578.50", 22, 48475), _row(197300, "17651", 24, 103350),
            _row(250525, "40199", 32, 197300), _row(626350, "57231", 35, 250525),
            _row(None, "188769.75", 37, 626350),
        ),
        "mfj": (
            _row(23850, "0", 10, 0), _row(96950, "2385", 12, 23850),
            _row(206700, "11157", 22, 96950), _row(394600, "35302", 24, 206700),
            _row(501050, "80398", 32, 394600), _row(751600, "114462", 35, 501050),
            _row(None, "202154.50", 37, 751600),
        ),
        "mfs": (
            _row(11925, "0", 10, 0), _row(48475, "1192.50", 12, 11925),
            _row(103350, "5578.50", 22, 48475), _row(197300, "17651", 24, 103350),
            _row(250525, "40199", 32, 197300), _row(375800, "57231", 35, 250525),
            _row(None, "101077.25", 37, 375800),
        ),
        "hoh": (
            _row(17000, "0", 10, 0), _row(64850, "1700", 12, 17000),
            _row(103350, "7442", 22, 64850), _row(197300, "15912", 24, 103350),
            _row(250500, "38460", 32, 197300), _row(626350, "55484", 35, 250500),
            _row(None, "187031.50", 37, 626350),
        ),
    },
}


def _norm_status(value):
    if isinstance(value, bool) or not isinstance(value, str):
        raise refuse(FORM, "Filing status", "Choose a filing status.", "Use single, mfj, mfs, hoh or qss.")
    status = value.strip().lower()
    if status not in STATUSES:
        raise refuse(FORM, "Filing status", f"Unknown filing status {value!r}.",
                     "Use single, mfj, mfs, hoh or qss.")
    return status


def _rate_status(status):
    """The printed rate schedules put qualifying surviving spouses on the joint schedule."""
    return "mfj" if status == "qss" else status


def _amount(value, line, label, *, required=False, signed=False):
    if value is None or value == "":
        if required:
            raise refuse(FORM, line, f"{label} is required.", f"Enter {label.lower()} on line {line}.")
        return ZERO
    if isinstance(value, Decimal):
        value = str(value)
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise refuse(FORM, line, f"{label} must be an amount.",
                     f"Enter {label.lower()} as a number such as 1200.50.")
    try:
        result = money(value)
    except ValueError:
        raise refuse(FORM, line, f"{label} must be an amount with at most two decimals.",
                     f"Enter {label.lower()} as a number such as 1200.50.") from None
    if result < 0 and not signed:
        raise refuse(FORM, line, f"{label} cannot be negative.",
                     f"Enter {label.lower()} as zero or a positive amount.")
    return result


def _fmt(value):
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def _tax(year, status, taxable):
    """Tax from the printed rate schedule, rounded half-up to the cent."""
    if year not in TAX_YEARS:
        raise refuse(FORM, "Tax year", f"The Schedule J rate schedules here cover {', '.join(map(str, TAX_YEARS))}.",
                     "Use tax year 2025.")
    if taxable <= ZERO:
        return ZERO
    rows = _RATES[year][_rate_status(status)]
    with localcontext(arithmetic_context()):
        for upper, base, rate, over in rows:
            if upper is None or taxable <= upper:
                result = base + (taxable - over) * rate / Decimal("100")
                return result.quantize(CENT, rounding=ROUND_HALF_UP)
    raise refuse(FORM, "Tax rates", f"No {year} rate bracket matches taxable income.", "Check the taxable income.")


def schedule_j(*, filing_status, line1, line2a="0.00", line2b="0.00", line2c="0.00",
               line5="0.00", line9="0.00", line13="0.00", line19="0.00", line20="0.00",
               line21="0.00", reviewed=False, tax_year=2025):
    """Return Schedule J lines 1-23 as exact-cent decimal strings.

    line1 is 2025 taxable income (Form 1040 line 15). line2a is the elected farm income,
    zero through line1. line2b and line2c are the capital gain detail included in line2a.
    line5, line9 and line13 are the prior-year taxable income figures (they may be negative,
    as the instructions' Taxable Income Worksheet examples show). line19, line20 and line21
    are the prior-year tax figures. The caller supplies all reviewed figures.
    """
    if type(tax_year) is not int or tax_year != 2025:
        raise refuse(FORM, "Tax year", "Schedule J is built for tax year 2025.",
                     "Use tax_year 2025.")
    if reviewed is not True:
        raise refuse(FORM, "Review", "Review the Schedule J figures and farming or fishing facts, then mark the workpaper reviewed.",
                     "Set reviewed to true after checking every input against the instructions.")
    status = _norm_status(filing_status)

    l1 = _amount(line1, "1", "2025 taxable income", required=True)
    l2a = _amount(line2a, "2a", "Elected farm income")
    if l2a > l1:
        raise refuse(FORM, "2a", "Elected farm income cannot be more than line 1 taxable income.",
                     "Reduce line 2a to line 1 or less.")
    l2b = _amount(line2b, "2b", "Net capital gain included in line 2a")
    if l2b > l2a:
        raise refuse(FORM, "2b", "Line 2b cannot be more than line 2a elected farm income.",
                     "Enter only the part of line 2a that is net capital gain.")
    l2c = _amount(line2c, "2c", "Unrecaptured section 1250 gain included in line 2b")
    if l2c > l2b:
        raise refuse(FORM, "2c", "Line 2c cannot be more than line 2b net capital gain.",
                     "Enter the smaller of line 2b or the unrecaptured section 1250 gain.")

    l5 = _amount(line5, "5", "2022 taxable income", signed=True)
    l9 = _amount(line9, "9", "2023 taxable income", signed=True)
    l13 = _amount(line13, "13", "2024 taxable income", signed=True)
    l19 = _amount(line19, "19", "2022 tax")
    l20 = _amount(line20, "20", "2023 tax")
    l21 = _amount(line21, "21", "2024 tax")

    with localcontext(arithmetic_context()):
        l3 = l1 - l2a
        l4 = _tax(2025, status, l3)
        l6 = (l2a / THREE).quantize(CENT, rounding=ROUND_HALF_UP)
        l7 = max(ZERO, l5 + l6)
        l8 = _tax(2022, status, l7)
        l10 = l6
        l11 = l9 + l10
        l12 = _tax(2023, status, l11) if l11 > ZERO else ZERO
        l14 = l6
        l15 = l13 + l14
        l16 = _tax(2024, status, l15) if l15 > ZERO else ZERO
        l17 = l4 + l8 + l12 + l16
        l18 = l17
        l22 = l19 + l20 + l21
        l23 = l18 - l22

    out = {
        "tax_year": 2025,
        "filing_status": status,
        "line1": _fmt(l1), "line2a": _fmt(l2a), "line2b": _fmt(l2b), "line2c": _fmt(l2c),
        "line3": _fmt(l3), "line4": _fmt(l4), "line5": _fmt(l5), "line6": _fmt(l6),
        "line7": _fmt(l7), "line8": _fmt(l8), "line9": _fmt(l9), "line10": _fmt(l10),
        "line11": _fmt(l11), "line12": _fmt(l12), "line13": _fmt(l13), "line14": _fmt(l14),
        "line15": _fmt(l15), "line16": _fmt(l16), "line17": _fmt(l17), "line18": _fmt(l18),
        "line19": _fmt(l19), "line20": _fmt(l20), "line21": _fmt(l21), "line22": _fmt(l22),
        "line23": _fmt(l23),
        "method": "printed 2022-2025 tax rate schedules",
        "sources": dict(SOURCES),
    }
    if l2b > ZERO or l2c > ZERO:
        out["review_note"] = (
            "Elected farm income includes net capital gain. The instructions require the Schedule D Tax "
            "Worksheet for 2022-2025 with one third of the capital gain allocated to each base year; "
            "this result uses the ordinary rate schedules, so review those tax lines before filing."
        )
        out["schedule_d_tax_worksheet_required"] = True
    return out
