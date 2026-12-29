"""Form 709 (2024 and 2025) Schedule A, Part 4 with the marital deduction (lines 4-6) and
charitable deduction (line 7), for gifts to non-spouse donees, a U.S. citizen spouse and
charities. Feeds Part II line 1 (taxora/form709_tax.py gift_tax).

Sources (pinned): f709--2024.pdf / f709--2025.pdf Schedule A Part 4 lines 1-11;
i709--2024.pdf page 4 and i709--2025.pdf Line 4 (marital deduction: "all of the gifts to your U.S.
citizen spouse ... for which the box in column (l) is checked", nonterminable interests, QTIP by
listing and deducting), Line 5 ("the annual exclusions that were claimed for the gifts listed on
line 4"), Line 7 ("total charitable, public, or similar gifts (minus annual exclusions allowed)"),
and "Annual Exclusion" ($18,000 per donee for 2024; $19,000 for 2025; present interests only).
Computed: 1 = total gifts; 2 = annual exclusions (per donee: lesser of present-interest gifts and
that year's exclusion limit); 3 = 1 - 2; 4 = marital gifts; 5 = exclusions attributable to line 4; 6 = 4 - 5; 7 = charitable
gifts less their exclusions; 8 = 6 + 7; 9 = 3 - 8; 10 = GST tax payable (must be 0); 11 = 9 + 10.

Each donee's gifts must all be one kind ("other", "marital" or "charitable"): the exclusion is allocated
per donee, and a donee with mixed treatment can't be split without a statement, so it is refused.
A marital gift needs spouse_us_citizen True and a stated treatment: "nonterminable" (the whole amount
qualifies), "qtip" (deducted and listed, the QTIP election is presumed), or "life_estate_power" (the four
life estate with power of appointment tests are met). A terminable interest that is none of these is
refused (no deduction is guessed).

Refused (ValueError): a spouse who isn't a U.S. citizen ($190,000 exclusion and QDOT-type rules are not
built), terminable interests without a qualifying treatment, mixed kinds for one donee, split gifts,
non-zero GST tax (Schedule D), a missing donee, interest or amount, an unreviewed input set.
Not built: the line 12 annuity election, special QTIP column (m), the fractional QTIP, Schedule B/C/D.
"""
from decimal import Decimal

from taxora.form709_annual_exclusion import annual_exclusion, excluded_by_donee
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
KINDS = ("other", "marital", "charitable")
MARITAL_TREATMENTS = ("nonterminable", "qtip", "life_estate_power")


def schedule_a_part4_deductions(*, gifts, gst_tax_payable="0.00", reviewed, tax_year=2025):
    """gifts: dicts {donee, amount, interest 'present'|'future', kind, and for marital: spouse_us_citizen,
    treatment}. ``tax_year`` is 2024 or 2025."""
    annual_exclusion(tax_year)
    if reviewed is not True:
        raise refuse('Form 709', 'n/a', "Form 709 Schedule A requires an explicitly reviewed input set.", "Form 709 Schedule A requires an explicitly reviewed input set.")
    if not gifts:
        raise refuse('Form 709', 'n/a', "Form 709 Schedule A needs at least one gift.", "Form 709 Schedule A needs at least one gift.")
    if money(str(gst_tax_payable)) != ZERO:
        raise refuse('Form 709', '10', "Form 709 line 10 GST tax needs Schedule D; not built, refused.", "Form 709 line 10 GST tax needs Schedule D; not built, refused.")
    kinds = {}
    plain = []
    for g in gifts:
        if g.get("split"):
            raise refuse('Form 709', 'n/a', "Form 709 split gifts are not built; refused.", "Form 709 split gifts are not built; refused.")
        kind = g.get("kind")
        if kind not in KINDS:
            raise refuse('Form 709', 'n/a', "Each gift must state kind 'other', 'marital' or 'charitable'.", "Each gift must state kind 'other', 'marital' or 'charitable'.")
        donee = g.get("donee")
        if not donee:
            raise refuse('Form 709', 'n/a', "Each gift must name the donee; refusing.", "Each gift must name the donee; refusing.")
        if kinds.setdefault(donee, kind) != kind:
            raise refuse('Form 709', 'n/a', f"Form 709 donee {donee}: gifts of different kinds can't be split here; "
                             "attach a statement and enter the totals by hand.", f"Form 709 donee {donee}: gifts of different kinds can't be split here; "
                             "attach a statement and enter the totals by hand.")
        if kind == "marital":
            if g.get("spouse_us_citizen") is not True:
                raise refuse('Form 709', 'n/a', "Form 709 marital deduction needs a spouse who is a U.S. citizen "
                                 "(the noncitizen spouse rules are not built).", "Form 709 marital deduction needs a spouse who is a U.S. citizen "
                                 "(the noncitizen spouse rules are not built).")
            if g.get("treatment") not in MARITAL_TREATMENTS:
                raise refuse('Form 709', 'n/a', "Form 709 marital gift: state treatment nonterminable, qtip or "
                                 "life_estate_power; a terminable interest otherwise isn't deductible.", "Form 709 marital gift: state treatment nonterminable, qtip or "
                                 "life_estate_power; a terminable interest otherwise isn't deductible.")
        plain.append({"donee": donee, "amount": g.get("amount"), "interest": g.get("interest")})
    donees = excluded_by_donee(plain, tax_year=tax_year)
    line1 = sum((d["total_gifts"] for d in donees.values()), ZERO)
    line2 = sum((d["excluded"] for d in donees.values()), ZERO)
    line3 = line1 - line2
    line4 = sum((d["total_gifts"] for n, d in donees.items() if kinds[n] == "marital"), ZERO)
    line5 = sum((d["excluded"] for n, d in donees.items() if kinds[n] == "marital"), ZERO)
    line6 = line4 - line5
    line7 = sum((d["total_gifts"] - d["excluded"] for n, d in donees.items()
                 if kinds[n] == "charitable"), ZERO)
    line8 = line6 + line7
    line9 = line3 - line8
    line10 = ZERO
    return {"1": line1, "2": line2, "3": line3, "4": line4, "5": line5, "6": line6, "7": line7,
            "8": line8, "9": line9, "10": line10, "11": line9 + line10, "by_donee": donees}
