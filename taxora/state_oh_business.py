"""Ohio business returns, 2025: Form IT 4738 (electing pass-through entity) and Form IT 1140 (pass-through entity and trust withholding).

Official forms and instructions, hash-pinned in data/oh-2025-sources-sha256.json. Both are 3 percent. Property and payroll weigh 20 percent and sales
60 percent; a factor with nothing everywhere drops out and the others are raised in proportion. Financial institutions use another worksheet (refused).
Interest and the interest penalty (Form IT/SD 2210) are entered. The commercial activity tax and the IT 4708 composite return are not built.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

SIX = Decimal("0.000001")
RATE = Decimal("0.03")
WEIGHTS = (("property", Decimal("0.2")), ("payroll", Decimal("0.2")), ("sales", Decimal("0.6")))


def _apportion(l, form, prop, payroll, sales, result):
    """Lines named <line>w and <line>e are within Ohio and everywhere; <line>r, <line>g and <line>x are the ratio, weight and weighted ratio."""
    for column in "we":
        l[f"{prop}b{column}"] *= 8
        l[f"{prop}c{column}"] = l[f"{prop}a{column}"] + l[f"{prop}b{column}"]
    lines = (f"{prop}c", payroll, sales)
    used = sum(weight for line, (_, weight) in zip(lines, WEIGHTS) if l[line + "e"])
    l[result] = ZERO
    for line, (name, weight) in zip(lines, WEIGHTS):
        inside, everywhere = l[line + "w"], l[line + "e"]
        if inside > everywhere:
            raise refuse('State OH Business', 'n/a', f"{form}: {name} within Ohio cannot be more than {name} everywhere.", f"{form}: {name} within Ohio cannot be more than {name} everywhere.")
        if everywhere:
            l[line + "r"] = (inside / everywhere).quantize(SIX)
            l[line + "g"] = (weight / used).quantize(SIX).normalize()
            l[line + "x"] = (l[line + "r"] * weight / used).quantize(SIX)
            l[result] += l[line + "x"]
    if not used:
        raise refuse('State OH Business', 'n/a', f"{form}: enter property, payroll or sales everywhere so the Ohio ratio can be figured.", f"{form}: enter property, payroll or sales everywhere so the Ohio ratio can be figured.")


def _factors(prop, payroll, sales):
    parts = ((f"{prop}a", "property owned"), (f"{prop}b", "annual rent paid"), (payroll, "payroll"), (sales, "sales"))
    return "; ".join(f"{line}w {name} within ohio; {line}e {name} everywhere" for line, name in parts)


@sheet("OH", "Form IT 4738", "22 ordinary income; 23 related member adjustments; 24 guaranteed payments to 20 percent owners; 25 compensation to 20 percent owners; "
       "26 rental income; 27 interest; 28 dividends; 29 royalties; 30 net short term gain; 31 net long term gain; 32 section 1231 gain; "
       "33a depreciation add back at two thirds; 33b depreciation add back at five sixths; 33c depreciation add back at six sixths; 34 other income; "
       "35 conformity additions; 37 section 179 deduction; 38 earlier depreciation add back deduction; 39 exempt federal interest; 40 ohio obligation gains; "
       "41 conformity deductions; " + _factors("43", "44", "45") + "; 6 nonbusiness income allocated to ohio; 7 nonbusiness loss allocated to ohio; "
       "10 interest penalty; 11 payments; 12 overpayment previously requested; 14 pass through credits; 17 credited to next year; 20 interest",
       signed="22 26 30 31 32 34", participating_investors="0", financial_institution=False)
def compute_it4738(l, participating_investors, financial_institution):
    require_state_package("OH")
    form = "Form IT 4738"
    if financial_institution:
        raise refuse('State OH Business', 'n/a', f"{form}: financial institutions use a different apportionment worksheet, which is not supported.", f"{form}: financial institutions use a different apportionment worksheet, which is not supported.")
    investors = int(str(participating_investors or "0"))
    if l["30"] + l["31"] < -3000 * investors:
        raise refuse('State OH Business', '30', f"{form} lines 30 and 31: an overall capital loss is limited to $3,000 for each participating investor. "
                         "Enter the number of investors and reduce line 31.", f"{form} lines 30 and 31: an overall capital loss is limited to $3,000 for each participating investor. "
                         "Enter the number of investors and reduce line 31.")
    l["36"] = l["1"] = total(l, *(str(n) for n in range(22, 33)), "33a", "33b", "33c", "34", "35")
    l["42"] = l["2"] = total(l, *(str(n) for n in range(37, 42)))
    l["3"] = l["1"] - l["2"]
    _apportion(l, form, "43", "44", "45", "46")
    l["4"] = l["46"]
    l["5"] = whole(l["3"] * l["4"])
    l["8"] = max(ZERO, l["5"] + l["6"] - l["7"])
    l["9"] = whole(l["8"] * RATE)
    at_most(form, l, "12", l["11"], "the payments on line 11")
    l["13"] = l["11"] - l["12"]
    l["15"] = l["13"] + l["14"]
    owed = l["9"] + l["10"]
    l["16"], l["19"] = max(ZERO, l["15"] - owed), max(ZERO, owed - l["15"])
    at_most(form, l, "17", l["16"], "the overpayment on line 16")
    l["18"] = l["16"] - l["17"]
    l["21"] = l["19"] + l["20"]


def _pair(line, words):
    return "; ".join(f"{line}{column} {words} {kind}" for column, kind in (("a", "withholding tax"), ("b", "entity tax")))


@sheet("OH", "Form IT 1140", "; ".join(_pair(line, words) for line, words in (
           ("14", "distributive shares"), ("15a", "add back at two thirds"), ("15b", "add back at five sixths"), ("15c", "add back at six sixths"),
           ("16", "conformity additions"), ("17", "depreciation deductions"), ("18", "conformity deductions"), ("20", "related members add back"),
           ("21", "guaranteed payments add back"), ("22", "compensation add back"), ("2", "interest penalty"), ("4", "payments"),
           ("5", "overpayment previously requested"))) + "; " + _factors("28", "29", "30") +
       "; 32 trust distributions from ohio property; 33a trust add back at two thirds; 33b trust add back at five sixths; 33c trust add back at six sixths; "
       "34 trust conformity additions; 35 trust depreciation deductions; 36 trust conformity deductions; 9 credited to next year; 12 interest",
       signed="14a 14b", trust=False, financial_institution=False)
def compute_it1140(l, trust, financial_institution):
    """Column a is withholding tax on individuals, column b entity tax."""
    require_state_package("OH")
    form = "Form IT 1140"
    if financial_institution:
        raise refuse('State OH Business', 'n/a', f"{form}: financial institutions use a different apportionment worksheet, which is not supported.", f"{form}: financial institutions use a different apportionment worksheet, which is not supported.")
    schedule_1 = [f"{n}{c}" for n in ("14", "15a", "15b", "15c", "16", "17", "18", "20", "21", "22") for c in "ab"]
    schedule_2 = [f"{n}{c}" for n in ("28a", "28b", "29", "30") for c in "we"]
    schedule_3 = ("32", "33a", "33b", "33c", "34", "35", "36")
    if any(l[n] for n in (schedule_1 + schedule_2 if trust else schedule_3)):
        raise refuse('State OH Business', 'n/a', f"{form}: a trust uses Schedule III; a pass-through entity uses Schedules I and II. Clear the other lines.", f"{form}: a trust uses Schedule III; a pass-through entity uses Schedules I and II. Clear the other lines.")
    if trust:
        l["37"] = max(ZERO, total(l, *schedule_3[:5]) - l["35"] - l["36"])
        l["39"] = whole(l["37"] * RATE) if l["37"] > 1000 else ZERO
        l["1a"], l["1b"] = l["39"], ZERO
    else:
        _apportion(l, form, "28", "29", "30", "31")
        for c in "ab":
            l["19" + c] = total(l, *(n + c for n in ("14", "15a", "15b", "15c", "16"))) - l["17" + c] - l["18" + c]
            l["23" + c] = max(ZERO, total(l, *(n + c for n in ("19", "20", "21", "22"))))
            l["24" + c] = l["31"]
            l["25" + c] = whole(l["23" + c] * l["31"])
        taxed = l["25a"] + l["25b"] > 1000
        for c in "ab":
            l["27" + c] = l["1" + c] = whole(l["25" + c] * RATE) if taxed else ZERO
    for c in "ab":
        l["3" + c] = l["1" + c] + l["2" + c]
        l["6" + c] = max(ZERO, l["4" + c] - l["5" + c])
        l["7" + c] = l["3" + c] - l["6" + c]
    net = l["7a"] + l["7b"]
    l["8"], l["11"] = max(ZERO, -net), max(ZERO, net)
    at_most(form, l, "9", l["8"], "the overpayment on line 8")
    l["10"] = l["8"] - l["9"]
    l["13"] = l["11"] + l["12"]
