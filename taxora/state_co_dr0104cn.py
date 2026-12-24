"""Colorado 2025 Form DR 0104CN, Colorado Child Tax Credit (the regular child tax credit and the family
affordability tax credit), lines 1-13, to DR 0104CR line 1.

Source (pinned in data/co-2025-sources-sha256.json): DR_0104CN_2025.pdf (DR 0104CN 09/17/25, sha256 b8ac7e78...),
read 2026-12-24:
  1 = federal AGI (Form 1040 line 11a); over $85,000 ($96,000 joint), or a nonresident, gives no credit.
  Section B (AGI $77,000 or less, $87,000 joint): 2 = children born in 2020 or later; 3 = $1,200 / $600 / $200 by AGI
    ($26,000 / $51,000 / $77,000; joint $36,000 / $61,000 / $87,000); 4 = 2 x 3.
  Section C: 5 = children born in 2020 or later, 6 = the age 5 and under table ($3,273 down to $123 in $5,000
    bands from $15,000, joint from $26,000); 7 = 5 x 6; 8 = children born 2009 through 2019, 9 = the age 6 to 16
    table ($2,455 down to $92); 10 = 8 x 9.
  Section D: 11 = 4 + 7 + 10; part-year residents 12 = DR 0104PN line 34 (at most 100%, four decimals),
    13 = 11 x 12.
The tables are the form's bands, each ending at a whole-dollar AGI. Whole dollars, 50 cents up on line 13.
Refused: an unreviewed input, negative counts.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "Colorado DR 0104CN"
ZERO = Decimal("0")
REGULAR = ((26000, 36000, 1200), (51000, 61000, 600), (77000, 87000, 200))
UNDER_6 = (3273, 3048, 2823, 2598, 2373, 2148, 1923, 1698, 1473, 1248, 1023, 798, 573, 348, 123)
AGE_6_16 = (2455, 2286, 2117, 1949, 1780, 1611, 1442, 1274, 1105, 936, 767, 598, 430, 261, 92)


def _family(table, agi, joint):
    first = 26000 if joint else 15000
    if agi <= first:
        return table[0]
    band = int((agi - first - 1) // 5000) + 1           # $15,001 to $20,000 is the second row
    return table[band] if band < len(table) else 0


def _count(label, v):
    try:
        n = int(v or 0)
    except (TypeError, ValueError):
        raise ValueError(f"{_P} {label}: enter a whole number.") from None
    if n < 0:
        raise ValueError(f"{_P} {label}: enter zero or more.")
    return n


def compute_dr0104cn(*, federal_agi, joint=False, children_born_2020_or_later=0, children_born_2009_to_2019=0,
                     nonresident=False, part_year_percentage=None, reviewed=False):
    require_state_package("CO")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    young = _count("children born in 2020 or later", children_born_2020_or_later)
    older = _count("children born 2009 through 2019", children_born_2009_to_2019)
    l = {"1": Decimal(str(federal_agi).replace(",", "")).quantize(Decimal("1"), ROUND_HALF_UP)}
    agi = l["1"]
    if nonresident or agi > (96000 if joint else 85000):
        l["11"] = ZERO
        l["not_eligible"] = True
        return l
    l["4"] = ZERO
    if agi <= (87000 if joint else 77000) and young:
        l["2"] = young
        l["3"] = Decimal(next(credit for single, both, credit in REGULAR if agi <= (both if joint else single)))
        l["4"] = l["3"] * young
    l["5"], l["6"] = young, Decimal(_family(UNDER_6, agi, joint))
    l["7"] = l["5"] * l["6"]
    l["8"], l["9"] = older, Decimal(_family(AGE_6_16, agi, joint))
    l["10"] = l["8"] * l["9"]
    l["11"] = l["4"] + l["7"] + l["10"]
    if part_year_percentage not in (None, ""):
        pct = min(Decimal(str(part_year_percentage)), Decimal(100)).quantize(Decimal("0.0001"), ROUND_HALF_UP)
        if pct < 0:
            raise ValueError(f"{_P} line 12: the percentage cannot be negative.")
        l["12"] = pct
        l["13"] = (l["11"] * pct / 100).quantize(Decimal("1"), ROUND_HALF_UP)
    return l
