"""North Dakota 2025 Forms 40 (corporation, with Schedules SA, FACT, TC, WW and WE), 58 (partnership) and 60 (S corporation, with Schedule BG).

Sources (pinned, data/nd-2025-sources-sha256.json): the forms and their instruction booklets. Printed there: corporation tax 1.41% to $25,000, $352.50 plus 3.55% to $50,000, $1,240 plus 4.31% above; 3.5% surtax under
the water's edge method; the average of up to three factors with six decimals, or the sales factor alone under the weighting election (Form 40 only); 30% of foreign dividends and of 80/20 book income in water's edge
income; 2.50% withheld from a nonresident owner's share of $1,000 or more, or paid as composite tax; balances under $5 are zero; private school credits of at most $2,500 and half of the tax each.
Typed, not computed: the other credits, penalties and interest, Form PWA amounts, renaissance zone and new business exemptions.
Not built: consolidated returns (Schedule CR), owners' Schedules K-1, the property tax clearance section. The booklet does not say what to do when line 24b is more than the overpayment; that is refused.
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, rounded, share, times, total
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

_ST = "North Dakota"
S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
_text = lambda k, label: Box(k, label, "text", True)
L40 = _b("1=federal taxable income, when Schedule WW or WE is not entered; 7=income allocated to North Dakota, less expenses; 9=new and expanding business exemption; 10=renaissance zone exemption; 14=proceeds from sale of research credit; "
         "21=estimated and extension payments; 22=withheld on oil and gas royalties; 24a=interest and penalty; 24b=interest on underpaid estimated tax; 25a=credited to 2026")
SA = _b("1=federal net operating loss deduction; 2=special deductions; 3=income taxes deducted; 4=other states' bond interest; 5=endowment credit adjustment; 6=other additions; 8=tax refunds; 9=foreign derived intangible income deduction; "
        "10=U.S. obligation interest; 11=allocable income; 12=expenses related to line 11; 14=IC-DISC distribution to a noncorporate owner; 15=other subtractions")
FACT = _b("1=inventories; 2=buildings and other depreciable assets; 3=depletable assets; 4=land; 5=other assets; 6=rented property, annual rent x 8; 8=wages and salaries; 9=gross receipts or sales (total only); "
          "10=sales to North Dakota destinations (North Dakota only); 11=sales shipped from North Dakota where not taxed (North Dakota only)")
_TC = ("Nonprofit private colleges", "Nonprofit private high schools", "Nonprofit private primary schools", "Energy device carryforward", "Employment of individuals with disabilities", "Research, generated", "Research, purchased",
       "Renaissance zone", "Biodiesel production", "Crushing equipment", "Seed capital investment", "Biodiesel blending", "Biodiesel sales equipment", "Agricultural processing facility", "Endowment fund", "Internship employment",
       "Employer child care", "Workforce recruitment", "Mobilized military employee", "Housing Incentive Fund carryforward", "Maternity home, child placing agency", "Automation", "Rural Leadership ND scholarship", "Apprentice")
TC = tuple((str(i), f"Line {i}: {name} credit") for i, name in enumerate(_TC, 1))
WW = _b("1=consolidated federal taxable income; 2=nonunitary corporations' income in line 1; 4=unitary U.S. corporations not in line 1; 5=book income of unitary foreign corporations; 6=book to tax reconciliation; "
        "8=FSC, DISC and U.S. possession corporations; 9=intercompany eliminations")
WE = _b("1=consolidated federal taxable income; 2=affiliated U.S. corporations not in line 1; 3=FSC, DISC, possession and includable foreign affiliates; 4=reversal of eliminations; 5=eliminations of the water's edge group; "
        "6=foreign dividends in lines 1 to 4; 7=income of 80/20 corporations in lines 1 and 2; 10=book income of 80/20 corporations")
_CREDITS_S = ("{a}a=renaissance zone historic property credit; {a}b=renaissance fund organization credit; {a}c=nonparticipating property owner credit; {b}=seed capital credit; {c}=agricultural processing facility credit; "
              "{d}=biodiesel blending credit; {e}=biodiesel sales equipment credit; {f}a=internship credit; {f}b=interns hired; {f}c=interns' pay; {g}=research credit; {h}a=endowment credit, Schedule QEC; "
              "{h}b=endowment contribution, Schedule QEC; {h}c=endowment credit, Schedule K-1; {h}d=endowment contribution, Schedule K-1; {i}a=workforce recruitment credit; {i}b=eligible employees; {i}c=their first 12 months' pay; "
              "{j}=mobilized employee credit; {k}=private primary school credit; {l}=private high school credit; {m}=private college credit; {n}=angel investor credit; {o}=automation credit; {p}=disabled employee credit; "
              "{q}=maternity home credit; {r}a=apprentice credit; {r}b=apprentices; {r}c=apprentices' pay; {s}=employer child care credit; ")
_schedule_k = lambda first: _CREDITS_S.format(**{c: first + i for i, c in enumerate("abcdefghijklmnopqrs")})
_179 = "{0}a=section 179 property: sales price; {0}b=basis and expense of sale; {0}c=depreciation; {0}d=section 179 deduction passed through"
K60 = _b("1=U.S. obligation interest; 2=renaissance zone income exemption; 3=new or expanding business exemption; " + _schedule_k(4) + "23a=allocable income, everywhere; 23b=allocable income, North Dakota; " + _179.format(24))
K58 = _b("1=other states' bond interest; 2=income taxes deducted; 3=U.S. obligation interest; 4=renaissance zone income exemption; 5=new or expanding business exemption; 6=gain from eminent domain; " + _schedule_k(7)
         + "26a=professional service: guaranteed payments; 26b=part for services everywhere; 26c=part to nonresidents for North Dakota services; 27a=allocable income, everywhere; 27b=allocable income, North Dakota; " + _179.format(28))
L60 = _b("5=withheld, Forms 1099 and Schedules K-1; 6=estimated and extension payments; 9=applied to 2026; 12p=penalty; 12i=interest")
L58 = _b("4=withheld, Forms 1099 and Schedules K-1; 5=estimated and extension payments; 8=applied to 2026; 11p=penalty; 11i=interest")
BG = _b("1=excess net passive income taxed federally; 2=built-in gains taxed federally; 6=net operating loss left from C corporation years")
_OWNER = (_text("name", "Owner"), _text("type", "Entity code letter"), _text("treatment", "R resident, W withhold 2.50%, P Form PWA or PWE, C composite, N nonresident without tax"), ("percent", "Ownership %"),
          ("federal", "(5) Federal share of income"), ("allocable", "Allocable income in column 5"), ("us_interest", "U.S. interest in column 5"), ("nd_allocable", "Allocable income, North Dakota"), ("pwa", "(7) Withheld, Form PWA"))
ENTRY_TABLES = {"lines_40": record(*L40), "schedule_sa": record(*SA), "factors": grid(FACT, ("total", "Total"), ("north_dakota", "North Dakota")), "schedule_tc": record(*TC), "schedule_ww": record(*WW), "schedule_we": record(*WE),
                "losses": rows(_text("year", "Loss year"), ("available", "Loss not yet deducted"), limit=20), "lines_60": record(*L60), "lines_58": record(*L58), "schedule_bg": record(*BG), "schedule_k60": record(*K60),
                "schedule_k58": record(*K58), "shareholders": rows(*_OWNER, limit=7),
                "partners": rows(*_OWNER, ("guaranteed", "Professional service: guaranteed payments in column 5"), ("nd_guaranteed", "Professional service: paid for North Dakota services"), limit=7)}
ENTRY_CAPTIONS = {"lines_40": "Form 40 page 1", "filing_method": "Filing method", "schedule_sa": "Schedule SA: adjustments", "factors": "Schedule FACT (leave blank when all business is in North Dakota)", "sales_factor_only": "Sales factor weighting election",
                  "schedule_tc": "Schedule TC: credits", "schedule_ww": "Schedule WW: combined report income", "schedule_we": "Schedule WE: water's edge income", "losses": "North Dakota loss carryforward", "lines_60": "Form 60 page 1",
                  "lines_58": "Form 58 page 1", "schedule_bg": "Schedule BG: passive income and built-in gains", "schedule_k60": "Schedule K", "schedule_k58": "Schedule K", "shareholders": "Schedule KS: shareholders",
                  "partners": "Schedule KP: partners"}
ENTRY_CHOICES = {"filing_method": ("single", "combined", "waters_edge", "other")}
_PARTS = (("7", S(1, 6)), ("8", ["8"]), ("12", S(9, 11)))


def _tax(income):
    if income <= 25000:
        return times(max(income, ZERO), "0.0141")
    if income <= 50000:
        return times(Decimal("352.50") + (income - 25000) * Decimal("0.0355"), 1)
    return times(1240 + (income - 50000) * Decimal("0.0431"), 1)


def _fact(entered, sales_only=False):
    """Schedule FACT; 1.000000 when every activity is in North Dakota and nothing is entered."""
    if not entered:
        if sales_only:
            raise refuse('State ND Business', '9', "North Dakota sales factor weighting election: enter Schedule FACT lines 9 to 11.", "North Dakota sales factor weighting election: enter Schedule FACT lines 9 to 11.")
        return {"14": Decimal("1.000000")}
    if set(entered) - {k for k, _ in FACT} or any(set(v) - {"total", "north_dakota"} for v in entered.values()):
        raise refuse('State ND Business', 'n/a', "North Dakota Schedule FACT: unknown line or column.", "North Dakota Schedule FACT: unknown line or column.")
    out = {f"{k}_{c}": amount(_ST, f"Schedule FACT line {k}", str(entered.get(k, {}).get(c) or "0")) for k, _ in FACT for c in ("total", "north_dakota")}
    if out["9_north_dakota"] or out["10_total"] or out["11_total"]:
        raise refuse('State ND Business', '9', "North Dakota Schedule FACT: line 9 has only a total, and lines 10 and 11 only a North Dakota amount.", "North Dakota Schedule FACT: line 9 has only a total, and lines 10 and 11 only a North Dakota amount.")
    out = {k: v for k, v in out.items() if k not in ("9_north_dakota", "10_total", "11_total")}
    parts = [p for p in _PARTS if p[0] == "12" or not sales_only]
    if sales_only and any(v for k, v in out.items() if k.split("_")[0] in S(1, 8)):
        raise refuse('State ND Business', '1', "North Dakota sales factor weighting election: skip Schedule FACT lines 1 to 8.", "North Dakota sales factor weighting election: skip Schedule FACT lines 1 to 8.")
    ratios = []
    for line, sources in parts:
        if line != "8":
            for c in ("total", "north_dakota"):
                out[f"{line}_{c}"] = sum((out.get(f"{k}_{c}", ZERO) for k in sources), ZERO)
        if out[line + "_total"]:
            out[line + "_factor"] = share(_ST, f"Schedule FACT line {line}", out[line + "_north_dakota"], out[line + "_total"], 6)
            ratios.append(out[line + "_factor"])
        elif out[line + "_north_dakota"]:
            raise refuse('State ND Business', 'see message', f"North Dakota Schedule FACT line {line}: a North Dakota amount needs a total.", f"North Dakota Schedule FACT line {line}: a North Dakota amount needs a total.")
    if not ratios:
        raise refuse('State ND Business', 'n/a', "North Dakota Schedule FACT needs at least one factor.", "North Dakota Schedule FACT needs at least one factor.")
    if sales_only:
        out["16"] = ratios[0]
        return {k: v for k, v in out.items() if k.split("_")[0] not in S(1, 8)}
    out["13"] = sum(ratios, ZERO)
    out["14"] = rounded(out["13"] / len(ratios), 6)
    return out


def _small(value):
    return ZERO if value < 5 else value


def compute_nd40(*, filing_method="single", lines_40=None, schedule_ww=None, schedule_we=None, schedule_sa=None, factors=None, sales_factor_only=False, losses=(), schedule_tc=None, reviewed=False):
    require_state_package("ND")
    reviewed_only(_ST, "40", reviewed)
    if filing_method not in ENTRY_CHOICES["filing_method"]:
        raise refuse('State ND Business', 'n/a', "North Dakota Form 40 filing method must be single, combined, waters_edge or other. A consolidated return (Schedule CR) is not supported.", "North Dakota Form 40 filing method must be single, combined, waters_edge or other. A consolidated return (Schedule CR) is not supported.")
    out = read(_ST, lines_40, L40, ("1", "7"))
    w, e = read(_ST, schedule_ww, WW, ("1", "2", "4", "5", "6", "8", "9")), read(_ST, schedule_we, WE, ("1", "2", "3", "4", "5", "7"))
    for label, table, method in (("WW", w, "combined"), ("WE", e, "waters_edge")):
        if (filing_method == method) != any(table.values()):
            raise refuse('State ND Business', 'n/a', f"North Dakota Schedule {label} belongs to the {method.replace('_', ' ')} method, which needs it.", f"North Dakota Schedule {label} belongs to the {method.replace('_', ' ')} method, which needs it.")
    if out["1"] and filing_method in ("combined", "waters_edge"):
        raise refuse('State ND Business', '1', "North Dakota line 1 comes from Schedule WW or WE.", "North Dakota line 1 comes from Schedule WW or WE.")
    if filing_method == "combined":
        w["3"], w["7"] = w["1"] - w["2"], w["5"] + w["6"]
        out["1"] = w["10"] = w["3"] + w["4"] + w["7"] + w["8"] - w["9"]
    elif filing_method == "waters_edge":
        e["8"] = total(e, S(1, 4)) - total(e, S(5, 7))
        e["9"], e["11"] = times(e["6"], "0.3"), times(e["10"], "0.3")
        out["1"] = e["12"] = e["8"] + e["9"] + e["11"]
        out["schedule_we"] = e
    a = read(_ST, schedule_sa, SA, ("11",))
    a["7"], a["13"] = total(a, S(1, 6)), a["11"] - a["12"]
    a["16"] = total(a, ("8", "9", "10", "13", "14", "15"))
    if any(a.values()):
        out["schedule_sa"] = a
    out["2"], out["3"] = a["7"], a["16"]
    out["4"] = out["1"] + out["2"] - out["3"]
    f = _fact(factors, sales_factor_only)
    out["5"] = f.get("16", f.get("14"))
    if factors:
        out["schedule_fact"] = f
    elif out["7"]:
        raise refuse('State ND Business', '7', "North Dakota line 7: allocated income belongs to a multistate corporation; enter Schedule FACT.", "North Dakota line 7: allocated income belongs to a multistate corporation; enter Schedule FACT.")
    out["6"] = times(out["4"], out["5"])
    out["8"] = out["6"] + out["7"]
    if out["9"] and out["8"] < 0:
        raise refuse('State ND Business', '9', "North Dakota line 9 is blank when line 8 is negative.", "North Dakota line 9 is blank when line 8 is negative.")
    out["11"] = out["8"] - out["9"] - out["10"]
    available = sum((amount(_ST, "loss carryforward", str(x.get("available") or "0")) for x in losses or ()), ZERO)
    out["12"] = min(available, max(out["11"], ZERO))
    out["13"] = out["11"] - out["12"]
    out["15"] = max(out["13"], ZERO) + out["14"] if out["14"] else out["13"]
    out["16"] = _tax(out["15"])
    out["17"] = times(max(out["15"], ZERO), "0.035") if filing_method == "waters_edge" else ZERO
    out["18"] = out["16"] + out["17"]
    c = read(_ST, schedule_tc, TC)
    if max(c["1"], c["2"], c["3"]) > min(Decimal(2500), times(out["18"], "0.5")):
        raise refuse('State ND Business', '1', "North Dakota Schedule TC lines 1 to 3: each private school credit is limited to $2,500 and to 50% of the tax.", "North Dakota Schedule TC lines 1 to 3: each private school credit is limited to $2,500 and to 50% of the tax.")
    c["25"] = total(c, S(1, 24))
    if c["25"] > out["18"]:
        raise refuse('State ND Business', 'n/a', "North Dakota credits cannot be more than the tax.", "North Dakota credits cannot be more than the tax.")
    if c["25"] or filing_method == "combined":                             # Schedules TC and WW share a page
        out["page_4"] = {**c, **({"WW" + k: v for k, v in w.items()} if filing_method == "combined" else {})}
    out["19"] = c["25"]
    out["20"], out["23"] = out["18"] - out["19"], out["21"] + out["22"]
    out["24"], extra = _small(over(out["20"], out["23"])), over(out["23"], out["20"])
    if extra and out["24b"] > extra:
        raise refuse('State ND Business', '24b', "North Dakota line 24b is more than the overpayment; ask the Tax Commissioner how to report it.", "North Dakota line 24b is more than the overpayment; ask the Tax Commissioner how to report it.")
    out["24c"] = out["24"] + out["24a"] + (ZERO if extra else out["24b"])
    out["25"] = _small(extra - out["24b"]) if extra else ZERO
    if out["25a"] and not 5 <= out["25a"] <= out["25"]:
        raise refuse('State ND Business', '25a', "North Dakota line 25a must be at least $5 and not more than the overpayment.", "North Dakota line 25a must be at least $5 and not more than the overpayment.")
    out["25b"] = _small(out["25"] - out["25a"])
    return out


def _owners(entered, factor, label):
    """Schedule KS or KP: columns 5 to 8 and their totals."""
    if not 0 < len(entered or ()) <= 7:
        raise refuse('State ND Business', 'n/a', f"North Dakota {label}: enter one to seven owners; more need attached pages.", f"North Dakota {label}: enter one to seven owners; more need attached pages.")
    out = dict.fromkeys(("5", "6", "7", "8"), ZERO)
    for letter, row in zip("abcdefg", entered):
        v = {k: signed(str(row.get(k) or "0")) for k in ("federal", "allocable", "us_interest", "nd_allocable", "guaranteed", "nd_guaranteed")}
        kind, how, pwa = (str(row.get("type") or "").strip().upper(), str(row.get("treatment") or "").strip().upper(), amount(_ST, "Form PWA", str(row.get("pwa") or "0")))
        if len(kind) != 1 or not kind.isalpha() or how not in tuple("RWPCN"):
            raise refuse('State ND Business', 'n/a', f"North Dakota {label}: give each owner an entity code letter and the treatment R, W, P, C or N.", f"North Dakota {label}: give each owner an entity code letter and the treatment R, W, P, C or N.")
        percent = Decimal(str(row.get("percent") or "0"))
        if not 0 <= percent <= 100:
            raise refuse('State ND Business', 'n/a', f"North Dakota {label}: an ownership percentage must be from 0 to 100.", f"North Dakota {label}: an ownership percentage must be from 0 to 100.")
        if pwa and how != "P":
            raise refuse('State ND Business', 'n/a', f"North Dakota {label}: a Form PWA amount needs the treatment P.", f"North Dakota {label}: a Form PWA amount needs the treatment P.")
        out.update({f"{letter}3": "code:" + kind, f"{letter}4": percent, f"{letter}5": v["federal"]})
        out["5"] += v["federal"]
        if how == "R":
            if v["allocable"] or v["us_interest"] or v["nd_allocable"] or v["nd_guaranteed"]:
                raise refuse('State ND Business', 'n/a', f"North Dakota {label}: column 6 amounts are for nonresident owners.", f"North Dakota {label}: column 6 amounts are for nonresident owners.")
            continue
        six = times(v["federal"] - v["allocable"] - v["us_interest"] - v["guaranteed"], factor) + v["nd_allocable"] + v["nd_guaranteed"]
        out[letter + "6"] = six
        if how == "P":
            out[letter + "7"] = pwa
        elif how == "W":
            out[letter + "7"] = times(six, "0.025") if six >= 1000 else ZERO
        elif how == "C":
            out[letter + "8"] = times(max(six, ZERO), "0.025")
        out["6"] += six
        for c in "78":
            out[c] += out.get(letter + c, ZERO)
    return out


def _settle(out, tax, first, applied, penalty, interest):
    """Overpayment, refund, tax due and balance lines: `first` is the overpayment line."""
    n = lambda i: str(first + i)
    paid = out[str(first - 1)]
    out[n(0)] = _small(over(paid, tax))
    if out[applied] > out[n(0)]:
        raise refuse('State ND Business', 'see message', f"North Dakota line {applied} cannot be more than the overpayment.", f"North Dakota line {applied} cannot be more than the overpayment.")
    out[n(2)] = _small(out[n(0)] - out[applied])
    out[n(3)] = _small(over(tax, paid))
    out[n(4)] = out[penalty] + out[interest]
    out[n(5)] = out[n(3)] + out[n(4)]


def compute_nd60(*, factors=None, schedule_bg=None, schedule_k60=None, shareholders=(), lines_60=None, reviewed=False):
    require_state_package("ND")
    reviewed_only(_ST, "60", reviewed)
    out, f, g, k = read(_ST, lines_60, L60), _fact(factors), read(_ST, schedule_bg, BG), read(_ST, schedule_k60, K60, ("23a", "23b"))
    if any(g.values()):
        available = g["6"]
        g["3"], g["4"] = g["1"] + g["2"], f["14"]
        g["5"] = times(g["3"], g["4"])
        g["6"] = min(available, times(g["2"], g["4"]))
        g["7"] = g["5"] - g["6"]
        g["8"] = _tax(g["7"])
    else:
        g = {}
    if any(k.values()):
        out["schedule_k"] = k
    out["page_2"] = {**f, **{"BG" + x: v for x, v in g.items()}}          # Schedules FACT and BG share a page
    out["schedule_ks"] = _owners(shareholders, f["14"], "Schedule KS")
    out["1"], out["2"], out["3"] = g.get("8", ZERO), out["schedule_ks"]["7"], out["schedule_ks"]["8"]
    out["4"], out["7"] = total(out, S(1, 3)), out["5"] + out["6"]
    _settle(out, out["4"], 8, "9", "12p", "12i")
    return out


def compute_nd58(*, factors=None, schedule_k58=None, partners=(), lines_58=None, reviewed=False):
    require_state_package("ND")
    reviewed_only(_ST, "58", reviewed)
    out, f, k = read(_ST, lines_58, L58), _fact(factors), read(_ST, schedule_k58, K58, ("6", "27a", "27b"))
    if k["26b"] > k["26a"] or k["26c"] > k["26b"]:
        raise refuse('State ND Business', '26', "North Dakota Form 58 Schedule K line 26: each part cannot be more than the amount above it.", "North Dakota Form 58 Schedule K line 26: each part cannot be more than the amount above it.")
    if any(k.values()):
        out["schedule_k"] = k
    out["schedule_fact"], out["schedule_kp"] = f, _owners(partners, f["14"], "Schedule KP")
    out["1"], out["2"] = out["schedule_kp"]["7"], out["schedule_kp"]["8"]
    out["3"], out["6"] = out["1"] + out["2"], out["4"] + out["5"]
    _settle(out, out["3"], 7, "8", "11p", "11i")
    return out
