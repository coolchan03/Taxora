"""California 2025 business returns: Form 100 (corporation), 100S (S corporation), 565 (partnership) and 568 (LLC), entered by line.

Sources (pinned, data/ca-2025-sources-sha256.json): the four forms and their booklets, Schedule R, form FTB 3804. The functions follow the lines printed on the
forms. Rates: 8.84% (financial 10.84%), S corporation 1.5% (financial 3.5%); minimum franchise tax $800 (inactive gold or quicksilver mining $25), not due for the first year
of a corporation incorporated or qualified through the Secretary of State (Form 100 booklet, General Information B and C); QSub annual tax $800 each; LLC fee table
(Form 568 booklet, General Information F); elective tax 9.3% (FTB 3804). Contributions: 10% worksheets (Form 100 line 14, Form 100S line 11) or Schedule R-6 when apportioning.
Typed, not computed: credits, AMT (line 29), built-in gains and passive income taxes, Schedule D and H amounts, depreciation differences, penalties.
The Schedule R percentage is kept to four decimals of a percent. Refused: a combined report (Schedule R-7), the three-factor formula and the interest offset
of Schedule R; a net operating loss deduction with income of $1,000,000 or more (suspended for 2025).
"""
from decimal import Decimal

from taxora._state_business import exclusive, one_of, over, read, reviewed_only, share, split_percent, times, total
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, count
from .diagnostics import refuse

S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda *pairs: tuple((k, f"Line {k}: {v}") for k, v in pairs)
INCOME_100 = _b(("1a", "gross receipts"), ("1b", "returns and allowances"), ("4", "total dividends"), ("5a", "U.S. interest"), ("5b", "other interest"), ("6", "gross rents"),
                ("7", "gross royalties"), ("8", "capital gain net income"), ("9", "ordinary gain or loss"), ("10", "other income or loss"), ("12", "officers' compensation"),
                ("13", "salaries and wages"), ("14", "repairs"), ("15", "bad debts"), ("16", "rents"), ("17", "taxes"), ("18", "interest"), ("19", "charitable contributions"),
                ("20", "depreciation"), ("21a", "depreciation claimed elsewhere"), ("22", "depletion"), ("23", "advertising"), ("24", "pension and profit-sharing plans"),
                ("25", "employee benefit plans"), ("26a", "total travel and entertainment"), ("26b", "deductible travel and entertainment"), ("27", "other deductions"),
                ("28", "specific deduction (section 23701r or 23701t)"))
COGS_100 = _b(("1", "inventory at beginning of year"), ("2", "purchases"), ("3", "cost of labor"), ("4a", "additional section 263A costs"), ("4b", "other costs"), ("6", "inventory at end of year"))
COGS_100S = _b(("1", "inventory at beginning of year"), ("2", "purchases"), ("3", "cost of labor"), ("4", "section 263A costs"), ("5", "other costs"), ("7", "inventory at end of year"))
ADJUST_100 = _b(("2", "foreign or domestic income taxes deducted"), ("3", "California franchise or income tax deducted"), ("4", "interest on government obligations"),
                ("5", "net California capital gain"), ("6", "depreciation over the California amount"), ("7", "income of corporations not in the federal consolidated return"), ("8", "other additions"),
                ("10", "intercompany dividend elimination"), ("11", "dividends received deduction"), ("12", "additional California depreciation"), ("13", "federal capital gain, Form 1120 line 8"),
                ("15", "other deductions"))
TAX_100 = _b(("19", "net operating loss deduction"), ("20", "EZ, TTA or LAMBRA loss carryover"), ("21", "disaster loss deduction"), ("24", "first credit"), ("25", "second credit"),
             ("26", "remaining credits (Schedule P)"), ("29", "alternative minimum tax"), ("31", "overpayment from prior year"), ("32", "estimated tax payments"), ("33", "withholding"),
             ("34", "paid with extension"), ("35", "refundable motion picture credit"), ("37", "use tax"), ("42", "credited to 2026 estimated tax"), ("44a", "penalties and interest"))
INCOME_100S = _b(("1a", "gross receipts"), ("1b", "returns and allowances"), ("4", "net gain or loss"), ("5", "other income or loss"), ("7", "officers' compensation"), ("8", "salaries and wages"),
                 ("9", "repairs"), ("10", "bad debts"), ("11", "rents"), ("12", "taxes"), ("13", "interest"), ("14a", "depreciation"), ("14b", "depreciation reported elsewhere"), ("15", "depletion"),
                 ("16", "advertising"), ("17", "pension and profit-sharing plans"), ("18", "employee benefit programs"), ("19a", "total travel and entertainment"),
                 ("19b", "deductible travel and entertainment"), ("20", "other deductions"))
