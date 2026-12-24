"""District of Columbia 2025 Form D-2210, underpayment of estimated income tax by individuals.

Source (pinned in data/dc-2025-sources-sha256.json): the 2025 D-40 booklet (2025_D40_Book_082026_v1.pdf), which carries
the D-2210 (revised 05/2025) and its instructions.
  1 = 2025 D-40 line 24 minus line 30; 2 = 90% of 1; 3 = 2024 D-40 line 24 minus line 30; 4 = 110% of 3 (only for a DC
  resident all of 2024); 5 = the lesser of 2 and 4 (2 alone with no 2024 DC return); 6 = 25% of 5; 7 = 6 in each period,
  running totals (or line 5 times each period's share of the year's income, the annualized income method); 8 = DC
  withholding and estimated tax paid, running totals; 9 = 7 - 8 (nothing when 8 is more); 10 = the factors .0175,
  .0265, .0351 and .0259; 11 = 9 x 10; 12 = all of 11, to D-40 line 40.
  No interest when: the 2024 tax was $0 for a DC resident all 12 months; the 2025 tax less withholding and estimated
  payments is under $100; withholding and estimates are at least 110% of the 2024 tax (resident all of 2024) or 90% of
  the 2025 tax; or the tax still due after all credits, estimates and withholding is under 10% of the year's tax.
Readings: lines 1-9 in whole dollars; line 11 to the cent; line 12 rounded to the dollar like the D-40's other lines;
  withholding counts in equal parts in each period unless given by period.
Entered, not computed: the 2024 tax, estimated payments by period and the annualized amounts.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount as _amount, whole

_P = "District of Columbia D-2210"


def _whole(state, label, value):
    """Whole dollars; a figure passed from the D-40 may carry any number of decimals."""
    if isinstance(value, Decimal):
        value = str(whole(value))
    return _amount(state, label, value)
FACTORS = (Decimal("0.0175"), Decimal("0.0265"), Decimal("0.0351"), Decimal("0.0259"))
CENT = Decimal("0.01")


def _four(label, values):
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
        if set(keys) - set("abcd"):
            raise ValueError(f"{_P} {label}: give the periods as a, b, c and d.")
        values = [keys.get(c, "0") for c in "abcd"]
    values = list(values)
    if len(values) != 4:
        raise ValueError(f"{_P} {label}: give four amounts, one per period.")
    return [_whole(_P, label, v or "0") for v in values]


def compute_d2210(*, line1, withholding="0", estimated_payments_total="0", prior_year_tax=None,
                  resident_all_of_2024=True, estimated_payments=None, withheld=None, annualized_amounts=None):
    """estimated_payments and withheld: four amounts paid in each period (not running totals); annualized_amounts: four
    line 7 running totals from the annualized income method."""
    require_state_package("DC")
    l = {"1": max(ZERO, _whole(_P, "line 1", line1))}
    l["12"] = l["penalty"] = ZERO
    held_total = _whole(_P, "withholding", withholding)
    est_total = _whole(_P, "estimated payments", estimated_payments_total)
    paid = held_total + est_total
    l["2"] = whole(l["1"] * Decimal("0.90"))
    if prior_year_tax not in (None, "") and resident_all_of_2024:
        l["3"] = _whole(_P, "line 3", prior_year_tax)
        if not l["3"]:
            l["exception"] = "no 2024 DC tax"
            return l
        l["4"] = whole(l["3"] * Decimal("1.10"))
        l["5"] = min(l["2"], l["4"])
    else:
        if prior_year_tax not in (None, ""):
            l["3"] = _whole(_P, "line 3", prior_year_tax)
        l["5"] = l["2"]
    due = l["1"] - paid
    if due < 100:
        l["exception"] = "less than $100 due"
        return l
    if due < l["1"] * Decimal("0.10"):
        l["exception"] = "less than 10% due"
        return l
    if paid >= l["5"]:
        l["exception"] = "paid the required amount"
        return l
    l["6"] = whole(l["5"] * Decimal("0.25"))
    if annualized_amounts is not None:
        seven = _four("line 7 annualized", annualized_amounts)
        if any(b < a for a, b in zip(seven, seven[1:])) or seven[3] > l["5"]:
            raise ValueError(f"{_P} line 7: the annualized amounts are running totals, up to line 5.")
        l["annualized"] = True
    else:
        seven = [l["6"] * k for k in (1, 2, 3)] + [l["5"]]
    if estimated_payments is not None:
        est = _four("estimated payments", estimated_payments)
    elif est_total:
        raise ValueError(f"{_P} line 8: give the estimated payments made in each period.")
    else:
        est = [ZERO] * 4
    if sum(est, ZERO) != est_total:
        raise ValueError(f"{_P} line 8: the estimated payments by period should add up to D-40 line 32.")
    if withheld is not None:
        held = _four("withholding", withheld)
        if sum(held, ZERO) != held_total:
            raise ValueError(f"{_P} line 8: the withholding by period should add up to D-40 line 31.")
    else:
        q = whole(held_total / 4)
        held = [q, q, q, held_total - 3 * q]
    running, total = ZERO, ZERO
    for i, c in enumerate("abcd"):
        running += est[i] + held[i]
        l["7" + c], l["8" + c] = seven[i], running
        l["9" + c] = max(ZERO, seven[i] - running)
        l["10" + c] = FACTORS[i]
        l["11" + c] = (l["9" + c] * FACTORS[i]).quantize(CENT, rounding=ROUND_HALF_UP)
        total += l["11" + c]
    l["12"] = l["penalty"] = whole(total)
    return l
