"""North Carolina 2025 Forms CD-405 (C corporation) and CD-401S (S corporation): franchise tax and income tax, entered by line.

Sources (pinned, data/nc-2025-sources-sha256.json): the two forms (Web 7-25) and their instructions (Web 1-26). Printed on the forms: franchise tax $1.50 per $1,000 of
net worth ($200 to $500 up to $1,000,000 for a C corporation, $200 for an S corporation; the part above $1,000,000 adds .0015), at most $150,000 for a holding company (instructions,
page 1); income tax 2.25% (C corporation), 4.25% (S corporation composite or taxed return); contributions limited to 5% (Schedule I); apportionment percent with four decimals.
Typed, not computed: the State net loss, percentage depletion, tax credits (CD-425), Form NC-PE totals, underpayment charge, interest and penalties.
Refused: a combined return, and a net loss or credits above what the lines allow. A special apportionment percent (Schedule O Part 3) may be typed.
"""
from decimal import Decimal

from taxora._state_business import exclusive, over, read, reviewed_only, share, split_percent, times, total
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
NET_WORTH = _b("1=total assets; 2=total liabilities; 4=accumulated depreciation; 6=affiliated indebtedness")
_COSTS = "; 23=pension and profit-sharing plans; 24=employee benefit programs; 25=energy efficient buildings; 26=other deductions; 29=special deductions, Form 1120 line 29b"
FEDERAL = _b("1a=gross receipts; 1b=returns and allowances; 2=cost of goods sold; 4=dividends; 5a=U.S. interest; 5b=other interest; 6=gross rents; 7=gross royalties; 8=capital gain net income; 9=net gain or loss; "
             "10=other income; 12=officers' compensation; 13=salaries and wages; 14=repairs; 15=bad debts; 16=rents; 17=taxes and licenses; 18=interest; 19=charitable contributions; 20a=depreciation; "
             "20b=depreciation in cost of goods sold; 21=depletion; 22=advertising" + _COSTS)
FEDERAL_S = _b("1a=gross receipts; 1b=returns and allowances; 2=cost of goods sold; 4=net gain or loss; 5=other income or loss; 7=officers' compensation; 8=salaries and wages; 9=repairs; 10=bad debts; 11=rents; "
               "12=taxes and licenses; 13=interest; 14a=depreciation; 14b=depreciation in cost of goods sold; 15=depletion; 16=advertising; 17=pension and profit-sharing plans; 18=employee benefit programs; "
               "19=energy efficient buildings; 20=other deductions")
ADJUSTMENTS = _b("1a=taxes based on net income; 1b=contributions; 1c=royalties to related members; 1d=net interest to related members; 1e=expenses of income not taxed; 1f=bonus depreciation; "
                 "1g=section 179 expense; 1h=other additions; 3a=U.S. obligation interest; 3b=other deductible dividends; 3c=royalties from related members; 3d=interest expense to related members; "
                 "3e=bonus depreciation; 3f=section 179 expense; 3g=other deductions")
CONTRIBUTIONS = _b("1a=to donees outside North Carolina; 2a=to North Carolina donees; 2d=to the State and its subdivisions")
SHARES = _b("1=ordinary business income; 2=net rental real estate income; 3=other net rental income; 4=interest; 5=ordinary dividends; 6=royalties; 7=net short-term capital gain; 8=net long-term capital gain; "
            "9=net section 1231 gain; 10=other income")
TAX = _b("3=franchise tax extension payment; 4=franchise tax credits; 18=percentage depletion over cost; 19=State net loss; 24a=income tax extension; 24b=estimated tax; 24c=partnership payment; "
         "24d=nonresident withholding; 24e=tax credits; 31=underpayment of estimated tax; 32a=interest; 32b=penalties; 35=applied to 2026; 36=wildlife fund; 37=education endowment fund")
TAX_S = _b("3=franchise tax extension payment; 4=franchise tax credits; 18=separately stated items; 20a=income tax extension; 20b=estimated tax; 20c=partnership payment; 20d=nonresident withholding; "
           "20e=tax credits; 27=underpayment of estimated tax; 28a=interest; 28b=penalties; 31=applied to 2026; 32=wildlife fund; 33=education endowment fund")
