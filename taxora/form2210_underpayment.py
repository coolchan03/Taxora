"""Form 2210 (2025), Underpayment of Estimated Tax: Part I (lines 1-9), Part III Section A (lines 10-18) and Section B (the
penalty worksheet, lines 1a-14), regular method with withholding treated as paid in equal amounts on the due dates.

Sources (pinned): f2210--2025 and i2210 (Instructions for Form 2210 (2025): Table 2 chart of total days, penalty worksheet, Example 3),
data/irs-v1-sources-sha256.json. The rate is 7% (0.07) in all four rate periods (04/16/25-06/30/25, 07/01/25-09/30/25,
10/01/25-12/31/25, 01/01/26-04/15/26); due dates 04/15/25, 06/15/25, 09/15/25, 01/15/26.
  line 4 = 1 + 2 - 3 (under $1,000: no penalty); line 5 = 90% of 4; line 7 = 4 - 6 (under $1,000: no penalty); line 9 = smaller of
  5 and the entered line 8 (prior-year safe harbor); line 9 not more than line 6: no penalty.
  line 10 = 25% of line 9 each column; line 11 = payments in the column's window (withholding spread equally: line 6 / 4 per column);
  lines 12-18 follow the form column by column (12 = prior 18; 13 = 11 + 12; 14 = prior 16 + 17; 15 = 13 - 14 not below zero; col (a)
  15 = 11; 16 = 14 - 13 when 15 is zero; 17 = 10 - 15 when 10 is at least 15, else 18 = 15 - 10).
  penalty: each payment is applied to the earliest unpaid column whose due date is before the payment date; for each applied piece and
  each rate period, penalty = piece x days / 365 x 0.07 (days run from the later of the due date and the period start to the earlier of
  the payment date and the period end, as in Table 2); each line 4/7/10/13 amount is rounded to the cent (half up).
Box B (partial waiver, i2210 2025 "Waiver of Penalty"): the waiver amount entered is subtracted from the penalty figured without it.
Box C (annualized income installment method, Schedule AI Parts I and II, 1040 filers): `schedule_ai` gives cumulative amounts for
  the four periods (1/1-3/31, 5/31, 8/31, 12/31): line 1 AGI, line 4 itemized deductions (or none), line 7 the standard deduction,
  line 9 the QBI deduction, line 16 other taxes, line 18 credits, and for Part II line 28 net earnings from self-employment and line
  30 social security wages; optional qualified dividends and net capital gain per period (annualized for the line 14 tax by the
  same factors). Lines 2/5 annualize by 4, 2.4, 1.5 and 1; line 14 is the 2025 Tax Table / Tax Computation Worksheet tax (or the
  Qualified Dividends and Capital Gain Tax Worksheet) on line 13; Part II uses the printed limits $44,025, $73,375, $117,400,
  $176,100 and factors 0.496/0.2976/0.186/0.124 and 0.116/0.0696/0.0435/0.029; line 20 22.5%, 45%, 67.5%, 90%; lines 22-27 as
  printed. Line 27 goes to line 10. The Schedule D Tax Worksheet, Form 2555, Schedule J and Form 8615 routes for line 14 are not
  built (enter the period tax instead with `line14_override`).
Box D (withholding on its actual dates): `withholding_payments` lists (date, amount) and must add up to line 6; those amounts are
  then payments on their dates instead of one quarter in each column.
Refused (ValueError): fiscal-year filers; Form 1041; negative amounts; estimated payments dated outside 04/01/2025-04/15/2026; an
unreviewed input.
Box A (full waiver) returns a zero penalty with the flag set; box E is carried as a flag (page 1 only).
Entered, not computed: lines 1-3, 6, 8 (and the payment list).
Form 1040-NR filers without wages (nr_without_wages): column (a) skipped, column (b) one-half of line 9
  with payments through June 15, withholding one-third on each later due date (i2210 2025). Not built: their Schedule AI changes, farmers and fishermen rules, the 2024-return exception worksheet for line 8.
"""
from datetime import date
from decimal import Decimal

from taxora.money import CENT, money

ZERO = Decimal("0.00")
RATE = Decimal("0.07")
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
END = date(2026, 4, 15)
PERIODS = ((date(2025, 4, 15), date(2025, 6, 30)), (date(2025, 6, 30), date(2025, 9, 30)),
           (date(2025, 9, 30), date(2025, 12, 31)), (date(2025, 12, 31), END))


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 2210 {label} cannot be negative.")
    return m


def _c(x):
    return x.quantize(CENT, rounding="ROUND_HALF_UP")


def _days(start, end, lo, hi):
    s, e = max(start, lo), min(end, hi)
    return max(0, (e - s).days)


