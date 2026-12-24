"""Massachusetts 2025 Form M-2210, underpayment of Massachusetts estimated income tax (Parts 1 and 2).

Sources (pinned in data/ma-2025-sources-sha256.json): ma-m2210.pdf (the form with its instructions).
  Part 1: 1 = 2025 tax (Form 1 line 28; Form 1-NR/PY lines 32a + 32b); 2 = credits (Form 1 lines 29-31 and 48;
  Form 1-NR/PY line 32c, lines 33-35 and 52); 3 = 1 - 2, not below 0; 4 = 80% of 3 (66.67% for a qualified farmer or
  fisherman); 5 = the 2024 tax after credits (0 for a full-year 2024 resident with no liability; left out with no 2024
  return or a short 2024 year, and then 6 = 4); 6 = the smaller of 4 and 5.
  Columns (a)-(d), due April 15, June 15 and September 15, 2025 and January 15, 2026: 8 = 6 / 4 (or Part 3 line 31);
  9 = estimated tax paid and tax withheld for the installment (a quarter of the withholding each, or the amounts
  actually withheld); 10 = the previous column's overpayment; 11 = 9 + 10; 12 = 11 - 8 when more; 13 = 8 - 11 when
  more. An overpayment pays an earlier underpayment still open (shortening its period) before it counts toward the
  next installment.
  Part 2: 14 = the date line 13 was paid or April 15, 2026, if earlier; 15 = days from the installment's due date to
  14; 16-19 = those days after 4/15/25 and before 7/1/25, after 6/30/25 and before 10/1/25, after 9/30/25 and before
  1/1/26, and after 12/31/25 through 4/15/26; 20-23 = 13 x days / 365 x 8%; 24 = all of 20-23.
  Exceptions: no penalty when the 2025 tax due after credits and withholding (line 3 less withholding) is $400 or less.
Readings: whole dollars on Part 1 amounts; lines 20-23 are figured to the cent for each part of an underpayment and
  the line 24 total is rounded to whole dollars (the returns take whole dollars); every payment (each installment's
  estimates and withholding on its due date, a later payment on its own date) pays the earliest underpayment still
  open; the day buckets count each day after the due date up to and including the line 14 date, so lines 16-19 add
  up to line 15.
Refused: a farmer or fisherman without the installments entered (the form does not say how many are required); a
  waiver; Part 3 (its line 31 amounts are entered as annualized_line31); fiscal years.
Entered, not computed: the 2024 tax, estimated tax paid per installment, withholding actually withheld per installment
  and payments made after the due dates.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Massachusetts Form M-2210"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST = date(2026, 4, 15)
BUCKETS = (("16", date(2025, 4, 15), date(2025, 6, 30)), ("17", date(2025, 6, 30), date(2025, 9, 30)),
           ("18", date(2025, 9, 30), date(2025, 12, 31)), ("19", date(2025, 12, 31), LAST))
RATE, CENT = Decimal("0.08"), Decimal("0.01")
COLS = "abcd"


def _columns(values):
    """Four column amounts: a list, or {"a": .., "d": ..} as the state screen gives them (blank columns left out)."""
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
        if set(keys) - set(COLS):
            raise ValueError(f"{_P}: give the columns as a, b, c and d.")
        return [keys.get(c, "0") for c in COLS]
    return list(values)


def _n(label, v):
    return nonneg(_P, label, "0" if v in (None, "") else str(v))


def _day(label, v):
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        raise ValueError(f"{_P} {label}: give a date as YYYY-MM-DD.") from None


def _four(label, values):
    values = _columns(values)
    if len(values) != 4:
        raise ValueError(f"{_P} {label}: give four amounts, one per column.")
    return [_n(label, v) for v in values]


def _days(due, paid):
    """Lines 15-19 for an amount unpaid from `due` to `paid`."""
    out = {"15": (paid - due).days}
    for line, start, end in BUCKETS:
        out[line] = max((min(paid, end) - max(due, start)).days, 0)
    return out


def compute_m2210(*, line1, line2="0", withholding="0", prior_year_tax=None, farmer=False, estimated_payments=None,
                  withheld=None, later_payments=None, annualized_line31=None):
    """estimated_payments: four amounts paid for each installment by its due date; withheld: four amounts actually
    withheld (optional, else a quarter of `withholding` each); later_payments: [[date, amount], ...] paid after the due
    date they belong to; annualized_line31: four Part 3 line 31 amounts (optional)."""
    require_state_package("MA")
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2)}
    l["3"] = max(l["1"] - l["2"], ZERO)
    l["4"] = whole(l["3"] * (Decimal("0.6667") if farmer else Decimal("0.80")))
    if prior_year_tax is not None and str(prior_year_tax) != "":
        l["5"] = _n("line 5", prior_year_tax)
        l["6"] = min(l["4"], l["5"])
    else:
        l["6"] = l["4"]
    held_total = _n("withholding", withholding)
    l["24"] = l["penalty"] = ZERO
    if l["3"] - held_total <= 400:
        l["exception"] = "tax due after credits and withholding is $400 or less"
        return l
    if annualized_line31 is not None:
        eight = _four("line 8 (Part 3 line 31)", annualized_line31)
    elif farmer:
        raise ValueError(f"{_P}: for a farmer or fisherman, enter the required installments as annualized_line31.")
    else:
        quarter = (l["6"] / 4).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        eight = [quarter, quarter, quarter, l["6"] - 3 * quarter]
    estimates = _four("line 9 estimated payments", estimated_payments or (0, 0, 0, 0))
    if withheld is not None:
        held = _four("line 9 withholding", withheld)
        if sum(held, ZERO) != held_total and held_total:
            raise ValueError(f"{_P}: the withholding actually withheld should add up to the total withholding.")
    else:
        q = (held_total / 4).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        held = [q, q, q, held_total - 3 * q]
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in later_payments or ())), key=lambda p: p[0])
    for when, _amount in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    # Part 1, as the form lays it out.
    prev = ZERO
    for i, c in enumerate(COLS):
        l["8" + c], l["9" + c], l["10" + c] = eight[i], estimates[i] + held[i], prev
        l["11" + c] = l["9" + c] + l["10" + c]
        l["12" + c] = max(l["11" + c] - l["8" + c], ZERO)
        l["13" + c] = max(l["8" + c] - l["11" + c], ZERO)
        prev = l["12" + c]
    # Part 2: each payment, on its own date, first pays the earliest underpayment still open.
    events = [(DUE[i], 0, i, estimates[i] + held[i]) for i in range(4)] + [(w, 1, None, a) for w, a in later]
    open_under, pieces, credit = [], {c: [] for c in COLS}, ZERO
    for when, _order, i, amount in sorted(events, key=lambda e: (e[0], e[1])):
        for row in open_under:
            take = min(row[1], amount)
            if take:
                pieces[COLS[row[0]]].append((when, take))
                row[1] -= take
                amount -= take
        credit += amount
        if i is not None:
            covered = min(credit, eight[i])
            credit -= covered
            if eight[i] - covered:
                open_under.append([i, eight[i] - covered])
    for row in open_under:
        if row[1]:
            pieces[COLS[row[0]]].append((LAST, row[1]))
    total = ZERO
    for i, c in enumerate(COLS):
        sums = dict.fromkeys(("20", "21", "22", "23"), ZERO)
        for k, (when, amount) in enumerate(pieces[c], 1):
            days = _days(DUE[i], min(when, LAST))
            l[f"14{c}_{k}"], l[f"13{c}_{k}"] = min(when, LAST), amount
            for line, value in days.items():
                l[f"{line}{c}_{k}"] = value
            for line, bucket in zip(("20", "21", "22", "23"), ("16", "17", "18", "19")):
                sums[line] += amount * days[bucket] / 365 * RATE
        for line, value in sums.items():
            l[line + c] = value.quantize(CENT, rounding=ROUND_HALF_UP)
            total += l[line + c]
    l["24"] = l["penalty"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return l
