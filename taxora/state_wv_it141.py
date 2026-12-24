"""West Virginia 2025 Form IT-141, fiduciary income tax return, with Schedules B, NR and SB.

Sources (pinned in data/wv-2025-sources-sha256.json): it141.2025.pdf (form and schedules) and it141.instructions.2025.pdf
(2025 instructions, with the rate schedule for resident and nonresident estates and trusts).
  Schedule B: 6 = 1 to 5, 11 = 7 to 10 (column II, the share allocable to the estate or trust), 12 = 6 - 11; line 8
  (West Virginia exemption) is printed as $600 in column I; line 3 adds back the federal exemption.
  Page 1: 2 = Schedule B line 6 column II; 3 = line 11 column II; 4 = 1 + 2 - 3; 5 = the rate schedule (resident) or
  Schedule NR line 27 (nonresident); 7 = 5 - 6; 8 = Schedule SB column F total (not negative); 9 = column H total
  (column F x 4.82% for each nonresident beneficiary without an NRW-4); 10 = 7 + 9; 16 = 11 to 14 - 15;
  17 = 10 - 16; 18 = 16 - 10; 20 = 18 - 19.
  Rate schedule: under $10,000, 2.22%; $222 + 2.96% over $10,000; $666 + 3.33% over $25,000; $1,165.50 + 4.44% over
  $40,000; $2,053.50 + 4.82% over $60,000.
  Schedule NR: 9 = 1 to 8, 16 = 10 to 15B, 17 = 9 - 16 (columns I and II); 18 column II = column I x (17 II / 17 I);
  21 column II = column I; 22 = 18 to 21; 23 = 17 - 22; 25 = tax on line 24 (page 1 line 4); 26 = 23 II / 23 I to four
  decimal places, not over 1, and 0 when 23 I is zero or less; 27 = 25 x 26.
Readings: amounts are whole dollars (as on Form IT-140); Schedule B column II, when left out, equals column I (no
  distributions); the line 18 allocation percentage is not rounded before it is applied.
Refused: unreviewed input, Schedule NR on a resident return, a nonresident return without Schedule NR, line 19 above
  line 18, unknown lines. Entered, not computed: Schedule B items, Schedule NR column II items, the Tax Credit Recap
  Schedule total (line 6), Schedule SB column F amounts, payments.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "West Virginia IT-141"
RESIDENCY = ("resident", "nonresident")
ENTRY_CHOICES = {"residency": RESIDENCY}
WITHHOLDING_RATE = Decimal("0.0482")
SCHEDULE = ((10000, Decimal(0), Decimal("0.0222"), 0), (25000, Decimal(222), Decimal("0.0296"), 10000),
            (40000, Decimal(666), Decimal("0.0333"), 25000), (60000, Decimal("1165.50"), Decimal("0.0444"), 40000),
            (None, Decimal("2053.50"), Decimal("0.0482"), 60000))
B_LINES = ("1", "2", "3", "4", "5", "7", "8", "9", "10")
NR_LINES = ("1", "2", "3", "4", "5", "6", "7", "8", "10", "11", "12", "13", "14", "15A", "15B", "18", "19", "20", "21")
NR_SIGNED = ("3", "4", "5", "6", "7", "8")


def tax(amount):
    require_state_package("WV")
    a = max(Decimal(amount), ZERO)
    for below, base, rate, over in SCHEDULE:
        if below is None or a < below:
            return whole(base + rate * (a - over))


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def compute_it141(*, residency="resident", federal_taxable_income="0", schedule_b=None, schedule_nr=None,
                  credits="0", beneficiaries=(), payments=None, reviewed=False):
    """schedule_b: {line: (column I, column II)} or {line: amount} for lines 1-5 and 7-10 (column II defaults to column I;
    line 8 column I defaults to 600). schedule_nr: {line: (column I, column II)} for lines 1-8, 10-15B, 18-21 (18 and 21
    take column I only). beneficiaries: Schedule SB rows {"resident": bool, "nrw4": bool, "income": column F}.
    payments: 11, 12, 13, 14, 15, 19.
    """
    require_state_package("WV")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if residency not in RESIDENCY:
        raise ValueError(f"{_P}: residency must be resident or nonresident.")
    out = {"1": _amt("line 1", federal_taxable_income, True)}
    # Schedule B
    b = dict(schedule_b or {})
    if set(b) - set(B_LINES):
        raise ValueError(f"{_P} Schedule B: unknown lines {sorted(set(b) - set(B_LINES))}.")
    for ln in B_LINES:
        v = b.get(ln, (600, None) if ln == "8" else (0, None))
        i, ii = (tuple(v) + (None,))[:2] if isinstance(v, (tuple, list)) else (v, None)
        out[f"B{ln}_I"] = _amt(f"Schedule B line {ln} column I", i)
        out[f"B{ln}_II"] = out[f"B{ln}_I"] if ii in (None, "") else _amt(f"Schedule B line {ln} column II", ii)
    for col in ("I", "II"):
        out[f"B6_{col}"] = sum((out[f"B{n}_{col}"] for n in "12345"), ZERO)
        out[f"B11_{col}"] = sum((out[f"B{n}_{col}"] for n in ("7", "8", "9", "10")), ZERO)
        out[f"B12_{col}"] = out[f"B6_{col}"] - out[f"B11_{col}"]
    out["2"], out["3"] = out["B6_II"], out["B11_II"]
    out["4"] = out["1"] + out["2"] - out["3"]
    # tax
    if residency == "resident":
        if schedule_nr:
            raise ValueError(f"{_P}: Schedule NR is for nonresident estates and trusts.")
        out["5"] = tax(out["4"])
    else:
        if not schedule_nr:
            raise ValueError(f"{_P}: a nonresident estate or trust completes Schedule NR.")
        nr = dict(schedule_nr)
        if set(nr) - set(NR_LINES):
            raise ValueError(f"{_P} Schedule NR: unknown lines {sorted(set(nr) - set(NR_LINES))}.")
        for ln in NR_LINES:
            v = nr.get(ln, (0, 0))
            i, ii = (tuple(v) + (None,))[:2] if isinstance(v, (tuple, list)) else (v, None)
            out[f"NR{ln}_I"] = _amt(f"Schedule NR line {ln} column I", i, ln in NR_SIGNED)
            if ln not in ("18", "21"):
                out[f"NR{ln}_II"] = _amt(f"Schedule NR line {ln} column II", ii or 0, ln in NR_SIGNED)
        for col in ("I", "II"):
            out[f"NR9_{col}"] = sum((out[f"NR{n}_{col}"] for n in ("1", "2", "3", "4", "5", "6", "7", "8")), ZERO)
            out[f"NR16_{col}"] = sum((out[f"NR{n}_{col}"] for n in ("10", "11", "12", "13", "14", "15A", "15B")), ZERO)
            out[f"NR17_{col}"] = out[f"NR9_{col}"] - out[f"NR16_{col}"]
        share = out["NR17_II"] / out["NR17_I"] if out["NR17_I"] else ZERO
        out["NR18_II"] = whole(out["NR18_I"] * share)
        out["NR21_II"] = out["NR21_I"]
        for col in ("I", "II"):
            out[f"NR22_{col}"] = sum((out[f"NR{n}_{col}"] for n in ("18", "19", "20", "21")), ZERO)
            out[f"NR23_{col}"] = out[f"NR17_{col}"] - out[f"NR22_{col}"]
        out["NR24"] = out["4"]
        out["NR25"] = tax(out["4"])
        if out["NR23_I"] <= 0:
            ratio = ZERO
        else:
            ratio = min(max(out["NR23_II"] / out["NR23_I"], ZERO), Decimal(1)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        out["NR26"] = ratio
        out["NR27"] = out["5"] = whole(out["NR25"] * ratio)
    out["6"] = _amt("line 6 credits", credits)
    out["7"] = max(out["5"] - out["6"], ZERO)
    # Schedule SB
    f_total = h_total = ZERO
    for i, r in enumerate(beneficiaries, 1):
        if r.get("resident") or r.get("nrw4"):
            continue
        f = _amt(f"Schedule SB row {i} column F", r.get("income"), True)
        h = whole(max(f, ZERO) * WITHHOLDING_RATE)
        out[f"SB{i}_F"], out[f"SB{i}_H"] = f, h
        f_total += f
        h_total += h
    out["8"], out["9"] = max(f_total, ZERO), h_total
    out["10"] = out["7"] + out["9"]
    pm = dict(payments or {})
    if set(pm) - {"11", "12", "13", "14", "15", "19"}:
        raise ValueError(f"{_P}: unknown payment lines {sorted(set(pm) - {'11', '12', '13', '14', '15', '19'})}.")
    for k in ("11", "12", "13", "14", "15", "19"):
        out[k] = _amt(f"line {k}", pm.get(k))
    out["16"] = out["11"] + out["12"] + out["13"] + out["14"] - out["15"]
    out["17"] = max(out["10"] - out["16"], ZERO)
    out["18"] = max(out["16"] - out["10"], ZERO)
    if out["19"] > out["18"]:
        raise ValueError(f"{_P} line 19 cannot be more than the overpayment on line 18.")
    out["20"] = out["18"] - out["19"]
    return out
