"""Form 1040 (2025) line arithmetic from line 9 through line 37.

Inputs are the source-line amounts as exact money strings (for example 1z, 2b, 12e, 16,
19, 20, 23, 25d, 27a-31), each supplied by its own reviewed workpaper. Every input is
required: a missing input is refused, never zeroed. Negative inputs are refused.
Only the computed lines 9, 11a, 14, 15, 18, 21, 22, 24, 32, 33, 34 and 37 are derived here.
Lines 34 (overpayment) and 37 (amount owed) are mutually exclusive; both are reported.
Review-only; nothing is filed or written.
"""
from decimal import Decimal

from taxora.money import money, amount

class ChainError(ValueError):
    pass

INPUTS = ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8", "10", "12e", "13a", "13b", "16",
          "17", "19", "20", "23", "25d", "26", "27a", "28", "29", "30", "31")
ZERO = Decimal("0")


def _load(lines):
    out = {}
    for key in INPUTS:
        if key not in lines:
            raise ChainError(f"Form 1040 line input {key} is required; enter zero explicitly.")
        value = money(lines[key])
        if value < 0:
            raise ChainError(f"Form 1040 line {key} cannot be negative.")
        out[key] = value
    extra = set(lines) - set(INPUTS)
    if extra:
        raise ChainError(f"Unknown Form 1040 line input {sorted(extra)[0]}.")
    return out


def chain(lines, schedule2=None):
    """Form 1040 lines 9-37. When `schedule2` (a schedule2() result) is given, line 23 is
    Schedule 2 line 21 and must not also be entered as an input."""
    if schedule2 is not None:
        if "23" in lines:
            raise ChainError("Form 1040 line 23 comes from Schedule 2 line 21; do not enter it here too.")
        if "21" not in schedule2:
            raise ChainError("Schedule 2 result is missing line 21.")
        lines = {**lines, "23": schedule2["21"]}
    v = _load(lines)
    line9 = v["1z"] + v["2b"] + v["3b"] + v["4b"] + v["5b"] + v["6b"] + v["7a"] + v["8"]
    line11a = line9 - v["10"]
    line14 = v["12e"] + v["13a"] + v["13b"]
    line15 = max(ZERO, line11a - line14)
    line18 = v["16"] + v["17"]
    line21 = v["19"] + v["20"]
    line22 = max(ZERO, line18 - line21)
    line24 = line22 + v["23"]
    line32 = v["27a"] + v["28"] + v["29"] + v["30"] + v["31"]
    line33 = v["25d"] + v["26"] + line32
    line34 = max(ZERO, line33 - line24)
    line37 = max(ZERO, line24 - line33)
    computed = {"9": line9, "11a": line11a, "14": line14, "15": line15, "18": line18,
                "21": line21, "22": line22, "24": line24, "32": line32, "33": line33,
                "34": line34, "37": line37}
    return {k: amount(x) for k, x in computed.items()}
