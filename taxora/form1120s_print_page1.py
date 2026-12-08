"""Draft text rendering for the reviewed 2025 Form 1120-S page 1."""

from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make


class Form1120SPrintError(DiagnosticError):
    """Structured refusal for incomplete Form 1120-S page-one output."""


def _refused(line, message, fix):
    raise Form1120SPrintError(make("blocker", "Form 1120-S", line, message, fix))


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


def _amount(line, value):
    if value is None:
        _refused(line, "Form 1120-S output contains a missing amount.",
                 "Recalculate the reviewed Form 1120-S result before printing.")
    try:
        return f"{Decimal(value):,.2f}"
    except Exception:
        _refused(line, "Form 1120-S output contains an invalid amount.",
                 "Recalculate the reviewed Form 1120-S result before printing.")


def render(lines, *, entity_name, ein, fileable=False):
    if not isinstance(lines, dict) or not entity_name or not ein:
        _refused("result", "Entity name, EIN and reviewed Form 1120-S lines are required.",
                 "Provide the reviewed entity identity and page-one result before printing.")
    if any(key not in lines for key in CAPTIONS):
        _refused("page 1", "Reviewed Form 1120-S page 1 is missing a line.",
                 "Recalculate the reviewed Form 1120-S page one before printing.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1120-S page 1 summary."]
    out += [f"Form 1120-S (2025) - {entity_name} - EIN {ein}", "-" * 82]
    for line, caption in CAPTIONS.items():
        out.append(f"  Line {line:>3}  {caption:<52} {_amount(line, lines[line]):>16}")
    return "\n".join(out) + "\n"
