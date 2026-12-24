"""West Virginia 2025 Form IT-210, underpayment of estimated tax by individuals (Parts I, III and IV).

Source (pinned in data/wv-2025-sources-sha256.json): it140.PersonalIncomeTaxFormsAndInstructions.2025.pdf (the
penalty instructions and the IT-210 worksheet, pages 47-52).
  Part I: 1 = IT-140 line 8; 2 = IT-140 lines 9, 17, 18, 19, 20 and 21; 3 = 1 - 2; 4 = withholding (line 15); 5 = 3 - 4
  (under $600: no penalty); 6 = 90% of 3 (66 2/3% for a qualified farmer); 7 = the prior year's tax after credits;
  8 = the smaller of 6 and 7, but 6 when 7 is zero and 3 is more than $5,000 (with 7 zero and 3 at most $5,000, no
  penalty: the prior-year exception).
  Part III, short method (no estimates, or four equal ones on the due dates): 5 = Part I line 8 less withholding and
  estimates; 6 = 5 x .079454; 7 = 5 x days paid before April 15 x .000336; 8 = 6 - 7.
  Part IV: 1 = 1/4 of Part I line 8 (or the Part II line 19 amounts); 2 = withholding (a quarter on each due date
  unless shown otherwise) and estimates in each window, a prior-year overpayment applied counting as paid April 15;
  3-9 carry overpayments forward. Section B: each payment pays the oldest underpayment; days from the due date to the
  date paid or April 15, 2026; .000336 a day for 2025 days and .000315 for 2026 days; 13 = all of line 12, to IT-140
  line 12.
  Farmers: one installment due January 15; no penalty if the return is filed and the tax paid by March 1, 2026. A
  return filed and paid by February 1, 2026: no fourth-quarter penalty.
Readings: the days are counted by calendar (the chart's blended rates for 365, 303, 212 and 90 days are averages of
  the two daily rates; 2025 has 260, 199 and 107 days after the first three due dates); amounts to the cent like the
  IT-140; the balance paid with the return is dated the day it was filed, or April 15, whichever is earlier.
Entered, not computed: the prior-year tax, estimate dates, the Part II installments.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg
from taxora.release_scope import require_state_package

_P = "West Virginia IT-210"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
YEAR_END, LAST, FEB_1, MARCH_1 = date(2025, 12, 31), date(2026, 4, 15), date(2026, 2, 1), date(2026, 3, 1)
D2025, D2026, CENT = Decimal("0.000336"), Decimal("0.000315"), Decimal("0.01")


def _c(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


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


def compute_it210(*, line1, line2="0", line4="0", estimated_payments_total="0", prior_year_tax=None, farmer=False,
                  return_paid_on=None, short_method=None, regular_method=None):
    """short_method: {"equal_payments", "days_paid_early"}; regular_method: {"estimated_payments": four amounts paid in
    each window, "withheld": four amounts (box 11), "later_payments": [[date, amount], ...], "annualized_installments": four
    Part II line 19 amounts}; return_paid_on: the date the return was filed with its balance."""
    require_state_package("WV")
    if short_method is not None and regular_method is not None:
        raise ValueError(f"{_P}: use the short method or the regular method, not both.")
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2), "4": _n("line 4", line4)}
    l["13"] = l["penalty"] = ZERO
    l["3"] = max(ZERO, l["1"] - l["2"])
    l["5"] = l["3"] - l["4"]
    if l["5"] < 600:
        return l
    paid_on = LAST if return_paid_on in (None, "") else min(LAST, _day("return paid on", return_paid_on))
    if farmer and paid_on <= MARCH_1:
        l["exception"] = "farmer, filed and paid by March 1"
        return l
    l["6"] = _c(l["3"] * (Decimal(2) / 3 if farmer else Decimal("0.90")))
    if prior_year_tax in (None, ""):
        raise ValueError(f"{_P} line 7: enter the prior year's tax after credits (0 if none).")
    l["7"] = _n("line 7", prior_year_tax)
    if not l["7"]:
        if l["3"] <= 5000:
            l["exception"] = "no prior-year tax"
            return l
        l["8"] = l["6"]
    else:
        l["8"] = min(l["6"], l["7"])
    estimates = _n("estimated payments", estimated_payments_total)
    if short_method is not None:
        s = {**short_method}
        if set(s) - {"equal_payments", "days_paid_early"}:
            raise ValueError(f"{_P} short method takes equal_payments and days_paid_early.")
        if estimates and not s.get("equal_payments"):
            raise ValueError(f"{_P}: the short method needs no estimates or four equal ones on the due dates.")
        l["III2"], l["III3"] = l["4"], estimates
        l["III4"] = l["4"] + estimates
        l["III5"] = l["8"] - l["III4"]
        if l["III5"] <= 0:
            return l
        l["III6"] = _c(l["III5"] * Decimal("0.079454"))
        l["III7"] = _c(l["III5"] * int(_n("days paid early", s.get("days_paid_early"))) * D2025)
        l["13"] = l["penalty"] = l["III8"] = max(ZERO, l["III6"] - l["III7"])
        return l
    r = {**(regular_method or {})}
    if set(r) - {"estimated_payments", "withheld", "later_payments", "annualized_installments"}:
        raise ValueError(f"{_P} regular method takes estimated_payments, withheld, later_payments and annualized_installments.")

    def four(label, values):
        values = _columns(values)
        if len(values) != 4:
            raise ValueError(f"{_P} {label}: give four amounts, one per column.")
        return [_n(label, v) for v in values]
    cols = "abcd"
    if r.get("annualized_installments") is not None:
        if farmer:
            raise ValueError(f"{_P}: a qualified farmer has one installment, due January 15; Part II does not apply.")
        one = four("Part II line 19", r["annualized_installments"])
        if sum(one, ZERO) != l["8"]:
            raise ValueError(f"{_P} Part II: the line 19 amounts should add up to Part I line 8.")
    elif farmer:
        one = [ZERO, ZERO, ZERO, l["8"]]
    else:
        q = _c(l["8"] / 4)
        one = [q, q, q, l["8"] - 3 * q]
    est = four("estimated payments", r.get("estimated_payments") or (0, 0, 0, 0))
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1])] for p in (list(x) for x in r.get("later_payments") or ())),
                   key=lambda p: p[0])
    if sum(est, ZERO) + sum((a for _w, a in later), ZERO) != estimates:
        raise ValueError(f"{_P} line 2: the estimated payments by period should add up to IT-140 line 16.")
    for when, _a in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    if r.get("withheld") is not None:
        held = four("withholding", r["withheld"])
        if sum(held, ZERO) != l["4"]:
            raise ValueError(f"{_P} line 2: the withholding by period should add up to line 4.")
        l["box_11"] = True
    else:
        q = _c(l["4"] / 4)
        held = [q, q, q, l["4"] - 3 * q]
    in_window = [ZERO] * 4
    for when, amount in later:
        for i in range(4):
            if when <= DUE[i]:
                in_window[i] += amount
                break
    prev7 = prev8 = prev9 = ZERO
    for i, c in enumerate(cols):
        l["1" + c], l["2" + c] = one[i], est[i] + held[i] + in_window[i]
        if i == 0:
            l["6" + c] = l["2" + c]
        else:
            l["3" + c], l["5" + c] = prev9, prev7 + prev8
            l["4" + c] = l["2" + c] + l["3" + c]
            l["6" + c] = max(l["4" + c] - l["5" + c], ZERO)
            l["7" + c] = l["5" + c] - l["4" + c] if not l["6" + c] else ZERO
        l["8" + c] = l["1" + c] - l["6" + c] if l["1" + c] >= l["6" + c] else ZERO
        l["9" + c] = l["6" + c] - l["1" + c] if l["6" + c] > l["1" + c] else ZERO
        prev7, prev8, prev9 = l.get("7" + c, ZERO), l["8" + c], l["9" + c]
    events = [(DUE[i], 0, i, est[i] + held[i]) for i in range(4)] + [(w, -1, None, a) for w, a in later]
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
            covered = min(credit, one[i])
            credit -= covered
            if one[i] - covered:
                open_under.append([i, one[i] - covered])
    for row in open_under:
        if row[1] and not (row[0] == 3 and paid_on <= FEB_1):
            pieces[cols[row[0]]].append((paid_on, row[1]))
    total = ZERO
    for i, c in enumerate(cols):
        l["12" + c] = ZERO
        for k, (when, amount) in enumerate(pieces[c], 1):
            end = min(when, LAST)
            in_2025 = max((min(end, YEAR_END) - DUE[i]).days, 0) if DUE[i] < YEAR_END else 0
            in_2026 = max((end - max(DUE[i], YEAR_END)).days, 0)
            l[f"10{c}_{k}"], l[f"amount{c}_{k}"] = in_2025 + in_2026, amount
            l["12" + c] += _c(amount * (in_2025 * D2025 + in_2026 * D2026))
        total += l["12" + c]
    l["13"] = l["penalty"] = total
    return l
