"""Forms 1042 and 1042-S (2025): annual totals, tax due or overpayment, reconciliation and box arithmetic.

Sources (pinned, data/irs-niche-2025-pdf-sha256.json): f1042--2025.pdf, i1042--2025.pdf (lines 64b-64e:
the Record of Federal Tax Liability totals go to chapter 3, chapter 4 and the section 5000C excise),
f1042s--2025.pdf and i1042s--2025.pdf (box 10 adds boxes 7a and 8 and takes off the box 9 repayment).

The chapter 3 or 4 rate, treaty benefits and source rules are not judged: liabilities and withholding are
reviewed entries. Not built: deposits schedule, penalties, Schedule Q and printing.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM, SLIP = "Form 1042", "Form 1042-S"
SOURCES = {
    "f1042--2025.pdf": "b449abb3a0a56ce757ed51976d759970a398a6898a0f95d49664e15da6d8aabd",
    "i1042--2025.pdf": "c3398718c1b3780dd25912333eb9c6f0bf3fc5030bfc9fb93605f1542facd6ba",
    "f1042s--2025.pdf": "99c7ac417f5ce8626937e7d166a52e7e5e4531d6b3c6c784050f808a2f54aeb8",
    "i1042s--2025.pdf": "ea05b0106277558db5bf62ac05d0b462980cf130c7c1d961eece132dd0eca264",
}
ENTRY = ("62a", "62b1", "62b2", "63a", "63b1", "63b2", "63c1", "63c2", "63d", "64a", "65a", "65b", "66",
         "67a", "67b", "70b", "s2-1", "s2-2a", "s2-2b", "s2-2c", "s2-2d")


def _column(label, values):
    values = list(values)
    if len(values) != 12:
        raise refuse(FORM, "64", f"{label} needs twelve monthly totals.", "Enter 0 for empty months.")
    return sum((amount(FORM, "64", label, v) for v in values), ZERO)


def annual_return(*, chapter3_months, chapter4_months, entries, reviewed, procurement_payments="0",
                  variance_explanation=""):
    require_reviewed(FORM, "64", reviewed)
    v = lines(FORM, entries, ENTRY, signed=("64a",))
    out = dict(v)
    out["62c"] = v["62a"] + v["62b1"] + v["62b2"]
    out["63e"] = v["63a"] + v["63b1"] + v["63b2"] - v["63c1"] + v["63c2"] + v["63d"]
    out["64b"] = _column("chapter 3 liability", chapter3_months)
    out["64c"] = _column("chapter 4 liability", chapter4_months)
    payments = amount(FORM, "64d", "specified federal procurement payments", procurement_payments)
    out["64d"] = (payments * Decimal("0.02")).quantize(ZERO, ROUND_HALF_UP)
    out["64e"] = v["64a"] + out["64b"] + out["64c"] + out["64d"]
    out["68"] = v["65a"] + v["65b"] + v["66"] + v["67a"] + v["67b"]
    out["69"] = max(out["64e"] - out["68"], ZERO)
    over = max(out["68"] - out["64e"], ZERO)
    if v["70b"] > over:
        raise refuse(FORM, "70b", "The excise overpayment exceeds the whole overpayment.", "Correct line 70b.")
    out["70a"] = over - v["70b"]
    out["s2-2e"] = sum((v[f"s2-2{x}"] for x in "abcd"), ZERO)
    out["s2-3"] = v["s2-1"] + out["s2-2e"]
    out["s2-4"] = out["62c"]
    out["s2-5"] = out["s2-4"] - out["s2-3"]
    if out["s2-5"] and not str(variance_explanation).strip():
        raise refuse(FORM, "s2-6", "Section 2 shows a variance with no explanation.", "Explain line 5 on line 6.")
    return {"lines": out, "sources": dict(SOURCES)}


def slip(*, gross_income, reviewed, withholding_allowance="0", withheld="0", withheld_by_others="0",
         repaid="0"):
    require_reviewed(SLIP, "2", reviewed)
    gross = amount(SLIP, "2", "gross income", gross_income)
    allowance = amount(SLIP, "5", "withholding allowance", withholding_allowance)
    if allowance > gross:
        raise refuse(SLIP, "5", "The allowance exceeds gross income.", "Correct box 5.")
    a = amount(SLIP, "7a", "tax withheld", withheld)
    b = amount(SLIP, "8", "tax withheld by others", withheld_by_others)
    c = amount(SLIP, "9", "repaid tax", repaid)
    if c > a + b:
        raise refuse(SLIP, "9", "Repaid tax exceeds tax withheld.", "Correct box 9.")
    return {"boxes": {"2": gross, "5": allowance, "6": gross - allowance if allowance else None,
                      "7a": a, "8": b, "9": c, "10": a + b - c}, "sources": dict(SOURCES)}
