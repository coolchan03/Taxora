"""South Carolina 2025 Form SC2210, underpayment of estimated tax by individuals, estates and trusts (Parts I-III).

Sources (pinned in data/sc-2025-sources-sha256.json): SC2210_2025.pdf (form and instructions).
  Part I: 1 = tax after credits (SC1040 line 15 or SC1041 line 13); 2 = refundable credits (SC1040 lines 21 and 22);
  3 = 1 - 2 (under $100: no penalty); 4 = 90% of 3; 5 = withholding (SC1040 lines 16, 19 and 20); 6 = 3 - 5 (under
  $100: no penalty); 7 = the 2024 tax, 110% of it when the 2024 AGI was over $150,000 ($75,000 married filing
  separately for 2025); 8 = the lesser of 4 and 7 (no penalty when 8 is not more than 5).
  Part III Section A: 9 = 25% of 8 in each column (or the Schedule AI line 27 amounts, box C); 10 = estimated tax paid
  and tax withheld (withholding in equal amounts on the four dates unless box D); 11-17 carry overpayments forward;
  16 = the underpayment. Section B: payments go to the earliest underpayment first; rate periods end 6/30/25,
  9/30/25, 12/31/25 and 4/15/26, all at 7% a year; 26 = all of lines 19, 21, 23 and 25 (SC1040 line 33, SC1041 line 19),
  less a partial waiver (box B).
  Exceptions: a 2024 tax of $0 for a full 12 months; farmers and fishermen who file and pay by March 1, 2026. A return
  filed and paid by January 31, 2026: no penalty for the January 15 installment, and the earlier ones end January 15.
Readings: lines 1-17 and 26 in whole dollars; each part of an underpayment to the cent in each rate period. A farmer
  or fisherman who did not file and pay by March 1 completes federal Form 2210-F for South Carolina purposes; this
  module figures that form's single installment (the lesser of 66 2/3% of line 3 and 100% of the 2024 tax, due
  January 15, 2026).
Entered, not computed: the 2024 tax and AGI, the Schedule AI installments, payment dates and the waiver.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "South Carolina SC2210"
DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
PERIODS = ((date(2025, 6, 30), "18", "19"), (date(2025, 9, 30), "20", "21"), (date(2025, 12, 31), "22", "23"),
           (date(2026, 4, 15), "24", "25"))
LAST, RATE, CENT = date(2026, 4, 15), Decimal("0.07"), Decimal("0.01")


def _columns(values):
    """Four column amounts: a list, or {"a": .., "d": ..} as the state screen gives them (blank columns left out)."""
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
        if set(keys) - set("abcd"):
            raise ValueError(f"{_P}: give the columns as a, b, c and d.")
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


def compute_sc2210(*, line1, line2="0", line5="0", prior_year_tax=None, prior_year_agi="0", married_filing_separately=False,
                   prior_year_full_12_months=True, farmer=False, farmer_paid_by_march_1=False,
                   balance_paid_by_january_31=False, annualized_installments=None, estimated_payments=None,
                   withheld=None, later_payments=None, waiver="0"):
    """estimated_payments and withheld: four amounts, one per column (withheld given means box D);
    later_payments: [[date, amount], ...] paid after a due date; annualized_installments: four line 9 amounts (box C)."""
    require_state_package("SC")
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2), "5": _n("line 5", line5)}
    l["26"] = l["penalty"] = ZERO
    if farmer and farmer_paid_by_march_1:
        l["exception"] = "F"
        return l
    l["3"] = max(ZERO, l["1"] - l["2"])
    if l["3"] < 100:
        return l
    l["4"] = whole(l["3"] * (Decimal(2) / 3 if farmer else Decimal("0.90")))
    l["6"] = l["3"] - l["5"]
    if l["6"] < 100:
        return l
    if prior_year_tax not in (None, ""):
        prior = _n("line 7", prior_year_tax)
        if not prior and prior_year_full_12_months:
            l["exception"] = "2024 tax of $0"
            return l
        high = not farmer and _n("2024 AGI", prior_year_agi) > (75000 if married_filing_separately else 150000)
        l["7"] = whole(prior * Decimal("1.10")) if high else prior
        l["8"] = min(l["4"], l["7"])
    else:
        l["8"] = l["4"]
    if l["8"] <= l["5"]:
        return l

    def four(label, values):
        values = _columns(values)
        if len(values) != 4:
            raise ValueError(f"{_P} {label}: give four amounts, one per column.")
        return [_n(label, v) for v in values]
    cols = "ABCD"
    if annualized_installments is not None:
        if farmer:
            raise ValueError(f"{_P}: a farmer or fisherman uses Form 2210-F, not Schedule AI.")
        nine = four("line 9", annualized_installments)
    elif farmer:
        nine = [ZERO, ZERO, ZERO, l["8"]]
    else:
        q = whole(l["8"] / 4)
        nine = [q, q, q, l["8"] - 3 * q]
    estimates = four("line 10 estimated tax", estimated_payments or (0, 0, 0, 0))
    if withheld is not None:
        held = four("line 10 withholding", withheld)
        if sum(held, ZERO) != l["5"]:
            raise ValueError(f"{_P} box D: the withholding by date should add up to line 5.")
    else:
        q = whole(l["5"] / 4)
        held = [q, q, q, l["5"] - 3 * q]
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in later_payments or ())), key=lambda p: p[0])
    for when, _a in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    paid_in = [ZERO] * 4
    for when, amount in later:
        for i in range(4):
            if when <= DUE[i]:
                paid_in[i] += amount
                break
    prev15 = prev16 = prev17 = ZERO
    for i, c in enumerate(cols):
        l["9" + c], l["10" + c] = nine[i], estimates[i] + held[i] + paid_in[i]
        if i == 0:
            l["14" + c] = l["10" + c]
        else:
            l["11" + c], l["13" + c] = prev17, prev15 + prev16
            l["12" + c] = l["10" + c] + l["11" + c]
            l["14" + c] = max(l["12" + c] - l["13" + c], ZERO)
            l["15" + c] = l["13" + c] - l["12" + c] if not l["14" + c] else ZERO
        l["16" + c] = l["9" + c] - l["14" + c] if l["14" + c] <= l["9" + c] else ZERO
        l["17" + c] = l["14" + c] - l["9" + c] if l["9" + c] < l["14" + c] else ZERO
        prev15, prev16, prev17 = l.get("15" + c, ZERO), l["16" + c], l["17" + c]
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
            covered = min(credit, nine[i])
            credit -= covered
            if nine[i] - covered:
                open_under.append([i, nine[i] - covered])
    end = DUE[3] if balance_paid_by_january_31 else LAST
    for row in open_under:
        if row[1] and not (balance_paid_by_january_31 and row[0] == 3):
            pieces[cols[row[0]]].append((end, row[1]))
    total = ZERO
    for i, c in enumerate(cols):
        for k, (when, amount) in enumerate(pieces[c], 1):
            l[f"payment{c}_{k}"] = (when, amount)
        begin = DUE[i]
        for end_of, days_line, amount_line in PERIODS:
            if end_of <= begin:
                continue
            days = amount_due = ZERO
            for when, amount in pieces[c]:
                d = max((min(when, end_of) - begin).days, 0)
                days = max(days, d)
                amount_due += (amount * d / 365 * RATE).quantize(CENT, rounding=ROUND_HALF_UP)
            l[days_line + c], l[amount_line + c] = days, amount_due
            total += amount_due
            begin = end_of
    l["26_before_waiver"] = whole(total)
    l["waiver"] = _n("waiver", waiver)
    if l["waiver"] > l["26_before_waiver"]:
        raise ValueError(f"{_P} line 26: the waiver cannot be more than the penalty.")
    l["26"] = l["penalty"] = l["26_before_waiver"] - l["waiver"]
    return l
