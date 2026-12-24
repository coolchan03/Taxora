"""Form 1120-RIC (2025): Parts I-II, Schedules A, B and J and payments, from reviewed entries.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120ric--2025.pdf; i1120ric--2025.pdf (no net
operating loss deduction for a RIC; Schedule J line 1a: 21%).

Not checked: the income, asset and 90% distribution tests that keep RIC status, or the section 4982
excise tax. Sections 851(d)(2) and 851(i) taxes are entered. Not built: Schedule K, L, M-1, M-2, printing.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-RIC"
RATE = Decimal("0.21")
SOURCES = {
    "f1120ric--2025.pdf": "4772cde96d4e3ba7adde9353f1a88a36f3be14a99d5ca614ec4477362ec32d6c",
    "i1120ric--2025.pdf": "d48b99c42992a03b6d38dfdd3b45e487d82f162fd60330dfb265eb4916a321cf",
}
INCOME = tuple(str(n) for n in range(1, 8))
DEDUCTIONS = tuple(str(n) for n in range(9, 23))
ORDINARY = tuple(str(n) for n in range(1, 8))
CAPITAL = ("1", "2", "3", "4", "5")
J_TAX = ("1c", "1d", "1e", "1f", "1g", "1z")
J_CREDITS = ("3a", "3b", "3c", "3d")
J_OTHER = ("6a", "6b", "6c", "6d", "6z")
PAYMENTS = ("28a", "28b", "28c", "28d", "28e", "28f", "28g", "28z")


def _cent(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _total(values, keys):
    return sum((values[k] for k in keys), ZERO)


def ric_return(*, income, deductions=None, ordinary_dividends=None, capital_gain_dividends=None,
               net_capital_gain="0", exempt_interest=None, tax=None, credits=None, other_taxes=None,
               deferred="0", payments=None, penalty="0", reviewed):
    require_reviewed(FORM, "1", reviewed)
    inc = lines(FORM, income, INCOME, signed=("3", "6", "7"))
    ded = lines(FORM, deductions, DEDUCTIONS)
    a = lines(FORM, ordinary_dividends, ORDINARY)
    b = lines(FORM, capital_gain_dividends, CAPITAL)
    sb = lines(FORM, exempt_interest, ("2", "3", "5"))
    j = lines(FORM, tax, J_TAX)
    cr = lines(FORM, credits, J_CREDITS)
    other = lines(FORM, other_taxes, J_OTHER)
    pay = lines(FORM, payments, PAYMENTS)
    with localcontext(arithmetic_context()):
        out = {**inc, **ded}
        out["8"] = _total(inc, INCOME)
        out["23"] = _total(ded, DEDUCTIONS)
        out["24"] = out["8"] - out["23"]
        sched_a = {"a": {**a, "8": _total(a, ORDINARY)}, "b": {**b, "8": _total(b, CAPITAL)}}
        out["25a"] = sched_a["a"]["8"]
        out["25b"] = j["1c"] + j["1d"]
        out["25c"] = out["25a"] + out["25b"]
        out["26"] = out["24"] - out["25c"]
        gain = amount(FORM, "1", "net capital gain", net_capital_gain)
        part_ii = {"1": gain, "2": sched_a["b"]["8"]}
        part_ii["3"] = max(gain - part_ii["2"], ZERO)
        part_ii["4"] = _cent(part_ii["3"] * RATE)
        sb["4"] = sb["2"] - sb["3"]
        if sb["5"] > max(sb["4"], ZERO):
            raise refuse(FORM, "5", "Exempt-interest dividends exceed net tax-exempt income on line 4.",
                         "Reduce Schedule B line 5.")
        j["1a"] = _cent(max(out["26"], ZERO) * RATE)
        j["1b"] = part_ii["4"]
        j["2"] = _total(j, ("1a", "1b") + J_TAX)
        j.update(cr)
        j["4"] = _total(cr, J_CREDITS)
        if j["4"] > j["2"]:
            raise refuse(FORM, "4", "Credits are more than the income tax on line 2.", "Apply each credit limit first.")
        j["5"] = j["2"] - j["4"]
        j.update(other)
        j["7"] = _total(other, J_OTHER)
        j["8a"] = j["5"] + j["7"]
        j["8b"] = amount(FORM, "8b", "deferred tax", deferred)
        j["9"] = j["8a"] - j["8b"]
        if j["9"] < ZERO:
            raise refuse(FORM, "8b", "Deferred tax is more than the tax on line 8a.", "Check line 8b.")
        out["27"] = j["9"]
        out.update(pay)
        out["29"] = _total(pay, PAYMENTS) - 2 * pay["28c"]
        out["30"] = amount(FORM, "30", "estimated tax penalty", penalty)
        owed = out["27"] + out["30"]
        out["31"] = max(owed - out["29"], ZERO)
        out["32"] = max(out["29"] - owed, ZERO)
    return {"part_i": out, "part_ii": part_ii, "schedule_a": sched_a, "schedule_b": sb, "schedule_j": j,
            "sources": dict(SOURCES)}
