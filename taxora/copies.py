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

The function returns ids in model order and never mutates the model.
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
    selection = {copy_name: {"pages": [], "attachments": []} for copy_name in COPIES}

    for page in model.get("pages", []):
        kind = page.get("kind")
        if kind not in _PAGE_KIND_COPIES:
            raise ValueError(f"unknown page kind: {kind!r} (page {page.get('id')!r})")
        for copy_name in COPIES:
            if copy_name in _PAGE_KIND_COPIES[kind]:
                selection[copy_name]["pages"].append(page["id"])

    for attachment in model.get("attachments", []):
        audience = attachment.get("audience", [])
        unknown = [value for value in audience if value not in _AUDIENCE_VALUES]
        if unknown:
            raise ValueError(f"unknown audience {unknown!r} (attachment {attachment.get('id')!r})")
        for copy_name in COPIES:
            if copy_name in audience:
                selection[copy_name]["attachments"].append(attachment["id"])

    return selection
