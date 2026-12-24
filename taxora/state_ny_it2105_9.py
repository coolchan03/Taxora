"""New York 2025 Form IT-2105.9, underpayment of estimated tax by individuals and fiduciaries (Parts 1-3).

Sources (pinned in data/ny-2025-sources-sha256.json): it2105_9_2025_fill_in.pdf (the form) and it2105_9i_2025.pdf
(IT-2105.9-I, with the rate of 9.5% for every 2025 period and the Schedule B examples).
  Part 1: 1 = total tax less sales or use tax and voluntary contributions (IT-201 line 61 - 59 - 60); 11 = 2 to 10
  (refundable credits, the STAR credit received on 7a); 12 = 1 - 11; 13 = 90% of 12; 14 = withholding; 15 = 12 - 14 (no
  penalty under $300 for each of New York State, New York City and Yonkers tax the filer is subject to); 16 = the 2024
  tax less its credits, x 110% when the 2024 New York AGI was more than $150,000 ($75,000 married filing separately for
  2025), left out with no 2024 return or a short year; 17 = the smaller of 13 and 16 (no penalty when 14 is not less).
  Part 2, short method: 20 = 18 + 19; 21 = 17 - 20; 22 = 21 x .06313; 23 = 21 x days paid before April 15, 2026 x
  .00026; 24 = 22 - 23.
  Part 3, Schedule A, columns A-D due 4/15/25, 6/15/25, 9/15/25, 1/15/26: 25 = 17 / 4; 26 = estimated tax paid in the
  period plus a quarter of the withholding; 27 = 29 before; 28 = 26 + an overpayment or - an underpayment (column A:
  26); 29 = 25 - 28 (underpayment) or 28 - 25 (overpayment). Schedule B: each line 30 underpayment x the factor for its
  own penalty period, to the next due date (A .01587, B .02394, C .02784 + .00389, D .02341); a payment made within the
  period pays the underpayment first, with a factor for its days; 39 = 32 + 34 + 36 + 38.
Readings: whole dollars; the factor for a part period carries days / 365 to four decimals and the factor to five, without
  rounding, as the instructions say; each column's penalty is the sum of its parts rounded to whole dollars (Example 3:
  8.55 + 31.74, "enter $40").
Refused: the annualized income installment worksheets (their line 25 amounts are entered as annualized_line25); both
  methods at once; a payment dated after April 15, 2026.
Entered, not computed: the STAR credit, the 2024 tax and credits, estimated payments with their dates, withholding
  actually withheld per period.
"""
from datetime import date
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "New York IT-2105.9"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST, YEAR_END = date(2026, 4, 15), date(2025, 12, 31)
END = (DUE[1], DUE[2], DUE[3], LAST)
RATE = Decimal("0.095")
FULL = {0: Decimal("0.01587"), 1: Decimal("0.02394"), 2: Decimal("0.03173"), 3: Decimal("0.02341")}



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


def factor(days):
    """days / 365 to four decimals, times 9.5% to five decimals, neither rounded."""
    require_state_package("NY")
    part = (Decimal(days) / 365).quantize(Decimal("0.0001"), rounding=ROUND_DOWN)
    return (part * RATE).quantize(Decimal("0.00001"), rounding=ROUND_DOWN)


def _part_factor(i, paid):
    """The factor from column i's due date to `paid` (within its own penalty period)."""
    if i == 2 and paid > YEAR_END:
        return Decimal("0.02784") + factor((paid - YEAR_END).days)
    return factor((paid - DUE[i]).days)


