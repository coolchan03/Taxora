"""Oklahoma 2025 Form OW-8-P, underpayment of estimated tax worksheet (individuals), Parts 1-3.

Sources (pinned in data/ok-2025-sources-sha256.json): OW-8-P-2025.pdf (form and Part 3 instructions) and the 511
packet's line 40 instructions (511-Pkt-2025.pdf).
  Part 1: 1 = income tax on the return; 2 = Oklahoma credits, refundable and nonrefundable; 3 = 1 - 2 (under $1,000: no
  interest); 4 = 70% of 3; 5 = withholding; 6 = 3 - 5 (under $500: no interest); 7 = the 2024 tax liability (a 12-month
  return; with no 2024 return required, no interest); 8 = the smaller of 4 and 7 (no interest when 5 is at least 8).
  Part 2: 9 = 1/4 of 8 in each column (or OW-8-P-SUP-I amounts); 10a = withholding, a quarter on each due date unless
  shown otherwise; 10b = estimated tax paid in the column's window (by 4/15, 4/16-6/15, 6/16-9/15, 9/16-1/15; later
  payments are prepayments used only in Part 3; a 2024 overpayment applied counts in the first column); 11-17 carry
  overpayments and underpayments.
  Part 3: each quarter's required payment is reduced by payments in date order, the earliest applied first (timely
  withholding and estimates deemed paid on the due date); each balance is past due until the next payment, or the date
  the return was filed or its original due date, whichever is earlier; interest = balance x days x 20% / 365.
  19 = all of line 18, to Form 511 line 40.
Readings: lines 1-17 and 19 in whole dollars; Part 3 column E to the cent.
Entered, not computed: the 2024 tax, the dates of estimated payments, the annualized installments.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Oklahoma OW-8-P"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST, RATE, CENT = date(2026, 4, 15), Decimal("0.20"), Decimal("0.01")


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
            raise ValueError(f"{_P} {label}: give the columns as a, b, c and d.")
        values = [keys.get(c, "0") for c in "abcd"]
    values = list(values)
    if len(values) != 4:
        raise ValueError(f"{_P} {label}: give four amounts, one per column.")
    return [_n(label, v) for v in values]


def compute_ow8p(*, line1, line2="0", line5="0", payments_total="0", prior_year_tax=None, prior_year_return_required=True,
                 payments=None, withheld=None, annualized_installments=None, return_filed_on=None):
    """payments: [[date, amount], ...] for every estimated or later tax payment (a 2024 overpayment applied is dated
    2025-04-15); withheld: four amounts withheld by each due date; annualized_installments: four line 9 amounts."""
    require_state_package("OK")
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2), "5": _n("line 5", line5)}
    l["19"] = l["penalty"] = ZERO
    l["3"] = max(ZERO, l["1"] - l["2"])
    if l["3"] < 1000:
        return l
    l["4"] = whole(l["3"] * Decimal("0.70"))
    l["6"] = l["3"] - l["5"]
    if l["6"] < 500:
        return l
    if prior_year_tax in (None, ""):
        if not prior_year_return_required:
            l["exception"] = "no 2024 return required"
            return l
        raise ValueError(f"{_P} line 7: enter the 2024 tax liability, or say no 2024 return was required.")
    l["7"] = _n("line 7", prior_year_tax)
    l["8"] = min(l["4"], l["7"])
    if l["5"] >= l["8"]:
        return l
    cols = "ABCD"
    if annualized_installments is not None:
        nine = _four("line 9", annualized_installments)
        l["annualized"] = True
    else:
        q = whole(l["8"] / 4)
        nine = [q, q, q, l["8"] - 3 * q]
    if withheld is not None:
        held = _four("line 10a", withheld)
        if sum(held, ZERO) != l["5"]:
            raise ValueError(f"{_P} line 10a: the withholding by due date should add up to line 5.")
    else:
        q = whole(l["5"] / 4)
        held = [q, q, q, l["5"] - 3 * q]
    paid = sorted(([_day("payment", p[0]), _n("payment", p[1])] for p in (list(x) for x in payments or ())), key=lambda p: p[0])
    total_paid = _n("payments", payments_total)
    if sum((a for _w, a in paid), ZERO) != total_paid:
        raise ValueError(f"{_P}: list every estimated and later tax payment with its date; they should add up to "
                         f"{total_paid} (Form 511 lines 22 and 23).")
    end = LAST if return_filed_on in (None, "") else min(LAST, _day("return filed on", return_filed_on))
    for when, _a in paid:
        if when > end:
            raise ValueError(f"{_P}: a payment falls after {end}, the end of the interest period.")
    for i, c in enumerate(cols):
        start = DUE[i - 1] if i else date(2025, 1, 1)
        l["9" + c], l["10a" + c] = nine[i], held[i]
        l["10b" + c] = sum((a for w, a in paid if (i == 0 or w > start) and w <= DUE[i]), ZERO)
        l["10c" + c] = l["10a" + c] + l["10b" + c]
    prev15 = prev16 = prev17 = ZERO
    for i, c in enumerate(cols):
        if i == 0:
            l["14" + c] = l["10c" + c]
        else:
            l["11" + c], l["13" + c] = prev17, prev15 + prev16
            l["12" + c] = l["10c" + c] + l["11" + c]
            l["14" + c] = max(l["12" + c] - l["13" + c], ZERO)
            l["15" + c] = l["13" + c] - l["12" + c] if not l["14" + c] else ZERO
        l["16" + c] = l["9" + c] - l["14" + c] if l["9" + c] >= l["14" + c] else ZERO
        l["17" + c] = l["14" + c] - l["9" + c] if l["14" + c] >= l["9" + c] else ZERO
        prev15, prev16, prev17 = l.get("15" + c, ZERO), l["16" + c], l["17" + c]
    # Part 3: every payment pays the earliest open balance on its own date (timely ones on the due date).
    events = [(DUE[i], 0, i, held[i]) for i in range(4)] + [(w, -1, None, a) for w, a in paid]
    events.sort(key=lambda e: (e[0], e[1]))
    open_q, credit, rows = [], ZERO, {c: [] for c in cols}
    for when, _order, i, amount in events:
        if i is not None:
            credit += amount
            take = min(credit, nine[i])
            credit -= take
            open_q.append([i, nine[i] - take, when])
            rows[cols[i]].append((when, nine[i] - take))
            continue
        for row in open_q:
            if not amount:
                break
            if row[1]:
                take = min(row[1], amount)
                row[1] -= take
                amount -= take
                rows[cols[row[0]]].append((when, row[1]))
        credit += amount
    total = ZERO
    for i, c in enumerate(cols):
        part, k = ZERO, 0
        seq = rows[c]
        for j, (when, balance) in enumerate(seq):
            if not balance:
                continue
            nxt = seq[j + 1][0] if j + 1 < len(seq) else end
            days = max((nxt - when).days, 0)
            k += 1
            interest = (balance * days * RATE / 365).quantize(CENT, rounding=ROUND_HALF_UP)
            l[f"part3_{c}_{k}"] = (when, balance, days, interest)
            part += interest
        l["18" + c] = part
        total += part
    l["19"] = l["penalty"] = whole(total)
    return l
