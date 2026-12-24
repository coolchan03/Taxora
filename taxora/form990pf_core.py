"""Form 990-PF (2025) Part V excise tax on investment income, Part IX minimum investment return, Part X
distributable amount and Part XI qualifying distributions.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f990pf--2025.pdf.
  Part V: 1b = 1.39% (0.0139) of Part I line 27b for domestic foundations (exempt foreign organizations: 4% of
    Part I line 12 column (b)); line 1 is N/A (0) for an exempt operating foundation described in section
    4940(d)(2); 3 = 1 + 2; 5 = max(3 - 4, 0); 7 = 6a + 6b + 6c + 6d; 9 = 5 + 8 - 7 when positive;
    10 = 7 - (5 + 8) when positive.
  Part IX: 1d = 1a + 1b + 1c; 3 = 1d - 2 (line 1e reduction as entered, already inside 1a and 1c); 4 = 1.5%
    of line 3, or a larger amount with the attached explanation (i990pf Line 4); 5 = 3 - 4; for a short tax
    period line 6 uses 5% x days / 365 (366 in a leap year) (i990pf Line 6);
    6 = 5% of line 5.
  Part X: 2c = 2a + 2b; 3 = 1 - 2c; 5 = 3 + 4; 7 = 5 - 6 (not below zero).
  Part XI: 4 = 1a + 1b + 2 + 3a + 3b.
Part I line 27b (net investment income), line 12 column (b), Part V lines 2, 4 and 8, Part IX lines 1a-1c, 1e
and 2, Part X lines 2b, 4 and 6 and Part XI lines 1a-3b are caller inputs, with 2a taken from Part V line 5.
Amounts are rounded half-up to whole cents.

Refused (ValueError): negative entries; a net investment income entry below zero (a loss gives 0 only when
entered as 0); an exempt operating foundation with excise tax entered; a foreign organization without Part I
line 12 column (b); a cash-deemed-held amount above 1.5%; unreviewed; Part X line 7 below zero.
Part XII (undistributed income) is figured by ``part12`` and Part XIII (private operating
foundation tests) by ``part13`` (see their docstrings).
Part I totals and line 27 are figured by ``part1``, Part II balance sheets by ``part2``, Part III
changes in net assets by ``part3`` and Part IV capital gains by ``part4``.
Not built: the Part I column (b)/(c) classification tests, Part
VI-A and VI-B questions, Part VII-VIII, the section 4940(e) reduced 1% rate, and the Form 4720 taxes.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.money import CENT, arithmetic_context, money

ZERO = Decimal("0.00")
RATE_DOMESTIC = Decimal("0.0139")
RATE_FOREIGN = Decimal("0.04")
CASH_RATE = Decimal("0.015")
MIR_RATE = Decimal("0.05")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Form 990-PF entry: {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise ValueError(f"Form 990-PF {label} can't be negative.")
    return amount


def _c(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def part5(*, kind, line27b, part1_line12b, line2, line4, credits, line8, reviewed, form_2220=None):
    """kind: "domestic", "exempt_foreign" or "exempt_operating"; credits: {"6a","6b","6c","6d"}.

    form_2220: Form 2220 inputs (taxora.form2220.compute) without filer and line_1_total_tax; line 8
    is then the Form 2220 penalty, with Form 2220 line 1 the tax on Part V line 5 (i990pf 2025:
    the section 6655 penalty "applies to the tax on net investment income"; Form 2220 uses the
    5th month for the first installment and the period end). line8 must then be 0.
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF Part V requires an explicitly reviewed input set.")
    if kind not in ("domestic", "exempt_foreign", "exempt_operating"):
        raise ValueError("Form 990-PF Part V kind must be domestic, exempt_foreign or exempt_operating.")
    if kind == "domestic":
        l1 = _c(_amt("Part I line 27b", line27b) * RATE_DOMESTIC)
    elif kind == "exempt_foreign":
        if part1_line12b is None:
            raise ValueError("Form 990-PF exempt foreign organizations need Part I line 12 column (b).")
        l1 = _c(_amt("Part I line 12 column (b)", part1_line12b) * RATE_FOREIGN)
    else:
        l1 = ZERO
    l2 = _amt("Part V line 2", line2)
    if kind == "exempt_operating" and l2:
        raise ValueError("Form 990-PF exempt operating foundations have no excise tax; line 2 must be 0.")
    l3 = l1 + l2
    l5 = max(l3 - _amt("Part V line 4", line4), ZERO)
    l7 = sum((_amt(f"Part V line {k}", credits.get(k)) for k in ("6a", "6b", "6c", "6d")), ZERO)
    l8 = _amt("Part V line 8", line8)
    f2220 = None
    if form_2220 is not None:
        from taxora.form2220 import compute as form2220
        if l8 != ZERO:
            raise ValueError("Form 990-PF Part V line 8 is figured from Form 2220; don't enter it too.")
        if type(form_2220) is not dict or {"filer", "line_1_total_tax"} & set(form_2220):
            raise ValueError("Form 2220 inputs for Form 990-PF leave out filer and line_1_total_tax.")
        paid = sum((money(p["amount"] if isinstance(p.get("amount"), str) else str(p.get("amount")))
                    for p in form_2220.get("payments") or []), ZERO)
        if paid != money(str(credits.get("6a"))):
            raise ValueError("Form 2220 payments must add up to Part V line 6a (2025 estimated tax "
                             "payments and the 2024 overpayment credited).")
        if money(str(form_2220.get("line_2c", "0"))) != ZERO:
            raise ValueError("Form 990-PF has no fuels credit; Form 2220 line 2c must be 0.")
        f2220 = form2220({**form_2220, "filer": "990-PF", "line_1_total_tax": f"{l5:.2f}"})
        l8 = f2220["penalty"]
    owed = l5 + l8
    out = {"1": l1, "3": l3, "5": l5, "7": l7, "8": l8,
           "9": owed - l7 if owed > l7 else ZERO, "10": l7 - owed if l7 > owed else ZERO}
    if f2220 is not None:
        out["form_2220"] = f2220
    return out


