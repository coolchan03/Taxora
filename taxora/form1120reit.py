"""Form 1120-REIT (2025): Parts I-IV, Schedule A, Schedule J and payments, from reviewed entries.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120rei--2025.pdf; i1120rei--2025.pdf (line 22a: NOL
limited to taxable income after lines 22b and 22c, and post-2017 NOLs to 80% of it; Schedule A line 7:
limit when there is net income from foreclosure property; Schedule J line 1a: 21%).

With net income from foreclosure property the instruction's line 7 fraction refers to line numbers
that do not match the 2025 form, so line 7 is a reviewed entry then. Not checked: the distribution and
asset tests that keep REIT status. Not built: Schedules K, L, M-1, M-2, the section 857(b)(7) and
856(c)(7)/(g)(5) computations (entered), printing.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-REIT"
RATE = Decimal("0.21")
SOURCES = {
    "f1120rei--2025.pdf": "820ae6d731f576907e6bf5eb1dd03926989ece3399a132c0c9ca044018d2f68d",
    "i1120rei--2025.pdf": "a9072d497a8a05452446140616f8276bbad1dc93fa8c180685056b3e732af8ad",
}
INCOME = tuple(str(n) for n in range(1, 8))
DEDUCTIONS = tuple(str(n) for n in range(9, 20))
PART_III = ("1a", "2a", "2b", "2c", "2d", "3", "5a", "5b", "5c", "5d", "6", "10", "12b")
J_TAX = ("1e", "1f", "1g", "1h", "1i", "1j", "1k", "1z")
J_CREDITS = ("3a", "3b", "3c", "3d", "3z")
J_OTHER = ("6a", "6b", "6c", "6d", "6e", "6z")
PAYMENTS = ("25a", "25b", "25c", "25d", "25e", "25f", "25g", "25h", "25z")


def _cent(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _total(values, keys):
    return sum((values[k] for k in keys), ZERO)


def _source_of_income(e, part_ii, line8, line5, line21):
    s = dict(e)
    s["1b"] = part_ii["3"]
    s["1c"] = e["1a"] + s["1b"]
    s["2e"] = s["1c"] - _total(e, ("2a", "2b", "2c", "2d"))
    s["2f"] = _cent(s["2e"] * Decimal("0.95"))
    s["4"] = max(s["2f"] - e["3"], ZERO)
    s["5e"] = s["1c"] - _total(e, ("5a", "5b", "5c", "5d"))
    s["5f"] = _cent(s["5e"] * Decimal("0.75"))
    s["7"] = max(s["5f"] - e["6"], ZERO)
    s["8"] = max(s["4"], s["7"])
    s["16"] = ZERO
    if s["8"]:
        s["9"], s["12a"], s["13"] = line21, line8, line5
        s["11"] = line21 - e["10"]
        s["12c"] = line8 + e["12b"]
        s["14"] = s["12c"] - line5
        if s["14"] <= ZERO:
            raise refuse(FORM, "14", "Line 14 is zero or less, so line 15 cannot be figured.",
                         "Check lines 12a, 12b and 13.")
        s["15"] = (max(s["11"], ZERO) / s["14"]).quantize(Decimal("0.00001"), rounding=ROUND_HALF_UP)
        s["16"] = _cent(s["8"] * s["15"])
    return s


def reit_return(*, income, deductions=None, dividends=None, limited_dividend_deduction=None,
                foreclosure=None, source_of_income, prohibited=None, nol_pre_2018="0", nol_post_2017="0",
                tax=None, credits=None, other_taxes=None, deferred=None, installment_1062="0",
                payments=None, penalty="0", reviewed):
    require_reviewed(FORM, "1", reviewed)
    inc = lines(FORM, income, INCOME, signed=("5", "6", "7"))
    ded = lines(FORM, deductions, DEDUCTIONS)
    div = lines(FORM, dividends, ("1", "2", "3", "4", "5"))
    fc = lines(FORM, foreclosure, ("1", "2", "4"), signed=("1",))
    if type(source_of_income) is not dict or "1a" not in source_of_income:
        raise refuse(FORM, "1a", "Part III is required: the 95% and 75% income tests.",
                     "Enter Part III line 1a and the qualifying income on lines 3 and 6.")
    iii = lines(FORM, source_of_income, PART_III, signed=("10",))
    pro = lines(FORM, prohibited, ("1", "2"))
    j = lines(FORM, tax, J_TAX, signed=("1j",))
    cr = lines(FORM, credits, J_CREDITS, signed=("3d",))
    other = lines(FORM, other_taxes, J_OTHER)
    dfr = lines(FORM, deferred, ("8b", "8c"))
    pay = lines(FORM, payments, PAYMENTS)
    with localcontext(arithmetic_context()):
        out = {**inc, **ded}
        out["8"] = _total(inc, INCOME)
        out["20"] = _total(ded, DEDUCTIONS)
        out["21"] = out["8"] - out["20"]
        fc["3"] = fc["1"] + fc["2"]
        fc["5"] = fc["3"] - fc["4"]
        fc["6"] = _cent(max(fc["5"], ZERO) * RATE)
        iii_out = _source_of_income(iii, fc, out["8"], inc["5"], out["21"])
        pro["3"] = max(pro["1"] - pro["2"], ZERO)
        div["6"] = _total(div, ("1", "2", "3", "4", "5"))
        if fc["5"] > ZERO:
            if limited_dividend_deduction is None:
                raise refuse(FORM, "7", "With net income from foreclosure property, Schedule A line 7 is limited.",
                             "Enter the reviewed line 7 deduction.")
            div["7"] = amount(FORM, "7", "the limited dividends paid deduction", limited_dividend_deduction)
            if div["7"] > div["6"]:
                raise refuse(FORM, "7", "Line 7 is more than the dividends on line 6.", "Reduce line 7.")
        else:
            if limited_dividend_deduction is not None:
                raise refuse(FORM, "7", "Line 7 equals line 6 without foreclosure income.", "Remove the entry.")
            div["7"] = div["6"]
        j["1b"], j["1c"], j["1d"] = fc["6"], iii_out["16"], pro["3"]
        out["22b"] = div["7"]
        out["22c"] = _total(j, ("1c", "1e", "1f", "1g"))
        pre = amount(FORM, "22a", "pre-2018 NOL carryover", nol_pre_2018)
        post = amount(FORM, "22a", "post-2017 NOL carryover", nol_post_2017)
        base = max(out["21"] - out["22b"] - out["22c"], ZERO)
        out["22a"] = min(pre + min(post, _cent(max(base - pre, ZERO) * Decimal("0.80"))), base)
        out["22d"] = out["22a"] + out["22b"] + out["22c"]
        out["23"] = out["21"] - out["22d"]
        j["1a"] = _cent(max(out["23"], ZERO) * RATE)
        j["2"] = _total(j, ("1a", "1b", "1c", "1d") + J_TAX)
        j.update(cr)
        j["4"] = _total(cr, J_CREDITS)
        if j["4"] > j["2"]:
            raise refuse(FORM, "4", "Credits are more than the income tax on line 2.", "Apply each credit limit first.")
        j["5"] = j["2"] - j["4"]
        j.update(other)
        j["7"] = _total(other, J_OTHER)
        j["8a"] = j["5"] + j["7"]
        j.update(dfr)
        j["9"] = j["8a"] - dfr["8b"] - dfr["8c"]
        if j["9"] < ZERO:
            raise refuse(FORM, "9", "Deferred taxes are more than the tax on line 8a.", "Check lines 8b and 8c.")
        out["24a"] = j["9"]
        out["24b"] = amount(FORM, "24b", "section 1062 installment", installment_1062)
        out.update(pay)
        out["26"] = _total(pay, PAYMENTS) - 2 * pay["25c"]
        out["27"] = amount(FORM, "27", "estimated tax penalty", penalty)
        owed = out["24a"] + out["24b"] + out["27"]
        out["28"] = max(owed - out["26"], ZERO)
        out["29"] = max(out["26"] - owed, ZERO)
    return {"part_i": out, "part_ii": fc, "part_iii": iii_out, "part_iv": pro, "schedule_a": div,
            "schedule_j": j, "sources": dict(SOURCES)}
