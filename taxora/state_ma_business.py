"""Massachusetts 2025 Forms 355 (business corporation excise), 355S (S corporation excise) and 3 (partnership), entered by line, with Schedules A, B, C, D, E-1, E and F.

Sources (pinned, data/ma-2025-sources-sha256.json): the three forms, Schedules F and S, and the instructions. Printed rates: .0026 of taxable tangible property or net worth, 8% of income (355);
2% of an S corporation's income from $6,000,000 of receipts and 3% from $9,000,000; minimum excise $456 (never prorated). Schedule C applies when Schedule B line 15 is 10% or more, else Schedule D.
From 2025 the apportionment is the sales factor alone, six decimals; without a sales factor it is the average of the property and payroll percentages in use.
A short year (`months`) prorates the property or net worth measure and annualizes S corporation receipts (the difference goes on Schedule S line 11), as the instructions say.
Typed, not computed: Schedules NOL, ABI, ABIE, CMS (credits), CRS, 63-WH, Schedule S shareholder lines and Schedules SK-1 and 3K-1.
Not printed: the State accepts these returns only electronically, and its forms are stamped "E-File Only".
Refused: combined reporting (355U), industry-specific and alternative apportionment (Form AA-1), financial institutions, and security corporations (355SC).
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, rounded, share, times, total
from taxora.entry_state_tables import grid, record
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed, whole
from .diagnostics import refuse

S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
FIXED = _b("1a=buildings; 1b=land; 1c=motor vehicles and trailers; 1d=machinery taxed locally; 1e=machinery not taxed locally; 1f=equipment; 1g=fixtures; 1h=leasehold improvements taxed locally; "
           "1i=leasehold improvements not taxed locally; 1j=other fixed depreciable assets; 1k=construction in progress; 5a=buildings and other assets outside Massachusetts; 5b=land outside Massachusetts; "
           "6=leaseholds outside Massachusetts")
BALANCE = _b("2a=general merchandise in Massachusetts; 2b=exempt goods; 3=supplies in Massachusetts; 8=inventories outside; 9=supplies outside; 12a=investments in subsidiaries at least 80% owned; "
             "12b=other investments; 13=notes receivable; 14=accounts receivable; 15=intercompany receivables; 16=cash; 17=other assets; 19a=mortgages on locally taxed property; 19b=other mortgages; "
             "20=bonds and other funded debt; 21=accounts payable; 22=intercompany payable; 23=notes payable; 24=miscellaneous current liabilities; 25=accrued liabilities; 27=capital stock; 28=paid-in surplus; "
             "29=retained earnings; 30=undistributed S corporation income; 32=treasury stock")
CERTIFIED = _b("2f=certified industrial waste and air treatment facilities; 2g=certified solar or wind power")
DIVIDENDS = _b("1=total dividends; 2=Massachusetts corporate trusts; 3=non-wholly-owned DISCs; 4=less than 15% of the stock owned; 5=RICs; 6=REITs")
INCOME = _b("1=gross receipts or sales; 2=gross profit; 3=other deductions; 4=net income, Form 1120 line 28; 5=allowable U.S. wage credit; 7=state and municipal bond interest; 8=state and foreign taxes deducted; "
            "9=bonus depreciation adjustment; 10=intangible expense add back; 11=interest expense add back; 13=other adjustments; 15=abandoned building renovation cost (10% is deducted); "
            "17=exceptions, intangible expense; 18=exceptions, interest expense; 22=income not subject to apportionment; 24=solar or wind power deduction; 26=net operating loss deduction; 28=loss available for carryover")
_TAIL = ("=credit recapture; {}=additional tax on installment sales; {}=total credits; {}=endangered wildlife contribution; {}=prior year overpayment applied; {}=estimated tax payments; {}=paid with extension; "
         "{}=paid with original return (amended); {}=corporate excise withheld; {}=total refundable credits; {}=overpayment credited to next year; {}=Form M-2220 penalty; {}=late penalties; {}=interest")
EXCISE = _b("4" + _TAIL.format("5", "7", "12", "14", "15", "16", "17", "18", "19", "22", "25a", "25b", "26"))
EXCISE_S = _b("3=qualified taxable income and passive income;7" + _TAIL.format("8", "10", "15", "17", "18", "19", "20", "21", "22", "25", "28a", "28b", "29"))
RECEIPTS_S = _b("1=gross receipts or sales; 2=net gain; 3=gross income, rental real estate; 4=gross income, other rental; 5=interest; 6=dividends; 7=royalties; 8=net short-term capital gain; "
                "9=net long-term capital gain; 10=section 1231 gain; 11=other income; 13=inter-company receipts included; 15=receipts of related entities in the unitary business")
FACTORS = _b("1a=property owned (average); 1b=property rented (capitalized); 2a=total payroll; 3a=tangibles, Massachusetts destination; 3b=tangibles, throwback and worldwide; 3c=services; 3d=rents and royalties; 3e=other")
PARTNERSHIP = _b("1=gross income; 9=withholding, Schedules 3K-1; 10=paid with composite return; 11=withheld by lower-tier entities; 12=composite payments by lower-tier entities; 13=ordinary income; 14=other income; "
                 "15=state, local and foreign taxes; 17=section 1231 gains included in line 16; 19=adjustments; 21=rental real estate income; 22=adjustments; 24=other rental income; 25=adjustments; "
                 "27=U.S. interest, dividends and royalties; 28=U.S. obligation interest; 29=Massachusetts bank interest; 30=other interest and dividends; 31=other states' bond interest; 32=royalties; "
                 "33=short-term gains; 34=short-term losses; 35=business property gain, one year or less; 36=business property loss, one year or less; 37=net long-term gain; 38=section 1231 gain not in line 37; "
                 "39=collectibles and pre-1996 installment gains; 40=adjustments; 47a=taxes due to another jurisdiction; 47b=other credits; 48=credit recapture; 49=gross receipts; 50=total income; 51=bad debts; "
                 "52=interest; 54=investment interest expense")
ENTRY_TABLES = {"capital_assets": grid(FIXED, ("cost", "Original cost"), ("depreciation", "Accumulated depreciation")), "balance_sheet": record(*BALANCE), "certified": record(*CERTIFIED), "dividends": record(*DIVIDENDS),
                "income": record(*INCOME), "schedule_f": grid(FACTORS, ("ma", "Massachusetts"), ("worldwide", "Worldwide")), "excise": record(*EXCISE), "excise_s": record(*EXCISE_S),
                "receipts": record(*RECEIPTS_S), "lines": record(*PARTNERSHIP)}
ENTRY_CAPTIONS = {"capital_assets": "Schedule A: capital assets", "balance_sheet": "Schedule A: other assets, liabilities and capital", "certified": "Schedule C: certified property", "dividends": "Schedule E-1: dividends",
                  "income": "Schedule E: income", "schedule_f": "Income apportionment", "excise": "Excise calculation", "excise_s": "Excise calculation", "receipts": "Schedule S: receipts", "lines": "Form 3 lines",
                  "classified_manufacturer": "Classified manufacturer (machinery is exempt from local tax)", "months": "Months in the tax year", "sales_factor_inapplicable": "Sales factor is inapplicable"}
_FREE = ("4", "9", "13", "22")


def _apportion(entered, inapplicable):
    """Schedule F lines and the percentage as a fraction, or ({}, 1) for a business taxable only in Massachusetts."""
    if not entered:
        if inapplicable:
            raise refuse('State MA Business', 'n/a', "Massachusetts: complete the property and payroll factors when the sales factor is inapplicable.", "Massachusetts: complete the property and payroll factors when the sales factor is inapplicable.")
        return {}, Decimal(1)
    names = [k for k, _ in FACTORS]
    if set(entered) - set(names):
        raise refuse('State MA Business', 'n/a', "Massachusetts Schedule F: unknown line.", "Massachusetts Schedule F: unknown line.")
    f = {f"{k}_{c}": amount("Massachusetts", "Schedule F", str(entered.get(k, {}).get(c) or "0")) for k in names for c in ("ma", "worldwide")}
    if f["3a_worldwide"]:
        raise refuse('State MA Business', '3a', "Massachusetts Schedule F line 3a has no worldwide amount: enter all tangible sales on line 3b, worldwide column.", "Massachusetts Schedule F line 3a has no worldwide amount: enter all tangible sales on line 3b, worldwide column.")
    for c in ("ma", "worldwide"):
        f["1c_" + c], f["3f_" + c] = f["1a_" + c] + f["1b_" + c], total(f, ["3" + x + "_" + c for x in "abcde"])
    for line, part in (("1d", "1c"), ("2b", "2a"), ("3g", "3f")):
        if f[part + "_worldwide"]:
            f[line] = share("Massachusetts", f"Schedule F line {line}", f[part + "_ma"], f[part + "_worldwide"], 6)
    if inapplicable:
        used = [f[k] for k in ("1d", "2b") if k in f]
        if "3g" in f or not used:
            raise refuse('State MA Business', 'n/a', "Massachusetts: without a sales factor, enter property or payroll and no sales.", "Massachusetts: without a sales factor, enter property or payroll and no sales.")
        f["4"] = f["5"] = rounded(sum(used) / len(used), 6)
    elif "3g" not in f:
        raise refuse('State MA Business', 'n/a', "Massachusetts Schedule F: worldwide sales are needed, or mark the sales factor as inapplicable.", "Massachusetts Schedule F: worldwide sales are needed, or mark the sales factor as inapplicable.")
    else:
        f["5"] = f["3g"]
    return f, f["5"]


def _property(out, capital_assets, balance_sheet, certified, classified, percent):
    """Schedules A, B and C or D; returns (taxable tangible property, taxable net worth), one of them zero."""
    a = read("Massachusetts", balance_sheet, BALANCE, ("29", "30"))
    names = [k for k, _ in FIXED]
    entered = capital_assets or {}
    if set(entered) - set(names):
        raise refuse('State MA Business', 'n/a', "Massachusetts Schedule A: unknown line.", "Massachusetts Schedule A: unknown line.")
    for k in names:
        cost, worn = (amount("Massachusetts", f"Schedule A line {k}", str(entered.get(k, {}).get(c) or "0")) for c in ("cost", "depreciation"))
        if worn > cost or (worn and k in ("1b", "1k", "5b")):
            raise refuse('State MA Business', 'see message', f"Massachusetts Schedule A line {k}: depreciation cannot be more than the cost, and land and construction have none.", f"Massachusetts Schedule A line {k}: depreciation cannot be more than the cost, and land and construction have none.")
        a[k + "_cost"], a[k + "_depreciation"], a[k] = cost, worn, cost - worn
    a["1l"], a["7"] = total(a, ["1" + c for c in "abcdefghijk"]), total(a, ("5a", "5b", "6"))
    a["4"], a["10"] = total(a, ("1l", "2a", "2b", "3")), total(a, ("7", "8", "9"))
    a["11"] = a["4"] + a["10"]
    a["18"], a["26"], a["31"] = total(a, ("11", "12a", "12b", *S(13, 17))), total(a, ("19a", "19b", *S(20, 25))), total(a, S(27, 30))
    a["33"] = max(a["26"] + a["31"] - a["32"], ZERO)
    a["out_of_balance"] = a["18"] - a["33"]
    machinery = ZERO if classified else a["1d"]
    b = {"1": a["4"], "2": a["1a"] + a["1b"], "3": a["1c"], "4": machinery, "5": a["1h"]}
    b["6"] = b["9"] = total(b, S(2, 5))
    b["7"], b["8"] = b["1"] - b["6"], a["18"]
    b["10"], b["11"] = b["8"] - b["9"], a["12a"]
    b["12"], b["13"] = max(b["10"] - b["11"], ZERO), percent
    b["14"] = times(b["12"], percent)
    most = Decimal("9.999999")                            # the largest entry the instructions allow on line 15
    b["15"] = min(rounded(b["7"] / b["14"], 6), most) if b["14"] else most if b["7"] else ZERO
    out["schedule_a"], out["schedule_b"] = a, b
    if b["15"] >= Decimal("0.1"):
        c = {"1": a["4"], "2a": b["2"], "2b": b["3"], "2c": machinery, "2d": b["5"], "2e": a["2b"], **read("Massachusetts", certified, CERTIFIED)}
        c["3"] = total(c, ["2" + x for x in "abcdefg"])
        c["4"] = over(c["1"], c["3"])
        out["schedule_c"] = c
        return c["4"], ZERO
    d = {"1": a["18"], "2": a["26"], "3": b["6"], "4": a["19a"], "6": a["12a"], "9": percent}
    d["5"] = over(d["3"], d["4"])
    d["7"] = total(d, ("2", "5", "6"))
    d["8"] = over(d["1"], d["7"])
    d["10"] = times(d["8"], percent)
    out["schedule_d"] = d
    return ZERO, d["10"]


def _income(out, income, dividends, percent):
    e = read("Massachusetts", income, INCOME, _FREE)
    x = read("Massachusetts", dividends, DIVIDENDS)
    x["7"] = total(x, S(2, 6))
    if x["7"] > x["1"]:
        raise refuse('State MA Business', 'n/a', "Massachusetts Schedule E-1: the taxable dividends cannot be more than the total.", "Massachusetts Schedule E-1: the taxable dividends cannot be more than the total.")
    x["8"] = x["1"] - x["7"]
    x["9"] = e["16"] = times(x["8"], "0.95")
    e["6"] = e["4"] - e["5"]
    e["14"] = total(e, ("6", "7", "8", "9", "10", "11", "13"))
    e["15_cost"], e["15"] = e["15"], times(e["15"], "0.10")
    e["19"], e["20"] = e["14"] - total(e, S(15, 18)), percent
    e["21"] = times(e["19"], percent)
    e["23"] = e["21"] + e["22"]
    e["25"] = e["23"] - e["24"]
    if e["26"] > max(e["25"], ZERO):
        raise refuse('State MA Business', '26', "Massachusetts Schedule E line 26: the net operating loss deduction cannot be more than the income.", "Massachusetts Schedule E line 26: the net operating loss deduction cannot be more than the income.")
    e["27"] = e["25"] - e["26"]
    if e["23"] < 0 and not e["28"]:
        e["28"] = -e["23"]
    out["schedule_e1"], out["schedule_e"] = x, e
    return max(e["27"], ZERO)


def _measures(out, property_, worth, months):
    if type(months) is not int or not 1 <= months <= 12:
        raise refuse('State MA Business', 'n/a', "Massachusetts months in the tax year must be 1 to 12.", "Massachusetts months in the tax year must be 1 to 12.")
    part = Decimal(months) / 12
    out["1_base"], out["2_base"] = whole(property_ * part), whole(worth * part)
    out["1"], out["2"] = times(out["1_base"], "0.0026"), times(out["2_base"], "0.0026")


def _settle(out, first, before, penalties):
    """Excise after credits through the total due; `first` is the line number of the credits."""
    n = lambda i: str(first + i)
    if out[n(0)] > out[before]:
        raise refuse('State MA Business', 'n/a', "Massachusetts credits cannot be more than the excise before credits.", "Massachusetts credits cannot be more than the excise before credits.")
    out[n(1)] = out[before] - out[n(0)]
    out[n(3)] = Decimal(456)
    out[n(4)] = max(out[n(1)], out[n(3)])
    out[n(6)] = out[n(4)] + out[n(5)]
    out[n(13)] = total(out, [n(i) for i in range(7, 13)])
    out[n(14)] = over(out[n(13)], out[n(6)])
    if out[n(15)] > out[n(14)]:
        raise refuse('State MA Business', 'n/a', "Massachusetts: the amount credited to next year cannot be more than the overpayment.", "Massachusetts: the amount credited to next year cannot be more than the overpayment.")
    out[n(16)], out[n(17)] = out[n(14)] - out[n(15)], over(out[n(6)], out[n(13)])
    out[n(18)] = total(out, penalties)
    out[n(20)] = total(out, (n(17), n(18), n(19)))


def compute_ma355(*, income=None, dividends=None, capital_assets=None, balance_sheet=None, certified=None, classified_manufacturer=False, schedule_f=None, sales_factor_inapplicable=False,
                  excise=None, months=12, reviewed=False):
    require_state_package("MA")
    reviewed_only("Massachusetts", "Form 355", reviewed)
    out = read("Massachusetts", excise, EXCISE)
    f, percent = _apportion(schedule_f, sales_factor_inapplicable)
    if f:
        out["schedule_f"] = f
    _measures(out, *_property(out, capital_assets, balance_sheet, certified, classified_manufacturer, percent), months)
    out["3_base"] = _income(out, income, dividends, percent)
    out["3"] = times(out["3_base"], "0.08")
    out["6"] = total(out, S(1, 5))
    _settle(out, 7, "6", ("25a", "25b"))
    return out


def compute_ma355s(*, receipts=None, income=None, dividends=None, capital_assets=None, balance_sheet=None, certified=None, classified_manufacturer=False, schedule_f=None, sales_factor_inapplicable=False,
                   excise_s=None, months=12, reviewed=False):
    require_state_package("MA")
    reviewed_only("Massachusetts", "Form 355S", reviewed)
    out = read("Massachusetts", excise_s, EXCISE_S)
    f, percent = _apportion(schedule_f, sales_factor_inapplicable)
    if f:
        out["schedule_f"] = f
    _measures(out, *_property(out, capital_assets, balance_sheet, certified, classified_manufacturer, percent), months)
    s = read("Massachusetts", receipts, RECEIPTS_S)
    s["11"] += whole(total(s, S(1, 11)) * 12 / months) - total(s, S(1, 11))
    s["12"] = total(s, S(1, 11))
    s["14"] = over(s["12"], s["13"])
    s["16"] = s["14"] + s["15"]
    s["17"] = s["16"] if s["13"] or s["15"] else s["12"]
    out["schedule_s"], out["4"] = s, s["17"]
    out["3_base"], out["3"] = out["3"], times(out["3"], "0.08")
    out["5"] = _income(out, income, dividends, percent) if out["4"] >= 6000000 else ZERO
    out["6"] = times(out["5"], "0.03" if out["4"] >= 9000000 else "0.02")
    out["9"] = total(out, ("1", "2", "3", "6", "7", "8"))
    _settle(out, 10, "9", ("28a", "28b"))
    return out


def compute_ma3(*, lines=None, schedule_f=None, sales_factor_inapplicable=False, reviewed=False):
    """Form 3 lines 1 to 54; the apportionment lines 42 to 46 are returned with the Schedule F letters in `apportionment`."""
    require_state_package("MA")
    reviewed_only("Massachusetts", "Form 3", reviewed)
    out = read("Massachusetts", lines, PARTNERSHIP, ("13", "14", "17", "19", "21", "22", "24", "25", "37", "38", "40", "50"))
    out["16"] = total(out, ("13", "14", "15"))
    out["18"] = out["16"] - out["17"]
    out["20"], out["23"], out["26"] = out["18"] + out["19"], out["21"] + out["22"], out["24"] + out["25"]
    if total(out, ("28", "29", "30", "32")) > out["27"]:
        raise refuse('State MA Business', '28', "Massachusetts Form 3 lines 28, 29, 30 and 32 are parts of line 27 and cannot be more than it.", "Massachusetts Form 3 lines 28, 29, 30 and 32 are parts of line 27 and cannot be more than it.")
    f, out["6"] = _apportion(schedule_f, sales_factor_inapplicable)
    if f:
        out["apportionment"] = f
        out["46"] = f["5"]
    return out
