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
More than three children: the totals are figured over all of them and forms_8839 says how many forms to attach.
A foreign child finalised in 2025 with employer benefits uses the Exclusion of Prior Year Benefits Worksheet (lines 1-3 per child,
4-9 combined; benefits_before_year is entered).
Refused (ValueError): a foreign child whose adoption was not final by the end of 2025 (no credit yet); MAGI at or above $299,190 is allowed
and gives zero credit; negative amounts; a prior-year amount above the maximum; carryforward buckets without all five years entered; an unreviewed input.
Entered, not computed: MAGI for lines 7 and 25 (and its worksheet), line 3 and 20 prior-year amounts, qualified expenses (5), Form 1040 line 18 and
the Credit Limit Worksheet line 3 total, the 2020-2024 carryforward buckets.
Not built: the MAGI worksheets.

tax_year=2026: f8839--2026.pdf (sha256 6e32ea8ea412...), i8839--2026.pdf (sha256 0e933be6f55a...): $17,670 per child, phase-out from $265,080
over the same $40,000, refundable part up to $5,120, carryforward buckets 2021-2025 (2021 expires); lines 18a and 18b are the 2025
lines 18 and the carryforward. The child keys are final_2026 and "final_2026_or_earlier".
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0.00")
MAX_PER_CHILD = Decimal("17280")
REFUNDABLE_CAP = Decimal("5000")
PHASE_START = Decimal("259190")
PHASE_RANGE = Decimal("40000")
THREE = Decimal("0.001")
# (maximum per child, refundable cap, phase-out start)
BY_YEAR = {2025: (MAX_PER_CHILD, REFUNDABLE_CAP, PHASE_START),
           2026: (Decimal("17670"), Decimal("5120"), Decimal("265080"))}


def _rules(tax_year):
    if type(tax_year) is not int or tax_year not in BY_YEAR:
        raise ValueError("Form 8839 is built for 2025 and 2026.")
    return BY_YEAR[tax_year]


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 8839 {label} cannot be negative.")
    return m


