"""Non-fileable draft summary for the reviewed Form 990-N eligibility decision."""

from decimal import Decimal

from .diagnostics import DiagnosticError, make


class Form990NPrintError(DiagnosticError):
    """Form 990-N eligibility output cannot be rendered."""


def _refused(line, message, fix):
    raise Form990NPrintError(make("blocker", "Form 990", line, message, fix))


def render(result, *, fileable=False):
    """Render a human-review summary; Form 990-N output is never fileable here."""
    if fileable:
        _refused("filing", "Form 990-N is an e-Postcard eligibility decision, not an official PDF package.",
                 "Use the reviewed eligibility result to complete the authorized e-Postcard workflow.")
    if not isinstance(result, dict):
        _refused("result", "A reviewed Form 990-N eligibility result is required.",
                 "Run the Form 990-N eligibility calculation before printing.")
    required = ("tax_year", "organization_type", "gross_receipts", "threshold",
                "eligible", "filing_form")
    if any(key not in result for key in required):
        _refused("result", "The Form 990-N eligibility result is incomplete.",
                 "Recalculate eligibility before rendering the review summary.")
    try:
        receipts = f"{Decimal(result['gross_receipts']):,.2f}"
        threshold = f"{Decimal(result['threshold']):,.2f}"
    except Exception:
        _refused("gross receipts", "Form 990-N output contains an invalid amount.",
                 "Recalculate eligibility with reviewed decimal amounts.")
    status = "ELIGIBLE" if result["eligible"] else "NOT ELIGIBLE"
    return ("DRAFT - NOT FOR FILING. Form 990-N eligibility review.\n"
            "Form 990-N (e-Postcard)\n"
            "-" * 58 + "\n"
            f"Tax year                 {result['tax_year']}\n"
            f"Organization type        {result['organization_type']}\n"
            f"Gross receipts           ${receipts}\n"
            f"Reviewed threshold       ${threshold}\n"
            f"Eligibility               {status}\n"
            f"Review filing route      {result['filing_form']}\n")
