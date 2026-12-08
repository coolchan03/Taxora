"""Draft text rendering for the reviewed 2025 Form 1041 calculation."""

from decimal import Decimal


class Form1041PrintError(ValueError):
    pass


PAGE1_CAPTIONS = {
    "9": "Total income",
    "16": "Total deductions",
    "17": "Adjusted total income",
    "18": "Income distribution deduction",
    "19": "Estate tax deduction",
    "20": "Qualified business income deduction",
    "21": "Exemption",
    "22": "Total deductions and exemption",
    "23": "Taxable income",
    "24": "Tax",
}
SCHEDULE_B_CAPTIONS = {
    "1": "Adjusted total income",
    "6": "Negative amount from page 1, line 4",
    "7": "Distributable net income",
    "11": "Total distributions",
    "13": "Deductions for distributions",
    "14": "Tentative distribution deduction",
    "15": "Income distribution deduction",
}


def _amount(value):
    if value is None:
        raise Form1041PrintError("Form 1041 output contains a missing amount.")
    try:
        return f"{Decimal(value):,.2f}"
    except Exception as exc:
        raise Form1041PrintError("Form 1041 output contains an invalid amount.") from exc


def render(result, *, entity_type, fileable=False):
    if not isinstance(result, dict) or not isinstance(entity_type, str) or not entity_type:
        raise Form1041PrintError("A reviewed Form 1041 result and entity type are required.")
    if any(key not in result for key in PAGE1_CAPTIONS):
        raise Form1041PrintError("Reviewed Form 1041 result is missing a page 1 line.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1041 summary."]
    out += [f"Form 1041 (2025) - {entity_type}", "-" * 78, "Page 1"]
    for line, caption in PAGE1_CAPTIONS.items():
        out.append(f"  Line {line:>2}  {caption:<42} {_amount(result[line]):>16}")
    schedule = result.get("schedule_b")
    if schedule is not None:
        if not isinstance(schedule, dict) or any(key not in schedule for key in SCHEDULE_B_CAPTIONS):
            raise Form1041PrintError("Reviewed Form 1041 result has an incomplete Schedule B.")
        out += ["", "Schedule B - Income Distribution Deduction"]
        for line, caption in SCHEDULE_B_CAPTIONS.items():
            out.append(f"  Line {line:>2}  {caption:<42} {_amount(schedule[line]):>16}")
    return "\n".join(out) + "\n"
