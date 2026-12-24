"""Schedule J (Form 1040) 2025: income averaging for farmers and fishermen, lines 1-23.

Sources (official IRS 2025 text, fetched from irs.gov/pub/irs-prior):
  f1040sj--2025.pdf (sha256 5c888d02d8f12d997a6f3bcfc07896e28a6914f99b5732610619d60e49dc821f):
    lines 1-23 (line 6 = line 2a / 3.0; lines 7, 11, 15 base year plus one-third; line 23 =
    line 17 less line 22, onto Form 1040 line 16).
  i1040sj--2025.pdf (sha256 c5152385331a2ed517245a89a1ba597f0493b240dfe57edec1416e16baa3f870):
    Line 4 (2025 Tax Table, Tax Computation Worksheet or Qualified Dividends and Capital Gain Tax
    Worksheet on line 3); the 2022, 2023 and 2024 Tax Rate Schedules (lines 8, 12, 16) and each
    year's Qualified Dividends and Capital Gain Tax Worksheet (lines 1-27, with the year's 0% and
    15% thresholds), used when the base year had qualified dividends or capital gain and the
    elected farm income has no net capital gain; lines 12 and 16 are zero when lines 11 and 15
    are zero or less.

Refused, because the instructions route them through worksheets not built here: capital gain or
unrecaptured section 1250 gain in the elected farm income (lines 2b, 2c and the capital gain
allocation); Form 2555 in any year (Foreign Earned Income Tax
Worksheets); and a base year that needed the Schedule D Tax Worksheet (28% or section 1250
gain). Which farm income may be elected, and the base-year figures (prior Schedule J lines or
the prior returns' line 15 and line 16), are entered. A base year whose taxable income was zero or less takes that year's Taxable Income
Worksheet (lines 1-3 entered; line 4 more than line 1 is refused). Line 6 is rounded half up to cents (the
form divides by 3.0 and gives no rounding rule); each tax is rounded half up to cents.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.individual_regular_tax import ordinary_tax, preferential_tax
from taxora.money import money

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
STATUS_KEY = {"single": "single", "mfs": "mfs", "mfj": "mfj", "qss": "mfj", "hoh": "hoh"}

# (over, base tax, rate) rows from the i1040sj 2025 Tax Rate Schedules for each base year.
RATES = {
    2022: {
        "single": ((0, "0", "0.10"), (10275, "1027.50", "0.12"), (41775, "4807.50", "0.22"),
                   (89075, "15213.50", "0.24"), (170050, "34647.50", "0.32"),
                   (215950, "49335.50", "0.35"), (539900, "162718", "0.37")),
        "mfs": ((0, "0", "0.10"), (10275, "1027.50", "0.12"), (41775, "4807.50", "0.22"),
                (89075, "15213.50", "0.24"), (170050, "34647.50", "0.32"),
                (215950, "49335.50", "0.35"), (323925, "87126.75", "0.37")),
        "mfj": ((0, "0", "0.10"), (20550, "2055", "0.12"), (83550, "9615", "0.22"),
                (178150, "30427", "0.24"), (340100, "69295", "0.32"), (431900, "98671", "0.35"),
                (647850, "174253.50", "0.37")),
        "hoh": ((0, "0", "0.10"), (14650, "1465", "0.12"), (55900, "6415", "0.22"),
                (89050, "13708", "0.24"), (170050, "33148", "0.32"), (215950, "47836", "0.35"),
                (539900, "161218.50", "0.37")),
    },
    2023: {
        "single": ((0, "0", "0.10"), (11000, "1100", "0.12"), (44725, "5147", "0.22"),
                   (95375, "16290", "0.24"), (182100, "37104", "0.32"), (231250, "52832", "0.35"),
                   (578125, "174238.25", "0.37")),
        "mfs": ((0, "0", "0.10"), (11000, "1100", "0.12"), (44725, "5147", "0.22"),
                (95375, "16290", "0.24"), (182100, "37104", "0.32"), (231250, "52832", "0.35"),
                (346875, "93300.75", "0.37")),
        "mfj": ((0, "0", "0.10"), (22000, "2200", "0.12"), (89450, "10294", "0.22"),
                (190750, "32528", "0.24"), (364200, "74208", "0.32"), (462500, "105664", "0.35"),
                (693750, "186601.50", "0.37")),
        "hoh": ((0, "0", "0.10"), (15700, "1570", "0.12"), (59850, "6868", "0.22"),
                (95350, "14678", "0.24"), (182100, "35498", "0.32"), (231250, "51226", "0.35"),
                (578100, "172623.50", "0.37")),
    },
    2024: {
        "single": ((0, "0", "0.10"), (11600, "1160", "0.12"), (47150, "5426", "0.22"),
                   (100525, "17168.50", "0.24"), (191950, "39110.50", "0.32"),
                   (243725, "55678.50", "0.35"), (609350, "183647.25", "0.37")),
        "mfs": ((0, "0", "0.10"), (11600, "1160", "0.12"), (47150, "5426", "0.22"),
                (100525, "17168.50", "0.24"), (191950, "39110.50", "0.32"),
                (243725, "55678.50", "0.35"), (365600, "98334.75", "0.37")),
        "mfj": ((0, "0", "0.10"), (23200, "2320", "0.12"), (94300, "10852", "0.22"),
                (201050, "34337", "0.24"), (383900, "78221", "0.32"), (487450, "111357", "0.35"),
                (731200, "196669.50", "0.37")),
        "hoh": ((0, "0", "0.10"), (16550, "1655", "0.12"), (63100, "7241", "0.22"),
                (100500, "15469", "0.24"), (191950, "37417", "0.32"), (243700, "53977", "0.35"),
                (609350, "181954.50", "0.37")),
    },
}
# Each base year's Qualified Dividends and Capital Gain Tax Worksheet: line 8 (0% band top) and
# line 15 (15% band top) by filing status.
QDCG = {
    2022: ({"single": 41675, "mfs": 41675, "mfj": 83350, "hoh": 55800},
           {"single": 459750, "mfs": 258600, "mfj": 517200, "hoh": 488500}),
    2023: ({"single": 44625, "mfs": 44625, "mfj": 89250, "hoh": 59750},
           {"single": 492300, "mfs": 276900, "mfj": 553850, "hoh": 523050}),
    2024: ({"single": 47025, "mfs": 47025, "mfj": 94050, "hoh": 63000},
           {"single": 518900, "mfs": 291850, "mfj": 583750, "hoh": 551350}),
}
BASE_LINES = {2022: ("5", "6", "7", "8", "19"), 2023: ("9", "10", "11", "12", "20"),
              2024: ("13", "14", "15", "16", "21")}


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing Schedule J (Form 1040) entry: {label}.")
    v = money(str(value))
    if v < 0 and not signed:
        raise ValueError(f"Schedule J (Form 1040) {label} can't be negative.")
    return v


def _r(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _status(label, status):
    if status not in STATUS_KEY:
        raise ValueError(f"Schedule J {label} filing status must be one of {sorted(STATUS_KEY)}.")
    return STATUS_KEY[status]


def rate_schedule_tax(year, status, amount):
    """Tax on an amount from the i1040sj 2025 Tax Rate Schedule for a base year."""
    if amount <= 0:
        return ZERO
    rows = RATES[year][_status(str(year), status)]
    for over, base, rate in reversed(rows):
        if amount > over:
            return _r(money(base) + Decimal(rate) * (amount - over))
    return ZERO


def base_year_qdcg_tax(year, status, amount, *, qualified_dividends, capital_gain,
                       form4952_4g="0"):
    """A base year's Qualified Dividends and Capital Gain Tax Worksheet (i1040sj 2025), line 27.

    amount: Schedule J line 7, 11 or 15. capital_gain: worksheet line 3 (the smaller of that
    year's Schedule D lines 15 and 16, not below zero, or its Form 1040 line 7 when no Schedule D
    was filed)."""
    key = _status(str(year), status)
    l1 = amount
    l4 = _amt(f"{year} qualified dividends", qualified_dividends) + _amt(
        f"{year} capital gain (worksheet line 3)", capital_gain)
    l6 = max(l4 - _amt(f"{year} Form 4952 line 4g", form4952_4g), ZERO)
    l7 = max(l1 - l6, ZERO)
    l9 = min(l1, Decimal(QDCG[year][0][key]))
    l10 = min(l7, l9)
    l11 = l9 - l10
    l12 = min(l1, l6)
    l14 = l12 - l11
    l16 = min(l1, Decimal(QDCG[year][1][key]))
    l18 = max(l16 - (l7 + l11), ZERO)
    l19 = min(l14, l18)
    l20 = l19 * Decimal("0.15")
    l22 = l12 - (l11 + l19)
    l23 = l22 * Decimal("0.20")
    l25 = _r(l20 + l23) + rate_schedule_tax(year, status, l7)
    return min(l25, rate_schedule_tax(year, status, l1))


def schedule_j(*, filing_status, taxable_income, elected_farm_income, base_years,
               qualified_dividends_2025="0", net_capital_gain_2025="0",
               capital_gain_in_elected="0", unrecaptured_1250_in_elected="0",
               regular_tax_2025=None):
    """Schedule J lines 1-23.

    taxable_income: 2025 Form 1040 line 15 (line 1). elected_farm_income: line 2a.
    qualified_dividends_2025 / net_capital_gain_2025: the 2025 amounts the Line 4 worksheet uses.
    base_years: {2022: {...}, 2023: {...}, 2024: {...}}, each {"filing_status", "base" (line
    5, 9 or 13), "tax" (line 19, 20 or 21, section 1 tax only), and optional
    "qualified_dividends", "capital_gain", "form4952_4g" when that year had them}.
    regular_tax_2025: optional 2025 tax figured without Schedule J, to say which is lower.
    """
    status = _status("2025", filing_status)
    out = {"1": _amt("line 1 (2025 taxable income)", taxable_income)}
    out["2a"] = _amt("line 2a (elected farm income)", elected_farm_income)
    if out["2a"] > out["1"]:
        raise ValueError("Line 2a can't be more than line 1.")
    out["2b"] = _amt("line 2b", capital_gain_in_elected)
    out["2c"] = _amt("line 2c", unrecaptured_1250_in_elected)
    if out["2b"] or out["2c"]:
        raise ValueError("Capital gain in the elected farm income needs the i1040sj capital gain "
                         "allocation to each base year; refused.")
    out["3"] = out["1"] - out["2a"]
    qd = int(_amt("2025 qualified dividends", qualified_dividends_2025) * 100)
    cg = int(_amt("2025 net capital gain", net_capital_gain_2025) * 100)
    line3 = int(out["3"] * 100)
    due = (preferential_tax(line3, qd, cg, filing_status)[0] if (qd or cg)
           else ordinary_tax(line3, filing_status)[0])
    out["4"] = (Decimal(due) / 100).quantize(CENT)
    third = _r(out["2a"] / Decimal("3.0"))
    if set(base_years) != {2022, 2023, 2024}:
        raise ValueError("base_years needs 2022, 2023 and 2024.")
    for year in (2022, 2023, 2024):
        b = base_years[year]
        extra = set(b) - {"filing_status", "base", "tax", "qualified_dividends", "capital_gain",
                          "form4952_4g", "schedule_d_tax_worksheet", "form2555", "taxable_income_worksheet"}
        if extra:
            raise ValueError(f"Unknown {year} base-year entries: {sorted(extra)}.")
        if b.get("form2555") or b.get("schedule_d_tax_worksheet"):
            raise ValueError(f"{year} needs the Foreign Earned Income Tax Worksheet or the Schedule D "
                             "Tax Worksheet; refused.")
        base_l, third_l, sum_l, tax_l, prior_l = BASE_LINES[year]
        tiw = b.get("taxable_income_worksheet")
        if tiw is not None:
            # i1040sj 2025 "{year} Taxable Income Worksheet": line 1 the year's taxable income (zero or
            # less) as a positive amount, without NOL carryovers or carrybacks to that year; line 2 the
            # capital loss deduction that didn't reduce the carryover; line 3 the year's NOL (or the
            # unused carryovers); line 5 = line 1 - (line 2 + line 3), entered as a negative amount.
            if b.get("base") not in (None, ""):
                raise ValueError(f"{year}: give the base amount or the Taxable Income Worksheet, not both.")
            if type(tiw) is not dict or set(tiw) - {"1", "2", "3"}:
                raise ValueError(f"{year} Taxable Income Worksheet takes lines 1, 2 and 3.")
            w1, w2, w3 = (_amt(f"{year} Taxable Income Worksheet line {k}", tiw.get(k, "0")) for k in "123")
            w4 = w2 + w3
            if w4 > w1:
                raise ValueError(f"{year} Taxable Income Worksheet line 4 is more than line 1; the "
                                 "instructions don't say how to enter that result; refused.")
            base = -(w1 - w4)
            out[f"{year}_taxable_income_worksheet"] = {"1": w1, "2": w2, "3": w3, "4": w4, "5": base}
        else:
            base = _amt(f"line {base_l} ({year} base amount)", b.get("base"), signed=True)
            if base <= 0:
                raise ValueError(f"Line {base_l} is zero or less: give the {year} Taxable Income "
                                 "Worksheet (taxable_income_worksheet) instead.")
        out[base_l] = base
        out[third_l] = third
        combined = base + third
        out[sum_l] = max(combined, ZERO) if year == 2022 else combined
        amount = max(combined, ZERO)
        bys = b.get("filing_status")
        if b.get("qualified_dividends") or b.get("capital_gain"):
            out[tax_l] = base_year_qdcg_tax(year, bys, amount,
                                            qualified_dividends=b.get("qualified_dividends", "0"),
                                            capital_gain=b.get("capital_gain", "0"),
                                            form4952_4g=b.get("form4952_4g", "0"))
        else:
            out[tax_l] = rate_schedule_tax(year, bys, amount)
        out[prior_l] = _amt(f"line {prior_l} ({year} tax)", b.get("tax"))
    out["17"] = out["4"] + out["8"] + out["12"] + out["16"]
    out["18"] = out["17"]
    out["22"] = out["19"] + out["20"] + out["21"]
    out["23"] = out["18"] - out["22"]
    out["form1040_line16"] = out["23"]
    if regular_tax_2025 is not None:
        regular = _amt("2025 tax without Schedule J", regular_tax_2025)
        out["regular_tax_2025"] = regular
        out["schedule_j_lower"] = out["23"] < regular
    return out
