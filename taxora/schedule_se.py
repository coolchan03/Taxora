"""2024, 2025 and 2026 Schedule SE (Form 1040), Part I lines 1a-13 and Part II optional methods.

Sources:
- 2025: printed Schedule SE f1040sse--2025.pdf and instructions i1040sse--2025.pdf.
- 2024: printed Schedule SE f1040sse--2024.pdf (sha256 ac8ba97e...15179b0) and
  instructions i1040sse--2024.pdf (sha256 8cc5629c...7a30b); line 7 wage base $168,600;
  optional method maximum $6,920; farm test $10,380 / $7,493.
- 2026: printed Schedule SE f1040sse--2026.pdf and instructions i1040sse--2026.pdf;
  line 7 wage base $184,500; optional method maximum $7,560; farm test $11,340 / $8,186.
Printed constants (both years): lines 4a and 5b factor 92.35% (0.9235); line 10 rate 12.4%;
line 11 rate 2.9%; line 4c $400 stop; line 5b $100 floor; line 13 factor 50%.

Built: Part I lines 1b (CRP payments, subtracted), 3, 4a, 4b, 4c, 5a, 5b, 6, 7, 8a-8d, 9-13, and
Part II lines 14-17 (farm and nonfarm optional methods). The nonfarm method's prior-year history
($400 of net earnings in 2 of the 3 prior years) and five-use limit are reviewed facts the
caller gives. Lines 8b and 8c are caller-supplied amounts (Form 4137 and Form 8919).
Money is exact Decimal, rounded half-up to cents at each printed line. Pass ``year=2024`` for a
2024 return; the default remains 2025.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import year_rules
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
OPTIONAL_MAX = Decimal("7240.00")               # line 14 (2025)
FARM_GROSS_LIMIT = Decimal("10860.00")          # Part II farm test (a) (2025)
PROFIT_LIMIT = Decimal("7840.00")               # Part II farm test (b) and nonfarm test (a) (2025)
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
                nonfarm_prior_years_400=False, nonfarm_years_used_before=0, year=2025) -> dict:
    """`optional_method` is False, "farm", "nonfarm" or "both". Line 1b is the taxable CRP
    amount entered as a positive number; the form subtracts it. `year` is 2024, 2025 or 2026."""
    if type(year) is not int or year not in year_rules.SUPPORTED_YEARS:
        raise _refuse("Year", "Only 2024, 2025 and 2026 Schedule SE are built.", "Use year 2024, 2025 or 2026.")
    se = year_rules.rules_for(year)["se"]
    wage_base = se["wage_base"]
    optional_max = se["optional_max"]
    farm_gross_limit = se["farm_gross_limit"]
    profit_limit = se["profit_limit"]
    nonfarm_ratio = se["nonfarm_ratio"]
    crp_file_floor = se["crp_file_floor"]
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
        if not (gf <= farm_gross_limit or a1 - b1 < profit_limit):
            raise _refuse("15", f"The farm optional method needs gross farm income of ${farm_gross_limit:,.0f} or less "
                          f"or net farm profits under ${profit_limit:,.0f}.", "Use the regular method.")
        line15 = min(_q(gf * 2 / 3), optional_max)                     # line 15
    if nonfarm:
        if not (a2 < profit_limit and a2 < _q(gn * nonfarm_ratio)):
            raise _refuse("17", f"The nonfarm optional method needs net nonfarm profits under ${profit_limit:,.0f} "
                          "and under 72.189% of gross nonfarm income.", "Use the regular method.")
        if not nonfarm_prior_years_400:
            raise _refuse("17", "The nonfarm optional method needs $400 of net earnings in 2 of the "
                          "3 prior years.", "Confirm the prior-year history or use the regular method.")
        if type(nonfarm_years_used_before) is not int or not 0 <= nonfarm_years_used_before < 5:
            raise _refuse("17", "The nonfarm optional method can be used only five times.",
                          "Use the regular method.")
        line16 = optional_max - line15                                 # line 16
        line17 = min(_q(gn * 2 / 3), line16)                           # line 17
        actual = _q(a2 * NET_EARNINGS_FACTOR) if a2 > 0 else ZERO
        if line17 < actual:
            raise _refuse("17", "The nonfarm optional method can't report less than actual net "
                          "earnings from nonfarm self-employment.", "Use the regular method.")

    # Lines 1a and 1b are skipped under the farm method, line 2 under the nonfarm method.
    entered = None if year == 2025 else {"1a": ZERO if farm else a1, "2": ZERO if nonfarm else a2}
    line3 = (ZERO if farm else a1 - b1) + (ZERO if nonfarm else a2)   # line 3
    line4a = _q(line3 * NET_EARNINGS_FACTOR) if line3 > 0 else line3   # line 4a
    line4b = line15 + (line17 or ZERO)                                 # line 4b
    line4c = line4a + line4b                                           # line 4c
    crp_filing = bool(b1 and line4c < STOP_BELOW and a1 + a2 >= crp_file_floor)

    line5b = _q(a5 * NET_EARNINGS_FACTOR) if a5 > 0 else ZERO          # line 5b
    if line5b < CHURCH_FLOOR:
        line5b = ZERO

    lines = {"1b": b1, "3": line3, "4a": line4a, "4b": line4b, "5a": a5, "5b": line5b,
             "8a": a8a, "8b": a8b, "8c": a8c}
    if farm or nonfarm:
        lines.update({"14": optional_max, "15": line15})
        if nonfarm:
            lines.update({"16": line16, "17": line17})

    if line4c < STOP_BELOW:
        if a5 == 0:
            # Stop: 4c under $400 and no church income. No self-employment tax.
            lines.update({"4c": line4c, "6": ZERO, "7": wage_base, "8d": a8a + a8b + a8c,
                          "9": ZERO, "10": ZERO, "11": ZERO, "12": ZERO, "13": ZERO})
            return _result(lines, stop=True, crp_filing=crp_filing, year=year, inputs=entered)
        line4c = ZERO                                                  # church income: enter -0- and continue

    line6 = line4c + line5b                                            # line 6
    lines.update({"4c": line4c, "6": line6, "7": wage_base, "8d": a8a + a8b + a8c})

    if a8a >= wage_base:
        line9 = ZERO                                                   # skip lines 8b-10
        line10 = ZERO
    else:
        line9 = max(wage_base - (a8a + a8b + a8c), ZERO)               # line 9
        line10 = _q(min(line6, line9) * SE_RATE_SS)                    # line 10
    line11 = _q(line6 * SE_RATE_MEDICARE)                              # line 11
    line12 = line10 + line11                                           # line 12
    line13 = _q(line12 * HALF)                                         # line 13
    lines.update({"9": line9, "10": line10, "11": line11, "12": line12, "13": line13})
    return _result(lines, stop=False, year=year, inputs=entered)


def _result(lines, *, stop, crp_filing=False, year=2025, inputs=None):
    # crp_filing: lines 4a and 4c are under $400 only because of line 1b CRP payments and
    # lines 1a + 2 total $434 or more, so Schedule SE is filed through line 4c with zero tax.
    extra = {"tax_year": year} if year != 2025 else {}
    if inputs:      # lines 1a and 2 as entered, for printing (2026 review copy)
        extra["inputs"] = {k: format(_q(v), ".2f") for k, v in inputs.items()}
    return {**extra, "form": FORM, "lines": {k: format(_q(v), ".2f") for k, v in lines.items()},
            "stop": stop, "crp_filing_required": crp_filing}
