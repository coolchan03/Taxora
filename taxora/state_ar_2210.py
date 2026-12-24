"""Arkansas 2025 Form AR2210, individual and fiduciary penalty for underpayment of estimated tax (Parts II-III).

Sources (pinned in data/ar-2025-sources-sha256.json): 2025_AR2210_Penalty_for_Underpayment_of_EstimatedTax_1.pdf (the form)
and 2025_AR2210_Instructions.pdf (its exceptions and the worked example).
  Part II: 1 = 2025 net tax (AR1000F line 38, AR1000NR line 38D, AR1002F line 26B, AR1002NR line 26F); 2 = 90% of 1;
  3 = Arkansas tax withheld (AR1000F/NR lines 39A + 39B, AR1002F/NR line 27); 4 = 1 - 3 ($1,000 or less: no penalty);
  5 = 2024 net tax; 6 = the smaller of 2 and 5 (no penalty when not more than 3).
  Part III, columns A-D due 4-15-2025, 6-15-2025, 9-15-2025 and 1-15-2026: 7 = 25% of 6; 8 = 25% of 3 ("deemed to have
  been paid in four equal payments"), plus estimated tax paid for the period; 9 = line 14 of the column before;
  10 = 8 + 9; 11 = 10 - the line 13 before, not below zero (column A: line 8); 12 = the line 13 before - 10 when 11 is
  zero; 13 = 7 - 11 + 12 when 7 is not less than 11; 14 = 11 - 7 when more; 15 = days from the due date to the date
  line 13 was paid, or 4-15-2026; 16 = 13 x 15 / 365 x 10%; 17 = A to D of 16.
Readings: whole dollars; line 8 adds the estimated tax paid for each period to the withholding share, as the line's title
  ("Estimated tax paid and tax withheld") and the instructions' example (line 3 "Payments") show; when a line 13
  underpayment was paid in parts on different dates, each part is figured and rounded on its own, as in the example;
  unless other dates are given, a column A-C underpayment counts as paid on the next due date, because what the next
  installment does not cover is carried into that column's line 12 and keeps its penalty there (this gives the
  instructions' example total of $67).
Refused: an exception (1-5) together with the computation (enter the exception number on the return instead); Form
  AR2210A (exception 6: its penalty is entered); a payment date before the due date or after 4-15-2026; parts paid that
  total more than line 13.
Entered, not computed: the 2024 net tax, estimated tax paid for each period, the dates line 13 was paid.
"""
from datetime import date
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Arkansas AR2210"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
LAST = date(2026, 4, 15)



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


def compute_ar2210(*, line1, line3="0", prior_year_tax=None, estimated_payments=(0, 0, 0, 0), paid=None):
    """paid: {"A": [[date, amount], ...], ...}, the dates each column's line 13 was paid (the last part may leave out its
    amount, or give 0). What is not listed counts as paid on the next due date (columns A-C) or 4-15-2026 (column D)."""
    require_state_package("AR")
    l = {"1": _n("line 1", line1), "3": _n("line 3", line3)}
    l["2"] = whole(l["1"] * Decimal("0.90"))
    l["4"] = l["1"] - l["3"]
    l["penalty"] = ZERO
    if prior_year_tax is None:
        l["6"] = l["2"]
    else:
        l["5"] = _n("line 5", prior_year_tax)
        l["6"] = min(l["2"], l["5"])
    if l["4"] <= 1000 or l["6"] <= l["3"]:
        return l
    estimates = _columns(estimated_payments)
    if len(estimates) != 4:
        raise ValueError(f"{_P}: give four estimated payment amounts, one per column.")
    paid = {str(k).upper(): v for k, v in dict(paid or {}).items()}
    if set(paid) - set("ABCD"):
        raise ValueError(f"{_P}: payment dates are listed by column A, B, C and D.")
    before13, before14, total = ZERO, ZERO, ZERO
    for i, col in enumerate("ABCD"):
        l["7" + col] = whole(l["6"] * Decimal("0.25"))
        l["8" + col] = whole(l["3"] * Decimal("0.25")) + _n(f"line 8 column {col} estimated tax", estimates[i])
        l["9" + col] = before14
        l["10" + col] = l["8" + col] + l["9" + col]
        l["11" + col] = l["8" + col] if col == "A" else max(l["10" + col] - before13, ZERO)
        l["12" + col] = before13 - l["10" + col] if col != "A" and l["11" + col] == 0 else ZERO
        if l["7" + col] >= l["11" + col]:
            l["13" + col], l["14" + col] = l["7" + col] - l["11" + col] + l["12" + col], ZERO
        else:
            l["13" + col], l["14" + col] = ZERO, l["11" + col] - l["7" + col]
        before13, before14 = l["13" + col], l["14" + col]
        if not l["13" + col]:
            continue
        left, pieces = l["13" + col], []
        for part in paid.get(col) or ():
            part = list(part)
            when = _day(f"line 15 column {col}", part[0])
            amount = _n(f"line 15 column {col} amount", part[1] if len(part) > 1 else "0") or left
            pieces.append((when, amount))
            left -= amount
        if left < 0:
            raise ValueError(f"{_P} column {col}: the parts paid total more than line 13.")
        if left:
            pieces.append((DUE[i + 1] if i < 3 else LAST, left))
        penalty = ZERO
        for k, (when, amount) in enumerate(pieces, 1):
            if when < DUE[i] or when > LAST:
                raise ValueError(f"{_P} line 15 column {col}: the date is from {DUE[i]} to {LAST}.")
            days = (when - DUE[i]).days
            l[f"15{col}_{k}"], l[f"16{col}_{k}"] = days, whole(amount * days / 365 * Decimal("0.10"))
            penalty += l[f"16{col}_{k}"]
        l["16" + col] = penalty
        total += penalty
    l["17"] = l["penalty"] = total
    return l
