"""Schedule D (Form 1041) 2025: Parts I-V and the Capital Loss Carryover Worksheet.

Sources (pinned, official IRS 2025 text):
  f1041sd--2025.pdf: Part I lines 1a-7, Part II lines 8a-16, Part III lines 17-19 in columns
    (1) beneficiaries, (2) estate or trust, (3) total, Part IV line 20 ($3,000 limit), Part V
    lines 21-45 (0% band to $3,250, 15% band to $15,900, line 42/44 from the 2025 Tax Rate
    Schedule).
  i1041sd--2025.pdf: line 7/16 netting; "Line 17, Column (1)" (beneficiaries' share; when
    losses are more than gains the net loss is allocated to the estate or trust); "Line 18a"
    (allocated like line 17); Capital Loss Carryover Worksheet lines 1-14; Part V and Schedule
    D Tax Worksheet conditions; line 45 goes to Form 1041 Schedule G line 1a.
  i1041--2025.pdf Schedule G line 1a: Part V or the Schedule D Tax Worksheet applies when the
    trust files Schedule D and has a net capital gain or qualified dividends and taxable income.

Refused (ValueError), never estimated:
  - column (g) adjustments on lines 1a and 8a (those lines are for transactions with none)
  - a beneficiaries' share (column (1)) that is negative, more than the total, or given when
    the total is a loss
  - the Schedule D Tax Worksheet case when line 18a or 19 in column (2) is zero or less
  - the Unrecaptured Section 1250 and 28% Rate Gain worksheets: lines 18b/18c are entered
Exact Decimal money; tax amounts round half up to cents.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.form1041_chain import rate_tax, schedule_d_tax_worksheet
from taxora.money import money

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
LOSS_LIMIT = Decimal("3000.00")
ZERO_RATE_TOP = Decimal("3250.00")
FIFTEEN_RATE_TOP = Decimal("15900.00")

SHORT_ROWS = ("1a", "1b", "2", "3")
LONG_ROWS = ("8a", "8b", "9", "10")
SHORT_AMOUNTS = ("4", "5")
LONG_AMOUNTS = ("11", "12", "13", "14")
NON_NEGATIVE_LONG = ("13", "14")


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing Schedule D (Form 1041) entry: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    amount = money(value)
    if not signed and amount < 0:
        raise ValueError(f"Schedule D (Form 1041) {label} can't be negative.")
    return amount


def _row(line, row):
    """Column (h) = (d) - (e) + (g) for a transaction-total row; None means blank."""
    if row is None:
        return None
    extra = set(row) - {"d", "e", "g"}
    if extra:
        raise ValueError(f"Schedule D line {line} takes columns d, e and g only.")
    if line in ("1a", "8a") and money(str(row.get("g", "0"))) != 0:
        raise ValueError(f"Schedule D line {line} has no column (g) adjustments; use line "
                         f"{'1b' if line == '1a' else '8b'} with Form 8949.")
    d = _amt(f"line {line} column (d)", row.get("d"))
    e = _amt(f"line {line} column (e)", row.get("e"))
    g = _amt(f"line {line} column (g)", row.get("g", "0"), signed=True)
    return {"d": d, "e": e, "g": g, "h": d - e + g}


def _beneficiaries(label, share, total):
    share = _amt(f"{label} column (1)", share, signed=True)
    if share < 0:
        raise ValueError(f"Schedule D {label} column (1) can't be a loss: a net loss is "
                         "allocated to the estate or trust.")
    if total <= 0 and share != 0:
        raise ValueError(f"Schedule D {label} is a net loss, so column (1) must be zero.")
    if total > 0 and share > total:
        raise ValueError(f"Schedule D {label} column (1) can't be more than the total.")
    return share


def schedule_d(*, short_rows=None, long_rows=None, short_amounts=None, long_amounts=None,
               short_carryover="0.00", long_carryover="0.00",
               beneficiaries_17="0.00", beneficiaries_18a="0.00",
               unrecaptured_1250=None, rate_28_gain=None):
    """Parts I-IV.

    short_rows / long_rows: {"1a": {"d","e","g"}, ...}; a missing row is blank.
    short_amounts: lines 4 and 5 (signed). long_amounts: lines 11 and 12 (signed), 13 and 14.
    short_carryover / long_carryover: lines 6 and 15 as positive amounts (subtracted).
    beneficiaries_17 / beneficiaries_18a: column (1) shares of lines 17 and 18a.
    unrecaptured_1250 / rate_28_gain: {"1": col (1), "2": col (2)} for lines 18b and 18c.
    """
    short_rows, long_rows = dict(short_rows or {}), dict(long_rows or {})
    short_amounts, long_amounts = dict(short_amounts or {}), dict(long_amounts or {})
    for given, allowed, what in ((short_rows, SHORT_ROWS, "Part I rows"),
                                 (long_rows, LONG_ROWS, "Part II rows"),
                                 (short_amounts, SHORT_AMOUNTS, "Part I lines"),
                                 (long_amounts, LONG_AMOUNTS, "Part II lines")):
        extra = set(given) - set(allowed)
        if extra:
            raise ValueError(f"Unknown Schedule D {what}: {sorted(extra)}.")
    out = {}
    for line in SHORT_ROWS + LONG_ROWS:
        out[line] = _row(line, (short_rows if line in SHORT_ROWS else long_rows).get(line))
    for line in SHORT_AMOUNTS:
        out[line] = _amt(f"line {line}", short_amounts.get(line, "0"), signed=True)
    for line in LONG_AMOUNTS:
        out[line] = _amt(f"line {line}", long_amounts.get(line, "0"),
                         signed=line not in NON_NEGATIVE_LONG)
    out["6"] = _amt("line 6 (short-term carryover)", short_carryover)
    out["15"] = _amt("line 15 (long-term carryover)", long_carryover)

    def h(line):
        return out[line]["h"] if out[line] else ZERO

    out["7"] = sum((h(k) for k in SHORT_ROWS), ZERO) + out["4"] + out["5"] - out["6"]
    out["16"] = (sum((h(k) for k in LONG_ROWS), ZERO)
                 + sum((out[k] for k in LONG_AMOUNTS), ZERO) - out["15"])

    b17 = _beneficiaries("line 17", beneficiaries_17, out["7"])
    b18a = _beneficiaries("line 18a", beneficiaries_18a, out["16"])
    part3 = {"17": {"1": b17, "2": out["7"] - b17, "3": out["7"]},
             "18a": {"1": b18a, "2": out["16"] - b18a, "3": out["16"]}}
    for line, given in (("18b", unrecaptured_1250), ("18c", rate_28_gain)):
        given = dict(given or {})
        if set(given) - {"1", "2"}:
            raise ValueError(f"Schedule D line {line} takes columns 1 and 2 only.")
        c1 = _amt(f"line {line} column (1)", given.get("1", "0"))
        c2 = _amt(f"line {line} column (2)", given.get("2", "0"))
        part3[line] = {"1": c1, "2": c2, "3": c1 + c2}
    part3["19"] = {c: part3["17"][c] + part3["18a"][c] for c in ("1", "2", "3")}
    out["part3"] = part3
    total = part3["19"]["3"]
    out["20"] = min(-total, LOSS_LIMIT) if total < 0 else ZERO
    out["page1_line4"] = total if total >= 0 else -out["20"]
    return out


def capital_loss_carryover(*, schedule_d_result, line23_before_floor, exemption):
    """Capital Loss Carryover Worksheet lines 1-14 (i1041sd 2025)."""
    sd = schedule_d_result
    if sd["20"] == 0:
        return {"9": ZERO, "14": ZERO}
    l1 = _amt("worksheet line 1 (Form 1041 line 23)", line23_before_floor, signed=True)
    l2 = sd["20"]
    l3 = _amt("worksheet line 3 (Form 1041 line 21)", exemption)
    l4 = max(l1 + l2 + l3, ZERO)
    l5 = min(l2, l4)
    w = {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5}
    if sd["7"] < 0:
        w["6"] = -sd["7"]
        w["7"] = max(sd["16"], ZERO)
        w["8"] = l5 + w["7"]
        w["9"] = max(w["6"] - w["8"], ZERO)
    else:
        w["6"] = ZERO
        w["9"] = ZERO
    if sd["16"] < 0:
        w["10"] = -sd["16"]
        w["11"] = max(sd["7"], ZERO)
        w["12"] = max(l5 - w["6"], ZERO)
        w["13"] = w["11"] + w["12"]
        w["14"] = max(w["10"] - w["13"], ZERO)
    else:
        w["14"] = ZERO
    return w


def part_v(*, taxable_income, sd_18a_col2, sd_19_col2, qualified_dividends,
           form4952_4g="0.00"):
    """Part V lines 21-45; returns every line, line 45 rounded to cents."""
    l21 = _amt("line 21 (Form 1041 line 23)", taxable_income)
    l22 = max(min(_amt("line 18a column (2)", sd_18a_col2, signed=True),
                  _amt("line 19 column (2)", sd_19_col2, signed=True)), ZERO)
    l23 = _amt("line 23 (Form 1041 line 2b(2))", qualified_dividends)
    l24 = l22 + l23
    l25 = _amt("line 25 (Form 4952 line 4g)", form4952_4g)
    l26 = max(l24 - l25, ZERO)
    l27 = max(l21 - l26, ZERO)
    l28 = min(l21, ZERO_RATE_TOP)
    l29 = min(l27, l28)
    l30 = max(l28 - l29, ZERO)
    l31 = min(l21, l26)
    l32 = l26 - l30
    l33 = min(l21, FIFTEEN_RATE_TOP)
    l34 = l27 + l30
    l35 = max(l33 - l34, ZERO)
    l36 = min(l32, l35)
    l37 = l36 * Decimal("0.15")
    l38 = l31
    l39 = l30 + l36
    l40 = max(l38 - l39, ZERO)
    l41 = l40 * Decimal("0.20")
    l42 = rate_tax(l27)
    l43 = l37 + l41 + l42
    l44 = rate_tax(l21)
    l45 = min(l43, l44).quantize(CENT, rounding=ROUND_HALF_UP)
    names = locals()
    return {str(n): names[f"l{n}"] for n in range(21, 46)}


def tax_line_1a(*, taxable_income, schedule_d_result, qualified_dividends_estate,
                qualified_dividends_beneficiaries="0.00", form4952_4e="0.00",
                form4952_4g="0.00", section_691c_qualified_dividends="0.00",
                section_691c_capital_gain="0.00"):
    """Schedule G line 1a for a trust that files Schedule D: Part V, the Schedule D Tax
    Worksheet, or the Tax Rate Schedule, by the i1041/i1041sd 2025 conditions.

    section_691c_qualified_dividends / section_691c_capital_gain: the part of the page 1 line 19
    section 691(c) deduction attributable to the estate's or trust's qualified dividends or
    capital gains received as income in respect of a decedent (i1041sd 2025, Part V Line 26).
    They reduce line 2b(2) and Schedule D line 22 (line 7 of the Schedule D Tax Worksheet).
    The split of the deduction is entered; it isn't figured here."""
    ti = _amt("Form 1041 line 23", taxable_income)
    qd_full = _amt("Form 1041 line 2b(2)", qualified_dividends_estate)
    red_qd = _amt("section 691(c) part for qualified dividends", section_691c_qualified_dividends)
    red_cg = _amt("section 691(c) part for capital gain", section_691c_capital_gain)
    if red_qd > qd_full:
        raise ValueError("The section 691(c) part for qualified dividends is more than line "
                         "2b(2).")
    qd = qd_full - red_qd
    qd_ben = _amt("Form 1041 line 2b(1)", qualified_dividends_beneficiaries)
    e4 = _amt("Form 4952 line 4e", form4952_4e)
    g4 = _amt("Form 4952 line 4g", form4952_4g)
    p3 = schedule_d_result["part3"]
    s18a, s19 = p3["18a"]["2"], p3["19"]["2"]
    net_gain = s18a > 0 and s19 > 0
    if red_cg > max(min(s18a, s19), ZERO):
        raise ValueError("The section 691(c) part for capital gain is more than Schedule D "
                         "line 22 (the smaller of lines 18a and 19 in column (2)).")
    # Lowering both by the same amount lowers line 22 (worksheet line 7) by exactly that much.
    s18a, s19 = s18a - red_cg, s19 - red_cg
    if ti <= 0 or not (net_gain or qd > 0):
        return {"method": "tax rate schedule",
                "1a": rate_tax(ti).quantize(CENT, rounding=ROUND_HALF_UP)}
    worksheet = (p3["18b"]["2"] > 0 or p3["18c"]["2"] > 0 or (qd_ben > 0 and g4 > 0)
                 or (e4 > 0 and g4 > 0))
    if worksheet:
        if not net_gain:
            raise ValueError("Schedule D Tax Worksheet conditions are met but line 18a or 19 "
                             "in column (2) is zero or less; the worksheet's exception sends "
                             "this case to the line 1a instructions; refused.")
        tax = schedule_d_tax_worksheet(
            taxable_income=ti, qualified_dividends=qd, sd_18a_col2=s18a,
            sd_18b_col2=p3["18b"]["2"], sd_18c_col2=p3["18c"]["2"], sd_19_col2=s19,
            form4952_4e=e4, form4952_4g=g4)
        return {"method": "Schedule D Tax Worksheet",
                "1a": tax.quantize(CENT, rounding=ROUND_HALF_UP)}
    lines = part_v(taxable_income=ti, sd_18a_col2=s18a, sd_19_col2=s19,
                   qualified_dividends=qd, form4952_4g=g4)
    return {"method": "Schedule D Part V", "1a": lines["45"], "part_v": lines}
