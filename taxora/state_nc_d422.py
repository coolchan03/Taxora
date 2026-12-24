"""North Carolina 2025 Form D-422, underpayment of estimated tax by individuals (Parts I-III).

Sources (pinned in data/nc-2025-sources-sha256.json): 2025-d422.pdf (D-422 Web 12-25, with its instructions).
  Part I: 1 = 2025 tax (D-400 line 15); 2 = tax credits (D-400 line 16); 3 = 1 - 2; 4 = 90% of 3 (66 2/3%, .6667, for
  a farmer or commercial fisherman); 5 = North Carolina tax withheld (D-400 lines 20a + 20b); 6 = 3 - 5 (under $1,000:
  no interest); 7 = the 2024 tax (2024 D-400 line 15 - line 16; left out with no 2024 return or a short 2024 year,
  and then 8 = 4); 8 = the smaller of 4 and 7 (no interest when 5 is not less than 8).
  Part II, short method (only with no estimated payments, or the same amount paid on each due date): 11 = 9 + 10;
  12 = 8 - 11; 13 = 12 x .04655; 14 = 12 x days paid before 4/15/26 x .00019; 15 = 13 - 14.
  Part III, columns (a)-(d) due 4/15/25, 6/15/25, 9/15/25 and 1/15/26: 16 = 8 / 4 (or Form D-422A); 17 = estimated
  tax paid and tax withheld for the period (a quarter of the withholding each, unless shown otherwise); 18 = 24
  before; 19 = 17 + 18; 20 = 22 + 23 before; 21 = 19 - 20, not below zero (column (a): line 17); 22 = 20 - 19 when 21
  is zero; 23 = 16 - 21 when not less; 24 = 21 - 16 when more. 25 = days after the due date through the date line 23
  was paid or 4/15/26, payments applied in the order made to the earliest underpayment; 26 = 23 x 25 / 365 x .07;
  27 = all of 26, to D-400 line 26e.
  Exceptions: no 2024 liability; a farmer or fisherman who files and pays in full by March 1, 2026 (letter E).
Readings: whole dollars on Parts I-III lines 1-24 and on line 27 (D-400 rounds to whole dollars); line 26 is figured
  to the cent for each part of an underpayment; a payment made after its period's due date counts on line 17 of the
  first column due on or after it and pays the earliest underpayment first on its own date.
Refused: the short method with estimated payments that were not equal on all four due dates; both methods at once;
  Form D-422A (its line 16 amounts are entered as annualized_line16).
Entered, not computed: the 2024 tax, estimated payments for each period, withholding actually withheld, later
  payments and the dates of a short-method payment.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "North Carolina D-422"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST = date(2026, 4, 15)
RATE, CENT = Decimal("0.07"), Decimal("0.01")


def _columns(values):
    """Four column amounts: a list, or {"a": .., "d": ..} as the state screen gives them (blank columns left out)."""
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
        if set(keys) - set("abcd"):
            raise ValueError("give the columns as a, b, c and d.")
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


def compute_d422(*, line1, line2="0", line5="0", prior_year_tax=None, farmer=False, farmer_paid_by_march_1=False,
                 no_2024_liability=False, short_method=None, regular_method=None):
    """short_method: {"estimated_payments": total, "equal_payments": bool, "days_paid_early": days}. regular_method:
    {"estimated_payments": four amounts, "withheld": four amounts (optional), "later_payments": [[date, amount], ...],
    "annualized_line16": four amounts (optional)}."""
    require_state_package("NC")
    if short_method is not None and regular_method is not None:
        raise ValueError(f"{_P}: use the short method or the regular method, not both.")
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2), "5": _n("line 5", line5)}
    l["3"] = max(l["1"] - l["2"], ZERO)
    l["4"] = whole(l["3"] * (Decimal("0.6667") if farmer else Decimal("0.90")))
    l["6"] = l["3"] - l["5"]
    l["penalty"] = ZERO
    if l["6"] < 1000:
        l["exception"] = "line 6 is less than $1,000"
        return l
    if no_2024_liability:
        l["exception"] = "no 2024 individual income tax liability"
        return l
    if farmer and farmer_paid_by_march_1:
        l["exception"] = "farmer or commercial fisherman who filed and paid by March 1, 2026 (enter E next to line 26e)"
        return l
    if prior_year_tax is not None and str(prior_year_tax) != "":
        l["7"] = _n("line 7", prior_year_tax)
        l["8"] = min(l["4"], l["7"])
    else:
        l["8"] = l["4"]
    if l["5"] >= l["8"]:
        return l
    if short_method is not None:
        s = {**short_method}
        if set(s) - {"estimated_payments", "equal_payments", "days_paid_early"}:
            raise ValueError(f"{_P} short method takes estimated_payments, equal_payments and days_paid_early.")
        l["9"], l["10"] = l["5"], _n("line 10", s.get("estimated_payments"))
        if l["10"] and not s.get("equal_payments"):
            raise ValueError(f"{_P}: the short method needs no estimated payments or the same amount on each due date.")
        l["11"] = l["9"] + l["10"]
        l["12"] = l["8"] - l["11"]
        if l["12"] <= 0:
            return l
        l["13"] = whole(l["12"] * Decimal("0.04655"))
        l["14"] = whole(l["12"] * int(_n("line 14 days", s.get("days_paid_early"))) * Decimal("0.00019"))
        l["15"] = l["penalty"] = max(l["13"] - l["14"], ZERO)
        return l
    r = {**(regular_method or {})}
    if set(r) - {"estimated_payments", "withheld", "later_payments", "annualized_line16"}:
        raise ValueError(f"{_P} regular method takes estimated_payments, withheld, later_payments and annualized_line16.")

    def four(label, values):
        values = _columns(values)
        if len(values) != 4:
            raise ValueError(f"{_P} {label}: give four amounts, one per column.")
        return [_n(label, v) for v in values]
    quarter = whole(l["8"] / 4)
    sixteen = four("line 16", r["annualized_line16"]) if r.get("annualized_line16") is not None \
        else [quarter, quarter, quarter, l["8"] - 3 * quarter]
    estimates = four("estimated payments", r.get("estimated_payments") or (0, 0, 0, 0))
    if r.get("withheld") is not None:
        held = four("withholding", r["withheld"])
        if sum(held, ZERO) != l["5"]:
            raise ValueError(f"{_P}: the withholding by period should add up to line 5.")
    else:
        q = whole(l["5"] / 4)
        held = [q, q, q, l["5"] - 3 * q]
    cols = "abcd"
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in r.get("later_payments") or ())), key=lambda p: p[0])
    for when, _amount in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    paid_in = [ZERO] * 4
    for when, amount in later:
        for i in range(4):
            if when <= DUE[i]:
                paid_in[i] += amount
                break
    prev22 = prev23 = prev24 = ZERO
    for i, c in enumerate(cols):
        l["16" + c], l["17" + c] = sixteen[i], estimates[i] + held[i] + paid_in[i]
        if i == 0:
            l["21a"] = l["17a"]
        else:
            l["18" + c] = prev24
            l["19" + c] = l["17" + c] + l["18" + c]
            l["20" + c] = prev22 + prev23
            l["21" + c] = max(l["19" + c] - l["20" + c], ZERO)
            l["22" + c] = l["20" + c] - l["19" + c] if l["21" + c] == 0 else ZERO
        l["23" + c] = l["16" + c] - l["21" + c] if l["16" + c] >= l["21" + c] else ZERO
        l["24" + c] = l["21" + c] - l["16" + c] if l["21" + c] > l["16" + c] else ZERO
        prev22, prev23, prev24 = l.get("22" + c, ZERO), l["23" + c], l["24" + c]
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
            covered = min(credit, sixteen[i])
            credit -= covered
            if sixteen[i] - covered:
                open_under.append([i, sixteen[i] - covered])
    for row in open_under:
        if row[1]:
            pieces[cols[row[0]]].append((LAST, row[1]))
    total = ZERO
    for i, c in enumerate(cols):
        column = ZERO
        for k, (when, amount) in enumerate(pieces[c], 1):
            days = (min(when, LAST) - DUE[i]).days
            l[f"25{c}_{k}"], l[f"23{c}_{k}"] = days, amount
            column += amount * days / 365 * RATE
        l["26" + c] = column.quantize(CENT, rounding=ROUND_HALF_UP)
        total += l["26" + c]
    l["27"] = l["penalty"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return l