def part9(*, line1a, line1b, line1c, line2, line4_cash_deemed=None, greater_cash_statement=None,
          short_period_days=None, leap_year=False, reviewed):
    if reviewed is not True:
        raise ValueError("Form 990-PF Part IX requires an explicitly reviewed input set.")
    l1d = _amt("1a", line1a) + _amt("1b", line1b) + _amt("1c", line1c)
    l2 = _amt("line 2", line2)
    if l2 > l1d:
        raise ValueError("Form 990-PF Part IX line 2 can't be more than line 1d.")
    l3 = l1d - l2
    l4 = _c(l3 * CASH_RATE)
    if line4_cash_deemed is not None and _amt("line 4", line4_cash_deemed) != l4:
        # Form line 4: "1.5% of line 3 (for greater amount, see instructions)". A larger cash amount
        # (Regulations section 53.4942(a)-2(c)(3)(iv)) needs the foundation's attached explanation; a smaller
        # one isn't allowed.
        entered = _amt("line 4", line4_cash_deemed)
        if entered < l4 or not str(greater_cash_statement or "").strip():
            raise ValueError("Form 990-PF Part IX line 4 is 1.5% of line 3, or a greater amount with the attached "
                             "explanation (greater_cash_statement); it can't be less.")
        if entered > l3:
            raise ValueError("Form 990-PF Part IX line 4 can't be more than line 3.")
        l4 = entered
    l5 = l3 - l4
    # i990pf Line 6: for a tax period of less than 12 months the 5% is multiplied by the days in the short
    # period over 365 (366 in a leap year).
    rate = MIR_RATE
    if short_period_days is not None:
        year = 366 if leap_year is True else 365
        if type(short_period_days) is not int or not 1 <= short_period_days < year:
            raise ValueError("Form 990-PF Part IX short_period_days must be a whole number of days under a full year.")
        with localcontext(arithmetic_context()):
            rate = MIR_RATE * Decimal(short_period_days) / Decimal(year)
    return {"1d": l1d, "3": l3, "4": l4, "5": l5, "6": _c(l5 * rate),
            "greater_cash_statement": greater_cash_statement if l4 != _c(l3 * CASH_RATE) else None}


def part10(*, line1, line2a, line2b, line4, line6, reviewed):
    if reviewed is not True:
        raise ValueError("Form 990-PF Part X requires an explicitly reviewed input set.")
    l2c = _amt("2a", line2a) + _amt("2b", line2b)
    l3 = _amt("line 1", line1) - l2c
    if l3 < 0:
        raise ValueError("Form 990-PF Part X line 3 is below zero; lines 2a and 2b exceed line 1.")
    l5 = l3 + _amt("line 4", line4)
    l7 = l5 - _amt("line 6", line6)
    if l7 < 0:
        raise ValueError("Form 990-PF Part X line 7 can't be below zero.")
    return {"2c": l2c, "3": l3, "5": l5, "7": l7}


