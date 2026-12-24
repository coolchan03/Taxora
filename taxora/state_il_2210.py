"""Illinois 2025 Form IL-2210, computation of penalties for individuals (Steps 2-6).

Sources (pinned in data/il-2025-sources-sha256.json): il-2210.pdf (R-12/25) and il-2210-instr.pdf (2025 instructions,
with the worked example on page 5).
  Step 2, columns A (this year) and B (prior year): 1 = tax and surcharges (IL-1040 lines 14 and 22); 2 = credits
  (IL-1040 lines 15, 16, 17, 28, 29 and 30); 3 = 1 - 2, not below 0; 4c = 4a withholding + 4b pass-through withholding;
  5 = 3A - 4c; 6 = 90% of 3A; 7 = 0 when 5 is $1,000 or less or the IL-1040 line 34a, 34b or 34d box applies, else the
  lesser of 6 and 3B; 8 = 7 / 4. Quarters due 04/15/2025, 06/16/2025, 09/15/2025 and 01/15/2026: 9b = line 8 (or Step 6
  line 56); 10a = a quarter of 4a (or the amounts actually withheld); 10b = pass-through withholding in the quarter the
  entity's year ended; 10c = 10a + 10b; 11 = 9b - 10c; 12 = the previous quarter's negative line 13, as a positive;
  13 = 11 - 12.
  Step 3: 14 = 3A; 17 = 14 + 15 (household employment tax) + 16 (use tax); 18 = the greater of all payments made on or
  before April 15, 2026 (line 20 payments, withholding and pass-through withholding) and the total of 9b; 19 = 17 - 18.
  Step 4, Penalty Worksheet 1: each quarter's positive line 13 is paid by the line 20 payments in date order (what is
  left of a payment pays the next unpaid quarter); days late = column F date - column B due date; rate .02 for 1-30
  days and .10 for 31 or more (and .10 when no payment is left); column I = the unpaid amount x the rate when the payment
  covers it, otherwise the payment x the rate; 22 = all of column I, in whole dollars, to IL-1040 line 34.
  Penalty Worksheet 2: line 19 when positive, due April 15, 2026, paid first by what is left of the fourth quarter's
  last payment when it was made after April 15, 2026, then by the unused line 20 payments in date order; 24 = all of
  column I.
  Step 5 (only when filed after the extended due date and the tax was not paid by April 15, 2026): 29 = 25 + 26 + 27 +
  28 (IL-1040 lines 14, 20, 21 and 22); 31 = 29 - 30 (credits and payments made by April 15, 2026); 32 = 2% of 31;
  33 = the lesser of 32 and $250; 34 = 24; 35 = 33; 36 = the IL-1040 overpayment as a negative or amount due;
  37 = 34 + 35 + 36.
  Step 6, annualization (columns of 3, 5, 8 and 12 months): 40 = 38 x 4, 2.4, 1.5, 1; 42 = 40 - 41; 43 = 4.95% of 42;
  45 = 43 + 44; 46 = line 2A; 47 = 45 - 46, not below 0; 49 = 47 x 22.5%, 45%, 67.5%, 90%; 50 = the earlier columns'
  line 56; 51 = 49 - 50, not below 0; 52 = line 8; 53 = the previous column's 55; 54 = 52 + 53; 55 = 54 - 51 when
  more; 56 = the lesser of 51 and 54, to line 9b.
Readings: whole dollars on Steps 2, 3, 5 and 6 (the IL-1040 rounding: under 50 cents drops, 50 cents and over rounds
  up), with the cents left by line 8 and 10a put in the fourth quarter; column I to the cent; lines 22 and 24 rounded to
  whole dollars; a payment made on or before its due date is 0 days late (rate 0); an unused payment made on or before
  April 15, 2026 is not applied in Worksheet 2 (it already counts on line 18).
Refused: pass-through withholding without its quarters; a prior year (column B) left out unless a line 34a, 34b or 34d
  box applies; payment dates outside 2025 and 2026; the separate-return split of a prior joint return (enter line 3B).
Entered, not computed: the prior-year lines 1B and 2B (or 3B), the dated payments (line 20), withholding actually
  withheld per quarter, Step 6 lines 38, 41 and 44.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "Illinois IL-2210"
ZERO, CENT = Decimal(0), Decimal("0.01")
DUE = (date(2025, 4, 15), date(2025, 6, 16), date(2025, 9, 15), date(2026, 1, 15))
RETURN_DUE = date(2026, 4, 15)
QUARTERS = "1234"
FACTORS = (Decimal(4), Decimal("2.4"), Decimal("1.5"), Decimal(1))
PERCENT = (Decimal("0.225"), Decimal("0.45"), Decimal("0.675"), Decimal("0.90"))


def _whole(v):
    return Decimal(v).quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    try:
        d = Decimal("0" if v in (None, "") else str(v).replace(",", ""))
    except Exception:
        raise ValueError(f"{_P} {label}: enter an amount.") from None
    if d < 0:
        raise ValueError(f"{_P} {label} cannot be negative.")
    return _whole(d)


def _signed(label, v):
    try:
        return _whole(Decimal("0" if v in (None, "") else str(v).replace(",", "")))
    except Exception:
        raise ValueError(f"{_P} {label}: enter an amount.") from None


def _day(label, v):
    if isinstance(v, date):
        return v
    try:
        d = date.fromisoformat(str(v))
    except ValueError:
        raise ValueError(f"{_P} {label}: give a date as YYYY-MM-DD.") from None
    if d.year not in (2025, 2026):
        raise ValueError(f"{_P} {label}: a 2025 return's payments are made in 2025 or 2026.")
    return d


def _four(label, values):
    if isinstance(values, dict):
        keys = {str(k).lower(): v for k, v in values.items()}
        aliases = {"a": "1", "b": "2", "c": "3", "d": "4"}
        keys = {aliases.get(k, k): v for k, v in keys.items()}
        if set(keys) - set(QUARTERS):
            raise ValueError(f"{_P} {label}: give the quarters as 1-4.")
        values = [keys.get(q, "0") for q in QUARTERS]
    values = list(values)
    if len(values) != 4:
        raise ValueError(f"{_P} {label}: give four amounts, one per quarter.")
    return [_a(label, v) for v in values]


def _rate(days):
    return ZERO if days <= 0 else (Decimal("0.02") if days <= 30 else Decimal("0.10"))


def _worksheet(rows, key, due, unpaid, queue):
    """Columns C-I for one unpaid amount; `queue` holds [date, amount left] payment pieces in date order."""
    k = 0
    while unpaid > 0:
        k += 1
        row = {"B": due, "C": unpaid}
        if not queue:
            row.update(D=ZERO, E=unpaid, F=None, G=None, H=Decimal("0.10"))
            row["I"] = (unpaid * row["H"]).quantize(CENT, rounding=ROUND_HALF_UP)
            rows[f"{key}_{k}"] = row
            return
        piece = queue[0]
        row["D"], row["F"] = piece[1], piece[0]
        row["E"] = unpaid - piece[1]
        row["G"] = max((piece[0] - due).days, 0)
        row["H"] = _rate(row["G"])
        row["I"] = ((unpaid if row["E"] <= 0 else piece[1]) * row["H"]).quantize(CENT, rounding=ROUND_HALF_UP)
        rows[f"{key}_{k}"] = row
        if row["E"] <= 0:
            piece[1] = -row["E"]
            if not piece[1]:
                queue.pop(0)
            return
        queue.pop(0)
        unpaid = row["E"]


def annualize(*, line38, line41=(0, 0, 0, 0), line44=(0, 0, 0, 0), line2, line8):
    """Step 6, lines 38-56, by column A-D."""
    require_state_package("IL")
    l, cols, prior56, prev55 = {}, "ABCD", ZERO, ZERO
    b38, b41, b44 = _four("line 38", line38), _four("line 41", line41), _four("line 44", line44)
    for i, c in enumerate(cols):
        l["38" + c], l["41" + c], l["44" + c] = b38[i], b41[i], b44[i]
        l["40" + c] = _whole(b38[i] * FACTORS[i])
        l["42" + c] = l["40" + c] - b41[i]
        l["43" + c] = _whole(l["42" + c] * Decimal("0.0495"))
        l["45" + c] = l["43" + c] + b44[i]
        l["46" + c] = line2
        l["47" + c] = max(l["45" + c] - line2, ZERO)
        l["49" + c] = _whole(l["47" + c] * PERCENT[i])
        if i:
            l["50" + c] = prior56
        l["51" + c] = max(l["49" + c] - (prior56 if i else ZERO), ZERO)
        l["52" + c] = line8[i]
        if i:
            l["53" + c] = prev55
        l["54" + c] = line8[i] + (prev55 if i else ZERO)
        if i < 3:
            l["55" + c] = prev55 = l["54" + c] - l["51" + c] if l["54" + c] > l["51" + c] else ZERO
        l["56" + c] = min(l["51" + c], l["54" + c])
        prior56 += l["56" + c]
    return l


def compute_il2210(*, line1, line2="0", prior_line1=None, prior_line2="0", prior_line3=None, withholding="0",
                   pass_through="0", pass_through_by_quarter=None, withheld=None, household_employment_tax="0",
                   use_tax="0", payments=(), not_required=False, annualized=None,
                   filed_after_extended_due_date=False, late_filing_lines=None, line36=None):
    """payments: [[date, amount], ...] for line 20 (estimated, extension and return payments and any credit carried
    forward, not withholding). not_required: an IL-1040 line 34a, 34b or 34d box. annualized: {"line38", "line41",
    "line44"} four columns each. late_filing_lines: {"25", "26", "27", "28"} (IL-1040 lines 14, 20, 21, 22)."""
    require_state_package("IL")
    l = {"1A": _a("line 1A", line1), "2A": _a("line 2A", line2)}
    l["3A"] = max(l["1A"] - l["2A"], ZERO)
    if prior_line3 not in (None, ""):
        if prior_line1 not in (None, ""):
            raise ValueError(f"{_P}: enter column B as lines 1 and 2 or as line 3, not both.")
        l["3B"] = _a("line 3B", prior_line3)
    elif prior_line1 not in (None, ""):
        l["1B"], l["2B"] = _a("line 1B", prior_line1), _a("line 2B", prior_line2)
        l["3B"] = max(l["1B"] - l["2B"], ZERO)
    l["4a"], l["4b"] = _a("line 4a", withholding), _a("line 4b", pass_through)
    l["4c"] = l["4a"] + l["4b"]
    l["5"] = l["3A"] - l["4c"]
    l["6"] = _whole(l["3A"] * Decimal("0.9"))
    if l["5"] <= 1000 or not_required:
        l["7"] = ZERO
    elif "3B" not in l:
        raise ValueError(f"{_P}: enter the prior year (column B), or mark the line 34a, 34b or 34d box.")
    else:
        l["7"] = min(l["6"], l["3B"])
    quarter = _whole(l["7"] / 4)
    l["8"] = quarter
    plain = [quarter, quarter, quarter, l["7"] - 3 * quarter]
    if annualized is not None:
        given = {**annualized}
        if set(given) - {"line38", "line41", "line44"}:
            raise ValueError(f"{_P} Step 6 takes line38, line41 and line44.")
        step6 = annualize(line2=l["2A"], line8=plain, **given)
        l["step6"] = step6
        nine = [step6["56" + c] for c in "ABCD"]
    else:
        nine = plain
    if withheld is not None:
        ten_a = _four("line 10a", withheld)
        if sum(ten_a, ZERO) != l["4a"]:
            raise ValueError(f"{_P}: the amounts actually withheld should add up to line 4a.")
    else:
        q = _whole(l["4a"] / 4)
        ten_a = [q, q, q, l["4a"] - 3 * q]
    if pass_through_by_quarter is not None:
        ten_b = _four("line 10b", pass_through_by_quarter)
        if sum(ten_b, ZERO) != l["4b"]:
            raise ValueError(f"{_P}: the pass-through withholding by quarter should add up to line 4b.")
    elif l["4b"]:
        raise ValueError(f"{_P}: enter the pass-through withholding in the quarter each entity's year ended.")
    else:
        ten_b = [ZERO] * 4
    prev13 = ZERO
    for i, q in enumerate(QUARTERS):
        l["9a" + q], l["9b" + q], l["10a" + q], l["10b" + q] = DUE[i], nine[i], ten_a[i], ten_b[i]
        l["10c" + q] = ten_a[i] + ten_b[i]
        l["11" + q] = nine[i] - l["10c" + q]
        if i:
            l["12" + q] = -prev13 if prev13 < 0 else ZERO
        l["13" + q] = l["11" + q] - l.get("12" + q, ZERO)
        prev13 = l["13" + q]
    paid = sorted(([_day("line 20 date", p[0]), _a("line 20 amount", p[1] if len(p) > 1 else "0")]
                   for p in (list(x) for x in payments or ())), key=lambda p: p[0])
    l["20"] = [tuple(p) for p in paid]
    l["14"], l["15"], l["16"] = l["3A"], _a("line 15", household_employment_tax), _a("line 16", use_tax)
    l["17"] = l["14"] + l["15"] + l["16"]
    timely = sum((a for d, a in paid if d <= RETURN_DUE), ZERO) + l["4c"]
    l["18"] = max(timely, sum(nine, ZERO))
    l["19"] = l["17"] - l["18"]
    queue = [list(p) for p in paid if p[1]]
    rows = {}
    for i, q in enumerate(QUARTERS):
        if l["13" + q] > 0:
            _worksheet(rows, "21Q" + q, DUE[i], l["13" + q], queue)
    l["21"] = rows
    l["22"] = _whole(sum((r["I"] for r in rows.values()), ZERO))
    later = [p for p in queue if p[0] > RETURN_DUE]
    rows2 = {}
    if l["19"] > 0:
        _worksheet(rows2, "23", RETURN_DUE, l["19"], later)
    l["23"] = rows2
    l["24"] = _whole(sum((r["I"] for r in rows2.values()), ZERO))
    l["33"] = ZERO
    if filed_after_extended_due_date and timely < l["17"]:
        f = {**(late_filing_lines or {})}
        if set(f) - {"25", "26", "27", "28"}:
            raise ValueError(f"{_P} Step 5 takes lines 25-28.")
        for k in ("25", "26", "27", "28"):
            l[k] = _a(f"line {k}", f.get(k))
        l["29"] = l["25"] + l["26"] + l["27"] + l["28"]
        l["30"] = l["2A"] + timely
        l["31"] = l["29"] - l["30"]
        l["32"] = _whole(max(l["31"], ZERO) * Decimal("0.02"))
        l["33"] = min(l["32"], Decimal(250))
    l["34"], l["35"] = l["24"], l["33"]
    if line36 is not None:
        l["36"] = _signed("line 36", line36)
        l["37"] = l["34"] + l["35"] + l["36"]
    l["penalty"] = l["22"]
    return l
