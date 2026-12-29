"""Labeled text review copies for forms whose official PDF has no fillable fields.

Forms 8985 and 8986 are served as XFA PDFs with no AcroForm widgets, so the
official pages cannot be filled by field.  These helpers make a plain
letter-size review copy with the values the existing engines calculated.  Every
page says it is not an official IRS form.  Schedule R (Form 990) is different:
the served Rev. December 2024 f990sr.pdf is a fillable AcroForm PDF and has an
official-field printer in taxora/form990sr_print.py; its review-copy helper is
kept only for callers that still ask for the labeled text copy.
"""
from __future__ import annotations

from io import BytesIO

from pypdf import PdfWriter

from .print_set import text_page

NOT_OFFICIAL = "REVIEW COPY - NOT AN OFFICIAL IRS FORM"


def _clean(value):
    text = " ".join(str(value).split())
    return text if len(text) <= 110 else text[:107] + "..."


def _wrap(prefix, value):
    if isinstance(value, dict):
        return [f"{prefix}{k}: {_clean(v)}" for k, v in value.items() if not isinstance(v, (dict, list))]
    if isinstance(value, (list, tuple)):
        out = []
        for i, item in enumerate(value, 1):
            out.extend(_wrap(f"{prefix}{i}.", item))
        return out
    return [f"{prefix}{_clean(value)}"]


def review_copy_pdf(title, lines, *, extra_page_lines=()):
    """Return a PDF with one or more review pages, each marked not official.

    ``lines`` is an iterable of text lines.  More than 38 lines continues on
    another page with the same heading.  ``extra_page_lines`` adds separate
    pages (for example one per partner statement).
    """
    lines = [ln for ln in (_clean(x) for x in lines) if ln]
    pages = [lines[i:i + 38] for i in range(0, len(lines), 38)] or [[]]
    pages.extend([[_clean(x) for x in block if _clean(x)] for block in extra_page_lines if block])
    writer = PdfWriter()
    for block in pages:
        writer.add_page(text_page([NOT_OFFICIAL, title, "Official PDF has no fillable fields; values below are for review only.", *block]))
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def form8986_review_pdf(result):
    """Review copies for the Form 8986 partner statements result."""
    from .form8986 import statements as _statements  # noqa: F401 - documents the expected result
    part_ii = result.get("part_ii") or {}
    header = [f"{k}: {v}" for k, v in part_ii.items()]
    blocks = []
    for partner in result.get("partners") or ():
        rows = [f"Partner: {partner.get('partner_id')}"]
        for row in partner.get("part_v") or ():
            rows.append("  " + " | ".join(f"{k}={row[k]}" for k in sorted(row)))
        blocks.append(rows)
    return review_copy_pdf("Form 8986 - Partner's Share of Adjustment(s)", header, extra_page_lines=blocks)


def form8985_review_pdf(result):
    """Review copies for one Form 8985 result or a list of batches."""
    forms = result if isinstance(result, (list, tuple)) else [result]
    lines = []
    for i, form in enumerate(forms, 1):
        if len(forms) > 1:
            lines.append(f"Batch {i}:")
        lines.extend(_wrap("Part I ", form.get("part_i") or {}))
        lines.extend(_wrap("Part II ", form.get("part_ii") or {}))
        for row in form.get("part_iv") or ():
            lines.append("  " + " | ".join(f"{k}={row[k]}" for k in sorted(row)))
        lines.extend(_wrap("Totals ", form.get("part_iv_totals") or {}))
    return review_copy_pdf("Form 8985 - Pass-Through Partner's Payment", lines)


def form990sr_review_pdf(result):
    """Review copy for a Schedule R (Form 990) result (Parts I-VI)."""
    lines = []
    if isinstance(result, dict):
        for part, value in result.items():
            if isinstance(value, dict):
                lines.extend(_wrap(f"{part}.", value))
            else:
                lines.extend(_wrap(f"{part}: ", value))
    else:
        lines.extend(_wrap("", result))
    return review_copy_pdf("Schedule R (Form 990) - Related Organizations", lines)
