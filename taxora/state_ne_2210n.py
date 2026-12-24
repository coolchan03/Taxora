"""Nebraska 2025 Form 2210N, individual underpayment of estimated tax.

Sources (pinned in data/ne-2025-sources-sha256.json): f_2210N.pdf (the 2025 form with its instructions).
  3 = 1 (Form 1040N line 35) - 2 (refundable credits, lines 41-51, and the PTET credit on line 39); 4 = 90% of 3;
  5 = withholding (lines 36, 37 and 38); 6 = 3 - 5 (under $500: no penalty); 7 = the 2024 tax (110% when the 2024
  federal AGI was over $150,000, $75,000 married filing separately; not for farmers and ranchers; left out with a short
  2024 year, and then 8 = 4); 8 = the smaller of 4 and 7 (no penalty when 5 is not less than 8). Columns due April 15,
  June 15 and September 15, 2025 and January 15, 2026: 10 = 25% of 8; 11 = estimated payments and a quarter of the
  withholding (or the actual dates); 12 = 18 before; 13 = 11 + 12; 14 = 16 + 17 before; 15 = 13 - 14, not below zero
  (April 15: 11); 16 = 14 - 13 when 15 is zero; 17 = 10 - 15 when not less; 18 = 15 - 10 when more. Payments are
  applied first to the earliest underpayment. 19 = 16 + 17; 20 = the date paid, the next due date or April 15, 2026,
  whichever is earliest; 21 = days from the due date to 20; 22 = 8% a year; 23 = all of 22, to Form 1040N line 56.
  Exceptions: no 2024 liability (full year), a first-time Nebraska filer; the balance paid with a return filed by
  January 31, 2026 counts as paid January 15. Farmers and ranchers (lines 24-33): none when filed and paid by March 1;
  otherwise 25 = 66 2/3% (.667) of 24; 27 = 24 - 26 (under $500: none); 29 = the smaller of 25 and 28; 31 = 29 - 30;
  32 = days from January 15 to the date paid or April 15; 33 = 8% a year.
Readings: whole dollars on lines 1-19 and the totals; line 22 to the cent for each part of an underpayment; the
  penalty for each installment is shown in its own column (the form spreads a carried underpayment over the later
  columns' line 19, which gives the same days); line 22b is reserved, so 2026 days are charged at the 8% the
  instructions give.
Refused: the annualized income schedule (its required installments are entered as required_installments).
Entered, not computed: the 2024 tax, estimated payments, withholding actually withheld and later payments.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Nebraska Form 2210N"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST = date(2026, 4, 15)
RATE, CENT = Decimal("0.08"), Decimal("0.01")
COLS = "abcd"


def _n(label, v):
    return nonneg(_P, label, "0" if v in (None, "") else str(v))


def _four(label, values):
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
        if set(keys) - set(COLS):
            raise ValueError(f"{_P} {label}: give the columns as a, b, c and d.")
        values = [keys.get(c, "0") for c in COLS]
    values = list(values)
    if len(values) != 4:
        raise ValueError(f"{_P} {label}: give four amounts, one per column.")
    return [_n(label, v) for v in values]


def _day(label, v):
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        raise ValueError(f"{_P} {label}: give a date as YYYY-MM-DD.") from None


def compute_2210n(*, line1, line2="0", line5="0", prior_year_tax=None, prior_agi_over_limit=False,
                  no_2024_liability=False, first_time_filer=False, farmer=False, farmer_paid_by_march_1=False,
                  balance_paid_by_january_31=False, required_installments=None, estimated_payments=None,
                  withheld=None, later_payments=None):
    """estimated_payments: four amounts paid by each due date; withheld: four amounts (optional); later_payments:
    [[date, amount], ...]; required_installments: four amounts from the annualized schedule (optional)."""
    require_state_package("NE")
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2), "5": _n("line 5", line5)}
    l["3"] = l["1"] - l["2"]
    l["23"] = l["penalty"] = ZERO
    if no_2024_liability or first_time_filer:
        l["exception"] = "no 2024 Nebraska liability" if no_2024_liability else "first-time Nebraska filer"
        return l
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in later_payments or ())), key=lambda p: p[0])
    for when, _amount in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    estimates = _four("line 11 estimated payments", estimated_payments or (0, 0, 0, 0))
    if farmer:
        f = {"24": l["3"]}
        if farmer_paid_by_march_1:
            l["exception"] = "farmer or rancher who filed and paid by March 1, 2026"
            return l
        f["25"], f["26"] = whole(f["24"] * Decimal("0.667")), l["5"]
        f["27"] = f["24"] - f["26"]
        if f["27"] < 500:
            l["farmer"], l["exception"] = f, "farmer line 27 is less than $500"
            return l
        if prior_year_tax not in (None, ""):
            f["28"] = _n("line 28", prior_year_tax)
            f["29"] = min(f["25"], f["28"])
        else:
            f["29"] = f["25"]
        f["30"] = l["5"] + sum(estimates, ZERO) + sum((a for w, a in later if w <= DUE[3]), ZERO)
        f["31"] = max(f["29"] - f["30"], ZERO)
        paid_by = next((w for w, a in later if w > DUE[3]), LAST) if f["31"] else DUE[3]
        f["32"] = (min(paid_by, LAST) - DUE[3]).days
        f["33"] = (f["31"] * RATE * f["32"] / 365).quantize(CENT, rounding=ROUND_HALF_UP)
        l["farmer"] = f
        l["23"] = l["penalty"] = f["33"].quantize(Decimal(1), rounding=ROUND_HALF_UP)
        return l
    l["4"] = whole(l["3"] * Decimal("0.90"))
    l["6"] = l["3"] - l["5"]
    if l["6"] < 500:
        l["exception"] = "line 6 is less than $500"
        return l
    if prior_year_tax not in (None, ""):
        l["7"] = whole(_n("line 7", prior_year_tax) * (Decimal("1.10") if prior_agi_over_limit else 1))
        l["8"] = min(l["4"], l["7"])
    else:
        l["8"] = l["4"]
    if l["5"] >= l["8"]:
        return l
    if required_installments is not None:
        ten = _four("line 10", required_installments)
    else:
        q = whole(l["8"] / 4)
        ten = [q, q, q, l["8"] - 3 * q]
    if withheld is not None:
        held = _four("withholding", withheld)
        if sum(held, ZERO) != l["5"]:
            raise ValueError(f"{_P}: the withholding by quarter should add up to line 5.")
    else:
        q = whole(l["5"] / 4)
        held = [q, q, q, l["5"] - 3 * q]
    paid_in = [ZERO] * 4
    for when, amount in later:
        for i in range(4):
            if when <= DUE[i]:
                paid_in[i] += amount
                break
    prev16 = prev17 = prev18 = ZERO
    for i, c in enumerate(COLS):
        l["10" + c], l["11" + c] = ten[i], estimates[i] + held[i] + paid_in[i]
        if i == 0:
            l["15a"] = l["11a"]
        else:
            l["12" + c] = prev18
            l["13" + c] = l["11" + c] + l["12" + c]
            l["14" + c] = prev16 + prev17
            l["15" + c] = max(l["13" + c] - l["14" + c], ZERO)
            l["16" + c] = l["14" + c] - l["13" + c] if l["15" + c] == 0 else ZERO
        l["17" + c] = l["10" + c] - l["15" + c] if l["10" + c] >= l["15" + c] else ZERO
        l["18" + c] = l["15" + c] - l["10" + c] if l["15" + c] > l["10" + c] else ZERO
        l["19" + c] = l.get("16" + c, ZERO) + l["17" + c] if i else l["17a"]
        prev16, prev17, prev18 = l.get("16" + c, ZERO), l["17" + c], l["18" + c]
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
            covered = min(credit, ten[i])
            credit -= covered
            if ten[i] - covered:
                open_under.append([i, ten[i] - covered])
    end = DUE[3] if balance_paid_by_january_31 else LAST
    for row in open_under:
        if row[1]:
            pieces[COLS[row[0]]].append((end, row[1]))
    total = ZERO
    for i, c in enumerate(COLS):
        column = ZERO
        for k, (when, amount) in enumerate(pieces[c], 1):
            days = max((min(when, LAST) - DUE[i]).days, 0)
            l[f"20{c}_{k}"], l[f"21{c}_{k}"], l[f"19{c}_{k}"] = min(when, LAST), days, amount
            column += (amount * RATE * days / 365).quantize(CENT, rounding=ROUND_HALF_UP)
        l["22" + c] = column
        total += column
    l["23"] = l["penalty"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return l
