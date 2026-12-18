"""2025 Schedule SE (Form 1040), Part I lines 1a-13.

Sources (sha256 in notes/item-4-2.md):
- printed 2025 Schedule SE: https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf
- 2025 Instructions for Schedule SE: https://www.irs.gov/pub/irs-prior/i1040sse--2025.pdf
Printed constants: line 7 wage base $176,100; lines 4a and 5b factor 92.35% (0.9235); line 10 rate
12.4%; line 11 rate 2.9%; line 4c $400 stop; line 5b $100 floor; line 13 factor 50%.

Built: Part I lines 1b (CRP payments, subtracted), 3, 4a, 4b, 4c, 5a, 5b, 6, 7, 8a-8d, 9-13, and
Part II lines 14-17 (farm and nonfarm optional methods, $7,240 maximum; farm test gross farm
income $10,860 or less or net farm profits under $7,840; nonfarm test net nonfarm profits under
$7,840 and under 72.189% of gross nonfarm income). The nonfarm method's prior-year history
($400 of net earnings in 2 of the 3 prior years) and five-use limit are reviewed facts the
caller gives. Lines 8b and 8c are caller-supplied amounts (Form 4137 and Form 8919).
Money is exact Decimal, rounded half-up to cents at each printed line.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money

FORM = "Schedule SE"
ZERO = Decimal("0.00")
WAGE_BASE_2025 = Decimal("176100.00")           # line 7
NET_EARNINGS_FACTOR = Decimal("0.9235")         # lines 4a and 5b
SE_RATE_SS = Decimal("0.124")                   # line 10
SE_RATE_MEDICARE = Decimal("0.029")             # line 11
HALF = Decimal("0.50")                          # line 13
STOP_BELOW = Decimal("400.00")                  # line 4c
CHURCH_FLOOR = Decimal("100.00")                # line 5b
OPTIONAL_MAX = Decimal("7240.00")               # line 14
FARM_GROSS_LIMIT = Decimal("10860.00")          # Part II farm test (a)
PROFIT_LIMIT = Decimal("7840.00")               # Part II farm test (b) and nonfarm test (a)
NONFARM_RATIO = Decimal("0.72189")              # Part II nonfarm test (a)
CRP_FILE_FLOOR = Decimal("434.00")              # instructions, Lines 4a Through 4c


class ScheduleSEError(DiagnosticError):
    pass


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _refuse(line, message, fix):
    return ScheduleSEError(make("blocker", FORM, line, message, fix))


def schedule_se(*, line_1a, line_1b, line_2, line_5a, line_8a, line_8b, line_8c,
                optional_method, gross_farm_income="0", gross_nonfarm_income="0",
                nonfarm_prior_years_400=False, nonfarm_years_used_before=0) -> dict:
    """`optional_method` is False, "farm", "nonfarm" or "both". Line 1b is the taxable CRP
    amount entered as a positive number; the form subtracts it."""
    a1 = money(line_1a)
    b1 = money(line_1b)
    a2 = money(line_2)
    a5 = money(line_5a)
    a8a = money(line_8a)
    a8b = money(line_8b)
    a8c = money(line_8c)
    gf = money(gross_farm_income)
    gn = money(gross_nonfarm_income)

    if optional_method not in (False, None, "farm", "nonfarm", "both"):
        raise _refuse("Part II", "Say which optional method is used: farm, nonfarm or both.",
                      "Pass optional_method as \"farm\", \"nonfarm\", \"both\" or False.")
    for name, value in (("1b", b1), ("5a", a5), ("8a", a8a), ("8b", a8b), ("8c", a8c),
                        ("gross farm income", gf), ("gross nonfarm income", gn)):
        if value < 0:
            raise _refuse(name, "Line cannot be negative.", "Enter a zero or positive amount.")
    farm = optional_method in ("farm", "both")
    nonfarm = optional_method in ("nonfarm", "both")

    line15 = ZERO
    line16 = line17 = None
    if farm:
        if not (gf <= FARM_GROSS_LIMIT or a1 - b1 < PROFIT_LIMIT):
            raise _refuse("15", "The farm optional method needs gross farm income of $10,860 or less "
                          "or net farm profits under $7,840.", "Use the regular method.")
        line15 = min(_q(gf * 2 / 3), OPTIONAL_MAX)                    # line 15
    if nonfarm:
        if not (a2 < PROFIT_LIMIT and a2 < _q(gn * NONFARM_RATIO)):
            raise _refuse("17", "The nonfarm optional method needs net nonfarm profits under $7,840 "
                          "and under 72.189% of gross nonfarm income.", "Use the regular method.")
        if not nonfarm_prior_years_400:
            raise _refuse("17", "The nonfarm optional method needs $400 of net earnings in 2 of the "
                          "3 prior years.", "Confirm the prior-year history or use the regular method.")
        if type(nonfarm_years_used_before) is not int or not 0 <= nonfarm_years_used_before < 5:
            raise _refuse("17", "The nonfarm optional method can be used only five times.",
                          "Use the regular method.")
        line16 = OPTIONAL_MAX - line15                                 # line 16
        line17 = min(_q(gn * 2 / 3), line16)                           # line 17
        actual = _q(a2 * NET_EARNINGS_FACTOR) if a2 > 0 else ZERO
        if line17 < actual:
            raise _refuse("17", "The nonfarm optional method can't report less than actual net "
                          "earnings from nonfarm self-employment.", "Use the regular method.")

    # Lines 1a and 1b are skipped under the farm method, line 2 under the nonfarm method.
    line3 = (ZERO if farm else a1 - b1) + (ZERO if nonfarm else a2)   # line 3
    line4a = _q(line3 * NET_EARNINGS_FACTOR) if line3 > 0 else line3   # line 4a
    line4b = line15 + (line17 or ZERO)                                 # line 4b
    line4c = line4a + line4b                                           # line 4c
    crp_filing = bool(b1 and line4c < STOP_BELOW and a1 + a2 >= CRP_FILE_FLOOR)

    line5b = _q(a5 * NET_EARNINGS_FACTOR) if a5 > 0 else ZERO          # line 5b
    if line5b < CHURCH_FLOOR:
        line5b = ZERO

    lines = {"1b": b1, "3": line3, "4a": line4a, "4b": line4b, "5a": a5, "5b": line5b,
             "8a": a8a, "8b": a8b, "8c": a8c}
    if farm or nonfarm:
        lines.update({"14": OPTIONAL_MAX, "15": line15})
        if nonfarm:
            lines.update({"16": line16, "17": line17})

    if line4c < STOP_BELOW:
        if a5 == 0:
            # Stop: 4c under $400 and no church income. No self-employment tax.
            lines.update({"4c": line4c, "6": ZERO, "7": WAGE_BASE_2025, "8d": a8a + a8b + a8c,
                          "9": ZERO, "10": ZERO, "11": ZERO, "12": ZERO, "13": ZERO})
            return _result(lines, stop=True, crp_filing=crp_filing)
        line4c = ZERO                                                  # church income: enter -0- and continue

    line6 = line4c + line5b                                            # line 6
    lines.update({"4c": line4c, "6": line6, "7": WAGE_BASE_2025, "8d": a8a + a8b + a8c})

    if a8a >= WAGE_BASE_2025:
        line9 = ZERO                                                   # skip lines 8b-10
        line10 = ZERO
    else:
        line9 = max(WAGE_BASE_2025 - (a8a + a8b + a8c), ZERO)          # line 9
        line10 = _q(min(line6, line9) * SE_RATE_SS)                    # line 10
    line11 = _q(line6 * SE_RATE_MEDICARE)                              # line 11
    line12 = line10 + line11                                           # line 12
    line13 = _q(line12 * HALF)                                         # line 13
    lines.update({"9": line9, "10": line10, "11": line11, "12": line12, "13": line13})
    return _result(lines, stop=False)


def _result(lines, *, stop, crp_filing=False):
    # crp_filing: lines 4a and 4c are under $400 only because of line 1b CRP payments and
    # lines 1a + 2 total $434 or more, so Schedule SE is filed through line 4c with zero tax.
    return {"form": FORM, "lines": {k: format(_q(v), ".2f") for k, v in lines.items()},
            "stop": stop, "crp_filing_required": crp_filing}
