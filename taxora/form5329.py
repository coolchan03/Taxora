"""Form 5329 (2025) line arithmetic: Part I (early distributions), Part III (traditional
IRA excess contributions), Part IV (Roth IRA excess contributions) and Part IX (excess
accumulation). Line structure from the printed 2025 form (f5329--2025.pdf).

Each line input is an exact money string. Inputs that come from other forms or from
the IRA value at year end are supplied by the caller and are required; nothing is
inferred. Negative inputs and an exception amount larger than the distribution are
refused. Parts II and V-VIII (ABLE, Coverdell, Archer MSA, HSA) are not built here.
Money is rounded half-up to cents. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money, amount

ZERO = Decimal("0")


class Form5329Error(ValueError):
    pass


def _need(values, keys):
    out = {}
    for k in keys:
        if k not in values:
            raise Form5329Error(f"Form 5329 input {k} is required; enter zero explicitly.")
        v = money(values[k])
        if v < 0:
            raise Form5329Error(f"Form 5329 input {k} cannot be negative.")
        out[k] = v
    return out


def _pct(x, rate):
    return (x * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def part1(values):
    v = _need(values, ("1", "2"))
    if v["2"] > v["1"]:
        raise Form5329Error("Line 2 cannot exceed line 1.")
    line3 = v["1"] - v["2"]
    return {k: amount(x) for k, x in {"3": line3, "4": _pct(line3, Decimal("0.10"))}.items()}


def part3(values):
    v = _need(values, ("9", "10", "11", "12", "15", "ira_value"))
    line13 = v["10"] + v["11"] + v["12"]
    line14 = max(ZERO, v["9"] - line13)
    line16 = line14 + v["15"]
    line17 = _pct(min(line16, v["ira_value"]), Decimal("0.06"))
    return {k: amount(x) for k, x in {"13": line13, "14": line14, "16": line16, "17": line17}.items()}


def part4(values):
    v = _need(values, ("18", "19", "20", "23", "roth_value"))
    line21 = v["19"] + v["20"]
    line22 = max(ZERO, v["18"] - line21)
    line24 = line22 + v["23"]
    line25 = _pct(min(line24, v["roth_value"]), Decimal("0.06"))
    return {k: amount(x) for k, x in {"21": line21, "22": line22, "24": line24, "25": line25}.items()}


def part9(values):
    v = _need(values, ("52a", "53a", "52b", "53b"))
    line54a = _pct(max(ZERO, v["52a"] - v["53a"]), Decimal("0.10"))
    line54b = _pct(max(ZERO, v["52b"] - v["53b"]), Decimal("0.25"))
    return {k: amount(x) for k, x in {"54a": line54a, "54b": line54b,
                                      "55": line54a + line54b}.items()}
