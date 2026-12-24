"""Form 1120-ND (Rev. December 2025), Nuclear Decommissioning Funds: Part I and Part II (section 4951).

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120nd--2025.pdf (line 13a: 20%; Part II columns (g) 10%
and (h) 2 1/2% of the amount involved); i1120nd--2025.pdf (line 11 NOL, no carryback; initial taxes on
self-dealers and trustees; the trustee tax does not apply to an unwilling or reasonable-cause participation).

Entered: line amounts, the reviewed NOL deduction and Form 1062 amounts (lines 13b, 14f). Schedules L and M
are not built.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-ND"
CENT = Decimal("0.01")
SOURCES = {
    "f1120nd--2025.pdf": "0846e900f3f1b4ce588ab3adf23a3eb9992543b2dc0dd3bb86f844ad2cb7b76d",
    "i1120nd--2025.pdf": "2e235ec55428479795571eb32fa6ef948024d3d8d19bce0363d232e3249222a5",
}


def fund_return(*, entries, reviewed):
    require_reviewed(FORM, "1", reviewed)
    known = ("1", "2", "3", "5", "6", "7", "8", "11", "13b", "14a", "14b", "14c", "14e", "14f", "15")
    e = lines(FORM, entries, known, signed=("2", "3"))
    with localcontext(arithmetic_context()):
        l4 = e["1"] + e["2"] + e["3"]
        l9 = e["5"] + e["6"] + e["7"] + e["8"]
        l10 = l4 - l9
        if e["11"] > max(l10, ZERO):
            raise refuse(FORM, "11", "The NOL deduction is more than line 10.", "Reduce line 11.")
        l12 = l10 - e["11"]
        l13a = (max(l12, ZERO) * Decimal("0.20")).quantize(CENT, rounding=ROUND_HALF_UP)
        l14d = e["14a"] + e["14b"] - e["14c"]
        if l14d < ZERO:
            raise refuse(FORM, "14c", "The Form 4466 refund is more than lines 14a and 14b.", "Check lines 14a-14c.")
        l14z = l14d + e["14e"] + e["14f"]
        owed = l13a + e["13b"] + e["15"]
    return {**e, "4": l4, "9": l9, "10": l10, "12": l12, "13a": l13a, "14d": l14d, "14z": l14z,
            "16": max(owed - l14z, ZERO), "17": max(l14z - owed, ZERO), "sources": dict(SOURCES)}


def self_dealing_tax(*, acts, paid_7004="0.00", reviewed):
    """acts: list of {"act", "amount", "trustee_liable": True/False}."""
    require_reviewed(FORM, "Part II", reviewed)
    if not acts:
        raise refuse(FORM, "Part II", "No act of self-dealing was entered.", "Enter each act.")
    paid = amount(FORM, "4", "tax paid with Form 7004", paid_7004)
    rows = []
    with localcontext(arithmetic_context()):
        for a in acts:
            if not str(a.get("act") or "").strip() or not isinstance(a.get("trustee_liable"), bool):
                raise refuse(FORM, "Part II(a)", "Each act needs a number and a yes/no trustee_liable answer.",
                             "Review whether the trustee participated willingly and without reasonable cause.")
            f = amount(FORM, "Part II(f)", "amount involved", a.get("amount"))
            rows.append({"a": a["act"], "f": f,
                         "g": (f * Decimal("0.10")).quantize(CENT, rounding=ROUND_HALF_UP),
                         "h": (f * Decimal("0.025")).quantize(CENT, rounding=ROUND_HALF_UP)
                         if a["trustee_liable"] else ZERO})
        l1 = sum((r["g"] for r in rows), ZERO)
        l2 = sum((r["h"] for r in rows), ZERO)
        l3 = l1 + l2
    return {"rows": rows, "1": l1, "2": l2, "3": l3, "4": paid, "5": max(l3 - paid, ZERO),
            "6": max(paid - l3, ZERO), "sources": dict(SOURCES)}
