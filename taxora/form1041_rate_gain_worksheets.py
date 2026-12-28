"""Schedule D (Form 1041) 2025 Unrecaptured Section 1250 Gain Worksheet (line 18b) and 28% Rate
Gain Worksheet (line 18c).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
  i1041sd--2025.pdf: "Unrecaptured Section 1250 Gain Worksheet--Line 18b" (lines 1-18) and
    "28% Rate Gain Worksheet--Line 18c" (lines 1-7), with the line 14 rule (lines 1-4 of the
    28% worksheet when there is a section 1202 or collectibles gain).
  f1041sd--2025.pdf Schedule D lines 18b and 18c.

Conventions: losses are entered as positive magnitudes (the form's parentheses), except
28% worksheet line 1 and the signed line 3/4 items, which are entered as signed amounts.

Refused (ValueError), never estimated:
  - any missing entry (enter 0.00 when none) or an unreviewed input set;
  - a negative magnitude where the form gives a loss or a positive amount;
  - line 12 installment and other-disposition amounts and partnership line 10 amounts are caller
    inputs and are not recomputed here (Form 6252 and the partnership detail are not built).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")

UNREC_REQUIRED = ("1", "2", "4", "5", "8", "10", "11", "12", "14", "15", "16", "gain_4797_7")
RATE28_REQUIRED = ("1", "2", "3", "4", "5", "6")
RATE28_SIGNED = ("1", "3", "4")


def _amt(label, value, *, signed=False):
    if value is None:
        raise refuse('Form 1041', 'n/a', f"Missing Schedule D (Form 1041) worksheet entry: {label}.", f"Missing Schedule D (Form 1041) worksheet entry: {label}.")
    amount = money(value if isinstance(value, str) else str(value))
    if not signed and amount < 0:
        raise refuse('Form 1041', 'n/a', f"Schedule D (Form 1041) worksheet {label} can't be negative.", f"Schedule D (Form 1041) worksheet {label} can't be negative.")
    return amount


def _q(v):
    return v.quantize(CENT, rounding=ROUND_HALF_UP)


def rate_28_gain(*, entries, reviewed):
    """28% Rate Gain Worksheet lines 1-7 (line 18c). Returns lines 1-7 and the line 7 amount.

    line 1: collectibles gain (loss) from Form 8949 Part II (signed)
    line 2: section 1202 exclusion amounts (positive; the 50%, 60% and 75% fractions as stated)
    line 3: collectibles gain (loss) from Form 4684, 6252, 6781 Part II, 8824 (signed)
    line 4: collectibles gain reported on 1099-DIV 2d, 2439 1d and K-1s (positive)
    line 5: long-term capital loss carryovers, Schedule D line 15 and K-1 box 11 code D (loss)
    line 6: Schedule D line 7 loss (loss; zero when a gain)
    """
    if reviewed is not True:
        raise refuse('Form 1041', 'n/a', "The 28% Rate Gain Worksheet requires an explicitly reviewed input set.", "The 28% Rate Gain Worksheet requires an explicitly reviewed input set.")
    v = {}
    for k in RATE28_REQUIRED:
        v[k] = _amt(f"28% line {k}", entries.get(k), signed=k in RATE28_SIGNED)
    total = v["1"] + v["2"] + v["3"] + v["4"] - v["5"] - v["6"]
    line7 = _q(max(total, ZERO))
    return {"1": v["1"], "2": v["2"], "3": v["3"], "4": v["4"], "5": v["5"], "6": v["6"],
            "sum_1_4": _q(v["1"] + v["2"] + v["3"] + v["4"]), "7": line7}


def unrecaptured_1250(*, entries, reviewed):
    """Unrecaptured Section 1250 Gain Worksheet lines 1-18 (line 18b).

    entries keys (line numbers as the worksheet; "gain_4797_7" is Form 4797 line 7 gain):
      "1" section 1250 property amount (Form 4797 line 22/24, the smaller), "2" line 26g,
      "4" installment amounts (6252), "5" K-1 unrecaptured amounts, "8" Form 4797 line 8,
      "10" partnership amounts, "11" K-1/1099-DIV/2439 amounts, "12" other dispositions,
      "14" lines 1-4 of the 28% worksheet (zero when there is no 1202 or collectibles gain),
      "15" Schedule D line 7 loss (magnitude), "16" long-term carryover loss (magnitude),
      "gain_4797_7" Form 4797 line 7 gain.
    """
    if reviewed is not True:
        raise refuse('Form 1041', 'n/a', "The Unrecaptured Section 1250 worksheet requires an explicitly reviewed "
                         "input set.", "The Unrecaptured Section 1250 worksheet requires an explicitly reviewed "
                         "input set.")
    missing = [k for k in UNREC_REQUIRED if entries.get(k) is None]
    if missing:
        raise refuse('Form 1041', 'n/a', f"Missing Unrecaptured Section 1250 worksheet entries: {missing}.", f"Missing Unrecaptured Section 1250 worksheet entries: {missing}.")
    v = {k: _amt(f"line {k}", entries[k]) for k in UNREC_REQUIRED}
    l3 = v["1"] - v["2"]
    if l3 < ZERO:
        raise refuse('Form 1041', '2', "Unrecaptured Section 1250 line 2 can't be more than line 1.", "Unrecaptured Section 1250 line 2 can't be more than line 1.")
    l6 = l3 + v["4"] + v["5"]
    l7 = min(l6, v["gain_4797_7"])
    l9 = max(l7 - v["8"], ZERO)
    l13 = l9 + v["10"] + v["11"] + v["12"]
    l17 = max(v["15"] + v["16"] - v["14"], ZERO)
    l18 = max(l13 - l17, ZERO)
    return {"3": l3, "6": l6, "7": l7, "9": l9, "13": l13, "17": l17, "18": _q(l18)}
