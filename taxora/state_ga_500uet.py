"""Georgia 2025 Form 500 UET, underpayment of estimated tax by individuals and fiduciaries.

Sources (pinned in data/ga-2025-sources-sha256.json): ga-500uet.pdf (500 UET, Rev. 07/15/25, for tax years 2025 and
later, with its instructions A-G).
  1 = tax (Form 500 line 16; Form 501 line 8); 2 = credits used (Form 500 lines 22 and 27; Form 501 lines 9c and 11c);
  3 = 1 - 2; 4 = 100% of the 2024 tax (a 12-month return); 5 = 70% of 3; columns due April 15, June 16 (June 15 is a
  Sunday) and September 15, 2025 and January 15, 2026: 6 = 4 / the installments required, and 7 = 5 / the
  installments required, in each of the last required columns (4 with the requirements first met by March 31, 3 by May
  31, 2 by August 31, else 1); 8 = the lesser of 6 and 7; 9 = estimated tax paid for the period and a quarter of the
  tax withheld; 10 = the excess of the earlier columns' line 9 over their line 8 (instruction E); 11 = 9 + 10; 12 =
  8 - 11 (underpayment) or 11 - 8.
  Exceptions, by column against 13 (all paid and withheld from January 1 through the installment date): 1, the tax on
  the 2024 income at 2025 rates and exemptions; 2, 70% of the tax on annualized income (the instruction's example:
  70% x 25% for the first period); 3, 90% of the tax on the actual income for 3, 5 and 8 months (columns A-C only);
  4, an estate of a decedent or a testamentary trust in its first two years (no penalty).
  17 = 12; 18 = the date paid or April 15, 2026, if earlier (the balance counts as paid January 15, 2026 when the return
  is filed and the balance paid by January 31, 2026); 19 = days from the due date to 18; 20 = 9% a year x 17 x 19 /
  365; 21 = all of 20, to Form 500 line 42.
  Farmers and fishermen (instruction G): no penalty when the return is filed and the tax paid by March 1, 2026;
  otherwise only the last quarter: 2 = 66 2/3% of line 3; 3 = withholding and amounts paid by January 15, 2026;
  4 = 2 - 3; 5 = days from January 15 to the date paid or April 15; 6 = 9% x 4 x 5 / 365.
Readings: whole dollars on lines 1-13 and 21 (the return takes whole dollars); line 20 to the cent for each part of an
  underpayment; every payment (each column's on its due date, a later payment on its own date) pays the earliest
  underpayment still open, which line 10's cumulative excess also does; exceptions 1 and 2 are spread over the
  required installments cumulatively (25%, 50% and 75% with four), as the instruction's example does for exception 2.
Refused: line 5 installments outside 1-4; fiscal years (the Department figures those).
Entered, not computed: the 2024 tax, estimated payments, later payments, and the taxes used by exceptions 1-3.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Georgia Form 500 UET"
DUE = (date(2025, 4, 15), date(2025, 6, 16), date(2025, 9, 15), date(2026, 1, 15))
LAST, JAN31 = date(2026, 4, 15), date(2026, 1, 31)
RATE, CENT = Decimal("0.09"), Decimal("0.01")
COLS = "abcd"


def _n(label, v):
    return nonneg(_P, label, "0" if v in (None, "") else str(v))


def _columns(label, values, n=4):
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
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


def _spread(amount, n):
    """`amount` over the last `n` of four columns, the cents left in the last."""
    share = whole(amount / n)
    return [ZERO] * (4 - n) + [share] * (n - 1) + [amount - share * (n - 1)]


def compute_500uet(*, line1, line2="0", prior_year_tax=None, installments=4, withholding="0", estimated_payments=None,
                   later_payments=None, balance_paid_by_january_31=False, farmer=False, farmer_paid_by_march_1=False,
                   estate_exception=False, exception1_tax=None, exception2_tax=None, exception3_tax=None):
    """estimated_payments: four amounts paid by each due date; later_payments: [[date, amount], ...];
    exception1_tax: the tax on the 2024 income at 2025 rates; exception2_tax and exception3_tax: three amounts (the tax on
    annualized income and on actual income through March 31, May 31 and August 31)."""
    require_state_package("GA")
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2)}
    l["3"] = max(l["1"] - l["2"], ZERO)
    l["21"] = l["penalty"] = ZERO
    if estate_exception:
        l["exception"] = "exception 4: estate of a decedent or testamentary trust"
        return l
    held_total = _n("withholding", withholding)
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in later_payments or ())), key=lambda p: p[0])
    for when, _amount in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    estimates = _columns("line 9 estimated payments", estimated_payments or (0, 0, 0, 0))
    if farmer:
        if farmer_paid_by_march_1:
            l["exception"] = "farmer or fisherman who filed and paid by March 1, 2026"
            return l
        f = {"1": l["3"], "2": whole(l["3"] * Decimal(2) / 3)}
        f["3"] = held_total + sum(estimates, ZERO) + sum((a for w, a in later if w <= DUE[3]), ZERO)
        f["4"] = max(f["2"] - f["3"], ZERO)
        paid_by = next((w for w, a in later if w > DUE[3]), LAST) if f["4"] else DUE[3]
        f["5"] = (min(paid_by, LAST) - DUE[3]).days
        f["6"] = (f["4"] * RATE * f["5"] / 365).quantize(CENT, rounding=ROUND_HALF_UP)
        l["farmer"] = f
        l["21"] = l["penalty"] = f["6"].quantize(Decimal(1), rounding=ROUND_HALF_UP)
        return l
    n = int(installments)
    if n not in (1, 2, 3, 4):
        raise ValueError(f"{_P}: the installments required are 1, 2, 3 or 4.")
    l["5"] = whole(l["3"] * Decimal("0.70"))
    seven = _spread(l["5"], n)
    if prior_year_tax not in (None, ""):
        l["4"] = _n("line 4", prior_year_tax)
        six = _spread(l["4"], n)
        eight = [min(a, b) for a, b in zip(six, seven)]
    else:
        six, eight = None, seven
    q = whole(held_total / 4)
    held = [q, q, q, held_total - 3 * q]
    nine = [e + h for e, h in zip(estimates, held)]
    for i, c in enumerate(COLS):
        if six is not None:
            l["6" + c] = six[i]
        l["7" + c], l["8" + c], l["9" + c] = seven[i], eight[i], nine[i]
        l["10" + c] = max(sum(nine[:i], ZERO) - sum(eight[:i], ZERO), ZERO) if i else ZERO
        l["11" + c] = l["9" + c] + l["10" + c]
        l["12" + c] = l["8" + c] - l["11" + c]
        l["13" + c] = sum(nine[:i + 1], ZERO) + sum((a for w, a in later if w <= DUE[i]), ZERO)
    # Exceptions.
    tests = {}
    if exception1_tax not in (None, ""):
        tax = _n("exception 1 tax", exception1_tax)
        tests[1] = [sum(_spread(tax, n)[:i + 1], ZERO) for i in range(4)]
    if exception2_tax is not None:
        taxes = _columns("exception 2 tax", exception2_tax, 3)
        tests[2] = [whole(t * Decimal("0.70") * Decimal(i + 1) / 4) for i, t in enumerate(taxes)]
    if exception3_tax is not None:
        taxes = _columns("exception 3 tax", exception3_tax, 3)
        tests[3] = [whole(t * Decimal("0.90")) for t in taxes]
    for k, line in ((1, "14"), (2, "15"), (3, "16")):
        if k in tests:
            for i, v in enumerate(tests[k]):
                l[line + COLS[i]] = v
    # Lines 17-21: every payment, on its own date, pays the earliest underpayment still open.
    events = [(DUE[i], 0, i, nine[i]) for i in range(4)] + [(w, 1, None, a) for w, a in later]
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
    end = DUE[3] if balance_paid_by_january_31 else LAST
    for row in open_under:
        if row[1]:
            pieces[COLS[row[0]]].append((end, row[1]))
    total = ZERO
    for i, c in enumerate(COLS):
        met = next((k for k in (1, 2, 3) if k in tests and i < len(tests[k]) and l["13" + c] >= tests[k][i]), None)
        if met:
            l["17" + c], l["20" + c] = f"Exception {met}", ZERO
            continue
        column = ZERO
        for k, (when, amount) in enumerate(pieces[c], 1):
            days = max((min(when, LAST) - DUE[i]).days, 0)
            l[f"17{c}_{k}"], l[f"18{c}_{k}"], l[f"19{c}_{k}"] = amount, min(when, LAST), days
            column += (amount * RATE * days / 365).quantize(CENT, rounding=ROUND_HALF_UP)
        l["17" + c], l["20" + c] = max(l["12" + c], ZERO), column
        total += column
    l["21"] = l["penalty"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return l