AI_FACTOR = (Decimal("4"), Decimal("2.4"), Decimal("1.5"), Decimal("1"))
AI_PCT = (Decimal("0.225"), Decimal("0.45"), Decimal("0.675"), Decimal("0.90"))
SS_LIMIT = (Decimal("44025"), Decimal("73375"), Decimal("117400"), Decimal("176100"))
SE_SS = (Decimal("0.496"), Decimal("0.2976"), Decimal("0.186"), Decimal("0.124"))
SE_MED = (Decimal("0.116"), Decimal("0.0696"), Decimal("0.0435"), Decimal("0.029"))
AI_KEYS = ("agi", "itemized", "standard_deduction", "qbi", "other_taxes", "credits", "se_net_earnings",
           "ss_wages", "qualified_dividends", "net_capital_gain", "line14_override")


def schedule_ai(*, filing_status, line9, columns):
    """Schedule AI (2025) Parts I and II for Form 1040 filers. columns: four dicts of cumulative
    period amounts (keys in AI_KEYS; itemized blank or None when not itemizing). Returns the lines
    and line 27 for Form 2210 line 10."""
    from taxora.individual_regular_tax import ordinary_tax, preferential_tax
    if not isinstance(columns, (list, tuple)) or len(columns) != 4:
        raise ValueError("Schedule AI needs four period columns.")
    l9 = _a("line 9", line9)
    out, prev27, prev26 = [], ZERO, ZERO
    total27 = ZERO
    for i, col in enumerate(columns):
        if not isinstance(col, dict) or set(col) - set(AI_KEYS):
            raise ValueError(f"Schedule AI column {i + 1} has unknown entries: {sorted(set(col) - set(AI_KEYS))}.")
        f = AI_FACTOR[i]
        c = {"1": money(str(col.get("agi", "0")))}
        c["2"] = f
        c["3"] = _c(c["1"] * f)
        item = col.get("itemized")
        c["4"] = _a("line 4", item) if item not in (None, "") else ZERO
        c["6"] = _c(c["4"] * f)
        c["7"] = _a("line 7", col.get("standard_deduction", "0")) if item in (None, "") else ZERO
        c["8"] = max(c["6"], c["7"])
        c["9"] = _a("line 9 (QBI)", col.get("qbi", "0"))
        c["10"] = c["8"] + c["9"]
        c["11"] = c["3"] - c["10"]
        c["12"] = ZERO
        c["13"] = max(c["11"] - c["12"], ZERO)
        if col.get("line14_override") not in (None, ""):
            c["14"] = _a("line 14", col["line14_override"])
        else:
            qd = _c(_a("qualified dividends", col.get("qualified_dividends", "0")) * f)
            cg = _c(_a("net capital gain", col.get("net_capital_gain", "0")) * f)
            cents13 = int(c["13"] * 100)
            due = (preferential_tax(cents13, int(qd * 100), int(cg * 100), filing_status)[0] if (qd or cg)
                   else ordinary_tax(cents13, filing_status)[0])
            c["14"] = (Decimal(due) / 100).quantize(CENT)
        # Part II, annualized self-employment tax.
        c["28"] = _a("line 28", col.get("se_net_earnings", "0"))
        if c["28"]:
            c["29"] = SS_LIMIT[i]
            c["30"] = _a("line 30", col.get("ss_wages", "0"))
            c["31"] = max(c["29"] - c["30"], ZERO)
            c["33"] = _c(SE_SS[i] * min(c["28"], c["31"]))
            c["35"] = _c(c["28"] * SE_MED[i])
            c["36"] = c["33"] + c["35"]
        else:
            c["36"] = ZERO
        c["15"] = c["36"]
        c["16"] = _a("line 16", col.get("other_taxes", "0"))
        c["17"] = c["14"] + c["15"] + c["16"]
        c["18"] = _a("line 18", col.get("credits", "0"))
        c["19"] = max(c["17"] - c["18"], ZERO)
        c["20"] = AI_PCT[i]
        c["21"] = _c(c["19"] * AI_PCT[i])
        c["22"] = total27
        c["23"] = max(c["21"] - c["22"], ZERO)
        c["24"] = _c(l9 * Decimal("0.25"))
        c["25"] = (prev26 - prev27) if i else ZERO
        c["26"] = c["24"] + c["25"]
        c["27"] = min(c["23"], c["26"])
        prev26, prev27 = c["26"], c["27"]
        total27 += c["27"]
        out.append(c)
    return {"columns": out, "line27": [c["27"] for c in out]}


