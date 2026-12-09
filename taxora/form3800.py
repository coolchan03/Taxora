"""Form 3800 (General Business Credit), 2025, Part II Section A: the section 38(c)(1) limit.

Lines from the printed 2025 Form 3800 (https://www.irs.gov/pub/irs-prior/f3800--2025.pdf,
sha256 cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555). Line 7 regular tax
(Form 1040 line 16 plus Schedule 2 line 1z), line 8 AMT (Form 6251 line 11), line 14 tentative
minimum tax (Form 6251 line 9), line 13 is 25% of the excess of line 12 over $25,000.
Line 17 = smaller of line 6 (credits from Part I) and line 16. Part II Sections B-D (lines 18-38) are in form3800_bcd; Part III/IV
credit detail is not built and its line amounts are entered as inputs. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make


class Form3800Error(DiagnosticError):
    """Backward-compatible structured refusal for unsupported Form 3800 inputs."""


def _refused(line, message, fix):
    raise Form3800Error(make("blocker", "Form 3800", line, message, fix))


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def form3800_limit(*, regular_tax, amt, tmt, ftc, other_10b, credits, **unbuilt) -> dict:
    if unbuilt:
        _refused("Part III/IV", f"Form 3800 part not built: {', '.join(sorted(unbuilt))}.",
                 "Complete the referenced Form 3800 Part III/IV credit detail before entering it.")
    regular = money(regular_tax)
    amt_v = money(amt)
    tmt_v = money(tmt)
    ftc_v = money(ftc)
    other = money(other_10b)
    cr = money(credits)
    if min(regular, amt_v, tmt_v, ftc_v, other, cr) < 0:
        _refused("6-10", "Tax and credit amounts cannot be negative.",
                 "Enter nonnegative reviewed Form 3800 tax and credit amounts.")
    line9 = regular + amt_v
    line10c = ftc_v + other
    line11 = max(Decimal("0"), line9 - line10c)
    line12 = max(Decimal("0"), regular - line10c)
    line13 = _q(max(Decimal("0"), line12 - Decimal("25000")) * Decimal("0.25"))
    line15 = max(line13, tmt_v)
    line16 = max(Decimal("0"), line11 - line15)
    line17 = min(cr, line16)
    f = lambda d: f"{d:.2f}"
    return {"line11": f(line11), "line12": f(line12), "line13": f(line13), "line15": f(line15),
            "line16": f(line16), "line17": f(line17), "allowed": f(line17)}


def form3800_bcd(*, line11, line13, line14, line17, line25, line30, line33, line34, line35) -> dict:
    """Part II Sections B, C and D (printed 2025 Form 3800, lines 18-38).

    Inputs line25, line30, line33, line34, line35 come from Part III and Part IV and are
    entered as printed; their computation is not built here.
    """
    vals = {k: money(v) for k, v in dict(line11=line11, line13=line13, line14=line14, line17=line17,
                                          line25=line25, line30=line30, line33=line33,
                                          line34=line34, line35=line35).items()}
    if min(vals.values()) < 0:
        _refused("18-38", "Form 3800 amounts cannot be negative.",
                 "Enter nonnegative reviewed amounts for Form 3800 Part II.")
    l18 = _q(vals["line14"] * Decimal("0.75"))                  # line 18
    l19 = max(vals["line13"], l18)                              # line 19
    l20 = max(Decimal("0"), vals["line11"] - l19)               # line 20
    l21 = max(Decimal("0"), l20 - vals["line17"])               # line 21
    l26 = min(l21, vals["line25"])                              # line 26
    l27 = max(Decimal("0"), vals["line11"] - vals["line13"])   # line 27
    l28 = vals["line17"] + l26                                  # line 28
    l29 = max(Decimal("0"), l27 - l28)                          # line 29
    l36 = vals["line30"] + vals["line33"] + vals["line34"] + vals["line35"]   # line 36
    l37 = min(l29, l36)                                         # line 37
    l38 = l28 + l37                                             # line 38
    f = lambda d: f"{d:.2f}"
    return {"line18": f(l18), "line19": f(l19), "line20": f(l20), "line21": f(l21),
            "line26": f(l26), "line27": f(l27), "line28": f(l28), "line29": f(l29),
            "line36": f(l36), "line37": f(l37), "line38": f(l38)}


def review_record(record):
    """Validate and normalize a reviewed Form 3800 Part II record."""
    if not isinstance(record, dict) or "part2" not in record:
        _refused("record", "Form 3800 review requires Part II Section A inputs.",
                 "Provide the reviewed Form 3800 Part II record.")
    allowed = {"part2", "part_bcd"}
    if set(record) - allowed:
        _refused("record", "Form 3800 review contains an unsupported section.",
                 "Use part2 and optional part_bcd reviewed inputs.")
    out = {"part2": form3800_limit(**record["part2"])}
    if "part_bcd" in record:
        out["part_bcd"] = form3800_bcd(**record["part_bcd"])
    return out
