"""Virginia 2025 Form 760C, underpayment of Virginia estimated tax by individuals, estates and trusts (Parts I-III).

Sources (pinned in data/va-2025-sources-sha256.json): 760c-2025.pdf (the form, Rev. 04/26) and
2025-760c-instructions.pdf (Rev. 12/25).
  Part I: 1 = 2025 tax after the spouse tax adjustment and tax credits ($150 or less: no Form 760C); 2 = 90% of 1;
  3 = the 2024 tax after the same; 4 = the lesser of 2 and 3; 5 = installments required (4 with income received by
  April 15, 3 by June 1, 2 by September 1, else 1); columns due May 1, June 15 and September 15, 2025 and January 15,
  2026: 7 = 4 / 5 in each of the last line-5 columns; 8 = a quarter of the withholding each (or the exact amounts);
  9 = the 2024 overpayment credit (column A); 10 = timely payments for the period; 11 = 7 - 8 - 9 - 10 (an
  overpayment pays earlier underpayments first, as a payment made on its installment date); 12 = late payments and
  overpayments, earliest first, no more than each column needs; 13 = the timely payments as of each due date;
  14 = 7 - 13 (all underpayments $150 or less: no addition to tax).
  Part II, by column: 15 = all paid and withheld from January 1 through the installment date; exception 1: 15 is at
  least 25%, 50%, 75% and 100% of the 2024 tax (a 12-month 2024 return with a liability); exception 2: the same
  percentages of the 2024 income taxed at 2025 rates and exemptions (worksheet: 2024 VAGI - deductions - exemptions,
  tax on it, less the 2024 spouse tax adjustment and credits); exception 3 (columns A-C): 22.5%, 45% and 67.5% of the
  tax on annualized income (actual amounts through April 30, May 31 and August 31 x 3, 2.4 and 1.5; the full standard
  deduction is not annualized; exemptions in full); exception 4 (columns A-C): 90% of the tax on the actual income for
  those periods.
  Part III: 20 = 14; 21 = the date of each payment applied on line 12, or the date paid in full or May 1, 2026; 22 = days
  after the due date through 21 (at most 365, 320, 228 and 106); 23 = 22 x .00025; 24 = 20 x 23 (0 for a column that
  meets an exception); 25 = all of 24, to the return's addition to tax.
Readings: whole dollars on Parts I and II and on line 25 (the returns round to whole dollars); line 24 to the cent for
  each payment applied; a payment counts on line 10 for its own period unless it was made for an earlier installment
  after that installment's due date (then, like a payment after January 15, 2026 and each column's overpayment, it
  goes in the late payment table and is applied on line 12); a payment made on a due date is timely; an amount still
  unpaid after the table is used is charged to May 1, 2026; the Virginia tax in the exception worksheets is the Form
  760 tax rate schedule.
Refused: line 5 outside 1-4; Form 760F (farmers, fishermen and merchant seamen who did not pay by March 1, 2026) is
  not built; fiscal years.
Entered, not computed: the 2024 tax, the dated estimated payments, withholding actually withheld, and the exception
  worksheets' income, deductions and exemptions.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Virginia Form 760C"
DUE = (date(2025, 5, 1), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST = date(2026, 5, 1)
DAILY, CENT = Decimal("0.00025"), Decimal("0.01")
COLS = "ABCD"
PRIOR_PERCENT = (Decimal("0.25"), Decimal("0.50"), Decimal("0.75"), Decimal(1))
ANNUAL_FACTORS = (Decimal(3), Decimal("2.4"), Decimal("1.5"))
ANNUAL_PERCENT = (Decimal("0.225"), Decimal("0.45"), Decimal("0.675"))


def _n(label, v):
    return nonneg(_P, label, "0" if v in (None, "") else str(v))


def _columns(label, values, n=4):
    if isinstance(values, dict):
        keys = {str(k).upper(): v for k, v in values.items()}
        if set(keys) - set(COLS[:n]):
            raise ValueError(f"{_P} {label}: give the columns as {', '.join(COLS[:n])}.")
        values = [keys.get(c, "0") for c in COLS[:n]]
    values = list(values)
    if len(values) != n:
        raise ValueError(f"{_P} {label}: give {n} amounts, one per column.")
    return [_n(label, v) for v in values]


def _day(label, v):
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        raise ValueError(f"{_P} {label}: give a date as YYYY-MM-DD.") from None


def _tax(taxable):
    from taxora.state_va_form760 import tax_rate_schedule
    return tax_rate_schedule(max(taxable, ZERO))


def exception2_tax(*, vagi, deductions="0", exemptions="0", sta_and_credits="0"):
    """Exception 2 worksheet: tax on the 2024 income at 2025 rates and exemptions."""
    require_state_package("VA")
    four = _n("exception 2 VAGI", vagi) - _n("exception 2 deductions", deductions) - _n("exception 2 exemptions", exemptions)
    return max(_tax(four) - _n("exception 2 credits", sta_and_credits), ZERO)


def _period_tax(label, given, factors):
    """Lines 18a-18f or 19a-19f for columns A-C."""
    g = {**given}
    if set(g) - {"vagi", "itemized_deductions", "standard_deduction", "other_deductions", "exemptions"}:
        raise ValueError(f"{_P} {label} takes vagi, itemized_deductions or standard_deduction, other_deductions and exemptions.")
    if g.get("itemized_deductions") is not None and g.get("standard_deduction") not in (None, "", "0", 0):
        raise ValueError(f"{_P} {label}: itemized deductions or the standard deduction, not both.")
    a = _columns(f"{label} a", g.get("vagi") or (0, 0, 0), 3)
    item = _columns(f"{label} b", g["itemized_deductions"], 3) if g.get("itemized_deductions") is not None else None
    standard = _n(f"{label} standard deduction", g.get("standard_deduction"))
    c = _columns(f"{label} c", g.get("other_deductions") or (0, 0, 0), 3)
    d = _n(f"{label} d", g.get("exemptions"))
    out = []
    for i in range(3):
        f = factors[i] if factors else Decimal(1)
        va = whole(a[i] * f)
        vb = whole(item[i] * f) if item is not None else standard
        vc = whole(c[i] * f)
        out.append({"a": va, "b": vb, "c": vc, "d": d, "e": va - vb - vc - d, "f": _tax(va - vb - vc - d)})
    return out


def compute_760c(*, line1, prior_year_tax=None, installments=4, withholding="0", withheld=None,
                 prior_overpayment_credit="0", payments=(), exception2=None, exception3=None, exception4=None):
    """payments: [[date, amount], ...] or [[date, amount, installment A-D], ...] of estimated and other payments; exception2: {"vagi",
    "deductions", "exemptions", "sta_and_credits"}; exception3 and exception4: {"vagi": three amounts,
    "itemized_deductions": three amounts or "standard_deduction": the full deduction, "other_deductions": three
    amounts, "exemptions": the full amount}."""
    require_state_package("VA")
    l = {"1": _n("line 1", line1)}
    l["25"] = l["penalty"] = ZERO
    if l["1"] <= 150:
        l["exception"] = "line 1 is $150 or less"
        return l
    l["2"] = whole(l["1"] * Decimal("0.90"))
    if prior_year_tax not in (None, ""):
        l["3"] = _n("line 3", prior_year_tax)
        l["4"] = min(l["2"], l["3"])
    else:
        l["4"] = l["2"]
    n = int(installments)
    if n not in (1, 2, 3, 4):
        raise ValueError(f"{_P} line 5 is 1, 2, 3 or 4 installments.")
    l["5"] = n
    share = whole(l["4"] / n)
    seven = [ZERO] * (4 - n) + [share] * (n - 1) + [l["4"] - share * (n - 1)]
    total_held = _n("withholding", withholding)
    if withheld is not None:
        held = _columns("line 8", withheld)
        if sum(held, ZERO) != total_held:
            raise ValueError(f"{_P}: the exact withholding by period should add up to the total withholding.")
    else:
        q = whole(total_held / 4)
        held = [q, q, q, total_held - 3 * q]
    credit_9 = _n("line 9", prior_overpayment_credit)
    paid = []
    for p in (list(x) for x in payments or ()):
        when, amount = _day("payment", p[0]), _n("payment", p[1] if len(p) > 1 else "0")
        column = str(p[2]).upper() if len(p) > 2 and str(p[2]) not in ("None", "", "0") else None
        if column is not None and column not in COLS:
            raise ValueError(f"{_P}: a payment's installment is A, B, C or D.")
        paid.append((when, amount, column))
    paid.sort(key=lambda p: p[0])
    # Line 10: timely payments for each period (on or before May 1; May 2-June 15; June 16-September 15; September 16-
    # January 15), or for the installment a payment was made for when made by its due date. A payment made after the due
    # date of the installment it was made for, or after January 15, 2026, goes in the late payment table.
    ten, table = [ZERO] * 4, []
    for when, amount, column in paid:
        if column is not None:
            i = COLS.index(column)
            if when <= DUE[i]:
                ten[i] += amount
            else:
                table.append([when, amount])
            continue
        for i in range(4):
            if when <= DUE[i]:
                ten[i] += amount
                break
        else:
            table.append([when, amount])
    for i, c in enumerate(COLS):
        l["7" + c], l["8" + c], l["10" + c] = seven[i], held[i], ten[i]
        l["9" + c] = credit_9 if i == 0 else ZERO
        l["11" + c] = l["7" + c] - l["8" + c] - l["9" + c] - l["10" + c]
        if l["11" + c] < 0:
            table.append([DUE[i], -l["11" + c]])  # an overpayment counts as paid on its installment date
    table.sort(key=lambda t: t[0])
    l["table"] = [tuple(t) for t in table]
    # Line 12: the table's payments, earliest first, to each column's underpayment in turn, no more than it needs.
    for i, c in enumerate(COLS):
        need = max(l["11" + c], ZERO)
        applied = []
        for entry in table:
            if not need:
                break
            take = min(entry[1], need)
            if take:
                applied.append((entry[0], take))
                entry[1] -= take
                need -= take
        l["12" + c] = applied
        l["13" + c] = l["8" + c] + l["9" + c] + l["10" + c] + sum((a for w, a in applied if w <= DUE[i]), ZERO)
        l["14" + c] = l["7" + c] - l["13" + c]
        late = [(w, a) for w, a in applied if w > DUE[i]]
        if need:
            late.append((LAST, need))
        l["pieces" + c] = late
    if sum((max(l["14" + c], ZERO) for c in COLS), ZERO) <= 150:
        l["exception"] = "the underpayments on line 14 total $150 or less"
        return l
    # Part II.
    for i, c in enumerate(COLS):
        l["15" + c] = sum(held[:i + 1], ZERO) + credit_9 + sum((a for w, a, _c in paid if w <= DUE[i]), ZERO)
    tests = {}
    if l.get("3"):
        tests[1] = [whole(l["3"] * p) for p in PRIOR_PERCENT]
    if exception2 is not None:
        l["17_tax"] = exception2_tax(**exception2)
        tests[2] = [whole(l["17_tax"] * p) for p in PRIOR_PERCENT]
    if exception3 is not None:
        rows = _period_tax("line 18", exception3, ANNUAL_FACTORS)
        for i, c in enumerate(COLS[:3]):
            for k, v in rows[i].items():
                l[f"18{k}{c}"] = v
            l["18g" + c] = whole(rows[i]["f"] * ANNUAL_PERCENT[i])
        tests[3] = [l["18g" + c] for c in COLS[:3]]
    if exception4 is not None:
        rows = _period_tax("line 19", exception4, None)
        for i, c in enumerate(COLS[:3]):
            for k, v in rows[i].items():
                l[f"19{k}{c}"] = v
            l["19g" + c] = whole(rows[i]["f"] * Decimal("0.90"))
        tests[4] = [l["19g" + c] for c in COLS[:3]]
    if 1 in tests:
        l["16"] = tests[1]
    if 2 in tests:
        l["17"] = tests[2]
    # Part III.
    total = ZERO
    for i, c in enumerate(COLS):
        met = next((k for k in (1, 2, 3, 4) if k in tests and i < len(tests[k]) and l["15" + c] >= tests[k][i]), None)
        if met:
            l["20" + c], l["24" + c] = f"Exception {met}", ZERO
            l.pop("pieces" + c, None)
            continue
        l["20" + c] = max(l["14" + c], ZERO)
        column = ZERO
        for k, (when, amount) in enumerate(l.pop("pieces" + c), 1):
            days = (min(when, LAST) - DUE[i]).days
            l[f"21{c}_{k}"], l[f"22{c}_{k}"], l[f"20{c}_{k}"] = min(when, LAST), days, amount
            l[f"23{c}_{k}"] = days * DAILY
            column += (amount * days * DAILY).quantize(CENT, rounding=ROUND_HALF_UP)
        l["24" + c] = column
        total += column
    l["25"] = l["penalty"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return l
