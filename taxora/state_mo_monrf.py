"""Missouri 2025 Form MO-NRF, nonresident fiduciary form (Parts 1-5, for a nonresident estate or trust).

Source (pinned in data/mo-2025-sources-sha256.json): MO-NRF_2025.pdf (the form with its instructions printed on it).
  Part 1 (federal and Missouri columns): 4 = 4S + 4L; 9 = 1 to 8; 16 = 10 to 15; 17 = 9 - 16; 23 = 17 to 22, federal
  column (federal distributable net income); 24 = 17 to 22, Missouri column (Missouri source distributable net income).
  Part 2: 3 = 1 + 2 (the Missouri source fiduciary adjustment).
  Part 3: 1 = Form 5802 Part 2 line 5b; 2 = Part 1 line 24 / line 23, rounded to a whole percent, not over 100%;
  3 = 1 x 2.
  Part 4: the shares of Part 2 line 3 (column 5) and Part 1 line 24 (column 6) by the column 4 percentages, which agree
  with Form MO-1041 Part 2.
  Part 5: 1 and 2 = the estate or trust's shares from Part 4; 5 = 1 + 2 + 3 + 4; 6 = Part 3 line 3; 8 = federal Form 1041
  line 21 x Part 3 line 2; 9 = 5 - 6 - 7 - 8, to Form MO-1041 line 10.
Readings: whole dollars; Part 2 line 2 is entered as a positive amount and subtracted; the Part 4 rounding difference
  goes to the estate or trust, so each column adds up (as `state_mo_fiduciary` does); Part 3 line 2 is zero when line 24
  is not positive and 100% when line 23 is not positive; Part 5 line 9 is not below zero.
Refused: unknown lines; percents that are not numbers or total more than 100.
Entered, not computed: Part 1 amounts, Part 2 lines 1 and 2, Form 5802 Part 2 line 5b, Part 5 lines 3, 4 and 7, federal
  Form 1041 line 21. Not built: Part 6 (shares for nonresident beneficiaries of a resident estate or trust).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, ratio, signed, whole
from taxora.release_scope import require_state_package

_P = "Missouri Form MO-NRF"
INCOME = ("1", "2a", "3", "4S", "4L", "5", "6", "7", "8")
DEDUCTIONS = ("10", "11", "12", "13", "14", "15")
OTHER = ("18", "19", "20", "21", "22")
LOSSES = ("3", "4S", "4L", "5", "6", "7", "8", "19", "22")


def compute_monrf(*, part1=None, additions="0", subtractions="0", form5802_line5b="0", percents=(), charitable_percent="0",
                  principal_gain="0", principal_modifications="0", other_deductions="0", federal_exemption="0"):
    """part1: lines 1-8 (4S and 4L), 10-15 and 18-22, each {"f": federal, "m": Missouri}. percents: up to four beneficiary
    shares (whole percents as on Form MO-1041 Part 2); the estate or trust takes the rest."""
    require_state_package("MO")
    given = dict(part1 or {})
    extra = set(given) - set(INCOME + DEDUCTIONS + OTHER)
    if extra:
        raise ValueError(f"{_P} Part 1 has no line {sorted(extra)[0]}.")
    l = {}
    for k in INCOME + DEDUCTIONS + OTHER:
        row = given.get(k) or {}
        if not isinstance(row, dict) or set(row) - {"f", "m"}:
            raise ValueError(f"{_P} Part 1 line {k}: give the federal (f) and Missouri (m) columns.")
        for c in "fm":
            v = row.get(c)
            v = "0" if v in (None, "") else str(v)
            l[k + c] = signed(v) if k in LOSSES else nonneg(_P, f"Part 1 line {k}", v)
    for c in "fm":
        l["4" + c] = l["4S" + c] + l["4L" + c]
        l["9" + c] = sum((l[k + c] for k in ("1", "2a", "3", "4", "5", "6", "7", "8")), ZERO)
        l["16" + c] = sum((l[k + c] for k in DEDUCTIONS), ZERO)
        l["17" + c] = l["9" + c] - l["16" + c]
    l["23"] = l["17f"] + sum((l[k + "f"] for k in OTHER), ZERO)
    l["24"] = l["17m"] + sum((l[k + "m"] for k in OTHER), ZERO)
    l["P2_1"], l["P2_2"] = nonneg(_P, "Part 2 line 1", str(additions)), -nonneg(_P, "Part 2 line 2", str(subtractions))
    l["P2_3"] = l["P2_1"] + l["P2_2"]
    l["P3_1"] = nonneg(_P, "Part 3 line 1 (Form 5802 Part 2 line 5b)", str(form5802_line5b))
    l["P3_2"] = min(ratio(l["24"], l["23"], 2), Decimal(1))
    l["P3_3"] = whole(l["P3_1"] * l["P3_2"])
    try:
        shares = [Decimal(str(p)) for p in percents] + [Decimal(str(charitable_percent or "0"))]
    except ArithmeticError:
        raise ValueError(f"{_P}: enter the Part 4 percents as numbers.") from None
    if len(shares) > 5 or any(not s.is_finite() or s < 0 for s in shares) or sum(shares, ZERO) > 100:
        raise ValueError(f"{_P}: enter up to four beneficiary percents that total 100 or less with the charitable share.")
    left5, left6 = l["P2_3"], l["24"]
    for i, pct in enumerate(shares, 1):
        row = f"P4_{'abcd'[i - 1] if i < len(shares) else 'charity'}"
        l[row + "_4"], l[row + "_5"], l[row + "_6"] = pct, whole(l["P2_3"] * pct / 100), whole(l["24"] * pct / 100)
        left5 -= l[row + "_5"]
        left6 -= l[row + "_6"]
    l["P4_estate_4"], l["P4_estate_5"], l["P4_estate_6"] = 100 - sum(shares, ZERO), left5, left6
    l["P5_1"], l["P5_2"] = l["P4_estate_6"], l["P4_estate_5"]
    l["P5_3"], l["P5_4"] = signed(str(principal_gain)), signed(str(principal_modifications))
    l["P5_5"] = l["P5_1"] + l["P5_2"] + l["P5_3"] + l["P5_4"]
    l["P5_6"] = l["P3_3"]
    l["P5_7"] = nonneg(_P, "Part 5 line 7", str(other_deductions))
    l["P5_8"] = whole(nonneg(_P, "federal Form 1041 line 21", str(federal_exemption)) * l["P3_2"])
    l["P5_9"] = max(l["P5_5"] - l["P5_6"] - l["P5_7"] - l["P5_8"], ZERO)
    return l
