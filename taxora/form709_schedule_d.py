"""Form 709 (2024 and 2025) Schedule D Computation of Generation-Skipping Transfer Tax: Part 1
column (e), Part 2 lines 1-8 and Part 3 columns (d)-(g) with the totals, feeding Schedule A Part 4
line 10 and Part II line 16.

Sources (pinned): f709--2024.pdf / f709--2025.pdf Schedule D;
i709--2024.pdf page 21 (maximum GST exemption for 2024 is $13,610,000; page 4 annual exclusion
$18,000) and i709--2025.pdf Schedule D ("Carry your computation to three decimal places (for
example, 1.000)"; maximum GST exemption $13,990,000; annual exclusion per donee $19,000).
  Part 1: (e) = (c) - (d). Part 3: (d) = (c) / (b) to three decimals; (e) = 1.000 - (d);
  (f) = (e) x 40%; (g) = (b) x (f); totals: (c) -> Part 2 line 4, (g) -> Schedule A Part 4 line 10 and
  Part II line 16.
  Part 2: 3 = 1 - 2; 7 = 4 + 5 + 6; 8 = 3 - 7.
Rounding: column (d) is rounded half-up at the third decimal (the form says only to carry three
decimals); column (g) is rounded half-up to whole cents.

Items are entered with their net transfer (b = Part 1 column (e)) and the GST exemption allocated (c); the
nontaxable portion (column (d) of Part 1, the annual exclusion allocated gift by gift) is entered and
capped at that year's annual exclusion ($18,000 for 2024; $19,000 for 2025) per donee across the
items given the same donee.
Refused (ValueError): column (c) above column (b) or above Part 2 line 3; total exemption (Part 2 line 7)
above line 3; line 1 above that year's maximum GST exemption ($13,610,000 for 2024; $13,990,000
for 2025); an item without a donee; a nontaxable portion above its value or above the year's annual
exclusion per donee in total; missing or negative entries; an unreviewed input set.
Not built: the ETIP rules, the Schedule A Part 3 automatic allocation computation (line 5 is entered), the
"direct skip to a trust" annual exclusion test, and the election-out statement.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
MAX_EXEMPTION = {2024: Decimal("13610000.00"), 2025: Decimal("13990000.00")}
ANNUAL_EXCLUSION = {2024: Decimal("18000.00"), 2025: Decimal("19000.00")}
MAX_EXEMPTION_2024 = MAX_EXEMPTION[2024]
MAX_EXEMPTION_2025 = MAX_EXEMPTION[2025]
RATE = Decimal("0.40")
ONE = Decimal("1.000")
THOUSANDTH = Decimal("0.001")


def _amt(label, value):
    if value is None:
        raise refuse('Form 709', 'n/a', f"Missing Form 709 Schedule D {label}; enter 0 if none.", f"Missing Form 709 Schedule D {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse('Form 709', 'n/a', f"Form 709 Schedule D {label} can't be negative.", f"Form 709 Schedule D {label} can't be negative.")
    return amount


def schedule_d(*, line1, line2, line5, line6, items, reviewed, tax_year=2025):
    """items: list of {"item", "donee", "value" (Part 1 c), "nontaxable" (Part 1 d),
    "exemption" (Part 3 c)}; spouse (gift splitting) items belong in the same list.
    ``tax_year`` is 2024 or 2025."""
    if type(tax_year) is not int or tax_year not in MAX_EXEMPTION:
        raise refuse('Form 709', 'Tax year', f"Form 709 Schedule D is built for tax years 2024 and 2025, not {tax_year!r}.",
                     "Use tax year 2024 or 2025, whose official instructions are pinned.")
    max_exemption = MAX_EXEMPTION[tax_year]
    annual_limit = ANNUAL_EXCLUSION[tax_year]
    if reviewed is not True:
        raise refuse('Form 709', 'n/a', "Form 709 Schedule D requires an explicitly reviewed input set.", "Form 709 Schedule D requires an explicitly reviewed input set.")
    l1 = _amt("Part 2 line 1", line1)
    if l1 > max_exemption:
        raise refuse('Form 709', '1', f"Form 709 Schedule D Part 2 line 1 can't be more than the {tax_year} maximum GST "
                         f"exemption of ${max_exemption:,.0f}.", f"Form 709 Schedule D Part 2 line 1 can't be more than the {tax_year} maximum GST "
                         f"exemption of ${max_exemption:,.0f}.")
    l3 = l1 - _amt("Part 2 line 2", line2)
    if l3 < 0:
        raise refuse('Form 709', '2', "Form 709 Schedule D Part 2 line 2 can't be more than line 1.", "Form 709 Schedule D Part 2 line 2 can't be more than line 1.")
    rows = []
    by_donee = {}
    for it in items:
        if not it.get("donee"):
            raise refuse('Form 709', 'n/a', "Form 709 Schedule D each item must name its donee.", "Form 709 Schedule D each item must name its donee.")
        value = _amt(f"item {it.get('item')} value", it.get("value"))
        nontax = _amt(f"item {it.get('item')} nontaxable portion", it.get("nontaxable"))
        if nontax > value:
            raise refuse('Form 709', 'n/a', "Form 709 Schedule D nontaxable portion can't be more than the value.", "Form 709 Schedule D nontaxable portion can't be more than the value.")
        by_donee[it["donee"]] = by_donee.get(it["donee"], ZERO) + nontax
        if by_donee[it["donee"]] > annual_limit:
            raise refuse('Form 709', 'n/a', f"Form 709 Schedule D nontaxable portions for a donee can't exceed "
                             f"${annual_limit:,.0f} in total for {tax_year}.", f"Form 709 Schedule D nontaxable portions for a donee can't exceed "
                             f"${annual_limit:,.0f} in total for {tax_year}.")
        b = value - nontax
        c = _amt(f"item {it.get('item')} exemption", it.get("exemption"))
        if c > b:
            raise refuse('Form 709', 'n/a', "Form 709 Schedule D exemption allocated (column c) can't be more "
                             "than the net transfer (column b).", "Form 709 Schedule D exemption allocated (column c) can't be more "
                             "than the net transfer (column b).")
        d = (c / b).quantize(THOUSANDTH, rounding=ROUND_HALF_UP) if b > 0 else ZERO
        e = ONE - d
        f = e * RATE
        g = (b * f).quantize(CENT, rounding=ROUND_HALF_UP)
        rows.append({"item": it.get("item"), "b": b, "c": c, "d": d, "e": e, "f": f, "g": g})
    l4 = sum((r["c"] for r in rows), ZERO)
    l7 = l4 + _amt("Part 2 line 5", line5) + _amt("Part 2 line 6", line6)
    if l7 > l3:
        raise refuse('Form 709', '7', "Form 709 Schedule D Part 2 line 7 can't be more than line 3.", "Form 709 Schedule D Part 2 line 7 can't be more than line 3.")
    total_g = sum((r["g"] for r in rows), ZERO)
    return {"part2": {"3": l3, "4": l4, "7": l7, "8": l3 - l7}, "rows": rows,
            "total_exemption_claimed": l4, "total_gst_tax": total_g,
            "schedule_a_part4_line_10": total_g, "part2_line_16": total_g}
