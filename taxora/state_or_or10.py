"""Oregon 2025 Form OR-10, underpayment of Oregon estimated tax (the form, the required annual payment worksheet and the
underpayment interest worksheet).

Sources (pinned in data/or-2025-sources-sha256.json): form-or-10_101-031_2025.pdf (Rev. 07-28-25) and
form-or-10-instructions_101-031-1_2025.pdf (Rev. 9-16-25, with Catelyn's examples 1-3).
  Exceptions 1-5 (farming or fishing, a $0 2024 resident tax, retired or disabled with reasonable cause, unusual
  circumstances, a new S corporation): no interest; the exception number goes on line 1.
  Required annual payment worksheet: 3 = 1 (OR-40 line 31; OR-40-N line 56; OR-40-P line 55) - 2 (OR-40 lines 32 and
  37-39 and the like); 5 = 3 - 4 (Oregon withholding; under $1,000: no interest); 6 = 90% of 3; 9 = the 2024 tax after
  credits, not below 0 (only with a 2024 Oregon return); 10 = the smaller of 6 and 9.
  Form line 3: required installments = 10 / 4 (or by the number of periods for a part-year resident, or the
  annualized worksheet's line 31), due April 15, June 16 and September 15, 2025 and January 15, 2026.
  Underpayment interest worksheet: a running balance, raised by each required installment and lowered by withholding
  (equal amounts on each due date unless shown otherwise) and each payment; days are counted after an event that leaves
  a positive balance through the day of the next event, or through the day before it when the next event is a
  withholding date (or the January 1 rate change), and a withholding date counts as one day of its own; daily rates
  .000247 in 2025 (9%) and .000219 in 2026 (8%); interest = balance x days x rate, each line rounded to the nearest
  dollar; line 22 = the total through April 15, 2026, to OR-40 line 44 (OR-40-N line 69, OR-40-P line 68).
Readings: whole dollars throughout; on a day with several events the order is withholding, the required installment,
  then payments (the worksheet's line order); a payment made on a due date counts after that day's installment.
Refused: the annualized income worksheet (its line 31 amounts are entered as required_installments); payments after
  April 14, 2026 (interest after April 15, 2026 is figured separately); fiscal years.
Entered, not computed: the 2024 tax after credits, the dated estimated payments, withholding actually paid by period and
  the exception that applies.
"""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "Oregon Form OR-10"
DUE = (date(2025, 4, 15), date(2025, 6, 16), date(2025, 9, 15), date(2026, 1, 15))
LAST, RATE_CHANGE = date(2026, 4, 15), date(2026, 1, 1)
DAILY_2025, DAILY_2026 = Decimal("0.000247"), Decimal("0.000219")
COLS = "ABCD"
EXCEPTIONS = (1, 2, 3, 4, 5)
_ORDER = {"rate change": 0, "withholding": 1, "required installment": 2, "payment": 3}


def _n(label, v):
    return nonneg(_P, label, "0" if v in (None, "") else str(v))


def _four(label, values):
    if isinstance(values, dict):
        keys = {str(k).upper(): v for k, v in values.items()}
        if set(keys) - set(COLS):
            raise ValueError(f"{_P} {label}: give the periods as A, B, C and D.")
        values = [keys.get(c, "0") for c in COLS]
    values = list(values)
    if len(values) != 4:
        raise ValueError(f"{_P} {label}: give four amounts, one per period.")
    return [_n(label, v) for v in values]


def _day(label, v):
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        raise ValueError(f"{_P} {label}: give a date as YYYY-MM-DD.") from None


