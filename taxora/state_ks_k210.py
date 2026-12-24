"""Kansas 2025 Schedule K-210, underpayment of estimated tax (individual income tax), Parts I and II.

Sources (pinned in data/ks-2025-sources-sha256.json): k-21025.pdf (the 2025 schedule with its instructions).
  1 = 2025 K-40 line 18; 2 = 90% of 1 (66 2/3% for farmers and fishers); 3 = the 2024 tax (2024 K-40 line 19; 0 with
  no 2024 return or a zero balance); 4 = 2025 Kansas withholding. Columns through April 15, June 15 and September 15,
  2025 and January 15, 2026: 5 = 25%, 50%, 75%, 100% of 4 (or the amounts withheld by then); 6 = cumulative timely
  estimated payments; 7 = 25%-100% of the K-120S credit (K-40 line 25); 8 = 5 + 6 + 7; exception 1, 9 = 25%-100% of
  the lesser of 2 and 3; exception 2, 10a = 22.5%, 45%, 67.5%, 90% of the tax on annualized income (10b, farmers and
  fishers: 66.66% in the last column); 11 = the lesser applicable exception less 8; 13 = days from each due date to the
  next due date or December 31, 2025 (61, 92, 107); 14 = days in 2026 (15 for the September column, January 15 to the
  date paid or April 15, 2026 for the last); 15 = 13 x 9% / 365 x 11; 16 = 14 x 8% / 365 x 11; 18 = all of 17, to K-40
  line 31. A late payment ends its column's days on the date paid (the instructions' example: June 15 to June 28 is 13
  days). No payment is required for the January 15 column when the K-40 is filed and paid in full by January 31, 2026;
  a farmer or fisher who files and pays by March 1, 2026 is exempt.
Readings: whole dollars throughout, lines 15 and 16 rounded by column (as the standalone K-210 sheet in
  state_ks_homestead does for timely payers, with the same results); the shortfall is followed day by
  day (the precomputed days when every payment is timely), so a payment counts from the day after it is made; the
  printed due dates are used.
Refused: fiscal years.
Entered, not computed: the 2024 tax, timely estimated payments by column, withholding actually withheld, later
  payments and the annualized taxes.
"""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Kansas Schedule K-210"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST, YEAR_END = date(2026, 4, 15), date(2025, 12, 31)
RATE_2025, RATE_2026 = Decimal("0.09"), Decimal("0.08")
COLS = "abcd"
CUM = (Decimal("0.25"), Decimal("0.50"), Decimal("0.75"), Decimal(1))
ANNUAL = (Decimal("0.225"), Decimal("0.45"), Decimal("0.675"), Decimal("0.90"))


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


def compute_k210(*, line1, withholding="0", k120s_credit="0", prior_year_tax="0", farmer=False,
                 farmer_paid_by_march_1=False, paid_by_january_31=False, estimated_payments=None, withheld=None,
                 later_payments=None, annualized_tax=None, balance_paid_on=None):
    """estimated_payments: four amounts paid on time for each installment; withheld: four amounts withheld in each period
    (optional); later_payments: [[date, amount], ...] made after the due date they were for; annualized_tax: four
    amounts (the tax on annualized income; a farmer or fisher gives only the last); balance_paid_on: the date the whole
    remaining balance was paid (the standalone sheet's days from January 15)."""
    require_state_package("KS")
    l = {"1": _n("line 1", line1), "4": _n("line 4", withholding), "3": _n("line 3", prior_year_tax)}
    l["2"] = whole(l["1"] * (Decimal(2) / 3 if farmer else Decimal("0.90")))
    l["18"] = l["penalty"] = ZERO
    if farmer and farmer_paid_by_march_1:
        l["exception"] = "Exempt - farmer/fisher"
        return l
    credit = _n("K-120S credit", k120s_credit)
    if l["1"] - l["4"] - credit < 500:
        l["exception"] = "tax due after withholding and credits is under $500"
        return l
    if withheld is not None:
        held = _four("line 5", withheld)
        if sum(held, ZERO) != l["4"]:
            raise ValueError(f"{_P}: the withholding by period should add up to line 4.")
        five = [sum(held[:i + 1], ZERO) for i in range(4)]
    else:
        five = [whole(l["4"] * p) for p in CUM]
    estimates = _four("line 6", estimated_payments or (0, 0, 0, 0))
    seven = [whole(credit * p) for p in CUM]
    for i, c in enumerate(COLS):
        l["5" + c], l["6" + c], l["7" + c] = five[i], sum(estimates[:i + 1], ZERO), seven[i]
        l["8" + c] = l["5" + c] + l["6" + c] + l["7" + c]
    lesser = min(l["2"], l["3"])
    nine = [whole(lesser * p) for p in CUM]
    tests = {"9": nine}
    if annualized_tax is not None:
        taxes = _four("exception 2 tax", annualized_tax)
        if farmer:
            tests["10b"] = [ZERO, ZERO, ZERO, whole(taxes[3] * Decimal("0.6666"))]
        else:
            tests["10a"] = [whole(t * p) for t, p in zip(taxes, ANNUAL)]
    for line, values in tests.items():
        for i, v in enumerate(values):
            l[line + COLS[i]] = v
    required = [min(values[i] for values in tests.values()) for i in range(4)]
    if paid_by_january_31:
        required[3] = required[2]
    for i, c in enumerate(COLS):
        l["11" + c] = max(required[i] - l["8" + c], ZERO)
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in later_payments or ())), key=lambda p: p[0])
    for when, _amount in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    # Lines 13-17, day by day: the shortfall on a day is the required amount due before it less what was paid before it.
    increments = [l["8a"]] + [l["8" + COLS[i]] - l["8" + COLS[i - 1]] for i in range(1, 4)]
    total, day = ZERO, DUE[0] + timedelta(days=1)
    for i, c in enumerate(COLS):
        end = DUE[i + 1] if i < 3 else LAST
        days13 = days14 = 0
        fifteen = sixteen = ZERO
        while day <= end:
            due = required[[k for k in range(4) if DUE[k] < day][-1]]
            paid = sum(increments[k] for k in range(4) if DUE[k] < day) + sum((a for w, a in later if w < day), ZERO)
            short = due - paid
            if balance_paid_on is not None and day > _day("balance paid on", balance_paid_on):
                short = ZERO
            if short > 0:
                if day <= YEAR_END:
                    days13 += 1
                    fifteen += short * RATE_2025 / 365
                else:
                    days14 += 1
                    sixteen += short * RATE_2026 / 365
            day += timedelta(days=1)
        if i < 3:
            l["13" + c] = days13
        if i >= 2:
            l["14" + c] = days14
        l["15" + c] = fifteen.quantize(Decimal(1), rounding=ROUND_HALF_UP)
        l["16" + c] = sixteen.quantize(Decimal(1), rounding=ROUND_HALF_UP)
        l["17" + c] = l["15" + c] + l["16" + c]
        total += l["17" + c]
    l["18"] = l["penalty"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return l
