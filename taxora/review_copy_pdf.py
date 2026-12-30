"""Labeled text review copies for forms whose official PDF has no fillable fields.

Forms 8980, 8985 and 8986 are served as XFA PDFs with no AcroForm widgets, so
the official pages cannot be filled by field.  These helpers make a plain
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


def form8980_review_pdf(result):
    """Labeled text review copy for a Form 8980 workpaper result.

    The official Form 8980 (Rev. 12-2024) PDF is XFA-only with no AcroForm fields,
    so this is not an official-form print.  The signature PIN value is never printed;
    only whether a PIN was supplied is shown.
    """
    lines = [
        "Official PDF: f8980.pdf (Rev. 12-2024) is XFA-only with no fillable AcroForm fields.",
        "No official-form print is available. This is a text review copy only; not a filing copy.",
    ]
    p = result.get("partnership") or {}
    lines.append(f"Partnership: {p.get('name')} | TIN: {p.get('tin')}")
    lines.append(f"Reviewed tax year end: {result.get('reviewed_year_end')}")
    pr = result.get("partnership_representative") or {}
    if pr.get("type") == "entity":
        pr_name = pr.get("name")
    else:
        pr_name = " ".join(x for x in (pr.get("first_name"), pr.get("middle_name"), pr.get("last_name")) if x)
    lines.append(f"Partnership representative ({pr.get('type')}): {pr_name} | TIN: {pr.get('tin')}")
    di = result.get("designated_individual")
    if di:
        lines.append("Designated individual: " + " ".join(x for x in (di.get("first_name"), di.get("middle_name"), di.get("last_name")) if x) + f" | TIN: {di.get('tin')}")
    lines.extend(_wrap("Submission: ", {
        "type": result.get("submission_type"),
        "audit_control_number": result.get("audit_control_number"),
        "submission_date": result.get("submission_date"),
        "noppa_mail_date": result.get("noppa_mail_date"),
        "deadline": result.get("modification_period_deadline"),
        "extension_approved": result.get("extension_approved"),
        "timing": result.get("timing_note"),
    }))
    lines.append("Item B modifications requested: " + ", ".join(result.get("modification_types") or ()))
    if result.get("part_iii_method"):
        lines.append(f"Part III Line B method: {result.get('part_iii_method')}")
    lines.append(f"Reviewed-year highest rate: {result.get('highest_rate_percent')}%")

    item_c = result.get("item_c") or {}
    lines.append(f"Item C A. Total partners: {item_c.get('declared_partner_count')}")
    lines.append("Item C structure, ownership and adjustment allocations:")
    for p in item_c.get("partners") or ():
        lines.append(
            f"  Partner {p.get('partner_id')}: {p.get('name')} | TIN {p.get('tin')} | {p.get('kind')}/{p.get('entity_type')} | "
            f"{'direct tier 1' if p.get('direct') else 'indirect tier ' + str(p.get('tier'))} | "
            f"profit {p.get('profit_pct')}% loss {p.get('loss_pct')}% capital {p.get('capital_pct')}%"
        )
    for a in item_c.get("adjustments") or ():
        lines.append(
            f"  Adjustment {a.get('adjustment_id')}: {a.get('description')} | {a.get('imputed_underpayment')} | "
            f"{a.get('grouping')} / {a.get('subgrouping')} | line 1 total {a.get('total_adjustment')}"
        )
        for al in a.get("allocations") or ():
            lines.append(
                f"    {al.get('partner_id')}: col9={al.get('direct_share')} col11={al.get('indirect_share')} "
                f"special={al.get('special_allocation')} col13={al.get('relevant_share')}"
            )

    part_titles = {
        "part_i": "Part I - Amended returns / alternative procedure",
        "part_ii": "Part II - Tax-exempt partners",
        "part_iii": "Part III - Highest tax rates of partners",
        "part_iv": "Part IV - PTP specified passive activity losses",
        "part_v": "Part V - Number and composition of imputed underpayments",
        "part_vi": "Part VI - QIE partners",
        "part_vii": "Part VII - Partner closing agreements",
        "part_viii": "Part VIII - Foreign partner treaty or statutory exemptions",
        "part_ix": "Part IX - Other modifications",
    }
    if result.get("item_d_preapproval_text"):
        lines.extend(_wrap("Item D: ", {"preapproval_request": result.get("item_d_preapproval_text")}))
    part_v = {k: v for k, v in (result.get("part_v") or {}).items() if v not in (None, "")}
    if part_v:
        lines.extend(_wrap("Part V header: ", part_v))
    item_e = result.get("item_e") or {}
    for key, title in part_titles.items():
        block = item_e.get(key) or {}
        if not block.get("rows"):
            continue
        lines.append(title)
        for row in block.get("rows") or ():
            parts = [f"{k}={v}" for k, v in row.items() if v not in (None, "")]
            lines.append("  " + " | ".join(parts))
        totals = block.get("totals") or {}
        lines.append("  Totals: " + " | ".join(f"{k}={v}" for k, v in totals.items()))
    sig = result.get("signature") or {}
    lines.extend(_wrap("Item F signature: ", {
        "name": sig.get("name"), "title": sig.get("title"), "date": sig.get("date"),
        "phone": sig.get("phone"), "electronic": sig.get("electronic"),
        "pin_supplied": sig.get("pin_supplied"), "manual": sig.get("manual"),
    }))
    for note in result.get("review") or ():
        lines.append("Review: " + str(note))
    for note in result.get("limits") or ():
        lines.append("Limit: " + str(note))
    lines.append("Source: " + str(result.get("source") or ""))
    return review_copy_pdf(
        "Form 8980 - Partnership Request for Modification of Imputed Underpayments Under IRC Section 6225(c)",
        lines,
    )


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
