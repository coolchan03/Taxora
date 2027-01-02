"""Assemble the printed set for a return: the primary form first, then each attached form in IRS attachment-sequence order.

Each form is filled by taxora.pdf_fill from the official 2025 PDF (SHA-256 checked) using only visually reviewed field-map pages.
For Forms 8867, 5472, 8858 and 8938, which have no published 2025 revision, the pinned 2026 reference
PDFs are resolved instead, their geometry-only reference maps are filled only with allow_unreviewed=True,
and every such output carries the unverified warning cover recorded in the manifest.
Order: the primary return (1040, 1065, 1120 or 1120s), then attachments by the Attachment Sequence No. printed in each form's header
(data/pdf_print/attachment_sequences-2025.json), ties broken by form key. Forms with no printed sequence number (1065 Schedule D and K-1,
1120 Schedule D, 1120-S Schedule K, Form 8825) follow the numbered forms in key order; the IRS prints no number to order them by.
Copies: "government", "client" and "preparer" use the same pages. A copy label is carried in the manifest, not stamped on the forms,
because stamping would alter the official page.
Refused (PrintSetError): an unknown or missing primary form, a form with no field map or template, a copy name that is not one of the three,
an empty value set for an attached form, any pdf_fill refusal (hash mismatch, unmapped or unreviewed line).
A form's value is one {(page, line): text} dictionary, or a list of such dictionaries when the form is printed more than once (Form 8949
continuation sheets from taxora.form8949_print.sheets, one Schedule K-1 per partner); each copy is one manifest entry with an "instance" number.
Page numbers: each form instance records first_page and last_page, counted from 1 across the whole filed set (the unverified-
revision warning cover, when present, is page 1; blank filler pages count too). The numbers live in the manifest, not on the
pages, for the same reason as the copy label.
Duplex (opt-in, duplex=True): every form instance starts on a front (odd) page. A blank filler page is added only where the
previous part ended on a front page. Blank page numbers and their count are in the manifest ("blank_pages", "blank_page_count").
"""
from taxora.diagnostics import DiagnosticError
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from textwrap import wrap

from pypdf import PageObject, PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from taxora.individual_payroll import WorkpaperError
from taxora.pdf_fill import fill_form
from taxora.reference_2026_forms import (
    ReferenceFormError,
    reference_metadata,
    resolve_reference_pdf,
)
from taxora.unsupported_forms import (
    HEADER_WARNING,
    REFERENCE_SEQUENCE,
    UNVERIFIED_2025,
    is_reference_2026_form,
)

_DATA = Path(__file__).resolve().parent.parent / "data" / "pdf_print" / "attachment_sequences-2025.json"
COPIES = ("government", "client", "preparer")


class PrintSetError(DiagnosticError):
    default_form = 'Print set'
    default_fix = 'Use a supported tax year, primary form and pinned attachment named in the message, then print.'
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
    if year == 2025:
        # The four 2026-reference forms are ordered by the sequence number printed in the pinned
        # copies (Form 5472 prints none).  This does not make them verified 2025 forms.
        seq["sequence"] = {
            **{f: n for f, n in REFERENCE_SEQUENCE.items() if n is not None},
            **seq["sequence"],
        }
        seq["no_printed_sequence"] = set(seq["no_printed_sequence"]) | {
            f for f, n in REFERENCE_SEQUENCE.items() if n is None}
    if primary not in seq["primary"]:
        raise PrintSetError(f"Primary form must be one of {seq['primary']}; not {primary!r}.")
    unknown = [f for f in attached if f not in seq["sequence"] and f not in seq["no_printed_sequence"]]
    if unknown:
        raise PrintSetError(f"No attachment order is pinned for {sorted(unknown)}.")
    numbered = sorted((f for f in attached if f in seq["sequence"]), key=lambda f: (seq["sequence"][f], f))
    unnumbered = sorted(f for f in attached if f not in seq["sequence"])
    return [primary, *numbered, *unnumbered]


