"""North Dakota 2025 Schedule ND-1UT, underpayment or late payment of estimated income tax for individuals.

Source (pinned in data/nd-2025-sources-sha256.json): 28704-schedule-nd-1ut-2025.pdf (SFN 28704, 12-2025, with its
instructions) and the 2025 individual booklet's line 37 instructions.
  Only for a person required to pay estimated federal income tax for 2025.
  Part 2: 1 = ND-1 line 25; 2 = 90% of 1 (66 2/3% for a qualified farmer); 3 = withholding (ND-1 line 26); 4 = 1 - 3
  (under $1,000: no form); 5 = the 2024 net tax liability (under $1,000, or no 2024 return required: no form);
  6 = the smaller of 2 and 5 (2 when the person moved into North Dakota during 2024); 7 = 25% of 6 in each column, or
  by exception A (all in the 4th quarter), B (annualized, entered), C (25% in the first three, none in the 4th) or D
  (a third or a half of 6 from the quarter when North Dakota income began); 8 = estimated tax paid and withholding
  (a quarter on each due date unless shown otherwise; a 2024 overpayment applied counts in the 1st quarter); 9-15 carry
  overpayments and underpayments; 15 = the underpayment.
  Part 3: a quarter's own payments go first to that quarter, any excess to the earliest earlier underpayment (applied
  as of that quarter's due date); a later payment goes to the earliest underpayment on its date; otherwise the
  underpayment runs to April 15, 2026. 16c = days / 365 rounded to three places; 16d = 16c x 12% rounded to three
  places; 16e = the amount x 16d; 17 = all of 16e, to ND-1 line 37.
Readings: one 16a-16e line for each part of an underpayment that ends on its own date (the instructions' separate
  worksheet), rounded the same way; 16e to the cent and 17 to the dollar like ND-1.
Entered, not computed: the 2024 liability, payments by quarter and their dates, the annualized amounts.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "North Dakota Schedule ND-1UT"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST, CENT, THREE = date(2026, 4, 15), Decimal("0.01"), Decimal("0.001")


def _n(label, v):
    return nonneg(_P, label, "0" if v in (None, "") else str(v))


def _day(label, v):
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v).strip())
    except ValueError:
        raise ValueError(f"{_P} {label}: give the date as YYYY-MM-DD.") from None


def _four(label, values):
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
        if set(keys) - set("abcd"):
            raise ValueError(f"{_P} {label}: give the quarters as a, b, c and d.")
        values = [keys.get(c, "0") for c in "abcd"]
    values = list(values)
    if len(values) != 4:
        raise ValueError(f"{_P} {label}: give four amounts, one per quarter.")
    return [_n(label, v) for v in values]


def _factor(days):
    c = (Decimal(days) / 365).quantize(THREE, rounding=ROUND_HALF_UP)
    return (c * Decimal("0.12")).quantize(THREE, rounding=ROUND_HALF_UP)


def compute_nd1ut(*, line1, line3="0", estimated_payments_total="0", prior_year_tax=None, federal_estimates_required=True,
                  moved_in_2024=False, exception=None, nd_income_began="", annualized_installments=None,
                  estimated_payments=None, withheld=None, later_payments=None):
    """exception: "A", "B", "C" or "D"; nd_income_began: the quarter (2, 3 or 4) North Dakota income began, for D;
    estimated_payments and withheld: four amounts by quarter; later_payments: [[date, amount], ...]."""
    require_state_package("ND")
    l = {"1": _n("line 1", line1), "3": _n("line 3", line3)}
    l["17"] = l["penalty"] = ZERO
    if not federal_estimates_required:
        l["exception"] = "no federal estimated tax required"
        return l
    farmer = exception == "A"
    if exception not in (None, "", "A", "B", "C", "D"):
        raise ValueError(f"{_P} Part 1: the exception is A, B, C or D.")
    l["2"] = whole(l["1"] * (Decimal("0.6667") if farmer else Decimal("0.90")))
    l["4"] = l["1"] - l["3"]
    if l["4"] < 1000:
        return l
    if prior_year_tax in (None, ""):
        raise ValueError(f"{_P} line 5: enter the 2024 net tax liability (0 if no return was required).")
    l["5"] = _n("line 5", prior_year_tax)
    if l["5"] < 1000:
        return l
    l["6"] = l["2"] if moved_in_2024 else min(l["2"], l["5"])
    six, cols = l["6"], "abcd"
    if exception == "A":
        seven = [ZERO, ZERO, ZERO, six]
    elif exception == "B":
        if annualized_installments is None:
            raise ValueError(f"{_P} exception B: enter the annualized installments.")
        seven = _four("line 7", annualized_installments)
    elif exception == "C":
        q = whole(six / 4)
        seven = [q, q, q, ZERO]
    elif exception == "D":
        start = str(nd_income_began)
        if start not in ("2", "3", "4"):
            raise ValueError(f"{_P} exception D: say in which quarter (2, 3 or 4) North Dakota income began.")
        k = 5 - int(start)
        part = whole(six / k)
        seven = [ZERO] * (4 - k) + [part] * (k - 1) + [six - part * (k - 1)]
    else:
        q = whole(six / 4)
        seven = [q, q, q, six - 3 * q]
    est = _four("estimated payments", estimated_payments) if estimated_payments is not None else [ZERO] * 4
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1])] for p in (list(x) for x in later_payments or ())),
                   key=lambda p: p[0])
    if sum(est, ZERO) + sum((a for _w, a in later), ZERO) != _n("estimated payments", estimated_payments_total):
        raise ValueError(f"{_P} line 8: the estimated payments by quarter and later should add up to ND-1 line 27.")
    for when, _a in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    if withheld is not None:
        held = _four("withholding", withheld)
        if sum(held, ZERO) != l["3"]:
            raise ValueError(f"{_P} line 8: the withholding by quarter should add up to line 3.")
    else:
        q = whole(l["3"] / 4)
        held = [q, q, q, l["3"] - 3 * q]
    prev13 = prev14 = prev15 = ZERO
    for i, c in enumerate(cols):
        l["7" + c], l["8" + c] = seven[i], est[i] + held[i]
        if i:
            l["9" + c], l["11" + c] = prev13, prev14 + prev15
        l["10" + c] = l["8" + c] + l.get("9" + c, ZERO)
        l["12" + c] = max(l["10" + c] - l["7" + c], ZERO)
        l["13" + c] = max(l["12" + c] - l.get("11" + c, ZERO), ZERO)
        l["14" + c] = max(l.get("11" + c, ZERO) - l["12" + c], ZERO)
        l["15" + c] = max(l["7" + c] - l["10" + c], ZERO)
        prev13, prev14, prev15 = l["13" + c], l["14" + c], l["15" + c]
    # Part 3
    open_q, pieces, credit = [], {c: [] for c in cols}, ZERO

    def pay(when, amount):
        for row in open_q:
            take = min(row[1], amount)
            if take:
                pieces[cols[row[0]]].append((when, take))
                row[1] -= take
                amount -= take
        return amount
    events = [(DUE[i], 0, i) for i in range(4)] + [(w, -1, a) for w, a in later]
    for when, order, x in sorted(events, key=lambda e: (e[0], e[1])):
        if order == -1:
            credit += pay(when, x)
            continue
        own = credit + est[x] + held[x]
        credit = ZERO
        covered = min(own, seven[x])
        if seven[x] - covered:
            open_q.append([x, seven[x] - covered])
            open_q.sort(key=lambda r: r[0])
        credit = pay(when, own - covered)
    for row in open_q:
        if row[1]:
            pieces[cols[row[0]]].append((LAST, row[1]))
    total = ZERO
    for i, c in enumerate(cols):
        l["16e" + c] = ZERO
        for k, (when, amount) in enumerate(pieces[c], 1):
            days = (min(when, LAST) - DUE[i]).days
            l[f"16a{c}_{k}"], l[f"16b{c}_{k}"], l[f"16d{c}_{k}"] = when, days, _factor(days)
            l["16e" + c] += (amount * _factor(days)).quantize(CENT, rounding=ROUND_HALF_UP)
        total += l["16e" + c]
    l["17"] = l["penalty"] = whole(total)
    return l
