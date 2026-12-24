"""Missouri 2025 Form MO-2210, underpayment of estimated tax by individuals (Parts I-III).

Sources (pinned in data/mo-2025-sources-sha256.json): MO-2210_2025.pdf (the form with its instructions A-J).
  Part I: 1 = 2025 tax after credits (MO-1040 line 36 less the credits on lines 42, 43 and 44); 2 = 90% of 1 (66 2/3%
  for qualified farmers); 3 = withholding; 4 = 1 - 3 (under $500: no penalty); 5 = the 2024 tax (left out with no 2024
  Missouri return, and then 6 = 2); 6 = the smaller of 2 and 5 (no penalty when 3 is not less than 6); 7 = 3; 8 =
  estimated tax paid.
  Part II, short method (withholding and estimates paid equally and no annualizing): 9 = 7 + 8; 10 = 6 - 9; 11 = 10 x
  .05043; 12 = 10 x days paid before 04/15/26 x .0001918; 13 = 11 - 12.
  Part III, columns due April 15, June 15 and September 15, 2025 and January 15, 2026: 15 = 14 / 4 (a qualified farmer:
  all of 14 in the last column; fewer installments when the requirement was first met later); 16 = tax paid during the
  period (withholding a quarter each unless shown otherwise); 17-19d carry overpayments and underpayments (instruction
  G: an overpayment pays all prior underpayments before it counts for the next installment); exceptions 1-4 against
  line 20 (all paid and withheld through the installment date): 25%-100% of the 2024 tax (a 12-month return with a
  liability), the same of the tax on the 2024 income at 2025 rates, 22.5%, 45%, 67.5% of the tax on annualized income,
  and 90% of the tax on actual income (exceptions 3 and 4 not for the fourth installment); 25 = the underpayment;
  26 = the date paid or April 15, 2026; 27a = days in 2025 (at most 260, 199 and 107 to December 31); 27b = days from
  January 1, 2026; 28a = 8% a year; 28b = 7% a year; 29 = all of 28c, to MO-1040 line 55. The balance paid with a return
  filed by January 31, 2026 counts as paid January 15, 2026.
Readings: whole dollars on lines 1-25 and 29; lines 28a and 28b to the cent for each part of an underpayment; every
  payment pays the earliest underpayment still open, on its own date; a payment made after its period's due date
  counts on line 16 of the first column due on or after it.
Refused: the short method with unequal payments; both methods at once.
Entered, not computed: the 2024 tax, estimated payments, withholding actually withheld, later payments and the taxes
  the exceptions compare against.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Missouri Form MO-2210"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST, YEAR_END = date(2026, 4, 15), date(2025, 12, 31)
RATE_2025, RATE_2026, CENT = Decimal("0.08"), Decimal("0.07"), Decimal("0.01")
PRIOR = (Decimal("0.25"), Decimal("0.50"), Decimal("0.75"), Decimal(1))
ANNUAL = (Decimal("0.225"), Decimal("0.45"), Decimal("0.675"))


def _columns(values):
    """Four column amounts: a list, or {"a": .., "d": ..} as the state screen gives them (blank columns left out)."""
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
        if set(keys) - set("abcd"):
            raise ValueError(f"{_P}: give the columns as a, b, c and d.")
        return [keys.get(c, "0") for c in "abcd"]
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


def compute_mo2210(*, line1, line3="0", prior_year_tax=None, farmer=False, farmer_paid_by_march_1=False,
                   balance_paid_by_january_31=False, installments=4, short_method=None, regular_method=None,
                   exception2_tax=None, exception3_tax=None, exception4_tax=None):
    """short_method: {"estimated_payments", "equal_payments", "days_paid_early"}; regular_method: {"estimated_payments": four
    amounts, "withheld": four amounts (optional), "later_payments": [[date, amount], ...]}; exception3_tax and
    exception4_tax: three amounts."""
    require_state_package("MO")
    if short_method is not None and regular_method is not None:
        raise ValueError(f"{_P}: use the short method or the regular method, not both.")
    l = {"1": _n("line 1", line1), "3": _n("line 3", line3)}
    l["29"] = l["penalty"] = ZERO
    if farmer and farmer_paid_by_march_1:
        l["exception"] = "Exempt, farmer"
        return l
    l["2"] = whole(l["1"] * (Decimal(2) / 3 if farmer else Decimal("0.90")))
    l["4"] = l["1"] - l["3"]
    if l["4"] < 500:
        l["exception"] = "line 4 is less than $500"
        return l
    if prior_year_tax not in (None, ""):
        l["5"] = _n("line 5", prior_year_tax)
        l["6"] = min(l["2"], l["5"])
    else:
        l["6"] = l["2"]
    if l["3"] >= l["6"]:
        return l
    l["7"] = l["3"]
    if short_method is not None:
        s = {**short_method}
        if set(s) - {"estimated_payments", "equal_payments", "days_paid_early"}:
            raise ValueError(f"{_P} short method takes estimated_payments, equal_payments and days_paid_early.")
        l["8"] = _n("line 8", s.get("estimated_payments"))
        if l["8"] and not s.get("equal_payments"):
            raise ValueError(f"{_P}: the short method needs equal payments throughout the year.")
        l["9"] = l["7"] + l["8"]
        l["10"] = l["6"] - l["9"]
        if l["10"] <= 0:
            return l
        l["11"] = whole(l["10"] * Decimal("0.05043"))
        l["12"] = whole(l["10"] * int(_n("line 12 days", s.get("days_paid_early"))) * Decimal("0.0001918"))
        l["13"] = l["29"] = l["penalty"] = max(l["11"] - l["12"], ZERO)
        return l
    r = {**(regular_method or {})}
    if set(r) - {"estimated_payments", "withheld", "later_payments"}:
        raise ValueError(f"{_P} regular method takes estimated_payments, withheld and later_payments.")

    def four(label, values):
        values = _columns(values)
        if len(values) != 4:
            raise ValueError(f"{_P} {label}: give four amounts, one per column.")
        return [_n(label, v) for v in values]
    n = int(installments)
    if n not in (1, 2, 3, 4):
        raise ValueError(f"{_P}: the installments required are 1, 2, 3 or 4.")
    l["14"] = l["6"]
    if farmer:
        n = 1
    share = whole(l["14"] / n)
    fifteen = [ZERO] * (4 - n) + [share] * (n - 1) + [l["14"] - share * (n - 1)]
    estimates = four("line 16 estimated payments", r.get("estimated_payments") or (0, 0, 0, 0))
    if r.get("withheld") is not None:
        held = four("line 16 withholding", r["withheld"])
        if sum(held, ZERO) != l["3"]:
            raise ValueError(f"{_P}: the withholding by period should add up to line 3.")
    else:
        q = whole(l["3"] / 4)
        held = [q, q, q, l["3"] - 3 * q]
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in r.get("later_payments") or ())), key=lambda p: p[0])
    for when, _amount in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    l["8"] = sum(estimates, ZERO) + sum((a for _w, a in later), ZERO)
    cols = "abcd"
    paid_in = [ZERO] * 4
    for when, amount in later:
        for i in range(4):
            if when <= DUE[i]:
                paid_in[i] += amount
                break
    prev19c = prev19d = ZERO
    for i, c in enumerate(cols):
        l["15" + c], l["16" + c], l["17" + c] = fifteen[i], estimates[i] + held[i] + paid_in[i], prev19c
        l["18" + c] = l["16" + c] + l["17" + c]
        l["19" + c] = max(l["15" + c] - l["18" + c], ZERO)
        l["19a" + c] = max(l["18" + c] - l["15" + c], ZERO)
        l["19b" + c] = prev19d
        if l["19" + c]:
            l["19c" + c], l["19d" + c] = ZERO, l["19b" + c] + l["19" + c]
        else:
            l["19c" + c] = max(l["19a" + c] - l["19b" + c], ZERO)
            l["19d" + c] = max(l["19b" + c] - l["19a" + c], ZERO)
        prev19c, prev19d = l["19c" + c], l["19d" + c]
        l["20" + c] = sum(held[:i + 1], ZERO) + sum(estimates[:i + 1], ZERO) + sum((a for w, a in later if w <= DUE[i]), ZERO)
    tests = {}
    if l.get("5"):
        tests[21] = [whole(l["5"] * p) for p in PRIOR]
    if exception2_tax not in (None, ""):
        tests[22] = [whole(_n("exception 2 tax", exception2_tax) * p) for p in PRIOR]
    if exception3_tax is not None:
        tests[23] = [whole(t * p) for t, p in zip(four("exception 3 tax", list(_columns(exception3_tax)) + ["0"] * (4 - len(_columns(exception3_tax))))[:3], ANNUAL)]
    if exception4_tax is not None:
        tests[24] = [whole(t * Decimal("0.90")) for t in four("exception 4 tax", list(_columns(exception4_tax)) + ["0"] * (4 - len(_columns(exception4_tax))))[:3]]
    for line, values in tests.items():
        for i, v in enumerate(values):
            l[f"{line}{cols[i]}"] = v
    events = [(DUE[i], 0, i, estimates[i] + held[i]) for i in range(4)] + [(w, 1, None, a) for w, a in later]
    open_under, pieces, credit = [], {c: [] for c in cols}, ZERO
    for when, _order, i, amount in sorted(events, key=lambda e: (e[0], e[1])):
        for row in open_under:
            take = min(row[1], amount)
            if take:
                pieces[cols[row[0]]].append((when, take))
                row[1] -= take
                amount -= take
        credit += amount
        if i is not None:
            covered = min(credit, fifteen[i])
            credit -= covered
            if fifteen[i] - covered:
                open_under.append([i, fifteen[i] - covered])
    end = DUE[3] if balance_paid_by_january_31 else LAST
    for row in open_under:
        if row[1]:
            pieces[cols[row[0]]].append((end, row[1]))
    total = ZERO
    for i, c in enumerate(cols):
        met = next((line for line, values in tests.items() if i < len(values) and l["20" + c] >= values[i]), None)
        if met:
            l["25" + c] = f"Exception {met - 20}"
            continue
        a28 = b28 = ZERO
        for k, (when, amount) in enumerate(pieces[c], 1):
            paid = min(when, LAST)
            d27a = max((min(paid, YEAR_END) - DUE[i]).days, 0) if DUE[i] < YEAR_END else 0
            d27b = max((paid - max(DUE[i], YEAR_END)).days, 0)
            l[f"25{c}_{k}"], l[f"26{c}_{k}"], l[f"27a{c}_{k}"], l[f"27b{c}_{k}"] = amount, paid, d27a, d27b
            a28 += (amount * d27a / 365 * RATE_2025).quantize(CENT, rounding=ROUND_HALF_UP)
            b28 += (amount * d27b / 365 * RATE_2026).quantize(CENT, rounding=ROUND_HALF_UP)
        l["25" + c], l["28a" + c], l["28b" + c] = sum((a for _w, a in pieces[c]), ZERO), a28, b28
        l["28c" + c] = a28 + b28
        total += l["28c" + c]
    l["29"] = l["penalty"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return l
