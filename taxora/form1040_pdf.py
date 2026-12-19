"""Fill the pinned 2025 Form 1040 official PDF set from reviewed line values.

Only visually checked fields in ``data/pdf_field_maps`` are filled, through
``taxora.print_set.build_return_set`` and ``taxora.pdf_fill``.  The primary Form
1040 values are keyed by printed line id (for example ``"1a"``, ``"11b"``);
the page (1 or 2) comes from the verified map.  Attachments are supplied keyed
by form key (for example ``"1040s1"`` or ``"1040sb"``) or by printed schedule
name, with values keyed by ``(page, line)`` or by printed line id.

Line-triggered attachments (Schedule 1 on line 8 or 10, Schedule 2 on line 17
or 23, Schedule 3 on line 20 or 31, and Schedule 8812 on line 19 or 28) must be
present and non-empty; missing required attachments are refused by
``build_return_set``.  No field is guessed, and every form is filled only from
its pinned map.
"""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from taxora import form1040_print
from taxora.field_map_generated import mapped_lines
from taxora.print_set import PrintSetError, build_return_set

YEAR = 2025

# Printed attachment names in the reviewed Form 1040 catalog mapped to form keys.
ATTACHMENT_KEYS = {
    "Schedule 1": "1040s1",
    "Schedule 2": "1040s2",
    "Schedule 3": "1040s3",
    "Schedule A": "1040sa",
    "Schedule B": "1040sb",
    "Schedule C": "1040sc",
    "Schedule D": "1040sd",
    "Form 8949": "8949",
    "Schedule E": "1040se",
    "Schedule SE": "1040sse",
    "Schedule 8812": "1040s8",
    "Form 6251": "6251",
    "Form 8960": "8960",
    "Form 8995": "8995",
    "Form 8995-A": "8995a",
}
KEY_TO_NAME = {value: key for key, value in ATTACHMENT_KEYS.items()}


def _line_pages(form):
    pages = {}
    for key in mapped_lines(form, YEAR):
        page_text, _, line = key.partition(":")
        page = int(page_text[1:])
        if line in pages and pages[line] != page:
            pages[line] = None   # e.g. check boxes with the same name on both pages
        else:
            pages[line] = page
    return pages


def _text(value, form, line):
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise PrintSetError(f"Form {form} line {line} must be a finite amount.")
        return f"{value:.2f}"
    if isinstance(value, bool):
        raise PrintSetError(f"Form {form} line {line} must be an amount or text, not a boolean.")
    return str(value)


def _convert(form, values):
    """Convert string or tuple keys to {(page, line): text} using the verified map."""
    if not isinstance(values, dict) or not values:
        raise PrintSetError(f"Form {form} needs a non-empty mapping of line values.")
    pages = _line_pages(form)
    out = {}
    for key, value in values.items():
        if isinstance(key, tuple) and len(key) == 2:
            page, line = key
            if type(page) is not int or type(line) is not str:
                raise PrintSetError(f"Form {form} has an invalid print key {key!r}.")
        elif isinstance(key, str):
            if key not in pages:
                raise PrintSetError(f"Form {form} line {key!r} is not mapped in the 2025 field map.")
            if pages[key] is None:
                raise PrintSetError(f"Form {form} line {key!r} is ambiguous across pages; use a (page, line) key.")
            page, line = pages[key], key
        else:
            raise PrintSetError(f"Form {form} has an invalid print key {key!r}.")
        if (page, line) in out:
            raise PrintSetError(f"Form {form} line {line!r} on page {page} was given twice.")
        out[(page, line)] = _text(value, form, line)
    return out


def required_from_1040(values, extra=()):
    """Return required attachment form keys for the reviewed Form 1040 line values."""
    names = form1040_print.required_attachments(values, extra=extra)
    keys = []
    for name in names:
        if name not in ATTACHMENT_KEYS:
            raise PrintSetError(
                f"Attachment {name!r} is required but has no official PDF map installed in this build."
            )
        keys.append(ATTACHMENT_KEYS[name])
    return keys


def build_1040_pdf(values, template_dir, *, schedules=None, extra_attachments=(),
                   required_attachments=(), copy="client"):
    """Return (pdf_bytes, manifest) for the 2025 Form 1040 official PDF set.

    ``values`` maps printed Form 1040 line ids to amounts/text.  ``schedules``
    maps a form key (or schedule name) to its line values.  ``required_attachments``
    may name additional form keys that must be present.  Line-triggered
    attachments from the Form 1040 catalog are added automatically and refused
    when missing or empty.
    """
    # Validate captions, line ids and print reconciliations before touching PDFs.
    form1040_print.render_lines(values)
    required = set(required_from_1040(values, extra=extra_attachments))
    if schedules is not None and not isinstance(schedules, dict):
        raise PrintSetError("schedules must be a mapping of form keys or schedule names to values.")
    for key in required_attachments:
        if type(key) is not str:
            raise PrintSetError("required_attachments entries must be form keys.")
        if key == "1040":
            continue   # the primary form is always required
        required.add(ATTACHMENT_KEYS.get(key, key))
    all_values = {}
    primary = _convert("1040", values)
    all_values["1040"] = primary
    for name_or_key, schedule in (schedules or {}).items():
        key = ATTACHMENT_KEYS.get(name_or_key, name_or_key)
        if key == "1040":
            raise PrintSetError("Do not pass Form 1040 a second time in schedules.")
        if key in all_values:
            raise PrintSetError(f"Attachment {key!r} was supplied more than once.")
        all_values[key] = _convert(key, schedule)
    return build_return_set("1040", all_values, template_dir, required=sorted(required), copy=copy)


def default_template_dir(root=None):
    """Return the first pinned template folder that holds the Form 1040 PDF."""
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    for folder in (base / "data" / "form_library", base / "references" / "federal" / "irs" / "2025"):
        if (folder / "f1040--2025.pdf").is_file():
            return folder
    return base / "data" / "form_library"
