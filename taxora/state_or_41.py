"""Oregon 2025 Form OR-41, fiduciary income tax return: lines 1-27 and Schedules 1 and 2.

Sources (pinned in data/or-2025-sources-sha256.json): form-or-41_101-041_2025.pdf (Form OR-41, 150-101-041, Rev.
07-16-25, with the 2025 rate schedule on page 3) and form-or-41-instr_101-041-1_2025.pdf (instructions, Rev. 10-15-25).
  Schedule 1: 4 = A1 + A3 (revised DNI, page 1 line 1); 5 = B2 + B3; 7 = 5 - 6 (page 1 line 4).
  Schedule 2: 8 = federal tax (Form 1041 line 24 less Schedule G lines 6 and 7) limited by federal taxable income
  (Schedule 1 line 2): $8,500 under $125,000, then $6,800, $5,100, $3,400, $1,700 by $5,000 steps, $0 from $145,000;
  a nonresident fills Schedules 1 and 2 with Oregon-source items and apportions line 8 by Schedule 1
  line 7 Oregon-source over all-source. 12 = 8 to 11; 18 = 13 to 17;
  19 = the difference, an addition when 18 is more, a subtraction when 12 is more (page 1 line 5).
  Page 1: 2b = 2 + 2a; 3 = 2b / 1 to four decimal places of a percent, not over 100; 5a = 5 x 3 (limited as the
  instructions say when a limit is given); 5b = 5 - 5a; 6 = 2 +/- 5a; 7 = 4 +/- 5b.
  8 rate schedule: 4.75% to $4,400; $209 + 6.75% to $11,100; $661 + 8.75% to $125,000; $10,627 + 9.9% above.
  11 = 8 + 9 + 10; 13 = 11 - 12, not below 0; 15 = 13 - 14, not below 0; 21 = 16 to 20; 22/23 = the difference;
  26 = 22 + 24 + 25; 27 = 23 - 24 - 25.
Readings: amounts are whole dollars; a nonresident's line 8 limit uses the federal taxable income it reported; a negative line 7 has no tax; the line 5a limit (the taxable distribution for a
  subtraction, the instructions' calculation for an addition) is entered, not figured; when penalty and interest are more
  than the overpayment, line 27 is zero and the rest is added to line 26.
Refused: unreviewed input, a part-year trust (Schedule OR-SCH-P isn't built), a line 3 percentage over 100%, unknown
  lines. Entered, not computed: Schedule 1 lines 1-3 and 6, Schedule 2 lines 9-11 and 13-17, lines 9 and 10 (reduced
  rates, tax adjustments), Schedule OR-ASC-FID credits (12, 14, 20), payments and the kicker (16-19), penalty and interest.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "Oregon OR-41"
RESIDENCY = ("resident", "nonresident", "part-year")
ENTRY_CHOICES = {"residency": RESIDENCY}
SCHEDULE = ((4400, Decimal(0), Decimal("0.0475"), 0), (11100, Decimal(209), Decimal("0.0675"), 4400),
            (125000, Decimal(661), Decimal("0.0875"), 11100), (None, Decimal(10627), Decimal("0.099"), 125000))
SUBTRACTION_CAP = ((125000, 8500), (130000, 6800), (135000, 5100), (140000, 3400), (145000, 1700))


def tax(amount):
    require_state_package("OR")
    a = max(Decimal(amount), ZERO)
    for top, base, rate, over in SCHEDULE:
        if top is None or a <= top:
            return whole(base + rate * (a - over))


def federal_tax_cap(federal_taxable_income):
    require_state_package("OR")
    fti = Decimal(federal_taxable_income)
    for below, cap in SUBTRACTION_CAP:
        if fti < below:
            return Decimal(cap)
    return ZERO


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def _lines(label, given, allowed, negative=()):
    given = dict(given or {})
    extra = set(given) - set(allowed)
    if extra:
        raise ValueError(f"{_P} {label}: unknown lines {sorted(extra)}.")
    return {k: _amt(f"{label} line {k}", given.get(k), k in negative) for k in allowed}


def compute_or41(*, residency="resident", schedule1=None, all_source_line7=None, federal_taxable_income=None,
                 federal_tax="0", schedule2=None,
                 distribution=None, line5a_limit=None, taxes=None, credits=None, payments=None, reviewed=False):
    """schedule1: A1 (DNI), B2 (Form 1041 line 23), A3/B3 (other changes), B6 (changes distributed); all signed.
    A nonresident enters Schedule 1 from its Oregon-source (pro forma) Form 1041 and gives all_source_line7 (Schedule 1
    line 7 from all-source items) and federal_taxable_income (the Form 1041 line 23 it filed, for the subtraction
    limit). federal_tax: Form 1041 line 24 less Schedule G lines 6 and 7. schedule2: lines 9, 10, 11, 13-17. distribution: page 1 lines 2 and 2a.
    taxes: 9, 10. credits: 12, 14. payments: 16-20, 24, 25.
    """
    require_state_package("OR")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if residency not in RESIDENCY:
        raise ValueError(f"{_P}: residency must be one of " + ", ".join(RESIDENCY) + ".")
    if residency == "part-year":
        raise ValueError(f"{_P}: a part-year trust figures its tax on Schedule OR-SCH-P, which isn't built.")
    out = {}
    s1 = _lines("Schedule 1", schedule1, ("A1", "B2", "A3", "B3", "B6"), negative=("A1", "B2", "A3", "B3", "B6"))
    out.update({"S1_" + k: v for k, v in s1.items()})
    out["S1_A4"] = out["1"] = s1["A1"] + s1["A3"]
    out["S1_B5"] = s1["B2"] + s1["B3"]
    out["S1_B7"] = out["4"] = out["S1_B5"] - s1["B6"]
    # Schedule 2
    if residency == "nonresident":
        if all_source_line7 in (None, "") or federal_taxable_income in (None, ""):
            raise ValueError(f"{_P}: a nonresident gives all_source_line7 and federal_taxable_income.")
        fti = _amt("federal taxable income", federal_taxable_income, True)
        sub = min(_amt("federal tax", federal_tax), federal_tax_cap(fti))
        a, b = out["S1_B7"], _amt("all-source Schedule 1 line 7", all_source_line7, True)
        sub = whole(sub * min(max(a / b, ZERO), Decimal(1))) if b > 0 else ZERO
        out["S2_8_ratio"] = (a, b)
    else:
        if all_source_line7 not in (None, "") or federal_taxable_income not in (None, ""):
            raise ValueError(f"{_P}: all_source_line7 and federal_taxable_income are for nonresident estates and trusts.")
        sub = min(_amt("federal tax", federal_tax), federal_tax_cap(s1["B2"]))
    s2 = _lines("Schedule 2", schedule2, ("9", "10", "11", "13", "14", "15", "16", "17"))
    out["S2_8"] = sub
    out.update({"S2_" + k: v for k, v in s2.items()})
    out["S2_12"] = sub + s2["9"] + s2["10"] + s2["11"]
    out["S2_18"] = s2["13"] + s2["14"] + s2["15"] + s2["16"] + s2["17"]
    net = out["S2_18"] - out["S2_12"]          # positive: addition
    out["S2_19"] = out["5"] = abs(net)
    out["5_kind"] = "added" if net > 0 else "subtracted" if net < 0 else "none"
    # page 1
    d = _lines("distribution", distribution, ("2", "2a"))
    out["2"], out["2a"] = d["2"], d["2a"]
    out["2b"] = d["2"] + d["2a"]
    if out["2b"] and out["1"] <= 0:
        raise ValueError(f"{_P} line 3: a distribution needs a positive revised DNI on line 1.")
    pct = (Decimal(100) * out["2b"] / out["1"]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP) if out["2b"] else ZERO
    if pct > 100:
        raise ValueError(f"{_P} line 3 can't be more than 100 percent.")
    out["3"] = pct
    share = whole(out["5"] * pct / 100)
    if line5a_limit not in (None, ""):
        share = min(share, _amt("line 5a limit", line5a_limit))
    out["5a"] = share
    out["5b"] = out["5"] - share
    sign = 1 if out["5_kind"] == "added" else -1
    out["6"] = out["2"] + sign * out["5a"]
    out["7"] = out["4"] + sign * out["5b"]
    out["8"] = tax(out["7"])
    t = _lines("tax", taxes, ("9", "10"))
    out.update(t)
    out["11"] = out["8"] + t["9"] + t["10"]
    c = _lines("credit", credits, ("12", "14"))
    out.update(c)
    out["13"] = max(out["11"] - c["12"], ZERO)
    out["15"] = max(out["13"] - c["14"], ZERO)
    pm = _lines("payment", payments, ("16", "17", "18", "19", "20", "24", "25"))
    out.update(pm)
    out["21"] = sum((pm[k] for k in ("16", "17", "18", "19", "20")), ZERO)
    out["22"] = max(out["15"] - out["21"], ZERO)
    out["23"] = max(out["21"] - out["15"], ZERO)
    left = out["23"] - pm["24"] - pm["25"]
    out["27"] = max(left, ZERO)
    out["26"] = out["22"] + (pm["24"] + pm["25"] if out["22"] else max(-left, ZERO))
    return out
