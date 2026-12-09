"""2025 Schedule SE (Form 1040), Part I lines 1a-13.

Sources (sha256 in notes/item-4-2.md):
- printed 2025 Schedule SE: https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf
- 2025 Instructions for Schedule SE: https://www.irs.gov/pub/irs-prior/i1040sse--2025.pdf
Printed constants: line 7 wage base $176,100; lines 4a and 5b factor 92.35% (0.9235); line 10 rate
12.4%; line 11 rate 2.9%; line 4c $400 stop; line 5b $100 floor; line 13 factor 50%.

Built: Part I lines 3, 4a, 4c, 5a, 5b, 6, 7, 8a-8d, 9, 10, 11, 12, 13, including line 1b
Conservation Reserve Program payments as an explicit reviewed income input.
Refused, not built: Part II optional methods (lines 14-17, which depend
on prior-year history), and any line 4b amount. Lines 8b and 8c are caller-supplied amounts
(Form 4137 and Form 8919 are not modeled here).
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


class ScheduleSEError(DiagnosticError):
    pass


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _refuse(line, message, fix):
    return ScheduleSEError(make("blocker", FORM, line, message, fix))


def schedule_se(*, line_1a, line_1b, line_2, line_5a, line_8a, line_8b, line_8c,
                optional_method) -> dict:
    a1 = money(line_1a)
    b1 = money(line_1b)
    a2 = money(line_2)
    a5 = money(line_5a)
    a8a = money(line_8a)
    a8b = money(line_8b)
    a8c = money(line_8c)

    if optional_method:
        raise _refuse("Part II", "Optional methods (lines 14-17) are not built.",
                      "Use the regular method, or compute Part II by hand from the printed form.")
    for name, value in (("5a", a5), ("8a", a8a), ("8b", a8b), ("8c", a8c)):
        if value < 0:
            raise _refuse(name, "Line cannot be negative.", "Enter a zero or positive amount.")

    line3 = a1 + b1 + a2                                               # line 3
    line4a = _q(line3 * NET_EARNINGS_FACTOR) if line3 > 0 else line3   # line 4a
    line4c = line4a                                                    # line 4b is not built (0)

    line5b = _q(a5 * NET_EARNINGS_FACTOR) if a5 > 0 else ZERO          # line 5b
    if line5b < CHURCH_FLOOR:
        line5b = ZERO

    lines = {"3": line3, "4a": line4a, "5a": a5, "5b": line5b, "8a": a8a, "8b": a8b, "8c": a8c}

    if line4c < STOP_BELOW:
        if a5 == 0:
            # Stop: 4c under $400 and no church income. No self-employment tax.
            lines.update({"4c": line4c, "6": ZERO, "7": WAGE_BASE_2025, "8d": a8a + a8b + a8c,
                          "9": ZERO, "10": ZERO, "11": ZERO, "12": ZERO, "13": ZERO})
            return _result(lines, stop=True)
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


def _result(lines, *, stop):
    return {"form": FORM, "lines": {k: format(_q(v), ".2f") for k, v in lines.items()}, "stop": stop}


def review_record(record):
    """Validate and normalize a reviewed Schedule SE Part I record."""
    required = {"line_1a", "line_1b", "line_2", "line_5a", "line_8a", "line_8b", "line_8c", "optional_method"}
    if not isinstance(record, dict) or set(record) != required:
        raise _refuse("record", "Schedule SE review fields are incomplete or unsupported.",
                      "Provide the complete reviewed Schedule SE Part I input set.")
    return schedule_se(**record)
