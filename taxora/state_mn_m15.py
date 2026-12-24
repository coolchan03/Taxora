"""Minnesota 2025 Schedule M15, underpayment of estimated income tax for individuals (Form M1 line 27).

Source (pinned in data/mn-2025-sources-sha256.json): m15-25.pdf (the schedule with its instructions).
  1 = Form M1 line 17; 2 = Form M1 lines 20 + 22; 3 = 1 - 2 (under $500: no penalty); 4 = 90% of 1 (66.7% for farmers
  and commercial fishermen); 5 = 2024 Form M1 line 17, x 110% when 2024 federal AGI was more than $150,000 (skipped when
  no full-year 2024 return was filed); 6 = the smaller of 4 and 5 (no penalty when not more than 2).
  Optional short method: 8 = 2 + 7; 9 = 6 - 8; 10 = 2% of 9; 11 = 9 x days paid before April 15, 2026 x .000192;
  12 = 10 - 11.
  Regular method, columns A-D due April 15, June 16 and Sept. 15, 2025 and Jan. 15, 2026: 13 = 25% of 6 (a farmer or
  fisherman puts all of line 6 in column D); 14 = the credits for the period plus the overpayment carried from the column
  before; 15 = 14 - 13 when more, first applied to earlier underpayments; 16 = 13 - 14 when more; 18 = days from the due
  date to the date on line 17; 19 = 18 / 365; 20 = 19 x 7%; 21 = 20 x 16; 22 = A to D of 21.
Readings: whole dollars at lines 3-12, 16 and 21; lines 19 and 20 are not rounded (the form gives no places); an
  overpayment first makes up earlier underpayments still open before it is carried to the next column.
Refused: the annualized income installment worksheet (its line 13 amounts are entered instead, as annualized_line13);
  a line 17 date before the column's due date or after April 15, 2026; both methods at once.
Entered, not computed: 2024 tax, the line 14 credits for each period, the line 17 dates, the days paid early (line 11).
"""
from datetime import date
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Minnesota Schedule M15"
DUE = (date(2025, 4, 15), date(2025, 6, 16), date(2025, 9, 15), date(2026, 1, 15))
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


def compute_m15(*, m1_line17, m1_lines_20_22, prior_year_tax=None, prior_agi_over_150000=False, farmer=False,
                short_method=None, regular_method=None):
    """short_method: {"estimated_payments", "days_paid_early"}. regular_method: {"credits": four amounts,
    "paid": four dates for line 17 (default April 15, 2026), "annualized_line13": four amounts (optional)}."""
    require_state_package("MN")
    if short_method is not None and regular_method is not None:
        raise ValueError(f"{_P}: use the optional short method or the regular method, not both.")
    l = {"1": _n("line 1", m1_line17), "2": _n("line 2", m1_lines_20_22)}
    l["3"] = l["1"] - l["2"]
    l["4"] = whole(l["1"] * Decimal("0.667" if farmer else "0.90"))
    if prior_year_tax is None:
        l["5"] = None
        l["6"] = l["4"]
    else:
        l["5"] = whole(_n("line 5", prior_year_tax) * (Decimal("1.10") if prior_agi_over_150000 else 1))
        l["6"] = min(l["4"], l["5"])
    l["penalty"] = ZERO
    if l["3"] < 500 or l["6"] <= l["2"]:
        return l
    if short_method is not None:
        s = dict(short_method)
        if set(s) - {"estimated_payments", "days_paid_early"}:
            raise ValueError(f"{_P} short method takes estimated_payments and days_paid_early.")
        l["7"] = _n("line 7", s.get("estimated_payments"))
        l["8"] = l["2"] + l["7"]
        l["9"] = l["6"] - l["8"]
        if l["9"] <= 0:
            return l
        l["10"] = whole(l["9"] * Decimal("0.02"))
        days = int(_n("line 11 days", s.get("days_paid_early")))
        l["11"] = whole(l["9"] * days * Decimal("0.000192"))
        l["12"] = l["penalty"] = max(l["10"] - l["11"], ZERO)
        return l
    r = dict(regular_method or {})
    if set(r) - {"credits", "paid", "annualized_line13"}:
        raise ValueError(f"{_P} regular method takes credits, paid and annualized_line13.")
    credits = _columns(r.get("credits") or ("0",) * 4)
    paid = r.get("paid") or (LAST,) * 4
    if isinstance(paid, dict):
        paid = {str(k).lower(): v for k, v in paid.items()}
        paid = [paid.get(c) or LAST for c in "abcd"]
    paid = list(paid)
    if len(credits) != 4 or len(paid) != 4:
        raise ValueError(f"{_P}: give four credits and four line 17 dates, one per column.")
    if r.get("annualized_line13") is not None:
        installments = [_n("line 13 (annualized)", v) for v in _columns(r["annualized_line13"])]
        if len(installments) != 4:
            raise ValueError(f"{_P}: give four annualized line 13 amounts.")
    elif farmer:
        installments = [ZERO, ZERO, ZERO, l["6"]]
    else:
        installments = [whole(l["6"] * Decimal("0.25"))] * 4
    carried, open_under, total = ZERO, [], ZERO
    for i, col in enumerate("ABCD"):
        l["13" + col] = installments[i]
        l["14" + col] = _n(f"line 14 column {col}", credits[i]) + carried
        if l["14" + col] >= l["13" + col]:
            over = l["14" + col] - l["13" + col]
            for row in open_under:
                take = min(row[1], over)
                row[1] -= take
                over -= take
            l["15" + col], l["16" + col], carried = l["14" + col] - l["13" + col], ZERO, over
        else:
            l["15" + col], l["16" + col], carried = ZERO, l["13" + col] - l["14" + col], ZERO
            open_under.append([col, l["16" + col]])
        if l["16" + col]:
            when = _day(f"line 17 column {col}", paid[i])
            if when < DUE[i] or when > LAST:
                raise ValueError(f"{_P} line 17 column {col}: the date is from {DUE[i]} to {LAST}.")
            l["17" + col] = when
            l["18" + col] = Decimal((when - DUE[i]).days)
            l["19" + col] = l["18" + col] / 365
            l["20" + col] = l["19" + col] * Decimal("0.07")
            l["21" + col] = whole(l["20" + col] * l["16" + col])
            total += l["21" + col]
    l["22"] = l["penalty"] = total
    return l
