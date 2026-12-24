"""Form 1120-C (2025), U.S. Income Tax Return for Cooperative Associations: page 1 and Schedules G, H, J.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120c--2025.pdf; i1120c--2025.pdf (line 26a and 27: the
NOL deduction is pre-2018 carryovers plus post-2017 carryovers up to 80% of taxable income figured
without the NOL and section 199A deductions, and no more than taxable income after special deductions;
line 27 is not less than Schedule G line 10, column (b); line 1a: 21%). Schedule G is not required
when total receipts and total assets are both under $250,000 (Schedule K, question 14).

Schedule C dividends reuse the reviewed Form 1120 Schedule C workpaper (same lines and percentages);
other inclusions on Schedule C lines 14-20 are one entered total. Every other amount is a reviewed
entry. Not built: Schedules K, L, M-1, M-2, Merchant Marine fund, inversion gain floor, printing.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-C"
RATE = Decimal("0.21")
SMALL = Decimal("250000")
SOURCES = {
    "f1120c--2025.pdf": "c61543e2b4c816b0ae999e0785668112a523949fdfd346f17ce28cca6f66cd73",
    "i1120c--2025.pdf": "d29065d45a7de8d9865b804584b2c0417ba9bfea134fbe7b9219d1444faa11cb",
}
INCOME = ("1a", "1b", "2", "5", "6", "7", "8", "9")
DEDUCTIONS = tuple(str(n) for n in range(11, 24))
SCHEDULE_H = ("1", "2", "3a", "3b", "3c", "3d", "4")
G_LINES = ("1", "2", "4", "6a", "6b", "8", "9a", "9b")
J_TAX = ("1b", "1c", "1d", "1e", "1z")
J_CREDITS = ("5a", "5b", "5c", "5d", "5e", "5z")
J_OTHER = ("8a", "8b", "8c", "8z")
PAYMENTS = ("30a", "30b", "30c", "30d", "30e", "30f", "30g", "30h", "30i", "30z")


def _cent(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _total(values, keys):
    return sum((values[k] for k in keys), ZERO)


def cooperative_return(*, income, deductions=None, section_521=False, schedule_h=None, schedule_c=None,
                       other_inclusions="0", nol_pre_2018="0", nol_post_2017="0", total_assets,
                       schedule_g=None, camt="0", tax=None, credits=None, other_taxes=None,
                       deferred=None, installment_1062="0", payments=None, penalty="0", reviewed):
    require_reviewed(FORM, "1a", reviewed)
    inc = lines(FORM, income, INCOME, signed=("7", "8", "9"))
    ded = lines(FORM, deductions, DEDUCTIONS)
    h = lines(FORM, schedule_h, SCHEDULE_H)
    if section_521 is not True and (h["1"] or h["2"]):
        raise refuse(FORM, "1", "Schedule H lines 1 and 2 are for section 521 cooperatives only.",
                     "Remove them, or set section_521.")
    j = lines(FORM, tax, J_TAX, signed=("1c",))
    cr = lines(FORM, credits, J_CREDITS)
    other = lines(FORM, other_taxes, J_OTHER)
    dfr = lines(FORM, deferred, ("10b", "10z"))
    pay = lines(FORM, payments, PAYMENTS)
    with localcontext(arithmetic_context()):
        out = {**inc, **ded}
        out["1c"] = inc["1a"] - inc["1b"]
        out["3"] = out["1c"] - inc["2"]
        schc, special, dividends = None, ZERO, ZERO
        if schedule_c is not None:
            dividends = sum((amount(FORM, "4", "a Schedule C dividend", r.get("amount"))
                             for r in schedule_c.get("dividends", ()) if type(r) is dict), ZERO)
        included = amount(FORM, "4", "other inclusions", other_inclusions)
        out["4"] = dividends + included
        out["10"] = out["3"] + out["4"] + _total(inc, ("5", "6", "7", "8", "9"))
        out["24"] = _total(ded, DEDUCTIONS)
        out["25a"] = out["10"] - out["24"]
        h["5"] = _total(h, ("1", "2", "3a", "3b", "3c", "3d")) - h["4"]
        out["25b"] = h["5"]
        out["25c"] = out["25a"] - out["25b"]
        if schedule_c is not None:
            from taxora import form1120_schedule_c  # imported on use: it loads the pinned-source registry
            schc = form1120_schedule_c.compute(workpaper=schedule_c, line28=str(out["25c"]),
                                               line4_dividends=str(dividends))
            if included and schc["section246b_limitation_applies"]:
                raise refuse(FORM, "26b", "The section 246(b) limit with other Schedule C inclusions is not built.",
                             "Figure Schedule C outside Taxora for this cooperative.")
            special = schc["line24"]
        out["26b"] = special
        pre = amount(FORM, "26a", "pre-2018 NOL carryover", nol_pre_2018)
        post = amount(FORM, "26a", "post-2017 NOL carryover", nol_post_2017)
        after_special = max(out["25c"] - special, ZERO)
        eighty_base = max(out["25c"] - special + ded["22"] - pre, ZERO)
        out["26a"] = min(pre + min(post, _cent(eighty_base * Decimal("0.80"))), after_special)
        out["26c"] = out["26a"] + out["26b"]
        out["27"] = out["25c"] - out["26c"]

        receipts = inc["1a"] + out["4"] + _total(inc, ("5", "6", "7", "8", "9"))
        assets = amount(FORM, "7", "total assets", total_assets)
        g_out = None
        if schedule_g is None:
            if receipts >= SMALL or assets >= SMALL:
                raise refuse(FORM, "1", "Schedule G is required: receipts or assets are $250,000 or more.",
                             "Enter the patronage and nonpatronage columns.")
        else:
            if type(schedule_g) is not dict or set(schedule_g) != {"patronage", "nonpatronage"}:
                raise refuse(FORM, "1", "Schedule G needs the patronage and nonpatronage columns.",
                             "Enter both columns.")
            g_out = {}
            for name, given in schedule_g.items():
                c = lines(FORM, given, G_LINES, signed=("4", "8"))
                c["3"] = c["1"] - c["2"]
                c["5"] = c["3"] + c["4"]
                c["6c"] = c["6a"] + c["6b"]
                c["7"] = c["5"] - c["6c"]
                if c["9a"] > max(c["7"] - c["8"] - c["9b"], ZERO):
                    raise refuse(FORM, "9a", f"The {name} NOL deduction is more than that column's income.",
                                 "A patronage loss cannot offset nonpatronage income; correct line 9a.")
                c["10"] = c["7"] - c["8"] - c["9a"] - c["9b"]
                g_out[name] = c
            for line, expected, page in (("5", out["10"], "page 1 line 10"), ("6c", out["24"], "page 1 line 24"),
                                         ("8", out["25b"], "page 1 line 25b"),
                                         ("9a", out["26a"], "line 26a"), ("9b", out["26b"], "line 26b")):
                if sum((c[line] for c in g_out.values()), ZERO) != expected:
                    raise refuse(FORM, line, f"Schedule G line {line} columns do not add to {page} ({expected}).",
                                 f"Correct the Schedule G line {line} split.")
            g_out["11"] = g_out["patronage"]["10"] + g_out["nonpatronage"]["10"]
            g_out["12"] = max(-g_out["patronage"]["10"], ZERO)
            g_out["13"] = max(-g_out["nonpatronage"]["10"], ZERO)
            out["27"] = max(out["27"], g_out["nonpatronage"]["10"])

        j["1a"] = _cent(max(out["27"], ZERO) * RATE)
        j["2"] = j["1a"] + _total(j, J_TAX)
        j["3"] = amount(FORM, "3", "corporate alternative minimum tax", camt)
        j["4"] = j["2"] + j["3"]
        j.update(cr)
        j["6"] = _total(cr, J_CREDITS)
        if j["6"] > j["4"]:
            raise refuse(FORM, "6", "Credits are more than the tax on line 4.", "Apply each credit limit first.")
        j["7"] = j["4"] - j["6"]
        j.update(other)
        j["9"] = _total(other, J_OTHER)
        j["10a"] = j["7"] + j["9"]
        j.update(dfr)
        j["11"] = j["10a"] - dfr["10b"] - dfr["10z"]
        if j["11"] < ZERO:
            raise refuse(FORM, "11", "Deferred taxes are more than the tax on line 10a.", "Check lines 10b and 10z.")
        out["28"] = j["11"]
        out["29"] = amount(FORM, "29", "section 1062 installment", installment_1062)
        out.update(pay)
        out["31"] = _total(pay, PAYMENTS) - 2 * pay["30c"]
        out["32"] = amount(FORM, "32", "estimated tax penalty", penalty)
        owed = out["28"] + out["29"] + out["32"]
        out["33"] = max(owed - out["31"], ZERO)
        out["34"] = max(out["31"] - owed, ZERO)
    return {"page1": out, "schedule_c": schc, "schedule_g": g_out, "schedule_h": h, "schedule_j": j,
            "sources": dict(SOURCES)}
