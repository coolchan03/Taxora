"""Form 1120-F (2025), U.S. Income Tax Return of a Foreign Corporation: page 1, Sections I-III, Schedules C, J, W.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120f--2025.pdf (30% on Section I income and the
branch profits and excess interest taxes unless a treaty rate applies; 4% on gross transportation
income; dividends-received percentages); i1120f--2025.pdf (Schedule J line 1: 21%).

The post-2017 NOL limit of 80% of taxable income is read from i1120c--2025.pdf (also pinned).
Entered: every income and deduction amount (including lines 18 and 26 from Schedules I and H), the
effectively connected earnings and profits adjustments, U.S. net equity, the section 246(b) limited
deduction when it may apply. Treaty rates are entered and need a treaty country; eligibility is not
tested. Not built: Schedules H, I, L, M-1, M-2, P, S, V, protective returns, printing.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-F"
RATE = Decimal("0.21")
SOURCES = {
    "f1120f--2025.pdf": "1f5921961f8dee175bf892291b262f97d901fe4ae9a7e659dd4303670dbc82a8",
    "i1120f--2025.pdf": "125048137047277feff3f6046b92c5360db23b6c428f4b0e4b378efed0ffc44a",
    "i1120c--2025.pdf": "d29065d45a7de8d9865b804584b2c0417ba9bfea134fbe7b9219d1444faa11cb",
}
SECTION_I = ("1", "2a", "2b", "3", "4", "5", "6", "7", "8", "9", "10")
INCOME = ("1a", "1b", "2", "5", "6", "7", "8", "9", "10")
DEDUCTIONS = tuple(str(n) for n in range(12, 25)) + ("26", "27")
DRD = {"1": "0.50", "2": "0.65", "4": "0.233", "5": "0.267", "6": "0.50", "7": "0.65"}
DIVIDENDS = ("1", "2", "3", "4", "5", "6", "7", "9", "10", "11")
J_TAX = ("2a", "2b", "2c")
J_CREDITS = ("5a", "5b", "5c", "5d")
J_OTHER = ("8a", "8b", "8c", "8d", "8e", "8f")
PAYMENTS = ("5a", "5b", "5c", "5e", "5f", "5g", "5j", "5k")


def _cent(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _total(values, keys):
    return sum((values[k] for k in keys), ZERO)


def _rate(line, given, statutory, country):
    if given is None:
        return Decimal(statutory)
    try:
        rate = Decimal(str(given))
    except ArithmeticError:
        rate = None
    if rate is None or not rate.is_finite() or not ZERO <= rate <= Decimal(statutory):
        raise refuse(FORM, line, f"The rate must be from 0 to {statutory} (as a decimal).", "Correct the rate.")
    if rate != Decimal(statutory) and not (country and str(country).strip()):
        raise refuse(FORM, line, "A reduced rate needs the treaty country.", "Enter the treaty country.")
    return rate


def _section_i(rows, country):
    out = {}
    for line, row in dict(rows or {}).items():
        if line not in SECTION_I or type(row) is not dict or set(row) - {"gross", "rate", "withheld"}:
            raise refuse(FORM, str(line), "Section I rows are lines 1-10 with gross, rate and withheld.",
                         "Correct the Section I row.")
        gross = amount(FORM, line, "gross amount", row.get("gross", "0"))
        rate = _rate(line, row.get("rate"), "0.04" if line == "9" else "0.30", country)
        out[line] = {"b": gross, "c": rate, "d": _cent(gross * rate),
                     "e": amount(FORM, line, "tax withheld", row.get("withheld", "0"))}
    return out


def _branch_tax(given, line29, line18, country):
    e = lines(FORM, {k: v for k, v in given.items() if k not in ("rate_profits", "rate_interest")},
              ("2", "4a", "4b", "4e", "7b", "8", "9b"), signed=("2", "4a", "4b", "7b"))
    out = dict(e)
    out["1"] = line29
    out["3"] = line29 + e["2"]
    if e["4a"] >= e["4b"]:
        out["4c"] = e["4a"] - e["4b"]
        out["5"] = max(out["3"] - out["4c"], ZERO)
    else:
        out["4d"] = e["4b"] - e["4a"]
        out["5"] = max(out["3"] + min(out["4d"], e["4e"]), ZERO)
    out["6"] = _cent(out["5"] * _rate("6", given.get("rate_profits"), "0.30", country))
    out["7a"] = line18
    out["7c"] = line18 + e["7b"]
    out["9a"] = max(out["7c"] - e["8"], ZERO)
    if e["9b"] > out["9a"]:
        raise refuse(FORM, "9b", "Line 9b is more than line 9a.", "Correct line 9b.")
    out["9c"] = out["9a"] - e["9b"]
    out["10"] = _cent(out["9c"] * _rate("10", given.get("rate_interest"), "0.30", country))
    return out


def foreign_corporation_return(*, trade_or_business, section_i=None, treaty_country=None, income=None,
                               deductions=None, dividends=None, debt_financed_deduction="0",
                               utility_dividends_paid_deduction="0", dividend_limit=None, nol_pre_2018="0",
                               nol_post_2017="0", tax=None, camt="0", credits=None, other_taxes=None,
                               branch=None, installment_1062="0", payments=None, partnership_withholding="0",
                               schedule_w_line_3="0", penalty="0", reviewed):
    require_reviewed(FORM, "1", reviewed)
    if type(trade_or_business) is not bool:
        raise refuse(FORM, "K", "Answer question K(1): was there a U.S. trade or business?", "Set yes or no.")
    if not trade_or_business and any(v is not None for v in (income, deductions, dividends, branch)):
        raise refuse(FORM, "29", "With no U.S. trade or business, Sections II and III are not completed here.",
                     "Remove them, or answer K(1) yes. Protective returns are not built.")
    sec_i = _section_i(section_i, treaty_country)
    inc = lines(FORM, income, INCOME, signed=("8", "9", "10"))
    ded = lines(FORM, deductions, DEDUCTIONS)
    div = lines(FORM, dividends, DIVIDENDS)
    j = lines(FORM, tax, J_TAX)
    cr = lines(FORM, credits, J_CREDITS)
    other = lines(FORM, other_taxes, J_OTHER)
    pay = lines(FORM, payments, PAYMENTS)
    with localcontext(arithmetic_context()):
        line11_i = sum((r["d"] for r in sec_i.values()), ZERO)
        line12_i = sum((r["e"] for r in sec_i.values()), ZERO)

        c = {f"{n}a": div[n] for n in DIVIDENDS}
        for n, pct in DRD.items():
            c[f"{n}c"] = _cent(div[n] * Decimal(pct))
        c["3c"] = amount(FORM, "3", "the debt-financed dividend deduction", debt_financed_deduction)
        if c["3c"] > div["3"]:
            raise refuse(FORM, "3", "The line 3 deduction is more than the line 3 dividends.", "Reduce it.")
        c["13"] = _total(div, DIVIDENDS)

        out = {**inc, **ded}
        out["1c"] = inc["1a"] - inc["1b"]
        out["3"] = out["1c"] - inc["2"]
        out["4"] = c["13"]
        out["11"] = out["3"] + out["4"] + _total(inc, ("5", "6", "7", "8", "9", "10"))
        out["18"] = ded["18"]
        out["28"] = _total(ded, DEDUCTIONS)
        out["29"] = out["11"] - out["28"]

        unlimited = sum((c[f"{n}c"] for n in ("1", "2", "3", "4", "5", "6", "7")), ZERO)
        limited = unlimited
        if dividend_limit is not None:
            limited = min(unlimited, amount(FORM, "8", "the limited dividend deduction", dividend_limit))
        elif out["29"] - unlimited >= ZERO and unlimited > out["29"] * Decimal("0.50"):
            raise refuse(FORM, "8", "The section 246(b) limit may apply to Schedule C line 8.",
                         "Figure the limit and enter the limited deduction.")
        c["8c"] = limited
        c["12c"] = amount(FORM, "12", "the public utility dividends paid deduction", utility_dividends_paid_deduction)
        c["14"] = c["8c"] + c["12c"]
        out["30b"] = c["14"]
        pre = amount(FORM, "30a", "pre-2018 NOL carryover", nol_pre_2018)
        post = amount(FORM, "30a", "post-2017 NOL carryover", nol_post_2017)
        room = max(out["29"] - out["30b"], ZERO)
        out["30a"] = min(pre + min(post, _cent(max(room - pre, ZERO) * Decimal("0.80"))), room)
        out["30c"] = out["30a"] + out["30b"]
        out["31"] = out["29"] - out["30c"]

        j["1"] = _cent(max(out["31"], ZERO) * RATE)
        j["3"] = amount(FORM, "3", "corporate alternative minimum tax", camt)
        j["4"] = j["1"] + _total(j, J_TAX) + j["3"]
        j.update(cr)
        j["6"] = _total(cr, J_CREDITS)
        if j["6"] > j["4"]:
            raise refuse(FORM, "6", "Credits are more than the tax on line 4.", "Apply each credit limit first.")
        j["7"] = j["4"] - j["6"]
        j.update(other)
        j["8z"] = _total(other, J_OTHER)
        j["9"] = j["7"] + j["8z"]

        sec_iii = None
        if trade_or_business:
            if type(branch) is not dict:
                raise refuse(FORM, "4a", "Section III is required: U.S. net equity and branch interest.",
                             "Enter the branch profits and excess interest amounts.")
            sec_iii = _branch_tax(branch, out["29"], out["18"], treaty_country)

        page = {"1": line11_i, "2": j["9"], "3": sec_iii["6"] + sec_iii["10"] if sec_iii else ZERO}
        page["4a"] = page["1"] + page["2"] + page["3"]
        page["4b"] = amount(FORM, "4b", "section 1062 installment", installment_1062)
        page.update(pay)
        page["5i"] = line12_i + amount(FORM, "5i", "Forms 8288-A and 8805 withholding", partnership_withholding)
        page["5z"] = _total(pay, PAYMENTS) - 2 * pay["5c"] + page["5i"]
        page["6"] = amount(FORM, "6", "estimated tax penalty", penalty)
        owed = page["4a"] + page["4b"] + page["6"]
        page["7"] = max(owed - page["5z"], ZERO)
        page["8a"] = max(page["5z"] - owed, ZERO)
        w = {"1": page["5i"], "2": page["1"],
             "3": amount(FORM, "3", "Schedule W line 3", schedule_w_line_3)}
        if w["3"] > page["2"]:
            raise refuse(FORM, "3", "Schedule W line 3 is more than the tax on page 1 line 2.", "Correct it.")
        w["4"] = w["2"] + w["3"]
        w["5"] = max(w["1"] - w["4"], ZERO)
        w["6"] = page["8a"]
        w["7"] = page["8b"] = min(w["5"], w["6"])
    return {"page1": page, "section_i": {"rows": sec_i, "11": line11_i, "12": line12_i},
            "section_ii": out if trade_or_business else None, "schedule_c": c, "schedule_j": j,
            "section_iii": sec_iii, "schedule_w": w, "sources": dict(SOURCES)}
