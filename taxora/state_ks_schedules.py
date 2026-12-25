"""Kansas 2025 Schedule S (Parts A and B), Schedule A and the worksheets for the credit for taxes paid to other states.

Sources (pinned in data/ks-2025-sources-sha256.json): schs25.pdf (114325, 114425), scha25.pdf (110325) and the 2025 booklet ip25.pdf
(pages 7 and 11-15). Whole dollars.
  Schedule S: A9 = A1 to A8; A26 = A10 to A25; A27 = A9 - A26 (K-40 line 2). B12 = Kansas income; B18 = Kansas adjustments; B19 = B12 - B18;
  B21 = B19 + B20; B23 = B21 / B22 as a percentage with four decimals, 0 to 100 (K-40 line 9).
  Schedule A: 3 = 7.5% of federal adjusted gross income; 14 = 4 + 7 + 9 + 13. No state income or sales tax, and no $40,000 cap.
  Other states: resident, lesser of the other state's tax and K-40 line 12 x (that income / Kansas adjusted gross income). Part-year resident,
  lesser of tax x (line 5 / line 3) and K-40 line 12 x (line 5 / line 4). The percentages are used unrounded up to 100 (the booklet gives no rule).
Refused: unreviewed input, negative amounts on boxes without a minus box, a zero K-40 line 3 with Kansas income.
Entered as allowed: the per-beneficiary limits of A16 and A21 ($3,000, $6,000 joint) and the account limits of A23 and A24.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import sheet, span, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse


@sheet("KS", "Kansas Schedule S Part A", "a1 state and municipal bond interest; a2 kpers contributions; a3 expensing recapture; a4 student scholarship contributions; "
       "a5 business interest carryforward; a6 home buyer savings unqualified; a7 adoption savings unqualified; a8 other additions; a10 social security; "
       "a11 kpers lump sum; a12 us government interest; a13 state tax refund; a14 exempt retirement benefits; a15 nonresident military pay; "
       "a16 529 contributions; a17 armed forces bonus; a18 gilti; a19 disallowed business interest; a20 disallowed business meals; "
       "a21 able contributions; a22 expensing deduction; a23 home buyer savings contributions; a24 adoption savings contributions; a25 other subtractions")
def compute_schedule_s_a(l):
    require_state_package("KS")
    l["a9"] = span(l, "a1", "a8")
    l["a26"] = sum((l[f"a{n}"] for n in range(10, 26)), ZERO)
    l["a27"] = l["a9"] - l["a26"]


_B = {1: "wages", 2: "interest and dividends", 3: "pensions ira annuities", 4: "state tax refund", 5: "alimony received", 6: "business income",
      7: "capital gain", 8: "other gains", 9: "rental partnership s corporation", 10: "farm income", 11: "unemployment social security other",
      13: "ira deductions", 14: "early withdrawal penalty", 15: "alimony paid", 16: "armed forces moving expenses", 17: "other federal adjustments"}


@sheet("KS", "Kansas Schedule S Part B", "; ".join(f"b{n}f federal {w}; b{n}k kansas {w}" for n, w in _B.items())
       + "; b20 net modifications for kansas income; b22 k40 line 3", signed=" ".join(f"b{n}{c}" for n in (6, 7, 8, 9, 10, 11) for c in "fk") + " b20 b22")
def compute_schedule_s_b(l):
    require_state_package("KS")
    l["b12"] = sum((l[f"b{n}k"] for n in range(1, 12)), ZERO)
    l["b18"] = sum((l[f"b{n}k"] for n in range(13, 18)), ZERO)
    l["b19"] = l["b12"] - l["b18"]
    l["b21"] = l["b19"] + l["b20"]
    if l["b21"] > 0 and l["b22"] <= 0:
        raise refuse('State KS Schedules', '3', "Kansas Schedule S line B22 needs a positive amount from Form K-40 line 3.", "Kansas Schedule S line B22 needs a positive amount from Form K-40 line 3.")
    share = l["b21"] * 100 / l["b22"] if l["b21"] > 0 else ZERO
    l["b23"] = min(Decimal(100), share).quantize(Decimal("0.0001"), rounding="ROUND_HALF_UP")


@sheet("KS", "Kansas Schedule A", "1 medical and dental; 2 federal agi; 5 real estate taxes; 6 personal property taxes; 8a mortgage interest form 1098; "
       "8b mortgage interest not on 1098; 8c points not on 1098; 10 gifts by cash; 11 gifts not cash; 12 gift carryover", signed="2")
def compute_schedule_a(l):
    require_state_package("KS")
    l["3"] = whole(max(ZERO, l["2"]) * Decimal("0.075"))
    l["4"] = max(ZERO, l["1"] - l["3"])
    l["7"] = l["5"] + l["6"]
    l["9"] = total(l, "8a", "8b", "8c")
    l["13"] = total(l, "10", "11", "12")
    l["14"] = total(l, "4", "7", "9", "13")


def _share(part, whole_amount):
    return min(Decimal(1), part / whole_amount) if whole_amount > 0 else ZERO


@sheet("KS", "Kansas credit for taxes paid to other states (resident)", "1 tax paid to the other state; 2 k40 line 12; 3 income from the other state; 4 k40 line 3")
def compute_other_state_resident(l):
    require_state_package("KS")
    share = _share(l["3"], l["4"])
    l["5"] = (share * 100).quantize(Decimal("0.0001"), rounding="ROUND_HALF_UP")
    l["6"] = whole(l["2"] * share)
    l["7"] = min(l["1"], l["6"])


@sheet("KS", "Kansas credit for taxes paid to other states (part-year)", "1 tax paid to the other state; 2 k40 line 12; 3 other state adjusted source income; "
       "4 schedule s line b21; 5 income earned there while a kansas resident")
def compute_other_state_part_year(l):
    require_state_package("KS")
    first, second = _share(l["5"], l["3"]), _share(l["5"], l["4"])
    l["6"], l["8"] = ((x * 100).quantize(Decimal("0.0001"), rounding="ROUND_HALF_UP") for x in (first, second))
    l["7"], l["9"] = whole(l["1"] * first), whole(l["2"] * second)
    l["10"] = min(l["7"], l["9"])