ADJUST_100S = _b(("2", "income taxes deducted"), ("3", "interest on government obligations"), ("4", "net capital gain, Schedule D"), ("5", "depreciation adjustments"), ("6", "portfolio income"),
                 ("7", "other additions"), ("9", "dividends received deduction"), ("10", "water's-edge dividend deduction"), ("12", "other deductions"))
TAX_100S = _b(("16", "section 23802(e) deduction"), ("17", "net operating loss deduction"), ("18", "EZ, TTA or LAMBRA loss carryover"), ("19", "disaster loss deduction"), ("22", "first credit"),
              ("23", "second credit"), ("24", "remaining credits"), ("27", "tax from Schedule D"), ("28", "excess net passive income tax"), ("31", "overpayment from prior year"),
              ("32", "estimated tax and QSub payments"), ("33", "withholding"), ("34", "paid with extension"), ("35", "paid for the elective tax"), ("37", "use tax"),
              ("42", "credited to 2026 estimated tax"), ("44a", "penalties and interest"))
SCHEDULE_J = _b(("1", "LIFO recapture"), ("2", "look-back interest"), ("3a", "interest, timeshares and lots"), ("3b", "interest, nondealer installments"), ("4", "section 197(f)(9)(B)(ii) election"),
                ("5", "credit recapture"))
INCOME_565 = _b(("1a", "gross receipts"), ("1b", "returns and allowances"), ("4", "ordinary income from other partnerships and fiduciaries"), ("5", "ordinary loss from other partnerships and fiduciaries"),
                ("6", "farm profit"), ("7", "farm loss"), ("8", "gains from Schedule D-1"), ("9", "losses from Schedule D-1"), ("10", "other income"), ("11", "other loss"), ("13", "salaries and wages"),
                ("14", "guaranteed payments"), ("15", "bad debts"), ("16", "interest"), ("17a", "depreciation and amortization"), ("17b", "depreciation reported elsewhere"), ("18", "depletion"),
                ("19", "retirement plans"), ("20", "employee benefit programs"), ("21", "other deductions"))
PAY_565 = _b(("26", "partnership level tax"), ("28", "withholding"), ("29", "paid with extension"), ("30", "paid for the elective tax"), ("32", "use tax"), ("37", "penalties and interest"))
PAY_568 = _b(("6", "partnership level tax"), ("8", "paid with forms 3537, 3522 and 3536"), ("9", "paid for the elective tax"), ("10", "overpayment from prior year"), ("11", "withholding"),
             ("13", "use tax"), ("18", "credited to 2026 tax or fee"), ("20", "penalties and interest"))
_IW_CAPTIONS = {"1a": "California income (Schedule B line 3)", "1b": "California cost of goods sold", "2a": "gross income of disregarded entities", "2b": "their cost of goods sold",
                "3a": "ordinary income from pass-through entities", "3b": "their cost of goods sold", "3c": "their deductions", "4": "gross farm income", "5": "other income, Schedule B line 10",
                "6": "gains, Schedule B line 8", "8a": "rental real estate income, Form 8825", "8b": "gross rents from Schedules K-1", "9a": "other rentals, Schedule K line 3a", "9b": "other rentals from Schedules K-1",
                "10": "interest", "11": "dividends", "12": "royalties", "13": "capital gains", "14": "section 1231 gains", "15": "other portfolio income", "16": "other income"}
IW = _b(*_IW_CAPTIONS.items())
SCHEDULE_R = _b(("2", "nonbusiness dividends"), ("3", "nonbusiness interest"), ("4", "nonbusiness rent"), ("5", "nonbusiness royalties"), ("6", "nonbusiness asset sales"),
                ("7", "sale of a nonbusiness partnership interest"), ("8", "other nonbusiness income"), ("10", "nonunitary partnership income"), ("11", "separate trade or business"),
                ("12", "deferred from prior years"), ("13", "capital gain netting"), ("19a", "California dividends"), ("19b", "California interest"), ("20", "California rent"),
                ("21", "California royalties"), ("22", "California asset sales"), ("23", "California sale of a partnership interest"), ("24", "other California nonbusiness income"),
                ("28", "California nonunitary partnership income"), ("29", "California separate trade or business"), ("30", "California deferred income"), ("32i", "post-apportioned gains and losses"))
