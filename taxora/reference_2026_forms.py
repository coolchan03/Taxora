"""Unverified 2026 reference copies for Forms 8867, 5472, 8858 and 8938 on 2025 returns.

The IRS has not published 2025 revisions of these forms.  Under the owner's decision the pinned
2026 copies (references/federal/irs/2026-reference, hashes in ``unsupported_forms.REFERENCE_SHA256``)
are used for tax year 2025 with a visible warning cover.  Nothing here is a verified 2025 source:
the maps keep ``review.status = geometry_only`` and ``usable_for_2025 = false``, and callers must
still pass ``allow_unreviewed=True`` to ``pdf_fill.fill_form``.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

import hashlib
import json
from pathlib import Path

from taxora.unsupported_forms import (
    HEADER_WARNING,
    REFERENCE_SEQUENCE,
    REFERENCE_SHA256,
    is_reference_2026_form,
)

REFERENCE_FORMS = frozenset(REFERENCE_SEQUENCE)
_ROOT = Path(__file__).resolve().parent.parent
MAPS_DIR = _ROOT / "data" / "pdf_field_maps_2026_reference"
CAPTIONS_DIR = _ROOT / "data" / "pdf_captions"
REFERENCE_DIR_NAME = "2026-reference"


class ReferenceFormError(DiagnosticError):
    """Raised when a 2026 reference copy or its unverified map cannot be used safely."""
    default_form = '2026 reference forms'
    default_fix = 'Use a listed 2026-reference form and place the pinned PDF in the reference folder named in the message.'


def _check_form(form, year):
    if not is_reference_2026_form(year, form):
        raise ReferenceFormError(f"Form {form} is not a 2026-reference form for tax year {year}.")


def reference_map(form, year=2025):
    """The unverified map for one of the four 2026 reference forms (never a verified 2025 map)."""
    _check_form(form, year)
    path = MAPS_DIR / f"{form}-{year}.json"
    if not path.is_file():
        raise ReferenceFormError(f"No 2026 reference map for Form {form} tax year {year}.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("reference_revision") != 2026 or data.get("usable_for_2025") is not False:
        raise ReferenceFormError(f"Form {form} reference map does not say it is an unverified 2026 copy.")
    if data.get("sha256") != REFERENCE_SHA256[form]:
        raise ReferenceFormError(f"Form {form} reference map SHA-256 does not match its pinned 2026 copy.")
    if data.get("form") != str(form) or data.get("year") != year:
        raise ReferenceFormError(f"Form {form} reference map names a different form or year.")
    return data


def reference_map_sha256(form, year=2025):
    return reference_map(form, year)["sha256"]


def verify_reference_pdf(form, path, year=2025):
    """SHA-256 of a pinned 2026 reference PDF, or ReferenceFormError."""
    _check_form(form, year)
    path = Path(path)
    if not path.is_file():
        raise ReferenceFormError(f"The pinned 2026 reference PDF for Form {form} is not in the reference folder.")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != REFERENCE_SHA256[form]:
        raise ReferenceFormError(
            f"{path.name} does not match the pinned 2026 reference SHA-256 for Form {form}.")
    if digest != reference_map_sha256(form, year):
        raise ReferenceFormError(f"The Form {form} reference map and PDF do not share the pinned SHA-256.")
    return digest


def reference_pdf_candidates(template_dir, form, year=2025):
    """Candidate locations for the pinned 2026 reference copy, in preference order."""
    _check_form(form, year)
    base = Path(template_dir)
    return [
        base / f"f{form}--{year}.pdf",
        base / f"f{form}-{year}.pdf",
        base / f"f{form}.pdf",
        base.parent / REFERENCE_DIR_NAME / f"f{form}.pdf",
    ]


def resolve_reference_pdf(form, template_dir, year=2025):
    """The pinned 2026 reference PDF for a 2025 print set.

    If a candidate exists, it must match the 2026 pin; a different file is refused instead of
    being treated as a 2025 revision.  The same pinned PDF may sit in the template folder under
    any of the candidate names; the manifest still marks it as a 2026 reference.
    """
    _check_form(form, year)
    seen = set()
    for path in reference_pdf_candidates(template_dir, form, year):
        if path in seen:
            continue
        seen.add(path)
        if path.is_file():
            verify_reference_pdf(form, path, year)
            return path
    raise ReferenceFormError(
        f"The pinned 2026 reference PDF for Form {form} is not in the reference folder. "
        f"Expected f{form}.pdf in {REFERENCE_DIR_NAME} or the template folder.")


def reference_metadata(form, year=2025):
    """Manifest flags for a printed 2026 reference form."""
    _check_form(form, year)
    return {"template_year": 2026, "reference_revision": 2026, "unverified": True,
            "warning": HEADER_WARNING}