def part11(*, line1a, line1b, line2, line3a, line3b, reviewed):
    if reviewed is not True:
        raise ValueError("Form 990-PF Part XI requires an explicitly reviewed input set.")
    return {"4": _amt("1a", line1a) + _amt("1b", line1b) + _amt("line 2", line2)
            + _amt("3a", line3a) + _amt("3b", line3b)}


CARRY_YEARS = (2020, 2021, 2022, 2023, 2024)


def part12(*, line1, line2a, line2b, carryovers, line4_qualifying, election_4b="0",
           election_4c="0", line6c="0", line7_by_source=None, reviewed):
    """Form 990-PF Part XII Undistributed Income (f990pf--2025.pdf; i990pf 2025 Part XII).

    line1: Part X line 7; line4_qualifying: Part XI line 4. carryovers: {year: amount} for the
    excess distributions carried to 2025 from 2020-2024 (lines 3a-3e). election_4b / election_4c:
    the amounts the foundation elected (Regulations 53.4942(a)-3(d)(2)) to apply to years before
    2024 or to treat as out of corpus. line7_by_source: {year or 2025: amount} of line 7
    distributions out of corpus, by the carryover year they come from (2025 = this year's corpus
    amounts on lines 4c and 4e).

    4a = qualifying distributions up to line 2a; 4b and 4c as elected from what remains; 4d =
    enough of the rest to reduce line 1 to zero; 4e = the rest. Line 5 applies the carryovers,
    oldest first, "only to the extent that the undistributed income exceeds its qualifying
    distributions for the year" (line 1 less the distributions after 4a and 4b). 6a = 3f + 4c +
    4e - 5; 6b = 2b - 4b; 6d = 6b - 6c; 6e = 2a - 4a; 6f = 1 - 4d - 5 (never below zero); line 8 =
    the 2020 carryover not applied on line 5 or 7; 9 = 6a - 7 - 8, never below zero; line 10 = what
    is left of each year (its total is line 9).
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF Part XII requires an explicitly reviewed input set.")
    l1 = _amt("Part XII line 1", line1)
    l2a = _amt("Part XII line 2a", line2a)
    l2b = _amt("Part XII line 2b", line2b)
    if not isinstance(carryovers, dict) or set(carryovers) - set(CARRY_YEARS):
        raise ValueError("Form 990-PF Part XII line 3 carryovers are by year, 2020 through 2024.")
    carry = {y: _amt(f"Part XII line 3 ({y})", carryovers.get(y, "0")) for y in CARRY_YEARS}
    l3f = sum(carry.values(), ZERO)
    q = _amt("Part XII line 4 (Part XI line 4)", line4_qualifying)
    l4a = min(q, l2a)
    rest = q - l4a
    l4b = _amt("Part XII line 4b election", election_4b)
    if l4b > rest or l4b > l2b:
        raise ValueError("Form 990-PF Part XII line 4b can't be more than the qualifying "
                         "distributions left after line 4a or the undistributed income on line 2b.")
    rest -= l4b
    l4c = _amt("Part XII line 4c election", election_4c)
    if l4c > rest:
        raise ValueError("Form 990-PF Part XII line 4c can't be more than the qualifying "
                         "distributions left after lines 4a and 4b.")
    l4d = min(rest - l4c, l1)
    l4e = rest - l4c - l4d
    l5 = min(l3f, max(l1 - rest, ZERO))
    left = dict(carry)
    to_apply = l5
    for y in CARRY_YEARS:
        used = min(left[y], to_apply)
        left[y] -= used
        to_apply -= used
    l6a = l3f + l4c + l4e - l5
    l6b = l2b - l4b
    l6c = _amt("Part XII line 6c", line6c)
    if l6c > l6b:
        raise ValueError("Form 990-PF Part XII line 6c can't be more than line 6b.")
    l7_src = dict(line7_by_source or {})
    if set(l7_src) - set(CARRY_YEARS + (2025,)):
        raise ValueError("Form 990-PF Part XII line 7 sources are carryover years 2020-2024 or 2025.")
    current = l4c + l4e
    for src, amount in list(l7_src.items()):
        amount = _amt(f"Part XII line 7 from {src}", amount)
        available = current if src == 2025 else left[src]
        if amount > available:
            raise ValueError(f"Form 990-PF Part XII line 7: more taken from {src} than is left.")
        if src == 2025:
            current -= amount
        else:
            left[src] -= amount
        l7_src[src] = amount
    l7 = sum(l7_src.values(), ZERO)
    l8 = left.pop(2020)
    l9 = l6a - l7 - l8  # what is left of each source, so never below zero
    l10 = {str(y): left[y] for y in CARRY_YEARS[1:]}
    l10["2025"] = current
    return {"1": l1, "2a": l2a, "2b": l2b, "3": {str(y): v for y, v in carry.items()}, "3f": l3f,
            "4": q, "4a": l4a, "4b": l4b, "4c": l4c, "4d": l4d, "4e": l4e, "5": l5, "6a": l6a,
            "6b": l6b, "6c": l6c, "6d": l6b - l6c, "6e": l2a - l4a,
            "6f": max(l1 - l4d - l5, ZERO), "7": l7, "8": l8, "9": l9, "10": l10}


PART13_YEARS = ("2025", "2024", "2023", "2022")
TWO_THIRDS = Decimal(2) / Decimal(3)


def part13(*, years, alternative, method, reviewed):
    """Form 990-PF Part XIII private operating foundation tests (f990pf--2025.pdf Part XIII;
    i990pf 2025 Part XIII and section 4942(j)(3)).

    years: {"2025", "2024", "2023", "2022"} -> {"adjusted_net_income", "minimum_investment_return",
    "qualifying", "not_direct"} plus, for the alternative test relied on, "assets_total" and
    "assets_qualifying" (assets), or "support_other", "support_public", "support_largest_exempt" and
    "gross_investment_income" (support). The endowment test uses the minimum investment return.
    alternative: "assets", "endowment" or "support"; method: "three_of_four" (any 3 of the 4 years)
    or "aggregate" (column (e) totals); one method is used for both tests, as the instructions say.

    Per year: 2a = the smaller of adjusted net income and minimum investment return; 2b = 85% of
    2a; 2e = 2c - 2d. Income test: 2e at least 2b. Assets: qualifying assets at least 65% of all
    assets. Endowment: 2e at least 3b = 2/3 of the minimum investment return. Support: support from
    the public and 5 or more exempt organizations at least 85% of support other than gross
    investment income, no more than 25% of it from one exempt organization, and gross investment
    income no more than half of all support.
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF Part XIII requires an explicitly reviewed input set.")
    if alternative not in ("assets", "endowment", "support"):
        raise ValueError("Form 990-PF Part XIII alternative test must be assets, endowment or support.")
    if method not in ("three_of_four", "aggregate"):
        raise ValueError("Form 990-PF Part XIII method must be three_of_four or aggregate.")
    if not isinstance(years, dict) or set(years) != set(PART13_YEARS):
        raise ValueError("Form 990-PF Part XIII needs entries for 2025, 2024, 2023 and 2022.")
    extra = {"assets": ("assets_total", "assets_qualifying"), "endowment": (),
             "support": ("support_other", "support_public", "support_largest_exempt",
                         "gross_investment_income")}[alternative]
    keys = ("adjusted_net_income", "minimum_investment_return", "qualifying", "not_direct") + extra
    cols = {}
    for y in PART13_YEARS:
        row = years[y]
        if not isinstance(row, dict):
            raise ValueError(f"Form 990-PF Part XIII {y} entries must be a dict.")
        v = {k: _amt(f"Part XIII {y} {k}", row.get(k)) for k in keys}
        if v["not_direct"] > v["qualifying"]:
            raise ValueError(f"Form 990-PF Part XIII {y}: line 2d can't be more than line 2c.")
        cols[y] = v
    total = {k: sum((cols[y][k] for y in PART13_YEARS), ZERO) for k in keys}

    def figure(v, a2=None):
        out = {"2a": min(v["adjusted_net_income"], v["minimum_investment_return"]) if a2 is None else a2}
        out["2b"] = _c(out["2a"] * Decimal("0.85"))
        out["2c"], out["2d"] = v["qualifying"], v["not_direct"]
        out["2e"] = v["qualifying"] - v["not_direct"]
        out["income_test"] = out["2e"] >= out["2b"]
        if alternative == "assets":
            out["3a1"], out["3a2"] = v["assets_total"], v["assets_qualifying"]
            out["alternative_test"] = v["assets_qualifying"] >= v["assets_total"] * Decimal("0.65")
        elif alternative == "endowment":
            out["3b"] = _c(v["minimum_investment_return"] * TWO_THIRDS)
            out["alternative_test"] = out["2e"] >= out["3b"]
        else:
            s1, s2 = v["support_other"], v["support_public"]
            s3, s4 = v["support_largest_exempt"], v["gross_investment_income"]
            out.update({"3c1": s1, "3c2": s2, "3c3": s3, "3c4": s4})
            out["alternative_test"] = (s2 >= s1 * Decimal("0.85") and s3 <= s1 * Decimal("0.25")
                                       and s4 <= (s1 + s4) / 2)
        return out

    per_year = {y: figure(cols[y]) for y in PART13_YEARS}
    # Column (e) adds each line across the years (line 2a is the total of the yearly 2a amounts).
    col_e = figure(total, a2=sum((per_year[y]["2a"] for y in PART13_YEARS), ZERO))
    if method == "aggregate":
        meets = col_e["income_test"] and col_e["alternative_test"]
    else:
        # The instructions: "by satisfying the tests for any 3 years during a 4-year period"; both
        # tests are taken in the same 3 years here (the stricter reading).
        meets = sum(per_year[y]["income_test"] and per_year[y]["alternative_test"]
                    for y in PART13_YEARS) >= 3
    return {"years": per_year, "e": col_e, "method": method, "alternative": alternative,
            "operating_foundation_tests_met": meets}


