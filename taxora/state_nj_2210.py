"""New Jersey 2025 Form NJ-2210, underpayment of estimated tax by individuals, estates or trusts (Parts I and II and
Option 1 of the interest computation).

Sources (pinned in data/nj-2025-sources-sha256.json): nj-2210-2025.pdf (the 2025 form with its worksheets and
instructions).
  Part I: 1 = 2025 tax (NJ-1040 line 50); 2 = NJ-1040 lines 55, 56, 58, 59, 60, 61, 62, 63, 64 and 65 (withholding and
  the credits treated as withholding); 3 = 1 - 2 (under $400: no form); 4a = 80% of 1 (two-thirds for a qualified
  farmer); 4b = the 2024 tax (NJ-1040 line 50; a 12-month return); columns due April 15, June 15 and September 15, 2025
  and January 15, 2026: 5 = the lesser of 4a and 4b, divided by four; 6 = estimated tax paid and a quarter of line 2
  (or the amounts shown), with any 2024 credit in column B; 7 = the previous column's 13; 8 = 6 + 7; 9 = 11 + 12 of the
  previous column; 10 = 8 - 9, not below zero; 11 = 9 - 8 when 10 is zero; 12 = 5 - 10 when more; 13 = 10 - 5 when
  more.
  Part II: 14 = all paid and withheld through each due date; exception 1, 25%, 50%, 75% and 100% of the 2024 tax;
  exception 2, the same of the tax on the 2024 gross income at 2025 exemptions and rates; exception 3, 20%, 40% and
  60% of the tax on annualized income; exception 4, 90% of the tax on the actual income for 3, 5 and 8 months; a
  period that meets one is not charged.
  Option 1: by quarter, C = A (line 5) + B (the previous quarter's E); E = C - D (line 6); G = E x .018, .027, .036 and
  .025 (the rates in effect, 10.75% to January 15, 2026 and 10.00% after) when E is positive; 19 = all of G, to
  NJ-1040 line 52.
Readings: whole dollars on Parts I and II and on line 19; column G to the cent.
Refused: estimated payments not made on time (Option 2, interest each month or fraction at the schedule's rates, is
  not built); fiscal years.
Entered, not computed: the 2024 tax, estimated payments for each period, withholding actually withheld, and the taxes
  the exception worksheets give (worksheet II line 6, III line 8 and IV line 4).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

_P = "New Jersey Form NJ-2210"
COLS = "ABCD"
MULTIPLIER = (Decimal("0.018"), Decimal("0.027"), Decimal("0.036"), Decimal("0.025"))
PRIOR = (Decimal("0.25"), Decimal("0.50"), Decimal("0.75"), Decimal(1))
ANNUAL = (Decimal("0.20"), Decimal("0.40"), Decimal("0.60"))
CENT = Decimal("0.01")


def _n(label, v):
    return nonneg(_P, label, "0" if v in (None, "") else str(v))


def _columns(label, values, n=4):
    if isinstance(values, dict):
        keys = {str(k).upper(): v for k, v in values.items()}
        if set(keys) - set(COLS[:n]):
            raise ValueError(f"{_P} {label}: give the columns as {', '.join(COLS[:n])}.")
        values = [keys.get(c, "0") for c in COLS[:n]]
    values = list(values)
    if len(values) != n:
        raise ValueError(f"{_P} {label}: give {n} amounts, one per column.")
    return [_n(label, v) for v in values]


def compute_nj2210(*, line1, line2="0", prior_year_tax=None, farmer=False, estimated_payments=None, withheld=None,
                   late_payments=False, exception2_tax=None, exception3_tax=None, exception4_tax=None):
    """estimated_payments: four amounts paid by each due date; withheld: four amounts of the line 2 total (optional);
    exception2_tax: worksheet II line 6; exception3_tax and exception4_tax: three amounts (worksheet III line 8 and IV
    line 4). late_payments: True when any estimated payment was made after its due date (refused: Option 2)."""
    require_state_package("NJ")
    l = {"1": _n("line 1", line1), "2": _n("line 2", line2)}
    l["3"] = l["1"] - l["2"]
    l["19"] = l["penalty"] = ZERO
    if l["3"] < 400:
        l["exception"] = "line 3 is less than $400"
        return l
    if late_payments:
        raise ValueError(f"{_P}: payments made after their due dates need Option 2 (interest by the month), which is not built.")
    l["4a"] = whole(l["1"] * (Decimal(2) / 3 if farmer else Decimal("0.80")))
    if prior_year_tax not in (None, ""):
        l["4b"] = _n("line 4b", prior_year_tax)
        base = min(l["4a"], l["4b"])
    else:
        base = l["4a"]
    q = whole(base / 4)
    five = [q, q, q, base - 3 * q]
    estimates = _columns("line 6 estimated payments", estimated_payments or (0, 0, 0, 0))
    if withheld is not None:
        held = _columns("line 6 withholding", withheld)
        if sum(held, ZERO) != l["2"]:
            raise ValueError(f"{_P}: the withholding by period should add up to line 2.")
    else:
        h = whole(l["2"] / 4)
        held = [h, h, h, l["2"] - 3 * h]
    six = [e + h for e, h in zip(estimates, held)]
    prev11 = prev12 = prev13 = ZERO
    for i, c in enumerate(COLS):
        l["5" + c], l["6" + c], l["7" + c] = five[i], six[i], prev13
        l["8" + c] = six[i] + prev13
        l["9" + c] = prev11 + prev12
        l["10" + c] = max(l["8" + c] - l["9" + c], ZERO)
        l["11" + c] = l["9" + c] - l["8" + c] if l["10" + c] == 0 else ZERO
        l["12" + c] = l["5" + c] - l["10" + c] if l["5" + c] > l["10" + c] else ZERO
        l["13" + c] = l["10" + c] - l["5" + c] if l["10" + c] > l["5" + c] else ZERO
        prev11, prev12, prev13 = l["11" + c], l["12" + c], l["13" + c]
        l["14" + c] = sum(six[:i + 1], ZERO)
    if all(six[i] >= five[i] for i in range(4)):
        return l
    tests = {}
    if "4b" in l:
        tests[15] = [whole(l["4b"] * p) for p in PRIOR]
    if exception2_tax not in (None, ""):
        tests[16] = [whole(_n("exception 2 tax", exception2_tax) * p) for p in PRIOR]
    if exception3_tax is not None:
        tests[17] = [whole(t * p) for t, p in zip(_columns("exception 3 tax", exception3_tax, 3), ANNUAL)]
    if exception4_tax is not None:
        tests[18] = [whole(t * Decimal("0.90")) for t in _columns("exception 4 tax", exception4_tax, 3)]
    for line, values in tests.items():
        for i, v in enumerate(values):
            l[f"{line}{COLS[i]}"] = v
    # Option 1.
    total, balance = ZERO, ZERO
    for i, c in enumerate(COLS):
        a, b = five[i], balance
        cc = a + b
        e = cc - six[i]
        met = next((line for line, values in tests.items() if i < len(values) and l["14" + c] >= values[i]), None)
        g = ZERO if e <= 0 or met else (e * MULTIPLIER[i]).quantize(CENT, rounding=ROUND_HALF_UP)
        l["opt1_" + c] = {"A": a, "B": b, "C": cc, "D": six[i], "E": e, "F": MULTIPLIER[i], "G": g,
                          "exception": f"Exception {met - 14}" if met and e > 0 else None}
        balance = e
        total += g
    l["19"] = l["penalty"] = total.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return l
