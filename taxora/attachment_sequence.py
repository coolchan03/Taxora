"""Government attachment sequence validation for 2025 Form 1040 packages (queue item 103).

Gate: fileable government attachments require unique, nonnegative, reviewed sequence numbers and,
when an attachment is named, its order must match the source-backed 2025 Form 1040 catalog order.

Source (read-only, references/federal/irs/2025): each attachment's printed "Attachment Sequence No."
was read from page 1 of the form PDF and matches taxora/form1040_print.py ATTACHMENT_TITLES:
  Schedule 1 01 (f1040s1), Schedule 1-A 1A (f1040s1a), Schedule 2 02, Schedule 3 03,
  Schedule A 07, Schedule B 08, Schedule C 09, Schedule D 12, Form 8949 12A, Schedule E 13,
  Schedule SE 17, Schedule 8812 47.
Refused with ValueError; the caller maps the message to a blocking diagnostic.
"""
from taxora.form1040_print import ATTACHMENT_TITLES

CATALOG_ORDER = list(ATTACHMENT_TITLES.keys())


def validate_attachment_sequence(attachments) -> None:
    if type(attachments) is not list:
        raise ValueError("Attachments must be a list.")
    seen = set()
    named = []
    for item in attachments:
        if type(item) is not dict:
            raise ValueError("Each attachment must be an object.")
        seq = item.get("sequence")
        if type(seq) is not int or isinstance(seq, bool) or seq < 0:
            raise ValueError("Attachment sequence must be a nonnegative integer.")
        if seq in seen:
            raise ValueError(f"Duplicate attachment sequence {seq}.")
        seen.add(seq)
        name = item.get("name")
        if name is not None:
            if name not in CATALOG_ORDER:
                raise ValueError(f"Attachment {name!r} is not in the 2025 Form 1040 catalog.")
            named.append((seq, CATALOG_ORDER.index(name)))
    named.sort()
    catalog_positions = [pos for _, pos in named]
    if catalog_positions != sorted(catalog_positions):
        raise ValueError("Named attachments are out of the 2025 Form 1040 catalog order.")
