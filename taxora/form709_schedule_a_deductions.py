"""Form 709 (2025) Schedule A, Part 4 with the marital deduction (lines 4-6) and charitable deduction
(line 7), for gifts to non-spouse donees, a U.S. citizen spouse and charities. Feeds Part II line 1
(taxora/form709_tax.py gift_tax).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f709--2025.pdf Schedule A Part 4 lines
1-11; i709--2025.pdf Line 4 (marital deduction: "all of the gifts to your U.S. citizen spouse ... for
which the box in column (l) is checked", nonterminable interests, QTIP by listing and deducting), Line 5
("the annual exclusions that were claimed for the gifts listed on line 4"), Line 7 ("total charitable,
public, or similar gifts (minus annual exclusions allowed)"), and "Annual Exclusion" ($19,000 per donee,
present interests only).
Computed: 1 = total gifts; 2 = annual exclusions (per donee: lesser of present-interest gifts and
$19,000); 3 = 1 - 2; 4 = marital gifts; 5 = exclusions attributable to line 4; 6 = 4 - 5; 7 = charitable
gifts less their exclusions; 8 = 6 + 7; 9 = 3 - 8; 10 = GST tax payable (must be 0); 11 = 9 + 10.

Each donee's gifts must all be one kind ("other", "marital" or "charitable"): the exclusion is allocated
per donee, and a donee with mixed treatment can't be split without a statement, so it is refused.
A marital gift needs spouse_us_citizen True and a stated treatment: "nonterminable" (the whole amount
qualifies), "qtip" (deducted and listed, the QTIP election is presumed), or "life_estate_power" (the four
life estate with power of appointment tests are met). A terminable interest that is none of these is
refused (no deduction is guessed).

A spouse who isn't a U.S. citizen is kind "noncitizen_spouse": no marital deduction (line 4 tip: "Do not
enter on line 4 any gifts to your spouse who was not a U.S. citizen"), and the annual exclusion for present
interests is $190,000 "provided the additional $171,000 gift (above the $19,000 annual exclusion) would
otherwise qualify for the gift tax marital deduction" (i709--2025 Annual Exclusion note). So the $190,000
applies when every gift to that spouse states treatment nonterminable or life_estate_power; with no
treatment stated, only the $19,000 exclusion applies. A QTIP treatment for that spouse is refused.

Refused (ValueError): terminable interests without a qualifying treatment, mixed kinds or mixed
noncitizen-spouse treatments for one donee, split gifts, non-zero GST tax (Schedule D), a missing donee,
interest or amount, an unreviewed input set.
Not built: the line 12 annuity election, special QTIP column (m), the fractional QTIP, Schedule B/C/D.
"""
from decimal import Decimal

from taxora.form709_annual_exclusion import excluded_by_donee
from taxora.money import money

ZERO = Decimal("0.00")
KINDS = ("other", "marital", "charitable", "noncitizen_spouse")
NONCITIZEN_SPOUSE_EXCLUSION_2025 = Decimal("190000.00")
NONCITIZEN_TREATMENTS = ("nonterminable", "life_estate_power")
MARITAL_TREATMENTS = ("nonterminable", "qtip", "life_estate_power")


def schedule_a_part4_deductions(*, gifts, gst_tax_payable="0.00", reviewed):
    """gifts: dicts {donee, amount, interest 'present'|'future', kind, and for marital: spouse_us_citizen,
    treatment}."""
    if reviewed is not True:
        raise ValueError("Form 709 Schedule A requires an explicitly reviewed input set.")
    if not gifts:
        raise ValueError("Form 709 Schedule A needs at least one gift.")
    if money(str(gst_tax_payable)) != ZERO:
        raise ValueError("Form 709 line 10 GST tax needs Schedule D; not built, refused.")
    kinds = {}
    noncitizen_treatment = {}
    plain = []
    for g in gifts:
        if g.get("split"):
            raise ValueError("Form 709 split gifts are not built; refused.")
        kind = g.get("kind")
        if kind not in KINDS:
            raise ValueError("Each gift must state kind 'other', 'marital', 'charitable' or "
                             "'noncitizen_spouse'.")
        donee = g.get("donee")
        if not donee:
            raise ValueError("Each gift must name the donee; refusing.")
        if kinds.setdefault(donee, kind) != kind:
            raise ValueError(f"Form 709 donee {donee}: gifts of different kinds can't be split here; "
                             "attach a statement and enter the totals by hand.")
        if kind == "marital":
            if g.get("spouse_us_citizen") is not True:
                raise ValueError("Form 709 marital deduction needs a spouse who is a U.S. citizen "
                                 "(the noncitizen spouse rules are not built).")
            if g.get("treatment") not in MARITAL_TREATMENTS:
                raise ValueError("Form 709 marital gift: state treatment nonterminable, qtip or "
                                 "life_estate_power; a terminable interest otherwise isn't deductible.")
        if kind == "noncitizen_spouse":
            treatment = g.get("treatment")
            if treatment is not None and treatment not in NONCITIZEN_TREATMENTS:
                raise ValueError("Form 709 gift to a spouse who isn't a U.S. citizen: treatment must be "
                                 "nonterminable or life_estate_power, or left out (QTIP isn't available).")
            if noncitizen_treatment.setdefault(donee, treatment) != treatment:
                raise ValueError(f"Form 709 donee {donee}: state the same treatment for every gift.")
        plain.append({"donee": donee, "amount": g.get("amount"), "interest": g.get("interest")})
    donees = excluded_by_donee(plain)
    for donee, treatment in noncitizen_treatment.items():
        if treatment is not None:
            present = sum((money(p["amount"] if isinstance(p["amount"], str) else str(p["amount"]))
                           for p in plain if p["donee"] == donee and p["interest"] == "present"), ZERO)
            excluded = min(present, NONCITIZEN_SPOUSE_EXCLUSION_2025)
            donees[donee] = {**donees[donee], "excluded": excluded,
                             "taxable_gifts": donees[donee]["total_gifts"] - excluded}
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
