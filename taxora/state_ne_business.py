"""Nebraska 2025 Form 1120N (corporation), Form 1120-SN (S corporation) and Form 1065N (partnership) with their Schedules A, I, II and PTET.

Sources (pinned in data/ne-2025-sources-sha256.json): the 2025 corporation, S corporation and partnership booklets and forms from
revenue.nebraska.gov. All three use the 5.20% rate: on corporate income, on the elected pass-through entity tax (PTET) and on the withholding for
nonresident individual owners without a Form 12N. The single sales factor keeps six decimal places.
Readings: Schedule I is used only when receipts are entered; otherwise all income is Nebraska income. An owner is subject to withholding only when
  marked as a nonresident individual, the election is not made, line 5 is not a loss and the return is not limited to portfolio income.
Refused: unreviewed input, carryovers above income, an insurance company rate above 5.20%, owner percentages that do not total 100,
  Nebraska receipts above total receipts, a credit to 2026 above the overpayment.
Entered, not computed: credit forms (3800N, CDN, PTC, TANF), Form 2220N penalty, the carryover worksheets, PTET for 2018 to 2022.
Not printed: Schedules II and PTET of the pass-through returns (sideways pages). Not built: Schedules III, IV and K-1N, combined reports.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import grid, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE, FOREIGN_TAX_DIVISOR = Decimal("0.052"), Decimal("0.79")
PTET_YEARS = ("2018", "2019", "2020", "2021", "2022", "2025")
_RECEIPTS = (("4", "Sales or gross receipts less returns (total only)"), ("5", "Shipped to Nebraska from outside (Nebraska only)"),
             ("6", "Shipped to Nebraska from within (Nebraska only)"), ("7", "Shipped from Nebraska to the U.S. government (Nebraska only)"),
             ("8", "Interest on sales of tangible property"), ("9", "Interest, dividends and royalties from intangibles"), ("10", "Gross rents"),
             ("11", "Net gain on sales of intangibles"), ("12", "Sales of other tangible and real property"), ("13", "Other income"))
_OWNERS = rows(("name", "Owner", "text"), ("percent", "Percent of ownership or income"), ("resident", "Nebraska resident individual (Y or N)", "text"),
               ("form_12n", "Form 12N attached (Y or N)", "text"), limit=60)
_PTE_CREDITS = ("7 Premium tax; 8 TANF recipients; 9 Form 3800N; 10 Employing convicted felons; 11 School readiness; 12 Opportunity scholarships;"
                " 13 Child care contributors; 14 CHIEF; 15 Pregnancy Help Act")
_PTE_PAYMENTS = ("22 Form 3800N refundable; 23 Form 7004N and estimated payments; 24 Beginning farmer; 25 Income tax withheld;"
                 " 26 Community college property tax; 27 PTET credit kept by the entity")
ENTRY_TABLES = {
    "adjustments": form_lines("1 State and local bond interest; 2 Federal net operating loss; 3 Federal capital loss carryover; 4 Allocable nonapportionable loss;"
                              " 5 Expenses related to line 4; 6 Interest disallowed for line 4; 8 Nebraska and local taxes from K-1N; 9 Other increases;"
                              " 11 U.S. government interest; 14 Allocable nonapportionable income; 15 Expenses related to line 14;"
                              " 16 Interest disallowed for line 14; 18 College Savings Program; 19 Medical Debt Relief Fund; 20 Other decreases"),
    "foreign_dividends": form_lines("1 Dividends under section 245; 2 Special deductions on line 1; 4 Other foreign dividends; 5 Subpart F income; 6 Gross-up;"
                                    " 8 Income from qualifying foreign jurisdictions; 9 Foreign taxes"),
    "receipts": grid(_RECEIPTS, ("t", "Total"), ("n", "Nebraska")),
    "credits": form_lines("12 Premium tax; 13 TANF recipients; 14 School readiness; 15 Community development; 16 Form 3800N; 17 Employing convicted felons;"
                          " 18 Opportunity scholarships; 19 Child care contributors; 20 CHIEF; 21 Pregnancy Help Act"),
    "payments": form_lines("24 Form 3800N refundable; 25 Form 7004N deposit; 26 Estimated payments; 27 Beginning farmer; 28 Income tax withheld;"
                           " 29 Community college property tax; 30 PTET credit"),
    "s_adjustments": form_lines("1 Net rental real estate income; 2 Other net rental income; 3 Interest; 4 Ordinary dividends; 5 Royalties;"
                                " 6 Net short-term capital gain; 7 Net long-term capital gain; 8 Net section 1231 gain; 9 State and local bond interest;"
                                " 10 Other income; 11 Nebraska and local taxes deducted; 13 U.S. government interest; 14 Net rental real estate loss;"
                                " 15 Other net rental loss; 16 Net short-term capital loss; 17 Net long-term capital loss; 18 Net section 1231 loss;"
                                " 19 Other loss; 20 Charitable contributions; 21 Section 179 deduction; 22 Other deductions"),
    "partnership_adjustments": form_lines("1 Net rental real estate income; 2 Other net rental income; 3a Guaranteed payments for services;"
                                          " 3b Guaranteed payments for capital; 4 Interest; 5 Ordinary dividends; 6 Royalties;"
                                          " 7 Net short-term capital gain; 8 Net long-term capital gain; 9 Net section 1231 gain;"
                                          " 10 State and local bond interest; 11 Other income; 12 Nebraska and local taxes deducted;"
                                          " 14 U.S. government interest; 15 Net rental real estate loss; 16 Other net rental loss;"
                                          " 17 Net short-term capital loss; 18 Net long-term capital loss; 19 Net section 1231 loss; 20 Other loss;"
                                          " 21 Contributions; 22 Section 179 deduction; 23 Other deductions"),
    "entity_credits": form_lines(_PTE_CREDITS), "entity_payments": form_lines(_PTE_PAYMENTS),
    "ptet_prior_years": grid(tuple((y, y) for y in PTET_YEARS), ("p", "Tax elected now for this earlier year"), ("r", "Credit received and passed on")),
    "owners": _OWNERS}
ENTRY_CAPTIONS = {"adjustments": "Schedule A adjustments", "foreign_dividends": "Schedule II foreign dividends", "receipts": "Schedule I receipts",
                  "credits": "Nonrefundable credits", "payments": "Refundable credits and payments", "s_adjustments": "Schedule A adjustments",
                  "partnership_adjustments": "Schedule A adjustments", "entity_credits": "Nonrefundable credits (with the election)",
                  "entity_payments": "Refundable credits and payments", "ptet_prior_years": "Pass-through entity tax by year",
                  "owners": "Owners (Schedules II and PTET)", "ptet_election": "Pass-through entity tax election",
                  "portfolio_income_only": "Only portfolio income"}


def _schedule_i(p, receipts, income):
    """Keys i1 to i15; returns the sheet and the Nebraska income."""
    i = Sheet(p + " Schedule I", "i")
    if not receipts:
        return i, income
    i.columns(receipts, {"4": "t", **dict.fromkeys("567", "n"), **{str(n): "tn" for n in range(8, 14)}}, losses=("11", "13"))
    for c in "tn":
        i["i14" + c] = sum((v for k, v in i.items() if k.endswith(c)), ZERO)
    if not 0 <= i["i14n"] <= i["i14t"] or not i["i14t"]:
        raise refuse('State NE Business', 'n/a', f"{p} Schedule I: Nebraska receipts must be between zero and total receipts.", f"{p} Schedule I: Nebraska receipts must be between zero and total receipts.")
    share = ratio(i["i14n"], i["i14t"], 6)
    i["i1"], i["i2"], i["i15"], i["i3"] = income, share * 100, share * 100, whole(income * share)
    return i, i["i3"]


def _balance(p, s, owed, paid, due, credit_to_2026):
    """Amount due, overpayment, credit and refund on four lines starting at `due`."""
    s[str(due)], s[str(due + 1)] = max(owed - paid, ZERO), max(paid - owed, ZERO)
    s[str(due + 2)] = nonneg(p, "credit to 2026", credit_to_2026)
    if s[str(due + 2)] > s[str(due + 1)]:
        raise refuse('State NE Business', 'n/a', f"{p}: the credit to 2026 cannot be more than the overpayment.", f"{p}: the credit to 2026 cannot be more than the overpayment.")
    s[str(due + 3)] = s[str(due + 1)] - s[str(due + 2)]


def compute_ne1120n(*, federal_gross_receipts=0, federal_income="0", adjustments=None, foreign_dividends=None, receipts=None, capital_loss_carryover=0,
                    loss_carryover=0, insurance_company_rate="", credits=None, payments=None, estimated_tax_penalty=0, credit_to_2026=0, reviewed=False):
    require_state_package("NE")
    p = "Nebraska Form 1120N"
    if not reviewed:
        raise refuse('State NE Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    f = Sheet(p + " Schedule II", "f").typed(foreign_dividends, "1 2 4 5 6 8 9", label="line")
    if f("2") > f("1") or f("9") > f("8"):
        raise refuse('State NE Business', '2', f"{p} Schedule II: line 2 cannot be more than line 1, or line 9 more than line 8.", f"{p} Schedule II: line 2 cannot be more than line 1, or line 9 more than line 8.")
    f["f3"], f["f7"] = f("1") - f("2"), f("1") - f("2") + f("4") + f("5") + f("6")
    f["f10"] = f("8") - f("9")
    f["f11"] = whole(f["f10"] / FOREIGN_TAX_DIVISOR)
    f["f12"] = max(f("8") - f["f11"], ZERO)
    a = Sheet(p + " Schedule A", "a").typed(adjustments, "1 2 3 4 5 6 8 9 11 14 15 16 18 19 20", label="line")
    a.total("7", "4 5 6")
    a.total("10", "1 2 3 7 8 9")
    a["a12"], a["a13"] = f["f7"], f["f12"]
    a.total("17", "14 -15 -16")
    a.total("21", "11 12 13 17 18 19 20")
    s = Sheet(p)
    s["1"], s["2"], s["3"], s["4"] = nonneg(p, "line 1", federal_gross_receipts), signed(federal_income), a["a10"], a["a21"]
    s.total("5", "2 3 -4")
    i, s["6"] = _schedule_i(p, receipts, s["5"])
    s["7"], s["9"] = nonneg(p, "line 7", capital_loss_carryover), nonneg(p, "line 9", loss_carryover)
    if s["7"] + s["9"] > max(s["6"], ZERO):
        raise refuse('State NE Business', '6', f"{p}: carryovers cannot be more than the income on line 6.", f"{p}: carryovers cannot be more than the income on line 6.")
    s.total("8", "6 -7")
    s.total("10", "8 -9")
    rate = RATE
    if insurance_company_rate not in ("", None):
        rate = Decimal(str(insurance_company_rate)) / 100
        if not 0 <= rate <= RATE:
            raise refuse('State NE Business', 'n/a', f"{p}: the insurance company rate must be a percent from 0 to 5.20.", f"{p}: the insurance company rate must be a percent from 0 to 5.20.")
    s["11"] = whole(max(s["10"], ZERO) * rate)
    s.typed(credits, " ".join(str(n) for n in range(12, 22)), label="credit line")
    s.total("22", "12:21")
    s.total("23", "11 -22", least=0)
    s.typed(payments, "24 25 26 27 28 29 30", label="payment line")
    s.total("31", "24:30")
    s.total("32", "23 -31", least=0)
    s["33"] = nonneg(p, "line 33", estimated_tax_penalty)
    _balance(p, s, s["23"] + s["33"], s["31"], 34, credit_to_2026)
    return {**s, **a, **f, **i}


def _entity(p, federal_income, a, increase, decrease, receipts, election, credits, payments, prior, owners, portfolio, penalty, credit_to_2026):
    s = Sheet(p)
    s["1"], s["2"], s["3"] = signed(federal_income), a["a" + increase], a["a" + decrease]
    s.total("4", "1 2 -3")
    i, s["5"] = _schedule_i(p, receipts, s["4"])
    years = Sheet(p + " Schedule PTET").columns(prior, {**dict.fromkeys(PTET_YEARS[:-1], "pr"), "2025": "r"})
    loss = s["5"] < 0
    s.typed(credits, "7 8 9 10 11 12 13 14 15", label="credit line")
    if credits and any(s(str(n)) for n in range(7, 16)) and not election:
        raise refuse('State NE Business', '7', f"{p}: lines 7 to 15 are used only with the pass-through entity tax election.", f"{p}: lines 7 to 15 are used only with the pass-through entity tax election.")
    s["6"] = whole(max(s["5"], ZERO) * RATE) if election else ZERO
    s.total("16", "7:15")
    s.total("17", "6 -16", least=0)
    s["18"] = sum((years(y + "p") for y in PTET_YEARS), ZERO)
    listed, percent = [], ZERO
    for n, row in enumerate(owners or [], 1):
        share = Decimal(str(row.get("percent") or 0))
        resident, form = (str(row.get(k) or "").strip().upper() for k in ("resident", "form_12n"))
        if share <= 0 or resident not in ("", "Y", "N") or form not in ("", "Y", "N"):
            raise refuse('State NE Business', 'n/a', f"{p} owner {n}: enter a percent above zero, and Y, N or blank for residency and Form 12N.", f"{p} owner {n}: enter a percent above zero, and Y, N or blank for residency and Form 12N.")
        percent += share
        out = {"name": str(row.get("name") or ""), "percent": share, "income": whole(s["5"] * share / 100)}
        if resident == "N" and form != "Y" and not (election or loss or portfolio):
            out["withheld"] = whole(out["income"] * RATE)
        for y in PTET_YEARS:
            tax = years(y + "p") + years(y + "r") + (s["6"] if y == "2025" else ZERO)
            if tax:
                out[y] = whole(tax * share / 100)
        listed.append(out)
    if owners and abs(percent - 100) > Decimal("0.01"):
        raise refuse('State NE Business', 'n/a', f"{p}: owner percentages must total 100.", f"{p}: owner percentages must total 100.")
    subject = [o for o in listed if "withheld" in o]
    s["19"], s["20"] = sum((o["income"] for o in subject), ZERO), sum((o["withheld"] for o in subject), ZERO)
    s.total("21", "17 18 20")
    s.typed(payments, "22 23 24 25 26 27", label="payment line")
    s.total("28", "22:27")
    s.total("29", "21 -28", least=0)
    s["30"] = nonneg(p, "line 30", penalty)
    _balance(p, s, s["21"] + s["30"], s["28"], 31, credit_to_2026)
    received = sum((years(y + "r") for y in PTET_YEARS), ZERO)
    ptet = {"1": s["6"], "2": s["18"], "3": received, "4": s["6"] + s["18"] + received}
    out = {**s, **a, **i}
    if ptet["4"]:
        out["schedule_ptet"] = ptet
    if listed:
        out["owners"] = listed
    return out


def compute_ne1120sn(*, federal_income="0", s_adjustments=None, receipts=None, ptet_election=False, entity_credits=None, entity_payments=None,
                     ptet_prior_years=None, owners=None, portfolio_income_only=False, estimated_tax_penalty=0, credit_to_2026=0, reviewed=False):
    require_state_package("NE")
    p = "Nebraska Form 1120-SN"
    if not reviewed:
        raise refuse('State NE Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    a = Sheet(p + " Schedule A", "a").typed(s_adjustments, " ".join(str(n) for n in range(1, 23) if n != 12), label="line")
    a.total("12", "1:11")
    a.total("23", "13:22")
    return _entity(p, federal_income, a, "12", "23", receipts, ptet_election, entity_credits, entity_payments, ptet_prior_years, owners,
                   portfolio_income_only, estimated_tax_penalty, credit_to_2026)


def compute_ne1065n(*, federal_income="0", partnership_adjustments=None, receipts=None, ptet_election=False, entity_credits=None, entity_payments=None,
                    ptet_prior_years=None, owners=None, portfolio_income_only=False, estimated_tax_penalty=0, credit_to_2026=0, reviewed=False):
    require_state_package("NE")
    p = "Nebraska Form 1065N"
    if not reviewed:
        raise refuse('State NE Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    a = Sheet(p + " Schedule A", "a").typed(partnership_adjustments, "1 2 3a 3b " + " ".join(str(n) for n in range(4, 24) if n != 13), label="line")
    a.total("3", "3a 3b")
    a.total("13", "1:12")
    a.total("24", "14:23")
    return _entity(p, federal_income, a, "13", "24", receipts, ptet_election, entity_credits, entity_payments, ptet_prior_years, owners,
                   portfolio_income_only, estimated_tax_penalty, credit_to_2026)
