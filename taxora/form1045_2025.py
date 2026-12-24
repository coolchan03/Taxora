"""Form 1045 (2025), Application for Tentative Refund: lines 10-32, Computation of Decrease in Tax.

Calculation only. Sources: 2025 Form 1045 and the 2025 Instructions for Form 1045.

- Line 1: what is carried back (1a NOL from Form 172, 1b unused general business credit, 1c net
  section 1256 contracts loss). With 1a and 1c blank, lines 10 through 15 are skipped.
- "Before carryback" columns hold the carryback year's amounts as shown on the original or amended
  return (after any adjustment). They are entered.
- "After carryback": line 10 is the NOL deduction after carryback (figured with Form 172), line 11
  the refigured AGI, line 12 the refigured deductions (charitable contributions aren't refigured;
  the standard deduction stays), line 14 the exemption allowed for that year, line 16 the tax on
  the refigured line 15 (Form 4970 and 4972 taxes included), lines 17-18 and 20-22 refigured,
  line 25 (self-employment tax) and line 26 (Additional Medicare Tax) not adjusted, line 27
  refigured NIIT, line 29 other taxes. Line 31 is each column's "after" line 30; line 32 is line 30
  "before" less line 31.
- Farming losses are carried back 2 years; a net section 1256 contracts loss 3 years.

Line 16 can be figured here only on ordinary rates (`ordinary_rates_only=True`): the Tax Table
under $100,000, else the Tax Computation Worksheet, for 2022, 2023 or 2024. The Tax Table is built
from each year's Tax Rate Schedule (each $25 or $50 row's midpoint, rounded to the whole dollar);
that construction reproduces every row of the 2024 Tax Table in taxora.individual_regular_tax.
Then the "before" line 16 is checked against the same method, so a return that used another method
is refused. Otherwise line 16 "after" is entered with the method used (the form asks for an
explanation). Other refigured lines are entered: their worksheets live with each year's return.
Line 10 is entered from Form 172 (the 80% limit and the amount left for the next year are figured
there); this module checks only that the NOL deductions added across the years don't exceed lines
1a plus 1c and that each year's refigured AGI falls by at least the NOL deduction it adds.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.schedule_j_2025 import RATES, rate_schedule_tax

ZERO = Decimal("0.00")
YEARS = (2022, 2023, 2024)
COLUMNS = ("3rd_preceding", "2nd_preceding", "1st_preceding")
ENTERED_BEFORE = ("10", "11", "12", "14", "16", "17", "18", "20", "21", "22", "25", "26", "27", "29")
ENTERED_AFTER = ("10", "11", "12", "14", "16", "17", "18", "20", "21", "22", "27", "29")
SIGNED = {"11", "12"}
SOURCES = {
    "form": "Form 1045 (2025), Application for Tentative Refund, lines 1-33",
    "instructions": "Instructions for Form 1045 (2025), Lines 10 Through 32",
    "tax": "Instructions for Schedule J (Form 1040) (2025), 2022-2024 Tax Rate Schedules",
}


class Form1045Error(ValueError):
    pass


def _need(ok, msg):
    if not ok:
        raise Form1045Error(msg)


def _amt(where, line, value, signed=False):
    if value is None:
        return ZERO
    try:
        v = money(str(value))
    except Exception:
        raise Form1045Error(f"Form 1045 {where} line {line}: not an amount.") from None
    _need(signed or v >= 0, f"Form 1045 {where} line {line} can't be negative.")
    return v


def tax_on_ordinary_rates(year, status, taxable):
    """Tax for a carryback year on ordinary rates: Tax Table under $100,000, else the schedule."""
    _need(year in YEARS, "Ordinary-rate tax is built for carryback years 2022, 2023 and 2024.")
    _need(status in ("single", "mfj", "mfs", "hoh", "qss"), "Unknown filing status.")
    ti = money(str(taxable))
    if ti <= 0:
        return ZERO
    if ti >= 100000:
        return rate_schedule_tax(year, status, ti)
    if ti < 5:
        return ZERO
    if ti < 15:
        lo, hi = 5, 15
    elif ti < 25:
        lo, hi = 15, 25
    elif ti < 3000:
        lo = int(ti // 25 * 25)
        hi = lo + 25
    else:
        lo = int(ti // 50 * 50)
        hi = lo + 50
    mid = (Decimal(lo) + Decimal(hi)) / 2
    return rate_schedule_tax(year, status, mid).quantize(Decimal(1), rounding=ROUND_HALF_UP) + ZERO


def form1045(*, carryback, columns, reviewed, claim_of_right="0", form172_part2=None):
    """carryback: {"1a", "1b", "1c"} amounts (Form 172 figures the NOL; 1a is its loss).
    columns: {"3rd_preceding"|"2nd_preceding"|"1st_preceding": {"year", "filing_status",
    "ordinary_rates_only" (bool), "before": {line: amount}, "after": {line: amount},
    "after_16_method" (text, when line 16 "after" is entered)}}.
    form172_part2: optionally, a taxora.form1041_nol.form172_part2_estate_trust result for an
    estate or trust; its first column is the second preceding year and its second the first
    preceding year (Form 172 Part II). Its line 1 must equal line 1a, and each year's added NOL
    deduction (line 10 after less before) must equal the NOL that column absorbs (line 1 less
    line 10).
    Returns {column: {"before": {...}, "after": {...}, "31", "32"}, "33", "sources"}.
    """
    _need(reviewed is True, "Form 1045: confirm the carryback-year entries were reviewed.")
    _need(type(carryback) is dict and set(carryback) <= {"1a", "1b", "1c"},
          "carryback takes lines 1a, 1b and 1c.")
    c1 = {k: _amt("line 1", k, carryback.get(k)) for k in ("1a", "1b", "1c")}
    _need(any(c1.values()), "Form 1045 needs an amount on line 1a, 1b or 1c.")
    _need(type(columns) is dict and columns and set(columns) <= set(COLUMNS),
          f"columns are keyed by {COLUMNS}.")
    loss = bool(c1["1a"] or c1["1c"])
    years = {}
    out = {}
    used_nol = ZERO
    for key in COLUMNS:
        if key not in columns:
            continue
        col = columns[key]
        _need(type(col) is dict, f"Column {key} must be a mapping.")
        unknown = set(col) - {"year", "filing_status", "ordinary_rates_only", "before", "after",
                              "after_16_method"}
        _need(not unknown, f"Column {key}: unknown entries {sorted(unknown)}.")
        year = col.get("year")
        _need(year in YEARS, f"Column {key}: carryback year must be one of {YEARS}.")
        years[key] = year
        status = col.get("filing_status")
        b_in, a_in = col.get("before") or {}, col.get("after") or {}
        _need(type(b_in) is dict and type(a_in) is dict, f"Column {key}: before/after are mappings.")
        _need(set(b_in) <= set(ENTERED_BEFORE), f"Column {key} before: enter only lines {ENTERED_BEFORE}.")
        _need(set(a_in) <= set(ENTERED_AFTER), f"Column {key} after: enter only lines {ENTERED_AFTER} "
              "(lines 25 and 26 aren't adjusted for a carryback).")
        b = {ln: _amt(f"{key} before", ln, b_in.get(ln), ln in SIGNED) for ln in ENTERED_BEFORE}
        a = {ln: _amt(f"{key} after", ln, a_in.get(ln), ln in SIGNED) for ln in ENTERED_AFTER}
        if not loss:
            for ln in ("10", "11", "12", "14"):
                _need(b_in.get(ln) is None and a_in.get(ln) is None,
                      "With lines 1a and 1c blank, skip lines 10 through 15.")
            a.update({ln: ZERO for ln in ("10", "11", "12", "14")})
        else:
            for ln in ("11", "12"):
                _need(a_in.get(ln) is not None, f"Column {key}: enter the refigured line {ln} after carryback.")
            if a_in.get("14") is None:
                a["14"] = b["14"]
            _need(a["10"] >= b["10"], f"Column {key}: the NOL deduction after carryback can't be less than before.")
            used_nol += a["10"] - b["10"]
            _need(b["11"] - a["11"] >= a["10"] - b["10"],
                  f"Column {key}: refigured AGI must fall by at least the added NOL deduction.")
        a["25"], a["26"] = b["25"], b["26"]
        for side in (b, a):
            side["13"] = side["11"] - side["12"]
            side["15"] = side["13"] - side["14"]
        if col.get("ordinary_rates_only") is True:
            _need(status in ("single", "mfj", "mfs", "hoh", "qss"),
                  f"Column {key}: give the carryback year's filing status.")
            figured = tax_on_ordinary_rates(year, status, b["15"])
            _need(abs(figured - b["16"]) <= Decimal("1"),
                  f"Column {key}: line 16 before ({b['16']}) isn't the ordinary-rate tax on line 15 "
                  f"({figured}); enter line 16 after with the method used.")
            _need(a_in.get("16") is None, f"Column {key}: line 16 after is figured here; don't enter it.")
            a["16"] = tax_on_ordinary_rates(year, status, a["15"])
            a["16_method"] = (f"Tax Computation Worksheet--{year}" if a["15"] >= 100000
                              else f"Tax Table--{year}")
        else:
            _need(col.get("ordinary_rates_only") in (None, False), "ordinary_rates_only is True or False.")
            _need(a_in.get("16") is not None and col.get("after_16_method"),
                  f"Column {key}: enter line 16 after and after_16_method (the method used).")
            a["16_method"] = str(col["after_16_method"])
        for side in (b, a):
            side["19"] = side["16"] + side["17"] + side["18"]
            side["23"] = side["20"] + side["21"] + side["22"]
            side["24"] = side["19"] - side["23"]
            side["30"] = side["24"] + side["25"] + side["26"] + side["27"] + side["29"]
        out[key] = {"year": year, "before": b, "after": a, "31": a["30"], "32": b["30"] - a["30"]}
    if loss:
        _need(used_nol <= c1["1a"] + c1["1c"],
              "The NOL deductions added in the carryback years are more than the loss on lines 1a and 1c.")
    if form172_part2 is not None:
        _need(type(form172_part2) is dict and type(form172_part2.get("columns")) is list
              and 1 <= len(form172_part2["columns"]) <= 2, "form172_part2 is a Form 172 Part II result.")
        p2 = form172_part2["columns"]
        _need(money(str(p2[0]["1"])) == c1["1a"], "Form 172 Part II line 1 must equal Form 1045 line 1a.")
        for key, pc in zip(("2nd_preceding", "1st_preceding"), p2):
            _need(key in out, f"Form 172 Part II has a column for the {key.replace('_', ' ')} year; "
                  "give that Form 1045 column too.")
            absorbed = money(str(pc["1"])) - money(str(pc["10"]))
            added = out[key]["after"]["10"] - out[key]["before"]["10"]
            _need(added == absorbed, f"Column {key}: the added NOL deduction ({added}) isn't the NOL "
                  f"Form 172 Part II absorbs there ({absorbed}).")
    order = [years[k] for k in COLUMNS if k in years]
    _need(order == sorted(set(order)), "Carryback years must run from the earliest column to the latest.")
    out["33"] = _amt("line", "33", claim_of_right)
    out["1"] = c1
    out["sources"] = dict(SOURCES)
    return out