SALES = (("1a", "Line 1, column (a): sales everywhere"), ("ca", "Line 1c, column (a): other gross receipts everywhere"), ("da", "Line 1d, column (a): partnerships and LLCs everywhere"),
         ("ai", "Line 1a(i): shipped to California from outside"), ("aii", "Line 1a(ii): shipped to California from within"), ("bi", "Line 1b(i): shipped to the U.S. government"),
         ("bii", "Line 1b(ii): shipped to states where not taxable"), ("ci", "Line 1c(i): services"), ("cii", "Line 1c(ii): intangibles"), ("ciii", "Line 1c(iii): rental and leasing"),
         ("civ", "Line 1c(iv): other gross receipts"), ("db", "Line 1d, column (b): partnerships and LLCs"))
K_565 = {"1": "ordinary income", "2": "rental real estate income", "3a": "other rental gross income", "3b": "other rental expenses", "4a": "guaranteed payments, services", "4b": "guaranteed payments, capital",
         "5": "interest", "6": "dividends", "7": "royalties", "8": "net short-term capital gain", "9": "net long-term capital gain", "10a": "section 1231 gain", "10b": "section 1231 loss",
         "11a": "other portfolio income", "11b": "total other income", "11c": "total other loss", "12": "section 179 deduction", "13a": "cash contributions", "13b": "noncash contributions",
         "13c": "investment interest", "13d1": "section 59(e) expenditures", "13e": "portfolio deductions", "13f": "other deductions", "15a": "withholding allocated", "15b": "low-income housing credit",
         "15c": "other rental real estate credits", "15d": "other rental credits", "15e": "nonconsenting members' tax paid (568)", "15f": "other credits", "17a": "AMT depreciation adjustment",
         "17b": "AMT adjusted gain or loss", "17c": "AMT depletion", "17d": "oil, gas and geothermal income", "17e": "oil, gas and geothermal deductions", "17f": "other AMT items",
         "18a": "tax-exempt interest", "18b": "other tax-exempt income", "18c": "nondeductible expenses", "19a": "distributions of money", "19b": "distributions of property",
         "20a": "investment income", "20b": "investment expenses", "20c": "other information"}
K_100S = {"1": "ordinary business income", "2": "rental real estate income", "3a": "other rental gross income", "3b": "other rental expenses", "4": "interest", "5": "dividends", "6": "royalties",
          "7": "net short-term capital gain", "8": "net long-term capital gain", "9": "section 1231 gain or loss", "10a": "other portfolio income", "10b": "other income", "11": "section 179 deduction",
          "12a": "cash contributions", "12b": "noncash contributions", "12c": "investment interest", "12d1": "section 59(e)(2) expenditures", "12e": "portfolio deductions", "12f": "other deductions",
          "13a": "low-income housing credit", "13b": "rental real estate credits", "13c": "other rental credits", "13d": "other credits", "14": "withholding allocated", "15a": "AMT depreciation adjustment",
          "15b": "AMT adjusted gain or loss", "15c": "AMT depletion", "15d": "oil, gas and geothermal income", "15e": "oil, gas and geothermal deductions", "15f": "other AMT items",
          "16a": "tax-exempt interest", "16b": "other tax-exempt income", "16c": "nondeductible expenses", "16d": "property distributions", "17a": "investment income", "17b": "investment expenses",
          "17c": "dividends from accumulated earnings", "17d": "other items", "18c": "gross income outside California", "18d": "deductions outside California", "18e": "other state taxes"}
_k = lambda lines: grid(tuple((k, f"Line {k}: {v}") for k, v in lines.items()), ("federal", "(b) federal Schedule K"), ("adjustment", "(c) California adjustment"))
_MEMBERS = rows(Box("name", "(a) member", "text", True), Box("id", "(b) SSN, ITIN or FEIN"), Box("kind", "Member is: c_corporation, s_corporation or other", "text", True),
                Box("income", "(c) share of income", "text", True), Box("withheld", "(f) withheld by this LLC"), limit=5)
