"""Form 5329 (2025) line arithmetic: Part I (early distributions), Part III (traditional
IRA excess contributions), Part IV (Roth IRA excess contributions) and Part IX (excess
accumulation). Line structure from the printed 2025 form (f5329--2025.pdf).

Each line input is an exact money string. Inputs that come from other forms or from
the IRA value at year end are supplied by the caller and are required; nothing is
inferred. Negative inputs and an exception amount larger than the distribution are
refused. Parts II and V-VIII (ABLE, Coverdell, Archer MSA, HSA) are not built here.
Money is rounded half-up to cents. Review-only.

2026: f5329--2026.pdf (sha256 ebc438f7a940...). Parts I-IX keep the 2025 lines and rates, so the same functions apply.
New Parts X and XI (Trump accounts) are part10 and part11. The additional taxes go to two Schedule 2 lines: line 5 (Parts I,
II and XI) and line 18 (the rest); see schedule2_lines_2026.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money, amount

ZERO = Decimal("0")


class Form5329Error(DiagnosticError):
    default_form = 'Form 5329'
    default_fix = 'Correct the Form 5329 line amount as named in the message, then recalculate.'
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


def part2(values):
    v = _need(values, ("5", "6"))
    if v["6"] > v["5"]:
        raise Form5329Error("Line 6 cannot exceed line 5.")
    line7 = v["5"] - v["6"]
    return {k: amount(x) for k, x in {"7": line7, "8": _pct(line7, Decimal("0.10"))}.items()}


def part5(values):
    v = _need(values, ("26", "27", "28", "31", "coverdell_value"))
    line29 = v["27"] + v["28"]
    line30 = max(ZERO, v["26"] - line29)
    line32 = line30 + v["31"]
    line33 = _pct(min(line32, v["coverdell_value"]), Decimal("0.06"))
    return {k: amount(x) for k, x in {"29": line29, "30": line30, "32": line32, "33": line33}.items()}


def part6(values):
    v = _need(values, ("34", "35", "36", "39", "msa_value"))
    line37 = v["35"] + v["36"]
    line38 = max(ZERO, v["34"] - line37)
    line40 = line38 + v["39"]
    line41 = _pct(min(line40, v["msa_value"]), Decimal("0.06"))
    return {k: amount(x) for k, x in {"37": line37, "38": line38, "40": line40, "41": line41}.items()}


def part7(values):
    v = _need(values, ("42", "43", "44", "47", "hsa_value"))
    line45 = v["43"] + v["44"]
    line46 = max(ZERO, v["42"] - line45)
    line48 = line46 + v["47"]
    line49 = _pct(min(line48, v["hsa_value"]), Decimal("0.06"))
    return {k: amount(x) for k, x in {"45": line45, "46": line46, "48": line48, "49": line49}.items()}


def part8(values):
    v = _need(values, ("50", "able_value"))
    line51 = _pct(min(v["50"], v["able_value"]), Decimal("0.06"))
    return {"51": amount(line51)}


# Printed 2025 Form 5329 lines whose amounts go to Schedule 2 (Form 1040), line 8:
# Part I line 4, Part II line 8, Part III line 17, Part IV line 25, Part V line 33,
# Part VI line 41, Part VII line 49, Part VIII line 51, Part IX line 55.
SCHEDULE2_LINE8_SOURCES = ("4", "8", "17", "25", "33", "41", "49", "51", "55")


def schedule2_line8(computed):
    """Total Form 5329 additional tax for Schedule 2 line 8.

    `computed` is the merged output dict of the parts that were computed (for example
    {**part1(...), **part3(...)}). A part that was not computed contributes nothing, which
    is the only reading of an absent part: the caller decides which parts apply.
    Line numbers do not collide across parts, so the merged dict is unambiguous.
    """
    total = ZERO
    for key in SCHEDULE2_LINE8_SOURCES:
        if key in computed:
            total += money(computed[key])
    return amount(total)


def part10(values):
    """2026 only: excess contributions to a Trump account during the growth period (lines 56-61)."""
    v = _need(values, ("56", "57", "59", "trump_account_value"))
    if v["56"]:
        raise Form5329Error("Line 56 is zero for 2026: there were no Trump accounts in 2025.")
    line58 = v["56"] + v["57"]
    line60 = max(ZERO, line58 - v["59"])
    line61 = _pct(min(line60, v["trump_account_value"]), Decimal("0.06"))
    return {k: amount(x) for k, x in {"58": line58, "60": line60, "61": line61}.items()}


def part11(values):
    """2026 only: the tax is 100% of the earnings on excess contributions distributed (lines 62-63)."""
    return {"63": amount(_need(values, ("62",))["62"])}


# Printed 2026 destinations.
SCHEDULE2_SOURCES_2026 = {"5": ("4", "8", "63"), "18": ("17", "25", "33", "41", "49", "51", "55", "61")}


def schedule2_lines_2026(computed):
    """2026 Schedule 2 (Form 1040) lines 5 and 18 from the merged outputs of the computed parts."""
    return {line: amount(sum((money(computed[k]) for k in keys if k in computed), ZERO))
            for line, keys in SCHEDULE2_SOURCES_2026.items()}