PART1_REVENUE = ("1", "3", "4", "5a", "6a", "7", "8", "9", "10c", "11")
PART1_EXPENSES = ("13", "14", "15", "16a", "16b", "16c", "17", "18", "19", "20", "21", "22", "23",
                  "25")
PART1_SIGNED = ("6a", "10c", "11")
PART1_COLUMNS = ("a", "b", "c", "d")


def part1(*, entries, reviewed, line5b=None):
    """Form 990-PF Part I Analysis of Revenue and Expenses (f990pf--2025.pdf), totals only.

    entries: {line: {"a", "b", "c", "d"}} for revenue lines 1, 3, 4, 5a, 6a, 7, 8, 9, 10c, 11 and
    expense lines 13-23 and 25. Line 5a is gross rents in the columns; line 5b (net rental income
    or loss) goes "on the entry line to the left of column (a)" (i990pf 2025 Part I lines 5a and 5b),
    so it is passed as line5b and isn't in the totals. Revenue has no column (d) (disbursements). Line 12 = lines 1-11;
    24 = lines 13-23; 26 = 24 + 25; 27a = 12(a) - 26(a); 27b = 12(b) - 26(b) and 27c = 12(c) -
    26(c), each 0 when negative, as printed. Lines 6a, 10c and 11 may be losses. Which amounts
    belong in columns (b) and (c) (net investment income and adjusted net income) follows the i990pf
    2025 column instructions and is the caller's reviewed classification; it isn't tested here.
    Line 27b feeds Part V line 1b and line 26 column (d) feeds Part XI line 1a.
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF Part I requires an explicitly reviewed input set.")
    if not isinstance(entries, dict) or set(entries) - set(PART1_REVENUE + PART1_EXPENSES):
        raise ValueError("Form 990-PF Part I entries are by line: revenue 1, 3, 4, 5a, 6a, 7, 8, 9, "
                         "10c, 11 and expenses 13-23 and 25.")
    lines = {}
    for line in PART1_REVENUE + PART1_EXPENSES:
        row = entries.get(line) or {}
        if not isinstance(row, dict) or set(row) - set(PART1_COLUMNS):
            raise ValueError(f"Form 990-PF Part I line {line} takes columns a, b, c and d.")
        vals = {}
        for col in PART1_COLUMNS:
            raw = row.get(col)
            raw = "0" if raw is None else raw
            amount = money(raw if isinstance(raw, (str, int)) else str(raw))
            if amount < ZERO and line not in PART1_SIGNED:
                raise ValueError(f"Form 990-PF Part I line {line} column ({col}) can't be negative.")
            vals[col] = amount
        if line in PART1_REVENUE and vals["d"] != ZERO:
            raise ValueError(f"Form 990-PF Part I line {line}: revenue has no column (d).")
        lines[line] = vals

    def total(keys):
        return {c: sum((lines[k][c] for k in keys), ZERO) for c in PART1_COLUMNS}
    l12 = total(PART1_REVENUE)
    l24 = total(PART1_EXPENSES[:-1])
    l26 = {c: l24[c] + lines["25"][c] for c in PART1_COLUMNS}
    l5b = None if line5b is None else money(line5b if isinstance(line5b, (str, int)) else str(line5b))
    return {**lines, "5b": l5b, "12": l12, "24": l24, "26": l26, "27a": l12["a"] - l26["a"],
            "27b": max(l12["b"] - l26["b"], ZERO), "27c": max(l12["c"] - l26["c"], ZERO)}


PART2_ASSETS = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10a", "10b", "10c", "11", "12", "13", "14",
                "15")
PART2_NETTED = ("3", "4", "7", "11", "14")
PART2_LIABILITIES = ("17", "18", "19", "20", "21", "22")
PART2_NET_ASSETS = {"asc958": ("24", "25"), "other": ("26", "27", "28")}


def _signed(label, value):
    if value is None:
        raise ValueError(f"Missing Form 990-PF entry: {label}; enter 0 if none.")
    return money(value if isinstance(value, (str, int)) else str(value))


def part2(*, entries, method, under_5000, reviewed, gross=None):
    """Form 990-PF Part II Balance Sheets (f990pf--2025.pdf page 2; i990pf 2025 Part II).

    entries: {line: {"a", "b"[, "c"]}}: assets 1-15 take beginning (a) and end (b) book value and
    end fair market value (c); liabilities 17-22 and net assets take (a) and (b). method "asc958"
    (FASB ASC 958: lines 24 and 25) or "other" (lines 26-28); the other set is refused. gross:
    {line: {"gross", "less"}} for the end-of-year description column of lines 3, 4, 7, 11 and 14
    (receivable less allowance, basis less depreciation); each must give column (b).
    under_5000: True when total assets per books were under $5,000 at all times during the year;
    then only line 16 of column (c) is entered ("need not complete lines 1 through 15 of column
    (c)") and it is passed as line16c.
    Line 16 = lines 1-15 (i990pf line 16); 23 = 17-22; 29 = 24 + 25 or 26-28; 30 = 23 + 29 and must
    equal line 16 in columns (a) and (b) (i990pf line 30). Net assets may be negative. Line 16
    column (c) is also Item I on page 1.
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF Part II requires an explicitly reviewed input set.")
    if method not in PART2_NET_ASSETS:
        raise ValueError("Form 990-PF Part II method is asc958 (lines 24-25) or other (lines 26-28).")
    if type(under_5000) is not bool:
        raise ValueError("Form 990-PF Part II under_5000 must be true or false.")
    net_lines = PART2_NET_ASSETS[method]
    allowed = set(PART2_ASSETS + PART2_LIABILITIES + net_lines) | ({"16"} if under_5000 else set())
    if not isinstance(entries, dict) or set(entries) - allowed:
        other = PART2_NET_ASSETS["other" if method == "asc958" else "asc958"]
        raise ValueError(f"Form 990-PF Part II entries are lines 1-15, 17-22 and {', '.join(net_lines)}; "
                         f"lines {', '.join(other)} belong to the other net asset method"
                         + ("" if under_5000 else ", and line 16 is figured") + ".")
    out = {}
    for line in PART2_ASSETS + PART2_LIABILITIES + net_lines:
        row = entries.get(line) or {}
        cols = ("a", "b", "c") if line in PART2_ASSETS and not under_5000 else ("a", "b")
        if not isinstance(row, dict) or set(row) - set(cols):
            raise ValueError(f"Form 990-PF Part II line {line} takes columns {', '.join(cols)}"
                             + (" (column (c) is only line 16 when assets were under $5,000)"
                                if line in PART2_ASSETS and under_5000 else "") + ".")
        out[line] = {c: (_signed if line in net_lines else _amt)(f"Part II line {line} column ({c})",
                                                                  row.get(c, "0")) for c in cols}
    for line, d in (gross or {}).items():
        if line not in PART2_NETTED or not isinstance(d, dict) or set(d) != {"gross", "less"}:
            raise ValueError("Form 990-PF Part II gross is {line: {gross, less}} for lines 3, 4, 7, 11 and 14.")
        g, less = _amt(f"Part II line {line} gross", d["gross"]), _amt(f"Part II line {line} less", d["less"])
        if g - less != out[line]["b"]:
            raise ValueError(f"Form 990-PF Part II line {line}: {g} less {less} must equal column (b) "
                             f"{out[line]['b']}.")
        out[line]["gross"], out[line]["less"] = g, less
    l16 = {c: sum((out[k][c] for k in PART2_ASSETS), ZERO) for c in ("a", "b")}
    if under_5000:
        row = entries.get("16") or {}
        if not isinstance(row, dict) or set(row) != {"c"}:
            raise ValueError("Form 990-PF Part II: with assets under $5,000, enter line 16 column (c) only.")
        l16["c"] = _amt("Part II line 16 column (c)", row["c"])
        if max(l16["a"], l16["b"]) >= Decimal("5000"):
            raise ValueError("Form 990-PF Part II: under_5000 is for total assets per books under $5,000 at "
                             "all times; line 16 shows $5,000 or more.")
    else:
        l16["c"] = sum((out[k]["c"] for k in PART2_ASSETS), ZERO)
    l23 = {c: sum((out[k][c] for k in PART2_LIABILITIES), ZERO) for c in ("a", "b")}
    l29 = {c: sum((out[k][c] for k in net_lines), ZERO) for c in ("a", "b")}
    l30 = {c: l23[c] + l29[c] for c in ("a", "b")}
    for c, when in (("a", "beginning"), ("b", "end")):
        if l30[c] != l16[c]:
            raise ValueError(f"Form 990-PF Part II line 30 ({when} of year, {l30[c]}) must equal total assets "
                             f"on line 16 ({l16[c]}) (i990pf 2025, line 30).")
    return {**out, "method": method, "16": l16, "23": l23, "29": l29, "30": l30, "item_i": l16["c"]}


def part3(*, part2_result, part1_result, line3, line5, reviewed):
    """Form 990-PF Part III Analysis of Changes in Net Assets or Fund Balances (f990pf--2025.pdf).

    1 = Part II line 29 column (a); 2 = Part I line 27a (column (a), i990pf Part III); 3 other
    increases and 5 decreases not included on line 2 (itemized, entered); 4 = 1 + 2 + 3;
    6 = 4 - 5 and must equal Part II line 29 column (b).
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF Part III requires an explicitly reviewed input set.")
    l1 = part2_result["29"]["a"]
    l2 = part1_result["27a"]
    l3 = _amt("Part III line 3", line3)
    l4 = l1 + l2 + l3
    l5 = _amt("Part III line 5", line5)
    l6 = l4 - l5
    if l6 != part2_result["29"]["b"]:
        raise ValueError(f"Form 990-PF Part III line 6 ({l6}) must equal Part II line 29 column (b) "
                         f"({part2_result['29']['b']}).")
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6}


def part4(*, rows, line3, reviewed):
    """Form 990-PF Part IV Capital Gains and Losses for Tax on Investment Income (f990pf--2025.pdf
    page 3; i990pf 2025 Part IV).

    rows: [{"description", "e", "f", "g"[, "how_acquired", "acquired", "sold", "dec_31_1969"]}]:
    (h) = (e) + (f) - (g). For an asset showing a gain and owned on December 31, 1969,
    dec_31_1969 = {"i", "j"} (fair market value and adjusted basis that day): (k) = (i) - (j) when
    more, and (l) = (h) - (k), not below 0; otherwise (l) is (h), gain or loss. Publicly traded
    securities may be one lump-sum row with no how_acquired or dates (i990pf).
    Line 2 = the total of column (l): a gain also goes on Part I line 7, a loss gives 0 there
    (losses offset gains only within the year). line3: net short-term capital gain or (loss)
    (sections 1222(5) and (6)), entered; a gain also goes on Part I line 8 column (c), a loss gives 0.
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF Part IV requires an explicitly reviewed input set.")
    if not isinstance(rows, list):
        raise ValueError("Form 990-PF Part IV rows must be a list.")
    out_rows = []
    keys = {"description", "e", "f", "g"}
    for i, r in enumerate(rows, 1):
        if not isinstance(r, dict) or not keys <= set(r) or set(r) - keys - {"how_acquired", "acquired", "sold",
                                                                              "dec_31_1969"}:
            raise ValueError(f"Form 990-PF Part IV row {i} needs description, e, f and g (and may give "
                             "how_acquired, acquired, sold and dec_31_1969).")
        if not isinstance(r["description"], str) or not r["description"].strip():
            raise ValueError(f"Form 990-PF Part IV row {i} needs a description (column (a)).")
        if r.get("how_acquired") not in (None, "P", "D"):
            raise ValueError(f"Form 990-PF Part IV row {i} column (b) is P (purchase) or D (donation).")
        e, f, g = (_amt(f"Part IV row {i} column ({c})", r[c]) for c in "efg")
        h = e + f - g
        row = {"description": r["description"], "e": e, "f": f, "g": g, "h": h}
        old = r.get("dec_31_1969")
        if old is not None:
            if h <= 0:
                raise ValueError(f"Form 990-PF Part IV row {i}: columns (i)-(k) are only for assets showing a "
                                 "gain in column (h).")
            if not isinstance(old, dict) or set(old) != {"i", "j"}:
                raise ValueError(f"Form 990-PF Part IV row {i} dec_31_1969 needs i and j.")
            iv, jv = _amt(f"Part IV row {i} column (i)", old["i"]), _amt(f"Part IV row {i} column (j)", old["j"])
            k = max(iv - jv, ZERO)
            row.update(i=iv, j=jv, k=k, l=max(h - k, ZERO))
        else:
            row["l"] = h
        out_rows.append(row)
    l2 = sum((r["l"] for r in out_rows), ZERO)
    l3 = _signed("Part IV line 3", line3)
    return {"rows": out_rows, "2": l2, "3": l3, "part1_line7": max(l2, ZERO), "part1_line8c": max(l3, ZERO)}


PART15A_LINES = ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "2", "3", "4", "5a", "5b", "6", "7", "8", "9", "10",
                 "11a", "11b", "11c", "11d", "11e")
