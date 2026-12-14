"""Printable line summary for Form 1120-H (2025), lines 1-25, with the form's printed labels.

Labels are the 2025 Form 1120-H line captions (source: IRS Form 1120-H 2025, pinned in
taxora/rules.py _SOURCE_META). Any line without a value prints MISSING, never 0.00.
The page is marked DRAFT unless the return is fileable; this renderer does not decide
filing and does not produce the official government copy.
"""
from decimal import Decimal

from taxora.money import money

LINES = (
    ("1", "Dividends"),
    ("2", "Taxable interest"),
    ("3", "Gross rents"),
    ("4", "Gross royalties"),
    ("5", "Capital gain net income (attach Schedule D (Form 1120))"),
    ("6", "Net gain or (loss) from Form 4797, Part II, line 17 (attach Form 4797)"),
    ("7", "Other income (excluding exempt function income) (attach statement)"),
    ("8", "Gross income (excluding exempt function income). Add lines 1 through 7"),
    ("9", "Salaries and wages"),
    ("10", "Repairs and maintenance"),
    ("11", "Rents"),
    ("12", "Taxes and licenses"),
    ("13", "Interest"),
    ("14", "Depreciation (attach Form 4562)"),
    ("15", "Other deductions (attach statement)"),
    ("16", "Total deductions. Add lines 9 through 15"),
    ("17", "Taxable income before specific deduction of $100. Subtract line 16 from line 8"),
    ("18", "Specific deduction of $100"),
    ("19", "Taxable income. Subtract line 18 from line 17"),
    ("20", "Enter 30% (0.30) of line 19 (timeshare: 32%)"),
    ("21", "Tax credits"),
    ("22", "Total tax. Subtract line 21 from line 20"),
    ("23g", "Total payments and credits. Combine lines 23a through 23f"),
    ("24", "Amount owed. Subtract line 23g from line 22"),
    ("25", "Overpayment. Subtract line 22 from line 23g"),
)


def _value(lines: dict, key: str) -> str:
    raw = lines.get(key)
    if raw is None:
        return "MISSING"
    return str(money(raw))


def render(lines: dict, *, tax_year: int, entity_name: str, ein: str, fileable: bool) -> str:
    """Return the printable text. lines maps printed line keys (for example "8", "23g") to money strings."""
    out = []
    banner = "" if fileable else "DRAFT - NOT FOR FILING. Section 528 qualification and attachments are not validated.\n"
    out.append(banner + f"Form 1120-H (2025 instructions applied) - tax year {tax_year}")
    out.append(f"Name: {entity_name}    EIN: {ein}")
    out.append("-" * 78)
    for key, label in LINES:
        value = _value(lines, key)
        out.append(f"{key:>4}  {label:<70} {value:>12}")
    out.append("-" * 78)
    if any(_value(lines, k) == "MISSING" for k, _ in LINES):
        out.append("One or more lines are MISSING; the return is incomplete.")
    return "\n".join(out) + "\n"