def _pdf_text(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def warning_page(form_numbers):
    """A cover sheet carrying the unverified-revision warning for the forms named (2025 only).

    It is a separate page added to the front of the set, so no official IRS page is altered.
    """
    lines = [HEADER_WARNING, "Printed for review. Not a filing copy."]
    lines += [UNVERIFIED_2025[f] for f in sorted(form_numbers)]
    return text_page(lines)


def text_page(lines):
    """A letter-size cover sheet: the first line large, the others below it (standard Helvetica)."""
    ops = ["BT", "/F1 12 Tf"]
    y = 720
    for i, line in enumerate(lines):
        size = 14 if i == 0 else 11
        ops.append(f"/F1 {size} Tf 1 0 0 1 72 {y} Tm ({_pdf_text(line)}) Tj")
        y -= 24 if i == 0 else 18
    ops.append("ET")
    page = PageObject.create_blank_page(width=612, height=792)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    stream = DecodedStreamObject()
    stream.set_data("\n".join(ops).encode("latin-1"))
    page.replace_contents(stream)
    return page


def text_pages(lines):
    """text_page for any number of lines, wrapped so nothing runs off the sheet."""
    flat = [part for line in lines[1:] for part in (wrap(line, 88, subsequent_indent="      ") or [""])]
    flat = [line.encode("latin-1", "replace").decode("latin-1") for line in flat]
    return [text_page([lines[0], *flat[i:i + 34]]) for i in range(0, max(len(flat), 1), 34)]


def unverified_forms_on_return(forms, year=2025):
    """Form numbers from ``forms`` (keys or warning dicts) that carry the 2025 unverified-revision warning."""
    if year != 2025:
        return []
    names = []
    for f in forms or ():
        name = f.get("form") if isinstance(f, dict) else f
        if name in UNVERIFIED_2025 and name not in names:
            names.append(name)
    return sorted(names)


def plan_pages(page_counts, duplex=False, lead_pages=0):
    """Plan the set's page numbers from each part's page count (no PDF needed).

    ``lead_pages`` counts pages already placed before the first part (the warning cover). Returns
    (starts, blanks, total): the first set page of each part, the set pages that are blank filler (duplex only),
    and the total page count including blanks.
    """
    if type(lead_pages) is not int or lead_pages < 0:
        raise PrintSetError("lead_pages must be a non-negative whole number.")
    starts, blanks, page = [], [], lead_pages
    for count in page_counts:
        if type(count) is not int or count < 1:
            raise PrintSetError("Each form instance must have at least one page.")
        if duplex and page % 2 == 1:
            page += 1
            blanks.append(page)
        starts.append(page + 1)
        page += count
    return starts, blanks, page


def build_return_set(primary, values_by_form, template_dir, *, required=(), copy="client", year=2025, unverified=(),
                     duplex=False):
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
    pdf, manifest = build_print_set(primary, values_by_form, template_dir, copy=copy, year=year, unverified=unverified,
                                    duplex=duplex)
    manifest["required_forms"] = sorted(required_set)
    return pdf, manifest


def build_print_set(primary, values_by_form, template_dir, *, copy="client", year=2025, unverified=(), duplex=False):
    """values_by_form: {form_key: {(page, line): text}}; template_dir holds f<form>--2025.pdf files.

    ``unverified`` lists the return's forms printed from a 2026 revision for tax year 2025 (Forms 8867,
    5472, 8858, 8938; keys or warning dicts). Any of those four present in ``values_by_form`` is flagged
automatically. When any is present a warning cover page is placed first and the manifest names them
under "unverified_forms"; each reference form entry also records template_year 2026 and unverified true.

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
    manifest = {"copy": copy, "year": year, "duplex": bool(duplex), "forms": []}
    for item in unverified or ():
        name = item.get("form") if isinstance(item, dict) else item
        if name not in UNVERIFIED_2025:
            raise PrintSetError(f"Unverified form {name!r} is not one of the 2026-reference forms for 2025.")
    flagged = unverified_forms_on_return(unverified, year=year)
    for form in values_by_form:
        if is_reference_2026_form(year, form) and form not in flagged:
            flagged.append(form)
    flagged.sort()
    base = Path(template_dir)
    parts = []
    reference_forms = []
    for form in order_forms(primary, attached, year=year):
        is_reference = is_reference_2026_form(year, form)
        if is_reference:
            try:
                template = resolve_reference_pdf(form, base, year=year)
            except ReferenceFormError as exc:
                raise PrintSetError(f"{form}: {exc}") from None
            reference_forms.append(form)
        else:
            # Some official forms are served under a different file name than the form key:
            # Schedule M-3 (Form 1120-L) is IRS file f1120ls3.pdf (Rev. December 2021).
            template = base / {"1120lm3": "f1120ls3--2021.pdf",
                               "706sp": "f706scp--2025.pdf"}.get(form, f"f{form}--{year}.pdf")
            if not template.is_file():
                # Some pinned forms use one hyphen (for example f1120sm3-2025.pdf).
                template = base / f"f{form}-{year}.pdf"
        for number, values in enumerate(values_by_form[form], 1):
            try:
                filled = fill_form(form, year, template, values, allow_unreviewed=is_reference)
            except WorkpaperError as exc:
                raise PrintSetError(f"{form}: {exc}") from None
            parts.append((form, number, PdfReader(BytesIO(filled)),
                          sha256(template.read_bytes()).hexdigest(), is_reference))
    lead = 1 if flagged else 0
    starts, blanks, total = plan_pages([len(reader.pages) for _, _, reader, _, _ in parts],
                                       duplex=duplex, lead_pages=lead)
    writer = PdfWriter()
    if flagged:
        writer.add_page(warning_page(flagged))
        manifest["unverified_forms"] = flagged
        manifest["warning"] = HEADER_WARNING
    if reference_forms:
        manifest["reference_2026_forms"] = sorted(reference_forms)
    blank_size = (612, 792)
    for (form, number, reader, digest, is_reference), first in zip(parts, starts):
        while len(writer.pages) < first - 1:
            # Duplex filler: same size as the page before it.
            writer.add_blank_page(width=blank_size[0], height=blank_size[1])
        writer.append(reader)
        last = first + len(reader.pages) - 1
        blank_size = (float(reader.pages[-1].mediabox.width), float(reader.pages[-1].mediabox.height))
        entry = {"form": form, "instance": number, "first_page": first, "last_page": last,
                 "template_sha256": digest}
        if is_reference:
            entry.update(reference_metadata(form, year))
        manifest["forms"].append(entry)
    assert len(writer.pages) == total
    out = BytesIO()
    writer.write(out)
    manifest["blank_pages"] = blanks
    manifest["blank_page_count"] = len(blanks)
    manifest["pages"] = len(writer.pages)
    return out.getvalue(), manifest
