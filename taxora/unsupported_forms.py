"""Forms with no 2025 revision published by the IRS. For tax year 2025 they fail closed.

The IRS currently serves only 2026 revisions of these forms. Those must not be used for 2025 rules,
so a 2025 return that needs one of them is refused with a plain, specific message and is never
computed or printed. Only tax year 2025 is affected; 2024 and 2026 paths are unchanged.
"""
from taxora.diagnostics import refuse

UNSUPPORTED_2025 = {
    "8867": "Form 8867 (Paid Preparer's Due Diligence Checklist)",
    "5472": "Form 5472 (Information Return of a 25% Foreign-Owned U.S. Corporation)",
    "8858": "Form 8858 (Information Return of U.S. Persons With Respect to Foreign Disregarded Entities and Foreign Branches)",
    "8938": "Form 8938 (Statement of Specified Foreign Financial Assets)",
}


def message(form_number: str) -> str:
    """The plain refusal text the user sees for a form with no 2025 revision."""
    return (f"Form {form_number} has no 2025 revision published by the IRS; "
            "this return cannot be finished for 2025")


def is_unsupported_2025(tax_year, form_number: str) -> bool:
    return tax_year == 2025 and form_number in UNSUPPORTED_2025


def refuse_2025(form_number: str, form: str, line: str, fix: str):
    """Return a DiagnosticError (a ValueError) naming the form, the line and the fix.

    Callers raise the result. The fix says how to clear the blocker; the return cannot be
    completed for 2025 while the input that needs the form is entered.
    """
    if form_number not in UNSUPPORTED_2025:
        raise ValueError(f"Form {form_number} is not in the 2025 unsupported list.")
    return refuse(form, line, message(form_number), fix)
