"""Colorado 2025 Form DR 0105, fiduciary income tax return, with Schedules B, C, D, E and F.

Source (pinned in data/co-2025-sources-sha256.json): DR0105_2025.pdf (DR 0105 (09/03/25), filing guide, line
instructions and the form in one file).
  4 = 2 + 3; 7 = 5 + 6; 8 = 4 - 7; 9 = 8 x the beneficiaries' Schedule B subtotal percentage; 10 = 8 - 9; 11 = 1 + 10;
  12 = 4.4% of line 11 (nonresident and part-year: Schedule E line 8); 14 = 12 + 13; 19 = 15 to 18, not more than 14;
  20 = 14 - 19; 22 = 20 + 21; 43 = 23 to 42; 46 = 22 - 43 + 44 + 45 when 22 is greater; 47 = 43 - 22; 49 = 47 - 48.
  Schedule B: each share of the federal distributable net income over the total; the fiduciary takes the balance.
  Schedule E: 3 = 1 - 2, 4 = line 10, 5 = 3 + 4 (federal and Colorado columns), 6 = Colorado 5 / federal 5,
  7 = 4.4% of line 11, 8 = 7 x 6. Schedule F: 3 = 1 + 2, 4 = 3.47% of federal line 3, 6 = 4 x the Colorado line 3 /
  federal line 3 (nonresident and part-year), 7 = line 12, 8 = 4 (or 6) less 7, not below zero (line 13).
  Schedule C: 7 = 1 to 6; 9 = 7 - 8 in each column; percentage = line 9 column 2 / column 1. Schedule D: column 4 =
  the net adjustment times the resident beneficiary's Schedule B percentage; column 8 = column 6 x the Schedule C
  percentage; column 9 = 4.4% of column 8 (withheld and paid on Form 104BEP).
  Round all amounts to the nearest dollar (form).
Readings: Schedule B percentages, when left out, are each share over the total to two decimals; the Schedule E and F
  ratios are kept to four decimals of a percent; a negative line 11 gives no normal tax; a ratio is zero when the
  federal amount is zero or less.
Refused: unreviewed input, Schedule E on a resident return, percentages above 100 in all, line 48 above line 47.
Entered, not computed: lines 2, 3, 5, 6, Schedule F line 1, the credits on lines 15-18 and 21 and the payments and
  credits on lines 23-42, penalty and interest. Not built: Schedule G line detail, printing and a screen.
  Schedules C and D readings: the Schedule C percentage to two decimals (as Schedule B), between 0 and 100; the net
  adjustment that Schedule D shares is page 1 line 8 (the instructions still say "line 6", an older numbering).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "Colorado DR 0105"
RATE = Decimal("0.044")
AMT_RATE = Decimal("0.0347")
RESIDENCY = ("resident", "part-year", "nonresident")
ENTRY_CHOICES = {"residency": RESIDENCY}
REFUNDABLE = tuple(str(n) for n in range(23, 43))


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def _lines(label, given, allowed, negative=()):
    given = dict(given or {})
    extra = set(given) - set(allowed)
    if extra:
        raise ValueError(f"{_P} {label}: unknown lines {sorted(extra)}.")
    return {k: _amt(f"{label} line {k}", given.get(k), k in negative) for k in allowed}


def _share(top, bottom, places="0.01"):
    if bottom <= 0:
        return ZERO
    return (Decimal(100) * top / bottom).quantize(Decimal(places), rounding=ROUND_HALF_UP)


C_LINES = ("1", "2", "3", "4", "5", "6", "8")


def schedules_c_d(*, schedule_c, net_adjustment, residents=(), nonresidents=()):
    """Schedules C and D. schedule_c: lines 1-6 and 8 (expenses) as (federal, Colorado). net_adjustment: page 1 line 8.
    residents: (federal fiduciary income, Schedule B percentage) for each resident beneficiary (columns 2 and 3).
    nonresidents: each nonresident beneficiary's share of federal distributable net income (column 6).
    """
    require_state_package("CO")
    out = {}
    c = dict(schedule_c)
    extra = set(c) - set(C_LINES)
    if extra:
        raise ValueError(f"{_P} Schedule C: unknown lines {sorted(extra)}.")
    for k in C_LINES:
        fed, co = c.get(k, (0, 0))
        out[f"C{k}_1"] = _amt(f"Schedule C line {k} column 1", fed, k != "8")
        out[f"C{k}_2"] = _amt(f"Schedule C line {k} column 2", co, k != "8")
    for col in ("1", "2"):
        out[f"C7_{col}"] = sum((out[f"C{k}_{col}"] for k in ("1", "2", "3", "4", "5", "6")), ZERO)
        out[f"C9_{col}"] = out[f"C7_{col}"] - out[f"C8_{col}"]
    out["C_percent"] = min(max(_share(out["C9_2"], out["C9_1"]), ZERO), Decimal(100))
    adj = _amt("net adjustment (page 1 line 8)", net_adjustment, True)
    for i, (income, pct) in enumerate(residents, 1):
        p = _amt(f"Schedule D resident {i} percentage", pct)
        if p > 100:
            raise ValueError(f"{_P} Schedule D: a percentage can't be above 100.")
        out[f"D2_{i}"] = _amt(f"Schedule D resident {i} income", income, True)
        out[f"D3_{i}"], out[f"D4_{i}"] = p, whole(adj * p / 100)
    for i, dni in enumerate(nonresidents, 1):
        out[f"D6_{i}"] = _amt(f"Schedule D nonresident {i} distributable net income", dni, True)
        out[f"D7_{i}"] = out["C_percent"]
        out[f"D8_{i}"] = whole(out[f"D6_{i}"] * out["C_percent"] / 100)
        out[f"D9_{i}"] = whole(max(out[f"D8_{i}"], ZERO) * RATE)
    return out


def compute_co105(*, residency="resident", federal_taxable_income="0", modifications=None, beneficiaries=(),
                  fiduciary_dni="0", schedule_e=None, schedule_f=None, credits=None, payments=None, reviewed=False):
    """modifications: lines 2, 3, 5, 6. beneficiaries: [{"dni": amount, "percent": optional}] (Schedule B lines a-j).
    schedule_e: {"income": (federal, colorado), "deductions": (federal, colorado)}.
    schedule_f: {"1": federal alternative taxable income (signed), "1_colorado": Colorado column (signed)}.
    credits: lines 15, 16, 17, 18, 21. payments: lines 23-42, 44, 45, 48.
    """
    require_state_package("CO")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if residency not in RESIDENCY:
        raise ValueError(f"{_P}: residency must be one of " + ", ".join(RESIDENCY) + ".")
    resident = residency == "resident"
    if resident and schedule_e:
        raise ValueError(f"{_P}: Schedule E is for part-year and nonresident estates and trusts.")
    if not resident and not schedule_e:
        raise ValueError(f"{_P}: a part-year or nonresident estate or trust completes Schedule E.")
    out = {"1": _amt("line 1", federal_taxable_income, True)}
    m = _lines("modification", modifications, ("2", "3", "5", "6"))
    out.update(m)
    out["4"], out["7"] = m["2"] + m["3"], m["5"] + m["6"]
    out["8"] = out["4"] - out["7"]
    # Schedule B
    people = [r for r in beneficiaries if any(v not in (None, "", 0, "0") for v in r.values())]
    if len(people) > 10:
        raise ValueError(f"{_P} Schedule B has lines (a) through (j).")
    dni = [_amt("Schedule B amount", r.get("dni")) for r in people]
    fid = _amt("Schedule B fiduciary amount", fiduciary_dni)
    total = sum(dni, ZERO) + fid
    given = [r.get("percent") for r in people]
    if any(p not in (None, "") for p in given):
        if any(p in (None, "") for p in given):
            raise ValueError(f"{_P} Schedule B: give a percentage for every beneficiary or for none.")
        pcts = [Decimal(str(p)) for p in given]
    else:
        pcts = [_share(x, total) for x in dni]
    sub = sum(pcts, ZERO)
    if sub > 100 or any(p < 0 for p in pcts):
        raise ValueError(f"{_P} Schedule B: the percentages must be 0 to 100 in all.")
    for i, (x, p) in enumerate(zip(dni, pcts)):
        out[f"B{'abcdefghij'[i]}_amount"], out[f"B{'abcdefghij'[i]}_percent"] = x, p
    out.update({"B_subtotal_amount": sum(dni, ZERO), "B_subtotal_percent": sub,
                "B_fiduciary_amount": fid, "B_fiduciary_percent": Decimal(100) - sub})
    out["9"] = whole(out["8"] * sub / 100)
    out["10"] = out["8"] - out["9"]
    out["11"] = out["1"] + out["10"]
    tentative = whole(max(out["11"], ZERO) * RATE)
    # Schedule E
    if resident:
        out["12"] = tentative
        ratio = None
    else:
        e = dict(schedule_e)
        if set(e) - {"income", "deductions"}:
            raise ValueError(f"{_P} Schedule E takes income and deductions (federal, Colorado).")
        (i_f, i_c), (d_f, d_c) = e.get("income", (0, 0)), e.get("deductions", (0, 0))
        out["E1"], out["E1_co"] = _amt("Schedule E line 1", i_f, True), _amt("Schedule E line 1 Colorado", i_c, True)
        out["E2"], out["E2_co"] = _amt("Schedule E line 2", d_f), _amt("Schedule E line 2 Colorado", d_c)
        out["E3"], out["E3_co"] = out["E1"] - out["E2"], out["E1_co"] - out["E2_co"]
        out["E4"] = out["E4_co"] = out["10"]
        out["E5"], out["E5_co"] = out["E3"] + out["E4"], out["E3_co"] + out["E4_co"]
        ratio = out["E6"] = max(_share(out["E5_co"], out["E5"], "0.0001"), ZERO)
        out["E7"] = tentative
        out["12"] = out["E8"] = whole(tentative * ratio / 100)
    # Schedule F
    if schedule_f:
        f = dict(schedule_f)
        if set(f) - {"1", "1_colorado"}:
            raise ValueError(f"{_P} Schedule F takes line 1 (federal) and 1_colorado.")
        out["F1"] = _amt("Schedule F line 1", f.get("1"), True)
        out["F2"] = out["10"]
        out["F3"] = out["F1"] + out["F2"]
        out["F4"] = whole(max(out["F3"], ZERO) * AMT_RATE)
        amt = out["F4"]
        if not resident:
            out["F1_co"] = _amt("Schedule F line 1 Colorado", f.get("1_colorado"), True)
            out["F3_co"] = out["F1_co"] + out["F2"]
            out["F5"] = max(_share(out["F3_co"], out["F3"], "0.0001"), ZERO)
            amt = out["F6"] = whole(out["F4"] * out["F5"] / 100)
        out["F7"] = out["12"]
        out["13"] = out["F8"] = max(amt - out["F7"], ZERO)
    else:
        out["13"] = ZERO
    out["14"] = out["12"] + out["13"]
    c = _lines("credit", credits, ("15", "16", "17", "18", "21"))
    out.update(c)
    out["19"] = min(c["15"] + c["16"] + c["17"] + c["18"], out["14"])
    out["20"] = out["14"] - out["19"]
    out["22"] = out["20"] + c["21"]
    pm = _lines("payment", payments, REFUNDABLE + ("44", "45", "48"))
    out.update(pm)
    out["43"] = sum((pm[k] for k in REFUNDABLE), ZERO)
    if out["22"] > out["43"]:
        out["46"] = out["22"] - out["43"] + pm["44"] + pm["45"]
        out["47"] = ZERO
    else:
        out["46"], out["47"] = ZERO, out["43"] - out["22"]
    if pm["48"] > out["47"]:
        raise ValueError(f"{_P} line 48 cannot be more than the overpayment on line 47.")
    out["49"] = out["47"] - pm["48"]
    return out
