"""Montana 2025 Form CIT (corporation, with Schedules K, C, NOL and WE) and Form PTE (partnership or S corporation, with the flow-through payments, Schedules I, II and IV and the income and adjustment schedules).

Sources (pinned, data/mt-2025-sources-sha256.json): the forms and their instruction booklets. Printed there: 6.75%, or 7% with a valid water's edge election, never under $50; the alternative tax of 0.5% on Montana gross
receipts not above $100,000; the receipts factor as a percentage with four decimals; a carryback of losses not above $500,000; pass-through entity tax 5.9% of the owner's share; composite tax from the table
(4.7% to $21,100, then 5.9% less $253) on the owner's share less $15,750, times a ratio with six decimals.
Typed, not computed: every credit, penalties and interest, owners' withholding, disregarded entity income (Schedules VII and DE).
Not built: combined returns with more than one corporation active in Montana (Schedule K-Combined), Schedule M, Montana Schedule K-1.
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, share, times, total
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

_ST = "Montana"
S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
_text = lambda k, label: Box(k, label, "text", True)
CIT = _b("1=federal taxable income, Form 1120 line 28; 2a=income taxes deducted; 2b=federal tax-exempt interest; 2c=contributions behind the endowment credit; 2d=income of foreign parent and subsidiaries, worldwide filers; "
         "2e=income of unitary corporations outside the federal return; 2g=federal capital loss carryover used; 2h=other additions; 3a=dividends received deduction; 3b=nonapportionable income; 3c=recycling deduction; "
         "3d=income of nonunitary corporations in the federal return; 3e=income of 80/20 companies, water's edge; 3f=capital loss of this year; 3g=other reductions; 6=income allocated to Montana; 12a=2024 overpayment; "
         "12b=tentative payment; 12c=estimated payments; 12d=mineral royalty tax withheld; 12e=withheld by pass-through entities; 12f=other payments; 12g=refunds already issued; 15=applied to 2026; 17=interest; "
         "18=estimated tax underpayment interest; 19a=late filing penalty; 19b=late payment penalty")
_CIT_NEG = ("1", "2d", "2e", "3b", "3d", "3e", "6")
_HERE = _b("1b=shipped to Montana from outside; 1c=shipped to Montana from Montana; 1d=shipped from Montana to the U.S. government; 1e=shipped from Montana to a state where not taxable; 1f=services")
_EVERY = (("1a", "Line 1a: total receipts (everywhere only)"), *((k, v + " (Montana only)") for k, v in _HERE))
K = (*_EVERY, *_b("2=dividends; 3=interest; 4=rents, leases and licenses; 5=royalties; 6=net gains; 7=other receipts; 8=receipts of foreign affiliates; 9=receipts from partnerships; "
                  "10=less intercompany transactions; 11=less receipts from nonapportionable income"))
SCHEDULE_I = K[:12]
_CREDITS = ("Dependent care assistance", "Recycle", "Alternative energy production", "Contractor's gross receipts tax", "Infrastructure users fee", "Qualified endowment", "Historical buildings preservation", "Research and development",
            "Mineral and coal exploration", "Empowerment zone", "Biodiesel blending and storage", "Geothermal system", "Innovative education program", "Student scholarship organization", "Apprenticeship",
            "Trades education and training", "MEDIA", "Jobs growth incentive")
CREDITS = (*((str(i), f"Line {i}: {name} credit") for i, name in enumerate(_CREDITS, 1)), ("20", "Line 20: Unlocking public lands credit (refundable)"))
_NO_EARNED = ("1", "3", "8", "9", "10", "11", "12")
RECAPTURE = _b("22=endowment credit recapture; 23=historical buildings credit recapture; 24=biodiesel credit recapture")
WE = _b("1=positive income of 80/20 companies, federal line 30; 2=consolidated positive income, federal line 30; 4=consolidated federal tax after credits; 6=section 78 gross-up; 8=after-tax income of unconsolidated 80/20 companies")
PTE = _b("1=ordinary business income; 2=net rental real estate income; 3a=other gross rental income; 3b=other rental expenses; 4a=guaranteed payments for services; 4b=guaranteed payments for capital; 5=interest; 6=ordinary dividends; "
         "7=royalties; 8=net short-term gain; 9=net long-term gain; 10=net section 1231 gain; 11=other income; 13a=section 179; 13b=contributions; 13c=investment interest; 13d=section 59(e)(2) expenditures; 13e=other deductions")
_PTE_NEG = ("1", "2", "8", "9", "10", "11")
PTE_TAX = _b("21=2025 payments; 22=2024 overpayment applied; 31=underpayment interest; 32=owners' withholding, Schedules K-1; 33=tax from a partnership adjustment; 36=late filing penalty; 38=amended: refunds already issued; "
             "39=amended: paid with the original return; 41=late payment penalty; 42=interest; 46=applied to 2026")
ITEMS = _b("1=ordinary business income; 2=net rental real estate income; 3=other net rental income; 4a=guaranteed payments, services; 4b=guaranteed payments, capital; 5=interest; 6=ordinary dividends; 7=royalties; "
           "8=net short-term gain; 9=net long-term gain; 10=net section 1231 gain; 11=other income; 12=section 179; 13=other deductions")
_ELSEWHERE = (("k1", "Everywhere: federal Schedules K-1"), ("de", "Everywhere: disregarded entities"), ("own", "Everywhere: own nonapportionable"), ("mt_k1", "Montana: Schedules K-1"), ("mt_de", "Montana: Schedules DE"),
              ("mt_own", "Montana: own nonapportionable"))
_ADJUST = rows(_text("code", "Code"), ("a", "(A) Own apportionable"), ("b", "(B) Own nonapportionable"), ("c", "(C) Montana Schedules K-1"), ("d", "(D) Schedules DE"), limit=6)
_ADJUST_MT = rows(_text("code", "Code"), ("b", "(B) Own nonapportionable"), ("c", "(C) Montana Schedules K-1"), ("d", "(D) Schedules DE"), ("a", "(A) Own apportionable, after the factor"), limit=6)
FLOW = _b("1a=owners in the pass-through entity tax, percentage; 1b=owners in the composite tax, percentage; 1c=all other owners, percentage; 3=mineral royalty withholding passed to owners; 6=pass-through withholding passed to owners; "
          "10=pass-through entity tax passed to owners")
_II = ("Qualified endowment", "Recycle", "Apprenticeship", "Trades education and training", "Innovative educational program", "Student scholarship organization", "Contractor's gross receipts tax", "Historic property preservation",
       "Infrastructure users fee", "Media", "Jobs growth incentive", "Unlocking public lands")
SCHEDULE_II = tuple((str(i), f"Line {i}: {name} credit") for i, name in enumerate(_II, 1))
_AB = (("everywhere", "(A) Everywhere"), ("montana", "(B) Montana"))
ENTRY_TABLES = {"lines_cit": record(*CIT), "receipts": grid(K, *_AB), "credits_c": grid(CREDITS, ("earned", "(A) Earned this year"), ("available", "(B) Available"), ("applied", "(C) Applied")), "recapture": record(*RECAPTURE),
                "losses": rows(_text("period", "Loss year"), ("loss", "Montana loss"), ("elsewhere", "Applied to other years"), limit=7),
                "carrybacks": rows(_text("period", "Loss year"), ("loss", "Montana loss"), ("elsewhere", "Applied to other years"), limit=3), "waters_edge_80_20": record(*WE),
                "lines_pte": record(*PTE), "lines_pte_tax": record(*PTE_TAX), "receipts_pte": grid(SCHEDULE_I, *_AB), "other_income": grid(ITEMS, *_ELSEWHERE), "additions": _ADJUST, "subtractions": _ADJUST,
                "montana_additions": _ADJUST_MT, "montana_subtractions": _ADJUST_MT, "ptet_owners": rows(_text("owner", "Owner"), ("share", "Share, Schedule K-1 part IV line 14"), limit=20),
                "composite_owners": rows(_text("owner", "Owner"), ("share", "(C) Share of federal income"), ("services", "(D) Guaranteed payments for services"), limit=10),
                "payments_received": rows(_text("payer", "Entity"), ("a", "Mineral royalty withholding"), ("b", "Pass-through withholding"), ("c", "Pass-through entity tax"), limit=4), "flow_through": record(*FLOW),
                "schedule_ii": record(*SCHEDULE_II)}
ENTRY_CAPTIONS = {"lines_cit": "Form CIT pages 3 and 4", "receipts": "Schedule K: receipts factor (multistate)", "credits_c": "Schedule C: tax credits", "recapture": "Schedule C: recapture", "losses": "Schedule NOL: carryforwards, oldest year first",
                  "oldest_loss_expires": "The oldest loss expires after 2025", "carrybacks": "Schedule NOL: carrybacks (amended return)", "waters_edge": "Valid water's edge election (7%)", "waters_edge_80_20": "Schedule WE part II: 80/20 companies",
                  "alternative_tax": "Alternative tax: 0.5% of Montana gross receipts", "alternative_receipts": "Montana gross receipts for the alternative tax", "more_corporations": "Other corporations active in Montana are in this return",
                  "lines_pte": "Form PTE page 1: federal Schedule K", "lines_pte_tax": "Form PTE page 2: payments and penalties", "activity": "Montana activity", "receipts_pte": "Schedule I: receipts factor",
                  "other_income": "Income from other entities and nonapportionable income", "additions": "Adjustments line 1: additions, everywhere", "subtractions": "Adjustments line 2: subtractions, everywhere",
                  "montana_additions": "Adjustments line 3: additions, Montana source", "montana_subtractions": "Adjustments line 4: subtractions, Montana source", "ptet_owners": "Owners in the pass-through entity tax election",
                  "composite_owners": "Schedule IV: composite tax owners", "payments_received": "Flow-through payments part I: received", "flow_through": "Flow-through payments part II: owners' percentages and amounts passed on",
                  "schedule_ii": "Schedule II: credits passed to owners"}
ENTRY_CHOICES = {"activity": ("montana", "none", "multistate")}


def _factor(entered, boxes, minus=()):
    """The receipts schedule with its two totals and the percentage, or None when nothing was entered."""
    if not entered:
        return None
    if set(entered) - {k for k, _ in boxes} or any(set(v) - {"everywhere", "montana"} for v in entered.values()):
        raise refuse('State MT Business', 'n/a', "Montana receipts factor: unknown line or column.", "Montana receipts factor: unknown line or column.")
    out = {}
    for k, _ in boxes:
        for c in ("everywhere", "montana"):
            v = amount(_ST, f"receipts line {k}", str(entered.get(k, {}).get(c) or "0"))
            if (k == "1a" and c == "montana") or (k in dict(_HERE) and c == "everywhere"):
                if v:
                    raise refuse('State MT Business', 'see message', f"Montana receipts line {k} has no {c} box.", f"Montana receipts line {k} has no {c} box.")
                continue
            out[f"{k}_{c}"] = -v if k in minus else v
    t = {c: sum((v for k, v in out.items() if k.endswith("_" + c)), ZERO) for c in ("everywhere", "montana")}
    if t["montana"] < 0:
        raise refuse('State MT Business', 'n/a', "Montana receipts cannot come to less than zero.", "Montana receipts cannot come to less than zero.")
    out.update({"total_everywhere": t["everywhere"], "total_montana": t["montana"], "factor": share(_ST, "receipts factor", t["montana"], t["everywhere"], 6) * 100})
    return out


def _losses(entered, first, limit):
    """Schedule NOL blocks from line `first`: (a) the loss, (b) used in other years, (c) used now, (d) left. Oldest first, up to the limit."""
    out, left = {}, limit
    for i, row in enumerate(entered or (), first):
        loss, used = (amount(_ST, "Schedule NOL", str(row.get(k) or "0")) for k in ("loss", "elsewhere"))
        if used > loss:
            raise refuse('State MT Business', 'n/a', "Montana Schedule NOL: the loss applied to other years cannot be more than the loss.", "Montana Schedule NOL: the loss applied to other years cannot be more than the loss.")
        now = min(loss - used, left)
        left -= now
        out.update({f"{i}a": -loss, f"{i}b": used, f"{i}c": now, f"{i}cb": now, f"{i}d": -(loss - used - now)})
    return out


def _credits(entered, recapture, limit):
    out, names, columns = {}, [k for k, _ in CREDITS], ("earned", "available", "applied")
    if set(entered or {}) - set(names):
        raise refuse('State MT Business', 'n/a', "Montana Schedule C: unknown line.", "Montana Schedule C: unknown line.")
    for k in names:
        v = [amount(_ST, f"Schedule C line {k}", str((entered or {}).get(k, {}).get(c) or "0")) for c in columns]
        if k in _NO_EARNED and v[0]:
            raise refuse('State MT Business', 'see message', f"Montana Schedule C line {k}: that credit is repealed and can only be carried over.", f"Montana Schedule C line {k}: that credit is repealed and can only be carried over.")
        if v[0] > v[1] or v[2] > v[1]:
            raise refuse('State MT Business', 'see message', f"Montana Schedule C line {k}: the credit earned or applied cannot be more than the credit available.", f"Montana Schedule C line {k}: the credit earned or applied cannot be more than the credit available.")
        out.update({f"{k}_{c}": x for c, x in zip(columns, v) if c != "earned" or k not in _NO_EARNED})
    for c in columns:
        out[f"19_{c}"], out[f"21_{c}"] = sum((out.get(f"{i}_{c}", ZERO) for i in range(1, 19)), ZERO), out[f"20_{c}"]
    if out["19_applied"] > limit:
        raise refuse('State MT Business', 'n/a', "Montana nonrefundable credits cannot be more than the tax.", "Montana nonrefundable credits cannot be more than the tax.")
    out.update(read(_ST, recapture, RECAPTURE))
    out["25"] = total(out, S(22, 24))
    out["26_applied"] = out["19_applied"] + out["21_applied"] - out["25"]
    return out


def _deemed(entered):
    w = read(_ST, entered, WE)
    if not any(w.values()):
        return {}
    w["3"] = share(_ST, "Schedule WE line 3", w["1"], w["2"], 6) * 100 if w["1"] else ZERO
    w["5"] = times(w["4"], w["3"] / 100)
    w["7"] = over(w["1"], w["5"] + w["6"])
    w["9"] = w["7"] + w["8"]
    w["10"] = times(w["9"], "0.2")
    return w


def compute_mt_cit(*, lines_cit=None, receipts=None, losses=(), oldest_loss_expires=False, carrybacks=(), credits_c=None, recapture=None, waters_edge=False, waters_edge_80_20=None, alternative_tax=False,
                   alternative_receipts="0", more_corporations=False, reviewed=False):
    require_state_package("MT")
    reviewed_only(_ST, "CIT", reviewed)
    if more_corporations:
        raise refuse('State MT Business', 'n/a', "Montana: a combined return with more than one corporation active in Montana needs Schedule K-Combined, which is not supported.", "Montana: a combined return with more than one corporation active in Montana needs Schedule K-Combined, which is not supported.")
    out, w = read(_ST, lines_cit, CIT, _CIT_NEG), _deemed(waters_edge_80_20)
    if not waters_edge and (w or out["3e"]):
        raise refuse('State MT Business', '3e', "Montana Schedule WE and line 3e are for corporations with a valid water's edge election.", "Montana Schedule WE and line 3e are for corporations with a valid water's edge election.")
    out["2f"] = w.get("10", ZERO)
    if w:
        out["schedule_we"] = w
    out["2"], out["3"] = total(out, ["2" + c for c in "abcdefgh"]), total(out, ["3" + c for c in "abcdefg"])
    out["4"] = out["1"] + out["2"] - out["3"]
    k = _factor(receipts, K, ("10", "11"))
    if k:
        out["schedule_k"], out["5_percent"], out["5"] = k, k["factor"], times(out["4"], k["factor"] / 100)
        out["7"] = out["5"] + out["6"]
    elif out["6"]:
        raise refuse('State MT Business', '6', "Montana line 6: income is allocated only by a multistate corporation; enter Schedule K.", "Montana line 6: income is allocated only by a multistate corporation; enter Schedule K.")
    else:
        out["7"] = out["4"]
    if len(losses or ()) > 7 or len(carrybacks or ()) > 3:
        raise refuse('State MT Business', 'n/a', "Montana Schedule NOL has seven carryforward and three carryback blocks.", "Montana Schedule NOL has seven carryforward and three carryback blocks.")
    income = max(out["7"], ZERO)
    n = _losses(losses, 5, income)
    n["12"] = sum((v for x, v in n.items() if x.endswith("c")), ZERO)
    back = _losses(carrybacks, 13, min(income - n["12"], Decimal(500000)))
    n["16"] = sum((v for x, v in back.items() if x.endswith("c")), ZERO)
    n.update(back)
    n["4"], n["4b"], n["17"], n["18"] = out["7"], out["7"], n["12"], n["12"] + n["16"]
    if losses and not oldest_loss_expires:
        n["5e"], n["5d"] = n["5d"], ZERO
    out["8"], out["9"] = n["18"], out["7"] - n["18"]
    if losses or carrybacks:
        out["schedule_nol"] = n
    gross = amount(_ST, "alternative tax receipts", str(alternative_receipts or "0"))
    if alternative_tax:
        if not 0 < gross <= 100000:
            raise refuse('State MT Business', 'n/a', "Montana alternative tax: Montana gross receipts must be from $1 to $100,000.", "Montana alternative tax: Montana gross receipts must be from $1 to $100,000.")
        out["10"] = times(gross, "0.005")
    elif gross:
        raise refuse('State MT Business', 'n/a', "Montana: mark the alternative tax to use its receipts.", "Montana: mark the alternative tax to use its receipts.")
    else:
        out["10"] = max(times(max(out["9"], ZERO), "0.07" if waters_edge else "0.0675"), Decimal(50))
    out["11"] = out["10"]
    out["12"] = total(out, ["12" + c for c in "abcdef"]) - out["12g"]
    c = _credits(credits_c, recapture, out["11"])
    if any(c.values()):
        out["schedule_c"] = c
    out["13"] = c["26_applied"]
    out["14"] = out["11"] - out["12"] - out["13"]
    if out["15"] > over(ZERO, out["14"]):
        raise refuse('State MT Business', '15', "Montana line 15 cannot be more than the overpayment.", "Montana line 15 cannot be more than the overpayment.")
    out["16"], out["19"] = out["14"] + out["15"], out["19a"] + out["19b"]
    balance = total(out, S(16, 19))
    out["20a"], out["20b"] = max(balance, ZERO), over(ZERO, balance)
    return out


def _adjustments(tables, factor):
    out = {}
    for n, entered in enumerate(tables, 1):
        if len(entered or ()) > 6:
            raise refuse('State MT Business', 'n/a', "Montana Adjustments Schedule has six rows in each part.", "Montana Adjustments Schedule has six rows in each part.")
        sums = dict.fromkeys("abcde", ZERO)
        for i, row in enumerate(entered or (), 1):
            v = {c: amount(_ST, f"adjustments line {n}", str(row.get(c) or "0")) for c in "abcd"}
            v["e"] = sum(v.values(), ZERO)
            code = str(row.get("code") or "").strip().upper()
            out[f"{n}_{i}_code"] = "code:" + code
            if v["e"] and not (code.isascii() and code.isalnum() and len(code) == 2):
                raise refuse('State MT Business', 'n/a', "Montana Adjustments Schedule: every adjustment needs its two-letter code.", "Montana Adjustments Schedule: every adjustment needs its two-letter code.")
            for c in "abcde":
                out[f"{n}_{i}_{c}"] = v[c]
                sums[c] += v[c]
        out.update({f"{n}_{c}": v for c, v in sums.items()})
    for n, source in (("3", "1"), ("4", "2")):
        expected = times(out[source + "_a"], factor / 100)
        if abs(out[n + "_a"] - expected) > 5:               # one rounding a row at most
            raise refuse('State MT Business', 'see message', f"Montana Adjustments Schedule line {n} column A must be line {source} column A times the receipts factor ({expected}).", f"Montana Adjustments Schedule line {n} column A must be line {source} column A times the receipts factor ({expected}).")
    return out


def _flow(received, entered, elected):
    f = {}
    if len(received or ()) > 4:
        raise refuse('State MT Business', 'n/a', "Montana Flow-Through Payments Schedule has four rows.", "Montana Flow-Through Payments Schedule has four rows.")
    for i, row in enumerate(received or (), 1):
        f.update({f"{i}_{c}": amount(_ST, "flow-through payments", str(row.get(c) or "0")) for c in "abc"})
    for c in "abc":
        f["5_" + c] = sum((f.get(f"{i}_{c}", ZERO) for i in range(1, 5)), ZERO)
    e = {k: str((entered or {}).get(k) or "0") for k, _ in FLOW}
    p = {c: Decimal(e["1" + c]) for c in "abc"}
    if min(p.values()) < 0 or (p["a"] and not elected) or (any(f["5_" + c] for c in "abc") and sum(p.values()) != 100):
        raise refuse('State MT Business', 'n/a', "Montana flow-through payments: the owners' percentages must add up to 100, with column A only under a pass-through entity tax election.", "Montana flow-through payments: the owners' percentages must add up to 100, with column A only under a pass-through entity tax election.")
    f.update({"r" + k: amount(_ST, f"flow-through line {k}", e[k]) for k in ("3", "6", "10")})
    for c in "abc":
        f["r1_" + c], f["r2_" + c], f["r5_" + c] = p[c], times(f["5_a"], p[c] / 100), times(f["5_b"], p[c] / 100)
        f["r4_" + c], f["r7_" + c] = f["r2_" + c] - (f["r3"] if c == "c" else 0), f["r5_" + c] - (f["r6"] if c == "c" else 0)
    f["r8_a"] = f["5_c"] if p["a"] else ZERO
    f["r9_b"], f["r9_c"] = (ZERO if p["a"] else times(f["5_c"], p[c] / 100) for c in "bc")
    f["r11_b"], f["r11_c"] = f["r9_b"], f["r9_c"] - f["r10"]
    if min(f["r4_c"], f["r7_c"], f["r11_c"]) < 0:
        raise refuse('State MT Business', 'n/a', "Montana flow-through payments: the amount passed to owners is more than column C.", "Montana flow-through payments: the amount passed to owners is more than column C.")
    for c in "abc":
        f["r12_" + c] = sum((f.get(f"r{n}_{c}", ZERO) for n in (4, 7, 8, 11)), ZERO)
    return f


def _composite(owners, out, adjust, factor):
    q = {"p1": out["14"], "p2": out["4a"], "p3": adjust["1_e"], "p4": adjust["2_e"], "q1": out["20"], "q2": times(out["4a"], factor / 100), "12": ZERO}
    q["p5"], q["q3"] = q["p1"] + q["p3"] - q["p2"] - q["p4"], q["q1"] - q["q2"]
    q["q4"] = min(share(_ST, "composite tax ratio", max(q["q3"], ZERO), q["p5"], 6, limit=False), Decimal("1.000000"))
    for i, row in enumerate(owners, 1):
        c, d = signed(str(row.get("share") or "0")), amount(_ST, "Schedule IV column D", str(row.get("services") or "0"))
        f = over(c, d + 15750)
        g = f * Decimal("0.047") if f <= 21100 else f * Decimal("0.059") - 253      # the booklet's examples multiply the tax before rounding it
        q.update({f"{i}_c": c, f"{i}_d": d, f"{i}_e": Decimal(15750), f"{i}_f": f, f"{i}_g": times(g, 1), f"{i}_h": times(g, q["q4"])})
        q["12"] += q[f"{i}_h"]
    return q


def compute_mt_pte(*, lines_pte=None, activity="montana", receipts_pte=None, other_income=None, additions=(), subtractions=(), montana_additions=(), montana_subtractions=(), ptet_owners=(), composite_owners=(),
                   payments_received=(), flow_through=None, schedule_ii=None, lines_pte_tax=None, reviewed=False):
    require_state_package("MT")
    reviewed_only(_ST, "PTE", reviewed)
    if activity not in ENTRY_CHOICES["activity"] or (activity == "multistate") != bool(receipts_pte):
        raise refuse('State MT Business', 'n/a', "Montana Form PTE: Schedule I belongs to a multistate entity, and a multistate entity needs it.", "Montana Form PTE: Schedule I belongs to a multistate entity, and a multistate entity needs it.")
    out, t = read(_ST, lines_pte, PTE, _PTE_NEG), read(_ST, lines_pte_tax, PTE_TAX)
    out["3"], out["4"] = out["3a"] - out["3b"], out["4a"] + out["4b"]
    out["12"], out["13"] = total(out, S(1, 11)), total(out, ["13" + c for c in "abcde"])
    out["14"] = out["12"] - out["13"]
    k, items = _factor(receipts_pte, SCHEDULE_I), [x for x, _ in ITEMS]
    factor = k["factor"] if k else Decimal(100 if activity == "montana" else 0)
    if set(other_income or {}) - set(items) or any(set(v) - {c for c, _ in _ELSEWHERE} for v in (other_income or {}).values()):
        raise refuse('State MT Business', 'n/a', "Montana Form PTE other income: unknown line or column.", "Montana Form PTE other income: unknown line or column.")
    a, m = {}, {}
    federal = {**{x: out[x] for x in items[:12]}, "12": out["13a"], "13": out["13"] - out["13a"]}
    for x in items:
        got = {c: signed(str((other_income or {}).get(x, {}).get(c) or "0")) for c, _ in _ELSEWHERE}
        e = federal[x] - got["k1"] - got["de"] - got["own"]
        a.update({x + "_a": federal[x], x + "_b": got["k1"], x + "_c": got["de"], x + "_d": got["own"], x + "_e": e, x + "_f": factor, x + "_g": times(e, factor / 100)})
        m.update({x + "_a": got["mt_k1"], x + "_b": got["mt_de"], x + "_c": got["mt_own"], x + "_d": a[x + "_g"]})
        m[x + "_e"] = sum((m[f"{x}_{c}"] for c in "abcd"), ZERO)
    net = lambda s, c: sum((s[f"{x}_{c}"] for x in items[:12]), ZERO) - s["12_" + c] - s["13_" + c]
    a.update({"14_" + c: net(a, c) for c in "abcdeg"})
    a["14_f"] = factor
    m.update({"14_" + c: net(m, c) for c in "abcde"})
    j = _adjustments((additions, subtractions, montana_additions, montana_subtractions), factor)
    out.update({"15": j["1_a"], "16a": j["2_a"], "16b": a["14_b"], "16c": a["14_c"], "16d": a["14_d"]})
    out["16"] = total(out, ("16a", "16b", "16c", "16d"))
    out["17"] = out["14"] + out["15"] - out["16"]
    out["18_percent"], out["18"] = factor, times(out["17"], factor / 100)
    for line, source, column in (("19a", "a", "c"), ("19b", "b", "d"), ("19c", "c", "b")):
        out[line] = m["14_" + source] + j["3_" + column] - j["4_" + column]
    out["19"] = total(out, ("19a", "19b", "19c"))
    out["20"] = out["18"] + out["19"]
    out.update(t)
    out["23"] = out["21"] + out["22"]
    shares = [signed(str(x.get("share") or "0")) for x in ptet_owners or ()]
    out["24"], out["25"] = sum(shares, ZERO), sum((times(max(x, ZERO), "0.059") for x in shares), ZERO)
    f = _flow(payments_received, flow_through, bool(ptet_owners))
    if len(composite_owners or ()) > 10:
        raise refuse('State MT Business', 'n/a', "Montana Schedule IV has ten rows; use the attached statement for more owners.", "Montana Schedule IV has ten rows; use the attached statement for more owners.")
    q = _composite(composite_owners, out, j, factor) if composite_owners else {"12": ZERO}
    out["26"], out["28"], out["29"], out["34"] = f["r12_a"], q["12"], f["r12_b"], f["r12_c"]
    out["27"] = out["25"] - out["23"] - out["26"]
    out["30"] = out["27"] + out["28"] - out["29"]
    out["35"] = out["32"] + out["33"] - out["34"]
    out["37"] = total(out, ("30", "31", "35", "36"))
    out["40"] = out["37"] + out["38"] - out["39"]
    out["43"] = total(out, S(40, 42))
    out["44"], out["45"] = max(out["43"], ZERO), over(ZERO, out["43"])
    if out["46"] > out["45"]:
        raise refuse('State MT Business', '46', "Montana line 46 cannot be more than the overpayment.", "Montana line 46 cannot be more than the overpayment.")
    out["47"] = out["45"] - out["46"]
    if k:
        out["schedule_i"] = k
    if payments_received:
        out["flow_through"] = f
    if other_income or k:
        out["apportionable"], out["montana_source"] = a, m
    if additions or subtractions or montana_additions or montana_subtractions:
        out["adjustments"] = j
    if composite_owners:
        out["schedule_iv"] = q
    c = read(_ST, schedule_ii, SCHEDULE_II)
    if any(c.values()):
        out["schedule_ii"] = c
    return out