RECEIPTS = _b("1=gross receipts; 2=gross rents; 3=gross royalties; 4=dividends; 5=interest; 6=other apportionable income; 7=share of receipts from noncorporate entities")
ENTRY_TABLES = {"net_worth": record(*NET_WORTH), "schedule_g": record(*FEDERAL), "schedule_g_s": record(*FEDERAL_S), "adjustments": record(*ADJUSTMENTS), "contributions": record(*CONTRIBUTIONS),
                "schedule_h": record(*SHARES[1:]), "tax_lines": record(*TAX), "tax_lines_s": record(*TAX_S), "receipts": grid(RECEIPTS, ("nc", "Within North Carolina"), ("everywhere", "Everywhere")),
                "nonapportionable": rows(Box("kind", "(A) kind of income", "text", True), ("gross", "(B) gross amount"), ("expenses", "(C) related expenses"), ("nc", "(E) net amount allocated to N.C."), limit=5)}
ENTRY_CHOICES = {"income_tax": ("none", "composite", "taxed_s_corporation")}
ENTRY_CAPTIONS = {"net_worth": "Schedule C: net worth", "schedule_g": "Schedule G: federal taxable income", "schedule_g_s": "Schedule G: ordinary business income", "adjustments": "Schedule H: adjustments",
                  "contributions": "Schedule I: contributions", "schedule_h": "Schedule H: other income items", "tax_lines": "Schedules A and B: payments and credits", "tax_lines_s": "Schedules A and B: payments and credits",
                  "receipts": "Schedule O Part 2: apportionment factor", "nonapportionable": "Schedule N: nonapportionable income", "special_percent": "Schedule O Part 3: special apportionment percent",
                  "federal_income": "Line 7, when Schedule G is not completed", "ordinary_income": "Ordinary business income, when Schedule G is not completed", "holding_company": "Holding company exception",
                  "additions": "Schedule I line 1: additions (Form NC-PE)", "deductions": "Schedule I line 2: deductions (Form NC-PE)", "income_tax": "Income tax paid by the corporation",
                  "nonresident_income": "Line 16: income of nonresidents in the composite return"}


def _factor(out, receipts, special_percent):
    """The factor for Schedule O; its two printed parts are set as `out['pw']`, `out['pf']` by the callers."""
    special = Decimal(str(special_percent or "0"))
    if special:
        if receipts or not 0 < special <= 100 or special != round(special, 4):
            raise refuse('State NC Business', 'n/a', "North Carolina special apportionment percent: up to 100 with four decimals, and not together with Schedule O Part 2.", "North Carolina special apportionment percent: up to 100 with four decimals, and not together with Schedule O Part 2.")
        out["schedule_o"] = {"part3": f"code:{special:.4f}"}
        return special / 100
    if not receipts:
        return Decimal(1)
    unknown = set(receipts) - {k for k, _ in RECEIPTS}
    if unknown:
        raise refuse('State NC Business', 'n/a', "North Carolina Schedule O: unknown line.", "North Carolina Schedule O: unknown line.")
    o = {f"{k}_{c}": amount("North Carolina", "receipts", str(receipts.get(k, {}).get(c) or "0")) for k, _ in RECEIPTS for c in ("nc", "everywhere")}
    for c in ("nc", "everywhere"):
        o["8_" + c] = sum((v for k, v in o.items() if k.endswith("_" + c)), ZERO)
    factor = share("North Carolina", "apportionment factor", o["8_nc"], o["8_everywhere"], 6)
    o["9"] = f"code:{factor * 100:.4f}"
    out["schedule_o"] = o
    return factor


def _franchise(out, net_worth, factor, tax, holding_company):
    c = read("North Carolina", net_worth, NET_WORTH, ("6",))
    c["3"] = c["1"] - c["2"]
    c["5"] = c["3"] - c["4"]
    c["7"] = c["5"] + c["6"]
    c["8w"], c["8f"] = split_percent(factor, 4)
    c["9"] = times(c["7"], factor)
    out["schedule_c"], out["1"] = c, max(c["9"], ZERO)
    out["2"] = tax(out["1"])
    if holding_company:
        out["2"] = min(out["2"], Decimal(150000))
    if out["4"] > out["2"]:
        raise refuse('State NC Business', 'n/a', "North Carolina franchise tax credits cannot be more than the tax.", "North Carolina franchise tax credits cannot be more than the tax.")
    paid = out["3"] + out["4"]
    out["5"], out["6"] = over(out["2"], paid), over(paid, out["2"])


