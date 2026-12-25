"""Hawaii 2025 Forms N-30 (corporation, with Schedules C, D, J, O and P), N-35 (S corporation, with Schedules A, K, O and P) and N-20 (partnership, with Schedules K, O and P), entered by line.

Sources (pinned, data/hi-2025-sources-sha256.json): the 2025 forms and instructions; Schedule D (N-30) Rev. 2018, Schedule O (N-30) Rev. 2018 and Schedule P (N-30) Rev. 2020 with their instructions (Rev. 2024), and
Schedules O and P (N-20) Rev. 2020, the current versions on the state's form list. Printed there: tax 4.4% to $25,000, 5.4% less $250 to $100,000, 6.4% less $1,250 above; 4% on net capital gain when lower; 30% of
dividends taxed; losses of years after 2017 limited to 80% of taxable income; the average of the property, payroll and sales factors that have an everywhere amount, with percentages of five decimals; the contribution
deduction of an apportioning corporation limited to 10%; pass-through entity tax 9%.
Typed, not computed: Schedule CR credits, recapture, the estimated tax penalty, excess net passive income tax, Schedule D (N-35) tax, Schedule D-1.
Not built: separate accounting, a combined unitary group, Form N-310 or a real estate investment trust.
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, share, times, total
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

_ST = "Hawaii"
S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
N30 = _b("1a=gross receipts; 1b=returns and allowances; 2=cost of goods sold; 3=interest; 4=gross rents; 5=gross royalties; 6b=net gain from Schedule D-1, line 19; 7=other income; 9=total deductions; "
         "12=refundable credits, Schedule CR line 11; 14=nonrefundable credits, Schedule CR line 33; 16a=2024 overpayment; 16b=estimated payments; 16c=extension payment; 17=estimated tax penalty; "
         "20a=credited to 2026; 21=amount paid with the return")
J = _b("2b=deductions not allowed by Hawaii; 2c=vocational rehabilitation (jobs) credit; 2d=other additions; 5=dividends on the federal return; 6=U.S. obligation interest; 7=net income from sources outside Hawaii; "
       "8=amortization of casualty losses; 10=other deductions; 17=recapture, capital goods excise; 18=recapture, low-income housing; 19=recapture, flood victims; 20=recapture, important agricultural land; "
       "21=recapture, capital infrastructure; 22=recapture, historic preservation; 24=look-back interest")
O = _b("3=deductions not allowed by Hawaii; 4=contributions included in line 1; 5=other additions; 8=U.S. obligation interest; 9=other deductions; 12=nonunitary dividends; 13=nonunitary interest; 14=nonunitary royalties; "
       "15=nonunitary business profit; 16=net gain, nonunitary assets; 17=other adjustments; 20=nonunitary business loss; 21=net loss, nonunitary assets; 26=part of line 24 that is net capital gain; "
       "28=Hawaii real estate and tangible asset gain; 29=Hawaii royalties; 30=other Hawaii business profit; 31a=Hawaii net short-term gain; 31b=Hawaii net capital gain; 31c=Hawaii gain, Schedule D-1; "
       "32a=Hawaii dividends; 32b=Hawaii interest; 32c=other Hawaii intangible income")
D = _b("2=short-term installment sales; 3=short-term like-kind exchanges; 4=short-term from pass-through entities; 5=short-term, qualified high technology stock (taken off); 6=capital loss carryover (taken off); "
       "9=section 1231 gain, Schedule D-1; 10=long-term installment sales; 11=long-term like-kind exchanges; 12=long-term from pass-through entities; 13=long-term, qualified high technology stock (taken off); "
       "14=capital gain distributions")
PROPERTY_30 = (("inventory", "Inventory"), ("buildings", "Buildings"), ("machinery", "Machinery and equipment"), ("furniture", "Furniture and equipment"), ("delivery", "Delivery equipment"), ("land", "Land"),
               ("leasehold", "Leasehold interests (net annual rent x 8)"), ("rented", "Rented properties (net annual rent x 8)"), ("improvements", "Leasehold improvements"), ("other", "Other tangible assets"))
PROPERTY = (("land", "Land"), ("buildings", "Buildings"), ("inventory", "Inventories"), ("leasehold", "Leasehold interests (net annual rent x 8)"), ("rented", "Rented property (net annual rent x 8)"), ("other", "Other property"))
PAYROLL_30 = (("goods", "Cost of goods sold"), ("operations", "Cost of operations"), ("officers", "Compensation of officers"), ("salesmen", "Salesmen's salaries"), ("commissions", "Salesmen's commissions"),
              ("wages", "Other salaries and wages"), ("repairs", "Repairs"), ("deductions", "Other deductions"))
SALES_30 = (("everywhere", "Gross sales everywhere, less returns"), ("from_outside", "To Hawaii purchasers, from outside Hawaii"), ("from_within", "To Hawaii purchasers, from within Hawaii"),
            ("government", "Shipped from Hawaii to the U.S. government"), ("to_outside", "To purchasers outside Hawaii, attributable to Hawaii"))
N35 = _b("1a=gross receipts; 1b=returns and allowances; 4=net gain, Schedule D-1 line 19; 5=other income; 7=compensation of officers; 8=salaries and wages; 9=repairs; 10=bad debts; 11=rents; 12=taxes and licenses; "
         "13=interest; 14=depreciation; 15=depletion; 16=advertising; 17=pension and profit-sharing plans; 18=employee benefit programs; 19=other deductions; 22a=excess net passive income tax; 22b=tax from Schedule D; "
         "22c=taxes withheld on Forms N-4; 22d=LIFO recapture tax; 22e=look-back interest; 23a=2024 overpayment; 23b=estimated payments; 23c=extension payment; 24=estimated tax penalty; 26a=credited to 2026; "
         "28=amount of payment")
GOODS = _b("1=beginning inventory; 2=purchases; 3=cost of labor; 4=section 263A costs; 5=other costs; 7=ending inventory")
K35 = _b("2=net rental real estate income; 3a=other rental income; 3b=other rental expenses; 4=interest; 5=ordinary dividends; 6=royalties; 7=net short-term gain; 8=net long-term gain; 9=section 1231 gain; 10=other income; "
         "11=charitable contributions; 12=section 179; 13=portfolio deductions; 14=other deductions; 15a=investment interest; 15b1=investment income; 15b2=investment expenses; 16a=commercial fishers fuel credit; "
         "16b=property for the capital goods excise credit; 16d=low-income housing; 16e=vocational rehabilitation; 16f=film production; 16g=school repair; 16h=renewable energy; 16i=important agricultural land; "
         "16j=research; 16k=historic preservation; 16l=renewable fuels; 16m=pass-through entity tax credit; 16n=withheld, Forms N-288A; 16o=withheld, Forms N-4; 16p=tax paid to other states; "
         "17=property distributions; 18=tax-exempt interest; 19=other tax-exempt income; 20=nondeductible expenses; 21=other items; 22=dividend distributions; 24=corporate adjustments; 25=early withdrawal penalty")
N20 = _b("1a=gross receipts; 1b=returns and allowances; 2=cost of goods sold; 4=income from other partnerships, estates and trusts; 5=net farm profit; 6=net gain, Form 4797 line 17; 7=other income; 9=total deductions; "
         "11a=deductions not allowed by Hawaii; 11b=net gain, Schedule D-1 line 19; 11c=vocational rehabilitation (jobs) credit; 11d=other additions; 14b=federal employment credits; 14c=other deductions; "
         "17b=look-back interest; 18=nonresident withholding, Schedule NP; 20a=estimated payments; 20b=extension payment; 21=estimated tax penalty; 23a=credited to 2026; 25=amount of payment")
K20 = _b("2=net rental real estate income; 3a=other rental income; 3b=other rental expenses; 4=guaranteed payments; 5=interest; 6=ordinary dividends; 7=royalties; 8=net short-term gain; 9=net long-term gain; "
         "10=section 1231 gain; 11=other income; 12=charitable contributions; 13=section 179; 14=portfolio deductions; 15=other deductions; 16=property for the capital goods excise credit; "
         "17=commercial fishers fuel credit; 19=low-income housing; 20=vocational rehabilitation; 21=film production; 22=school repair; 23=renewable energy; 24=important agricultural land; 25=research; "
         "26=historic preservation; 27=renewable fuels; 28=pass-through entity tax credit; 29=withheld, Form N-288A; 30=withheld, Schedule NP; 31a=investment interest; 31b1=investment income; 31b2=investment expenses")
# Credits and other items with no column for the other place.
_ONE_35, _ONE_20 = [*[f"16{c}" for c in "abdefghijklmno"], "24"], [str(i) for i in range(16, 31)]
_RENT = ("leasehold", "rented")
_PV = (("begin_total", "Everywhere, beginning"), ("end_total", "Everywhere, end"), ("begin_hawaii", "Hawaii, beginning"), ("end_hawaii", "Hawaii, end"))
_TH = (("total", "Everywhere"), ("hawaii", "Hawaii"))
_sales = lambda n: rows(Box("description", "Description", "text", True), Box("acquired", "Date acquired", "text"), Box("sold", "Date sold", "text"), ("price", "Sales price"), ("cost", "Cost or other basis"), limit=n)
ENTRY_TABLES = {"lines_n30": record(*N30), "schedule_j": record(*J), "schedule_o": record(*O), "schedule_d": record(*D), "short_term": _sales(11), "long_term": _sales(10),
                "dividends": rows(Box("payer", "1. Name of corporation", "text", True), ("bank", "2. National bank or high technology"), ("affiliate", "3. Affiliate, section 243(b)"), ("sbic", "4. Small business investment company"),
                                  ("all", "5. All dividends, columns 2 to 4 included"), limit=2),
                "property_30": grid(PROPERTY_30, *_PV), "payroll_30": grid(PAYROLL_30, *_TH), "sales_30": record(*SALES_30),
                "lines_n35": record(*N35), "goods": record(*GOODS), "schedule_k35": grid(K35, ("hawaii", "b. Hawaii"), ("elsewhere", "c. Elsewhere")), "property_values": grid(PROPERTY, *_PV),
                "lines_n20": record(*N20), "schedule_k20": grid(K20, ("hawaii", "b. Hawaii"), ("everywhere", "c. Everywhere"))}
ENTRY_CAPTIONS = {"lines_n30": "Form N-30 page 1", "schedule_j": "Schedule J: adjustments and tax", "schedule_o": "Schedule O: allocation (business within and without Hawaii)", "schedule_d": "Schedule D: other lines",
                  "short_term": "Schedule D line 1: short-term sales", "long_term": "Schedule D line 8: long-term sales", "dividends": "Schedule C: dividends", "mutual_fund_dividends": "Schedule C line 10: mutual fund dividends",
                  "loss_before_2018": "Loss carryover, years before 2018", "loss_after_2017": "Loss carryover, years after 2017", "property_30": "Schedule P: property", "payroll_30": "Schedule P: payroll",
                  "sales_30": "Schedule P: sales", "lines_n35": "Form N-35 lines", "goods": "Schedule A: cost of goods sold", "schedule_k35": "Schedule K", "property_values": "Schedule P: property",
                  "payroll_hawaii": "Schedule P line 3: compensation, Hawaii", "payroll_everywhere": "Schedule P line 3: compensation, everywhere", "sales_hawaii": "Schedule P line 5: sales, Hawaii",
                  "sales_everywhere": "Schedule P line 5: sales, everywhere", "electing_members_income": "Schedule PTE: qualified net income of the electing members", "lines_n20": "Form N-20 lines", "schedule_k20": "Schedule K"}


def corporation_tax(income):
    require_state_package("HI")
    rate, less = ("0.044", 0) if income <= 25000 else ("0.054", 250) if income <= 100000 else ("0.064", 1250)
    return times(max(income, ZERO), rate) - less


def _table(label, entered, boxes, columns, *, negative=()):
    entered = entered or {}
    if set(entered) - {k for k, *_ in boxes} or any(set(v) - {c for c, _ in columns} for v in entered.values()):
        raise refuse('State HI Business', 'n/a', f"Hawaii {label}: unknown line or column.", f"Hawaii {label}: unknown line or column.")
    take = lambda k, v: signed(v) if k in negative else amount(_ST, f"{label} line {k}", v)
    return {f"{k}_{c}": take(k, str(entered.get(k, {}).get(c) or "0")) for k, *_ in boxes for c, _ in columns}


def _property(entered, boxes):
    """The rows and the average values (Hawaii, everywhere); rent x 8 has an end-of-year column only and is not averaged."""
    a = _table("Schedule P property", entered, boxes, _PV)
    out = []
    for place in ("hawaii", "total"):
        if any(a.pop(f"{k}_begin_{place}", ZERO) for k in _RENT):
            raise refuse('State HI Business', 'n/a', "Hawaii Schedule P: enter rent times 8 in the end-of-year column.", "Hawaii Schedule P: enter rent times 8 in the end-of-year column.")
        ends = {p: total(a, [f"{k}_{p}_{place}" for k, _ in boxes if k not in _RENT]) for p in ("begin", "end")}
        out.append(times(ends["begin"] + ends["end"], "0.5") + total(a, [f"{k}_end_{place}" for k in _RENT]))
        rent = total(a, [f"{k}_end_{place}" for k in _RENT])
        a[f"total_begin_{place}"], a[f"total_end_{place}"] = ends["begin"], ends["end"] + rent
    return a, *out


def _average(pairs):
    """[(percent or None)] and the average of the factors whose everywhere amount is not zero, in percent with five decimals."""
    found = [share(_ST, f"{label} factor", here, everywhere, 7) * 100 if here or everywhere else None for label, here, everywhere in pairs]
    used = [v for v in found if v is not None]
    if not used:
        raise refuse('State HI Business', 'n/a', "Hawaii Schedule P: enter at least one factor.", "Hawaii Schedule P: enter at least one factor.")
    return found, sum(used), (sum(used) / len(used)).quantize(Decimal("0.00001"))


def _loss(before, after, base):
    """The loss deduction: years before 2018 in full, later years up to 80% of `base`, never below zero."""
    before, after = (amount(_ST, "loss carryover", str(v or "0")) for v in (before, after))
    base = max(base, ZERO)
    first = min(before, base)
    return first + min(after, times(base, "0.8"), base - first)


def _schedule_d(entered, short, long):
    d = read(_ST, entered, D, ("3", "4", "11", "12"))
    if not any(d.values()) and not short and not long:
        return {}
    for line, sales, limit in (("1", short, 11), ("8", long, 10)):
        if len(sales or ()) > limit:
            raise refuse('State HI Business', 'see message', f"Hawaii Schedule D line {line} has {limit} rows; enter a total for the rest.", f"Hawaii Schedule D line {line} has {limit} rows; enter a total for the rest.")
        d[line] = ZERO
        for i, row in enumerate(sales or (), 1):
            price, cost = (amount(_ST, f"Schedule D line {line}", str(row.get(k) or "0")) for k in ("price", "cost"))
            d[f"{line}_{i}_price"], d[f"{line}_{i}_cost"], d[f"{line}_{i}_gain"] = price, cost, price - cost
            d[line] += price - cost
    d["7"] = total(d, S(1, 4)) - d["5"] - d["6"]
    d["15"] = total(d, ("8", "9", "10", "11", "12", "14")) - d["13"]
    d["16"] = d["7"] + d["15"]
    d["17"], d["18"] = over(d["7"], max(-d["15"], ZERO)), over(d["15"], max(-d["7"], ZERO))
    del d["1"], d["8"]
    return d


def _schedule_p30(property_30, payroll, sales):
    p, here, everywhere = _property(property_30, PROPERTY_30)
    for k in [k for k in p if k.startswith("total_")]:
        del p[k]
    p["1a"], p["1b"] = everywhere, here
    w = _table("Schedule P payroll", payroll, PAYROLL_30, _TH)
    p.update(w)
    p["2a"], p["2b"] = (total(w, [f"{k}_{c}" for k, _ in PAYROLL_30]) for c in ("total", "hawaii"))
    s = read(_ST, sales, SALES_30)
    p["3a"] = s.pop("everywhere")
    p.update(s)
    p["3b"] = total(s, list(s))
    found, p["4"], p["5"] = _average((("property", here, everywhere), ("payroll", p["2b"], p["2a"]), ("sales", p["3b"], p["3a"])))
    p.update({f"{i}_percent": v for i, v in enumerate(found, 1) if v is not None})
    return p


def _pay(out, owed, paid, names):
    """names: tax due, overpayment, credited, refunded; `owed` and `paid` may be negative or positive amounts."""
    due, extra, credited, refund = names
    out[due], out[extra] = over(owed, paid), over(paid, owed)
    if out[credited] > out[extra]:
        raise refuse('State HI Business', 'see message', f"Hawaii line {credited} cannot be more than the overpayment.", f"Hawaii line {credited} cannot be more than the overpayment.")
    out[refund] = out[extra] - out[credited]


def compute_n30(*, lines_n30=None, schedule_j=None, dividends=(), mutual_fund_dividends="0", schedule_d=None, short_term=(), long_term=(), loss_before_2018="0", loss_after_2017="0", schedule_o=None, property_30=None,
                payroll_30=None, sales_30=None, reviewed=False):
    require_state_package("HI")
    reviewed_only(_ST, "Form N-30", reviewed)
    out, j = read(_ST, lines_n30, N30, ("6b", "7")), read(_ST, schedule_j, J, ("2d", "10"))
    c = {"10": amount(_ST, "mutual fund dividends", str(mutual_fund_dividends or "0")), "6": ZERO, "7": ZERO}
    if len(dividends or ()) > 2:
        raise refuse('State HI Business', 'n/a', "Hawaii Schedule C has two rows; enter a total for the rest.", "Hawaii Schedule C has two rows; enter a total for the rest.")
    for i, row in enumerate(dividends or (), 1):
        v = {k: amount(_ST, "Schedule C", str(row.get(k) or "0")) for k in ("bank", "affiliate", "sbic", "all")}
        if v["bank"] + v["affiliate"] + v["sbic"] > v["all"]:
            raise refuse('State HI Business', 'n/a', "Hawaii Schedule C: column 5 includes the amounts in columns 2 to 4.", "Hawaii Schedule C: column 5 includes the amounts in columns 2 to 4.")
        c.update({f"{i}_{k}": x for k, x in v.items()})
        c["6"], c["7"] = c["6"] + v["all"], c["7"] + v["bank"] + v["affiliate"] + v["sbic"]
    c["8"] = c["6"] - c["7"]
    c["9"] = times(c["8"], "0.3")
    c["11"] = c["9"] + c["10"]
    out["schedule_c"] = c
    d = _schedule_d(schedule_d, short_term, long_term)
    if d:
        out["schedule_d"] = d
    out["6a"] = max(d.get("16", ZERO), ZERO)
    out["1c"] = out["1a"] - out["1b"]
    out["8"] = out["1c"] - out["2"] + total(out, ("3", "4", "5", "6a", "6b", "7"))
    out["10"] = j["1"] = out["8"] - out["9"]
    if property_30 or payroll_30 or sales_30:
        if any(j[k] for k in ("2b", "2c", "2d", "6", "7", "8", "10")):
            raise refuse('State HI Business', '2', "Hawaii: with Schedules O and P, enter the adjustments on Schedule O; Schedule J lines 2 to 11 are skipped (line 5, the federal dividends, is used on Schedule O).", "Hawaii: with Schedules O and P, enter the adjustments on Schedule O; Schedule J lines 2 to 11 are skipped (line 5, the federal dividends, is used on Schedule O).")
        p = out["schedule_p"] = _schedule_p30(property_30, payroll_30, sales_30)
        o = read(_ST, schedule_o, O, ("5", "9", "17", "26", "28", "30", "31c", "32c"))
        o["1"], o["2"], o["7"] = j["1"], c["11"], j.pop("5")
        o["6"], o["10"] = total(o, S(2, 5)), total(o, ("7", "8", "9"))
        o["11"] = o["1"] + o["6"] - o["10"]
        o["18"] = total(o, S(12, 17))
        o["19"], o["22"] = o["11"] - o["18"], o["20"] + o["21"]
        o["23"] = o["19"] + o["22"]
        o["24_percent"] = p["5"]
        o["24"] = o["27"] = times(o["23"], p["5"] / 100)
        o["25"] = o["24"] - o["26"]
        o["33"] = total(o, ("28", "29", "30", "31a", "31b", "31c", "32a", "32b", "32c"))
        o["34"] = o["27"] + o["33"]
        o["35"] = min(times(o["4"], p["5"] / 100), times(max(o["34"], ZERO), "0.1"))
        o["36"] = _loss(loss_before_2018, loss_after_2017, o["34"] - o["35"])
        o["37"] = o["35"] + o["36"]
        o["38"] = j["12"] = o["34"] - o["37"]
        j["13"] = max(o["26"] + o["31b"], ZERO)
        for k in ("2b", "2c", "2d", "6", "7", "8", "10"):
            del j[k]
        out["schedule_o"] = o
    else:
        if any(str(v or "0") != "0" for v in (schedule_o or {}).values()):
            raise refuse('State HI Business', 'n/a', "Hawaii Schedule O needs the factors of Schedule P.", "Hawaii Schedule O needs the factors of Schedule P.")
        j["2a"] = c["11"]
        j["3"] = total(j, ("2a", "2b", "2c", "2d"))
        j["4"] = j["1"] + j["3"]
        j["9"] = _loss(loss_before_2018, loss_after_2017, j["4"] - total(j, ("5", "6", "7", "8", "10")))
        j["11"] = total(j, S(5, 10))
        j["12"], j["13"] = j["4"] - j["11"], d.get("18", ZERO)
    j["14"] = over(j["12"], j["13"])
    line = "15b1" if j["14"] <= 25000 else "15b2" if j["14"] <= 100000 else "15b3"
    j["15a"], j[line] = times(j["13"], "0.04"), corporation_tax(j["14"])
    if line != "15b1":
        j[line + "_gross"] = j[line] + (250 if line == "15b2" else 1250)
    j["15c"], j["15d"] = j["15a"] + j[line], corporation_tax(j["12"])
    j["16"] = min(j["15c"], j["15d"])
    j["23"] = total(j, S(17, 22))
    j["25"] = out["11"] = j["16"] + j["23"] + j["24"]
    out["schedule_j"] = j
    out["13"] = out["11"] - out["12"]
    if out["14"] > max(out["13"], ZERO):
        raise refuse('State HI Business', '14', "Hawaii line 14: nonrefundable credits cannot be more than line 13; carry the rest forward.", "Hawaii line 14: nonrefundable credits cannot be more than line 13; carry the rest forward.")
    out["15"] = out["13"] - out["14"]
    out["16d"] = total(out, ("16a", "16b", "16c"))
    _pay(out, out["15"] + out["17"], out["16d"], ("18", "19", "20a", "20b"))
    return out


def _apportion(out, income, property_values, payroll, sales):
    """Schedules O and P of Forms N-35 and N-20; without any factor the business is wholly in Hawaii."""
    pay, sold = ([amount(_ST, "Schedule P", str(v or "0")) for v in pair] for pair in (payroll, sales))
    if not (property_values or any(pay) or any(sold)):
        return income
    p, here, everywhere = _property(property_values, PROPERTY)
    p.update({"1_a": here, "1_b": everywhere, "3_a": pay[0], "3_b": pay[1], "5_a": sold[0], "5_b": sold[1]})
    found, p["7"], p["8"] = _average((("property", here, everywhere), ("payroll", *pay), ("sales", *sold)))
    p.update({k: v for k, v in zip(("2", "4", "6"), found) if v is not None})
    part = times(income, p["8"] / 100)
    out["schedule_p"], out["schedule_o"] = p, {"1": income, "2": p["8"], "3": part, "4": income - part}
    return part


def _elective(value):
    return times(max(signed(str(value or "0")), ZERO), "0.09")


def compute_n35(*, lines_n35=None, goods=None, electing_members_income="0", schedule_k35=None, property_values=None, payroll_hawaii="0", payroll_everywhere="0", sales_hawaii="0", sales_everywhere="0", reviewed=False):
    require_state_package("HI")
    reviewed_only(_ST, "Form N-35", reviewed)
    out, a = read(_ST, lines_n35, N35, ("4", "5")), read(_ST, goods, GOODS)
    a["6"] = total(a, S(1, 5))
    if a["7"] > a["6"]:
        raise refuse('State HI Business', '6', "Hawaii Schedule A: the ending inventory cannot be more than line 6.", "Hawaii Schedule A: the ending inventory cannot be more than line 6.")
    a["8"] = out["2"] = a["6"] - a["7"]
    out["schedule_a"] = a
    out["1c"] = out["1a"] - out["1b"]
    out["3"] = out["1c"] - out["2"]
    out["6"], out["20"] = total(out, ("3", "4", "5")), total(out, S(7, 19))
    out["21"] = out["6"] - out["20"]
    out["22f"] = _elective(electing_members_income)
    out["22g"] = total(out, ["22" + c for c in "abcdef"])
    out["23d"] = total(out, ("23a", "23b", "23c"))
    _pay(out, out["22g"] + out["24"], out["23d"], ("27", "25", "26a", "26b"))
    k = _table("Schedule K", schedule_k35, K35, (("hawaii", ""), ("elsewhere", "")), negative=("2", "4", "5", "6", "7", "8", "9", "10", "15b1", "21", "24"))
    if any(k.pop(f"{n}_elsewhere", ZERO) for n in _ONE_35) or k.pop("25_hawaii") or k.pop("16p_hawaii"):
        raise refuse('State HI Business', '16a', "Hawaii Schedule K: lines 16a to 16o and 24 have a Hawaii column only, lines 16p and 25 an elsewhere column only.", "Hawaii Schedule K: lines 16a to 16o and 24 have a Hawaii column only, lines 16p and 25 an elsewhere column only.")
    k["1_hawaii"] = _apportion(out, out["21"], property_values, (payroll_hawaii, payroll_everywhere), (sales_hawaii, sales_everywhere))
    k["1_elsewhere"] = out["21"] - k["1_hawaii"]
    for c in ("hawaii", "elsewhere"):
        k[f"3c_{c}"] = k[f"3a_{c}"] - k[f"3b_{c}"]
        k[f"23_{c}"] = total(k, [f"{n}_{c}" for n in ("1", "2", "3c", *S(4, 10))]) - total(k, [f"{n}_{c}" for n in ("11", "12", "13", "14", "15a")])
    out["schedule_k"] = k
    return out


def compute_n20(*, lines_n20=None, electing_members_income="0", schedule_k20=None, property_values=None, payroll_hawaii="0", payroll_everywhere="0", sales_hawaii="0", sales_everywhere="0", reviewed=False):
    require_state_package("HI")
    reviewed_only(_ST, "Form N-20", reviewed)
    out = read(_ST, lines_n20, N20, ("4", "5", "6", "7", "11b", "11d", "14c"))
    out["1c"] = out["1a"] - out["1b"]
    out["3"] = out["1c"] - out["2"]
    out["8"] = total(out, S(3, 7))
    out["10"] = out["8"] - out["9"]
    out["12"] = total(out, ("11a", "11b", "11c", "11d"))
    out["13"], out["14a"] = out["10"] + out["12"], out["6"]
    out["15"] = total(out, ("14a", "14b", "14c"))
    out["16"] = out["13"] - out["15"]
    out["17a"] = _elective(electing_members_income)
    out["17c"] = out["17a"] + out["17b"]
    out["19"], out["20c"] = out["17c"] + out["18"], out["20a"] + out["20b"]
    _pay(out, out["19"] + out["21"], out["20c"], ("24", "22", "23a", "23b"))
    k = _table("Schedule K", schedule_k20, K20, (("hawaii", ""), ("everywhere", "")), negative=("2", "3a", "5", "6", "7", "8", "9", "10", "11", "31b1"))
    if any(k.pop(f"{n}_everywhere", ZERO) for n in _ONE_20):
        raise refuse('State HI Business', '16', "Hawaii Schedule K: lines 16 to 30 have a Hawaii column only.", "Hawaii Schedule K: lines 16 to 30 have a Hawaii column only.")
    k["1_everywhere"] = out["16"]
    k["1_hawaii"] = _apportion(out, out["16"], property_values, (payroll_hawaii, payroll_everywhere), (sales_hawaii, sales_everywhere))
    for c in ("hawaii", "everywhere"):
        k[f"3c_{c}"] = k[f"3a_{c}"] - k[f"3b_{c}"]
    k["33a"] = total(k, [f"{n}_everywhere" for n in ("1", "2", "3c", *S(4, 11))]) - total(k, [f"{n}_everywhere" for n in ("12", "13", "14", "15", "31a")])
    out["schedule_k"] = k
    return out
