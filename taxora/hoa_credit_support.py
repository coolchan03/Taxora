"""Supporting detail for Form 1120-H (2025) line 21 credits and line 22 recapture.

Source: Instructions for Form 1120-H (2025), https://www.irs.gov/instructions/i1120h
(read 2026-12-14), pinned in taxora/rules.py:
  line 21  "The association may qualify for the following tax credits." Foreign tax
           credit (Form 1118); general business credit (Form 3800). Associations
           generally cannot claim the investment credit; they can make the section
           6417 elective payment election (line 23f). "Enter the total applicable
           credits on line 21 and attach the appropriate form(s)."
  line 22  Recapture of the low-income housing credit, qualified electric vehicle
           credit or new markets credit is included in line 22; "To the right of the
           entry space, enter "LIHTC," "QEV," or "NMTC"; "recapture"; and the amount."
           "For details, see Form 4255, Certain Credit Recapture, Excessive Payments, and
           Penalties; Form 8611 ...; Regulations section 1.30-1 (regarding the qualified
           electric vehicle credit); Form 8874 ... or Form 8874-B". Form 4255 is listed
           for every kind; a QEV row may instead rest on a statement under Regulations
           section 1.30-1, since no QEV form is named.

Recapture of excessive elective payments from Form 4255 is also included in line 22,
but the instructions give no printed label for it, so it is refused here rather than
labelled by guess. Each detail row must be reviewed and source-linked, and the rows
must add up to the entered line 21 or line 22 recapture amount. Calculations only;
the credit amounts themselves come from the attached forms.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
SOURCE = "Instructions for Form 1120-H (2025), lines 21 and 22, https://www.irs.gov/instructions/i1120h"

CREDIT_FORMS = {"1118": "Foreign tax credit (Form 1118)",
                "3800": "General business credit (Form 3800)"}

RECAPTURE_KINDS = {
    "LIHTC": ("low-income housing credit", ("4255", "8611")),
    "QEV": ("qualified electric vehicle credit", ("4255", "Regulations section 1.30-1 statement")),
    "NMTC": ("new markets credit", ("4255", "8874", "8874-B")),
}
CREDIT_ROW = {"form", "amount", "source_id", "reviewed"}
RECAPTURE_ROW = {"kind", "amount", "support_form", "source_id", "reviewed"}


def _amount(label, value):
    if value is None or isinstance(value, bool):
        raise refuse('Hoa Credit Support', 'n/a', f"Form 1120-H {label} is required; a missing amount is not zero.", f"Form 1120-H {label} is required; a missing amount is not zero.")
    result = money(str(value) if isinstance(value, Decimal) else value)
    if result <= ZERO:
        raise refuse('Hoa Credit Support', 'n/a', f"Form 1120-H {label} must be a positive amount; leave out a row with no amount.", f"Form 1120-H {label} must be a positive amount; leave out a row with no amount.")
    return result


def _check_row(label, row, fields):
    if type(row) is not dict or set(row) != fields:
        raise refuse('Hoa Credit Support', 'n/a', f"Form 1120-H {label} needs exactly: {', '.join(sorted(fields))}.", f"Form 1120-H {label} needs exactly: {', '.join(sorted(fields))}.")
    if row["reviewed"] is not True:
        raise refuse('Hoa Credit Support', 'n/a', f"Form 1120-H {label} must be reviewed before it is used.", f"Form 1120-H {label} must be reviewed before it is used.")
    if type(row["source_id"]) is not str or not row["source_id"].strip():
        raise refuse('Hoa Credit Support', 'n/a', f"Form 1120-H {label} needs a source_id for its supporting form.", f"Form 1120-H {label} needs a source_id for its supporting form.")
    source = row["source_id"]
    if not source.isprintable() or source.strip() != source or "|" in source:
        raise refuse('Hoa Credit Support', 'n/a', "Use a single printable source ID without | or surrounding spaces.", "Use a single printable source ID without | or surrounding spaces.")
    if any(type(row[key]) is not str for key in fields - {"amount", "reviewed", "source_id"}):
        raise refuse('Hoa Credit Support', 'n/a', f"Form 1120-H {label} requires text for form and credit identifiers.", f"Form 1120-H {label} requires text for form and credit identifiers.")


def line21_credit_support(*, entered_line21, rows):
    """Tie the entered line 21 total to reviewed credit rows from Form 1118 or Form 3800."""
    total_entered = money(entered_line21) if entered_line21 is not None else None
    if total_entered is None or total_entered < ZERO:
        raise refuse('Hoa Credit Support', '21', "Form 1120-H line 21 must be entered as zero or a positive amount.", "Form 1120-H line 21 must be entered as zero or a positive amount.")
    if type(rows) is not list:
        raise refuse('Hoa Credit Support', '21', "Form 1120-H line 21 credit rows must be a list.", "Form 1120-H line 21 credit rows must be a list.")
    totals, seen = {}, set()
    for i, row in enumerate(rows, 1):
        _check_row(f"line 21 credit row {i}", row, CREDIT_ROW)
        form = row["form"]
        if form not in CREDIT_FORMS:
            raise refuse('Hoa Credit Support', '21', f"Form 1120-H line 21 credit from Form {form} is not listed in the 2025 instructions.", f"Form 1120-H line 21 credit from Form {form} is not listed in the 2025 instructions.")
        if row["source_id"] in seen:
            raise refuse('Hoa Credit Support', '21', "Each line 21 credit row needs its own source_id.", "Each line 21 credit row needs its own source_id.")
        seen.add(row["source_id"])
        totals[form] = totals.get(form, ZERO) + _amount(f"line 21 Form {form} credit", row["amount"])
    computed = sum(totals.values(), ZERO)
    if computed != total_entered:
        raise refuse('Hoa Credit Support', '21', f"Form 1120-H line 21 credit rows total {computed}, not the entered {total_entered}.", f"Form 1120-H line 21 credit rows total {computed}, not the entered {total_entered}.")
    return {"line21": computed,
            "by_form": {CREDIT_FORMS[f]: totals[f] for f in sorted(totals)},
            "attachments": tuple(f"Form {f}" for f in sorted(totals)),
            "source": SOURCE}


def line22_recapture_support(*, entered_recapture, rows):
    """Tie the entered line 22 recapture to reviewed rows and build the printed notations."""
    total_entered = money(entered_recapture) if entered_recapture is not None else None
    if total_entered is None or total_entered < ZERO:
        raise refuse('Hoa Credit Support', '22', "Form 1120-H line 22 recapture must be entered as zero or a positive amount.", "Form 1120-H line 22 recapture must be entered as zero or a positive amount.")
    if type(rows) is not list:
        raise refuse('Hoa Credit Support', '22', "Form 1120-H line 22 recapture rows must be a list.", "Form 1120-H line 22 recapture rows must be a list.")
    totals, attachments, seen = {}, set(), set()
    for i, row in enumerate(rows, 1):
        _check_row(f"line 22 recapture row {i}", row, RECAPTURE_ROW)
        kind = row["kind"]
        if kind == "excessive_payments":
            raise refuse('Hoa Credit Support', 'n/a', "Recapture of excessive elective payments (Form 4255) has no printed label in the "
                             "2025 Form 1120-H instructions; it is not built here.", "Recapture of excessive elective payments (Form 4255) has no printed label in the "
                             "2025 Form 1120-H instructions; it is not built here.")
        if kind not in RECAPTURE_KINDS:
            raise refuse('Hoa Credit Support', '22', f"Form 1120-H line 22 recapture kind must be one of {', '.join(RECAPTURE_KINDS)}.", f"Form 1120-H line 22 recapture kind must be one of {', '.join(RECAPTURE_KINDS)}.")
        name, forms = RECAPTURE_KINDS[kind]
        if row["support_form"] not in forms:
            raise refuse('Hoa Credit Support', 'n/a', f"{kind} recapture support must be one of: {', '.join(forms)}.", f"{kind} recapture support must be one of: {', '.join(forms)}.")
        if row["source_id"] in seen:
            raise refuse('Hoa Credit Support', '22', "Each line 22 recapture row needs its own source_id.", "Each line 22 recapture row needs its own source_id.")
        seen.add(row["source_id"])
        totals[kind] = totals.get(kind, ZERO) + _amount(f"line 22 {name} recapture", row["amount"])
        sf = row["support_form"]
        attachments.add(sf if not sf[0].isdigit() else f"Form {sf}")
    computed = sum(totals.values(), ZERO)
    if computed != total_entered:
        raise refuse('Hoa Credit Support', '22', f"Form 1120-H line 22 recapture rows total {computed}, not the entered {total_entered}.", f"Form 1120-H line 22 recapture rows total {computed}, not the entered {total_entered}.")
    notations = tuple(f"{kind} recapture {totals[kind]:.2f}" for kind in RECAPTURE_KINDS if kind in totals)
    return {"recapture": computed, "notations": notations,
            "attachments": tuple(sorted(attachments)), "source": SOURCE}
