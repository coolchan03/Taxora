"""Form 4952 (2025), Investment Interest Expense Deduction, lines 1-8.

Source (pinned, data/irs-2025-pdf-sha256.json): f4952--2025.pdf (form and instructions, one file).
Line 4a is gross investment income without disposition gains; 4d net gain from dispositions; 4e the
smaller of 4d or the net capital gain from those dispositions (entered); 4g the reviewed election,
"don't enter more than the sum of lines 4b and 4e"; 6 = 4h - 5, not below zero; 7 = 3 - 6, not below
zero; 8 = smaller of 3 or 6.

Not built (entered figures already reflect them): the line 4e/4g ordering election ("Elec."), Form 6198
at-risk split, AMT refigure, and the choice of return line for royalty or business interest.

tax_year=2026: f4952--2026.pdf (sha256 90b9fc0b...), same lines 1-8; line 2 is the 2025 line 7 and line 7 carries to 2027.
"""
from decimal import localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 4952"
SOURCES = {
    "f4952--2025.pdf": "5113c1669c7ca4ab49b3e6322c675e14f53d6053b49e59fea27677dbc210df03",
}

SOURCES_2026 = {
    "f4952--2026.pdf": "90b9fc0bd6778983521b61ed5c94cc5668e62af858e38e94a1a6fd4b631bfb6d",
}


def investment_interest(*, entries, reviewed, tax_year=2025):
    """entries: {"1", "2", "4a", "4b", "4d", "net_capital_gain", "4g", "5"}; missing lines are zero."""
    if tax_year not in (2025, 2026):
        raise refuse(FORM, "1", "Form 4952 is built for 2025 and 2026.", "Use tax year 2025 or 2026.")
    require_reviewed(FORM, "1", reviewed)
    e = lines(FORM, entries, ("1", "2", "4a", "4b", "4d", "net_capital_gain", "4g", "5"))
    if e["4b"] > e["4a"]:
        raise refuse(FORM, "4b", "Qualified dividends are more than line 4a.", "Check lines 4a and 4b.")
    with localcontext(arithmetic_context()):
        l3 = e["1"] + e["2"]
        l4c = e["4a"] - e["4b"]
        l4e = min(e["4d"], e["net_capital_gain"])
        l4f = e["4d"] - l4e
        if e["4g"] > e["4b"] + l4e:
            raise refuse(FORM, "4g", "The election is more than the sum of lines 4b and 4e.", "Reduce line 4g.")
        l4h = l4c + l4f + e["4g"]
        l6 = max(l4h - e["5"], ZERO)
        l7 = max(l3 - l6, ZERO)
    return {"1": e["1"], "2": e["2"], "3": l3, "4a": e["4a"], "4b": e["4b"], "4c": l4c, "4d": e["4d"],
            "4e": l4e, "4f": l4f, "4g": e["4g"], "4h": l4h, "5": e["5"], "6": l6, "7": l7,
            "8": min(l3, l6), "tax_year": tax_year,
            "sources": dict(SOURCES) if tax_year == 2025 else dict(SOURCES_2026)}
