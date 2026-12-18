"""Form 8839 (2025), Qualified Adoption Expenses: Part II adoption credit (lines 2-18), Part III employer-provided benefits (19-31),
the Credit Limit Worksheet (line 17) and the Nonrefundable Adoption Credit Carryforward Worksheet (line 18), up to three children.

Sources (pinned): f8839--2025.pdf (Created 9/2/25) and i8839--2025.pdf, data/irs-v1c-sources-sha256.json.
  Per child: 2 = $17,280 (share when another person adopted the same child); 4 = 2 - 3; 6 = smaller of 4 or 5; a U.S. child with special needs
    whose adoption became final in 2025 has 5 = $17,280 - line 3 (the instructions; expenses entered are ignored).
  Phase-out: 8 = MAGI - $259,190 when MAGI is above it; 9 = 8 / $40,000 rounded to three places, at most 1.000; 10 = 6 x 9;
    11a = 6 - 10; 11b = smaller of 11a or $5,000 (refundable, new for 2025); 12 = sum of 11a; 13 = sum of 11b (Form 1040 line 30);
    14 = 12 - 13, not below 0; 16 = 14 + 15; 17 = smaller of 16 or the Credit Limit Worksheet line 5 (4 = line 18 less the lines-19-and-Schedule-3 amounts);
    18 = smaller of 16 or 17 (Schedule 3 line 6c).
  Carryforward worksheet: absorbs the oldest year first (2020, 2021 ... 2024, then 2025); the 2020 bucket expires, so the total to 2026 excludes it.
  Part III per child: 19 = $17,280; 21 = 19 - 20; 24 = smaller of 21 or 22 (the line 21 amount for a special-needs child final in 2025 when the
    employer has a qualified adoption assistance program); 26-28 phase-out as above; 29 = 24 - 28; 30 = sum of 29; 31 = taxable benefits
    (30 below 23 gives 23 - 30; otherwise the negative 30 - 23).
Refused (ValueError): more than three children; a foreign child whose adoption was not final by the end of 2025 (no credit yet) or a foreign
child finalised in 2025 with employer benefits (the Exclusion of Prior Year Benefits Worksheet is not built); MAGI at or above $299,190 is allowed
and gives zero credit; negative amounts; a prior-year amount above the maximum; carryforward buckets without all five years entered; an unreviewed input.
Entered, not computed: MAGI for lines 7 and 25 (and its worksheet), line 3 and 20 prior-year amounts, qualified expenses (5), Form 1040 line 18 and
the Credit Limit Worksheet line 3 total, the 2020-2024 carryforward buckets.
Not built: the Exclusion of Prior Year Benefits Worksheet, the more-than-three-children addendum, the MAGI worksheets.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0.00")
MAX_PER_CHILD = Decimal("17280")
REFUNDABLE_CAP = Decimal("5000")
PHASE_START = Decimal("259190")
PHASE_RANGE = Decimal("40000")
THREE = Decimal("0.001")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 8839 {label} cannot be negative.")
    return m


def _r(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _ratio(magi):
    if magi <= PHASE_START:
        return Decimal("0")
    return min((magi - PHASE_START) / PHASE_RANGE, Decimal(1)).quantize(THREE, rounding=ROUND_HALF_UP)


def _check_child(c):
    if c.get("foreign") and c.get("status") != "final_2025_or_earlier":
        raise ValueError("Form 8839 foreign child adoption is not final; no credit until the year of finality.")
    if c.get("foreign") and c.get("final_2025") and _a("line 22", c.get("employer_benefits", "0")) > 0:
        raise ValueError("Form 8839 foreign child finalised in 2025 with employer benefits needs the Exclusion of Prior Year Benefits Worksheet; not supported.")


def adoption_credit(children, *, magi, prior_carryforward="0", carryforward_buckets=None, line18_1040="0",
                    credit_limit_deductions="0", reviewed=False):
    if not reviewed:
        raise ValueError("Form 8839 input must be reviewed.")
    if not 1 <= len(children) <= 3:
        raise ValueError("Form 8839 supports one to three children; more need the addendum.")
    m = _a("MAGI", magi)
    ratio = _ratio(m)
    rows, l12, l13 = [], ZERO, ZERO
    for c in children:
        _check_child(c)
        l2 = _a("line 2", c.get("maximum", str(MAX_PER_CHILD)))
        if l2 > MAX_PER_CHILD:
            raise ValueError("Form 8839 line 2 cannot exceed $17,280.")
        l3 = _a("line 3", c.get("prior", "0"))
        l4 = max(l2 - l3, ZERO)
        if c.get("special_needs") and c.get("final_2025"):
            l5 = max(MAX_PER_CHILD - l3, ZERO)
        else:
            l5 = _a("line 5", c.get("expenses", "0"))
        l6 = min(l4, l5)
        l10 = _r(l6 * ratio)
        l11a = l6 - l10
        l11b = min(l11a, REFUNDABLE_CAP)
        rows.append(dict(line2=l2, line3=l3, line4=l4, line5=l5, line6=l6, line10=l10, line11a=l11a, line11b=l11b))
        l12 += l11a
        l13 += l11b
    l14 = max(l12 - l13, ZERO)
    l15 = _a("line 15", prior_carryforward)
    l16 = l14 + l15
    l2w, l3w = _a("Credit Limit line 2", line18_1040), _a("Credit Limit line 3", credit_limit_deductions)
    cw4 = max(l2w - l3w, ZERO)
    l17 = min(l16, cw4)
    l18 = min(l16, l17)
    carry = _carryforward(l14, l18, carryforward_buckets)
    return {"line8": max(m - PHASE_START, ZERO), "line9": ratio, "children": rows, "line11c": l13, "line12": l12,
            "line13": l13, "line14": l14, "line15": l15, "line16": l16, "line17": l17, "line18": l18,
            "credit_limit_line4": cw4, "carryforward_to_2026": carry}


def _carryforward(l14, l18, buckets):
    if not buckets:
        return max(l14 - l18, ZERO)
    need = ("2020", "2021", "2022", "2023", "2024")
    if set(buckets) != set(need):
        raise ValueError("Form 8839 carryforward buckets need all five years 2020-2024.")
    c = {y: _a(f"{y} carryforward", buckets[y]) for y in need}
    l7 = l14 + sum(c.values(), ZERO)
    l9 = l7 - l18
    used = l18
    remain = {}
    left = used
    for y in need:  # oldest first
        take = min(c[y], left)
        remain[y] = c[y] - take
        left -= take
    l19 = remain["2021"] + remain["2022"] + remain["2023"] + remain["2024"]
    l20 = max(l9 - l19 - remain["2020"], ZERO)
    l21 = l19 + l20
    return l21


def employer_benefits(children, *, magi, employer_plan=True, reviewed=False):
    if not reviewed:
        raise ValueError("Form 8839 input must be reviewed.")
    if not 1 <= len(children) <= 3:
        raise ValueError("Form 8839 supports one to three children; more need the addendum.")
    m = _a("MAGI", magi)
    ratio = _ratio(m)
    l23 = l30 = ZERO
    rows = []
    for c in children:
        _check_child(c)
        l19 = _a("line 19", c.get("maximum", str(MAX_PER_CHILD)))
        l20 = _a("line 20", c.get("prior", "0"))
        l21 = max(l19 - l20, ZERO)
        l22 = _a("line 22", c.get("employer_benefits", "0"))
        l24 = l21 if (c.get("special_needs") and c.get("final_2025") and employer_plan) else min(l21, l22)
        l28 = _r(l24 * ratio)
        l29 = l24 - l28
        rows.append(dict(line19=l19, line20=l20, line21=l21, line22=l22, line24=l24, line28=l28, line29=l29))
        l23 += l22
        l30 += l29
    l31 = l23 - l30 if l30 <= l23 else -(l30 - l23)
    return {"line26": max(m - PHASE_START, ZERO), "line27": ratio, "children": rows, "line23": l23, "line30": l30,
            "line31": l31, "taxable_to_1040_line_1f": l31}
