"""Minnesota 2025 Forms M4 (corporation franchise tax, with M4I, M4A, M4T and Schedule DIV), M8 (S corporation) and M3 (partnership), entered by line.

Sources (pinned, data/mn-2025-sources-sha256.json): the forms, Schedule DIV and the instruction booklets. Printed on the forms: 9.8% regular tax; single sales factor, six decimals (five on M8A and M3A);
the minimum fee table on Minnesota property, payroll and sales; the net operating loss deduction limited to 70% of taxable net income; dividends received 50% and 40%.
A combined return with up to three corporations uses columns b1 to b3 of M4A and M4T; the combined income goes on M4I. Typed, not computed: Schedules AMTI/AMTT, RD, NOL, M4NC, EST/M15C and KPC,
credit certificates, pass-through entity tax (Schedule PTE), composite tax and withholding (Schedules KS and KPI), penalty and interest. The pinned M3 instructions are marked as a draft (10/2/25).
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, share, times, total
from taxora.entry_state_tables import grid, record
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
FEE = ((50140000, 12540), (25070000, 5020), (12540000, 2510), (2510000, 750), (1250000, 260))
COLUMNS = ("b1", "b2", "b3")
_COLS = (("b1", "Corporation or designated filer"), ("b2", "Second corporation"), ("b3", "Third corporation"))
INCOME = _b("1a=federal taxable income, Form 1120 line 28; 1b=interest limitation, combined reports; 2a=taxes based on net income; 2b=capital losses; 2c=exempt interest; 2d=exempt-interest dividends; 2e=mining losses; "
            "2f=percentage depletion; 2g=bonus depreciation; 2h=federal changes, M4NC line 31; 4a=refunds of income taxes; 4b=Minnesota capital losses; 4c=federal credit expenses; 4d=section 78 gross-up; "
            "4e=expenses of federally exempt income; 4f=bank preferred dividends to the U.S.; 4g=mining income; 4h=cost depletion; 4i=prior bonus depreciation; 4k=delayed business interest; "
            "4l=section 965 income; 4m=section 280E expenses; 4n=Employee Retention Credit; 4o=federal changes, M4NC line 31; 5=intercompany eliminations; 8=nonapportionable income")
FACTOR = _b("1=average inventory; 2=tangible property and land; 3=capitalized rents; 5=payroll; 6=Minnesota sales; 7=sales of non-filing entities; 10=adjustments")
TAX = _b("4a=Minnesota nonapportionable income; 4b=nonunitary partnership income; 6=net operating loss deduction; 11=alternative minimum tax; 13=AMT credit; 14=nonrefundable research credit; 18=film production credit; "
         "19=agricultural assets credit; 20=transit pass credit; 21=State Housing Tax Credit; 22=short line railroad credit; 23=manufactured home park credit; 24=carryover credits; 25=LIFO recapture deferral")
DIVIDENDS = _b("1=total dividends, Form 1120 line 4; 5=from less-than-20%-owned companies; 6=foreign sales corporations; 7=combined intercompany dividends; 8=section 78 gross-up; 9=from REITs; 10=on debt-financed stock; "
               "11=other dividends not deductible")
PAYMENTS = _b("2=wildlife donation; 4=Enterprise Zone Credit; 5=historic structure credit; 6=sustainable aviation fuel credit; 7=refundable research credit; 8=backup withholding; 9=credited from 2024; "
              "10=estimated tax; 11=extension payment; 14=penalty; 15=interest; 16=underpayment charge; 19=credited to 2026")
M8 = _b("1=S corporation taxes; 3=pass-through entity tax; 4=composite income tax; 5=nonresident withholding; 7=transit pass credit; 8=film production credit; 9=agricultural assets credit; 10=State Housing Tax Credit; "
        "11=short line railroad credit; 12=manufactured home park credit; 15=wildlife donation; 17=Enterprise Zone Credit; 18=estimated and extension payments; 21=penalty; 22=interest; 23=underpayment charge; "
        "26=credited to 2026")
M3 = _b("2=pass-through entity tax; 3=composite income tax; 4=nonresident withholding; 6=transit pass credit; 7=film production credit; 8=agricultural assets credit; 9=State Housing Tax Credit; 10=short line railroad credit; "
        "11=manufactured home park credit; 14=Enterprise Zone Credit; 15=estimated and extension payments; 18=penalty; 19=interest; 20=underpayment charge; 23=credited to 2026")
PASS_FACTOR = _b("1a=average inventory; 1b=buildings, machinery and other property; 1c=land; 2=capitalized rents; 4=payroll; 5=Minnesota sales; 5_total=sales everywhere; 7=adjustments")
ENTRY_TABLES = {"income": record(*INCOME), "factors": grid(FACTOR, *_COLS), "tax": grid(TAX, *_COLS), "dividends": record(*DIVIDENDS), "payments": record(*PAYMENTS), "lines_m8": record(*M8), "lines_m3": record(*M3),
                "apportionment": record(*PASS_FACTOR)}
ENTRY_CAPTIONS = {"income": "Form M4I: income", "factors": "Form M4A: Minnesota property, payroll and sales", "sales_everywhere": "Form M4A line 8, column A: total sales", "tax": "Form M4T: tax by corporation",
                  "dividends": "Schedule DIV: dividends received", "payments": "Form M4: payments and credits", "lines_m8": "Form M8 lines", "lines_m3": "Form M3 lines", "apportionment": "Apportionment and minimum fee",
                  "farm_partnership": "More than 80% of income is from farming (no minimum fee)"}


def minimum_fee(value):
    """The minimum fee table printed on M4A, M8A and M3A."""
    require_state_package("MN")
    return next((Decimal(fee) for start, fee in FEE if value >= start), ZERO)


def _columns(label, entered, boxes, free):
    entered = entered or {}
    if set(entered) - {k for k, _ in boxes} or any(set(v) - set(COLUMNS) for v in entered.values()):
        raise refuse('State MN Business', 'n/a', f"Minnesota {label}: unknown line or column.", f"Minnesota {label}: unknown line or column.")
    get = lambda k, c: str(entered.get(k, {}).get(c) or "0")
    return {f"{k}_{c}": signed(get(k, c)) if k in free else amount("Minnesota", f"{label} line {k}", get(k, c)) for k, _ in boxes for c in COLUMNS}


def _balance(out, owed, paid, extras, first):
    """Tax due, amount due and overpayment: `first` is the line of the tax due; the amount credited must fit."""
    due, amount_due, overpaid, credited, refund = first
    out[due] = over(out[owed], out[paid])
    net = out[owed] + total(out, extras) - out[paid]
    out[amount_due], out[overpaid] = max(net, ZERO), max(-net, ZERO)
    if out[credited] > out[overpaid]:
        raise refuse('State MN Business', 'see message', f"Minnesota line {credited} cannot be more than the overpayment.", f"Minnesota line {credited} cannot be more than the overpayment.")
    out[refund] = out[overpaid] - out[credited]


def compute_m4(*, income=None, factors=None, sales_everywhere="0", tax=None, dividends=None, payments=None, reviewed=False):
    require_state_package("MN")
    reviewed_only("Minnesota", "Form M4", reviewed)
    i = read("Minnesota", income, INCOME, ("1a", "8"))
    i["2"], i["4"] = total(i, ["2" + c for c in "abcdefgh"]), total(i, ["4" + c for c in "abcdefghiklmno"])
    i["3"] = i["1a"] + i["1b"] + i["2"]
    i["6"] = i["4"] + i["5"]
    i["7"] = i["3"] - i["6"]
    i["9"] = i["7"] - i["8"]
    a, t = _columns("Form M4A", factors, FACTOR, ("10",)), _columns("Form M4T", tax, TAX, ("4a", "4b"))
    used = [c for c in COLUMNS if c == "b1" or any(v for d in (a, t) for k, v in d.items() if k.endswith("_" + c))]
    a = {k: v for k, v in a.items() if k[-2:] in used}
    t = {k: v for k, v in t.items() if k[-2:] in used}
    a["8_a"] = amount("Minnesota", "Form M4A line 8 column A", str(sales_everywhere or "0"))
    x = read("Minnesota", dividends, DIVIDENDS)
    x["4"], x["12"] = x["1"], total(x, S(5, 11))
    if x["12"] > x["4"]:
        raise refuse('State MN Business', '5', "Minnesota Schedule DIV: lines 5 to 11 cannot be more than the total dividends.", "Minnesota Schedule DIV: lines 5 to 11 cannot be more than the total dividends.")
    x["13"], x["16"] = x["4"] - x["12"], x["5"]
    x["15"], x["18"] = times(x["13"], "0.50"), times(x["16"], "0.40")
    x["19"] = x["15"] + x["18"]
    out = read("Minnesota", payments, PAYMENTS)
    if sum((a[f"6_{c}"] + a[f"7_{c}"] for c in used), ZERO) > a["8_a"]:
        raise refuse('State MN Business', '8', "Minnesota Form M4A line 8: the Minnesota sales of all corporations cannot be more than the total sales.", "Minnesota Form M4A line 8: the Minnesota sales of all corporations cannot be more than the total sales.")
    for c in used:
        k = lambda n: f"{n}_{c}"
        a[k("4")] = total(a, [k(n) for n in S(1, 3)])
        a[k("8")] = a[k("6")] + a[k("7")]
        if not a["8_a"] and i["9"]:
            raise refuse('State MN Business', '8', "Minnesota Form M4A line 8, column A: total sales are needed to apportion income.", "Minnesota Form M4A line 8, column A: total sales are needed to apportion income.")
        a[k("9")] = t[k("2")] = share("Minnesota", "apportionment factor", a[k("8")], a["8_a"], 6) if a["8_a"] else ZERO
        a[k("11")] = total(a, [k(n) for n in ("4", "5", "8", "10")])
        a[k("12")] = t[k("16")] = minimum_fee(a[k("11")])
        t[k("1")] = i["9"]
        t[k("3")] = times(i["9"], t[k("2")])
        t[k("5")] = total(t, [k(n) for n in ("3", "4a", "4b")])
        if t[k("6")] > times(max(t[k("5")], ZERO), "0.70"):
            raise refuse('State MN Business', '6', "Minnesota Form M4T line 6: the net operating loss deduction is limited to 70% of line 5.", "Minnesota Form M4T line 6: the net operating loss deduction is limited to 70% of line 5.")
        t[k("7")] = t[k("5")] - t[k("6")]
        t[k("8")] = times(x["19"], t[k("2")])
        t[k("9")] = t[k("7")] - t[k("8")]
        t[k("10")] = times(max(t[k("9")], ZERO), "0.098")
        t[k("12")] = t[k("10")] + t[k("11")]
        if t[k("14")] > t[k("10")] or t[k("13")] + t[k("14")] > t[k("12")]:
            raise refuse('State MN Business', '13', "Minnesota Form M4T: the research credit is limited to the regular tax, and lines 13 and 14 to line 12.", "Minnesota Form M4T: the research credit is limited to the regular tax, and lines 13 and 14 to line 12.")
        t[k("15")] = t[k("12")] - t[k("13")] - t[k("14")]
        t[k("17")] = t[k("15")] + t[k("16")]
        t[k("26")] = total(t, [k(n) for n in S(18, 25)])
        if t[k("26")] > t[k("17")]:
            raise refuse('State MN Business', '26', "Minnesota Form M4T line 26: credits cannot be more than the tax liability.", "Minnesota Form M4T line 26: credits cannot be more than the tax liability.")
        t[k("27")] = t[k("17")] - t[k("26")]
    t["28"] = out["1"] = total(t, ["27_" + c for c in used])
    out.update({"m4i": i, "m4a": a, "m4t": t})
    if x["1"]:
        out["schedule_div"] = x
    out["3"], out["12"] = out["1"] + out["2"], total(out, S(4, 11))
    _balance(out, "3", "12", ("14", "15", "16"), ("13", "17", "18", "19", "20"))
    return out


def _pass_through(out, entered, exempt=False):
    a = read("Minnesota", entered, PASS_FACTOR, ("7",))
    everywhere = a.pop("5_total")
    a["1"] = total(a, ("1a", "1b", "1c"))
    a["3"] = a["1"] + a["2"]
    if a["5"] or everywhere:
        a["5_b"], a["5_c"] = everywhere, share("Minnesota", "sales factor", a["5"], everywhere, 5)
    a["6"] = total(a, ("3", "4", "5"))
    a["8"] = a["6"] + a["7"]
    a["9"] = ZERO if exempt else minimum_fee(a["8"])
    out["apportionment"] = a
    return a["9"]


def compute_m8(*, apportionment=None, lines_m8=None, reviewed=False):
    require_state_package("MN")
    reviewed_only("Minnesota", "Form M8", reviewed)
    out = read("Minnesota", lines_m8, M8)
    out["2"] = _pass_through(out, apportionment)
    out["6"] = total(out, S(1, 5))
    out["13"] = min(total(out, S(7, 12)), out["1"] + out["2"])
    out["14"] = out["6"] - out["13"]
    out["16"], out["19"] = out["14"] + out["15"], out["17"] + out["18"]
    _balance(out, "16", "19", ("21", "22", "23"), ("20", "24", "25", "26", "27"))
    return out


def compute_m3(*, apportionment=None, farm_partnership=False, lines_m3=None, reviewed=False):
    require_state_package("MN")
    reviewed_only("Minnesota", "Form M3", reviewed)
    out = read("Minnesota", lines_m3, M3)
    out["1"] = _pass_through(out, apportionment, farm_partnership)
    out["5"] = total(out, S(1, 4))
    out["12"] = min(total(out, S(6, 11)), out["1"])
    out["13"] = out["5"] - out["12"]
    out["16"] = out["14"] + out["15"]
    _balance(out, "13", "16", ("18", "19", "20"), ("17", "21", "22", "23", "24"))
    return out
