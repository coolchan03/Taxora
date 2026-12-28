"""Virginia 2025 Form 500 (corporation) with Schedules 500A and 500ADJ, and Form 502 (pass-through entity) with Schedules 502A and 502ADJ.

Sources (pinned in data/va-2025-sources-sha256.json): 500-2025.pdf, 500a-2025.pdf, 500adj-2025.pdf, 502-2025.pdf, 502a-2025.pdf, 502adj-2025.pdf and
the instructions 500i2.pdf and 502i2.pdf.
  Form 500: federal taxable income + additions - subtractions - savings and loan bad debts; 6% of it, or of Schedule 500A line 3(j).
  Schedules 500A/502A: one factor (Virginia / total), or property + payroll + 2 x sales divided by 4, less one for each of property and payroll
  without a total.
  Form 502: income, additions, subtractions and credits passed to owners; the withholding balance, 2% a month extension penalty (at most 12%),
  or 30% late payment penalty with the $1,200 late filing penalty.
Readings: the forms give no rounding rule for percentages, so four decimals of a percent are kept. A multi-factor business without sales is refused:
  the form does not say how the doubled factor is then left out.
Refused: unreviewed input, reserved lines, nonrefundable credits above the tax, dividends allocated to Virginia above total dividends, a credit to
  2026 above the overpayment, an extension penalty together with the late filing penalties.
Entered, not computed: credits (Schedule 500CR), penalty and interest of Form 500, Form 500C, interest of Form 502, withholding due (Schedules VK-1).
Not built: Schedules 500AB, 500AC, 500EL, 500T, 500HS, 500CR, VK-1 pages, Forms 502PTET and 765.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, count, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE, LATE_FILING = Decimal("0.06"), Decimal(1200)
_FACTORS = form_lines("total Total; virginia Virginia")
_CODES = rows(("code", "Code", "text"), ("amount", "Amount"), limit=4)
_CREDITS = ("1 State income tax paid; 2 Neighborhood assistance; 3 Biodiesel and green diesel fuels; 4 Recyclable materials equipment;"
            " 5 Vehicle emissions testing equipment; 6 Major business facility job; 7 Waste motor oil burning equipment; 8 Riparian forest buffer;"
            " 12 Historic rehabilitation; 13 Land preservation; 14 Qualified equity and subordinated debt; 15 Communities of opportunity;"
            " 17 Farm wineries and vineyards; 21 Livable home; 23 Education improvement scholarships; 25 Food donation; 26 Worker training;"
            " 27 Virginia housing opportunity")
ENTRY_TABLES = {
    "additions": form_lines("1 Conformity: depreciation; 2 Conformity: other; 3 Schedule 500AB; 4 Net income taxes; 5 Interest of other states;"
                            " 6a Other; 6b Other; 6c Other"),
    "subtractions": form_lines("1 Conformity: depreciation; 2 Conformity: other; 3 United States obligations; 4 Foreign dividend gross-up;"
                               " 5 Income tax refunds; 6 Subpart F and GILTI; 7 Foreign source income; 8 Dividends of 50% owned corporations;"
                               " 9a Other; 9b Other; 9c Other"),
    "single_factor": _FACTORS, "property_factor": _FACTORS, "payroll_factor": _FACTORS, "sales_factor": _FACTORS,
    "vk1_withholding": rows(("entity_fein", "Entity FEIN", "text"), ("amount", "Withholding"), ("recipient_fein", "Recipient FEIN", "text"), limit=18),
    "pte_additions": form_lines("8 Conformity: depreciation; 9 Conformity: other; 10 Net income tax deducted; 11 Interest of other states"),
    "pte_subtractions": form_lines("14 Conformity: depreciation; 15 Conformity: other; 16 United States obligations"),
    "other_additions": _CODES, "other_subtractions": _CODES, "nonrefundable_credits_passed": form_lines(_CREDITS),
    "refundable_credits_passed": form_lines("1 Agricultural best management practices; 7 Motion picture production;"
                                            " 9 Conservation tillage and precision agriculture equipment")}
ENTRY_CAPTIONS = {"additions": "Schedule 500ADJ Section A additions", "subtractions": "Schedule 500ADJ Section B subtractions",
                  "pte_additions": "Additions (Form 502 lines 8 to 11)", "pte_subtractions": "Subtractions (Form 502 lines 14 to 16)",
                  "late_return": "Filed after the extended due date", "extension_penalty_months": "Months of extension penalty (2% each)"}


def _pct(p, label, table):
    t = table or dict()
    if set(t) - {"total", "virginia"}:
        raise refuse('State VA 500 502', 'n/a', f"{p} {label} has only the total and the Virginia amount.", f"{p} {label} has only the total and the Virginia amount.")
    total, va = nonneg(p, label, t.get("total", 0)), nonneg(p, label, t.get("virginia", 0))
    if va > total:
        raise refuse('State VA 500 502', 'n/a', f"{p} {label}: Virginia cannot be more than the total.", f"{p} {label}: Virginia cannot be more than the total.")
    return total, va, ratio(va, total, 6) * 100


def _factor(p, s, single, prop, payroll, sales):
    """Section B: returns the percentage, or None for a business wholly in Virginia."""
    if single:
        if prop or payroll or sales:
            raise refuse('State VA 500 502', 'n/a', f"{p}: use the single factor or the three factors, not both.", f"{p}: use the single factor or the three factors, not both.")
        s["1a"], s["1b"], s["1c"] = _pct(p, "single factor", single)
        if not s["1a"]:
            raise refuse('State VA 500 502', 'n/a', f"{p}: the single factor needs a total.", f"{p}: the single factor needs a total.")
        return s["1c"]
    if not (prop or payroll or sales):
        return None
    for line, label, table in (("2a", "property factor", prop), ("2b", "payroll factor", payroll), ("2c", "sales factor", sales)):
        s[line + "a"], s[line + "b"], s[line + "c"] = _pct(p, label, table)
    if not s["2ca"]:
        raise refuse('State VA 500 502', 'n/a', f"{p}: the double-weighted formula needs the total sales.", f"{p}: the double-weighted formula needs the total sales.")
    s["2d"] = s["2cc"] * 2
    s["2e"] = s["2ac"] + s["2bc"] + s["2d"]
    s["2f"] = (s["2e"] / (4 - (not s["2aa"]) - (not s["2ba"]))).quantize(Decimal("0.0001"))
    return s["2f"]


def compute_va500(*, federal_taxable_income="0", additions=None, subtractions=None, savings_and_loan_bad_debts=0, single_factor=None,
                  property_factor=None, payroll_factor=None, sales_factor=None, total_dividends=0, dividends_allocated_to_virginia=0,
                  nonapportionable_investment_income=0, nonapportionable_investment_loss=0, nonrefundable_credits=0, estimated_payments=0,
                  extension_payment=0, refundable_credits=0, vk1_withholding=(), penalty=0, interest=0, form_500c_charge=0, credit_to_2026=0,
                  amended=False, original_payments=0, original_overpayment=0, reviewed=False):
    require_state_package("VA")
    p = "Virginia Form 500"
    if not reviewed:
        raise refuse('State VA 500 502', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    adj = Sheet(p + " Schedule 500ADJ", "a")
    adj.typed(additions, "3 4 5 6a 6b 6c", "1 2", label="addition line")
    adj.total("7", "1:5 6a 6b 6c")
    adj.pre = "b"
    adj.typed(subtractions, "3 4 5 6 7 8 9a 9b 9c", "1 2", label="subtraction line")
    adj.total("10", "1:8 9a 9b 9c")
    s = Sheet(p)
    s["1"], s["2"], s["4"] = signed(federal_taxable_income), adj["a7"], adj["b10"]
    s.total("3", "1 2")
    s.total("5", "3 -4")
    s["6"] = nonneg(p, "line 6", savings_and_loan_bad_debts)
    base = s.total("7", "5 -6")
    a = Sheet(p + " Schedule 500A")
    share = _factor(a.prefix, a, single_factor, property_factor, payroll_factor, sales_factor)
    parts = [nonneg(p, "Schedule 500A line 3", v) for v in (total_dividends, nonapportionable_investment_income, nonapportionable_investment_loss,
                                                            dividends_allocated_to_virginia)]
    if share is not None:
        a["3a"], a["3b"], a["3c"], a["3e"], a["3i"] = base, parts[0], parts[1], parts[2], parts[3]
        if parts[3] > parts[0]:
            raise refuse('State VA 500 502', 'n/a', f"{p}: dividends allocated to Virginia cannot be more than total dividends.", f"{p}: dividends allocated to Virginia cannot be more than total dividends.")
        a.total("3d", "3b 3c")
        a.total("3f", "3d -3e")
        a.total("3g", "3a -3f")
        a["3h"] = whole(a("3g") * share / 100)
        base = a.total("3j", "3h 3i")
        s["8a"], s["8b"], s["8c"], s["8d"] = base, share, a("3c"), a("3e")
    elif any(parts):
        raise refuse('State VA 500 502', 'n/a', f"{p}: dividends and investment income are allocated only on Schedule 500A; enter the factors.", f"{p}: dividends and investment income are allocated only on Schedule 500A; enter the factors.")
    s["9"] = whole(max(base, ZERO) * RATE)
    s["10"] = nonneg(p, "line 10", nonrefundable_credits)
    if s["10"] > s["9"]:
        raise refuse('State VA 500 502', '10', f"{p} line 10 cannot be more than the tax on line 9.", f"{p} line 10 cannot be more than the tax on line 9.")
    s.total("11", "9 -10")
    s["12"], s["13"], s["14"] = (nonneg(p, "payment", v) for v in (estimated_payments, extension_payment, refundable_credits))
    if len(vk1_withholding or ()) > 18:
        raise refuse('State VA 500 502', 'n/a', f"{p}: Schedule 500ADJ page 2 has 18 lines.", f"{p}: Schedule 500ADJ page 2 has 18 lines.")
    for n, row in enumerate(vk1_withholding or (), 1):
        adj[f"d{n}"] = nonneg(p, "withholding", row.get("amount", 0))
    s["15"] = sum((v for k, v in adj.items() if k[0] == "d"), ZERO)
    if s["15"]:
        adj["dtotal"] = s["15"]
    s.total("16", "12:15")
    s.total("17", "11 -16", least=0)
    s["18"], s["19"], s["20"] = (nonneg(p, "charge", v) for v in (penalty, interest, form_500c_charge))
    s.total("21", "17:20")
    s.total("22", "16 -11", least=0)
    s["23"] = nonneg(p, "line 23", credit_to_2026)
    if s["23"] > s["22"]:
        raise refuse('State VA 500 502', '23', f"{p} line 23 cannot be more than the overpayment on line 22.", f"{p} line 23 cannot be more than the overpayment on line 22.")
    s.total("24", "22 -23")
    if amended:
        adj["c1"], adj["c3"] = nonneg(p, "Section C", original_payments), nonneg(p, "Section C", original_overpayment)
        adj["c2"] = adj["c1"] + s["16"]
        adj["c4"] = adj["c2"] - adj["c3"]
        adj["c5"], adj["c6"] = max(s["11"] - adj["c4"], ZERO), max(adj["c4"] - s["11"], ZERO)
    elif nonneg(p, "Section C", original_payments) or nonneg(p, "Section C", original_overpayment):
        raise refuse('State VA 500 502', 'n/a', f"{p}: amounts of the original return belong only on an amended return.", f"{p}: amounts of the original return belong only on an amended return.")
    out = dict(s)
    if a:
        out["schedule_500a"] = dict(a)
    out["schedule_500adj"] = dict(adj)
    return out


def compute_va502(*, owners=0, nonresident_owners=0, taxable_income="0", deductions=0, tax_exempt_interest=0, virginia_domicile=True, dividends=0,
                  nonapportionable_investment_income=0, nonapportionable_investment_loss=0, single_factor=None, property_factor=None,
                  payroll_factor=None, sales_factor=None, pte_additions=None, other_additions=(), pte_subtractions=None, other_subtractions=(),
                  nonrefundable_credits_passed=None, refundable_credits_passed=None, withholding_due=0, withholding_paid=0,
                  extension_penalty_months=0, late_return=False, interest=0, credit_to_2026=0, motion_picture_credit_refund=0, reviewed=False):
    require_state_package("VA")
    p = "Virginia Form 502"
    if not reviewed:
        raise refuse('State VA 500 502', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s = Sheet(p)
    s["a"], s["b"] = Decimal(count(p, "owners", owners, 99999)), Decimal(count(p, "nonresident owners", nonresident_owners, 99999))
    if s["b"] > s["a"]:
        raise refuse('State VA 500 502', 'n/a', f"{p}: nonresident owners cannot be more than all owners.", f"{p}: nonresident owners cannot be more than all owners.")
    s["c"] = nonneg(p, "withholding", withholding_due)
    if s["c"] and not s["b"]:
        raise refuse('State VA 500 502', 'n/a', f"{p}: withholding needs a nonresident owner.", f"{p}: withholding needs a nonresident owner.")
    s["1"], s["2"], s["3"] = signed(taxable_income), nonneg(p, "line 2", deductions), nonneg(p, "line 3", tax_exempt_interest)
    a = Sheet(p + " Schedule 502A")
    share = _factor(a.prefix, a, single_factor, property_factor, payroll_factor, sales_factor)
    div, gain, loss = (nonneg(p, "allocated income", v) for v in (dividends, nonapportionable_investment_income, nonapportionable_investment_loss))
    s["7"] = Decimal(100) if share is None else share
    if share is not None:
        a["c1"] = s["1"]
        if virginia_domicile:
            if gain or loss:
                raise refuse('State VA 500 502', '3(b)', f"{p}: Schedule 502A lines 3(b) and 3(d) are only for a business domiciled outside Virginia.", f"{p}: Schedule 502A lines 3(b) and 3(d) are only for a business domiciled outside Virginia.")
            a["c2"] = s["4"] = div
        else:
            a["c3a"], a["c3b"], a["c3c"], a["c3d"] = div, gain, div + gain, loss
            a["c3e"] = s["5"] = div + gain - loss
        a["c4"] = s["6"] = s["1"] - s("4") - s("5")
    elif div or gain or loss:
        raise refuse('State VA 500 502', 'n/a', f"{p}: income is allocated only on Schedule 502A; enter the factors.", f"{p}: income is allocated only on Schedule 502A; enter the factors.")
    adj = Sheet(p + " Schedule 502ADJ")
    for part, table in (("a", other_additions), ("b", other_subtractions)):
        if len(table or ()) > 4:
            raise refuse('State VA 500 502', 'n/a', f"{p}: Schedule 502ADJ has four lines in each section.", f"{p}: Schedule 502ADJ has four lines in each section.")
        for n, row in enumerate(table or (), 1):
            adj[f"{part}{n}code"], adj[f"{part}{n}"] = row.get("code", ""), nonneg(p, "Schedule 502ADJ", row.get("amount", 0))
            if not adj[f"{part}{n}code"]:
                raise refuse('State VA 500 502', 'n/a', f"{p}: Schedule 502ADJ lines need a code.", f"{p}: Schedule 502ADJ lines need a code.")
        adj[part + "5"] = sum((adj(f"{part}{n}") for n in range(1, 5)), ZERO)
    s.typed(pte_additions, "10 11", "8 9", label="addition line")
    s["12"] = adj["a5"]
    s.total("13", "8:12")
    s.typed(pte_subtractions, "16", "14 15", label="subtraction line")
    s["17"] = adj["b5"]
    s.total("18", "14:17")
    adj.pre = "n"
    adj.typed(nonrefundable_credits_passed, "1 2 3 4 5 6 7 8 12 13 14 15 17 21 23 25 26 27", label="credit")
    s["19"] = adj["ntotal"] = sum((v for k, v in adj.items() if k[0] == "n"), ZERO)
    adj.pre = "r"
    adj.typed(refundable_credits_passed, "1 7 9", label="credit")
    s["20"] = adj["rtotal"] = sum((v for k, v in adj.items() if k[0] == "r"), ZERO)
    w = Sheet(p, "w")
    w["w1"], w["w2"] = s["c"], nonneg(p, "Section 1 line 2", withholding_paid)
    w.total("3", "2 -1", least=0)
    due = w.total("4", "1 -2", least=0)
    months = count(p, "extension penalty months", extension_penalty_months, 6)
    if months and late_return:
        raise refuse('State VA 500 502', 'n/a', f"{p}: the extension penalty does not apply to a return filed after the extended due date.", f"{p}: the extension penalty does not apply to a return filed after the extended due date.")
    w["w5"], w["w6"] = whole(due * months * Decimal("0.02")), whole(due * Decimal("0.30")) if late_return else ZERO
    w["w7"] = nonneg(p, "interest", interest)
    if w["w7"] and not due:
        raise refuse('State VA 500 502', '4', f"{p}: interest applies only to a balance on Section 1 line 4.", f"{p}: interest applies only to a balance on Section 1 line 4.")
    w["w8"] = max(w["w5"], w["w6"]) + w["w7"]
    w["w9"] = LATE_FILING if late_return else ZERO
    credit = nonneg(p, "Section 4 line 11", credit_to_2026)
    owes = due > 0 or max(w["w8"], w["w9"]) > w["w3"]
    w["w10"] = ZERO if owes else w["w3"] - max(w["w6"], w["w9"]) - w["w7"]
    if credit > w["w10"]:
        raise refuse('State VA 500 502', 'n/a', f"{p}: the credit to 2026 cannot be more than the net overpayment.", f"{p}: the credit to 2026 cannot be more than the net overpayment.")
    w["w11"], w["w12"] = credit, w["w10"] - credit
    if owes:
        w["w13"], w["w14"], w["w15"] = due + w["w5"] - w["w3"], w["w7"], max(w["w6"], w["w9"])
    w.total("16", "13 14 15")
    w["w17"] = nonneg(p, "Section 6 line 17", motion_picture_credit_refund)
    w.total("20", "16 -17", least=0)
    w["w21"] = max(w["w17"] - w["w16"], ZERO) if w["w16"] else w["w12"] + w["w17"]
    s.update(w)
    out = dict(s)
    if a:
        out["schedule_502a"] = dict(a)
    out["schedule_502adj"] = dict(adj)
    return out
