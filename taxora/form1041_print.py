"""Draft text rendering for the reviewed 2025 Form 1041 calculation."""

from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make


class Form1041PrintError(DiagnosticError):
    """Structured refusal for incomplete Form 1041 draft output."""


def _refused(line, message, fix):
    raise Form1041PrintError(make("blocker", "Form 1041", line, message, fix))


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
SCHEDULE_G_CAPTIONS = {
    "1a": "Tax",
    "9": "Total tax",
}


def _amount(line, value):
    if value is None:
        _refused(line, "Form 1041 output contains a missing amount.",
                 "Recalculate the reviewed Form 1041 result before printing.")
    try:
        return f"{Decimal(value):,.2f}"
    except Exception:
        _refused(line, "Form 1041 output contains an invalid amount.",
                 "Recalculate the reviewed Form 1041 result before printing.")


def render(result, *, entity_type, fileable=False):
    if not isinstance(result, dict) or not isinstance(entity_type, str) or not entity_type:
        _refused("result", "A reviewed Form 1041 result and entity type are required.",
                 "Provide the reviewed Form 1041 result and entity type before printing.")
    if any(key not in result for key in PAGE1_CAPTIONS):
        _refused("page 1", "Reviewed Form 1041 result is missing a page 1 line.",
                 "Recalculate the reviewed Form 1041 result before printing.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1041 summary."]
    out += [f"Form 1041 (2025) - {entity_type}", "-" * 78, "Page 1"]
    for line, caption in PAGE1_CAPTIONS.items():
        out.append(f"  Line {line:>2}  {caption:<42} {_amount(line, result[line]):>16}")
    schedule = result.get("schedule_b")
    if schedule is not None:
        if not isinstance(schedule, dict) or any(key not in schedule for key in SCHEDULE_B_CAPTIONS):
            _refused("Schedule B", "Reviewed Form 1041 result has an incomplete Schedule B.",
                     "Recalculate Schedule B before printing the Form 1041 draft.")
        out += ["", "Schedule B - Income Distribution Deduction"]
        for line, caption in SCHEDULE_B_CAPTIONS.items():
            out.append(f"  Line {line:>2}  {caption:<42} {_amount('Schedule B ' + line, schedule[line]):>16}")
    schedule_g = result.get("schedule_g")
    if schedule_g is not None:
        if not isinstance(schedule_g, dict) or any(key not in schedule_g for key in SCHEDULE_G_CAPTIONS):
            _refused("Schedule G", "Reviewed Form 1041 result has an incomplete Schedule G.",
                     "Recalculate Schedule G before printing the Form 1041 draft.")
        try:
            schedule_g_total = Decimal(schedule_g["9"])
            page_one_tax = Decimal(result["24"])
        except Exception:
            _refused("Schedule G", "Reviewed Form 1041 Schedule G contains an invalid amount.",
                     "Recalculate Schedule G with valid reviewed amounts before printing.")
        if schedule_g_total != page_one_tax:
            _refused("24", "Form 1041 page 1 line 24 does not agree with Schedule G line 9.",
                     "Reconcile the reviewed Schedule G total tax to Form 1041 page 1 line 24 before printing.")
        out += ["", "Schedule G - Tax Computation"]
        for line, caption in SCHEDULE_G_CAPTIONS.items():
            out.append(f"  Line {line:>2}  {caption:<42} {_amount('Schedule G ' + line, schedule_g[line]):>16}")
    return "\n".join(out) + "\n"
