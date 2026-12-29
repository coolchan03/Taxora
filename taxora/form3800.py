"""Form 3800 (General Business Credit), 2025 and 2026, Part II Section A: the section 38(c)(1) limit.

Lines from the printed 2025 Form 3800 (https://www.irs.gov/pub/irs-prior/f3800--2025.pdf,
sha256 cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555). Line 7 regular tax
(Form 1040 line 16 plus Schedule 2 line 1z), line 8 AMT (Form 6251 line 11), line 14 tentative
minimum tax (Form 6251 line 9), line 13 is 25% of the excess of line 12 over $25,000.
Line 17 = smaller of line 6 (credits from Part I) and line 16. Part II Sections B-D (lines 18-38) are in form3800_bcd; Part III/IV
credit detail is not built and its line amounts are entered as inputs. Review-only.

tax_year=2026: f3800--2026.pdf is the pinned final 2026 face. Part II Sections A-D lines 7-38
have the same arithmetic as 2025. The 2026 Instructions for Form 3800 (i3800--2026.pdf) are not
pinned in data/irs-2026-pdf-sha256.json, so the 2025 instructions are used as a PROVISIONAL
placeholder; every 2026 result is marked provisional_2026 (key f3800), never filing-ready.
Part III/IV credit detail and carryforward computation are not built here. CHANGE WHEN FINAL 2026 SOURCES POST.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.diagnostics import refuse


class Form3800Error(DiagnosticError):
    default_form = 'Form 3800'
    default_fix = 'Enter zero or positive tax and credit amounts, then recalculate.'
    pass


SOURCES_2026 = {"f3800--2026.pdf": "77fe328264a3616500423630c4e67a714999686693e29ebc0d05689edefd9d46"}
CHANGE_LATER_2026 = (
    "PROVISIONAL 2026: f3800--2026.pdf face is used with the 2025 Form 3800 instructions; "
    "i3800--2026.pdf is not pinned. 2025 rules are a placeholder. CHANGE WHEN FINAL 2026 SOURCES POST. "
    "Result is not filing-ready."
)


def _year(tax_year):
    if tax_year not in (2025, 2026):
        raise refuse("Form 3800", "n/a", "Form 3800 is built for 2025 and 2026.", "Use tax year 2025 or 2026.")
    return tax_year


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _provisional(result, tax_year):
    if tax_year != 2026:
        return result
    from taxora import provisional_2026
    if "f3800" in provisional_2026.CHANGE_LATER:
        return provisional_2026.mark(result, "f3800")
    out = dict(result)
    out.update(unverified=provisional_2026.PROVISIONAL_LABEL + " " + CHANGE_LATER_2026,
               provisional_2026=True, provisional_sources=["f3800"], rules_tax_year=2025,
               change_later=[CHANGE_LATER_2026], can_file=False, can_efile=False,
               sources=dict(SOURCES_2026))
    return out


def form3800_limit(*, regular_tax, amt, tmt, ftc, other_10b, credits, tax_year=2025, **unbuilt) -> dict:
    tax_year = _year(tax_year)
    if unbuilt:
        raise Form3800Error(f"Form 3800 part not built: {', '.join(sorted(unbuilt))}.")
    regular = money(regular_tax)
    amt_v = money(amt)
    tmt_v = money(tmt)
    ftc_v = money(ftc)
    other = money(other_10b)
    cr = money(credits)
    if min(regular, amt_v, tmt_v, ftc_v, other, cr) < 0:
        raise Form3800Error("Tax and credit amounts cannot be negative.")
    line9 = regular + amt_v
    line10c = ftc_v + other
    line11 = max(Decimal("0"), line9 - line10c)
    line12 = max(Decimal("0"), regular - line10c)
    line13 = _q(max(Decimal("0"), line12 - Decimal("25000")) * Decimal("0.25"))
    line15 = max(line13, tmt_v)
    line16 = max(Decimal("0"), line11 - line15)
    line17 = min(cr, line16)
    f = lambda d: f"{d:.2f}"
    out = {"line11": f(line11), "line12": f(line12), "line13": f(line13), "line15": f(line15),
           "line16": f(line16), "line17": f(line17), "allowed": f(line17)}
    if tax_year == 2026:
        # Schedule 3 (Form 1040) line 6a takes Form 3800 line 38; with only Section A
        # figured (no Sections B-D amounts) line 38 equals line 17.
        out["schedule3_line6a"] = f(line17)
        out["form1120_schedule_j_line5c"] = f(line17)
        out["tax_year"] = 2026
    return _provisional(out, tax_year)


def form3800_bcd(*, line11, line13, line14, line17, line25, line30, line33, line34, line35,
                 tax_year=2025) -> dict:
    """Part II Sections B, C and D (printed 2025/2026 Form 3800, lines 18-38).

    Inputs line25, line30, line33, line34, line35 come from Part III and Part IV and are
    entered as printed; their computation is not built here.
    """
    tax_year = _year(tax_year)
    vals = {k: money(v) for k, v in dict(line11=line11, line13=line13, line14=line14, line17=line17,
                                          line25=line25, line30=line30, line33=line33,
                                          line34=line34, line35=line35).items()}
    if min(vals.values()) < 0:
        raise Form3800Error("Form 3800 amounts cannot be negative.")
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
    out = {"line18": f(l18), "line19": f(l19), "line20": f(l20), "line21": f(l21),
           "line26": f(l26), "line27": f(l27), "line28": f(l28), "line29": f(l29),
           "line36": f(l36), "line37": f(l37), "line38": f(l38)}
    if tax_year == 2026:
        # Printed 2026 Form 3800 line 38: Schedule 3 (Form 1040) line 6a, Form 1120
        # Schedule J line 5c or Form 1041 Schedule G line 2b. Part III/IV detail and
        # its carryforward computation are not built in this module.
        out.update(schedule3_line6a=f(l38), form1120_schedule_j_line5c=f(l38),
                   form1041_schedule_g_line2b=f(l38), tax_year=2026)
    return _provisional(out, tax_year)