PART15A_SIGNED = ("5a", "5b", "6", "8", "9", "10", "11a", "11b", "11c", "11d", "11e")
# i990pf 2025 Part XV-A "Comparing Part XV-A with Part I": Part XV-A lines -> Part I column (a) line.
PART15A_TIES = ((("3",), "3"), (("4",), "4"), (("5a", "5b", "6"), "5b"), (("8",), "6a"), (("10",), "10c"),
                (("1a", "1b", "1c", "1d", "1e", "1f", "1g", "2", "7", "9", "11a", "11b", "11c", "11d", "11e"), "11"))


def part15a(*, rows, part1_result, special_event_expenses="0", reviewed):
    """Form 990-PF Part XV-A Analysis of Income-Producing Activities (f990pf--2025.pdf; i990pf 2025).

    rows: {line: {"b", "d", "e"}} (column (b) unrelated business income, (d) excluded by section 512,
    513 or 514, (e) related or exempt function income; business and exclusion codes are entered with
    the screen, not here). 12 = each column's total; 13 = 12(b) + 12(d) + 12(e). Each line's (b) + (d) +
    (e) is tied to Part I column (a) by the instructions' table: 3 -> 3, 4 -> 4, 5 and 6 -> 5b, 8 -> 6a,
    10 -> 10c, and 1a-g, 2, 7, 9 and 11a-e -> 11, where line 9 is net of the special-event expenses
    included on Part I lines 13-23 (special_event_expenses). The line 13 worksheet must then hold:
    13 - Part I 5b (a loss added) + Part I 1 + Part I 5a + those expenses = Part I line 12, column (a).
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF Part XV-A requires an explicitly reviewed input set.")
    if type(rows) is not dict or set(rows) - set(PART15A_LINES):
        raise ValueError("Form 990-PF Part XV-A rows are by line: " + ", ".join(PART15A_LINES) + ".")
    special = _amt("Part XV-A special-event expenses", special_event_expenses)
    lines = {}
    for line in PART15A_LINES:
        row = rows.get(line) or {}
        if type(row) is not dict or set(row) - {"b", "d", "e"}:
            raise ValueError(f"Form 990-PF Part XV-A line {line} takes columns b, d and e.")
        vals = {}
        for col in ("b", "d", "e"):
            raw = row.get(col)
            v = _signed(f"Part XV-A line {line} column ({col})", "0" if raw is None else raw)
            if v < ZERO and line not in PART15A_SIGNED:
                raise ValueError(f"Form 990-PF Part XV-A line {line} column ({col}) can't be negative.")
            vals[col] = v
        lines[line] = vals
    l12 = {c: sum((lines[k][c] for k in PART15A_LINES), ZERO) for c in ("b", "d", "e")}
    l13 = l12["b"] + l12["d"] + l12["e"]
    p1 = part1_result
    five_b = p1["5b"] if p1.get("5b") is not None else ZERO
    for keys, p1_line in PART15A_TIES:
        got = sum((lines[k][c] for k in keys for c in ("b", "d", "e")), ZERO)
        want = five_b if p1_line == "5b" else p1[p1_line]["a"]
        if p1_line == "11":
            want -= special
        if got != want:
            raise ValueError(f"Form 990-PF Part XV-A lines {', '.join(keys)} total {got}, but Part I line {p1_line} "
                             f"column (a){' less special-event expenses' if p1_line == '11' else ''} is {want}.")
    check = l13 - five_b + p1["1"]["a"] + p1["5a"]["a"] + special
    if check != p1["12"]["a"]:
        raise ValueError(f"Form 990-PF Part XV-A line 13 worksheet gives {check}, not Part I line 12 column (a) "
                         f"{p1['12']['a']}.")
    return {**lines, "12": l12, "13": l13, "worksheet": check}
