"""Form 709 (2025) gift splitting: each gift to a third party made by either spouse is treated as made one-half by
each spouse, and Schedule A Part 4 lines 1-3 and 8-11 are figured on the one-half amounts (column (h)).

Sources (pinned): i709--2025.pdf, "Line 1 ... Line 7. Consent of Spouse" (eligibility) and "How To Complete Schedule A,
Parts 1, 2, and 3" ("In column (g), enter the full value of the gift (including those made by your spouse, if
applicable). If you have chosen to split gifts, that one-half portion of the gift is entered in column (h)"; "Gifts made
by spouse" are listed and reported the same way). Eligibility as printed: married to one another at the time of the
gift; if divorced or widowed after the gift, no remarriage during the rest of the calendar year; neither a nonresident
not a citizen of the United States at the time of the gift; no general power of appointment given to the spouse; and
the interest transferred to third parties must be ascertainable when a transfer goes partly to the spouse. The consent
is effective for the whole calendar year, so every gift either spouse made to third parties while married is split.
The annual exclusion ($18,000 for 2024, $19,000 for 2025, present interests only) is then applied per donee to the column (h) amounts of
both spouses' gifts to that donee (two gifts of 30,000 by the spouses to one child: 15,000 + 15,000 = 30,000 on each
return, less 19,000 = 11,000 taxable on each).
Refused (ValueError): any eligibility fact not true; a gift to the spouse; a gift whose one-half isn't a whole cent;
"by" other than self or spouse; an empty gift list; an unreviewed set. Gifts the spouse made are entered with by="spouse"
(the form lists them under "Gifts made by spouse" when the spouse is required to file a Form 709).
Not built: Notice of Consent text, the exceptions 1 and 2 that let only one spouse file, QTP five-year election with
splitting, GST (Schedule D), and the joint and several liability.
"""
from decimal import Decimal

from taxora.form709_schedule_a_part4 import schedule_a_part4
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
HALF = Decimal("0.5")
FACTS = ("married_at_time_of_gift", "no_remarriage_if_divorced_or_widowed", "neither_nonresident_noncitizen",
         "no_general_power_of_appointment_to_spouse", "third_party_interest_ascertainable", "spouse_consents")


def split_schedule_a_part4(*, gifts, eligibility, reviewed, tax_year=2025):
    """gifts: [{"by": "self"|"spouse", "donee": str, "amount": str, "interest": "present"|"future"}] covering every
    gift to third parties either spouse made during the year. eligibility: dict of the FACTS booleans.
    ``tax_year`` is 2024 or 2025."""
    if reviewed is not True:
        raise refuse('Form 709', 'n/a', "Form 709 split gifts require an explicitly reviewed input set.", "Form 709 split gifts require an explicitly reviewed input set.")
    for fact in FACTS:
        if eligibility.get(fact) is not True:
            raise refuse('Form 709', 'n/a', f"Form 709 gift splitting is not available: {fact} must be True.", f"Form 709 gift splitting is not available: {fact} must be True.")
    if not gifts:
        raise refuse('Form 709', 'n/a', "Form 709 split gifts need at least one gift.", "Form 709 split gifts need at least one gift.")
    halves, column_g = [], ZERO
    for g in gifts:
        if g.get("by") not in ("self", "spouse"):
            raise refuse('Form 709', 'n/a', "Form 709 split gifts: 'by' must be self or spouse.", "Form 709 split gifts: 'by' must be self or spouse.")
        if g.get("spouse"):
            raise refuse('Form 709', 'n/a', "Form 709 split gifts: gifts to the spouse aren't split here; refused.", "Form 709 split gifts: gifts to the spouse aren't split here; refused.")
        amt = money(g["amount"] if isinstance(g["amount"], str) else str(g["amount"]))
        if amt < 0:
            raise refuse('Form 709', 'n/a', "Form 709 gift amounts must not be negative.", "Form 709 gift amounts must not be negative.")
        half = amt * HALF
        if half != half.quantize(Decimal("0.01")):
            raise refuse('Form 709', 'n/a', "Form 709 split gifts: the one-half share must be a whole cent; enter the agreed split.", "Form 709 split gifts: the one-half share must be a whole cent; enter the agreed split.")
        column_g += amt
        halves.append({"donee": g["donee"], "amount": str(half.quantize(Decimal("0.01"))),
                       "interest": g.get("interest")})
    result = schedule_a_part4(gifts=halves, reviewed=True, tax_year=tax_year)
    result["column_g_total"] = column_g
    return result