def compute_it2105_9(*, line1, refundable_credits="0", star_credit="0", withholding="0", prior_year_tax=None,
                     prior_agi_over_limit=False, taxes_subject_to=1, short_method=None, regular_method=None):
    """short_method: {"estimated_payments", "days_paid_early"}. regular_method: {"payments": [[date, amount], ...] (all
    2025 estimated tax payments, with their dates), "withheld": four amounts (optional), "annualized_line25": four
    amounts (optional)}."""
    require_state_package("NY")
    if short_method is not None and regular_method is not None:
        raise ValueError(f"{_P}: use the short method or the regular method, not both.")
    l = {"1": _n("line 1", line1), "7a": _n("line 7a", star_credit), "14": _n("line 14", withholding)}
    l["11"] = _n("lines 2-10", refundable_credits) + l["7a"]
    l["12"] = l["1"] - l["11"]
    l["13"] = whole(l["12"] * Decimal("0.90"))
    l["15"] = l["12"] - l["14"]
    l["penalty"] = ZERO
    if l["15"] < 300 * int(taxes_subject_to):
        return l
    if prior_year_tax is None:
        l["17"] = l["13"]
    else:
        l["16"] = whole(_n("line 16", prior_year_tax) * (Decimal("1.10") if prior_agi_over_limit else 1))
        l["17"] = min(l["13"], l["16"])
    if l["14"] >= l["17"]:
        return l
    if short_method is not None:
        s = dict(short_method)
        if set(s) - {"estimated_payments", "days_paid_early"}:
            raise ValueError(f"{_P} short method takes estimated_payments and days_paid_early.")
        l["18"], l["19"] = l["14"], _n("line 19", s.get("estimated_payments"))
        l["20"] = l["18"] + l["19"]
        l["21"] = l["17"] - l["20"]
        if l["21"] <= 0:
            return l
        l["22"] = whole(l["21"] * Decimal("0.06313"))
        l["23"] = whole(l["21"] * int(_n("line 23 days", s.get("days_paid_early"))) * Decimal("0.00026"))
        l["24"] = l["penalty"] = max(l["22"] - l["23"], ZERO)
        return l
    r = dict(regular_method or {})
    if set(r) - {"payments", "withheld", "annualized_line25"}:
        raise ValueError(f"{_P} regular method takes payments, withheld and annualized_line25.")

    def four(label, values):
        values = _columns(values)
        if len(values) != 4:
            raise ValueError(f"{_P} {label}: give four amounts, one per column.")
        return [_n(label, v) for v in values]
    twenty_five = four("line 25 (annualized)", r["annualized_line25"]) if r.get("annualized_line25") is not None \
        else [whole(l["17"] / 4)] * 4
    held = four("withholding", r["withheld"]) if r.get("withheld") is not None else [whole(l["14"] / 4)] * 4
    payments = sorted(([_day("payment", p[0]), _n("payment", p[1] if len(p) > 1 else "0")]
                       for p in (list(x) for x in r.get("payments") or ())), key=lambda p: p[0])
    within = {i: [] for i in range(4)}           # Tables 1-4: payments after each due date through the next
    paid_by = [ZERO] * 4
    for when, amount in payments:
        if when > LAST:
            raise ValueError(f"{_P}: a 2025 estimated payment is made by {LAST}.")
        col = next((i for i in range(4) if when <= DUE[i]), None)
        if col is not None:
            paid_by[col] += amount
        last = next(i for i in range(3, -1, -1) if when > DUE[i]) if when > DUE[0] else None
        if last is not None:
            within[last].append((when, amount))
    before = ZERO                               # + overpayment, - underpayment
    total = ZERO
    for i, c in enumerate("ABCD"):
        l["25" + c], l["26" + c] = twenty_five[i], paid_by[i] + held[i]
        if i:
            l["27" + c] = before
        l["28" + c] = l["26" + c] + (before if i else ZERO)
        if l["25" + c] > l["28" + c]:
            l["29" + c] = l["30" + c] = l["25" + c] - l["28" + c]
            before = -l["29" + c]
        else:
            l["29" + c], l["30" + c] = l["28" + c] - l["25" + c], ZERO
            before = l["29" + c]
        left, penalty = l["30" + c], Decimal(0)
        for k, (when, amount) in enumerate(within[i], 1):
            if not left:
                break
            take = min(left, amount)
            l[f"B{c}_{k}_factor"] = f = _part_factor(i, when)
            penalty += take * f
            left -= take
        if left:
            l[f"B{c}_rest_factor"] = FULL[i]
            penalty += left * FULL[i]
        l["B" + c] = penalty.quantize(Decimal(1), rounding=ROUND_HALF_UP)
        total += l["B" + c]
    l["32"], l["34"], l["36"], l["38"] = l["BA"], l["BB"], l["BC"], l["BD"]
    l["39"] = l["penalty"] = total
    return l
