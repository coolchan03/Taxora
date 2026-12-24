"""Arizona 2025 Form 141AZ, fiduciary income tax return, with Schedules A, B and C and the line 15d worksheet.

Sources (pinned in data/az-2025-sources-sha256.json): FORMS_FIDUCIARY_2025_141AZ_f.pdf (ADOR 10584 (25)) and
FORMS_FIDUCIARY_2025_141AZ_i.pdf (2025 instructions).
  7 = federal taxable income (Form 1041), or Schedule A line A6 for a nonresident estate or trust.
  Schedule A: A2 = A1(a)-(g), A4 = A3(a)-(g), A5 = A2 - A4 (federal column), A6 = A2 - A4 (Arizona column).
  Schedule B: B4 = B1 to B3, B10 = B5 to B9, B11 = B4 - B10 (line 8 and C14).
  Schedule C: the adjustment is shared in proportion to the federal distributable net income; C11 = the beneficiaries,
  C12 = the fiduciary, C13 = 100%; C15 = C14 x C11% (line 9), C16 = C14 x C12% (line 10a or 10b).
  11 = 7 + 10a or 7 - 10b; 13 = 11 + 12a + 12b; 15d from the worksheet ((1 + 2) - (3 + 4), not below 0); 15e = 25% of 15d;
  16 = 13 - 14a - 14b - 15e, not below 0; 17 = 2.5% of 16; 20 = 17 - 18 - 19, not below 0; 21c = 21a + 21b;
  25 = 21c to 24; 27 = 25 - 26; 28 balance due or 29 refund; 31 = 29 - 30.
  Rounding (instructions): whole dollars, 50 cents and over rounds up.
Readings: when the percentages in Schedule C column (c) are left out they are each share of DNI over the total, to two
  decimals (as in the instructions' Judy Jones example); the fiduciary's percentage is then 100 less the beneficiaries'.
Refused: unreviewed input, Schedule A on a resident return, percentages that don't add to 100, more DNI shares than the
  total, line 30 above line 29.
Entered, not computed: Schedule B items, lines 12a, 12b, 14a, 14b, 15a-15c, the line 18 credit for taxes paid to another
  state or country and the line 19 entity-level tax credit, payments. Not built: Schedule D (nonresident beneficiaries'
  Arizona source income) and Schedules K-1 and K-1(NR).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "Arizona Form 141AZ"
RATE = Decimal("0.025")
RESIDENCY = ("resident", "nonresident")
ENTRY_CHOICES = {"residency": RESIDENCY}


def _amt(label, v, allow_negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if allow_negative else nonneg(_P, label, v)


def _lines(label, given, allowed, negative=()):
    given = dict(given or {})
    extra = set(given) - set(allowed)
    if extra:
        raise ValueError(f"{_P} {label}: unknown lines {sorted(extra)}.")
    return {k: _amt(f"{label} line {k}", given.get(k), k in negative) for k in allowed}


def _pct(share, total):
    if total <= 0:
        return ZERO
    return (Decimal(100) * share / total).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_az141(*, residency="resident", federal_taxable_income="0", schedule_a=None, schedule_b=None,
                  beneficiaries=(), fiduciary_dni="0", lines=None, ltcg_worksheet=None, credits=None,
                  payments=None, reviewed=False):
    """schedule_a: {"income": [(federal, arizona), ...] up to 7, "deductions": [(federal, arizona), ...] up to 7}.
    schedule_b: lines B1-B3, B5-B7, B9. beneficiaries: [{"dni": amount, "percent": optional}] up to 10 (C1-C10).
    lines: 12a, 12b, 14a, 14b, 15a, 15b, 15c. ltcg_worksheet: worksheet lines 1-4 (line 1 may be negative, line 2
    entered as a positive loss). credits: 18, 19. payments: 21a, 21b, 22, 23, 24, 26, 30.
    """
    require_state_package("AZ")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if residency not in RESIDENCY:
        raise ValueError(f"{_P}: residency must be resident or nonresident.")
    out = {}
    # Schedule A and line 7
    if residency == "nonresident":
        if not schedule_a:
            raise ValueError(f"{_P}: a nonresident estate or trust completes Schedule A for line 7.")
        inc, ded = list(schedule_a.get("income") or ()), list(schedule_a.get("deductions") or ())
        if len(inc) > 7 or len(ded) > 7 or set(schedule_a) - {"income", "deductions"}:
            raise ValueError(f"{_P} Schedule A has seven income and seven deduction lines.")
        a2f = sum((_amt("A1 federal", f, True) for f, _ in inc), ZERO)
        a2a = sum((_amt("A1 Arizona", a, True) for _, a in inc), ZERO)
        a4f = sum((_amt("A3 federal", f) for f, _ in ded), ZERO)
        a4a = sum((_amt("A3 Arizona", a) for _, a in ded), ZERO)
        out.update({"A2_federal": a2f, "A2": a2a, "A4_federal": a4f, "A4": a4a, "A5": a2f - a4f, "A6": a2a - a4a})
        out["7"] = out["A6"]
    else:
        if schedule_a:
            raise ValueError(f"{_P}: resident estates and trusts skip Schedule A.")
        out["7"] = _amt("line 7", federal_taxable_income, True)
    # Schedule B
    b = _lines("Schedule B", schedule_b, ("B1", "B2", "B3", "B5", "B6", "B7", "B9"))
    out.update(b)
    out["B4"] = b["B1"] + b["B2"] + b["B3"]
    out["B10"] = b["B5"] + b["B6"] + b["B7"] + b["B9"]
    out["B11"] = out["8"] = out["C14"] = out["B4"] - out["B10"]
    # Schedule C
    people = [r for r in beneficiaries if any(v not in (None, "", 0, "0") for v in r.values())]
    if len(people) > 10:
        raise ValueError(f"{_P} Schedule C has ten beneficiary lines; total any extra schedule into one line.")
    dni = [_amt("Schedule C column (b)", r.get("dni")) for r in people]
    fid = _amt("Schedule C line C12 column (b)", fiduciary_dni)
    total = sum(dni, ZERO) + fid
    given = [r.get("percent") for r in people]
    if any(p not in (None, "") for p in given):
        if any(p in (None, "") for p in given):
            raise ValueError(f"{_P} Schedule C: give a percentage for every beneficiary or for none.")
        pcts = [Decimal(str(p)) for p in given]
    else:
        pcts = [_pct(x, total) for x in dni]
    c11 = sum(pcts, ZERO)
    if c11 > 100 or any(p < 0 for p in pcts):
        raise ValueError(f"{_P} Schedule C: the percentages must be 0 to 100 in all.")
    c12 = Decimal(100) - c11  # the balance not allocated to the beneficiaries goes to the fiduciary
    for i, (x, p) in enumerate(zip(dni, pcts), 1):
        out[f"C{i}b"], out[f"C{i}c"] = x, p
    out.update({"C11b": sum(dni, ZERO), "C11c": c11, "C12b": fid, "C12c": c12, "C13b": total})
    out["C15"] = out["9"] = whole(out["C14"] * c11 / 100)
    out["C16"] = whole(out["C14"] * c12 / 100)
    out["10a"], out["10b"] = max(out["C16"], ZERO), max(-out["C16"], ZERO)
    out["11"] = out["7"] + out["10a"] - out["10b"]
    # lines 12-17
    ln = _lines("line", lines, ("12a", "12b", "14a", "14b", "15a", "15b", "15c"), negative=("15a", "15b", "15c"))
    out.update(ln)
    out["13"] = out["11"] + ln["12a"] + ln["12b"]
    w = _lines("line 15d worksheet", ltcg_worksheet, ("1", "2", "3", "4"), negative=("1",))
    out.update({"w" + k: v for k, v in w.items()})
    out["w5"] = w["1"] + w["2"] - (w["3"] + w["4"])
    out["15d"] = max(out["w5"], ZERO)
    out["15e"] = whole(out["15d"] * Decimal("0.25"))
    out["16"] = max(out["13"] - ln["14a"] - ln["14b"] - out["15e"], ZERO)
    out["17"] = whole(out["16"] * RATE)
    c = _lines("credit", credits, ("18", "19"))
    out.update(c)
    out["20"] = max(out["17"] - c["18"] - c["19"], ZERO)
    # payments
    pm = _lines("payment", payments, ("21a", "21b", "22", "23", "24", "26", "30"))
    out.update(pm)
    out["21c"] = pm["21a"] + pm["21b"]
    out["25"] = out["21c"] + pm["22"] + pm["23"] + pm["24"]
    out["27"] = out["25"] - pm["26"]
    out["28"] = max(out["20"] - out["27"], ZERO)
    out["29"] = max(out["27"] - out["20"], ZERO)
    if pm["30"] > out["29"]:
        raise ValueError(f"{_P} line 30 cannot be more than the refund on line 29.")
    out["31"] = out["29"] - pm["30"]
    return out
