"""California 2025 form FTB 5805, underpayment of estimated tax by individuals and fiduciaries (Part II, short method
and Worksheet II, regular method).

Sources (pinned in data/ca-2025-sources-sha256.json): 2025-5805.pdf (the form) and 2025-5805-instructions.html (with
the penalty rates and Worksheet II).
  Part II: 1 = 2025 tax (Form 540 lines 48 + 61 + 62 and any section 453A interest; 540NR lines 63 + 71 + 72; 541 line
  28); 2 = 90% of 1; 3 = withholding (540 lines 71 + 73); 4 = 1 - 3 (under $500, $250 married/RDP filing separately:
  no penalty); 5 = the 2024 tax, x 110% when the 2024 California AGI was more than $150,000 ($75,000 separate); 6 = the
  smaller of 2 and 5, or line 2 with a 2025 California AGI of $1,000,000 or more ($500,000 separate) or no full-year
  2024 return.
  Short method: 9 = 7 + 8; 10 = 6 - 9; 11 = 10 x .05028767; 12 = 10 x days paid before 4/15/26 x .00019; 13 = 11 - 12.
  Worksheet II, columns (a)-(d) due 4/15/25, 6/15/25, 9/15/25 and 1/15/26: 1 = 30%, 40%, 0 and 30% of line 6;
  2 = estimated tax paid by each date plus withholding (30%, 40%, 0, 30% of line 3, or the actual amounts);
  3 = line 9 before; 4 = 2 + 3; 5 = lines 7 and 8 before; 6 = 4 - 5, not below zero (column (a): line 2); 7 = 5 - 4
  when 6 is zero; 8 = 1 - 6 when not less; 9 = 6 - 1 when more. Payments are applied to the earliest underpayment
  first. Penalty: 8% from 4/15/25 to 6/30/25 (line 11) and 7% from 7/1/25 to 4/15/26 (line 13), by days / 365.
Readings: whole dollars on Part II and Worksheet II lines 1-9; lines 11 and 13 are figured to the cent for each part of
  an underpayment and rounded to whole dollars per column; days in rate period 2 are counted from June 30 for the
  first two installments, which gives the instructions' maximums (76 and 289, 15 and 289, 212, 90); every payment
  (each installment's payments on its due date, a payment given as subsequent_payments on its own date) pays the
  earliest underpayment still open; a subsequent payment also counts on line 2 of the first column due on or after it.
Refused: the annualized income installment schedule (its Worksheet II line 1 amounts are entered as annualized_line1);
  a waiver; both methods at once.
Entered, not computed: the 2024 tax and AGI test, estimated payments by each due date, actual withholding, payments made
  after the due dates.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "California FTB 5805"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
SPLIT = (Decimal("0.30"), Decimal("0.40"), ZERO, Decimal("0.30"))
RATE1_END, LAST = date(2025, 6, 30), date(2026, 4, 15)
RATE1, RATE2 = Decimal("0.08"), Decimal("0.07")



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


def _penalty(due, paid, amount):
    """(days in rate period 1, interest 1, days in period 2, interest 2) for `amount` unpaid from `due` to `paid`."""
    paid = min(paid, LAST)
    d1 = max((min(paid, RATE1_END) - due).days, 0) if due < RATE1_END else 0
    d2 = max((paid - max(due, RATE1_END)).days, 0) if paid > RATE1_END else 0
    return d1, amount * d1 / 365 * RATE1, d2, amount * d2 / 365 * RATE2


def compute_5805(*, line1, line3="0", prior_year_tax=None, prior_agi_over_limit=False, agi_over_million=False,
                 separate=False, short_method=None, regular_method=None):
    """short_method: {"estimated_payments", "days_paid_early"}. regular_method: {"estimated_payments": four amounts paid
    by each due date (cumulative per column as the worksheet asks: the amount paid in that period), "withheld": four
    amounts (optional), "subsequent_payments": [[date, amount], ...], "annualized_line1": four amounts (optional)}."""
    require_state_package("CA")
    if short_method is not None and regular_method is not None:
        raise ValueError(f"{_P}: use the short method or the regular method, not both.")
    l = {"1": _n("line 1", line1), "3": _n("line 3", line3)}
    l["2"] = whole(l["1"] * Decimal("0.90"))
    l["4"] = l["1"] - l["3"]
    l["penalty"] = ZERO
    if l["4"] < (250 if separate else 500):
        return l
    if prior_year_tax is None or agi_over_million:
        l["6"] = l["2"]
    else:
        l["5"] = whole(_n("line 5", prior_year_tax) * (Decimal("1.10") if prior_agi_over_limit else 1))
        l["6"] = min(l["2"], l["5"])
    if short_method is not None:
        s = dict(short_method)
        if set(s) - {"estimated_payments", "days_paid_early"}:
            raise ValueError(f"{_P} short method takes estimated_payments and days_paid_early.")
        l["7"], l["8"] = l["3"], _n("line 8", s.get("estimated_payments"))
        l["9"] = l["7"] + l["8"]
        l["10"] = l["6"] - l["9"]
        if l["10"] <= 0:
            return l
        l["11"] = whole(l["10"] * Decimal("0.05028767"))
        l["12"] = whole(l["10"] * int(_n("line 12 days", s.get("days_paid_early"))) * Decimal("0.00019"))
        l["13"] = l["penalty"] = max(l["11"] - l["12"], ZERO)
        return l
    r = dict(regular_method or {})
    if set(r) - {"estimated_payments", "withheld", "subsequent_payments", "annualized_line1"}:
        raise ValueError(f"{_P} regular method takes estimated_payments, withheld, subsequent_payments and annualized_line1.")

    def four(label, values):
        values = _columns(values)
        if len(values) != 4:
            raise ValueError(f"{_P} {label}: give four amounts, one per column.")
        return [_n(label, v) for v in values]
    one = four("Worksheet II line 1", r["annualized_line1"]) if r.get("annualized_line1") is not None \
        else [whole(l["6"] * p) for p in SPLIT]
    estimates = four("estimated payments", r.get("estimated_payments") or (0, 0, 0, 0))
    held = four("withholding", r["withheld"]) if r.get("withheld") is not None else [whole(l["3"] * p) for p in SPLIT]
    cols = "abcd"
    later = sorted(([_day("subsequent payment", p[0]), _n("subsequent payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in r.get("subsequent_payments") or ())), key=lambda p: p[0])
    for when, amount in later:
        if when > LAST:
            raise ValueError(f"{_P}: a subsequent payment is made by {LAST}.")
    # Worksheet II lines 1-9: a payment counts in the first column whose due date is on or after it.
    paid_in = [ZERO] * 4
    for when, amount in later:
        for i in range(4):
            if when <= DUE[i]:
                paid_in[i] += amount
                break
    prev7 = prev8 = prev9 = ZERO
    for i, c in enumerate(cols):
        l["1" + c], l["2" + c] = one[i], estimates[i] + held[i] + paid_in[i]
        if i == 0:
            l["6a"] = l["2a"]
        else:
            l["3" + c] = prev9
            l["4" + c] = l["2" + c] + l["3" + c]
            l["5" + c] = prev7 + prev8
            l["6" + c] = max(l["4" + c] - l["5" + c], ZERO)
            l["7" + c] = l["5" + c] - l["4" + c] if l["6" + c] == 0 else ZERO
        l["8" + c] = l["1" + c] - l["6" + c] if l["1" + c] >= l["6" + c] else ZERO
        l["9" + c] = l["6" + c] - l["1" + c] if l["6" + c] > l["1" + c] else ZERO
        prev7, prev8, prev9 = l.get("7" + c, ZERO), l["8" + c], l["9" + c]
    # The penalty: every payment, on its own date, first pays the earliest underpayment still open.
    events = [(DUE[i], 0, i, estimates[i] + held[i]) for i in range(4)] + [(w, 1, None, a) for w, a in later]
    open_under, pieces, credit = [], {c: [] for c in cols}, ZERO
    for when, _order, i, amount in sorted(events, key=lambda e: (e[0], e[1])):
        for row in open_under:
            take = min(row[1], amount)
            if take:
                pieces[cols[row[0]]].append((when, take))
                row[1] -= take
                amount -= take
        credit += amount
        if i is not None:
            covered = min(credit, one[i])
            credit -= covered
            if one[i] - covered:
                open_under.append([i, one[i] - covered])
    for row in open_under:
        if row[1]:
            pieces[cols[row[0]]].append((LAST, row[1]))
    total = ZERO
    for i, c in enumerate(cols):
        eleven = thirteen = ZERO
        for k, (when, amount) in enumerate(pieces[c], 1):
            d1, p1, d2, p2 = _penalty(DUE[i], when, amount)
            l[f"10{c}_{k}"], l[f"12{c}_{k}"] = d1, d2
            eleven += p1
            thirteen += p2
        l["11" + c] = eleven.quantize(Decimal(1), rounding=ROUND_HALF_UP)
        l["13" + c] = thirteen.quantize(Decimal(1), rounding=ROUND_HALF_UP)
        total += l["11" + c] + l["13" + c]
    l["14"] = l["penalty"] = total
    return l