RATES = {"c_corporation": "0.0884", "other": "0.123", "s_corporation": "0.015"}
ENTRY_TABLES = {"schedule_f": record(*INCOME_100), "schedule_f_100s": record(*INCOME_100S), "schedule_v": record(*COGS_100), "schedule_v_100s": record(*COGS_100S), "cost_of_goods": record(*COGS_100S),
                "adjustments": record(*ADJUST_100), "adjustments_100s": record(*ADJUST_100S), "tax_lines": record(*TAX_100), "tax_lines_100s": record(*TAX_100S), "schedule_j": record(*SCHEDULE_J),
                "income": record(*INCOME_565), "payments": record(*PAY_565), "payments_568": record(*PAY_568), "worksheet_iw": record(*IW), "schedule_r": record(*SCHEDULE_R),
                "sales": record(*SALES), "schedule_k": _k(K_565), "schedule_k_100s": _k(K_100S), "nonconsenting": _MEMBERS}
ENTRY_CHOICES = {"kind": ("general", "financial", "inactive_mining"), "franchise_tax": ("applies", "first_year", "not_subject")}
ENTRY_CAPTIONS = {"schedule_f": "Schedule F: net income", "schedule_f_100s": "Schedule F: trade or business income", "schedule_v": "Schedule V: cost of goods sold", "schedule_v_100s": "Schedule V: cost of goods sold",
                  "cost_of_goods": "Schedule A: cost of goods sold", "adjustments": "State adjustments", "adjustments_100s": "State adjustments", "tax_lines": "Deductions, credits and payments",
                  "tax_lines_100s": "Deductions, credits and payments", "schedule_j": "Schedule J: add-on taxes and credit recapture", "income": "Income and deductions", "payments": "Payments",
                  "payments_568": "Payments", "worksheet_iw": "Schedule IW: LLC income worksheet", "schedule_r": "Schedule R: nonbusiness and separate income", "sales": "Schedule R-1: sales factor",
                  "schedule_k": "Schedule K", "schedule_k_100s": "Schedule K", "nonconsenting": "Schedule T: nonconsenting nonresident members", "net_income": "Line 1, when Schedule F is not completed",
                  "contributions": "Contributions paid and carried over", "kind": "Kind of corporation", "franchise_tax": "Minimum franchise tax", "qsubs": "QSubs subject to the $800 annual tax",
                  "elective_income": "Qualified net income for the elective tax (FTB 3804 line 1)", "annual_tax": "Annual $800 tax applies (LP, LLP or REMIC)", "deployed_military": "Deployed military exemption"}


def _cogs(entered, boxes, end):
    v = read("California", entered, boxes)
    costs = [k for k in v if k != end]
    top = str(int(end) - 1)
    v[top] = total(v, costs)
    v[str(int(end) + 1)] = v[top] - v[end]
    return v


def _apportion(net, entered, sales, contributions, deducted, dividends):
    """Schedule R (single-sales factor), R-1 Part A and R-6."""
    r = read("California Schedule R", entered, SCHEDULE_R, True)
    r["1a"] = r["1c"] = net
    r["9"], r["14"] = total(r, S(2, 8)), total(r, S(10, 13))
    r["15"] = r["17"] = net - r["9"] - r["14"]
    receipts = read("California Schedule R-1", sales, SALES)
    r.update({"sales_" + k: v for k, v in receipts.items()})
    r["sales_a"], r["sales_b"] = total(receipts, ("1a", "ca", "da")), total(receipts, [k for k, _ in SALES[3:]])
    factor = share("California", "sales factor", r["sales_b"], r["sales_a"], 6)
    r["18aw"], r["18af"] = split_percent(factor, 4)
    r["18b"] = times(r["17"], factor)
    r["25"] = r["27"] = total(r, ("19a", "19b", *S(20, 24)))
    r["31"] = total(r, S(28, 30))
    r["33"] = r["18b"] + r["27"] + r["31"] + r["32i"]
    if contributions:
        c = {"1": contributions, "2": net, "3": dividends, "4": deducted, "7": r["33"], "8": times(dividends, factor), "10": times(deducted, factor)}
        c["5"] = max(c["2"] + c["3"] + c["4"], ZERO)
        c["6"] = times(c["5"], "0.1")
        c["11"] = max(c["7"] + c["8"] + c["10"], ZERO)
        c["12"], c["13"] = times(c["11"], "0.1"), c["10"]
        c["14a" if c["1"] >= c["6"] else "14b"] = min(c["1"], c["12"]) if c["1"] >= c["6"] else times(c["1"], c["11"] / c["5"])
        c["15"] = r["34"] = c["13"] - total(c, ("14a", "14b"))
        r.update({"r6_" + k: v for k, v in c.items()})
    r["35"] = r["33"] + r.get("34", ZERO)
    return r


