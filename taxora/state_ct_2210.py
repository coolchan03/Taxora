"""Connecticut 2025 Form CT-2210, underpayment of estimated income tax by individuals, trusts and estates (Parts 2-3, Schedule B).

Source (pinned in data/ct-2025-sources-sha256.json): ct-2210_1225.pdf (Rev. 12/25, the form, Schedules A and B and the
instructions).
  Part 2: 1 = the 2025 income tax (Form CT-1040 line 14, CT-1040NR/PY line 16, CT-1041 line 9); 2 = 90% of 1 (66 2/3%
  for a farmer or fisherman); 4 = 1 - 3 - 3a (under $1,000: no interest); 5 = the 2024 income tax (blank when the 2024
  return did not cover twelve months or, for Box E, the year had no Connecticut-sourced income); 6 = the smaller of 2
  and 5; 7 = 6 - 3 - 3a (zero or less: no interest).
  Part 3, columns A-D: 10 = 6 x .25, .50, .75, 1.00 (a farmer or fisherman with one installment: column D only;
  annualized amounts from Schedule A lines 22-25 when Box A applies); 11b = withholding x .25, .50, .75, 1.00 or the
  actual cumulative amounts (Box C); 12b = the PE Tax Credit the same way; 13 = 11b + 12b; 14 = 10 - 13, not below zero;
  15 = timely payments made on or before each due date, cumulative; 16 = 14 - 15, not below zero.
  Schedule B: 1% a month (a fraction counts as a whole month) on the underpayment, less the amounts paid in each month:
  Worksheet A two months (April 16 to June 15, 2025), B three, C four, D three (to April 15, 2026); 17 = each
  worksheet's total.
Readings: whole dollars on Parts 2 and 3 lines 1-16; Schedule B interest to the cent; the line 17 total to whole dollars
  (the returns take whole dollars); Worksheet D is skipped when the return is filed and paid in full by January 31, 2026
  (a farmer or fisherman: by March 1, 2026, with no interest at all).
Refused: Box F or G (no interest; the form stops there); four amounts needed where fewer were given.
Entered, not computed: lines 3, 3a, 5, the timely payments (line 15), the late payments in each Schedule B month,
  Schedule A (annualized) lines 22-25.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Connecticut CT-2210"
PERCENT = (Decimal("0.25"), Decimal("0.50"), Decimal("0.75"), Decimal("1.00"))
MONTHS = {"A": 2, "B": 3, "C": 4, "D": 3}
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


def _four(label, values):
    values = _columns(values)
    if len(values) != 4:
        raise ValueError(f"{_P} {label}: give four amounts, one for each column A-D.")
    return [_n(label, v) for v in values]


def compute_ct2210(*, line1, withholding="0", pe_credit="0", prior_year_tax=None, farmer=False, annualized_line10=None,
                   actual_withholding=None, timely_payments=(0, 0, 0, 0), late_payments=None, paid_by_january_31=False,
                   no_2024_liability=False):
    """timely_payments: line 15, the cumulative payments made on or before each due date (four amounts).
    late_payments: {"A": [2 amounts], "B": [3], "C": [4], "D": [3]}, paid in each month of Schedule B.
    actual_withholding: four cumulative amounts (Box C). annualized_line10: Schedule A lines 22-25 (Box A)."""
    require_state_package("CT")
    if no_2024_liability:
        raise ValueError(f"{_P} Box F or G: no interest is due; check the box and attach page 1 only.")
    l = {"1": _n("line 1", line1), "3": _n("line 3", withholding), "3a": _n("line 3a", pe_credit)}
    l["2"] = whole(l["1"] * 2 / 3) if farmer else whole(l["1"] * Decimal("0.90"))
    l["4"] = l["1"] - l["3"] - l["3a"]
    l["interest"] = ZERO
    if l["4"] < 1000:
        return l
    if prior_year_tax is None:
        l["6"] = l["2"]
    else:
        l["5"] = _n("line 5", prior_year_tax)
        l["6"] = min(l["2"], l["5"])
    l["7"] = l["6"] - l["3"] - l["3a"]
    if l["7"] <= 0:
        return l
    if farmer and paid_by_january_31:
        return l
    if annualized_line10 is not None:
        ten = _four("line 10 (Schedule A)", annualized_line10)
    elif farmer:
        ten = [ZERO, ZERO, ZERO, l["6"]]
    else:
        ten = [whole(l["6"] * p) for p in PERCENT]
    held = _four("line 11b", actual_withholding) if actual_withholding is not None else [whole(l["3"] * p) for p in PERCENT]
    pe = [whole(l["3a"] * p) for p in PERCENT]
    timely = _four("line 15", timely_payments)
    late = dict(late_payments or {})
    late = {str(k).upper(): v for k, v in late.items()}
    if set(late) - set(MONTHS):
        raise ValueError(f"{_P}: late payments are listed by worksheet A, B, C and D.")
    total = ZERO
    for i, col in enumerate("ABCD"):
        l["10" + col], l["11b" + col], l["12b" + col] = ten[i], held[i], pe[i]
        l["13" + col] = l["11b" + col] + l["12b" + col]
        l["14" + col] = max(l["10" + col] - l["13" + col], ZERO)
        l["15" + col] = timely[i]
        l["16" + col] = max(l["14" + col] - l["15" + col], ZERO)
        paid = late.get(col) or ()
        if isinstance(paid, dict):
            paid = [paid.get(str(m), "0") for m in range(1, MONTHS[col] + 1)]
        paid = list(paid)
        if len(paid) > MONTHS[col]:
            raise ValueError(f"{_P} Worksheet {col} has {MONTHS[col]} months of late payments.")
        paid = [_n(f"Worksheet {col} late payment", v) for v in paid] + [ZERO] * (MONTHS[col] - len(paid))
        interest, owed = ZERO, l["16" + col]
        if col == "D" and paid_by_january_31:
            owed = ZERO
        for month in range(MONTHS[col]):
            cents = (owed * Decimal("0.01")).quantize(CENT, rounding=ROUND_HALF_UP)
            l[f"B{col}{month + 1}"] = cents
            interest += cents
            owed = max(owed - paid[month], ZERO)
        l["17" + col] = interest
        total += interest
    l["17"] = l["interest"] = whole(total)
    return l
