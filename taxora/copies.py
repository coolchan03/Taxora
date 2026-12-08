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


def build_copies(model: dict) -> dict:
    """Return {"government": {"pages": [...], "attachments": [...]}, "client": ..., "preparer": ...}."""
    if not isinstance(model, dict):
        raise ValueError("copy model must be a mapping")
    selection = {copy_name: {"pages": [], "attachments": []} for copy_name in COPIES}
    seen_ids = set()

    def ordered(items, label):
        indexed = []
        for index, item in enumerate(items):
            sequence = item.get("sequence") if isinstance(item, dict) else None
            if sequence is not None and (type(sequence) is not int or sequence < 0):
                raise ValueError(f"{label} sequence must be a nonnegative integer")
            indexed.append((sequence is None, sequence if sequence is not None else index, index, item))
        return [item for _, _, _, item in sorted(indexed)]

    for page in ordered(model.get("pages", []), "page"):
        page_id = page.get("id") if isinstance(page, dict) else None
        if not isinstance(page_id, str) or not page_id:
            raise ValueError("every page must have a non-empty string id")
        if page_id in seen_ids:
            raise ValueError(f"duplicate copy-model id: {page_id!r}")
        seen_ids.add(page_id)
        kind = page.get("kind")
        if kind not in _PAGE_KIND_COPIES:
            raise ValueError(f"unknown page kind: {kind!r} (page {page.get('id')!r})")
        for copy_name in COPIES:
            if copy_name in _PAGE_KIND_COPIES[kind]:
                selection[copy_name]["pages"].append(page_id)

    for attachment in ordered(model.get("attachments", []), "attachment"):
        attachment_id = attachment.get("id") if isinstance(attachment, dict) else None
        if not isinstance(attachment_id, str) or not attachment_id:
            raise ValueError("every attachment must have a non-empty string id")
        if attachment_id in seen_ids:
            raise ValueError(f"duplicate copy-model id: {attachment_id!r}")
        seen_ids.add(attachment_id)
        audience = attachment.get("audience", [])
        unknown = [value for value in audience if value not in _AUDIENCE_VALUES]
        if unknown:
            raise ValueError(f"unknown audience {unknown!r} (attachment {attachment.get('id')!r})")
        for copy_name in COPIES:
            if copy_name in audience:
                selection[copy_name]["attachments"].append(attachment_id)

    return selection
