"""Colorado 2025 Form DR 0204, penalty for underpayment of individual estimated tax (Parts 1-4).

Sources (pinned in data/co-2025-sources-sha256.json): DR0204_2025.pdf (DR 0204, 09/25/25, with its instructions) and
Individual_Income_Tax_Guide_January_2026.pdf (Part 6, estimated tax payments: the 2025 and 2026 rates, withholding
allocated 25% to each quarter, later payments credited first to the amount due).
  Part 1: exception 1, a farmer or fisherman who files and pays in full by March 1 (no penalty; one who does not
  checks the box); exception 2: 3 = 1 - 2(c), where 2(c) = the $1,000 statutory exemption + Colorado tax withheld
  (zero: no penalty).
  Part 2: 4(b) = 70% of 4(a) (50% with the farmer box); 5(c) = 5(a) + 5(b), where 5(b) = 10% of 5(a) when the 2024
  federal AGI was more than $150,000 ($75,000 separate) and 0 with the farmer box; 6 = the smaller of 4(b) and 5(c)
  (4(b) alone with no 12-month 2024 Colorado return).
  Part 3, columns due April 15, June 15 and September 15, 2025 and January 15, 2026: 7 = 6 / 4 (the farmer box: all
  of 6 in the January 15 column; or Part 4 line 26); 8 = estimated tax paid; 9 = withholding (25% each, or the
  actual amounts); 10 = the previous column's overpayment; 11 = 8 + 9 + 10; 12 = 7 - 11, or the overpayment
  11 - 7; 13 = the date paid or December 31, if earlier; 14 = days from the due date to 13; 15 = 12 x 12% x 14 / 365;
  16 = the date paid or April 15, if earlier; 17 = days from December 31 or the due date, if later, to 16;
  18 = 12 x 11% x 17 / 365; 19 = all of 15 and 18, to DR 0104 line 46.
  No penalty in the January 15 column when the return is filed and the tax paid by January 31, 2026, and none at all
  for a full-year 2024 resident with no 2024 net Colorado tax liability.
  Part 4: 23 = 21 x 4, 2.4, 1.5, 1; 24 = 23 x 4.4%; 26 = 24 x 17.5%, 35%, 52.5%, 70% less the earlier columns' 26.
Readings: whole dollars on Parts 1, 2 and 4 and on lines 7-12 and 19; lines 15 and 18 to the cent for each part of an
  underpayment; every payment (each column's payments on its due date, a later payment on its own date) pays the
  earliest underpayment still open; the sales tax refund (TABOR) credit is spread 25% to each quarter with the
  withholding and counts with it in exception 2, as the guide says.
Refused: a Part 4 column whose line 26 would be negative; a later payment after April 15, 2026; fiscal years.
Entered, not computed: the 2024 tax and AGI test, estimated tax paid by each due date, withholding actually withheld,
  later payments and Part 4 line 21.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Colorado DR 0204"
DUE = (date(2025, 4, 15), date(2025, 6, 16), date(2025, 9, 15), date(2026, 1, 15))
YEAR_END, LAST = date(2025, 12, 31), date(2026, 4, 15)
RATE_2025, RATE_2026, CENT = Decimal("0.12"), Decimal("0.11"), Decimal("0.01")
COLS = "abcd"
FACTORS = (Decimal(4), Decimal("2.4"), Decimal("1.5"), Decimal(1))
PERCENT = (Decimal("0.175"), Decimal("0.35"), Decimal("0.525"), Decimal("0.70"))


def _columns(values):
    """Four column amounts: a list, or {"a": .., "d": ..} as the state screen gives them (blank columns left out)."""
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
        if set(keys) - set(COLS):
            raise ValueError(f"{_P}: give the columns as a, b, c and d.")
        return [keys.get(c, "0") for c in COLS]
    return list(values)


def _n(label, v):
    return nonneg(_P, label, "0" if v in (None, "") else str(v))


def _four(label, values):
    values = _columns(values)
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


def annualize(line21):
    """Part 4, lines 21-26, by column."""
    require_state_package("CO")
    l, earlier = {}, ZERO
    for i, (c, v) in enumerate(zip(COLS, _four("line 21", line21))):
        l["21" + c] = v
        l["23" + c] = whole(v * FACTORS[i])
        l["24" + c] = whole(l["23" + c] * Decimal("0.044"))
        l["26" + c] = whole(l["24" + c] * PERCENT[i]) - earlier
        if l["26" + c] < 0:
            raise ValueError(f"{_P} Part 4 line 26 column {c} would be negative; review line 21.")
        earlier += l["26" + c]
    return l


def compute_dr0204(*, line1, withholding="0", sales_tax_refund="0", prior_year_tax=None, prior_agi_over_limit=False,
                   farmer=False, farmer_filed_by_march_1=False, no_2024_liability=False, paid_by_january_31=False,
                   estimated_payments=None, withheld=None, later_payments=None, annualized_line21=None):
    """estimated_payments: four amounts paid by each due date; withheld: four amounts actually withheld (optional);
    later_payments: [[date, amount], ...] paid after a due date; annualized_line21: Part 4 line 21 by column."""
    require_state_package("CO")
    l = {"1": _n("line 1", line1), "2a": Decimal(1000), "2b": _n("line 2(b)", withholding)}
    refund = _n("sales tax refund", sales_tax_refund)
    l["2c"] = l["2a"] + l["2b"]
    l["3"] = max(l["1"] - l["2c"] - refund, ZERO)
    l["19"] = l["penalty"] = ZERO
    if farmer and farmer_filed_by_march_1:
        l["exception"] = "exception 1: farmer or fisherman who filed and paid in full by March 1"
        return l
    if not l["3"]:
        l["exception"] = "exception 2: tax less the $1,000 exemption and withholding is zero"
        return l
    if no_2024_liability:
        l["exception"] = "no 2024 net Colorado tax liability for a full-year resident"
        return l
    l["4a"] = l["1"]
    l["4b"] = whole(l["4a"] * (Decimal("0.50") if farmer else Decimal("0.70")))
    if prior_year_tax is not None and str(prior_year_tax) != "":
        l["5a"] = _n("line 5(a)", prior_year_tax)
        l["5b"] = whole(l["5a"] * Decimal("0.10")) if prior_agi_over_limit and not farmer else ZERO
        l["5c"] = l["5a"] + l["5b"]
        l["6"] = min(l["4b"], l["5c"])
    else:
        l["6"] = l["4b"]
    if annualized_line21 is not None:
        part4 = l["part4"] = annualize(annualized_line21)
        seven = [part4["26" + c] for c in COLS]
    elif farmer:
        seven = [ZERO, ZERO, ZERO, l["6"]]
    else:
        q = whole(l["6"] / 4)
        seven = [q, q, q, l["6"] - 3 * q]
    estimates = _four("line 8", estimated_payments or (0, 0, 0, 0))
    if withheld is not None:
        held = _four("line 9", withheld)
        if sum(held, ZERO) != l["2b"]:
            raise ValueError(f"{_P}: the withholding by column should add up to line 2(b).")
    else:
        q = whole(l["2b"] / 4)
        held = [q, q, q, l["2b"] - 3 * q]
    q = whole(refund / 4)
    held = [h + r for h, r in zip(held, (q, q, q, refund - 3 * q))]
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in later_payments or ())), key=lambda p: p[0])
    for when, _amount in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    prev = ZERO
    for i, c in enumerate(COLS):
        l["7" + c], l["8" + c], l["9" + c], l["10" + c] = seven[i], estimates[i], held[i], prev
        l["11" + c] = l["8" + c] + l["9" + c] + l["10" + c]
        l["12" + c] = l["7" + c] - l["11" + c]
        prev = -l["12" + c] if l["12" + c] < 0 else ZERO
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
            covered = min(credit, seven[i])
            credit -= covered
            if seven[i] - covered:
                open_under.append([i, seven[i] - covered])
    for row in open_under:
        if row[1]:
            pieces[COLS[row[0]]].append((LAST, row[1]))
    total = ZERO
    for i, c in enumerate(COLS):
        fifteen = eighteen = ZERO
        if not (c == "d" and paid_by_january_31):
            for k, (when, amount) in enumerate(pieces[c], 1):
                l[f"12{c}_{k}"] = amount
                if DUE[i] < YEAR_END:
                    l[f"13{c}_{k}"] = min(when, YEAR_END)
                    l[f"14{c}_{k}"] = max((l[f"13{c}_{k}"] - DUE[i]).days, 0)
                    fifteen += amount * RATE_2025 * l[f"14{c}_{k}"] / 365
                l[f"16{c}_{k}"] = min(when, LAST)
                l[f"17{c}_{k}"] = max((l[f"16{c}_{k}"] - max(YEAR_END, DUE[i])).days, 0)
                eighteen += amount * RATE_2026 * l[f"17{c}_{k}"] / 365
        if c != "d":
            l["15" + c] = fifteen.quantize(CENT, rounding=ROUND_HALF_UP)
        l["18" + c] = eighteen.quantize(CENT, rounding=ROUND_HALF_UP)
        total += l.get("15" + c, ZERO) + l["18" + c]
    l["19"] = l["penalty"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return l
