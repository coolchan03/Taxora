"""Reviewed government-attachment catalogs.

Only catalogs backed by a source-reviewed printed sequence are exposed here.
Callers must treat an absent catalog as unsupported rather than guessing an IRS
assembly order.
"""

from .form1040_print import ATTACHMENT_SOURCES, ATTACHMENT_TITLES, validate_attachment_catalog


def reviewed_attachment_catalog(form, tax_year):
    """Return immutable reviewed attachment metadata for a form and year.

    Each row contains the printed attachment name, sequence label, title, and
    source PDF filename.  Unsupported form/year pairs fail closed.
    """
    if form == "1040" and tax_year == 2025:
        validate_attachment_catalog()
        return tuple({"name": name, "sequence": sequence, "title": title,
                      "source": ATTACHMENT_SOURCES[name]}
                     for name, (sequence, title) in ATTACHMENT_TITLES.items())
    raise ValueError(f"No reviewed attachment catalog is installed for {tax_year} Form {form}.")


def attachment_metadata(form, tax_year, name):
    """Return one reviewed attachment row, refusing unknown names."""
    for row in reviewed_attachment_catalog(form, tax_year):
        if row["name"] == name:
            return row
    raise ValueError(f"Attachment {name!r} is not in the reviewed {tax_year} Form {form} catalog.")