def _net(out, before, net_line, state_line, contribution_line, paid, dividends, extra_base, schedule_r, sales):
    """Contributions limit, then line 17/18 (Form 100) or 14/15 (Form 100S). `before` is net income without the contribution deduction."""
    limit = times(max(before + extra_base, ZERO), "0.1")
    out[contribution_line] = min(paid, limit)
    out[net_line] = before - out[contribution_line]
    if schedule_r or sales:
        out["schedule_r"] = _apportion(out[net_line], schedule_r, sales, paid, out[contribution_line], dividends)
        out[state_line] = out["schedule_r"]["35"]
    else:
        out[state_line] = out[net_line]


def _losses(out, income, names, nol):
    if any(out[k] for k in names) and total(out, names) > max(income, ZERO):
        raise refuse('State CA Business', 'n/a', "California loss deductions cannot be more than the income.", "California loss deductions cannot be more than the income.")
    if out[nol] and income >= 1000000:
        raise refuse('State CA Business', 'n/a', "California: the net operating loss deduction is suspended for 2025 when income is $1,000,000 or more.", "California: the net operating loss deduction is suspended for 2025 when income is $1,000,000 or more.")


def _settle(out, tax, payments, first):
    """Eight lines from `first`: payments balance, use tax balance, due, overpayment, credited, refund, penalties (a), amount due."""
    use, n = out[str(first - 1)], lambda i: str(first + i)
    out[n(0)], out[n(1)] = over(payments, use), over(use, payments)
    out[n(2)], out[n(3)] = over(tax, out[n(0)]), over(out[n(0)], tax)


def _credits(out, names, tax, floor):
    used = total(out, names)
    if used > max(tax - floor, ZERO):
        raise refuse('State CA Business', 'n/a', "California credits cannot reduce the tax below the minimum franchise tax.", "California credits cannot reduce the tax below the minimum franchise tax.")
    if used > 5000000:
        raise refuse('State CA Business', 'n/a', "California credits are limited to $5,000,000 for 2025.", "California credits are limited to $5,000,000 for 2025.")
    return used


def _schedule_j(out, entered, due_line, over_line):
    """Schedule J line 6 raises line 40 (or lowers line 41); negative when it lowers the tax."""
    if not entered:
        return
    j = read("California Schedule J", entered, SCHEDULE_J, ("2",))
    j["6"] = total(j, [k for k, _ in SCHEDULE_J])
    balance = out[due_line] - out[over_line] + j["6"]
    out[due_line], out[over_line] = max(balance, ZERO), max(-balance, ZERO)
    out["schedule_j"] = j


def _finish(out, credited_line):
    if out[credited_line] > out["41"]:
        raise refuse('State CA Business', 'n/a', "California: the amount credited to 2026 cannot be more than the overpayment.", "California: the amount credited to 2026 cannot be more than the overpayment.")
    out["43"] = out["41"] - out["42"]
    out["45"] = max(out["39"] + out["40"] + out["42"] + out["44a"] - out["41"], ZERO)