def _r(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _ratio(magi, start):
    if magi <= start:
        return Decimal("0")
    return min((magi - start) / PHASE_RANGE, Decimal(1)).quantize(THREE, rounding=ROUND_HALF_UP)


def _check_child(c, tax_year):
    wrong = [k for k in c if k.startswith("final_") and k != f"final_{tax_year}"]
    if wrong:
        raise ValueError(f"Form 8839 for {tax_year} takes final_{tax_year}, not {wrong[0]}.")
    if c.get("foreign") and c.get("status") != f"final_{tax_year}_or_earlier":
        raise ValueError("Form 8839 foreign child adoption is not final; no credit until the year of finality.")


def _forms(n):
    """More than three children: one Form 8839 for each three (i8839 'More Than Three Eligible Children')."""
    if not isinstance(n, int) or n < 1:
        raise ValueError("Form 8839 needs at least one child.")
    return -(-n // 3)


def adoption_credit(children, *, magi, prior_carryforward="0", carryforward_buckets=None, line18_1040="0",
                    credit_limit_deductions="0", reviewed=False, tax_year=2025):
    maximum, refundable_cap, start = _rules(tax_year)
    if not reviewed:
        raise ValueError("Form 8839 input must be reviewed.")
    forms = _forms(len(children))
    m = _a("MAGI", magi)
    ratio = _ratio(m, start)
    rows, l12, l13 = [], ZERO, ZERO
    for c in children:
        _check_child(c, tax_year)
        l2 = _a("line 2", c.get("maximum", str(maximum)))
        if l2 > maximum:
            raise ValueError(f"Form 8839 line 2 cannot exceed ${maximum:,}.")
        l3 = _a("line 3", c.get("prior", "0"))
        l4 = max(l2 - l3, ZERO)
        if c.get("special_needs") and c.get(f"final_{tax_year}"):
            l5 = max(maximum - l3, ZERO)
        else:
            l5 = _a("line 5", c.get("expenses", "0"))
        l6 = min(l4, l5)
        l10 = _r(l6 * ratio)
        l11a = l6 - l10
        l11b = min(l11a, refundable_cap)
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
    carry = _carryforward(l14, l18, carryforward_buckets, tax_year)
    return {"line8": max(m - start, ZERO), "line9": ratio, "children": rows, "line11c": l13, "line12": l12,
            "line13": l13, "line14": l14, "line15": l15, "line16": l16, "line17": l17, "line18": l18,
            "credit_limit_line4": cw4, f"carryforward_to_{tax_year + 1}": carry,
            "forms_8839": forms, "tax_year": tax_year}


def _carryforward(l14, l18, buckets, tax_year):
    if not buckets:
        return max(l14 - l18, ZERO)
    need = tuple(str(y) for y in range(tax_year - 5, tax_year))
    if set(buckets) != set(need):
        raise ValueError("Form 8839 carryforward buckets need all five years " f"{need[0]}-{need[-1]}.")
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
    l19 = sum((remain[y] for y in need[1:]), ZERO)
    l20 = max(l9 - l19 - remain[need[0]], ZERO)
    l21 = l19 + l20
    return l21


def employer_benefits(children, *, magi, employer_plan=True, reviewed=False, tax_year=2025):
    maximum, _, start = _rules(tax_year)
    if not reviewed:
        raise ValueError("Form 8839 input must be reviewed.")
    forms = _forms(len(children))
    m = _a("MAGI", magi)
    ratio = _ratio(m, start)
    l23 = l30 = ZERO
    rows = []
    ws_before, ws_this_year, ws_used = ZERO, ZERO, False
    for c in children:
        _check_child(c, tax_year)
        l22 = _a("line 22", c.get("employer_benefits", "0"))
        prior_ws = c.get("foreign") and c.get(f"final_{tax_year}") and l22 > 0
        if prior_ws:
            if tax_year != 2025:
                raise ValueError("Form 8839: the Exclusion of Prior Year Benefits Worksheet is built for 2025 only.")
            # Exclusion of Prior Year Benefits Worksheet lines 1-3 (foreign child final this year): line 22 is the
            # benefits of this and all prior years; 19 = smaller of that or the limit (or your share), 20 = 0.
            if "benefits_before_year" not in c:
                raise ValueError(f"Form 8839: a foreign child finalised in {tax_year} with employer benefits needs "
                                 "benefits_before_year (the part of line 22 received before the year).")
            before = _a("benefits received before the year", c["benefits_before_year"])
            if before > l22 or _a("line 20", c.get("prior", "0")):
                raise ValueError("Form 8839: benefits_before_year can't be more than line 22, and line 20 is -0- "
                                 "with the Exclusion of Prior Year Benefits Worksheet.")
            limit = _a("worksheet line 2", c.get("maximum", str(maximum)))
            if limit > maximum:
                raise ValueError(f"Form 8839 line 19 cannot exceed ${maximum:,}.")
            l19, l20 = min(l22, limit), ZERO
            ws_used = True
            ws_before += before
            ws_this_year += l22 - before
        else:
            if "benefits_before_year" in c:
                raise ValueError("Form 8839: benefits_before_year applies only to a foreign child finalised this year.")
            l19 = _a("line 19", c.get("maximum", str(maximum)))
            l20 = _a("line 20", c.get("prior", "0"))
            ws_this_year += l22
        l21 = max(l19 - l20, ZERO)
        l24 = l21 if (c.get("special_needs") and c.get(f"final_{tax_year}") and employer_plan) else min(l21, l22)
        l28 = _r(l24 * ratio)
        l29 = l24 - l28
        rows.append(dict(line19=l19, line20=l20, line21=l21, line22=l22, line24=l24, line28=l28, line29=l29))
        l23 += l22
        l30 += l29
    l31 = l23 - l30 if l30 <= l23 else -(l30 - l23)
    worksheet = None
    if ws_used:
        # Exclusion of Prior Year Benefits Worksheet lines 4-9 (combined totals for all children).
        worksheet = {"5": ws_before}
        if l30 < l23:
            worksheet["4"] = l23 - l30
            worksheet["6"] = max(worksheet["4"] - ws_before, ZERO)
            l31 = worksheet["6"]
        worksheet["7"], worksheet["8"] = l30, ws_this_year
        worksheet["9"] = max(l30 - ws_this_year, ZERO)
    return {"line26": max(m - start, ZERO), "line27": ratio, "children": rows, "line23": l23, "line30": l30,
            "line31": l31, "taxable_to_1040_line_1f": max(l31, ZERO), "forms_8839": forms,
            "exclusion_of_prior_year_benefits": worksheet, "tax_year": tax_year}
