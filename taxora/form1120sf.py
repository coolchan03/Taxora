"""Form 1120-SF (Rev. December 2025), U.S. Income Tax Return for Settlement Funds, lines 1-19.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1120sf--2025.pdf (line 15: 37%); i1120sf--2025.pdf
(line 12: the net operating loss deduction may not exceed the fund's taxable income).

A negative line 14 gives zero tax. Refused: an NOL deduction above the income before it. Entered: line amounts, the Form 2220 penalty (line 17). Schedule D,
Schedule L and the additional information questions are not built.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, lines, require_reviewed

FORM = "Form 1120-SF"
RATE = Decimal("0.37")
SOURCES = {
    "f1120sf--2025.pdf": "9ab41d0667c0430d16a8132bd441bd8fbc636f500bcb0740d71df2b9b6f1bca6",
    "i1120sf--2025.pdf": "39a3a800aba8bb28a597cca270b8938f2c1428c81899a2e2e85f25df78fd8568",
}


def settlement_fund_return(*, entries, reviewed):
    require_reviewed(FORM, "1", reviewed)
    known = ("1", "2", "3", "4", "5", "7", "8", "9", "10", "11", "12", "16a", "16b", "16c", "16e", "17")
    e = lines(FORM, entries, known, signed=("3", "4", "5"))
    with localcontext(arithmetic_context()):
        l6 = sum((e[k] for k in ("1", "2", "3", "4", "5")), ZERO)
        before_nol = l6 - sum((e[k] for k in ("7", "8", "9", "10", "11")), ZERO)
        if e["12"] > max(before_nol, ZERO):
            raise refuse(FORM, "12", "The NOL deduction is more than the fund's taxable income.", "Reduce line 12.")
        l13 = sum((e[k] for k in ("7", "8", "9", "10", "11", "12")), ZERO)
        l14 = l6 - l13
        l15 = (max(l14, ZERO) * RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        l16d = e["16a"] + e["16b"] - e["16c"]
        if l16d < ZERO:
            raise refuse(FORM, "16c", "The Form 4466 refund is more than lines 16a and 16b.", "Check lines 16a-16c.")
        l16f = l16d + e["16e"]
        owed = l15 + e["17"]
    return {**e, "6": l6, "13": l13, "14": l14, "15": l15, "16d": l16d, "16f": l16f,
            "18": max(owed - l16f, ZERO), "19": max(l16f - owed, ZERO), "sources": dict(SOURCES)}