def interest_worksheet(*, installments, withholding, payments=()):
    """The underpayment interest worksheet: rows of (date, event, amount, running balance, days, daily rate, interest)."""
    require_state_package("OR")
    events = [(RATE_CHANGE, "rate change", ZERO)]
    for i in range(4):
        events += [(DUE[i], "withholding", withholding[i]), (DUE[i], "required installment", installments[i])]
    events += [(w, "payment", a) for w, a in payments]
    events.sort(key=lambda e: (e[0], _ORDER[e[1]]))
    rows, balance = [], ZERO
    for k, (when, kind, amount) in enumerate(events):
        balance += amount if kind == "required installment" else (ZERO if kind == "rate change" else -amount)
        start = when if kind in ("withholding", "rate change") else when + timedelta(days=1)
        if k + 1 < len(events):
            nxt, nkind, _a = events[k + 1]
            end = nxt - timedelta(days=1) if nkind in ("withholding", "rate change") else nxt
        else:
            end = LAST
        days = max((end - start).days + 1, 0) if balance > 0 else 0
        rate = DAILY_2026 if when >= RATE_CHANGE else DAILY_2025
        due = (balance * days * rate).quantize(Decimal(1), rounding=ROUND_HALF_UP) if days else ZERO
        rows.append({"date": when, "event": kind, "amount": amount, "balance": balance, "days": days, "rate": rate,
                     "interest": due})
    return rows


def compute_or10(*, line1, line2="0", line4="0", prior_line7=None, prior_line8="0", exception=None,
                 required_installments=None, withheld=None, payments=()):
    """payments: [[date, amount], ...] of 2025 estimated payments through April 14, 2026; withheld: four amounts
    actually withheld by period (optional); required_installments: four amounts (part-year or annualized)."""
    require_state_package("OR")
    l = {"w1": _n("worksheet line 1", line1), "w2": _n("worksheet line 2", line2), "w4": _n("worksheet line 4", line4)}
    l["w3"] = l["w1"] - l["w2"]
    l["w5"] = l["w3"] - l["w4"]
    l["4"] = l["penalty"] = ZERO
    if exception not in (None, "", 0, "0"):
        if int(exception) not in EXCEPTIONS:
            raise ValueError(f"{_P} line 1: the exceptions are numbered 1 to 5.")
        l["1"] = int(exception)
        return l
    if l["w5"] < 1000:
        l["exception"] = "worksheet line 5 is less than $1,000"
        return l
    l["w6"] = whole(l["w3"] * Decimal("0.90"))
    if prior_line7 not in (None, ""):
        l["w7"], l["w8"] = _n("worksheet line 7", prior_line7), _n("worksheet line 8", prior_line8)
        l["w9"] = max(l["w7"] - l["w8"], ZERO)
        l["w10"] = min(l["w6"], l["w9"])
    else:
        l["w10"] = l["w6"]
    l["2"] = l["w10"]
    if required_installments is not None:
        three = _four("line 3", required_installments)
    else:
        q = whole(l["2"] / 4)
        three = [q, q, q, l["2"] - 3 * q]
    if withheld is not None:
        held = _four("withholding", withheld)
        if sum(held, ZERO) != l["w4"]:
            raise ValueError(f"{_P}: the withholding by period should add up to worksheet line 4.")
    else:
        periods = sum(1 for t in three if t) if required_installments is not None else 4
        periods = periods or 4
        q = whole(l["w4"] / periods)
        slots = [i for i in range(4) if three[i]] if required_installments is not None and periods < 4 else list(range(4))
        held = [ZERO] * 4
        for k, i in enumerate(slots):
            held[i] = q if k < len(slots) - 1 else l["w4"] - q * (len(slots) - 1)
    paid = []
    for p in (list(x) for x in payments or ()):
        when = _day("payment", p[0])
        if when >= LAST:
            raise ValueError(f"{_P}: payments through April 14, 2026 only; interest after April 15, 2026 is figured separately.")
        paid.append((when, _n("payment", p[1] if len(p) > 1 else "0")))
    for i, c in enumerate(COLS):
        l["3" + c] = three[i]
    rows = l["worksheet"] = interest_worksheet(installments=three, withholding=held, payments=paid)
    l["22"] = l["4"] = l["penalty"] = sum((r["interest"] for r in rows), ZERO)
    return l
