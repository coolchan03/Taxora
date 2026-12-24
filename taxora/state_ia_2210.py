"""Iowa 2025 Form IA 2210, underpayment of estimated tax by individuals (short and regular methods).

Sources (pinned in data/ia-2025-sources-sha256.json): m4399.pdf (the 2025 IA 2210 with its instructions).
  1 = the 2025 tax (IA 1040 line 18); 2 = the credits on IA 1040 lines 23-27; 3 = 1 - 2 (under $200: no penalty);
  4 = 90% of 3; 5 = withholding (line 28); 6 = 3 - 5 (under $200: no penalty); 7 = the 2024 tax less its credits,
  110% of it when the 2024 federal AGI plus Iowa net modifications was over $150,000 ($75,000 married filing
  separately); 8 = the smaller of 4 and 7 (no penalty when not more than 5).
  Short method (no estimates, or the same amount on each due date): 9 = lines 28 + 29; 10 = 8 - 9 (under $200: no
  penalty); 11 = 10 x .0667122; with full payment before April 30, 2026: 12 = the smaller of 10 and that payment,
  13 = the days from its date to April 30, 15 = 12 x 13 x .00027397, 16 = 11 - 15.
  Regular method: installments due April 30, June 30 and September 30, 2025 and January 31, 2026 (17 = 8 divided by
  the installments required: 4, 3, 2 or 1 by when the requirement was first met; 18 = Schedule AI); 20 = withholding
  in equal parts unless shown by date; 21 = payments applied to the earliest unpaid installment, an unpaid balance
  dated by the next payment or the return's due date; 23a = the days from the due date through and including the
  payment date or 12/31/2025; 23b = the days from the later of 1/1/2026 and the due date through and including the
  payment date or 4/30/2026; 24 = .00027397 a day (10% a year in 2025 and 2026); 26 = all of line 25 (IA 1040 line 35).
Readings: lines 1-17 and 26 in whole dollars, each part of line 24 to the cent; the day counts include both ends,
  which is what the short method's .0667122 (an average of 243.5 days) gives. IA 2210F line 9 counts "from January 15
  to" the payment date, so it does not count January 15 itself.
IA 2210F (m4398.pdf), farmers and fishers with two-thirds of gross income from farming or fishing: 1-3 as above;
  4 = 66.7% of 3; 5 = the 2024 tax less its credits; 6 = the smaller of 4 and 5; 7 = withholding and amounts paid or
  credited by January 15, 2026; 8 = 6 - 7; 9 = the days from January 15, 2026 to the payment date or April 30, 2026;
  10 = .00027397 x 9 x 8. No penalty when the return is filed and the tax paid by March 1, 2026.
Refused: the short method with late or unequal estimates.
Entered, not computed: the 2024 tax and AGI, the Schedule AI installments and the payment dates.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Iowa IA 2210"
DUE = (date(2025, 4, 30), date(2025, 6, 30), date(2025, 9, 30), date(2026, 1, 31))
YEAR_END, NEW_YEAR, LAST = date(2025, 12, 31), date(2026, 1, 1), date(2026, 4, 30)
DAILY, CENT = Decimal("0.00027397"), Decimal("0.01")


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


def compute_ia2210(*, line1, line2="0", line5="0", line29="0", prior_year_tax=None, prior_year_agi="0",
                   married_filing_separately=False, farmer=False, farmer_exempt=False, farmer_paid_by_january_15=None,
                   farmer_payment_date=None, installments=4, short_method=None, regular_method=None):
    """short_method: {"equal_payments", "full_payment", "full_payment_date"}; regular_method: {"estimated_payments": four
    amounts paid on their due dates, "withheld": four amounts, "later_payments": [[date, amount], ...],
    "annualized_installments": four line 18 amounts}."""
    require_state_package("IA")
    if short_method is not None and regular_method is not None:
        raise ValueError(f"{_P}: use the short method or the regular method, not both.")
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2), "5": _n("line 5", line5)}
    l["26"] = l["penalty"] = ZERO
    if farmer:
        if farmer_exempt:
            l["exception"] = "farmer or fisher"
            return l
        return compute_ia2210f(line1=line1, line2=line2, line7=farmer_paid_by_january_15 if farmer_paid_by_january_15 not in (None, "")
                               else _n("line 5", line5) + _n("line 29", line29), prior_year_tax=prior_year_tax,
                               payment_date=farmer_payment_date)
    l["3"] = max(ZERO, l["1"] - l["2"])
    if l["3"] < 200:
        return l
    l["4"] = whole(l["3"] * Decimal("0.90"))
    l["6"] = l["3"] - l["5"]
    if l["6"] < 200:
        return l
    if prior_year_tax not in (None, ""):
        prior = _n("line 7", prior_year_tax)
        high = _n("2024 AGI", prior_year_agi) > (75000 if married_filing_separately else 150000)
        l["7"] = whole(prior * Decimal("1.10")) if high else prior
        l["8"] = min(l["4"], l["7"])
    else:
        l["8"] = l["4"]
    if l["8"] <= l["5"]:
        return l
    if short_method is not None:
        s = {**short_method}
        if set(s) - {"equal_payments", "full_payment", "full_payment_date"}:
            raise ValueError(f"{_P} short method takes equal_payments, full_payment and full_payment_date.")
        estimates = _n("line 29", line29)
        if estimates and not s.get("equal_payments"):
            raise ValueError(f"{_P}: the short method needs no estimates or the same amount on each due date.")
        l["9"] = l["5"] + estimates
        l["10"] = l["8"] - l["9"]
        if l["10"] < 200:
            return l
        l["11"] = whole(l["10"] * Decimal("0.0667122"))
        l["16"] = l["11"]
        if s.get("full_payment_date") not in (None, ""):
            paid = _day("full payment date", s["full_payment_date"])
            if paid < LAST:
                l["12"] = min(l["10"], _n("full payment", s.get("full_payment")))
                l["13"] = (LAST - paid).days
                l["14"] = l["12"] * l["13"]
                l["15"] = whole(l["14"] * DAILY)
                l["16"] = max(ZERO, l["11"] - l["15"])
        l["26"] = l["penalty"] = l["16"]
        return l
    r = {**(regular_method or {})}
    if set(r) - {"estimated_payments", "withheld", "later_payments", "annualized_installments"}:
        raise ValueError(f"{_P} regular method takes estimated_payments, withheld, later_payments and annualized_installments.")

    def four(label, values):
        values = _columns(values)
        if len(values) != 4:
            raise ValueError(f"{_P} {label}: give four amounts, one per column.")
        return [_n(label, v) for v in values]
    n = int(installments)
    if n not in (1, 2, 3, 4):
        raise ValueError(f"{_P}: the installments required are 1, 2, 3 or 4.")
    share = whole(l["8"] / n)
    seventeen = [ZERO] * (4 - n) + [share] * (n - 1) + [l["8"] - share * (n - 1)]
    cols = "1234"
    for i, c in enumerate(cols):
        l["17_" + c] = seventeen[i]
    if r.get("annualized_installments") is not None:
        nineteen = four("line 18", r["annualized_installments"])
        for i, c in enumerate(cols):
            l["18_" + c] = nineteen[i]
    else:
        nineteen = seventeen
    estimates = four("estimated payments", r.get("estimated_payments") or (0, 0, 0, 0))
    if sum(estimates, ZERO) + sum((_n("later payment", p[1]) for p in (r.get("later_payments") or ())), ZERO) != _n("line 29", line29):
        raise ValueError(f"{_P}: the estimated payments by date should add up to IA 1040 line 29.")
    if r.get("withheld") is not None:
        held = four("line 20", r["withheld"])
        if sum(held, ZERO) != l["5"]:
            raise ValueError(f"{_P} line 20: the withholding by date should add up to line 5.")
    else:
        q = whole(l["5"] / 4)
        held = [q, q, q, l["5"] - 3 * q]
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1])] for p in (list(x) for x in r.get("later_payments") or ())),
                   key=lambda p: p[0])
    for when, _a in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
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
            l["19_" + cols[i]], l["20_" + cols[i]] = nineteen[i], held[i]
            covered = min(credit, nineteen[i])
            credit -= covered
            if nineteen[i] - covered:
                open_under.append([i, nineteen[i] - covered])
    for row in open_under:
        if row[1]:
            pieces[cols[row[0]]].append((LAST, row[1]))
    total = ZERO
    for i, c in enumerate(cols):
        l["25_" + c] = ZERO
        for k, (when, amount) in enumerate(pieces[c], 1):
            a = (min(when, YEAR_END) - DUE[i]).days + 1 if DUE[i] <= YEAR_END and when > DUE[i] else 0
            b = (min(when, LAST) - max(NEW_YEAR, DUE[i])).days + 1 if when >= NEW_YEAR and when > DUE[i] else 0
            if DUE[i] > YEAR_END:
                b = (min(when, LAST) - DUE[i]).days + 1 if when > DUE[i] else 0
            l[f"21_{c}_{k}"], l[f"22_{c}_{k}"], l[f"23a_{c}_{k}"], l[f"23b_{c}_{k}"] = amount, when, a, b
            l[f"24a_{c}_{k}"] = (amount * a * DAILY).quantize(CENT, rounding=ROUND_HALF_UP)
            l[f"24b_{c}_{k}"] = (amount * b * DAILY).quantize(CENT, rounding=ROUND_HALF_UP)
            l["25_" + c] += l[f"24a_{c}_{k}"] + l[f"24b_{c}_{k}"]
        total += l["25_" + c]
    l["26"] = l["penalty"] = whole(total)
    return l


def compute_ia2210f(*, line1, line2="0", line7="0", prior_year_tax=None, paid_by_march_1=False, payment_date=None):
    """IA 2210F. payment_date: when line 8 was paid (blank: April 30, 2026)."""
    require_state_package("IA")
    p = "Iowa IA 2210F"
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2), "form": "IA 2210F"}
    l["10"] = l["26"] = l["penalty"] = ZERO
    if paid_by_march_1:
        l["exception"] = "filed and paid by March 1, 2026"
        return l
    l["3"] = max(ZERO, l["1"] - l["2"])
    l["4"] = whole(l["3"] * Decimal("0.667"))
    if prior_year_tax not in (None, ""):
        l["5"] = _n("line 5", prior_year_tax)
        l["6"] = min(l["4"], l["5"])
    else:
        l["6"] = l["4"]
    l["7"] = _n("line 7", line7)
    l["8"] = max(ZERO, l["6"] - l["7"])
    if not l["8"]:
        return l
    paid = LAST if payment_date in (None, "") else min(LAST, _day("payment date", payment_date))
    if paid < date(2026, 1, 15):
        raise ValueError(f"{p} line 9: the payment date falls before January 15, 2026.")
    l["9"] = (paid - date(2026, 1, 15)).days
    l["10"] = l["26"] = l["penalty"] = whole(l["8"] * l["9"] * DAILY)
    return l
