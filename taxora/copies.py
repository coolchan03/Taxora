"""Select which pages and attachments go into each printed copy of a return package.

Input is a print model, a dict with two lists:

    pages:       [{"id": str, "kind": str, "title": str, "body": str}, ...]
    attachments: [{"id": str, "title": str, "audience": [str, ...]}, ...]

Page kinds and their membership:
    return, schedule, worksheet, statement  -> government, client, preparer
    diagnostic, preparer_notes              -> preparer only
    review_notes                            -> preparer only (internal review; never client or government)

Attachment audience values name the copies an attachment may appear in
("government", "client", "preparer"). An attachment appears only in the copies
listed in its audience.

Rules enforced here:
- The government copy never includes preparer-only notes, diagnostics, or review notes.
- The client copy never includes internal review notes.
- Unknown page kinds or audience values raise ValueError (fail closed) rather than
  being guessed into a copy.

The function returns ids in model order, or by an explicit nonnegative ``sequence``
when supplied. Ties retain model order; the model is never mutated.
"""

from taxora.diagnostics import DiagnosticError, make

COPIES = ("government", "client", "preparer")

_PAGE_KIND_COPIES = {
    "return": frozenset(COPIES),
    "schedule": frozenset(COPIES),
    "worksheet": frozenset(COPIES),
    "statement": frozenset(COPIES),
    "diagnostic": frozenset({"preparer"}),
    "preparer_notes": frozenset({"preparer"}),
    "review_notes": frozenset({"preparer"}),
}

_AUDIENCE_VALUES = frozenset(COPIES)


def _refused(line, message, fix):
    raise DiagnosticError(make("blocker", "Return Package", line, message, fix))


def build_copies(model: dict) -> dict:
    """Return {"government": {"pages": [...], "attachments": [...]}, "client": ..., "preparer": ...}."""
    if not isinstance(model, dict):
        _refused("copy model", "Copy model must be a mapping.", "Provide the reviewed pages and attachments as a package model.")
    selection = {copy_name: {"pages": [], "attachments": []} for copy_name in COPIES}
    seen_ids = set()

    def ordered(items, label):
        indexed = []
        for index, item in enumerate(items):
            sequence = item.get("sequence") if isinstance(item, dict) else None
            if sequence is not None and (type(sequence) is not int or sequence < 0):
                _refused(item.get("id", label) if isinstance(item, dict) else label,
                         f"{label} sequence must be a nonnegative integer.",
                         "Assign a unique nonnegative sequence to this package item.")
            indexed.append((sequence is None, sequence if sequence is not None else index, index, item))
        return [item for _, _, _, item in sorted(indexed)]

    for page in ordered(model.get("pages", []), "page"):
        page_id = page.get("id") if isinstance(page, dict) else None
        if not isinstance(page_id, str) or not page_id:
            _refused("page", "Every page must have a non-empty string id.", "Provide a stable identifier for every package page.")
        if page_id in seen_ids:
            _refused(page_id, f"Duplicate copy-model id: {page_id!r}.", "Use a unique identifier for every page and attachment.")
        seen_ids.add(page_id)
        kind = page.get("kind")
        if kind not in _PAGE_KIND_COPIES:
            _refused(page_id, f"Unknown page kind: {kind!r}.", "Use a reviewed page kind: return, schedule, worksheet, statement, or preparer-only note.")
        for copy_name in COPIES:
            if copy_name in _PAGE_KIND_COPIES[kind]:
                selection[copy_name]["pages"].append(page_id)

    for attachment in ordered(model.get("attachments", []), "attachment"):
        attachment_id = attachment.get("id") if isinstance(attachment, dict) else None
        if not isinstance(attachment_id, str) or not attachment_id:
            _refused("attachment", "Every attachment must have a non-empty string id.", "Provide a stable identifier for every package attachment.")
        if attachment_id in seen_ids:
            _refused(attachment_id, f"Duplicate copy-model id: {attachment_id!r}.", "Use a unique identifier for every page and attachment.")
        seen_ids.add(attachment_id)
        audience = attachment.get("audience", [])
        if not isinstance(audience, list):
            _refused(attachment_id, "Attachment audience must be a list.", "Provide a list containing government, client, and/or preparer audiences.")
        if any(not isinstance(value, str) for value in audience):
            _refused(attachment_id, "Attachment audience values must be strings.", "Use only string audience names: government, client, or preparer.")
        unknown = [value for value in audience if value not in _AUDIENCE_VALUES]
        if unknown:
            _refused(attachment_id, f"Unknown attachment audience {unknown!r}.", "Use only government, client, or preparer audiences.")
        for copy_name in COPIES:
            if copy_name in audience:
                selection[copy_name]["attachments"].append(attachment_id)

    return selection
