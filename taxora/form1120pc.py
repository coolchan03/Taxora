"""Form 1120-PC (2025), U.S. Property and Casualty Insurance Company Income Tax Return.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120pc--2025.pdf; i1120pc--2025.pdf (Schedule F line
13: 25% of line 12; Schedule H line 6: no section 833 deduction below an 85% medical loss ratio, and no
more than taxable income without it; line 3a: 21%; the 80% NOL limit does not apply to non-life insurers).

Built: page 1, Schedules A, B (with the Part II investment expense limit), C, E, F, H. Schedule E lines
2a-2d and 4a-4d take the unearned premiums themselves; Taxora applies 100%, 90% and 80% (line c is the
discounted amount). Entered: the section 246(b) worksheet result when it may apply, the debt-financed
dividend deduction, Schedule G line 12 (g). Not built: Schedules I, L, M-1, M-2, the section 831(b)
eligibility and diversification tests, loss reserve discounting, printing.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-PC"
RATE = Decimal("0.21")
SOURCES = {
    "f1120pc--2025.pdf": "736a2d5b952fc1430a3f2caefec0ad70a9dc861d651d0f7642e41f7d3f148915",
    "i1120pc--2025.pdf": "ba72da5a5a74b44bb1c1eb37744c91555a4043887c4456f8cf40600dd70e65b6",
}
DIVIDENDS = tuple(str(n) for n in range(1, 12)) + ("12a", "12b", "12c", "13", "14", "16")
DRD = {"1": ("18", "0.50"), "2": ("19", "0.65"), "4": ("21", "0.233"), "5": ("22", "0.267"),
       "6": ("23", "0.50"), "7": ("24", "0.65"), "8": ("25", "1")}
A_INCOME = ("4", "5", "6", "7", "8", "9", "10", "11", "13")
A_DEDUCT = ("15", "16", "17", "18", "19", "20a", "20b", "21", "22", "23", "24", "25", "28", "29", "30", "31")
B_INCOME = ("3", "4", "5", "6", "7")
B_DEDUCT = ("9", "10", "11", "12", "13", "14", "15", "17")
PAGE_TAX = ("3b", "3c", "3d", "3e", "3z")
CREDITS = ("8a", "8b", "8c", "8d", "8e")
PAYMENTS = ("16a", "16b", "16c", "16d", "16e", "16f", "16g", "16z")


def _cent(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _total(values, keys):
    return sum((values[k] for k in keys), ZERO)


def _schedule_c(dividends, subject, debt_financed, section250):
    total = lines(FORM, dividends, DIVIDENDS)
    sub = lines(FORM, subject, DIVIDENDS)
    for n in DIVIDENDS:
        if sub[n] > total[n]:
            raise refuse(FORM, n, f"Schedule C line {n} column (a) is more than column (b).", "Correct column (a).")
    debt = lines(FORM, debt_financed, ("a", "b"))
    if debt["b"] > total["3"] or debt["a"] > debt["b"]:
        raise refuse(FORM, "20", "The line 20 deduction is more than the line 3 dividends.", "Correct line 20.")
    c = {"dividends": total, "subject": sub, "17": _total(total, DIVIDENDS), "20a": debt["a"], "20b": debt["b"]}
    for n, (line, pct) in DRD.items():
        c[line + "a"] = _cent(sub[n] * Decimal(pct))
        c[line + "b"] = _cent(total[n] * Decimal(pct))
    for col in "ab":
        c["26" + col] = sum((c[line + col] for line in ("18", "19", "20", "21", "22", "23", "24", "25")), ZERO)
    c["28"] = amount(FORM, "28", "the section 250 deduction", section250)
    return c


def _finish_c(c, base, dividend_limit):
    """Apply the section 246(b) limit to line 26, then lines 27 and 30. ``base`` is income before it."""
    unlimited = c["26b"]
    if dividend_limit is not None:
        limited = min(unlimited, amount(FORM, "26", "the section 246(b) limited deduction", dividend_limit))
        if limited < unlimited:
            c["26a"] = min(c["26a"], limited)
            c["26b"] = limited
    elif base - unlimited >= ZERO and unlimited > base * Decimal("0.50"):
        raise refuse(FORM, "26", "The section 246(b) limit may apply to Schedule C line 26.",
                     "Complete the worksheet for Schedule C and enter the limited deduction.")
    c["27"] = c["26a"] + c["subject"]["9"]
    c["30"] = c["26b"] + c["dividends"]["9"] + c["dividends"]["10"] + c["dividends"]["12a"] + c["28"]


def _underwriting(premiums, losses, interest_exempt, cash_value, c):
    if type(premiums) is not dict or type(losses) is not dict:
        raise refuse(FORM, "1", "Schedules E and F are required.", "Enter premiums and losses.")
    keys = ("2a", "2b", "2c", "2d", "4a", "4b", "4c", "4d")
    e = lines(FORM, premiums, ("1", "6") + keys, signed=("6",))
    factor = {"a": "1", "b": "0.90", "c": "1", "d": "0.80"}
    for k in keys:
        e[k] = _cent(e[k] * Decimal(factor[k[1]]))
    e["2e"] = _total(e, ("2a", "2b", "2c", "2d"))
    e["3"] = e["1"] + e["2e"]
    e["4e"] = _total(e, ("4a", "4b", "4c", "4d"))
    e["5"] = e["3"] - e["4e"]
    e["7"] = e["5"] + e["6"]
    f = lines(FORM, losses, ("1", "2a", "2b", "4a", "4b", "6", "7"))
    f["2c"] = f["2a"] + f["2b"]
    f["3"] = f["1"] + f["2c"]
    f["4c"] = f["4a"] + f["4b"]
    f["5"] = f["3"] - f["4c"]
    f["8"] = f["5"] + f["6"] - f["7"]
    f["9"], f["11"] = interest_exempt, cash_value
    return e, f


def property_casualty_return(*, election_831b=False, premiums=None, losses=None, policy_cash_value_increase="0",
                             dividends=None, dividends_subject=None, debt_financed=None, section250="0",
                             dividend_limit=None, interest=None, income=None, deductions=None, section833=None,
                             special_accounts_deduction="0", nol_carryover="0", investment=None,
                             investment_deductions=None, invested_assets=None, tax=None, reciprocal_tax="0",
                             camt="0", credits=None, foreign_tax="0", phc_tax="0", other_taxes=None,
                             installment_1062="0", payments=None, penalty="0", reviewed):
    require_reviewed(FORM, "1", reviewed)
    c = _schedule_c(dividends, dividends_subject, debt_financed, section250)
    intr = lines(FORM, interest, ("received", "tax_exempt", "amortization", "tax_exempt_amortization"))
    page_tax = lines(FORM, tax, PAGE_TAX)
    cr = lines(FORM, credits, CREDITS)
    other = lines(FORM, other_taxes, ("13a", "13b", "13z"))
    pay = lines(FORM, payments, PAYMENTS)
    with localcontext(arithmetic_context()):
        a = b = e = f = h = None
        taxable_interest = ((intr["received"] - intr["tax_exempt"])
                            - (intr["amortization"] - intr["tax_exempt_amortization"]))
        if election_831b is True:
            if any(v is not None for v in (premiums, losses, income, deductions, section833)):
                raise refuse(FORM, "2", "A section 831(b) electing company uses Schedule B, not Schedule A.",
                             "Remove the Schedule A entries.")
            b = lines(FORM, investment, B_INCOME, signed=("5", "7"))
            d = lines(FORM, investment_deductions, B_DEDUCT)
            b.update(d)
            b["1d"], b["2"] = taxable_interest, c["17"]
            b["8"] = _total(b, ("1d", "2") + B_INCOME)
            b["16"] = _total(d, ("9", "10", "11", "12", "13", "14", "15"))
            if invested_assets is not None:
                p = lines(FORM, invested_assets, ("31a", "31b"))
                b["32"] = p["31a"] + p["31b"]
                b["33"] = _cent(b["32"] / 2)
                b["34"] = _cent(b["33"] * Decimal("0.0025"))
                b["35"] = intr["received"] + b["8"] - b["1d"] - intr["tax_exempt_amortization"] - b["16"]
                b["36"] = _cent(b["33"] * Decimal("0.0375"))
                b["37"] = max(b["35"] - b["36"], ZERO)
                b["38"] = _cent(b["37"] * Decimal("0.25"))
                b["39"] = b["34"] + b["38"]
                if d["17"] > b["39"]:
                    raise refuse(FORM, "17", "Investment expenses are more than the Part II limit on line 39.",
                                 "Reduce Schedule B line 17.")
            b["18"] = b["16"] + d["17"]
            b["19"] = b["8"] - b["18"]
            _finish_c(c, b["19"], dividend_limit)
            b["20"] = c["30"]
            b["21"] = b["19"] - b["20"]
            line1, line2, base = ZERO, b["21"], b["21"]
        else:
            if investment is not None or investment_deductions is not None or invested_assets is not None:
                raise refuse(FORM, "2", "Schedule B is only for a section 831(b) electing company.",
                             "Remove it or set election_831b.")
            a = lines(FORM, income, A_INCOME, signed=("6", "7", "9", "10", "11", "13"))
            d = lines(FORM, deductions, A_DEDUCT)
            a.update(d)
            exempt = intr["tax_exempt"] - intr["tax_exempt_amortization"]
            cash = amount(FORM, "11", "policy cash value increase", policy_cash_value_increase)
            e, f = _underwriting(premiums, losses, exempt, cash, c)
            a["1"], a["2"], a["3d"] = e["7"], c["17"], taxable_interest
            a["14"] = _total(a, ("1", "2", "3d") + A_INCOME)
            if d["20b"] > d["20a"]:
                raise refuse(FORM, "20b", "Tax-exempt interest expense is more than interest expense.", "Correct line 20b.")
            a["20c"] = d["20a"] - d["20b"]
            rest = _total(d, ("15", "16", "17", "18", "19", "21", "22", "23", "24", "25", "28", "29", "30", "31"))
            a["34b"] = amount(FORM, "34b", "special accounts deduction", special_accounts_deduction)

            def before_dividends(line10):
                f["10"] = line10
                f["12"] = f["9"] + f["10"] + f["11"]
                f["13"] = _cent(f["12"] * Decimal("0.25"))
                f["14"] = f["8"] - f["13"]
                a["26"] = f["14"]
                a["32"] = rest + a["20c"] + a["26"]
                a["33"] = a["14"] - a["32"]
                return a["33"] - a["34b"]

            # Losses incurred depend on the dividend deduction (line 10), so figure the limit first.
            _finish_c(c, before_dividends(c["26a"] + c["subject"]["9"]), dividend_limit)
            without_833 = before_dividends(c["27"])
            a["36a"] = c["30"]
            a["34a"] = ZERO
            nol = amount(FORM, "36b", "NOL carryover", nol_carryover)
            if section833 is not None:
                h = lines(FORM, {k: v for k, v in section833.items() if k != "mlr_met"}, ("1", "2", "5"))
                if type(section833.get("mlr_met")) is not bool:
                    raise refuse(FORM, "6", "Say whether the 85% medical loss ratio was met.", "Set mlr_met.")
                h["3"] = h["1"] + h["2"]
                h["4"] = _cent(h["3"] * Decimal("0.25"))
                room = max(without_833 - a["36a"] - min(nol, max(without_833 - a["36a"], ZERO)), ZERO)
                h["6"] = min(max(h["4"] - h["5"], ZERO), room) if section833["mlr_met"] else ZERO
                a["34a"] = h["6"]
            a["34c"] = a["34a"] + a["34b"]
            a["35"] = a["33"] - a["34c"]
            a["36b"] = min(nol, max(a["35"] - a["36a"], ZERO))
            a["36c"] = a["36a"] + a["36b"]
            a["37"] = a["35"] - a["36c"]
            line1, line2, base = a["37"], ZERO, a["37"]

        out = {"1": line1, "2": line2, **page_tax}
        out["3a"] = _cent(max(base, ZERO) * RATE)
        out["4"] = _total(out, ("3a",) + PAGE_TAX)
        out["5"] = amount(FORM, "5", "reciprocal tax", reciprocal_tax)
        out["6"] = amount(FORM, "6", "corporate alternative minimum tax", camt)
        out["7"] = out["4"] + out["5"] + out["6"]
        out.update(cr)
        out["9"] = _total(cr, CREDITS)
        if out["9"] > out["7"]:
            raise refuse(FORM, "9", "Credits are more than the tax on line 7.", "Apply each credit limit first.")
        out["10"] = out["7"] - out["9"]
        out["11"] = amount(FORM, "11", "tax on income not connected with U.S. business", foreign_tax)
        out["12"] = amount(FORM, "12", "personal holding company tax", phc_tax)
        out.update(other)
        out["14"] = _total(other, ("13a", "13b", "13z"))
        out["15a"] = _total(out, ("10", "11", "12", "14"))
        out["15b"] = amount(FORM, "15b", "section 1062 installment", installment_1062)
        out.update(pay)
        out["17"] = _total(pay, PAYMENTS) - 2 * pay["16c"]
        out["18"] = amount(FORM, "18", "estimated tax penalty", penalty)
        owed = out["15a"] + out["15b"] + out["18"]
        out["19"] = max(owed - out["17"], ZERO)
        out["20"] = max(out["17"] - owed, ZERO)
    return {"page1": out, "schedule_a": a, "schedule_b": b, "schedule_c": c, "schedule_e": e,
            "schedule_f": f, "schedule_h": h, "sources": dict(SOURCES)}
