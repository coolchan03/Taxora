"""Loader for generated official-PDF field maps (data/pdf_field_maps/<form>-<year>.json).

Maps come from scripts/build_field_maps.py, which reads the AcroForm field names and widget rectangles from the
official PDF and attaches a line only when the printed box label sits immediately left of exactly one wide text
field. Each map records the PDF SHA-256, the full widget inventory, the lines it mapped, the lines it refused, and a
review status with the pages that were visually checked. A line on a page that was not visually checked is refused unless the
caller passes allow_unreviewed=True.
Nothing is guessed: an unknown line, form, year or page raises FieldMapError.
"""
import json
from pathlib import Path

from taxora.field_map import FieldMapError

_DIR = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps"
# Forms 8867, 5472, 8858 and 8938 have no published 2025 revision.  Their maps live in a
# separate folder, come from the pinned 2026 reference PDFs, and keep status geometry_only so
# fill_form still requires allow_unreviewed=True and no 2025 screen treats them as verified.
_REFERENCE_2026 = frozenset({"8867", "5472", "8858", "8938"})
_REF_DIR = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps_2026_reference"


def _load(form, year):
    path = _DIR / f"{form}-{year}.json"
    if not path.is_file() and year == 2025 and str(form) in _REFERENCE_2026:
        path = _REF_DIR / f"{form}-{year}.json"
    if not path.is_file():
        raise FieldMapError(f"no generated field map for form {form} year {year}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("form") != str(form) and data.get("form") != form:
        raise FieldMapError(f"field map file for {form} {year} names a different form")
    return data


def field_for(form, year, page, line, *, allow_unreviewed=False):
    data = _load(form, year)
    review = data.get("review") or {}
    if not allow_unreviewed:
        if review.get("status") != "visually_checked":
            raise FieldMapError(f"field map for form {form} year {year} is not visually checked")
        if page not in review.get("pages", []):
            raise FieldMapError(f"page {page} of form {form} year {year} was not visually checked")
    key = f"p{page}:{line}"
    name = data["mapped"].get(key)
    if name is None:
        raise FieldMapError(f"line {line!r} on page {page} of form {form} year {year} has no verified field")
    if base_field(name, {i["field"] for i in data["inventory"]}) is None:
        raise FieldMapError(f"field {name!r} is not in the official inventory")
    return name


def base_field(name, inventory):
    """The inventory field a mapped name addresses: the name itself, or "name#state" for one button of a radio group.
    Some IRS field names contain "#" themselves ("#subform[0]"), so only the last "#" can be a state."""
    if name in inventory:
        return name
    head = name.rsplit("#", 1)[0]
    return head if head != name and head in inventory else None


def pdf_sha256(form, year):
    return _load(form, year)["sha256"]


def mapped_lines(form, year):
    return sorted(_load(form, year)["mapped"])


def field_type(form, year, field):
    """PDF field type of a mapped field: "/Tx" (text) or "/Btn" (check box). "name#state" addresses one button of a radio group."""
    items = _load(form, year)["inventory"]
    base = base_field(field, {i["field"] for i in items})
    for item in items:
        if item["field"] == base:
            return item.get("type", "/Tx")
    raise FieldMapError(f"field {field!r} is not in the official inventory")
