"""Schedule B (Form 990) (Rev. December 2024): which contributors must be listed (Parts I-II test).

Sources (pinned, data/irs-niche-2025-pdf-sha256.json): f990ezb.pdf (General Rule $5,000 or more; special
rules) and i990sb.pdf (contributions under $1,000 may be disregarded for the General Rule; a 501(c)(3)
that meets the 33 1/3% test lists only contributors of $5,000 or more that are also more than 2% of Form
990 line 1h or 990-EZ line 1; names and addresses are required only for 501(c)(3), 4947(a)(1), private
foundations and section 527 organizations, others enter "N/A").

Not built: section 501(c)(7), (8) and (10) exclusively-religious-purpose special rules (refused), Parts
II and III property detail, and the political-organization section 527(j) paid statement.
"""
from decimal import Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, require_reviewed

FORM = "Schedule B (Form 990)"
GENERAL = Decimal("5000.00")
DISREGARD = Decimal("1000.00")
SOURCES = {
    "f990ezb.pdf": "1ee6d5c5b3ed37882e04a8176dedd0d240fe0fa30cfb95a83ac69067b94f61f6",
    "i990sb.pdf": "8daa4d0b82f7bd76b7cb32a0f0e1522b0158f3665cd9579e6970c352ba64b35a",
}
NAMED = ("501c3", "4947a1", "private-foundation", "527")
TYPES = NAMED + ("other",)


def contributors_to_list(*, organization, filer, contributions, meets_third_support_test=False,
                         line_1h=None, reviewed):
    """contributions: list of {"contributor", "amount", "noncash": bool}; several rows per contributor allowed."""
    require_reviewed(FORM, "I", reviewed)
    if organization in ("501c7", "501c8", "501c10"):
        raise refuse(FORM, "Special Rules", "The 501(c)(7), (8) and (10) rules are not built.",
                     "Prepare Schedule B from the instructions for this organization.")
    if organization not in TYPES:
        raise refuse(FORM, "Organization type", "Organization type is missing.", "Choose " + ", ".join(TYPES) + ".")
    if filer not in ("990", "990-EZ", "990-PF"):
        raise refuse(FORM, "Filer", "Filer must be 990, 990-EZ or 990-PF.", "Choose the return.")
    special = bool(meets_third_support_test)
    if special and (organization != "501c3" or filer == "990-PF"):
        raise refuse(FORM, "Special Rules", "The 33 1/3% special rule is only for a 501(c)(3) filing 990 or 990-EZ.",
                     "Clear the support test answer.")
    if special and line_1h is None:
        raise refuse(FORM, "Special Rules", "Total contributions (line 1h or EZ line 1) are needed.", "Enter them.")
    totals = {}
    with localcontext(arithmetic_context()):
        for row in contributions or ():
            name = str(row.get("contributor") or "").strip()
            if not name:
                raise refuse(FORM, "I(b)", "A contribution has no contributor.",
                             "Enter the donor, or anonymous only when the donor is unknown.")
            value = amount(FORM, "I(c)", "contribution", row.get("amount"))
            t = totals.setdefault(name, {"total": ZERO, "counted": ZERO, "noncash": False})
            t["total"] += value
            if value >= DISREGARD:
                t["counted"] += value
            t["noncash"] = t["noncash"] or bool(row.get("noncash"))
        floor = None
        if special:
            floor = amount(FORM, "1h", "total contributions", line_1h) * Decimal("0.02")
        listed = []
        for name, t in totals.items():
            if special:
                include = t["total"] >= GENERAL and t["total"] > floor
            else:
                include = t["counted"] >= GENERAL
            if include:
                listed.append({"number": len(listed) + 1,
                               "name": name if organization in NAMED else "N/A",
                               "total": t["total"], "part_II": t["noncash"]})
    return {"schedule_b_required": bool(listed), "listed": listed, "two_percent": floor,
            "rule": "special-33-1/3" if special else "general", "sources": dict(SOURCES)}
