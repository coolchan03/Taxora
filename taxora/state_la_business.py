"""Louisiana 2025 Forms CIT-620 (corporation income tax, Schedules B, C, D, F, H and H-1 and the credit schedules) and IT-565 (partnership, Schedules C to J), entered by line.

Sources (pinned, data/la-2025-sources-sha256.json): the forms and their instructions. Printed there: tax 5.5% (3% with the pass-through entity tax election); a standard deduction of up to $20,000 for a
corporation; losses used up to 72% (72% of line 1A when the carryforward is at least line 1A, otherwise 72% of the carryforward, instructions page 7); the S corporation exclusion by resident shares;
percentages with two decimals; one sales ratio, or the average of sales twice, wages and property for certain oil and gas businesses; on IT-565 Schedule E the average of the ratios that apply.
Typed, not computed: credits (code and amount), interest and penalties, Form R-6950, which ratios apply to a partnership (a ratio with no amounts is dropped).
Refused: an S corporation composite return (the form says it must be filed electronically), separate accounting, the 2026 S corporation information return (Schedules K and L).
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, rounded, share, times, total
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

_ST = "Louisiana"
S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
_ALLOC = lambda n, more: "; ".join(f"{n}{k}={v}" for k, v in zip("ABCDEFGHIJ", ("net rents and royalties from property", "royalties from patents and trademarks", "income from estates, trusts and partnerships",
                                                                             "income from construction and repair", *more)))
_CORP, _PART = ("other allocable income", "allocable expenses"), ("interest", "dividends", "gain or loss from capital assets", "gain or loss from property outside the regular business", "allocable expenses")
INCOME = _b("1A=gross receipts; 1B=returns and allowances; 2=cost of goods sold; 4=gross rents; 5=gross royalties; 6=income from estates, trusts, partnerships; 7=income from construction and repair; 8=other income; "
            "10=compensation of officers; 11=salaries and wages; 12=repairs; 13=bad debts; 14=rent; 15=taxes and licenses; 16=interest; 17=charitable contributions; 18=depreciation; 19=depletion; "
            "20=advertising; 21=pension and profit sharing plans; 22=other employee benefit plans; 23=energy efficient buildings; 24=other deductions, without the standard deduction; "
            + _ALLOC(27, _CORP) + "; " + _ALLOC(30, _CORP))
RECONCILIATION = _b("1=federal net income before special deductions; 2a=Louisiana income tax; 2b=related members expenses, R-6950; 2c=donations with a state credit; 2d=federal depreciation previously accelerated; "
                    "2e=other additions; 3a=bank dividends; 3b=all other dividends; 3c=interest; 3d=Road Home; 3e=Louisiana depletion over federal; 3g=exempt related members expenses, R-6950; "
                    "3h=disaster services compensation; 3i=section 280E expenses; 3j=COVID-19 relief benefits; 3k=bonus depreciation and amortization; 3l=other subtractions")
RATIOS = _b("1A=sales; 1B=charges for services; 1C=other gross apportionable income; 2=wages, salaries and other compensation")
RATIOS_E = (*RATIOS, ("3", "Line 3: loans made during the year"))
ASSETS = tuple((k, f"Line {k}: {v}") for k, v in enumerate(("cash", "notes and accounts receivable", "reserve for bad debts", "U.S. government obligations", "stock and obligations of subsidiaries (other current assets)",
          "other investments", "loans to stockholders (partners)", "other intangible assets", "accumulated depreciation (amortization)", "", "inventories", "buildings and depreciable assets", "accumulated depreciation",
          "depletable assets", "accumulated depletion", "land", "other real and tangible assets", "excessive reserves and undervalued assets", "", "assets not used in apportionable income"), 1) if v)
ASSETS = tuple((str(k), v) for k, v in ASSETS)
LINES_620 = _b("10C=credit carryforward from prior year; 10D=estimated payments; 10E=extension payment; 13=interest; 14=delinquent filing penalty; 15=delinquent payment penalty; "
               "16=added donation, Military Family Assistance Fund; 19=overpayment donated; 20=credited to 2026")
_OP = "1A=gross receipts; 1B=returns and allowances; 2=cost of goods sold; 4=ordinary income from other partnerships; 5=net farm profit; 6=net gain, Form 4797; 7=other income; 9=salaries and wages; " \
      "10=guaranteed payments; 11=repairs; 12=bad debts; 13=rent; 14=taxes and licenses; 15=interest; 16=depreciation; 17=depletion; 18=retirement plans; 19=employee benefit programs; 20=energy efficient buildings; "
INCOME_G, INCOME_J = _b(_OP + _ALLOC(24, _PART) + "; " + _ALLOC(27, _PART)), _b(_OP + _ALLOC(24, _CORP) + "; " + _ALLOC(27, _CORP))
RECON_D = _b("1=federal net income; 2a=interest and dividends from other states; 2b=federal depreciation previously accelerated; 2c=other additions; 3a=U.S. obligation interest and dividends; 3b=bonus depreciation; "
             "3c=other subtractions")
RECON_H = _b("1=federal net income; 2a=federal depreciation previously accelerated; 2b=other additions; 3a=bank dividends; 3b=all other dividends; 3c=interest; 3d=Road Home; 3e=bonus depreciation; "
             "3f=other subtractions")
PAGE1 = _b("B=federal ordinary business income; C=federal net income; D=gross revenues; E=total assets; M=distributable income of nonresident partners in the composite return")
_text = lambda k, label: Box(k, label, "text", True)
_CR = lambda n, *more: rows(_text("description", "Description"), _text("code", "Code"), *more, ("amount", "Amount of credit claimed"), limit=n)
_TR = lambda n: rows(_text("certificate", "State certification number"), ("amount", "Amount of credit claimed"), limit=n)
_TL = (("total", "1. Total"), ("la", "2. Louisiana"))
_PR = (("e1", "Everywhere, beginning of year"), ("e2", "Everywhere, end of year"), ("l1", "Louisiana, beginning of year"), ("l2", "Louisiana, end of year"))
ENTRY_TABLES = {"schedule_d": record(*INCOME), "schedule_f": record(*RECONCILIATION), "schedule_b": grid(RATIOS, *_TL), "property_assets": grid(ASSETS, *_PR), "lines_620": record(*LINES_620),
                "credits_p1": _CR(6), "credits_p2": _CR(5), "credits_p3": _CR(6), "credits_p4": _CR(5),
                "musical_production": _TR(3), "transferable_p3": _CR(3, _text("certificate", "State certification number")), "page1": record(*PAGE1), "schedule_g": record(*INCOME_G), "schedule_j": record(*INCOME_J),
                "schedule_d_565": record(*RECON_D), "schedule_h_565": record(*RECON_H), "schedule_e": grid(RATIOS_E, *_TL), "schedule_i": grid(RATIOS, *_TL),
                "other_deductions": rows(Box("description", "Description", "text", True), ("amount", "Amount"), limit=25)}
ENTRY_CAPTIONS = {
    "schedule_d": "Schedule D: Louisiana net income", "schedule_f": "Schedule F: federal and Louisiana net income", "schedule_b": "Schedule B: apportionment percentage",
    "property_assets": "Property ratio schedule", "lines_620": "Pages 2 and 3: payments and additions", "credits_p1": "Schedule NRC-P1: nonrefundable priority 1 credits",
    "credits_p2": "Schedule RC-P2: refundable priority 2 credits", "credits_p3": "Schedule NRC-P3: nonrefundable priority 3 credits", "credits_p4": "Schedule RC-P4: refundable priority 4 credits",
    "musical_production": "Schedule RC-P2 lines 6 to 8: Musical and Theatrical Production (62F)", "transferable_p3": "Schedule NRC-P3 lines 7 to 9: transferable credits",
    "oil_and_gas": "Certain oil and gas business (four ratios)", "pass_through_election": "Pass-through entity tax election", "resident_shares": "S corporation: shares owned by Louisiana residents",
    "total_shares": "S corporation: total shares", "loss_carryforward": "Line 1C: loss carryforward", "loss_tax_refund": "Line 1C: federal tax refund applicable to the loss",
    "page1": "Page 1", "schedule_g": "Schedule G: net income, non-corporate partners", "schedule_j": "Schedule J: net income, corporate partners", "schedule_d_565": "Schedule D: reconciliation, non-corporate partners",
    "schedule_h_565": "Schedule H: reconciliation, corporate partners", "schedule_e": "Schedule E: apportionment, non-corporate partners", "schedule_i": "Schedule I: apportionment, corporate partners",
    "other_deductions": "Schedule C: other deductions", "manufacturing_or_merchandising": "Manufacturing or merchandising (sales ratio counted twice)", "use_property_ratio": "Schedule E: the property ratio applies"}


def _grid(label, entered, boxes, columns):
    entered = entered or {}
    if set(entered) - {k for k, _ in boxes} or any(set(v) - {c for c, _ in columns} for v in entered.values()):
        raise refuse('State LA Business', 'n/a', f"Louisiana {label}: unknown line or column.", f"Louisiana {label}: unknown line or column.")
    return {f"{k}_{c}": amount(_ST, f"{label} line {k}", str(entered.get(k, {}).get(c) or "0")) for k, _ in boxes for c, _ in columns}


def _property(entered):
    a = _grid("property ratio", entered, ASSETS, _PR)
    for c, _ in _PR:
        g = lambda names: total(a, [f"{n}_{c}" for n in names])
        if c in ("e1", "e2"):
            a[f"10_{c}"] = g(("1", "2", "4", "5", "6", "7", "8")) - g(("3", "9"))
        elif any(a.pop(f"{n}_{c}") for n in S(1, 9)):
            raise refuse('State LA Business', 'n/a', "Louisiana property ratio: intangible assets have no Louisiana columns.", "Louisiana property ratio: intangible assets have no Louisiana columns.")
        a[f"19_{c}"] = g(("11", "12", "14", "16", "17", "18")) - g(("13", "15"))
        a[f"21_{c}"] = a[f"19_{c}"] - a[f"20_{c}"]
    for side in "el":
        a[f"22_{side}2"] = a[f"21_{side}1"]
        a[f"23_{side}2"] = a[f"21_{side}2"] + a[f"22_{side}2"]
    a["24"] = share(_ST, "property ratio", a["23_l2"], a["23_e2"], 4) * 100
    return a


def _ratio(r, line):
    """The percent for a line, or None when both amounts are zero (the ratio is dropped)."""
    if not r[f"{line}_total"] and not r[f"{line}_la"]:
        return None
    r[line] = share(_ST, f"ratio on line {line}", r[f"{line}_la"], r[f"{line}_total"], 4) * 100
    return r[line]


def _sales(r):
    for c, _ in _TL:
        r[f"1D_{c}"] = total(r, [f"1{k}_{c}" for k in "ABC"])
    return _ratio(r, "1D")


def _corporate_ratio(label, entered, assets, oil_and_gas):
    """CIT-620 Schedule B and IT-565 Schedule I: the sales ratio, or the four oil and gas ratios."""
    r = _grid(label, entered, RATIOS, _TL)
    sales, prop = _sales(r), None
    ratios = [sales]
    if oil_and_gas:
        prop = _property(assets) if assets else None
        wages = _ratio(r, "2")
        if prop:
            r["3"] = prop["24"]
        if sales is not None:
            r["4"] = sales
        ratios = [sales, wages, r.get("3"), r.get("4")]
    elif r["2_total"] or r["2_la"]:
        raise refuse('State LA Business', 'n/a', f"Louisiana {label}: wages are only for certain oil and gas businesses.", f"Louisiana {label}: wages are only for certain oil and gas businesses.")
    used = [x for x in ratios if x is not None]
    if not used:
        return None, None, None
    r["5"] = sum(used, ZERO)
    r["6"] = rounded(r["5"] / len(used), 2)
    return r, prop, r["6"]


def _net(label, d, last_income, deductions, net, group, percent, allocable):
    """From gross receipts to Louisiana net income on Schedules D, G and J. `group` and the line three after it hold the allocable income; the last letter is their net."""
    d["1C"] = d["1A"] - d["1B"]
    d["3"] = d["1C"] - d["2"]
    d[str(last_income + 1)] = total(d, S(3, last_income))
    d[str(net - 1)] = total(d, deductions)
    d[str(net)] = d[str(last_income + 1)] - d[str(net - 1)]
    items, less, sums = allocable[:-2], allocable[-2], allocable[-1]
    for g in (group, group + 3):
        d[f"{g}{sums}"] = total(d, [f"{g}{k}" for k in items]) - d[f"{g}{less}"]
    d[str(group + 1)] = d[str(net)] - d[f"{group}{sums}"]
    if percent is None:
        if any(d[f"{group}{k}"] or d[f"{group + 3}{k}"] for k in items):
            raise refuse('State LA Business', 'n/a', f"Louisiana {label}: allocable income needs the apportionment schedule.", f"Louisiana {label}: allocable income needs the apportionment schedule.")
        percent = Decimal(100)
    d[str(group + 2)] = times(d[str(group + 1)], percent / 100)
    d[str(group + 4)] = d[str(group + 2)] + d[f"{group + 3}{sums}"]
    return percent


def _credit_rows(label, entered, limit, total_line, transferable=(), code=None):
    """Credits on lines 1 to `limit`, then up to three transferable credits with their certification numbers (lines NA)."""
    if len(entered or ()) > limit or len(transferable or ()) > 3:
        raise refuse('State LA Business', 'n/a', f"Louisiana {label}: more credits than the schedule has lines.", f"Louisiana {label}: more credits than the schedule has lines.")
    out = {total_line: ZERO}
    for i, row in [*enumerate(entered or (), 1), *enumerate(transferable or (), limit + 1)]:
        v = amount(_ST, label, str(row.get("amount") or "0"))
        moved = i > limit
        if v and not str(row.get("code") or (moved and code) or "").strip():
            raise refuse('State LA Business', 'n/a', f"Louisiana {label}: every credit needs its code.", f"Louisiana {label}: every credit needs its code.")
        if not (moved and code):
            out[f"{i}_description"], out[f"{i}_code"] = str(row.get("description") or ""), str(row.get("code") or "").strip().upper().removesuffix("F" if code else "")     # F is preprinted
        if moved:
            out[f"{i}A"] = str(row.get("certificate") or "")
        out[str(i)] = v
        out[total_line] += v
    return out


def compute_la620(*, schedule_d=None, schedule_b=None, property_assets=None, oil_and_gas=False, schedule_f=None, pass_through_election=False, resident_shares=0, total_shares=0, loss_carryforward="0",
                  loss_tax_refund="0", credits_p1=(), credits_p2=(), credits_p3=(), credits_p4=(), musical_production=(), transferable_p3=(), lines_620=None, reviewed=False):
    require_state_package("LA")
    reviewed_only(_ST, "Form CIT-620", reviewed)
    out = {}
    d = read(_ST, schedule_d, INCOME, ("6", "7", "8", "27A", "27C", "27D", "27E", "30A", "30C", "30D", "30E"))
    f = read(_ST, schedule_f, RECONCILIATION, ("1",))
    f["2f"] = total(f, ["2" + c for c in "abcde"])
    before = f["1"] + f["2f"] - total(f, ["3" + c for c in "abcdeghijkl"])
    f["3f"] = min(max(before, ZERO), Decimal(20000))                                # standard deduction
    f["3m"] = total(f, ["3" + c for c in "abcdefghijkl"])
    f["4"] = f["1"] + f["2f"] - f["3m"]
    d["24"] += f["3f"]
    b, prop, percent = _corporate_ratio("Schedule B", schedule_b, property_assets, oil_and_gas)
    percent = _net("Schedule D", d, 8, S(10, 24), 26, 27, percent, "ABCDEFG")
    if schedule_f and f["4"] != d["26"]:
        raise refuse('State LA Business', '4', f"Louisiana Schedule F line 4 ({f['4']}) must agree with Schedule D line 26 ({d['26']}).", f"Louisiana Schedule F line 4 ({f['4']}) must agree with Schedule D line 26 ({d['26']}).")
    out["schedule_d"] = d
    if schedule_f:
        out["schedule_f"] = f
    if b:
        out["schedule_b"] = b
    if prop:
        out["schedule_c"] = prop
    out["E"] = percent
    out["1A"] = d["31"]
    if type(resident_shares) is not int or type(total_shares) is not int or not 0 <= resident_shares <= total_shares:
        raise refuse('State LA Business', '1B', "Louisiana line 1B: resident shares are a whole number, not more than the total shares.", "Louisiana line 1B: resident shares are a whole number, not more than the total shares.")
    if pass_through_election and total_shares:
        raise refuse('State LA Business', '1B', "Louisiana line 1B: an entity with the pass-through entity tax election has no S corporation exclusion.", "Louisiana line 1B: an entity with the pass-through entity tax election has no S corporation exclusion.")
    out["1B"] = times(out["1A"], Decimal(resident_shares) / total_shares) if total_shares else ZERO
    out["1C_loss"], out["1C_refund"] = amount(_ST, "line 1C", str(loss_carryforward or "0")), amount(_ST, "line 1C refund", str(loss_tax_refund or "0"))
    out["1C"] = over(out["1C_loss"], out["1C_refund"])
    out["1C1"] = times(min(out["1C"], max(out["1A"], ZERO)), "0.72")
    out["1D"] = out["1A"] - out["1B"] - out["1C1"]
    h = {"1": out["1D"], "2": times(max(out["1D"], ZERO), "0.03" if pass_through_election else "0.055")}
    out["schedule_h1" if pass_through_election else "schedule_h"] = h
    out["1E"] = h["2"]
    p1, p2, p3, p4 = _credit_rows("Schedule NRC-P1", credits_p1, 6, "7"), _credit_rows("Schedule RC-P2", credits_p2, 5, "9", musical_production, "62F"), _credit_rows("Schedule NRC-P3", credits_p3, 6, "10", transferable_p3), _credit_rows("Schedule RC-P4", credits_p4, 5, "6", (), "F")
    out.update({f"schedule_{n}": v for n, v, e in (("nrc_p1", p1, credits_p1), ("rc_p2", p2, credits_p2 or musical_production), ("nrc_p3", p3, credits_p3 or transferable_p3), ("rc_p4", p4, credits_p4)) if e})
    out["3"], out["5"], out["8"], out["10B"] = p1["7"], p2["9"], p3["10"], p4["6"]
    out["4"] = over(out["1E"], out["3"])
    out["6"], out["7"] = over(out["4"], out["5"]), over(out["5"], out["4"])
    out["9"], out["10A"] = over(out["6"], out["8"]), out["7"]
    out.update(read(_ST, lines_620, LINES_620))
    out["10F"] = total(out, ["10" + c for c in "ABCDE"])
    out["11"], out["12"] = over(out["10F"], out["9"]), over(out["9"], out["10F"])
    out["17"] = total(out, S(12, 16))
    out["18"] = over(out["11"], out["17"])
    if out["19"] + out["20"] > out["18"]:
        raise refuse('State LA Business', '19', "Louisiana lines 19 and 20 cannot be more than the net overpayment on line 18.", "Louisiana lines 19 and 20 cannot be more than the net overpayment on line 18.")
    out["21"] = out["18"] - out["19"] - out["20"]
    return out


def _reconcile(entered, boxes, adds, subs):
    r = read(_ST, entered, boxes, ("1",))
    r["2" + adds[-1]], r["3" + subs[-1]] = total(r, ["2" + c for c in adds[:-1]]), total(r, ["3" + c for c in subs[:-1]])
    r["4"] = r["1"] + r["2" + adds[-1]] - r["3" + subs[-1]]
    return r


def compute_la565(*, page1=None, schedule_g=None, schedule_d_565=None, schedule_e=None, manufacturing_or_merchandising=False, use_property_ratio=False, schedule_j=None, schedule_h_565=None, schedule_i=None,
                  oil_and_gas=False, property_assets=None, other_deductions=(), reviewed=False):
    require_state_package("LA")
    reviewed_only(_ST, "Form IT-565", reviewed)
    if not schedule_g and not schedule_j:
        raise refuse('State LA Business', 'n/a', "Louisiana Form IT-565: enter Schedule G (non-corporate partners), Schedule J (corporate partners) or both.", "Louisiana Form IT-565: enter Schedule G (non-corporate partners), Schedule J (corporate partners) or both.")
    out = read(_ST, page1, PAGE1, ("B", "C", "M"))
    if len(other_deductions) > 25:
        raise refuse('State LA Business', 'n/a', "Louisiana Schedule C: at most 25 rows.", "Louisiana Schedule C: at most 25 rows.")
    c = {"total": ZERO}
    for i, row in enumerate(other_deductions, 1):
        c[f"{i}_description"], c[str(i)] = str(row.get("description") or ""), amount(_ST, "Schedule C", str(row.get("amount") or "0"))
        c["total"] += c[str(i)]
    if other_deductions:
        out["schedule_c"] = c
    signs = lambda letters: ("4", "5", "6", "7", *(f"{g}{k}" for g in (24, 27) for k in letters))
    prop = _property(property_assets) if property_assets else None
    if schedule_g:
        g = read(_ST, schedule_g, INCOME_G, signs("ACDGH"))
        g["21"] = c["total"]
        percent, r = None, None
        if schedule_e or use_property_ratio:
            r = _grid("Schedule E", schedule_e, RATIOS_E, _TL)
            ratios = [_sales(r), _ratio(r, "2"), _ratio(r, "3")]
            if manufacturing_or_merchandising and ratios[0] is not None:
                r["4"] = ratios[0]
                ratios.append(r["4"])
            if use_property_ratio:
                if not prop:
                    raise refuse('State LA Business', 'n/a', "Louisiana Schedule E: the property ratio needs Schedule F.", "Louisiana Schedule E: the property ratio needs Schedule F.")
                r["5"] = prop["24"]
                ratios.append(r["5"])
            used = [x for x in ratios if x is not None]
            if not used:
                raise refuse('State LA Business', 'n/a', "Louisiana Schedule E: no ratio has amounts.", "Louisiana Schedule E: no ratio has amounts.")
            r["6"] = sum(used, ZERO)
            r["7"] = percent = rounded(r["6"] / len(used), 2)
            out["schedule_e"] = r
        _net("Schedule G", g, 7, S(9, 21), 23, 24, percent, "ABCDEFGHIJ")
        out["schedule_g"] = g
        if schedule_d_565:
            out["schedule_d"] = k = _reconcile(schedule_d_565, RECON_D, "abcd", "abcd")
            if k["4"] != g["23"]:
                raise refuse('State LA Business', '4', f"Louisiana Schedule D line 4 ({k['4']}) must agree with Schedule G line 23 ({g['23']}).", f"Louisiana Schedule D line 4 ({k['4']}) must agree with Schedule G line 23 ({g['23']}).")
    if schedule_j:
        j = read(_ST, schedule_j, INCOME_J, signs("ACDE"))
        j["21"] = c["total"]
        r, used_property, percent = _corporate_ratio("Schedule I", schedule_i, property_assets, oil_and_gas)
        if r:
            out["schedule_i"] = r
        _net("Schedule J", j, 7, S(9, 21), 23, 24, percent, "ABCDEFG")
        out["schedule_j"] = j
        if schedule_h_565:
            out["schedule_h"] = k = _reconcile(schedule_h_565, RECON_H, "abc", "abcdefg")
            if k["4"] != j["23"]:
                raise refuse('State LA Business', '4', f"Louisiana Schedule H line 4 ({k['4']}) must agree with Schedule J line 23 ({j['23']}).", f"Louisiana Schedule H line 4 ({k['4']}) must agree with Schedule J line 23 ({j['23']}).")
    if prop:
        out["schedule_f"] = prop
    return out