def _nonapportionable(out, entered):
    if not entered:
        return ZERO, ZERO
    n = {}
    for i, row in enumerate(entered, 1):
        n[f"{i}a"] = "code:" + row["kind"]
        for column, key in (("b", "gross"), ("c", "expenses"), ("e", "nc")):
            n[f"{i}{column}"] = signed(str(row.get(key) or "0"))
        n[f"{i}d"] = n[f"{i}b"] - n[f"{i}c"]
    n["1"], n["2"] = (sum((v for k, v in n.items() if len(k) == 2 and k[1] == c), ZERO) for c in "de")
    out["schedule_n"] = n
    return n["1"], n["2"]


def _balance(out, franchise, income, charge, interest, penalty, first, uses):
    """Franchise and income balances (overpayments below zero), then total due or overpayment and its uses."""
    n = lambda i: str(first + i)
    out[n(0)], out[n(1)] = franchise, income
    out[n(2)] = franchise + income
    out[n(4) + "c"] = out[interest] + out[penalty]
    due = out[n(2)] + out[charge] + out[n(4) + "c"]
    out[n(5)], out[n(6)] = max(due, ZERO), max(-due, ZERO)
    if total(out, uses) > out[n(6)]:
        raise refuse('State NC Business', 'n/a', "North Carolina: the amounts applied or contributed cannot be more than the overpayment.", "North Carolina: the amounts applied or contributed cannot be more than the overpayment.")
    out[n(10)] = out[n(6)] - total(out, uses)


def franchise_tax_c(net_worth):
    """CD-405 Schedule A line 2."""
    require_state_package("NC")
    if net_worth <= 1000000:
        return min(max(times(net_worth, "0.0015"), Decimal(200)), Decimal(500))
    return times(net_worth - 1000000, "0.0015") + 500


def franchise_tax_s(net_worth):
    """CD-401S Schedule A line 2."""
    require_state_package("NC")
    return times(max(net_worth - 1000000, ZERO), "0.0015") + 200


def compute_cd405(*, net_worth=None, holding_company=False, federal_income="0", schedule_g=None, adjustments=None, contributions=None, nonapportionable=None, receipts=None,
                  special_percent="0", tax_lines=None, reviewed=False):
    require_state_package("NC")
    reviewed_only("North Carolina", "Form CD-405", reviewed)
    exclusive("North Carolina", "CD-405 line 7", federal_income, schedule_g)
    out = read("North Carolina", tax_lines, TAX)
    factor = _factor(out, receipts, special_percent)
    _franchise(out, net_worth, factor, franchise_tax_c, holding_company)
    out["7"] = signed(str(federal_income or "0"))
    if schedule_g:
        g = read("North Carolina", schedule_g, FEDERAL, ("8", "9", "10"))
        g["1c"] = g["1a"] - g["1b"]
        g["3"] = g["1c"] - g["2"]
        g["11"] = total(g, ("3", "4", "5a", "5b", *S(6, 10)))
        g["20c"] = g["20a"] - g["20b"]
        g["27"] = total(g, (*S(12, 19), "20c", *S(21, 26)))
        g["28"] = g["11"] - g["27"]
        g["30"] = out["7"] = g["28"] - g["29"]
        out["schedule_g"] = g
    h = read("North Carolina", adjustments, ADJUSTMENTS)
    h["2"], h["4"] = total(h, ["1" + c for c in "abcdefgh"]), total(h, ["3" + c for c in "abcdefg"])
    h["5"] = out["8"] = h["2"] - h["4"]
    out["schedule_h"] = h
    out["9"] = out["7"] + out["8"]
    i = read("North Carolina", contributions, CONTRIBUTIONS)
    if total(i, ("1a", "2a", "2d")) and schedule_g and schedule_g.get("19") and not h["1b"]:
        raise refuse('State NC Business', '1b', "North Carolina: add back the federal contributions on Schedule H line 1b.", "North Carolina: add back the federal contributions on Schedule H line 1b.")
    i["1b"] = times(max(out["9"], ZERO), "0.05")
    i["1c"] = out["10"] = min(i["1a"], i["1b"])
    out["11"] = out["9"] - out["10"]
    out["12"], out["16"] = _nonapportionable(out, nonapportionable)
    out["13"] = out["11"] - out["12"]
    out["14w"], out["14f"] = split_percent(factor, 4)
    out["15"] = times(out["13"], factor)
    out["17"] = out["15"] + out["16"]
    if out["19"] and out["19"] > max(out["17"] - out["18"], ZERO):
        raise refuse('State NC Business', 'n/a', "North Carolina State net loss cannot be more than the income it reduces.", "North Carolina State net loss cannot be more than the income it reduces.")
    out["20"] = out["17"] - out["18"] - out["19"]
    i["2b"] = times(max(out["20"], ZERO), "0.05")
    i["2c"] = min(i["2a"], i["2b"])
    i["2e"] = out["21"] = i["2c"] + i["2d"]
    if total(i, ("1a", "2a", "2d")):
        out["schedule_i"] = i
    out["22"] = out["20"] - out["21"]
    out["23"] = times(max(out["22"], ZERO), "0.0225")
    if out["24e"] > out["23"]:
        raise refuse('State NC Business', 'n/a', "North Carolina tax credits cannot be more than the income tax.", "North Carolina tax credits cannot be more than the income tax.")
    out["25"] = total(out, ("24a", "24b", "24c", "24d", "24e"))
    out["26"], out["27"] = over(out["23"], out["25"]), over(out["25"], out["23"])
    _balance(out, out["5"] - out["6"], out["26"] - out["27"], "31", "32a", "32b", 28, ("35", "36", "37"))
    return out


