"""Wisconsin 2025 Schedule U, underpayment of estimated tax by individuals, partnerships and fiduciaries (Parts I-III).

Sources (pinned in data/wi-2025-sources-sha256.json): 2025-ScheduleU.pdf (D-104) and 2025-ScheduleU-Inst.pdf (D-114).
  Part I: 1 = 2025 net tax (Form 1 line 22, Form 1NPR line 52, Form 2 line 10, Form 3 line 1); 2 = refundable credits;
  3 = 1 - 2 (zero or less: no interest); 4 = 90% of 3; 5 = Wisconsin tax withheld; 6 = 3 - 5 (under $500: no interest);
  7 = the 2024 tax less its refundable credits (left out with no 2024 return, a short 2024 year, or an estate or trust
  with 2025 taxable income of $20,000 or more); 8 = the smaller of 4 and 7 (no interest when 5 is not less than 8).
  Part II, short method: 11 = 9 + 10; 12 = 8 - 11; 13 = 12 x .0798; 14 = 12 x days paid before 4/15/26 x .0003287;
  15 = 13 - 14.
  Part III, regular method, columns (a)-(d) due April 15, June 16 and Sept. 15, 2025 and Jan. 15, 2026: 16 = 8 / 4 (a
  farmer or fisher: all of line 8 in column (d)); 17 = estimated tax paid for the period; 18 = a quarter of the
  withholding, or the amounts actually withheld; 19 = 17 + 18; 20 = 16 - 19 when more; 21 = 19 - 16 when more;
  22 and 23 = overpayments carried back and forward in the instructions' order (and payments made after Jan. 15, 2026
  on line 22 of column (d), the excess carried back); 24 = 20 - 22 - 23; 27 = days to the carryback's payment / 365 x
  12% x each line 22 amount; 28 = days to the balance's payment or April 15, 2026 / 365 x 12% x line 24; 29 = all of
  27 and 28.
Readings: whole dollars on Parts I-III amounts; interest is figured to the cent for each amount and the total is whole
  dollars (the returns take whole dollars); an overpayment carried back is treated as paid on the due date of the
  column it comes from, and a late payment on its own date.
Refused: the annualized income installment worksheet (its line 16 amounts are entered as annualized_line16); a date
  outside a column's period; both methods at once.
Entered, not computed: the 2024 tax, estimated tax paid per period, withholding actually withheld per period, late
  payments and the date the balance was paid.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Wisconsin Schedule U"
DUE = (date(2025, 4, 15), date(2025, 6, 16), date(2025, 9, 15), date(2026, 1, 15))
LAST = date(2026, 4, 15)
CENT = Decimal("0.01")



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


def _interest(days, amount):
    return (Decimal(days) / 365 * Decimal("0.12") * amount).quantize(CENT, rounding=ROUND_HALF_UP)


def compute_schedule_u(*, net_tax, refundable_credits="0", withholding="0", prior_year_tax=None, farmer=False,
                       short_method=None, regular_method=None):
    """short_method: {"estimated_payments", "days_paid_early"}. regular_method: {"estimated_payments": four amounts,
    "withheld": four amounts (optional), "late_payments": [[date, amount], ...] after Jan. 15, 2026,
    "balance_paid": date (default April 15, 2026), "annualized_line16": four amounts (optional)}."""
    require_state_package("WI")
    if short_method is not None and regular_method is not None:
        raise ValueError(f"{_P}: use the short method or the regular method, not both.")
    l = {"1": _n("line 1", net_tax), "2": _n("line 2", refundable_credits), "5": _n("line 5", withholding)}
    l["3"] = l["1"] - l["2"]
    l["interest"] = ZERO
    if l["3"] <= 0:
        return l
    l["4"] = whole(l["3"] * Decimal("0.90"))
    l["6"] = l["3"] - l["5"]
    if l["6"] < 500:
        return l
    if prior_year_tax is None:
        l["8"] = l["4"]
    else:
        l["7"] = _n("line 7", prior_year_tax)
        l["8"] = min(l["4"], l["7"])
    if l["5"] >= l["8"]:
        return l
    if short_method is not None:
        s = dict(short_method)
        if set(s) - {"estimated_payments", "days_paid_early"}:
            raise ValueError(f"{_P} short method takes estimated_payments and days_paid_early.")
        l["9"], l["10"] = l["5"], _n("line 10", s.get("estimated_payments"))
        l["11"] = l["9"] + l["10"]
        l["12"] = l["8"] - l["11"]
        if l["12"] <= 0:
            return l
        l["13"] = whole(l["12"] * Decimal("0.0798"))
        l["14"] = whole(l["12"] * int(_n("line 14 days", s.get("days_paid_early"))) * Decimal("0.0003287"))
        l["15"] = l["interest"] = max(l["13"] - l["14"], ZERO)
        return l
    r = dict(regular_method or {})
    if set(r) - {"estimated_payments", "withheld", "late_payments", "balance_paid", "annualized_line16"}:
        raise ValueError(f"{_P} regular method takes estimated_payments, withheld, late_payments, balance_paid and "
                         "annualized_line16.")

    def four(label, values):
        values = _columns(values)
        if len(values) != 4:
            raise ValueError(f"{_P} {label}: give four amounts, one per column.")
        return [_n(label, v) for v in values]
    if r.get("annualized_line16") is not None:
        sixteen = four("line 16 (annualized)", r["annualized_line16"])
    elif farmer:
        sixteen = [ZERO, ZERO, ZERO, l["8"]]
    else:
        sixteen = [whole(l["8"] / 4)] * 4
    seventeen = four("line 17", r.get("estimated_payments") or (0, 0, 0, 0))
    eighteen = four("line 18", r["withheld"]) if r.get("withheld") is not None else [whole(l["5"] / 4)] * 4
    cols = "abcd"
    under, over = {}, {}
    for i, c in enumerate(cols):
        l["16" + c], l["17" + c], l["18" + c] = sixteen[i], seventeen[i], eighteen[i]
        l["19" + c] = l["17" + c] + l["18" + c]
        l["20" + c] = max(l["16" + c] - l["19" + c], ZERO)
        l["21" + c] = max(l["19" + c] - l["16" + c], ZERO)
        l["22" + c], l["23" + c] = ZERO, ZERO
        under[c], over[c] = l["20" + c], l["21" + c]
    carrybacks = {c: [] for c in cols}          # (paid date, amount) for line 27
    for i, c in enumerate(cols):
        left = over[c]
        for j in range(i - 1, -1, -1):          # back to the nearest earlier underpayment first
            take = min(left, under[cols[j]])
            if take:
                under[cols[j]] -= take
                l["22" + cols[j]] += take
                carrybacks[cols[j]].append((DUE[i], take))
                left -= take
        for j in range(i + 1, 4):               # then forward
            take = min(left, under[cols[j]])
            if take:
                under[cols[j]] -= take
                l["23" + cols[j]] += take
                left -= take
    for k, part in enumerate(r.get("late_payments") or (), 1):
        part = list(part)
        when = _day("late payment", part[0])
        if not DUE[3] < when <= LAST:
            raise ValueError(f"{_P}: a late payment on line 22 is made after {DUE[3]} and by {LAST}.")
        left = _n("late payment", part[1] if len(part) > 1 else "0")
        for j in range(3, -1, -1):
            take = min(left, under[cols[j]])
            if take:
                under[cols[j]] -= take
                l["22" + cols[j]] += take
                carrybacks[cols[j]].append((when, take))
                left -= take
    balance_paid = _day("balance paid", r.get("balance_paid") or LAST)
    if balance_paid > LAST:
        balance_paid = LAST
    total = ZERO
    for i, c in enumerate(cols):
        l["24" + c] = max(l["20" + c] - l["22" + c] - l["23" + c], ZERO)
        twenty_seven = ZERO
        for k, (when, amount) in enumerate(carrybacks[c], 1):
            days = max((when - DUE[i]).days, 0)
            l[f"25{c}_{k}"], l[f"27{c}_{k}"] = days, _interest(days, amount)
            twenty_seven += l[f"27{c}_{k}"]
        l["27" + c] = twenty_seven
        l["28" + c] = ZERO
        if l["24" + c]:
            if balance_paid < DUE[i]:
                raise ValueError(f"{_P}: the balance cannot be paid before the column ({c}) due date with an underpayment.")
            l["26" + c] = (balance_paid - DUE[i]).days
            l["28" + c] = _interest(l["26" + c], l["24" + c])
        total += l["27" + c] + l["28" + c]
    l["29"] = l["interest"] = whole(total)
    return l
