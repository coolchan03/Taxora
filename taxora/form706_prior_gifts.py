"""Form 706 (2025) Part II lines 4 and 7 from the decedent's lifetime gifts: Worksheet TG, the Line 4
Worksheet and the Line 7 Worksheet (Parts A and B).

Source (pinned): i706--2025.pdf (Instructions for Form 706, Rev. 9-2025), "Lines 4 and 7",
"How to Complete the Line 7 Worksheet", Table A (Unified Rate Schedule), the Taxable Gift Amount
Table and the Table of Basic Exclusion Amounts.

Worksheet TG line 2 totals the post-1976 periods: column b taxable gifts (the decedent's half of
split gifts), c the part included in the gross estate, d the part that qualifies for "special
treatment of split gifts", e gift tax the decedent paid on column d gifts, f gift tax the spouse
paid on column c gifts. Line 4 Worksheet: 5 = 1 - (2 + 3) = Part II line 4.
Line 7 Worksheet Part A, one column per tax period after 1976 in order (a pre-1977 column carries
the pre-1977 gifts into Rows (c)-(f) of the first period): (b) gifts of the period; (c) prior (d);
(d) = (b) + (c); (e) prior (f); (f) = Table A on (d); (g) = (f) - (e); (h) DSUE and Restored
Exclusion Amount applied through the period (Form 709 Schedule C lines 2 + 3, entered); (i) basic
exclusion for the period (table); (j) = (h) + (i); (k) = Table A on (j), less 20% of a specific
exemption claimed for gifts after September 8, 1976 and before 1977 (at most $6,000); (l) = prior
(l) + prior (n); (m) = (k) - (l), not below zero (a reading: a negative credit has no meaning);
(n) = lesser of (g) and (m); (o) = (g) - (n); (p) = (f) - (o); (q) = the Taxable Gift Amount Table on
(p) (Table A run backward); (r) = (d) - (q) when (o) is more than zero, else 0.
Part B: 1 = sum of (o); 2 = TG line 2 column e; 3 = 1 - 2; 4 = TG line 2 column f; 5 = 3 + 4 = Part II
line 7; 6 = sum of (r) = Part VI Section C line 2.

Refused: unreviewed input, periods out of order or repeated, a period before 1977 or after 2025,
quarterly periods outside 1977-1981 or annual ones inside it, column c + d more than b, negative
amounts, column e more than Part B line 1.
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora.form709_tax import GIFT_TAX_TABLE, tentative_tax
from taxora.money import CENT, money

ZERO = Decimal("0.00")
SPECIFIC_EXEMPTION_CAP = Decimal("6000.00")

# i706 Rev. 9-2025, Table of Basic Exclusion Amounts.
_BEA = [((1977, 1), (1977, 2), "30000"), ((1977, 3), (1977, 4), "120667"), ((1978, 1), (1978, 4), "134000"),
        ((1979, 1), (1979, 4), "147333"), ((1980, 1), (1980, 4), "161563"), ((1981, 1), (1981, 4), "175625"),
        ((1982, 1), (1982, 4), "225000"), ((1983, 1), (1983, 4), "275000"), ((1984, 1), (1984, 4), "325000"),
        ((1985, 1), (1985, 4), "400000"), ((1986, 1), (1986, 4), "500000"), ((1987, 1), (1997, 4), "600000"),
        ((1998, 1), (1998, 4), "625000"), ((1999, 1), (1999, 4), "650000"), ((2000, 1), (2001, 4), "675000"),
        ((2002, 1), (2010, 4), "1000000"), ((2011, 1), (2011, 4), "5000000"), ((2012, 1), (2012, 4), "5120000"),
        ((2013, 1), (2013, 4), "5250000"), ((2014, 1), (2014, 4), "5340000"), ((2015, 1), (2015, 4), "5430000"),
        ((2016, 1), (2016, 4), "5450000"), ((2017, 1), (2017, 4), "5490000"), ((2018, 1), (2018, 4), "11180000"),
        ((2019, 1), (2019, 4), "11400000"), ((2020, 1), (2020, 4), "11580000"), ((2021, 1), (2021, 4), "11700000"),
        ((2022, 1), (2022, 4), "12060000"), ((2023, 1), (2023, 4), "12920000"), ((2024, 1), (2024, 4), "13610000"),
        ((2025, 1), (2025, 4), "13990000")]


def basic_exclusion(period):
    """Basic exclusion amount for a period "YYYY" or "YYYY-Q" (i706 table)."""
    year, quarter = _period(period)
    q = quarter or 4
    for lo, hi, amount in _BEA:
        if lo <= (year, q) <= hi:
            return Decimal(amount)
    raise ValueError(f"Form 706 Line 7 Worksheet: no basic exclusion amount for {period}.")


def _period(period):
    m = re.fullmatch(r"(\d{4})(?:-([1-4]))?", period) if isinstance(period, str) else None
    if not m:
        raise ValueError(f"Form 706 Line 7 Worksheet period {period!r} must be YYYY or YYYY-Q.")
    year, quarter = int(m.group(1)), int(m.group(2)) if m.group(2) else None
    if not 1977 <= year <= 2025:
        raise ValueError("Form 706 Line 7 Worksheet periods run from 1977 to 2025 (pre-1977 gifts go in "
                         "pre_1977).")
    if quarter is not None and year > 1981:
        raise ValueError("Form 706 Line 7 Worksheet: quarterly periods (YYYY-Q) are for gifts made before 1982.")
    if quarter is None and year <= 1981:
        raise ValueError("Form 706 Line 7 Worksheet: gifts made after 1976 and before 1982 are entered by calendar "
                         "quarter (YYYY-Q), as their returns were filed (i706 Rev. 9-2025, Row (a)).")
    return year, quarter


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Form 706 {label}; enter 0 if none.")
    amount = money(value if isinstance(value, (str, int)) else str(value))
    if amount < ZERO:
        raise ValueError(f"Form 706 {label} can't be negative.")
    return amount


def _c(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def gift_amount(tax):
    """Taxable Gift Amount Table: the cumulative taxable gifts whose Table A tax is ``tax``."""
    if tax <= ZERO:
        return ZERO
    for over, not_over, base, rate in GIFT_TAX_TABLE:
        top = None if not_over is None else base + rate * (not_over - over)
        if top is None or tax <= top:
            return _c(over + (tax - base) / rate)
    raise AssertionError("unreachable")


def prior_gifts(*, pre_1977, periods, specific_exemption_1976="0", reviewed):
    """pre_1977: Worksheet TG line 1 column b (taxable gifts made before 1977).
    periods: [{"period": "YYYY" or "YYYY-Q", "b", "c", "d", "e", "f", "h"}] in time order, the
    Worksheet TG columns for each period after 1976 and Row (h) of the Line 7 Worksheet.
    specific_exemption_1976: specific exemption claimed for gifts after September 8, 1976 and
    before 1977 (Row (k) is reduced by 20% of it, at most $6,000).
    """
    if reviewed is not True:
        raise ValueError("Form 706 Lines 4 and 7 worksheets require an explicitly reviewed input set.")
    if not isinstance(periods, list):
        raise ValueError("Form 706 Line 7 Worksheet periods must be a list.")
    reduction = min(_c(_amt("specific exemption (1976)", specific_exemption_1976) * Decimal("0.20")),
                    SPECIFIC_EXEMPTION_CAP)
    pre = _amt("Worksheet TG line 1 (pre-1977 gifts)", pre_1977)
    tg = {k: ZERO for k in "bcdef"}
    cols = []
    prev_d, prev_f = pre, _c(tentative_tax(pre))
    prev_l = prev_n = ZERO
    last = None
    keys = {"period", "b", "c", "d", "e", "f", "h"}
    for i, row in enumerate(periods, 1):
        if not isinstance(row, dict) or set(row) != keys:
            raise ValueError(f"Form 706 Line 7 Worksheet period {i} needs {', '.join(sorted(keys))}.")
        year, quarter = _period(row["period"])
        order = (year, quarter or 4, 0 if quarter else 1)
        if last is not None and order <= last:
            raise ValueError("Form 706 Line 7 Worksheet periods must be in time order, each once.")
        last = order
        v = {k: _amt(f"Line 7 Worksheet {row['period']} {k}", row[k]) for k in "bcdefh"}
        if v["c"] + v["d"] > v["b"]:
            raise ValueError(f"Form 706 Worksheet TG {row['period']}: columns c and d are parts of column b.")
        for k in "bcdef":
            tg[k] += v[k]
        col = {"a": row["period"], "b": v["b"], "c": prev_d}
        col["d"] = col["b"] + col["c"]
        col["e"] = prev_f
        col["f"] = _c(tentative_tax(col["d"]))
        col["g"] = col["f"] - col["e"]
        col["h"] = v["h"]
        col["i"] = money(str(basic_exclusion(row["period"])))
        col["j"] = col["h"] + col["i"]
        col["k"] = max(_c(tentative_tax(col["j"])) - reduction, ZERO)
        col["l"] = prev_l + prev_n
        col["m"] = max(col["k"] - col["l"], ZERO)
        col["n"] = min(col["g"], col["m"])
        col["o"] = col["g"] - col["n"]
        col["p"] = col["f"] - col["o"]
        col["q"] = gift_amount(col["p"])
        col["r"] = col["d"] - col["q"] if col["o"] > ZERO else ZERO
        cols.append(col)
        prev_d, prev_f, prev_l, prev_n = col["d"], col["f"], col["l"], col["n"]
    line4 = {"1": tg["b"], "2": tg["c"], "3": tg["d"], "4": tg["c"] + tg["d"]}
    line4["5"] = line4["1"] - line4["4"]
    b1 = sum((c["o"] for c in cols), ZERO)
    if tg["e"] > b1:
        raise ValueError(f"Form 706 Line 7 Worksheet Part B: gift tax paid on special-treatment gifts ({tg['e']}, "
                         f"Worksheet TG column e) is more than the gift tax payable on line 1 ({b1}); check the "
                         "periods and column e.")
    part_b = {"1": b1, "2": tg["e"], "3": b1 - tg["e"], "4": tg["f"]}
    part_b["5"] = part_b["3"] + part_b["4"]
    part_b["6"] = sum((c["r"] for c in cols), ZERO)
    return {"worksheet_tg": {"1": pre, "2": tg}, "line4_worksheet": line4, "line7_part_a": cols,
            "line7_part_b": part_b, "part2_line4": line4["5"], "part2_line7": part_b["5"],
            "section_c_line2": part_b["6"]}