def compute_form_100(*, kind="general", franchise_tax="applies", schedule_f=None, schedule_v=None, net_income="0", adjustments=None, contributions="0", schedule_r=None, sales=None,
                     tax_lines=None, schedule_j=None, reviewed=False):
    """Form 100, Sides 1 and 2, with Schedules F, J, V and R."""
    require_state_package("CA")
    reviewed_only("California", "Form 100", reviewed)
    one_of("California", "kind of corporation", kind, ENTRY_CHOICES["kind"])
    one_of("California", "minimum franchise tax", franchise_tax, ENTRY_CHOICES["franchise_tax"])
    exclusive("California", "Form 100 line 1", net_income, schedule_f)
    out, base = {}, ZERO
    if schedule_v:
        out["schedule_v"] = _cogs(schedule_v, COGS_100, "6")
    if schedule_f:
        f = read("California Schedule F", schedule_f, INCOME_100, ("8", "9", "10"))
        f["1c"] = f["1a"] - f["1b"]
        f["2"] = out["schedule_v"]["7"] if schedule_v else ZERO
        f["3"] = f["1c"] - f["2"]
        f["21b"] = f["20"] - f["21a"]
        f["11"] = total(f, ("3", "4", "5a", "5b", *S(6, 10)))
        f["29"] = total(f, (*S(12, 19), "21b", *S(22, 25), "26b", "27", "28"))
        f["30"] = f["11"] - f["29"]
        out["schedule_f"], out["1"], base = f, f["30"], f["19"]
    elif schedule_v:
        raise refuse('State CA Business', 'n/a', "California: Schedule V feeds Schedule F; fill in Schedule F too.", "California: Schedule V feeds Schedule F; fill in Schedule F too.")
    else:
        out.update(read("California", {"1": net_income}, (("1", ""),), True))
    out.update(read("California", adjustments, ADJUST_100, ("5", "7")))
    if out["8"] < base and contributions not in ("0", "", None):
        raise refuse('State CA Business', '8', "California line 8 must include the contributions deducted on Schedule F line 19.", "California line 8 must include the contributions deducted on Schedule F line 19.")
    out["9"] = total(out, S(1, 8))
    before = out["9"] - total(out, ("10", "11", "12", "13", "15"))
    _net(out, before, "17", "18", "14", amount("California", "contributions", str(contributions or "0")), out["11"], out["11"], schedule_r, sales)
    out["16"] = total(out, S(10, 15))
    out.update(read("California", tax_lines, TAX_100))
    _losses(out, out["18"], ("19", "20", "21"), "19")
    out["22"] = out["18"] - total(out, ("19", "20", "21"))
    floor = Decimal({"inactive_mining": 25}.get(kind, 800)) if franchise_tax == "applies" else ZERO
    out["rate"] = "code:10.84" if kind == "financial" else "code:8.84"
    out["23"] = max(times(max(out["22"], ZERO), "0.1084" if kind == "financial" else "0.0884"), floor)
    out["27"] = _credits(out, ("24", "25", "26"), out["23"], floor)
    out["28"] = max(out["23"] - out["27"], floor)
    out["30"] = out["28"] + out["29"]
    out["36"] = total(out, S(31, 35))
    _settle(out, out["30"], out["36"], 38)
    _schedule_j(out, schedule_j, "40", "41")
    _finish(out, "42")
    return out


def compute_form_100s(*, kind="general", franchise_tax="applies", qsubs=0, schedule_f_100s=None, schedule_v_100s=None, net_income="0", adjustments_100s=None, contributions="0",
                      schedule_r=None, sales=None, elective_income="0", tax_lines_100s=None, schedule_j=None, schedule_k_100s=None, reviewed=False):
    """Form 100S, Sides 1 to 6, with Schedules F, J, K, V and R."""
    require_state_package("CA")
    reviewed_only("California", "Form 100S", reviewed)
    one_of("California", "kind of corporation", kind, ("general", "financial"))
    one_of("California", "minimum franchise tax", franchise_tax, ENTRY_CHOICES["franchise_tax"])
    exclusive("California", "Form 100S line 1", net_income, schedule_f_100s)
    out = {}
    if schedule_v_100s:
        out["schedule_v"] = _cogs(schedule_v_100s, COGS_100S, "7")
    if schedule_f_100s:
        f = read("California Schedule F", schedule_f_100s, INCOME_100S, ("4", "5"))
        f["1c"] = f["1a"] - f["1b"]
        f["2"] = out["schedule_v"]["8"] if schedule_v_100s else ZERO
        f["3"] = f["1c"] - f["2"]
        f["6"] = total(f, ("3", "4", "5"))
        f["14c"] = f["14a"] - f["14b"]
        f["21"] = total(f, (*S(7, 13), "14c", *S(15, 18), "19b", "20"))
        f["22"] = f["6"] - f["21"]
        out["schedule_f"], out["1"] = f, f["22"]
    elif schedule_v_100s:
        raise refuse('State CA Business', 'n/a', "California: Schedule V feeds Schedule F; fill in Schedule F too.", "California: Schedule V feeds Schedule F; fill in Schedule F too.")
    else:
        out.update(read("California", {"1": net_income}, (("1", ""),), True))
    out.update(read("California", adjustments_100s, ADJUST_100S, ("4", "5", "6")))
    out["8"] = total(out, S(1, 7))
    deducted = out["9"] + out["10"]
    _net(out, out["8"] - deducted - out["12"], "14", "15", "11", amount("California", "contributions", str(contributions or "0")), deducted, deducted, schedule_r, sales)
    out["13"] = total(out, S(9, 12))
    out.update(read("California", tax_lines_100s, TAX_100S))
    _losses(out, out["15"] - out["16"], ("17", "18", "19"), "17")
    out["20"] = out["15"] - total(out, S(16, 19))
    floor = Decimal(800) if franchise_tax == "applies" else ZERO
    annual = 800 * count("California", "QSubs", qsubs, 999)
    out["rate"] = "code:3.5" if kind == "financial" else "code:1.5"
    out["21"] = max(times(max(out["20"], ZERO), "0.035" if kind == "financial" else "0.015"), floor) + annual
    out["25"] = _credits(out, ("22", "23", "24"), out["21"], floor + annual)
    out["26"] = out["21"] - out["25"]
    out["29"] = times(amount("California", "elective tax income", str(elective_income or "0")), "0.093")
    out["30"] = total(out, S(26, 29))
    out["36"] = total(out, S(31, 35))
    if out["33"] > out["30"]:
        raise refuse('State CA Business', '33', "California Form 100S line 33: withholding claimed cannot be more than the tax; allocate the rest to the shareholders.", "California Form 100S line 33: withholding claimed cannot be more than the tax; allocate the rest to the shareholders.")
    _settle(out, out["30"], out["36"], 38)
    _schedule_j(out, schedule_j, "40", "41")
    _finish(out, "42")
    if schedule_k_100s:
        out["schedule_k"] = _schedule_k(schedule_k_100s, K_100S, out["1"], (("3c", ("3a",), ("3b",)),),
                                        ("19", ("1", "2", "3c", "4", "5", "6", "7", "8", "9", "10a", "10b"), ("11", "12a", "12b", "12c", "12d1", "12e", "12f")))
    return out


