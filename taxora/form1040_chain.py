"""Form 1040 (2025) line arithmetic from line 9 through line 37.

Inputs are the source-line amounts as exact money strings (for example 1z, 2b, 12e, 16,
19, 20, 23, 25d, 27a-31), each supplied by its own reviewed workpaper. Every input is
required: a missing input is refused, never zeroed. Negative inputs are refused except
line 7a (capital loss) and line 8 (Schedule 1 line 10 can be a loss), which the form allows.
Schedules 1, 2 and 3 results can supply lines 8 and 10, 17 and 23, and 20 and 31.
Only the computed lines 9, 11a, 14, 15, 18, 21, 22, 24, 32, 33, 34 and 37 are derived here.
Lines 34 (overpayment) and 37 (amount owed) are mutually exclusive; both are reported.
Review-only; nothing is filed or written.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal

from taxora.money import money, amount

class ChainError(DiagnosticError):
    default_form = 'Form 1040'
    default_fix = 'Enter only built Form 1040 lines and supply the inputs named in the message, then recalculate.'
    pass

INPUTS = ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8", "10", "12e", "13a", "13b", "16",
          "17", "19", "20", "23", "25d", "26", "27a", "28", "29", "30", "31")
ZERO = Decimal("0")
SIGNED = ("7a", "8")


def _load(lines):
    out = {}
    for key in INPUTS:
        if key not in lines:
            raise ChainError(f"Form 1040 line input {key} is required; enter zero explicitly.")
        value = money(lines[key])
        if value < 0 and key not in SIGNED:
            raise ChainError(f"Form 1040 line {key} cannot be negative.")
        out[key] = value
    extra = set(lines) - set(INPUTS)
    if extra:
        raise ChainError(f"Unknown Form 1040 line input {sorted(extra)[0]}.")
    return out


def _from_schedule(lines, name, result, pairs, strict):
    """Copy schedule lines onto Form 1040 lines. A line also entered by hand is refused when
    `strict`, otherwise it must agree to the cent."""
    lines = dict(lines)
    for form_line, sched_line in pairs:
        if sched_line not in result:
            raise ChainError(f"{name} result is missing line {sched_line}.")
        if form_line in lines:
            if strict or money(lines[form_line]) != money(result[sched_line]):
                raise ChainError(f"Form 1040 line {form_line} comes from {name} line {sched_line}; "
                                 "do not enter a different amount here too.")
        lines[form_line] = result[sched_line]
    return lines


def chain(lines, schedule2=None, schedule1=None, schedule3=None, eic=None, nol=None, *, tax_year=2025):
    """Form 1040 lines 9-37. When `schedule2` (a schedule2() result) is given, line 23 is
    Schedule 2 line 21 and must not also be entered as an input; line 17 is Schedule 2 line 3
    (an entered line 17 must agree). `schedule1` (a schedule1_1040.schedule1() result) gives
    line 8 (Schedule 1 line 10) and line 10 (line 26); `schedule3` (a schedule3() result)
    gives line 20 (Schedule 3 line 8) and line 31 (line 15). Those must not be entered too.
    `eic` (an eic_2025.earned_income_credit() result) gives line 27a, and the AGI it used must
    equal line 11a (2025 EIC Worksheet A line 3 / Worksheet B line 8 is Form 1040 line 11b).
    `nol` ({"pre2018_carryover", "post2017_carryover", "deductions_fixed"}) figures Schedule 1
    line 8a by `individual_nol_2025.deduction`; Schedule 1 must then show line 8a as zero."""
    line12f = ZERO
    if "12f" in lines:
        if tax_year != 2026 or nol is not None:
            raise ChainError("Line 12f requires a 2026 return without the 2025 NOL worksheet.")
        lines = dict(lines)
        line12f = money(lines.pop("12f"))
        if not ZERO <= line12f <= 2000:
            raise ChainError("Line 12f is outside the 2026 limits.")
    if nol is not None:
        return _with_nol(lines, schedule2, schedule1, schedule3, eic, nol)
    if eic is not None:
        lines = _from_schedule(lines, "the EIC worksheet", eic.get("1040_line_candidates", {}),
                               (("27a", "27a"),), True)
    if schedule1 is not None:
        lines = _from_schedule(lines, "Schedule 1", schedule1.get("lines", {}),
                               (("8", "10"), ("10", "26")), True)
    if schedule3 is not None:
        lines = _from_schedule(lines, "Schedule 3", schedule3, (("20", "8"), ("31", "15")), True)
    if schedule2 is not None and "3" in schedule2:
        lines = _from_schedule(lines, "Schedule 2", schedule2, (("17", "3"),), False)
    if schedule2 is not None:
        if "23" in lines:
            raise ChainError("Form 1040 line 23 comes from Schedule 2 line 21; do not enter it here too.")
        if "21" not in schedule2:
            raise ChainError("Schedule 2 result is missing line 21.")
        lines = {**lines, "23": schedule2["21"]}
    v = _load(lines)
    if eic is not None:
        agi_line = "3" if eic.get("worksheet") == "EIC Worksheet A" else "8"
        if agi_line not in eic.get("lines", {}):
            raise ChainError(f"EIC worksheet result is missing line {agi_line} (AGI).")
    line9 = v["1z"] + v["2b"] + v["3b"] + v["4b"] + v["5b"] + v["6b"] + v["7a"] + v["8"]
    line11a = line9 - v["10"]
    if eic is not None and money(eic["lines"][agi_line]) != line11a:
        raise ChainError(f"The EIC worksheet used AGI {eic['lines'][agi_line]}, but Form 1040 line 11 "
                         f"is {amount(line11a)}; refigure the EIC with the line 11 amount.")
    line14 = v["12e"] + line12f + v["13a"] + v["13b"]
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


def _with_nol(lines, schedule2, schedule1, schedule3, eic, nol):
    """Schedule 1 line 8a from the 2025 NOL limit: figure line 11 without it, then again with it."""
    from taxora.individual_nol_2025 import deduction
    if schedule1 is None or money(schedule1.get("lines", {}).get("8a", "0")) != 0:
        raise ChainError("To figure the NOL deduction, give the Schedule 1 result with line 8a at zero.")
    if type(nol) is not dict or set(nol) != {"pre2018_carryover", "post2017_carryover", "deductions_fixed"}:
        raise ChainError("nol needs pre2018_carryover, post2017_carryover and deductions_fixed.")
    if money(lines.get("13a", "0")) != 0:
        raise ChainError("Line 13a QBI deduction is limited by taxable income after the NOL; figure "
                         "it after line 8a and enter line 8a reviewed.")
    if any(money(schedule1["lines"].get(k, "0")) != 0 for k in ("20", "21")):
        raise ChainError("The IRA and student loan interest deductions phase out with AGI, which "
                         "the NOL lowers; enter line 8a reviewed.")
    first = chain(lines, schedule2=schedule2, schedule1=schedule1, schedule3=schedule3)
    for line in ("12e", "13b"):
        if line not in lines:
            raise ChainError(f"Form 1040 line {line} is needed for the NOL limit.")
    try:
        figured = deduction(agi_before_nol=first["11a"], line12e=lines["12e"], line13b=lines["13b"],
                            **nol)
    except ValueError as exc:
        raise ChainError(str(exc)) from None
    cut = figured["deduction"]
    less = lambda value: amount(money(value) - cut)
    sched = dict(schedule1, lines=dict(schedule1["lines"], **{
        "8a": amount(cut), "9": less(schedule1["lines"]["9"]), "10": less(schedule1["lines"]["10"])}))
    if "1040_line_candidates" in schedule1:
        cand = dict(schedule1["1040_line_candidates"])
        cand.update({k: less(cand[k]) for k in ("8", "9") if k in cand})
        sched["1040_line_candidates"] = cand
    out = chain(lines, schedule2=schedule2, schedule1=sched, schedule3=schedule3, eic=eic)
    return dict(out, nol={k: amount(v) for k, v in figured.items()})
