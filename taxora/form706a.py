"""Form 706-A (Rev. August 2025), United States Additional Estate Tax Return: Part II lines 1-20.

Sources (pinned, data/irs-2025-pdf-sha256.json): f706a--2025.pdf (Part II captions) and i706a--2025.pdf.

Percentages (lines 4, 7, 17) are kept exact and only the dollar products are rounded half-up to the cent;
line 17 is not more than 100%. Lines 12 and 13 are the Schedule A column (g) and (h) totals; for
standing timber on qualified woodland line 14 is line 12. Line 16 is the Schedule B total (involuntary
conversion or exchange) and lines 16-18 are skipped without it.

Not built: Schedules A-C item listings, the section 1016(c) interest figure (line 20 is entered), and the
10-year period and family-member transfer tests.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 706-A"
SOURCES = {
    "f706a--2025.pdf": "8c226f16729a9cd81d5e0260c5f75e4a8a834eccb893cc0dc83bccb8606376c5",
    "i706a--2025.pdf": "cb1c4469f6d5b6badfe8afe99d72603ea94e66b4f505f0566c7aa62a35f6f8b9",
}


def additional_estate_tax(*, entries, replacement_cost=None, standing_timber=False, reviewed):
    """entries: {"1a","1b","2a","2b","3a","3b","6","9","12","13","20"}."""
    require_reviewed(FORM, "1a", reviewed)
    e = lines(FORM, entries, ("1a", "1b", "2a", "2b", "3a", "3b", "6", "9", "12", "13", "20"))
    cost = None if replacement_cost is None else amount(FORM, "16", "replacement property cost", replacement_cost)
    with localcontext(arithmetic_context()):
        c = {}
        for n in ("1", "2", "3"):
            high, low = (e["3a"], e["3b"]) if n == "3" else (e[n + "a"], e[n + "b"])
            if low > high:
                raise refuse(FORM, n + "c", f"Line {n}b is more than line {n}a.", "Check the special use values.")
            c[n + "c"] = high - low
        if c["2c"] == 0 or e["1a"] == 0:
            raise refuse(FORM, "4", "Lines 1a and 2c cannot be zero.", "Enter the values with and without the election.")
        if c["1c"] > c["2c"] or e["6"] > e["1a"]:
            raise refuse(FORM, "7", "Heir values are more than the estate or decedent totals.", "Check lines 1, 2 and 6.")
        cents = lambda v: v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        l5 = cents(c["3c"] * c["1c"] / c["2c"])
        l8 = cents(l5 * e["6"] / e["1a"])
        l10 = max(l5 - e["9"], ZERO)
        l11 = min(l8, l10)
        if standing_timber:
            l14 = e["12"]
        else:
            if e["13"] > e["12"]:
                raise refuse(FORM, "14", "Line 13 is more than line 12.", "Check the Schedule A totals.")
            l14 = e["12"] - e["13"]
        l15 = min(l11, l14)
        l18 = l17 = None
        l19 = l15
        if cost is not None:
            if e["12"] == 0:
                raise refuse(FORM, "17", "Line 12 cannot be zero with replacement property.", "Enter Schedule A.")
            l17 = min(cost / e["12"], Decimal(1))
            l18 = cents(l15 * l17)
            l19 = max(l15 - l18, ZERO)
    return {**e, **c, "4_fraction": (c["1c"], c["2c"]), "5": l5, "7_fraction": (e["6"], e["1a"]), "8": l8,
            "10": l10, "11": l11, "14": l14, "15": l15, "16": cost, "17_fraction": l17, "18": l18, "19": l19,
            "sources": dict(SOURCES)}