def _schedule_k(entered, boxes, ordinary, middle, last):
    """Columns (b) federal, (c) adjustment, (d) total; line 1 column (d) must be the ordinary income of the return."""
    unknown = set(entered) - set(boxes)
    if unknown:
        raise refuse('State CA Business', 'n/a', "California Schedule K: no such line: " + ", ".join(sorted(unknown)) + ".", "California Schedule K: no such line: " + ", ".join(sorted(unknown)) + ".")
    table = {}
    for tail, column in (("b", "federal"), ("c", "adjustment")):
        c = read("California Schedule K", {k: entered.get(k, {}).get(column) for k in boxes}, [(k, "") for k in boxes], True)
        for name, plus, minus in (*middle, last):
            c[name] = total(c, plus) - total(c, minus)
        table.update({f"{k}_{tail}": v for k, v in c.items()})
    names = {k[:-2] for k in table}
    table.update({k + "_d": table[k + "_b"] + table[k + "_c"] for k in names})
    if table["1_d"] != ordinary:
        raise refuse('State CA Business', '1', "California Schedule K line 1 column (d) must equal the ordinary income of the return.", "California Schedule K line 1 column (d) must equal the ordinary income of the return.")
    return table


def _pass_through(income, cost_of_goods):
    out, v = {}, read("California", income, INCOME_565)
    if cost_of_goods:
        out["cost_of_goods"] = _cogs(cost_of_goods, COGS_100S, "7")
    v["1c"] = v["1a"] - v["1b"]
    v["2"] = out["cost_of_goods"]["8"] if cost_of_goods else ZERO
    v["3"] = v["1c"] - v["2"]
    v["17c"] = v["17a"] - v["17b"]
    v["12"] = total(v, ("3", "4", "6", "8", "10")) - total(v, ("5", "7", "9", "11"))
    v["22"] = total(v, (*S(13, 16), "17c", *S(18, 21)))
    v["23"] = v["12"] - v["22"]
    return out, v


_K_LAST = lambda name: (name, ("1", "2", "3c", *S(5, 9), "4c", "10a", "10b", "11a", "11b", "11c"), ("12", "13a", "13b", "13c", "13d1", "13e", "13f"))
_K_MIDDLE = (("3c", ("3a",), ("3b",)), ("4c", ("4a", "4b"), ()))


def compute_form_565(*, annual_tax=True, income=None, cost_of_goods=None, elective_income="0", payments=None, schedule_k=None, schedule_r=None, sales=None, reviewed=False):
    """Form 565, Sides 1 and 2, with Schedules A, K and R. Losses (lines 5, 7, 9, 11) are typed as positive amounts."""
    require_state_package("CA")
    reviewed_only("California", "Form 565", reviewed)
    out, v = _pass_through(income, cost_of_goods)
    out.update(v)
    out.update(read("California", payments, PAY_565))
    out["24"] = Decimal(800) if annual_tax else ZERO
    out["25"] = times(amount("California", "elective tax income", str(elective_income or "0")), "0.093")
    out["27"] = total(out, ("24", "25", "26"))
    out["31"] = total(out, ("28", "29", "30"))
    if out["28"] > out["27"]:
        raise refuse('State CA Business', '28', "California Form 565 line 28: withholding claimed cannot be more than the tax; allocate the rest to the partners.", "California Form 565 line 28: withholding claimed cannot be more than the tax; allocate the rest to the partners.")
    _settle(out, out["27"], out["31"], 33)
    out["38"] = total(out, ("34", "35", "37"))
    _k_and_r(out, out["23"], schedule_k, schedule_r, sales)
    return out


