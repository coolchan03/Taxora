"""Form 709 (2024 and 2025) Schedule A, Part 4 Taxable Gift Reconciliation, lines 1-3, 8-11
for gifts to non-spouse donees, feeding Part II line 1 (taxora/form709_tax.py gift_tax).

Sources (pinned):
  f709--2024.pdf / f709--2025.pdf Schedule A, Part 4 lines 1-11 and Part II line 1.
  i709--2024.pdf page 4 and i709--2025.pdf "Annual Exclusion": $18,000 per donee for 2024,
    $19,000 for 2025; present interests only, future interests never excluded; the Table for
    Computing Gift Tax used by gift_tax().

Computed: line 1 = total value of gifts; line 2 = annual exclusions (per donee, the lesser of
that donee's present-interest gifts and that year's exclusion); line 3 = line 1 - line 2; line 8 = 0 (no
marital or charitable deductions here); line 9 = line 3; line 10 = GST tax payable (must be
0); line 11 = taxable gifts.

Refused (ValueError), not built: gifts to a U.S. citizen spouse (marital deduction, line 4-6),
charitable gifts (line 7, column (k)), split gifts, a QTIP election, GST tax (Schedule D; line 10
must be 0), non-citizen spouse, and any gift without a stated donee or interest.
"""
from decimal import Decimal

from taxora.form709_annual_exclusion import annual_exclusion, excluded_by_donee
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
REFUSED_FLAGS = ("spouse", "charitable", "marital", "split", "qtip", "gst")


def schedule_a_part4(*, gifts, gst_tax_payable="0.00", reviewed, tax_year=2025):
    """gifts: list of dicts {donee, amount, interest: 'present'|'future'}.

    Any flag in REFUSED_FLAGS set to True is refused. Returns Schedule A Part 4 lines 1-11 and
    the per-donee exclusion table. ``tax_year`` is 2024 or 2025.
    """
    annual_exclusion(tax_year)
    if reviewed is not True:
        raise refuse('Form 709', 'n/a', "Form 709 Schedule A requires an explicitly reviewed input set.", "Form 709 Schedule A requires an explicitly reviewed input set.")
    if not gifts:
        raise refuse('Form 709', 'n/a', "Form 709 Schedule A needs at least one gift; enter none only if no "
                         "gift was made.", "Form 709 Schedule A needs at least one gift; enter none only if no "
                         "gift was made.")
    for g in gifts:
        for flag in REFUSED_FLAGS:
            if g.get(flag):
                raise refuse('Form 709', 'n/a', f"Form 709 Schedule A '{flag}' gifts are not built; refused.", f"Form 709 Schedule A '{flag}' gifts are not built; refused.")
    if money(str(gst_tax_payable)) != ZERO:
        raise refuse('Form 709', '10', "Form 709 line 10 GST tax needs Schedule D; not built, refused.", "Form 709 line 10 GST tax needs Schedule D; not built, refused.")

    donees = excluded_by_donee(gifts, tax_year=tax_year)  # refuses spouse gifts and unstated interest or donee
    line1 = sum((d["total_gifts"] for d in donees.values()), ZERO)
    line2 = sum((d["excluded"] for d in donees.values()), ZERO)
    line3 = line1 - line2
    line8 = ZERO
    line9 = line3 - line8
    line10 = ZERO
    line11 = line9 + line10
    return {"1": line1, "2": line2, "3": line3, "8": line8, "9": line9, "10": line10,
            "11": line11, "by_donee": donees}
