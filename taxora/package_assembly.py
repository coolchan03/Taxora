"""Fail-closed return-package envelope built on the copy selector."""

from .copies import _PAGE_KIND_COPIES, build_copies
from .diagnostics import DiagnosticError, make


class PackageAssemblyError(DiagnosticError):
    """A return package cannot be assembled from the supplied print model."""


def _refused(line, message, fix):
    raise PackageAssemblyError(make("blocker", "Return package", line, message, fix))


def assemble_package(*, form, tax_year, model, fileable=False):
    """Return a validated package envelope and three copy selections.

    This does not claim that page bodies are official IRS PDFs.  It provides
    the common identity, ordering, audience, and filing-state contract that
    official form adapters must satisfy before they can be attached later.
    """
    if not isinstance(form, str) or not form.strip():
        _refused("form", "A return package requires a form identifier.",
                 "Provide the verified primary form identifier before assembly.")
    if type(tax_year) is not int or tax_year < 2010:
        _refused("tax year", "Return package tax year is invalid.",
                 "Provide a supported integer tax year for the package.")
    if type(fileable) is not bool:
        _refused("filing state", "Return package fileable state must be true or false.",
                 "Set fileable explicitly after review is complete.")
    if not isinstance(model, dict) or not isinstance(model.get("pages"), list):
        _refused("pages", "Return package print model must contain a pages list.",
                 "Provide the reviewed pages before assembling copies.")
    page_ids = []
    for page in model["pages"]:
        if not isinstance(page, dict):
            _refused("pages", "Every return package page must be an object.",
                     "Provide page objects with stable IDs and page kinds.")
        page_id = page.get("id")
        if not isinstance(page_id, str) or not page_id.strip():
            _refused("pages", "Every return package page requires a stable ID.",
                     "Assign a non-empty stable ID to each page before assembly.")
        if page_id in page_ids:
            _refused("pages", f"Return package page ID {page_id!r} is duplicated.",
                     "Give each package page a unique stable ID before assembly.")
        page_ids.append(page_id)
        if page.get("kind") not in _PAGE_KIND_COPIES:
            _refused(page_id, "Return package page kind is unsupported.",
                     "Use return, schedule, or diagnostic for each package page.")
    if "attachments" in model and not isinstance(model["attachments"], list):
        _refused("attachments", "Return package print model attachments must be a list.",
                 "Provide reviewed package attachments as a list before assembly.")
    return_pages = [page for page in model["pages"]
                    if isinstance(page, dict) and page.get("kind") == "return"]
    if not return_pages:
        _refused("primary return", "Return package has no primary return page.",
                 "Add the verified primary return page before assembly.")
    diagnostics = [page for page in model["pages"]
                   if isinstance(page, dict) and page.get("kind") == "diagnostic"]
    if fileable and diagnostics:
        _refused("diagnostics", "A package with unresolved diagnostics cannot be fileable.",
                 "Resolve preparer diagnostics or assemble the package as a draft.")
    if fileable:
        catalog = None
        if form.strip().removeprefix("Form ") == "1040" and tax_year == 2025:
            from .attachment_catalog import attachment_metadata
            catalog = attachment_metadata
        government_attachments = [attachment for attachment in model.get("attachments", [])
                                  if isinstance(attachment, dict)
                                  and "government" in attachment.get("audience", [])]
        sequences = []
        for attachment in government_attachments:
            sequence = attachment.get("sequence")
            if type(sequence) is not int or sequence < 0:
                _refused("attachments", "Fileable government attachments require reviewed IRS order numbers.",
                         "Assign a nonnegative sequence to every government attachment before filing.")
            if catalog is not None and "name" in attachment:
                try:
                    metadata = catalog("1040", 2025, attachment["name"])
                except ValueError as exc:
                    _refused("attachments", str(exc),
                             "Use a named attachment from the reviewed 2025 Form 1040 catalog.")
                if sequence != metadata["order"]:
                    _refused("attachments", f"Attachment {attachment['name']!r} uses order {sequence}, "
                             f"but the reviewed catalog requires order {metadata['order']}.",
                             "Use the reviewed Form 1040 attachment order before filing.")
            sequences.append(sequence)
        if len(sequences) != len(set(sequences)):
            _refused("attachments", "Government attachment sequence numbers must be unique.",
                     "Reconcile the IRS assembly order so each government attachment has one sequence number.")
    try:
        copies = build_copies(model)
    except DiagnosticError:
        raise
    except ValueError as exc:
        _refused("copy model", str(exc),
                 "Correct the page and attachment identity/audience data before assembly.")
    return {"schema": "taxora/return-package/1", "form": form.strip(),
            "tax_year": tax_year, "fileable": fileable,
            "copies": copies, "return_complete": False}