def _k_and_r(out, ordinary, schedule_k, schedule_r, sales):
    if schedule_k:
        out["schedule_k"] = _schedule_k(schedule_k, K_565, ordinary, _K_MIDDLE, _K_LAST("21a"))
    if schedule_r or sales:
        if not schedule_k:
            raise refuse('State CA Business', '1a', "California Schedule R line 1a comes from Schedule K; fill in Schedule K too.", "California Schedule R line 1a comes from Schedule K; fill in Schedule K too.")
        out["schedule_r"] = _apportion(out["schedule_k"]["21a_d"], schedule_r, sales, ZERO, ZERO, ZERO)


def llc_fee(income):
    """The LLC fee chart (Form 568 booklet, General Information F)."""
    require_state_package("CA")
    return Decimal(next((fee for floor, fee in ((5000000, 11790), (1000000, 6000), (500000, 2500), (250000, 900)) if income >= floor), 0))


def compute_form_568(*, deployed_military=False, income=None, cost_of_goods=None, worksheet_iw=None, elective_income="0", nonconsenting=None, payments_568=None, schedule_k=None,
                     schedule_r=None, sales=None, reviewed=False):
    """Form 568, Sides 1, 2, 4, 5 and 7: tax and fee, Schedules A, B, IW, K, T and R."""
    require_state_package("CA")
    reviewed_only("California", "Form 568", reviewed)
    out, b = _pass_through(income, cost_of_goods)
    if income:
        out["schedule_b"] = b
    w = read("California Schedule IW", worksheet_iw, IW, ("1a", "2a", "3a", "8a"))
    if worksheet_iw:
        w["7"] = total(w, ("1a", "1b", "2a", "2b", "3a", "3b", "3c", "4", "5", "6"))
        w["8c"], w["9c"] = w["8a"] + w["8b"], w["9a"] + w["9b"]
        w["17"] = max(total(w, ("7", "8c", "9c", *S(10, 16))), ZERO)
        out["worksheet_iw"] = w
    elif income:
        raise refuse('State CA Business', 'n/a', "California Form 568: every LLC completes Schedule IW.", "California Form 568: every LLC completes Schedule IW.")
    out["1"] = w.get("17", ZERO)
    out["2"], out["3"] = (ZERO, ZERO) if deployed_military else (llc_fee(out["1"]), Decimal(800))
    out["4"] = times(amount("California", "elective tax income", str(elective_income or "0")), "0.093")
    t = {}
    for i, m in enumerate(nonconsenting or (), 1):
        rate = RATES[one_of("California", "member kind", m["kind"], tuple(RATES))]
        t.update({f"{i}a": "code:" + m["name"], f"{i}c": amount("California", "share of income", str(m["income"])), f"{i}d": f"code:{Decimal(rate) * 100:f}",
                  f"{i}f": amount("California", "withheld", str(m.get("withheld") or "0"))})
        t[f"{i}e"] = times(t[f"{i}c"], rate)
        t[f"{i}g"] = over(t[f"{i}e"], t[f"{i}f"])
    if t:
        t["total"] = sum((v for k, v in t.items() if k.endswith("g")), ZERO)
        out["schedule_t"] = t
    out["5"] = t.get("total", ZERO)
    out.update(read("California", payments_568, PAY_568))
    out["7"] = total(out, S(2, 6))
    out["12"] = total(out, S(8, 11))
    if out["11"] > out["7"]:
        raise refuse('State CA Business', '11', "California Form 568 line 11: withholding claimed cannot be more than the tax and fee; allocate the rest to the members.", "California Form 568 line 11: withholding claimed cannot be more than the tax and fee; allocate the rest to the members.")
    _settle(out, out["7"], out["12"], 14)
    if out["18"] > out["17"]:
        raise refuse('State CA Business', 'n/a', "California: the amount credited to 2026 cannot be more than the overpayment.", "California: the amount credited to 2026 cannot be more than the overpayment.")
    out["19"] = out["17"] - out["18"]
    out["21"] = max(total(out, ("15", "16", "18", "20")) - out["17"], ZERO)
    _k_and_r(out, b["23"], schedule_k, schedule_r, sales)
    return out
