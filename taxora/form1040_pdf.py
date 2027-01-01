"""Fill the pinned 2025 or 2024 Form 1040 official PDF set from reviewed line values.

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

from taxora import form1040_print, form1040_print_2024, form1040_print_2026, print_2026
from taxora.field_map_generated import mapped_lines
from taxora.print_set import PrintSetError, build_return_set

YEAR = 2025
YEARS = (2024, 2025)


def _print_module(year):
    if year == 2026:
        raise PrintSetError("2026 uses taxora.form1040_print_2026 through build_1040_pdf.")
    if year == 2024:
        return form1040_print_2024
    if year == 2025:
        return form1040_print
    raise PrintSetError(f"Form 1040 printing supports 2024 and 2025, not {year!r}.")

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
# 2024 has no Schedule 1-A (added for 2025), and its catalog also carries Schedule F,
# Forms 8889, 7206, 8824 and 4684 (all visually checked for 2024).
ATTACHMENT_KEYS_2024 = {name: key for name, key in ATTACHMENT_KEYS.items() if name != "Schedule 1-A"}
ATTACHMENT_KEYS_2024.update({
    "Schedule F": "1040sf", "Form 8889": "8889", "Form 7206": "7206",
    "Form 8824": "8824", "Form 4684": "4684",
})


def _line_pages(form, year=YEAR):
    pages = {}
    for key in mapped_lines(form, year):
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


# Boxes where the 2025 forms (read from the official PDFs) print the parentheses, so a minus sign inside would read as a double negative.
PARENTHESES = {"8995": {"3", "7", "16", "17"}, "1040sd": {"6", "14", "21"}, "1040s1": {"8a", "8d", "8s"},
               "6251": {"2b", "2f", "2s"}, "1040sse": {"1b"}, "8582": {"1b", "1c", "2b", "2c"}, "6198": {"4", "21"}, "1040se": {"22", "25", "w55", "w56"}}


def _convert(form, values, year=YEAR):
    """Convert string or tuple keys to {(page, line): text} using the verified map."""
    if not isinstance(values, dict) or not values:
        raise PrintSetError(f"Form {form} needs a non-empty mapping of line values.")
    pages = _line_pages(form, year)
    out = {}
    for key, value in values.items():
        if isinstance(key, tuple) and len(key) == 2:
            page, line = key
            if type(page) is not int or type(line) is not str:
                raise PrintSetError(f"Form {form} has an invalid print key {key!r}.")
        elif isinstance(key, str):
            if key not in pages:
                raise PrintSetError(f"Form {form} line {key!r} is not mapped in the {year} field map.")
            if pages[key] is None:
                raise PrintSetError(f"Form {form} line {key!r} is ambiguous across pages; use a (page, line) key.")
            page, line = pages[key], key
        else:
            raise PrintSetError(f"Form {form} has an invalid print key {key!r}.")
        if (page, line) in out:
            raise PrintSetError(f"Form {form} line {line!r} on page {page} was given twice.")
        text = _text(value, form, line)
        out[(page, line)] = text.lstrip("-") if year == 2025 and line in PARENTHESES.get(form, ()) else text
    return out


def required_from_1040(values, extra=(), year=YEAR):
    """Return required attachment form keys for the reviewed Form 1040 line values."""
    module = _print_module(year)
    catalog = ATTACHMENT_KEYS_2024 if year == 2024 else ATTACHMENT_KEYS
    names = module.required_attachments(values, extra=extra)
    keys = []
    for name in names:
        if name not in catalog:
            raise PrintSetError(
                f"Attachment {name!r} is required but has no official PDF map installed in this build."
            )
        keys.append(ATTACHMENT_KEYS[name])
    return keys


def build_1040_pdf(values, template_dir, *, schedules=None, extra_attachments=(),
                   required_attachments=(), copy="client", year=YEAR, form8889_results=()):
    """Return (pdf_bytes, manifest) for the 2025 or 2024 Form 1040 official PDF set.

    ``values`` maps printed Form 1040 line ids to amounts/text.  ``schedules``
    maps a form key (or schedule name) to its line values.  ``required_attachments``
    may name additional form keys that must be present.  Line-triggered
    attachments from the Form 1040 catalog are added automatically and refused
    when missing or empty.

    For ``year=2026``, ``values`` is instead the whole ``form1040_from_data(tax_year=2026)`` result and the set is
    a review copy built by ``taxora.form1040_print_2026`` (schedule arguments are refused).
    """
    if year == 2026:
        print_2026.require_printable("1040", template_dir)
        if schedules or extra_attachments or required_attachments:
            raise PrintSetError("2026 schedules come from the computed result; do not pass them.")
        return form1040_print_2026.build(values, template_dir, copy=copy, form8889_results=form8889_results)
    module = _print_module(year)
    catalog = ATTACHMENT_KEYS_2024 if year == 2024 else ATTACHMENT_KEYS
    # Validate captions, line ids and print reconciliations before touching PDFs.
    module.render_lines(values)
    required = set(required_from_1040(values, extra=extra_attachments, year=year))
    if schedules is not None and not isinstance(schedules, dict):
        raise PrintSetError("schedules must be a mapping of form keys or schedule names to values.")
    for key in required_attachments:
        if type(key) is not str:
            raise PrintSetError("required_attachments entries must be form keys.")
        if key == "1040":
            continue   # the primary form is always required
        if key == "Schedule 1-A" and year == 2024:
            raise PrintSetError("Schedule 1-A is a 2025-only attachment and is not part of the 2024 Form 1040 set.")
        required.add(catalog.get(key, key))
    all_values = {}
    primary = _convert("1040", values, year)
    all_values["1040"] = primary
    for name_or_key, schedule in (schedules or {}).items():
        if name_or_key == "Schedule 1-A" and year == 2024:
            raise PrintSetError("Schedule 1-A is a 2025-only attachment and is not part of the 2024 Form 1040 set.")
        key = catalog.get(name_or_key, name_or_key)
        if key == "1040":
            raise PrintSetError("Do not pass Form 1040 a second time in schedules.")
        if key in all_values:
            raise PrintSetError(f"Attachment {key!r} was supplied more than once.")
        all_values[key] = _convert(key, schedule, year)
    return build_return_set("1040", all_values, template_dir, required=sorted(required), copy=copy, year=year)


def default_template_dir(root=None, year=YEAR):
    """Return the first pinned template folder that holds the Form 1040 PDF for the year."""
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    from .reference_files import reference_path
    library = base / "data" / "form_library"
    configured = reference_path("federal", "irs", str(year))
    local = base / "references" / "federal" / "irs" / str(year)
    for folder in ((library, local) if root is not None else (configured, library, local)):
        if (folder / f"f1040--{year}.pdf").is_file():
            return folder
    return base / "data" / "form_library"
