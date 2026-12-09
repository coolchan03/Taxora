"""Reviewed Form 990-N (e-Postcard) eligibility checks.

This module deliberately answers only whether an organization may use Form
990-N for the reviewed tax year.  It does not prepare the e-Postcard or
replace the organization's filing obligation determination.

The reviewed rule is the IRS gross-receipts threshold of $50,000 or less for
small tax-exempt organizations.  Organizations that are not eligible for the
Form 990-N filing option are refused rather than routed to an estimated form.
"""

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money


class Form990DiagnosticError(DiagnosticError):
    """Backward-compatible structured refusal for Form 990 decisions."""


_THRESHOLD = money("50000.00")
_DISQUALIFYING_TYPES = {
    "private_foundation",
    "supporting_organization",
    "church",
    "church_controlled_organization",
    "integrated_auxiliary",
    "government_instrumentality",
}


def _refused(line, message, fix):
    raise Form990DiagnosticError(make("blocker", "Form 990", line, message, fix))


def _required(name, value):
    if value is None:
        _refused(
            name,
            f"Missing Form 990 input: {name}.",
            "Enter the reviewed organization fact before determining the filing form.",
        )
    return value


def _receipts(value):
    value = _required("gross receipts", value)
    try:
        amount = money(value)
    except ValueError as exc:
        _refused(
            "gross receipts",
            f"Invalid Form 990 gross receipts amount: {exc}",
            "Enter gross receipts as a nonnegative dollar amount.",
        )
    if amount < 0:
        _refused(
            "gross receipts",
            "Form 990 gross receipts cannot be negative.",
            "Reconcile gross receipts to the organization's reviewed books before filing.",
        )
    return amount


def form_990n_eligibility(*, tax_year, organization_type, gross_receipts,
                          terminated=False):
    """Return a reviewed Form 990-N eligibility decision.

    ``organization_type`` must be one of the normalized values documented in
    ``_DISQUALIFYING_TYPES`` or ``other_exempt_organization``.  The result is
    intentionally explicit so callers cannot mistake an ineligible result for
    a prepared return.
    """
    if not isinstance(tax_year, int) or isinstance(tax_year, bool):
        _refused(
            "tax year",
            "Form 990 tax year must be an integer.",
            "Enter the tax year for the reviewed annual filing period.",
        )
    if tax_year < 2010:
        _refused(
            "tax year",
            "Form 990-N eligibility is not reviewed for tax years before 2010.",
            "Select a supported tax year or complete a historical-source review.",
        )
    organization_type = _required("organization type", organization_type)
    if organization_type not in _DISQUALIFYING_TYPES | {"other_exempt_organization"}:
        _refused(
            "organization type",
            f"Unsupported Form 990 organization type: {organization_type!r}.",
            "Select a normalized organization type from the reviewed Form 990 scope.",
        )
    if terminated not in (True, False):
        _refused(
            "termination",
            "Form 990 termination status must be true or false.",
            "State whether the organization terminated during the tax year.",
        )
    receipts = _receipts(gross_receipts)
    if organization_type in _DISQUALIFYING_TYPES:
        _refused(
            "filing form",
            "This organization type is not eligible to use Form 990-N.",
            "Review the applicable Form 990, 990-EZ, or private-foundation filing requirement.",
        )
    if terminated:
        _refused(
            "termination",
            "A terminated organization cannot use this Form 990-N eligibility path.",
            "Review the final-return and termination filing instructions before filing.",
        )
    eligible = receipts <= _THRESHOLD
    return {
        "tax_year": tax_year,
        "organization_type": organization_type,
        "gross_receipts": receipts,
        "threshold": _THRESHOLD,
        "eligible": eligible,
        "filing_form": "990-N" if eligible else "990 or 990-EZ",
        "return_complete": False,
    }

def review_record(record):
    """Validate and calculate a reviewed Form 990-N eligibility record."""
    required={"tax_year","organization_type","gross_receipts","terminated"}
    if not isinstance(record, dict) or set(record) != required:
        raise Form990DiagnosticError(make("blocker", "Form 990", "review record",
            "Form 990-N review requires all eligibility fields.",
            "Provide tax year, organization type, gross receipts, and termination status."))
    return form_990n_eligibility(**record)
