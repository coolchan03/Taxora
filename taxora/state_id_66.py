"""Idaho 2025 Form 66, fiduciary income tax return, lines 4-35 with Schedules A and B.

Source (pinned in data/id-2025-sources-sha256.json): EFO00036 (03-02-2026), the 2025 Form 66 with its instructions and
the Idaho Fiduciary Tax Computation Schedule.
  Schedule A: 6 = 1 to 5 (Idaho amounts); line 7 column A = federal Form 1041 line 9, column B = line 6;
  15 = 7 + 8 + 9 + 10 - 11 - 12 - 13 - 14 in each column; 16 = federal deductions (Form 1041 lines 10-15a, without
  state income taxes); 17 = 15 B / 15 A rounded to four decimals, between 0 and 100%, and 100% when 15 A is negative and
  15 B positive; 18 = 16 x 17; 19 = 15 B - 18 (page 1 line 4).
  Page 1: 7 = 4 - 5 - 6; 9 = the federal exemption (Form 1041 line 21) times the Idaho percentage, zero when all income
  is distributed and the tax is paid for the beneficiaries; 10 = 7 - 8 - 9; 11 = 5.3% of line 10 over $4,811;
  14 = 11 + 12 - 13, not below zero; 16 = 5.3% of line 15 less credits; 17 = the $10 permanent building fund tax when
  the estate or trust keeps income, plus $10 for each nonresident beneficiary in a composite return (zero for a QFT);
  23 = 14 + 16 to 22; 29 = 24 to 28; 30 = 23 - 29; 33 = 30 + 31 - 32; 34 = 29 - 23; 35 = refund and 2026 parts.
  Schedule B line 2 (residents and part-year residents): 2d = 2c / 2b (four decimals, as line 17); 2e = 2a x 2d;
  2g = the smaller of 2e and 2f; 6 = 2g + 3 + 4 + 5.
Readings: whole dollars (the instructions' rounding); line 16 not below zero; line 33 not below zero.
Refused: unreviewed input; Schedule B line 2 on a nonresident return; a QFT or ESBT (their own computations are not
  built); line 35 parts that don't add to line 34; unknown lines.
Entered, not computed: Schedule A items, the income distribution and estate tax deductions, the QBI deduction (with
  its worksheet for nonresidents), line 15 and its credits, Schedule B lines 3-5 (Form 44), recaptures, fuels and use
  tax, payments, penalty and interest. Not built: Form ID K-1, Form PTE-12, printing and a screen.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "Idaho Form 66"
RESIDENCY = ("resident", "part_year", "nonresident")
ENTRY_CHOICES = {"residency": RESIDENCY}
RATE = Decimal("0.053")
ZERO_BRACKET = Decimal(4811)
A_IDAHO = ("1", "2", "3", "4", "5")
A_COLUMNS = ("8", "9", "10", "11", "12", "13", "14")
ENTERED = ("5", "6", "8", "12", "15", "16_credits", "18", "19", "20", "21", "22", "24", "25", "26", "27", "28",
           "31", "32", "35_apply")


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def _pct(top, bottom):
    if bottom < 0 and top > 0:
        return Decimal(1)
    if bottom == 0:
        return ZERO
    return min(max((top / bottom).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP), ZERO), Decimal(1))


def tax(amount):
    require_state_package("ID")
    a = Decimal(amount)
    return whole((a - ZERO_BRACKET) * RATE) if a > ZERO_BRACKET else ZERO


def compute_form66(*, residency="resident", schedule_a=None, federal_total_income="0", columns=None,
                   federal_deductions="0", federal_exemption="0", all_distributed_and_paid=False,
                   composite_beneficiaries=0, retains_income=None, lines=None, other_state=None, schedule_b=None,
                   special=None, reviewed=False):
    """schedule_a: Idaho lines 1-5; columns: lines 8-14 as (column A, column B); lines: the entered page 1 lines
    (16_credits = the credits taken on line 16; 35_apply = the part of line 34 applied to 2026); other_state:
    {"2b", "2c", "2f"}; schedule_b: lines 3, 4, 5; special: "qft" or "esbt" (refused).
    """
    require_state_package("ID")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if special:
        raise ValueError(f"{_P}: QFT and ESBT computations are not built.")
    if residency not in RESIDENCY:
        raise ValueError(f"{_P}: residency must be one of {RESIDENCY}.")
    out = {}
    sa, cols, ln = dict(schedule_a or {}), dict(columns or {}), dict(lines or {})
    for label, given, allowed in (("Schedule A", sa, A_IDAHO), ("Schedule A columns", cols, A_COLUMNS),
                                  ("lines", ln, ENTERED)):
        if set(given) - set(allowed):
            raise ValueError(f"{_P} {label}: unknown lines {sorted(set(given) - set(allowed))}.")
    for k in A_IDAHO:
        out[f"A{k}"] = _amt(f"Schedule A line {k}", sa.get(k), k != "1")
    out["A6"] = sum((out[f"A{k}"] for k in A_IDAHO), ZERO)
    out["A7A"], out["A7B"] = _amt("federal total income", federal_total_income, True), out["A6"]
    for k in A_COLUMNS:
        a, b = cols.get(k, (0, 0))
        out[f"A{k}A"], out[f"A{k}B"] = _amt(f"Schedule A line {k} column A", a), _amt(f"Schedule A line {k} column B", b)
    for c in "AB":
        out[f"A15{c}"] = sum((out[f"A{k}{c}"] for k in ("7", "8", "9", "10")), ZERO) \
            - sum((out[f"A{k}{c}"] for k in ("11", "12", "13", "14")), ZERO)
    out["A16"] = _amt("Schedule A line 16", federal_deductions)
    out["A17"] = _pct(out["A15B"], out["A15A"])
    out["A18"] = whole(out["A16"] * out["A17"])
    out["A19"] = out["4"] = out["A15B"] - out["A18"]
    for k in ENTERED:
        out[k] = _amt(f"line {k}", ln.get(k))
    out["7"] = out["4"] - out["5"] - out["6"]
    out["9"] = ZERO if all_distributed_and_paid else whole(_amt("federal exemption", federal_exemption) * out["A17"])
    out["10"] = out["7"] - out["8"] - out["9"]
    out["11"] = tax(out["10"])
    # Schedule B
    out["B2g"] = ZERO
    if other_state:
        if residency == "nonresident":
            raise ValueError(f"{_P}: nonresidents can't claim the credit for tax paid to other states.")
        o = dict(other_state)
        if set(o) - {"2b", "2c", "2f"}:
            raise ValueError(f"{_P} Schedule B line 2: unknown lines {sorted(set(o) - {'2b', '2c', '2f'})}.")
        out["B2a"] = out["11"]
        out["B2b"], out["B2c"] = _amt("Schedule B line 2b", o.get("2b"), True), _amt("Schedule B line 2c", o.get("2c"))
        out["B2d"] = _pct(out["B2c"], out["B2b"]) if out["B2b"] > 0 else ZERO
        out["B2e"] = whole(out["B2a"] * out["B2d"])
        out["B2f"] = _amt("Schedule B line 2f", o.get("2f"))
        out["B2g"] = min(out["B2e"], out["B2f"])
    sb = dict(schedule_b or {})
    if set(sb) - {"3", "4", "5"}:
        raise ValueError(f"{_P} Schedule B: unknown lines {sorted(set(sb) - {'3', '4', '5'})}.")
    for k in "345":
        out[f"B{k}"] = _amt(f"Schedule B line {k}", sb.get(k))
    out["B6"] = out["13"] = out["B2g"] + out["B3"] + out["B4"] + out["B5"]
    out["14"] = max(out["11"] + out["12"] - out["13"], ZERO)
    out["16"] = max(whole(out["15"] * RATE) - out["16_credits"], ZERO)
    keeps = (out["7"] > 0) if retains_income is None else bool(retains_income)
    units = int(composite_beneficiaries)
    if units < 0:
        raise ValueError(f"{_P}: the number of composite beneficiaries can't be negative.")
    out["17"] = Decimal(10) * ((1 if keeps else 0) + units)
    out["23"] = out["14"] + sum((out[k] for k in ("16", "17", "18", "19", "20", "21", "22")), ZERO)
    out["29"] = sum((out[k] for k in ("24", "25", "26", "27", "28")), ZERO)
    out["30"] = max(out["23"] - out["29"], ZERO)
    out["33"] = max(out["30"] + out["31"] - out["32"], ZERO)
    out["34"] = max(out["29"] - out["23"], ZERO)
    if out["35_apply"] > out["34"]:
        raise ValueError(f"{_P}: the part applied to 2026 can't be more than the overpayment on line 34.")
    out["35_refund"] = out["34"] - out["35_apply"]
    return out
