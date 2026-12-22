"""Form 706-QDT (Rev. August 2025), U.S. Estate Tax Return for Qualified Domestic Trusts: Part III.

Sources (pinned, data/irs-2025-pdf-sha256.json): f706qdt--2025.pdf (lines 1-15) and i706qdt--2025.pdf
(lines 10 and 11: recompute the decedent's net estate tax on the same Form 706 or 706-NA revision the
executor filed, with line 9 and then line 8 substituted for the taxable estate).

Lines 10 and 11 are reviewed entries: this module does not recompute a prior-year Form 706. Lines 1, 2,
4 and 6 are the Schedule A totals. Not built: Schedules A and B listings, hardship exemption, elections.
"""
from decimal import localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, lines, require_reviewed

FORM = "Form 706-QDT"
SOURCES = {
    "f706qdt--2025.pdf": "5e1c97dd5978f38e4ef2a15ab70a0602f3a47779c3c9f3199753f3782d242b77",
    "i706qdt--2025.pdf": "ab548c2c3954a33c5efcad33088e17a2486350cd8f4018c148a6833121145974",
}


def qdot_return(*, entries, reviewed):
    """entries: {"1","2","4","6","7","10","11","13"}; 10 and 11 are the attached recomputations."""
    require_reviewed(FORM, "1", reviewed)
    for needed in ("7", "10", "11"):
        if needed not in (entries or {}):
            raise refuse(FORM, needed, f"Line {needed} is required.", "Enter it from the estate tax recomputation.")
    e = lines(FORM, entries, ("1", "2", "4", "6", "7", "10", "11", "13"))
    with localcontext(arithmetic_context()):
        l3 = e["1"] + e["2"]
        if e["4"] > l3:
            raise refuse(FORM, "4", "Deductions are more than line 3.", "Check Schedule A line 8.")
        l5 = l3 - e["4"]
        l8 = e["6"] + e["7"]
        l9 = l5 + l8
        if e["11"] > e["10"]:
            raise refuse(FORM, "12", "Line 11 is more than line 10.", "Check the two recomputations.")
        l12 = e["10"] - e["11"]
    return {**e, "3": l3, "5": l5, "8": l8, "9": l9, "12": l12, "14": max(l12 - e["13"], ZERO),
            "15a": max(e["13"] - l12, ZERO), "sources": dict(SOURCES)}
