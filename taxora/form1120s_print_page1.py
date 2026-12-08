"""Draft text rendering for the reviewed 2025 Form 1120-S page 1."""

from decimal import Decimal


class Form1120SPrintError(ValueError):
    pass


CAPTIONS = {
    "1c": "Gross receipts or sales less returns and allowances",
    "3": "Gross profit",
    "6": "Total income (loss)",
    "21": "Total deductions",
    "22": "Ordinary business income (loss)",
    "23c": "Total tax",
    "24z": "Total payments and credits",
    "25": "Estimated tax penalty",
    "26": "Amount owed",
    "27": "Overpayment",
}


def _amount(value):
    if value is None:
        raise Form1120SPrintError("Form 1120-S output contains a missing amount.")
    try:
        return f"{Decimal(value):,.2f}"
    except Exception as exc:
        raise Form1120SPrintError("Form 1120-S output contains an invalid amount.") from exc


def render(lines, *, entity_name, ein, fileable=False):
    if not isinstance(lines, dict) or not entity_name or not ein:
        raise Form1120SPrintError("Entity name, EIN and reviewed Form 1120-S lines are required.")
    if any(key not in lines for key in CAPTIONS):
        raise Form1120SPrintError("Reviewed Form 1120-S page 1 is missing a line.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1120-S page 1 summary."]
    out += [f"Form 1120-S (2025) - {entity_name} - EIN {ein}", "-" * 82]
    for line, caption in CAPTIONS.items():
        out.append(f"  Line {line:>3}  {caption:<52} {_amount(lines[line]):>16}")
    return "\n".join(out) + "\n"