def compute_cd401s(*, net_worth=None, holding_company=False, ordinary_income="0", schedule_g_s=None, schedule_h=None, additions="0", deductions="0", nonapportionable=None, receipts=None,
                   special_percent="0", income_tax="none", nonresident_income="0", tax_lines_s=None, reviewed=False):
    require_state_package("NC")
    reviewed_only("North Carolina", "Form CD-401S", reviewed)
    if income_tax not in ENTRY_CHOICES["income_tax"]:
        raise refuse('State NC Business', 'n/a', "North Carolina income tax paid by the corporation must be none, composite or taxed_s_corporation.", "North Carolina income tax paid by the corporation must be none, composite or taxed_s_corporation.")
    exclusive("North Carolina", "Schedule H line 1", ordinary_income, schedule_g_s)
    out = read("North Carolina", tax_lines_s, TAX_S, ("18",))
    factor = _factor(out, receipts, special_percent)
    _franchise(out, net_worth, factor, franchise_tax_s, holding_company)
    h = read("North Carolina", {**(schedule_h or {}), "1": ordinary_income}, SHARES, True)
    if schedule_g_s:
        g = read("North Carolina", schedule_g_s, FEDERAL_S, ("4", "5"))
        g["1c"] = g["1a"] - g["1b"]
        g["3"] = g["1c"] - g["2"]
        g["6"] = total(g, ("3", "4", "5"))
        g["14c"] = g["14a"] - g["14b"]
        g["21"] = total(g, (*S(7, 13), "14c", *S(15, 20)))
        g["22"] = h["1"] = g["6"] - g["21"]
        out["schedule_g"] = g
    h["11"] = out["7"] = total(h, S(1, 10))
    i = {"1": amount("North Carolina", "additions", str(additions or "0")), "2": amount("North Carolina", "deductions", str(deductions or "0"))}
    i["3"] = out["8"] = i["1"] - i["2"]
    out["schedule_h"], out["schedule_i"] = h, i
    out["9"] = out["7"] + out["8"]
    out["10"], out["14"] = _nonapportionable(out, nonapportionable)
    out["11"] = out["9"] - out["10"]
    out["12w"], out["12f"] = split_percent(factor, 4)
    out["13"] = times(out["11"], factor)
    out["15"] = out["13"] + out["14"]
    share_ = signed(str(nonresident_income or "0"))
    if (share_ and income_tax != "composite") or (income_tax == "none" and out["18"]):
        raise refuse('State NC Business', '16', "North Carolina lines 16 to 18 are for a composite or taxed S corporation return.", "North Carolina lines 16 to 18 are for a composite or taxed S corporation return.")
    out["16"], out["17"] = share_, out["15"] if income_tax == "taxed_s_corporation" else ZERO
    if income_tax == "composite" and out["15"] >= 0 and share_ > out["15"]:
        raise refuse('State NC Business', '16', "North Carolina line 16 cannot be more than line 15.", "North Carolina line 16 cannot be more than line 15.")
    out["19"] = times(max(total(out, ("16", "17", "18")), ZERO), "0.0425")
    if out["20e"] > out["19"]:
        raise refuse('State NC Business', 'n/a', "North Carolina tax credits cannot be more than the income tax.", "North Carolina tax credits cannot be more than the income tax.")
    out["21"] = total(out, ("20a", "20b", "20c", "20d", "20e"))
    out["22"], out["23"] = over(out["19"], out["21"]), over(out["21"], out["19"])
    _balance(out, out["5"] - out["6"], out["22"] - out["23"], "27", "28a", "28b", 24, ("31", "32", "33"))
    return out