def underpayment(*, tax_after_credits, other_taxes, other_payments, withholding, prior_year_amount_line8, payments,
                 box_a=False, box_b=False, box_c=False, box_d=False, box_e=False, fiscal_year=False, form_1041=False,
                 reviewed, waiver_amount=None, schedule_ai_columns=None, filing_status=None, withholding_payments=None,
                 nr_without_wages=False):
    """payments: list of (date, amount) estimated payments (withholding excluded)."""
    if reviewed is not True:
        raise ValueError("Form 2210 requires an explicitly reviewed input set.")
    if box_b and waiver_amount in (None, ""):
        raise ValueError("Form 2210 box B needs the waiver amount you're requesting.")
    if box_c and (schedule_ai_columns is None or filing_status is None):
        raise ValueError("Form 2210 box C needs the Schedule AI columns and the filing status.")
    if box_d and withholding_payments is None:
        raise ValueError("Form 2210 box D needs the withholding dates and amounts.")
    if nr_without_wages and box_c:
        raise ValueError("Form 2210 Schedule AI for a Form 1040-NR filer without wages (the effectively connected "
                         "and treaty-rate changes) is not built.")
    if fiscal_year or form_1041:
        raise ValueError("Form 2210 fiscal-year and Form 1041 filers are not built.")
    l4 = _a("line 1", tax_after_credits) + _a("line 2", other_taxes) - _a("line 3", other_payments)
    r = {"line4": l4, "box_a": box_a, "box_e": box_e}
    thousand = Decimal(1000)
    l6 = _a("line 6", withholding)
    if l4 < thousand or l4 - l6 < thousand:
        r.update(line7=l4 - l6, penalty=ZERO, reason="line 4 or line 7 is under $1,000")
        return r
    l5 = _c(l4 * Decimal("0.90"))
    l9 = min(l5, _a("line 8", prior_year_amount_line8))
    r.update(line5=l5, line6=l6, line7=l4 - l6, line9=l9)
    if l9 <= l6:
        r.update(penalty=ZERO, reason="line 9 is not more than line 6")
        return r
    if box_a:
        r.update(penalty=ZERO, reason="box A: full waiver requested")
        return r
    pays = []
    for d, amt in payments:
        if not isinstance(d, date) or d < date(2025, 4, 1) or d > END:
            raise ValueError("Form 2210 payments must be dated between 04/01/2025 and 04/15/2026.")
        pays.append((d, _a("payment", amt)))
    w = _c(l6 / 3) if nr_without_wages else _c(l6 / 4)
    if box_d:
        wp = []
        for d, amt in withholding_payments:
            if not isinstance(d, date) or d < date(2025, 1, 1) or d > date(2025, 12, 31):
                raise ValueError("Form 2210 box D withholding must be dated in 2025.")
            wp.append((d, _a("withholding", amt)))
        if sum((a for _, a in wp), ZERO) != l6:
            raise ValueError("Form 2210 box D withholding by date must add up to line 6.")
        pays += wp
        w = ZERO
    pays.sort(key=lambda p: p[0])
    ai = None
    if box_c:
        ai = schedule_ai(filing_status=filing_status, line9=l9, columns=schedule_ai_columns)
        r["schedule_ai"] = ai
    inst_cols = ai["line27"] if ai else [_c(l9 * Decimal("0.25"))] * 4
    if nr_without_wages:
        # i2210 2025, Form 1040-NR filers without wages subject to withholding: skip column (a); column
        # (b) is one-half of line 9 and takes all payments through June 15; withholding counts one-third
        # on each remaining due date.
        quarter = _c(l9 * Decimal("0.25"))
        inst_cols = [ZERO, l9 - 2 * quarter, quarter, quarter]
    cols = []
    prev18 = prev16_17 = ZERO
    lo = date(2025, 4, 1)
    for i, due in enumerate(DUE):
        inst = inst_cols[i]
        if nr_without_wages and i == 0:
            cols.append({"line10": ZERO, "line11": ZERO, "line15": ZERO, "line16": ZERO, "line17": ZERO,
                         "line18": ZERO, "skipped": True})
            continue
        if nr_without_wages and i == 1:
            l11 = sum((a for d, a in pays if d <= due), ZERO)
        else:
            l11 = sum((a for d, a in pays if lo < d <= due), ZERO) if i else sum((a for d, a in pays if d <= due), ZERO)
        l11 += w
        l13 = l11 + prev18
        l15 = l11 if i == 0 else max(ZERO, l13 - prev16_17)
        l16 = (prev16_17 - l13) if (i and l15 == 0) else ZERO
        l17 = inst - l15 if inst >= l15 else ZERO
        l18 = l15 - inst if l15 > inst else ZERO
        cols.append({"line10": inst, "line11": l11, "line15": l15, "line16": max(ZERO, l16), "line17": l17, "line18": l18})
        prev18, prev16_17, lo = l18, max(ZERO, l16) + l17, due
    # penalty worksheet: apply each payment to the earliest column (due before payment date) with unpaid underpayment
    owed = [c["line17"] for c in cols]
    pieces = []  # (column, amount, paid_date)
    for d, amt in pays:
        left = amt
        for j, due in enumerate(DUE):
            if left <= 0:
                break
            if due < d and owed[j] > 0:
                take = min(left, owed[j])
                owed[j] -= take
                left -= take
                pieces.append((j, take, d))
    for j in range(4):
        if owed[j] > 0:
            pieces.append((j, owed[j], END))
    penalty = ZERO
    for j, amt, paid in pieces:
        for ps, pe in PERIODS:
            n = _days(DUE[j], paid, ps, pe)
            if n:
                penalty += _c(amt * Decimal(n) / Decimal(365) * RATE)
    if box_b:
        waived = min(_a("waiver amount", waiver_amount), penalty)
        r.update(penalty_before_waiver=penalty, waiver=waived)
        penalty -= waived
    r.update(columns=cols, penalty=penalty, reason="penalty figured")
    return r
