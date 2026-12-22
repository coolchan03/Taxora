"""Form 1120-L (2025), U.S. Life Insurance Company Income Tax Return: page 1, Schedules A, B, F, G, K.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120l--2025.pdf (company share 70%, policyholders'
share 30%); i1120l--2025.pdf (Schedule A line 10: section 246(b) limit except in a loss year; line 25
not less than line 24; line 1a: 21%); i1120pc--2025.pdf (line 36b: the 80% limit on post-2017 NOLs
applies to life insurance companies).

Entered: the section 848(c)(1) net premium percentages (the 2025 instructions do not print them), the
section 246(b) worksheet result when it may apply, and the debt-financed dividend deduction. Not built:
Schedules L and M, the dividend worksheet itself, section 807 reserve computations, printing.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-L"
RATE = Decimal("0.21")
SOURCES = {
    "f1120l--2025.pdf": "20b6dca73f05503086353b4d67d3435c52866fb589d738276251fb4597a83563",
    "i1120l--2025.pdf": "db1831fc17237aa8b1c8176248603bfc2fa1ee993cea9d1239637e12689cc97d",
    "i1120pc--2025.pdf": "ba72da5a5a74b44bb1c1eb37744c91555a4043887c4456f8cf40600dd70e65b6",
}
PERCENT = {"1": "0.50", "2": "0.65", "4": "0.233", "5": "0.267", "6": "0.50", "7": "0.65", "8": "1", "9": "1"}
A_DIVIDENDS = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "13", "14", "15", "17a", "17b", "17c", "18", "19")
RESERVES = ("1", "2", "3", "4", "5", "6")
INCOME = ("1", "3a", "3b", "5", "7")
DEDUCTIONS = ("9", "11a", "11b", "12", "13", "14", "15a", "15b", "18")
K_TAX = ("1b", "1c", "1d", "1e", "1f", "1z")
K_CREDITS = ("5a", "5b", "5c", "5d", "5e", "5f")
K_OTHER = ("8a", "8b", "8c", "8z")
PAYMENTS = ("27a", "27b", "27c", "27d", "27e", "27f", "27g", "27h", "27i", "27z")
G_COLUMNS = ("annuity", "group_life", "other")


def _cent(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _total(values, keys):
    return sum((values[k] for k in keys), ZERO)


def _schedule_g(given):
    if given is None:
        return None
    if type(given) is not dict or "columns" not in given:
        raise refuse(FORM, "16", "Schedule G needs its premium columns.", "Enter the annuity, group life and other columns.")
    cols = {}
    for name, col in given["columns"].items():
        if name not in G_COLUMNS or type(col) is not dict or set(col) - {"1", "2", "percentage"}:
            raise refuse(FORM, "1", "Schedule G columns are annuity, group_life and other with lines 1, 2 and percentage.",
                         "Correct the Schedule G column.")
        gross = amount(FORM, "1", "gross premiums", col.get("1", "0"))
        back = amount(FORM, "2", "return premiums", col.get("2", "0"))
        try:
            pct = Decimal(str(col["percentage"]))
        except (KeyError, ArithmeticError):
            pct = None
        if pct is None or not ZERO <= pct <= Decimal("1"):
            raise refuse(FORM, "4", f"The {name} net premium percentage is required, as a decimal from 0 to 1.",
                         "Enter the section 848(c)(1) percentage.")
        cols[name] = {"1": gross, "2": back, "3": gross - back, "4": pct, "5": _cent((gross - back) * pct)}
    e = lines(FORM, {k: v for k, v in given.items() if k != "columns"}, ("7", "9", "13", "19"))
    s = dict(e)
    s["6"] = sum((c["5"] for c in cols.values()), ZERO)
    s["8"] = max(s["6"] - e["7"], ZERO) if s["6"] > ZERO else ZERO
    s["10"] = min(s["8"], e["9"])
    s["11"] = e["9"] - s["10"]
    s["12"] = max(-s["6"], ZERO)
    s["14"] = min(s["12"], e["13"])
    s["15a"] = min(s["10"], Decimal("5000000"))
    s["16"] = max(s["10"] - Decimal("10000000"), ZERO)
    s["17a"] = max(s["15a"] - s["16"], ZERO)
    s["17b"] = _cent(s["17a"] * Decimal("0.10"))
    s["18a"] = s["10"] - s["17a"]
    s["18b"] = _cent(s["18a"] * Decimal("0.0334"))
    s["20"] = s["14"] + s["17b"] + s["18b"] + e["19"]
    s["columns"] = cols
    return s


def life_company_return(*, income=None, deductions=None, investment=None, esop_interest_exclusion="0",
                        dividends=None, debt_financed_deduction="0", other_special=None, dividend_limit=None,
                        reserves=None, tax_exempt_interest="0", policy_cash_value_increase="0", schedule_g=None,
                        nol_pre_2018="0", nol_post_2017="0", surplus_inclusion="0", tax=None, camt="0",
                        credits=None, other_taxes=None, deferred=None, installment_1062="0", payments=None,
                        penalty="0", reviewed):
    require_reviewed(FORM, "1", reviewed)
    inc = lines(FORM, income, INCOME, signed=("5", "7"))
    ded = lines(FORM, deductions, DEDUCTIONS)
    inv = lines(FORM, investment, ("1", "3", "4", "5"))
    div = lines(FORM, dividends, A_DIVIDENDS)
    spec = lines(FORM, other_special, ("13", "21"))
    if type(reserves) is not dict or set(reserves) != {"beginning", "end"}:
        raise refuse(FORM, "8", "Schedule F needs the beginning and end of year reserves.", "Enter both columns.")
    begin, end = (lines(FORM, reserves[k], RESERVES) for k in ("beginning", "end"))
    k = lines(FORM, tax, K_TAX, signed=("1c",))
    cr = lines(FORM, credits, K_CREDITS, signed=("5f",))
    other = lines(FORM, other_taxes, K_OTHER)
    dfr = lines(FORM, deferred, ("10b", "10c"))
    pay = lines(FORM, payments, PAYMENTS)
    with localcontext(arithmetic_context()):
        f = {"beginning": begin, "end": end}
        f["8"] = _total(end, RESERVES) - _total(begin, RESERVES)
        f["9a"] = amount(FORM, "9a", "tax-exempt interest", tax_exempt_interest)
        f["9b"] = amount(FORM, "9b", "policy cash value increase", policy_cash_value_increase)
        f["9c"] = f["9a"] + f["9b"]
        f["11"] = _cent(f["9c"] * Decimal("0.30"))
        f["12"] = f["8"] - f["11"]
        g = _schedule_g(schedule_g)

        a = {f"{n}a": div[n] for n in A_DIVIDENDS}
        for n, pct in PERCENT.items():
            a[f"{n}c"] = _cent(div[n] * Decimal(pct))
        a["3c"] = amount(FORM, "3", "the debt-financed dividend deduction", debt_financed_deduction)
        if a["3c"] > div["3"]:
            raise refuse(FORM, "3", "The line 3 deduction is more than the line 3 dividends.", "Reduce it.")
        unlimited = sum((a[f"{n}c"] for n in ("1", "2", "3", "4", "5", "6", "7", "8", "9")), ZERO)
        b = dict(inv)
        b["2"] = a["20"] = _total(div, A_DIVIDENDS)
        b["6"] = _total(b, ("1", "2", "3", "4", "5"))
        esop = amount(FORM, "4", "the ESOP loan interest exclusion", esop_interest_exclusion)

        out = {**inc, **ded}
        out["2"] = max(-f["12"], ZERO)
        out["10"] = max(f["12"], ZERO)
        out["4"] = b["6"] - esop
        out["8"] = _total(out, ("1", "2", "3a", "3b", "4", "5", "7"))
        if ded["15b"] > ded["15a"]:
            raise refuse(FORM, "15b", "Tax-exempt interest expense is more than interest expense.", "Correct line 15b.")
        out["15c"] = ded["15a"] - ded["15b"]
        out["16"] = g["20"] if g else ZERO
        out["18"] = ded["18"] + (g["11"] if g else ZERO)
        out["19"] = _total(out, ("9", "10", "11a", "11b", "12", "13", "14", "15c", "16", "18"))
        out["20"] = out["8"] - out["19"]

        line10 = unlimited
        if dividend_limit is not None:
            line10 = min(unlimited, amount(FORM, "10", "the section 246(b) limited deduction", dividend_limit))
        elif out["20"] - unlimited >= ZERO and unlimited > out["20"] * Decimal("0.50"):
            raise refuse(FORM, "10", "The section 246(b) limit may apply to Schedule A line 10.",
                         "Complete the worksheet for Schedule A and enter the limited deduction.")
        a["10"] = line10
        a["12"] = _cent(line10 * Decimal("0.70"))
        a["13c"], a["14c"], a["17ac"], a["21"] = spec["13"], div["14"], div["17a"], spec["21"]
        a["22"] = a["12"] + a["13c"] + a["14c"] + a["17ac"] + a["21"]
        out["21a"] = a["22"]
        pre = amount(FORM, "21b", "pre-2018 NOL carryover", nol_pre_2018)
        post = amount(FORM, "21b", "post-2017 NOL carryover", nol_post_2017)
        room = max(out["20"] - out["21a"], ZERO)
        out["21b"] = min(pre + min(post, _cent(max(room - pre, ZERO) * Decimal("0.80"))), room)
        out["21c"] = out["21a"] + out["21b"]
        out["22"] = out["23"] = out["20"] - out["21c"]
        out["24"] = amount(FORM, "24", "policyholders surplus inclusion", surplus_inclusion)
        out["25"] = max(out["23"] + out["24"], out["24"])

        k["1a"] = _cent(max(out["25"], ZERO) * RATE)
        k["2"] = _total(k, ("1a",) + K_TAX)
        k["3"] = amount(FORM, "3", "corporate alternative minimum tax", camt)
        k["4"] = k["2"] + k["3"]
        k.update(cr)
        k["6"] = _total(cr, K_CREDITS)
        if k["6"] > k["4"]:
            raise refuse(FORM, "6", "Credits are more than the tax on line 4.", "Apply each credit limit first.")
        k["7"] = k["4"] - k["6"]
        k.update(other)
        k["9"] = _total(other, K_OTHER)
        k["10a"] = k["7"] + k["9"]
        k.update(dfr)
        k["11"] = k["10a"] - dfr["10b"] - dfr["10c"]
        if k["11"] < ZERO:
            raise refuse(FORM, "11", "Deferred taxes are more than the tax on line 10a.", "Check lines 10b and 10c.")
        out["26a"] = k["11"]
        out["26b"] = amount(FORM, "26b", "section 1062 installment", installment_1062)
        out.update(pay)
        out["28"] = _total(pay, PAYMENTS) - 2 * pay["27c"]
        out["29"] = amount(FORM, "29", "estimated tax penalty", penalty)
        owed = out["26a"] + out["26b"] + out["29"]
        out["30"] = max(owed - out["28"], ZERO)
        out["31"] = max(out["28"] - owed, ZERO)
    return {"page1": out, "schedule_a": a, "schedule_b": b, "schedule_f": f, "schedule_g": g, "schedule_k": k,
            "sources": dict(SOURCES)}
