"""Fill the pinned 2025 Form 1120 PDF set from entered data.

Fills page 1 and Schedule J (page 3) through the visually checked field-map lines
and Schedule L placed totals ((a) beginning, (d) end on page 6) with
``taxora.print_set.build_return_set``.  Schedule M-1/M-2 on page 6 use positional
keys whose line-by-line placement is not yet verified for printing, and Schedule
M-3 pages 4-5 and Schedule C page 2 are not line-mapped; those pages stay blank
and the calculated values stay in the review result.  Required attachments are
refused when absent; attachments are ordered by IRS attachment sequence.
"""
from decimal import Decimal
from pathlib import Path

from taxora.form1120_return import build
from taxora.individual_payroll import WorkpaperError
from taxora.money import amount
from taxora.print_set import PrintSetError, build_return_set


def _fmt(value):
    if value is None or value == "":
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            value = Decimal(text)
        except Exception:
            return text
    if not isinstance(value, Decimal):
        raise WorkpaperError("A money value must be a Decimal or decimal string.")
    return amount(value)


def _put(out, page, line, value):
    text = _fmt(value)
    if text is not None:
        out[(page, line)] = text


def page1_values(result):
    out = {}
    for line, value in result["page1"].items():
        if line in ("nol",):
            continue
        _put(out, 1, line, value)
    return out


def schedule_j_values(result):
    out = {}
    for line, value in (result.get("schedule_j") or {}).items():
        _put(out, 3, line, value)
    return out


def schedule_l_values(result):
    sched = result.get("schedule_l")
    if not sched:
        return {}
    out = {}
    for line, value in sched["beginning"].items():
        if line in ("balanced", "difference"):
            continue
        _put(out, 6, f"L{line}.a", value)
    for line, value in sched["ending"].items():
        if line in ("balanced", "difference"):
            continue
        _put(out, 6, f"L{line}.d", value)
    return out


def required_from_inputs(q, result):
    required = set()
    if result.get("form_8990") is not None or "form_8990" in q:
        required.add("8990")
    return required


def form_values(result, q):
    values = {"1120": {}}
    values["1120"].update(page1_values(result))
    values["1120"].update(schedule_j_values(result))
    values["1120"].update(schedule_l_values(result))
    return values


def build_1120_pdf(q, template_dir, *, attachments=None, required_attachments=(), copy="client"):
    """Return (result, pdf_bytes, manifest) for the Form 1120 PDF set."""
    result = build(q)
    values = form_values(result, q)
    if attachments:
        for form, form_values_map in attachments.items():
            if form in values:
                raise PrintSetError(f"Attachment {form!r} is already part of the 1120 set.")
            values[form] = form_values_map
    required = set(required_attachments) | required_from_inputs(q, result)
    pdf, manifest = build_return_set("1120", values, template_dir, required=sorted(required), copy=copy)
    return result, pdf, manifest


def default_template_dir(root=None):
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    for folder in (base / "data" / "form_library", base / "references" / "federal" / "irs" / "2025"):
        if (folder / "f1120--2025.pdf").is_file():
            return folder
    return None
