"""Assemble the printed set for a return: the primary form first, then each attached form in IRS attachment-sequence order.

Each form is filled by taxora.pdf_fill from the official 2025 PDF (SHA-256 checked) using only visually reviewed field-map pages.
Order: the primary return (1040, 1065, 1120 or 1120s), then attachments by the Attachment Sequence No. printed in each form's header
(data/pdf_print/attachment_sequences-2025.json), ties broken by form key. Forms with no printed sequence number (1065 Schedule D and K-1,
1120 Schedule D, 1120-S Schedule K, Form 8825) follow the numbered forms in key order; the IRS prints no number to order them by.
Copies: "government", "client" and "preparer" use the same pages. A copy label is carried in the manifest, not stamped on the forms,
because stamping would alter the official page.
Refused (PrintSetError): an unknown or missing primary form, a form with no field map or template, a copy name that is not one of the three,
an empty value set for an attached form, any pdf_fill refusal (hash mismatch, unmapped or unreviewed line).
A form's value is one {(page, line): text} dictionary, or a list of such dictionaries when the form is printed more than once (Form 8949
continuation sheets from taxora.form8949_print.sheets, one Schedule K-1 per partner); each copy is one manifest entry with an "instance" number.
Not built: duplex ordering, page numbering across the set.
"""
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from taxora.individual_payroll import WorkpaperError
from taxora.pdf_fill import fill_form

_DATA = Path(__file__).resolve().parent.parent / "data" / "pdf_print" / "attachment_sequences-2025.json"
COPIES = ("government", "client", "preparer")


class PrintSetError(ValueError):
    pass


def _sequences(year=2025):
    if year == 2025:
        return json.loads(_DATA.read_text(encoding="utf-8"))
    if year == 2024:
        path = _DATA.with_name("attachment_sequences-2024.json")
        if not path.is_file():
            raise PrintSetError("The 2024 attachment sequence table is not installed.")
        return json.loads(path.read_text(encoding="utf-8"))
    raise PrintSetError("Only the 2024 and 2025 print sets are built.")


def order_forms(primary, attached, year=2025):
    """Primary first, then numbered attachments by sequence, then unnumbered ones, each tied by key."""
    seq = _sequences(year)
    if primary not in seq["primary"]:
        raise PrintSetError(f"Primary form must be one of {seq['primary']}; not {primary!r}.")
    unknown = [f for f in attached if f not in seq["sequence"] and f not in seq["no_printed_sequence"]]
    if unknown:
        raise PrintSetError(f"No attachment order is pinned for {sorted(unknown)}.")
    numbered = sorted((f for f in attached if f in seq["sequence"]), key=lambda f: (seq["sequence"][f], f))
    unnumbered = sorted(f for f in attached if f not in seq["sequence"])
    return [primary, *numbered, *unnumbered]


def build_return_set(primary, values_by_form, template_dir, *, required=(), copy="client", year=2025):
    """Build a full return set and refuse when a required attachment is absent.

    ``required`` names attached forms the return must include (for example a Form 4797
    when page 1 reports a section 1231 gain).  The primary form is always required.  The
    manifest keeps the ordered forms and adds ``required_forms`` so callers can audit it.
    """
    if not isinstance(required, (tuple, list, set, frozenset)):
        raise PrintSetError("required must be a collection of form keys.")
    if any(type(f) is not str for f in required):
        raise PrintSetError("required form keys must be strings.")
    required_set = set(required)
    if primary in required_set:
        required_set.discard(primary)
    missing = sorted(f for f in required_set if not values_by_form.get(f))
    if missing:
        raise PrintSetError(f"Required attachment(s) are missing or empty: {', '.join(missing)}.")
    pdf, manifest = build_print_set(primary, values_by_form, template_dir, copy=copy, year=year)
    manifest["required_forms"] = sorted(required_set)
    return pdf, manifest


def build_print_set(primary, values_by_form, template_dir, *, copy="client", year=2025):
    """values_by_form: {form_key: {(page, line): text}}; template_dir holds f<form>--2025.pdf files.

    Returns (pdf_bytes, manifest). manifest lists each form with its page range and the template's SHA-256.
    """
    if copy not in COPIES:
        raise PrintSetError(f"Copy must be one of {COPIES}.")
    if year not in (2024, 2025):
        raise PrintSetError("Only the 2024 and 2025 print sets are built.")
    if primary not in values_by_form:
        raise PrintSetError(f"The primary form {primary!r} has no values to print.")
    values_by_form = {f: (v if isinstance(v, list) else [v]) for f, v in values_by_form.items()}
    attached = [f for f in values_by_form if f != primary]
    for f in values_by_form:
        if not values_by_form[f] or not all(values_by_form[f]):
            raise PrintSetError(f"Form {f} has no values; remove it from the set or enter its lines.")
    for f in attached:
        if not values_by_form[f]:
            raise PrintSetError(f"Attached form {f} has no values; remove it from the set or enter its lines.")
    writer = PdfWriter()
    manifest = {"copy": copy, "year": year, "forms": []}
    base = Path(template_dir)
    for form in order_forms(primary, attached, year=year):
        template = base / f"f{form}--{year}.pdf"
        if not template.is_file():
            # Some pinned forms use one hyphen (for example f1120sm3-2025.pdf).
            template = base / f"f{form}-{year}.pdf"
        for number, values in enumerate(values_by_form[form], 1):
            try:
                filled = fill_form(form, year, template, values)
            except WorkpaperError as exc:
                raise PrintSetError(f"{form}: {exc}") from None
            reader = PdfReader(BytesIO(filled))
            first = len(writer.pages) + 1
            writer.append(reader)
            manifest["forms"].append({"form": form, "instance": number, "first_page": first, "last_page": len(writer.pages),
                                      "template_sha256": sha256(template.read_bytes()).hexdigest()})
    out = BytesIO()
    writer.write(out)
    manifest["pages"] = len(writer.pages)
    return out.getvalue(), manifest
