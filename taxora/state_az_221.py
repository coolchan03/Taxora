"""Arizona 2025 Form 221, underpayment of estimated tax by individuals (Parts A and B and the annualized worksheet).

Sources (pinned in data/az-2025-sources-sha256.json): FORMS_INDIVIDUAL_2025_221_f.pdf (ADOR 10642 (25)),
FORMS_INDIVIDUAL_2025_221i.pdf (the 2025 instructions) and azdor-interest-rates.html (the Department's interest rate
table, 7% for January 1 through March 31, 2026, which the form leaves blank).
  Part A: 1 = the federal-relief exception box (no penalty); 4 = 2 (Form 140 line 46; 140PY and 140NR line 56) - 3
  (tax credits); 6 = 4 - 5 (Arizona withholding; under $1,000: no penalty); 7 = 90% of 4; 8 = the 2024 tax after
  credits (only with a 2024 Arizona return); 9 = the lesser of 7 and 8; columns due April 15, June 16 and September 15,
  2025 and January 15, 2026: 11 = 9 / 4 (or the amounts required when not four equal installments, such as the
  annualized worksheet's line 23); 12 = estimated tax paid for the period and a quarter of the withholding (or the
  amounts actually withheld); 13 = the previous column's 15b; 14 = 12 + 13; 15a = 11 - 14; 15b = 14 - 11.
  Part B, each underpayment by the four rate periods: 1, April 15 through June 30, 2025 (7%); 2, July 1 through
  September 30 (7%); 3, October 1 through December 31 (7%); 4, January 1 through April 15, 2026 (the rate entered on the
  form, 7% from the Department's table); days after each period's starting date through the date paid or the period's
  end; penalty = underpayment x days / 365 x rate, and in period 4 the penalty of periods 1-3 on an amount still unpaid on
  January 1, 2026 is added to it (it compounds); 28 = each column's total; 29 = the smaller of 15a x 10% and 28;
  30a = all of 29; 30c = 30a - 30b (a waiver requested), in whole dollars, to Form 140 line 76 (140PY line 85,
  140NR line 83).
  Annualized worksheet, columns through March 31, May 31, August 31 and December 31: 3 = 1 x 4, 2.4, 1.5, 1;
  6 = 4 x the same; 8 = the larger of 6 and 7; 9 = 3 - 8; 11 = 9 - 10; 12 = 2.5% of 11; 14 = 12 - 13, not below 0;
  16 = 14 x 22.5%, 45%, 67.5%, 90%; 17 = the earlier columns' 23; 18 = 16 - 17, not below 0; 19 = line 9 / 4;
  20 = the previous column's 22; 21 = 19 + 20; 22 = 21 - 18 when more; 23 = the smaller of 18 and 21.
  No penalty for the January 15 column when the return is filed and the tax paid by January 31, 2026; none for a
  farmer or fisherman who files by March 1, 2026 and pays in full.
Readings: whole dollars on Part A and the worksheet; Part B to the cent for each part of an underpayment and period
  (the instructions say not to round them) and line 30c in whole dollars; every payment (each column's on its due date,
  a later payment on its own date) pays the earliest underpayment still open, which is the instructions' choice to
  apply an overpayment to a prior underpayment and stop its penalty (lines 13-15 are shown as the form lays them out,
  and the 10% limit on line 29 is taken on each column's underpayment as the payments are applied, so that no payment
  counts twice); days count from the printed starting date (the
  June column from June 16, 14 days in period 1, where the instructions' chart says 15).
Refused: a waiver larger than 30a; a later payment after April 15, 2026.
Entered, not computed: the 2024 tax, estimated payments, later payments, the waiver amount and the worksheet's inputs.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Arizona Form 221"
DUE = (date(2025, 4, 15), date(2025, 6, 16), date(2025, 9, 15), date(2026, 1, 15))
PERIODS = ((date(2025, 4, 15), date(2025, 6, 30)), (date(2025, 6, 30), date(2025, 9, 30)),
           (date(2025, 9, 30), date(2025, 12, 31)), (date(2025, 12, 31), date(2026, 4, 15)))
LAST, YEAR_END = date(2026, 4, 15), date(2025, 12, 31)
RATE, RATE_2026_Q1, CENT = Decimal("0.07"), Decimal("0.07"), Decimal("0.01")
COLS = "abcd"
FACTORS = (Decimal(4), Decimal("2.4"), Decimal("1.5"), Decimal(1))
PERCENT = (Decimal("0.225"), Decimal("0.45"), Decimal("0.675"), Decimal("0.90"))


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


def annualize(*, line1, line4=(0, 0, 0, 0), line7="0", line10=(0, 0, 0, 0), line13=(0, 0, 0, 0), line9_page1):
    """The annualized income installment worksheet, lines 1-23, by column."""
    require_state_package("AZ")
    l, earlier, prev22 = {}, ZERO, ZERO
    one, four, ten, thirteen = (_four(f"worksheet line {k}", v) for k, v in (("1", line1), ("4", line4), ("10", line10),
                                                                              ("13", line13)))
    seven = _n("worksheet line 7", line7)
    quarter = whole(Decimal(line9_page1) / 4)
    for i, c in enumerate(COLS):
        l["3" + c] = whole(one[i] * FACTORS[i])
        l["6" + c] = whole(four[i] * FACTORS[i])
        l["8" + c] = max(l["6" + c], seven)
        l["9" + c] = l["3" + c] - l["8" + c]
        l["11" + c] = l["9" + c] - ten[i]
        l["12" + c] = whole(l["11" + c] * Decimal("0.025"))
        l["14" + c] = max(l["12" + c] - thirteen[i], ZERO)
        l["16" + c] = whole(l["14" + c] * PERCENT[i])
        l["17" + c] = earlier
        l["18" + c] = max(l["16" + c] - earlier, ZERO)
        l["19" + c], l["20" + c] = quarter, prev22
        l["21" + c] = quarter + prev22
        l["22" + c] = prev22 = l["21" + c] - l["18" + c] if l["21" + c] > l["18" + c] else ZERO
        l["23" + c] = min(l["18" + c], l["21" + c])
        earlier += l["23" + c]
    return l


def compute_az221(*, line2, line3="0", line5="0", prior_year_tax=None, federal_relief=False, farmer_filed_by_march_1=False,
                  filed_and_paid_by_january_31=False, required_installments=None, annualized=None,
                  estimated_payments=None, withheld=None, later_payments=None, rate_period_4=None, waiver="0"):
    """estimated_payments: four amounts paid for each period by its due date (column (a) with any 2024 overpayment
    applied); withheld: four amounts actually withheld (optional); later_payments: [[date, amount], ...];
    required_installments: four amounts when not four equal installments; annualized: the worksheet's line1, line4, line7,
    line10 and line13; rate_period_4: the January 1 - April 15, 2026 rate as a decimal (default .07)."""
    require_state_package("AZ")
    l = {"2": _n("line 2", line2), "3": _n("line 3", line3), "5": _n("line 5", line5)}
    l["4"] = max(l["2"] - l["3"], ZERO)
    l["6"] = l["4"] - l["5"]
    l["30a"] = l["30c"] = l["penalty"] = ZERO
    if federal_relief:
        l["1"] = l["exception"] = "federal relief under IRC section 6654"
        return l
    if farmer_filed_by_march_1:
        l["exception"] = "farmer or fisherman who filed by March 1, 2026 and paid in full"
        return l
    if l["6"] < 1000:
        l["exception"] = "line 6 is less than $1,000"
        return l
    l["7"] = whole(l["4"] * Decimal("0.90"))
    if prior_year_tax not in (None, ""):
        l["8"] = _n("line 8", prior_year_tax)
        l["9"] = min(l["7"], l["8"])
    else:
        l["9"] = l["7"]
    if annualized is not None and required_installments is not None:
        raise ValueError(f"{_P} line 11: enter the required installments or the annualized worksheet, not both.")
    if annualized is not None:
        given = {**annualized}
        if set(given) - {"line1", "line4", "line7", "line10", "line13"}:
            raise ValueError(f"{_P} annualized worksheet takes line1, line4, line7, line10 and line13.")
        sheet = l["worksheet"] = annualize(line9_page1=l["9"], **given)
        eleven = [sheet["23" + c] for c in COLS]
    elif required_installments is not None:
        eleven = _four("line 11", required_installments)
    else:
        q = whole(l["9"] / 4)
        eleven = [q, q, q, l["9"] - 3 * q]
    estimates = _four("line 12 estimated payments", estimated_payments or (0, 0, 0, 0))
    if withheld is not None:
        held = _four("line 12 withholding", withheld)
        if sum(held, ZERO) != l["5"]:
            raise ValueError(f"{_P}: the withholding actually withheld should add up to line 5.")
    else:
        q = whole(l["5"] / 4)
        held = [q, q, q, l["5"] - 3 * q]
    later = sorted(([_day("later payment", p[0]), _n("later payment", p[1] if len(p) > 1 else "0")]
                    for p in (list(x) for x in later_payments or ())), key=lambda p: p[0])
    for when, _amount in later:
        if not DUE[0] < when <= LAST:
            raise ValueError(f"{_P}: a later payment falls after {DUE[0]} and by {LAST}.")
    prev = ZERO
    for i, c in enumerate(COLS):
        l["11" + c], l["12" + c], l["13" + c] = eleven[i], estimates[i] + held[i], prev
        l["14" + c] = l["12" + c] + l["13" + c]
        l["15a" + c] = max(l["11" + c] - l["14" + c], ZERO)
        l["15b" + c] = prev = max(l["14" + c] - l["11" + c], ZERO)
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
            covered = min(credit, eleven[i])
            credit -= covered
            if eleven[i] - covered:
                open_under.append([i, eleven[i] - covered])
    for row in open_under:
        if row[1]:
            pieces[COLS[row[0]]].append((LAST, row[1]))
    rate4 = RATE_2026_Q1 if rate_period_4 in (None, "") else Decimal(str(rate_period_4))
    if not 0 <= rate4 < 1:
        raise ValueError(f"{_P}: give the rate for period 4 as a decimal, such as 0.07.")
    total = ZERO
    for i, c in enumerate(COLS):
        lines = dict.fromkeys(("18", "21", "24", "27"), ZERO)
        if not (c == "d" and filed_and_paid_by_january_31):
            for k, (when, amount) in enumerate(pieces[c], 1):
                paid = min(when, LAST)
                earned = ZERO
                for (start, end), line, days_line in zip(PERIODS, ("18", "21", "24", "27"), ("17", "20", "23", "26")):
                    begin = max(start, DUE[i])
                    days = max((min(paid, end) - begin).days, 0)
                    if not days:
                        continue
                    base = amount + (earned if line == "27" else ZERO)
                    value = (base * days / 365 * (rate4 if line == "27" else RATE)).quantize(CENT, rounding=ROUND_HALF_UP)
                    l[f"{days_line}{c}_{k}"] = days
                    lines[line] += value
                    if line != "27":
                        earned += value
        for line, value in lines.items():
            l[line + c] = value
        l["28" + c] = sum(lines.values(), ZERO)
        l["underpaid" + c] = sum((a for _w, a in pieces[c]), ZERO)
        l["29" + c] = min((l["underpaid" + c] * Decimal("0.10")).quantize(CENT, rounding=ROUND_HALF_UP), l["28" + c])
        total += l["29" + c]
    l["30a"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    l["30b"] = _n("line 30b waiver", waiver)
    if l["30b"] > l["30a"]:
        raise ValueError(f"{_P} line 30b cannot exceed line 30a.")
    l["30c"] = l["penalty"] = l["30a"] - l["30b"]
    return l
