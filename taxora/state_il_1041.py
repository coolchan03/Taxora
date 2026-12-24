"""Illinois 2025 Form IL-1041, fiduciary income and replacement tax return, Steps 2 to 7.

Sources (pinned in data/il-2025-sources-sha256.json): il-1041.pdf (2025 Form IL-1041, R-12/25) and il-1041-instr.pdf
(2025 IL-1041 Instructions, R-07/26).
  Step 2: lines 1-4 in column B; lines 5-10 split between column A (beneficiaries) and column B (fiduciary);
  11 = column B lines 1 to 10b. Lines 2-10 are never negative. Line 4 is entered as the instructions say (a qualified
  disability trust enters the smaller of $100 and its exemption).
  Step 3: 12 = 11; 25 = column B lines 13b to 24b; 26 = 12 - 25.
  Step 4: 27 = line 26 (residents) or Schedule NR line 51 (nonresidents); 29 = 27 + 28 (never above zero when line 28 is
  used); 30 = the Illinois net loss deduction, zero when 29 is zero or less; 31 = the $1,000 standard exemption, $0 when
  AGI under IRC section 67(e) is more than $250,000 (nonresidents: Schedule NR line 54); 32 = 30 + 31;
  33 = 29 - 32, not below zero.
  Step 5 (trusts only): 34 = 1.5% of 33; 36 = 34 + 35; 39 = 37 + 38; 40 = 36 - 39, not below zero.
  Step 6: 41 = 33; 42 = 4.95% of 41; 44 = 42 + 43; 47 = 45 + 46; 48 = 44 - 47, not below zero.
  Step 7: 49 = 40 (trusts); 50 = 48; 54 = 49 to 53; 56 = 55a to 55e; 57 = 56 - 54; 59 = 57 - 58; 61 = 54 - 56.
Readings: whole dollars, rounded half up on lines 34 and 42.
Refused: unreviewed input; a short tax year that is neither a first nor a final return (the exemption is prorated by
  days, which is not built); a nonresident return without Schedule NR lines 51 and 54; line 28 on a resident return whose
  line 27 is not a loss; a negative amount on lines 2-10 or 13-24; line 58 above line 57; unknown lines.
Entered, not computed: Schedule NR, Schedule NLD, Schedule CR, Schedules 1299-D and 4255, Form IL-477, the surcharges
  (lines 51 and 52), Schedule D pass-through withholding (line 53), payments.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "Illinois IL-1041"
ENTITY = ("trust", "estate")
RESIDENCY = ("resident", "nonresident")
ENTRY_CHOICES = {"entity": ENTITY, "residency": RESIDENCY}
REPLACEMENT_RATE = Decimal("0.015")
INCOME_RATE = Decimal("0.0495")
STANDARD_EXEMPTION = Decimal(1000)
EXEMPTION_AGI_LIMIT = Decimal(250000)
SINGLE = ("2", "3", "4")
SPLIT_ADD = ("5", "6", "7", "8", "9", "10")
SPLIT_SUB = ("13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24")
ENTERED = ("28", "30", "35", "37", "38", "43", "45", "46", "51", "52", "53",
           "55a", "55b", "55c", "55d", "55e", "58")


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def _known(label, given, allowed):
    extra = set(given) - set(allowed)
    if extra:
        raise ValueError(f"{_P} {label}: unknown lines {sorted(extra)}.")


def compute_il1041(*, entity="trust", residency="resident", federal_taxable_income="0", additions=None,
                   subtractions=None, schedule_nr=None, agi_67e="0", short_year=False, first_or_final=False,
                   lines=None, reviewed=False):
    """additions: lines 2-4 (amount) and 5-10 ((column A, column B) or a column B amount); subtractions: lines 13-24 the
    same way; schedule_nr: {"51": base income, "54": exemption} for nonresidents; lines: 28, 30, 35, 37, 38, 43, 45, 46,
    51-53, 55a-55e, 58.
    """
    require_state_package("IL")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if entity not in ENTITY or residency not in RESIDENCY:
        raise ValueError(f"{_P}: entity must be trust or estate and residency resident or nonresident.")
    if short_year and not first_or_final:
        raise ValueError(f"{_P}: a short tax year prorates the standard exemption by days, which is not built.")
    out = {"1": _amt("line 1", federal_taxable_income, True)}
    add, sub = dict(additions or {}), dict(subtractions or {})
    _known("Step 2", add, SINGLE + SPLIT_ADD)
    _known("Step 3", sub, SPLIT_SUB)
    for ln in SINGLE:
        out[ln] = _amt(f"line {ln}", add.get(ln))
    for src, group in ((add, SPLIT_ADD), (sub, SPLIT_SUB)):
        for ln in group:
            v = src.get(ln, 0)
            a, b = (tuple(v) + (0,))[:2] if isinstance(v, (tuple, list)) else (0, v)
            out[f"{ln}a"], out[f"{ln}b"] = _amt(f"line {ln}a", a), _amt(f"line {ln}b", b)
    out["11"] = out["1"] + sum((out[n] for n in SINGLE), ZERO) + sum((out[f"{n}b"] for n in SPLIT_ADD), ZERO)
    out["12"] = out["11"]
    out["25"] = sum((out[f"{n}b"] for n in SPLIT_SUB), ZERO)
    out["26"] = out["12"] - out["25"]
    ln = dict(lines or {})
    _known("lines", ln, ENTERED)
    for k in ENTERED:
        out[k] = _amt(f"line {k}", ln.get(k))
    if residency == "resident":
        if schedule_nr:
            raise ValueError(f"{_P}: Schedule NR is for nonresident estates and trusts.")
        out["27"] = out["26"]
    else:
        nr = dict(schedule_nr or {})
        if set(nr) != {"51", "54"}:
            raise ValueError(f"{_P}: a nonresident enters Schedule NR lines 51 and 54.")
        out["27"] = _amt("Schedule NR line 51", nr["51"], True)
    if out["28"] and out["27"] >= 0:
        raise ValueError(f"{_P}: the line 28 discharge of indebtedness adjustment reduces a loss on line 27.")
    out["29"] = min(out["27"] + out["28"], ZERO) if out["28"] else out["27"]
    if out["29"] <= 0:
        out["30"] = ZERO
    if residency == "resident":
        out["31"] = ZERO if _amt("AGI under IRC section 67(e)", agi_67e, True) > EXEMPTION_AGI_LIMIT else STANDARD_EXEMPTION
    else:
        out["31"] = min(_amt("Schedule NR line 54", schedule_nr["54"]), STANDARD_EXEMPTION)
    out["32"] = out["30"] + out["31"]
    out["33"] = max(out["29"] - out["32"], ZERO)
    if entity == "trust":
        out["34"] = whole(out["33"] * REPLACEMENT_RATE)
        out["36"] = out["34"] + out["35"]
        out["39"] = out["37"] + out["38"]
        out["40"] = max(out["36"] - out["39"], ZERO)
    else:
        for k in ("35", "37", "38"):
            if out[k]:
                raise ValueError(f"{_P}: an estate has no replacement tax (Step 5, line {k}).")
        out["34"] = out["36"] = out["39"] = out["40"] = ZERO
    out["41"] = out["33"]
    out["42"] = whole(out["41"] * INCOME_RATE)
    out["44"] = out["42"] + out["43"]
    out["47"] = out["45"] + out["46"]
    out["48"] = max(out["44"] - out["47"], ZERO)
    out["49"], out["50"] = out["40"], out["48"]
    out["54"] = out["49"] + out["50"] + out["51"] + out["52"] + out["53"]
    out["56"] = sum((out[f"55{x}"] for x in "abcde"), ZERO)
    out["57"] = max(out["56"] - out["54"], ZERO)
    if out["58"] > out["57"]:
        raise ValueError(f"{_P} line 58 cannot be more than the overpayment on line 57.")
    out["59"] = out["57"] - out["58"]
    out["61"] = max(out["54"] - out["56"], ZERO)
    return out
