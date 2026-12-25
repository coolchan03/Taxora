"""Arkansas 2025 Forms AR1100CT (corporation, with AR1100BIC, AR1100REC and AR1100NOL), AR1100S (S corporation), AR1050 (partnership) and AR1100PET (pass-through entity tax), entered by line.

Sources (pinned, data/ar-2025-sources-sha256.json): the forms and the four instruction booklets. Printed there: the Corporation Income Tax Table to $11,000 and $240 plus 4.3% above; one sales factor, as a percentage
with six decimals; 71.42% of sales thrown back counted as Arkansas sales for 2025; losses claimed oldest year first, up to the income; pass-through entity tax 3.9%, and 1.95% on net capital gains; 4.3% on
certain capital gains above $25,000 and on built-in gains of S corporations.
Typed, not computed: Form AR-718 (the percentage is entered), excess net passive income tax, penalties and interest, contributions limits, adjustments of Form AR1100ADJ.
Not built: direct accounting, consolidated returns, the member list of AR1100PET, balance sheets.
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, share, times, total
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

_ST = "Arkansas"
S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
CT = _b("1=gross sales less returns; 2=cost of goods sold; 4=taxable dividends; 5=taxable interest, when AR1100REC is not entered; 6=gross rents; 7=gross royalties; 8=capital gain net income; 9=net gain, Form 4797; "
        "10=other income; 12=compensation of officers; 13=other salaries and wages; 14=repairs; 15=bad debts; 16=rent; 17=taxes, when AR1100REC is not entered; 18=interest; 19=contributions; "
        "20=depreciation, when AR1100REC is not entered; 21=depletion; 22=advertising; 23=pension and profit-sharing plans; 24=employee benefit programs; 25=other deductions")
CT_B = _b("5=estimated tax paid; 6=extension payment; 7=withholding, AR1100-WH; 8=amended return: net tax paid before (refund as a minus); 10=applied to next year; 11=check-off contributions; "
          "14=interest on tax due; 15=late filing or payment penalty; 16=estimated tax penalty")
APPORTION = _b("A1=income on the federal return; A2=add adjustments, AR1100ADJ; A3=deduct adjustments, AR1100ADJ; C2=direct income allocated to Arkansas")
SALES = (("a", "Line a: to Arkansas, shipped from Arkansas"), ("b", "Line b: to Arkansas, shipped from elsewhere"), ("c", "Line c: shipped from Arkansas to nontaxable places (total only; 71.42% is Arkansas)"),
         ("d", "Line d: capital and ordinary gains"), ("e", "Line e: dividends"), ("f", "Line f: interest"), ("g", "Line g: rents"), ("h", "Line h: royalties"), ("i", "Line i: services"),
         ("j", "Line j: other business receipts (total: all other sales too)"))
REC = _b("A1=federal interest income; A2=non-Arkansas municipal interest; A3=U.S. obligation interest; B1=federal taxes and licenses; B2=foreign taxes not on federal forms; B3=Arkansas income tax; "
         "C1=federal depreciation; C2=depreciation in cost of goods sold or elsewhere; C4=section 179, Form 4562 line 12; C5=bonus, Form 4562 line 14; C6=bonus, Form 4562 line 25; C7=Arkansas section 179; "
         "C8=Arkansas depreciation adjustment; C10=Arkansas depreciation in cost of goods sold or elsewhere")
ADDBACK = _b("2a=dividends; 2b=Arkansas interest; 2c=U.S. obligation interest; 2d=nonbusiness income; 2e=subpart F income; 2f=partnership income allocated elsewhere; 2g=allocated income; 2h=other")
S1 = _b("7=gross sales less returns; 8=cost of goods sold; 10=net gain, Form 4797; 11=other income; 13=compensation of officers; 14=salaries and wages; 15=repairs; 16=bad debts; 17=rent; 18=taxes; 19=interest; "
        "20=depreciation; 21=depletion; 22=advertising; 23=pension and profit-sharing plans; 24=employee benefit programs; 25=other deductions")
S_TAX = _b("28=excess net passive income tax; 31=estimated tax paid; 32=withholding, AR1100-WH; 33=amended return: net tax paid before (refund as a minus); 36=applied to next year")
GAINS = (("a_income", "Certain capital gains: taxable income"), ("a_gain", "Certain capital gains: net capital gain, before apportionment"), ("b_income", "Built-in gains: taxable income"),
         ("b_gain", "Built-in gains: recognized gain, before apportionment"), ("b_deduction", "Built-in gains: section 1374(b)(2) deduction"))
P1 = _b("4=gross receipts; 5=cost of goods sold, when Schedule B is not entered; 7=income from other partnerships or fiduciaries; 8=farm income; 9=net gain, Form 4797; 10=other income; 12=salaries; 13=guaranteed payments; "
        "14=rent; 15=interest; 16=taxes; 17=bad debts; 18=repairs; 19=depreciation; 20=depletion; 21=retirement plans; 22=other deductions")
GOODS = _b("1=beginning inventory; 2=purchases; 3=cost of labor; 4=other costs; 6=ending inventory")
K = _b("1=ordinary business income; 2=net rental real estate income; 3=other net rental income; 4=interest; 5=dividends; 6=royalties; 7=net short-term gain; 8=net long-term gain; 9=section 1231 gain; 10=other income; "
       "11=section 179; 12a=cash contributions; 12b=noncash contributions; 12c=other deductions; 13=guaranteed payments; 14=credits; 15=items affecting basis; 16a=tax-exempt interest; 16b=other tax-exempt income; "
       "16c=nondeductible expenses; 17a=cash distributions; 17b=property distributions; 18a=investment income; 18b=investment expenses; 18c=other items")
_NEG_K = ("1", "2", "3", "7", "8", "9", "10", "14", "15", "18a", "18c")
PET = _b("6=excess net passive income tax; 10=estimated payments; 11=extension payment; 12=withholding; 13=amended return: net tax paid before (refund as a minus); 15=applied to next year; 18=interest on tax due; "
         "19=late filing or payment penalty; 20=estimated tax penalty")
PET_GAINS = _b("A1=capital gains, apportionable; A4=net capital gains allocated to Arkansas; A5=capital loss carryforward")
_COLS = (("total", "Total"), ("arkansas", "Arkansas"))
_text = lambda k, label: Box(k, label, "text", True)
ENTRY_TABLES = {"lines_ct": record(*CT), "schedule_b": record(*CT_B), "schedule_a": record(*APPORTION), "sales": grid(SALES, ("arkansas", "(A) Arkansas"), ("total", "(B) Total")), "reconciliation": record(*REC),
                "credits": rows(_text("code", "BIC code"), ("amount", "Amount"), limit=5), "losses": rows(_text("year", "Tax year"), ("loss", "Loss after adjustments"), ("claimed", "Claimed in earlier years"), limit=10),
                "loss_addback": record(*ADDBACK), "lines_s": grid(S1, *_COLS), "lines_s_tax": record(*S_TAX), "gains_tax": record(*GAINS), "lines_1050": grid(P1, *_COLS), "goods": record(*GOODS),
                "schedule_k": grid(K, *_COLS), "lines_pet": record(*PET), "capital_gains": record(*PET_GAINS)}
ENTRY_CAPTIONS = {"lines_ct": "AR1100CT page 1 (Arkansas only)", "schedule_b": "Schedule B: payments", "schedule_a": "Schedule A: income to apportion", "sales": "Schedule A: sales factor", "special_percentage": "Form AR-718 percentage",
                  "reconciliation": "AR1100REC reconciliation", "credits": "AR1100BIC credits", "losses": "AR1100NOL: earlier losses, oldest year first", "loss_addback": "AR1100NOL: nontaxable income of this year",
                  "lines_s": "AR1100S page 1", "lines_s_tax": "AR1100S tax and payments", "gains_tax": "Schedule D: S corporation gains", "lines_1050": "AR1050 page 1", "goods": "AR1050 Schedule B: cost of goods sold",
                  "schedule_k": "Schedule K", "lines_pet": "AR1100PET tax and payments", "capital_gains": "Schedule D part A: capital gains (multistate)"}
_THROWBACK = Decimal("0.7142")


def corporation_tax(income):
    """The Corporation Income Tax Table (page 25 of the instructions): the tax for the $100 row an income falls in."""
    require_state_package("AR")
    if income >= 11000:
        return 240 + times(income - 11000, "0.043")
    n = max(int(income) // 100, 0)
    if n >= 60:
        return Decimal(240 if n == 109 else 92 + 3 * (n - 60))
    return Decimal(31 + 2 * (n - 30) if n >= 30 else n + 1 if n >= 2 else n)


def _table(label, entered, boxes, columns, negative=()):
    entered = entered or {}
    names = [c for c, _ in columns]
    if set(entered) - {k for k, *_ in boxes} or any(set(v) - set(names) for v in entered.values()):
        raise refuse('State AR Business', 'n/a', f"Arkansas {label}: unknown line or column.", f"Arkansas {label}: unknown line or column.")
    take = lambda k, v: signed(v) if k in negative else amount(_ST, f"{label} line {k}", v)
    return {f"{k}_{c}": take(k, str(entered.get(k, {}).get(c) or "0")) for k, *_ in boxes for c in names}


def _apportion(entered, sales, special):
    """Schedule A up to part C line 2, or None for a business wholly in Arkansas."""
    x = read(_ST, entered, APPORTION, ("A1", "C2"))
    percent = Decimal(str(special or "0"))
    if not 0 <= percent <= 100:
        raise refuse('State AR Business', 'n/a', "Arkansas Form AR-718 percentage must be from 0 to 100.", "Arkansas Form AR-718 percentage must be from 0 to 100.")
    if not sales and not percent:
        if any(x.values()):
            raise refuse('State AR Business', 'n/a', "Arkansas Schedule A needs the sales factor or the Form AR-718 percentage.", "Arkansas Schedule A needs the sales factor or the Form AR-718 percentage.")
        return None
    s = _table("Schedule A", sales, SALES, (("arkansas", ""), ("total", "")))
    if s["c_arkansas"]:
        raise refuse('State AR Business', 'n/a', "Arkansas Schedule A line c: enter the total only; 71.42% of it is counted as Arkansas sales.", "Arkansas Schedule A line c: enter the total only; 71.42% of it is counted as Arkansas sales.")
    s["c_arkansas"] = times(s["c_total"], _THROWBACK)
    for c in ("arkansas", "total"):
        s[f"k_{c}"] = total(s, [f"{k}_{c}" for k, _ in SALES])
    if s["k_total"] or not percent:
        s["k"] = share(_ST, "sales factor", s["k_arkansas"], s["k_total"], 8) * 100
    if percent:
        s["4"] = percent.quantize(Decimal("0.000001"))
    s["5"] = s.get("4", s.get("k"))
    s.update(x)
    s["A4"] = x["A1"] + x["A2"] - x["A3"]
    s["C1"] = times(s["A4"], s["5"] / 100)
    return s


def _page(out, name, apportionment, letter, other):
    """Schedule A and the schedule printed under it share one page: its lines are named with the letter in front."""
    if apportionment or other:
        out[name] = {**(apportionment or {}), **{letter + k: v for k, v in other.items()}}


def _losses(entered, income):
    """AR1100NOL rows: claimed oldest first, up to the income. Ten rows when the oldest year expires, otherwise the first row stays empty."""
    if not entered:
        return {}
    if len(entered) > 10:
        raise refuse('State AR Business', 'n/a', "Arkansas AR1100NOL has ten rows.", "Arkansas AR1100NOL has ten rows.")
    out, left, start = {"available": ZERO, "current_claimed": ZERO, "next": ZERO}, max(income, ZERO), 1 if len(entered) == 10 else 2
    for i, row in enumerate(entered, start):
        loss, claimed = (amount(_ST, "AR1100NOL", str(row.get(k) or "0")) for k in ("loss", "claimed"))
        if claimed > loss:
            raise refuse('State AR Business', 'n/a', "Arkansas AR1100NOL: the loss claimed in earlier years cannot be more than the loss.", "Arkansas AR1100NOL: the loss claimed in earlier years cannot be more than the loss.")
        use = min(loss - claimed, left)
        left -= use
        out.update({f"{i}_loss": -loss, f"{i}_claimed": claimed, f"{i}_available": loss - claimed, f"{i}_used": use})
        if i > 1:
            out[f"{i}_next"] = loss - claimed - use
        for k, v in (("available", loss - claimed), ("current_claimed", use), ("next", out.get(f"{i}_next", ZERO))):
            out[k] += v
    return out


def _this_year(out, n, income, addback, percent):
    """The current-year row and the worksheet of AR1100NOL, for a loss year."""
    a = read(_ST, addback, ADDBACK)
    if income >= 0:
        if any(a.values()):
            raise refuse('State AR Business', 'n/a', "Arkansas AR1100NOL: nontaxable income is added back only in a loss year.", "Arkansas AR1100NOL: nontaxable income is added back only in a loss year.")
    else:
        n = {**{"available": ZERO, "current_claimed": ZERO, "next": ZERO}, **n, **a, "1": income, "2i": total(a, list(a)), "3": percent}
        n["4"] = times(n["2i"], percent / 100)
        n["5"] = n["current_loss"] = min(n["1"] + n["4"], ZERO)
        n["current_next"] = -n["5"]
        n["next"] += -n["5"]
    if n:
        out["ar1100nol"] = n


def _credits(out, entered, limit):
    if len(entered or ()) > 5:
        raise refuse('State AR Business', 'n/a', "Arkansas AR1100BIC has five lines.", "Arkansas AR1100BIC has five lines.")
    b = {"6": ZERO}
    for i, row in enumerate(entered or (), 1):
        b[f"{i}_code"], b[str(i)] = str(row.get("code") or "").strip(), amount(_ST, "AR1100BIC", str(row.get("amount") or "0"))
        if b[str(i)] and not b[f"{i}_code"]:
            raise refuse('State AR Business', 'n/a', "Arkansas AR1100BIC: every credit needs its code.", "Arkansas AR1100BIC: every credit needs its code.")
        b["6"] += b[str(i)]
    if b["6"] > limit:
        raise refuse('State AR Business', 'n/a', "Arkansas business incentive credits cannot be more than the tax; carry the rest forward.", "Arkansas business incentive credits cannot be more than the tax; carry the rest forward.")
    if entered:
        out["ar1100bic"] = b
    return b["6"]


def _reconcile(entered):
    r = read(_ST, entered, REC, ("C8",))
    if not any(r.values()):
        return {}
    r["A4"], r["B4"] = r["A1"] + r["A2"] - r["A3"], r["B1"] + r["B2"] - r["B3"]
    r["C3"] = r["C1"] + r["C2"]
    r["C9"] = r["C3"] - r["C4"] - r["C5"] - r["C6"] + r["C7"] + r["C8"]
    r["C11"] = r["C9"] - r["C10"]
    if min(r["A4"], r["B4"], r["C11"]) < 0:
        raise refuse('State AR Business', 'n/a', "Arkansas AR1100REC: a part cannot come to less than zero.", "Arkansas AR1100REC: a part cannot come to less than zero.")
    return r


def _gains(entered, factor):
    """Schedule D of AR1100S (parts A and B): S corporation capital gains and built-in gains tax."""
    g = read(_ST, entered, GAINS)
    if not any(g.values()):
        return {}
    d = {"A1": g["a_income"], "A3": times(g["a_gain"], factor / 100), "B1": g["b_income"], "B2": times(g["b_gain"], factor / 100), "B4": g["b_deduction"]}
    d["A2"], d["A5"] = corporation_tax(d["A1"]), over(d["A3"], Decimal(25000))
    d["A6"] = times(d["A5"], "0.043")
    d["A7"] = min(d["A2"], d["A6"])
    d["B3"] = min(d["B1"], d["B2"])
    d["B5"] = over(d["B3"], d["B4"])
    d["B6"] = times(d["B5"], "0.043")
    return d


def compute_ar1100ct(*, lines_ct=None, reconciliation=None, schedule_a=None, sales=None, special_percentage="0", losses=(), loss_addback=None, credits=(), schedule_b=None, reviewed=False):
    require_state_package("AR")
    reviewed_only(_ST, "AR1100CT", reviewed)
    out, b, a = {}, read(_ST, schedule_b, CT_B, ("8",)), _apportion(schedule_a, sales, special_percentage)
    lines, r = read(_ST, lines_ct, CT, ("9", "10")), _reconcile(reconciliation)
    if a:
        if any(lines.values()) or r:
            raise refuse('State AR Business', '1', "Arkansas: an apportioning corporation does not complete page 1 lines 1 to 28 or AR1100REC; use Schedule A.", "Arkansas: an apportioning corporation does not complete page 1 lines 1 to 28 or AR1100REC; use Schedule A.")
        income = a["C1"] + a["C2"]
    else:
        for line, key in (("5", "A4"), ("17", "B4"), ("20", "C11")):
            if r and lines[line]:
                raise refuse('State AR Business', 'see message', f"Arkansas line {line}: enter AR1100REC or the amount, not both.", f"Arkansas line {line}: enter AR1100REC or the amount, not both.")
            lines[line] += r.get(key, ZERO)
        if r:
            out["ar1100rec"] = r
        out.update(lines)
        out["3"] = out["1"] - out["2"]
        out["11"], out["26"] = total(out, S(3, 10)), total(out, S(12, 25))
        income = out["27"] = out["11"] - out["26"]
    n = _losses(losses, income)
    used = n.get("current_claimed", ZERO)
    _this_year(out, n, income, loss_addback, a["5"] if a else Decimal(100))
    b["1"] = out["29"] = income - used
    if a:
        a["C3"], a["C4"] = used, b["1"]
    else:
        out["28"] = used
    b["2"] = corporation_tax(b["1"])
    b["3"] = _credits(out, credits, b["2"])
    b["4"] = b["2"] - b["3"]
    paid = total(b, S(5, 8))
    b["9"], b["13"] = over(paid, b["4"]), over(b["4"], paid)
    if b["10"] + b["11"] > b["9"]:
        raise refuse('State AR Business', '10', "Arkansas Schedule B lines 10 and 11 cannot be more than the overpayment.", "Arkansas Schedule B lines 10 and 11 cannot be more than the overpayment.")
    b["12"] = b["9"] - b["10"] - b["11"]
    b["17"] = total(b, S(13, 16))
    out["30"], out["31"] = b["12"], b["13"]
    _page(out, "page_2", a, "B", b)
    return out


def compute_ar1100s(*, lines_s=None, schedule_a=None, sales=None, special_percentage="0", gains_tax=None, lines_s_tax=None, reviewed=False):
    require_state_package("AR")
    reviewed_only(_ST, "AR1100S", reviewed)
    out = _table("AR1100S", lines_s, S1, _COLS, ("10", "11"))
    if (schedule_a or {}).get("A1"):
        raise refuse('State AR Business', '27', "Arkansas AR1100S Schedule A line A1 comes from page 1 line 27.", "Arkansas AR1100S Schedule A line A1 comes from page 1 line 27.")
    for c in ("total", "arkansas"):
        out[f"9_{c}"] = out[f"7_{c}"] - out[f"8_{c}"]
        out[f"12_{c}"], out[f"26_{c}"] = (total(out, [f"{k}_{c}" for k in S(*ends)]) for ends in ((9, 11), (13, 25)))
        out[f"27_{c}"] = out[f"12_{c}"] - out[f"26_{c}"]
    a = _apportion({**(schedule_a or {}), "A1": str(out["27_total"])}, sales, special_percentage) if sales or special_percentage not in ("0", "", None) or schedule_a else None
    if a:
        if any(v for k, v in out.items() if k.endswith("_arkansas")):
            raise refuse('State AR Business', '27', "Arkansas AR1100S: an apportioning S corporation leaves the Arkansas column blank; line 27 comes from Schedule A.", "Arkansas AR1100S: an apportioning S corporation leaves the Arkansas column blank; line 27 comes from Schedule A.")
        out = {k: v for k, v in out.items() if not k.endswith("_arkansas")}
        a["C3"] = out["27_arkansas"] = a["C1"] + a["C2"]
    d = _gains(gains_tax, a["5"] if a else Decimal(100))
    out.update(read(_ST, lines_s_tax, S_TAX, ("33",)))
    out["29"] = d.get("A7", ZERO) + d.get("B6", ZERO)
    _page(out, "page_2", a, "D", d)
    out["30"], paid = out["28"] + out["29"], out["31"] + out["32"] + out["33"]
    out["34"], out["35"] = over(out["30"], paid), over(paid, out["30"])
    if out["36"] > out["35"]:
        raise refuse('State AR Business', '36', "Arkansas line 36 cannot be more than the overpayment.", "Arkansas line 36 cannot be more than the overpayment.")
    out["37"] = out["35"] - out["36"]
    return out


def compute_ar1050(*, lines_1050=None, goods=None, schedule_a=None, sales=None, special_percentage="0", schedule_k=None, reviewed=False):
    require_state_package("AR")
    reviewed_only(_ST, "AR1050", reviewed)
    out, g = _table("AR1050", lines_1050, P1, _COLS, ("7", "8", "9", "10")), read(_ST, goods, GOODS)
    if any(g.values()):
        g["5"] = total(g, S(1, 4))
        if g["6"] > g["5"]:
            raise refuse('State AR Business', '5', "Arkansas AR1050 Schedule B: the ending inventory cannot be more than line 5.", "Arkansas AR1050 Schedule B: the ending inventory cannot be more than line 5.")
        g["7"] = g["5"] - g["6"]
        if out["5_total"]:
            raise refuse('State AR Business', '5', "Arkansas AR1050 line 5: enter Schedule B or the amount, not both.", "Arkansas AR1050 line 5: enter Schedule B or the amount, not both.")
        out["5_total"], out["schedule_b"] = g["7"], g
    if (schedule_a or {}).get("A1"):
        raise refuse('State AR Business', '1', "Arkansas AR1050 Schedule A line 1 comes from page 1 line 24.", "Arkansas AR1050 Schedule A line 1 comes from page 1 line 24.")
    for c in ("total", "arkansas"):
        out[f"6_{c}"] = out[f"4_{c}"] - out[f"5_{c}"]
        out[f"11_{c}"], out[f"23_{c}"] = (total(out, [f"{k}_{c}" for k in S(*ends)]) for ends in ((6, 10), (12, 22)))
        out[f"24_{c}"] = out[f"11_{c}"] - out[f"23_{c}"]
    if sales or special_percentage not in ("0", "", None) or schedule_a:
        if any(v for k, v in out.items() if k.endswith("_arkansas")):
            raise refuse('State AR Business', '24', "Arkansas AR1050: an apportioning partnership leaves the Arkansas column blank; line 24 comes from Schedule A.", "Arkansas AR1050: an apportioning partnership leaves the Arkansas column blank; line 24 comes from Schedule A.")
        a = _apportion({**(schedule_a or {}), "A1": str(out["24_total"])}, sales, special_percentage)
        out = {k: v for k, v in out.items() if not k.endswith("_arkansas")}
        a["C3"] = out["24_arkansas"] = a["C1"] + a["C2"]
        out["schedule_a"] = a
    k = _table("Schedule K", schedule_k, K, _COLS, _NEG_K)
    for c in ("total", "arkansas"):
        k[f"19_{c}"] = total(k, [f"{n}_{c}" for n in S(1, 10)]) - total(k, [f"{n}_{c}" for n in ("11", "12a", "12b", "12c")])
    if any(k.values()):
        out["schedule_k"] = k
    return out


def compute_ar1100pet(*, schedule_k=None, schedule_a=None, sales=None, special_percentage="0", capital_gains=None, gains_tax=None, losses=(), loss_addback=None, credits=(), lines_pet=None, reviewed=False):
    require_state_package("AR")
    reviewed_only(_ST, "AR1100PET", reviewed)
    out, k, a = read(_ST, lines_pet, PET, ("13",)), _table("Schedule K", schedule_k, K, _COLS, _NEG_K), _apportion(schedule_a, sales, special_percentage)
    for c in ("total", "arkansas"):
        gain = k[f"9_{c}"]
        k[f"19_{c}"] = total(k, [f"{n}_{c}" for n in (*S(1, 6), "10")]) + min(gain, ZERO) - total(k, [f"{n}_{c}" for n in ("11", "12a", "12b", "12c")])
        k[f"22_{c}"] = k[f"7_{c}"] + k[f"8_{c}"] + max(gain, ZERO)
    c = read(_ST, capital_gains, PET_GAINS, ("A1", "A4"))
    if not a and any(c.values()):
        raise refuse('State AR Business', '7', "Arkansas Schedule D part A belongs to a multistate entity; use Schedule K lines 7 to 9.", "Arkansas Schedule D part A belongs to a multistate entity; use Schedule K lines 7 to 9.")
    income = a["C1"] + a["C2"] if a else k["19_arkansas"]
    n = _losses(losses, income)
    used = n.get("current_claimed", ZERO)
    _this_year(out, n, income, loss_addback, a["5"] if a else Decimal(100))
    d = _gains(gains_tax, a["5"] if a else Decimal(100))
    d = {{"A": "B", "B": "C"}[x[0]] + x[1:]: v for x, v in d.items()}
    if a:
        a["C3"], a["C4"] = used, income - used
        out["1"] = a["C4"]
        c["A2"] = a["5"]
        c["A3"] = times(c["A1"], a["5"] / 100)
        c["A6"] = out["3"] = c["A3"] + c["A4"] - c["A5"]
        d.update(c)
        del k["22_total"], k["22_arkansas"]
    else:
        k["20_arkansas"], k["21_arkansas"], k["21_total"] = used, income - used, k["19_total"] - used
        k["20_total"] = used
        out["1"], out["3"] = k["21_arkansas"], k["22_arkansas"]
    _page(out, "page_3", a, "D", d)
    out["schedule_k"] = k
    out["2"], out["4"] = times(max(out["1"], ZERO), "0.039"), times(max(out["3"], ZERO), "0.0195")
    out["5"], out["7"] = out["2"] + out["4"], d.get("B7", ZERO) + d.get("C6", ZERO)
    out["8"] = _credits(out, credits, out["5"] + out["6"] + out["7"])
    out["9"] = total(out, ("5", "6", "7")) - out["8"]
    paid = total(out, S(10, 13))
    out["14"], out["17"] = over(paid, out["9"]), over(out["9"], paid)
    if out["15"] > out["14"]:
        raise refuse('State AR Business', '15', "Arkansas line 15 cannot be more than the overpayment.", "Arkansas line 15 cannot be more than the overpayment.")
    out["16"] = out["14"] - out["15"]
    out["21"] = total(out, S(17, 20))
    return out
