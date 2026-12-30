"""Official-PDF XFA data fill for Forms 8985 and 8986 (December 2024 revisions).

The official IRS PDFs for Forms 8985 and 8986 are dynamic XFA forms.  They have a
``/AcroForm /XFA`` package with ``template`` and ``datasets`` streams and no
AcroForm widgets, so the AcroForm filler cannot fill them and a non-Adobe PDF
viewer shows only the placeholder page.

This module writes a well-formed ``<xfa:datasets>`` XML data stream into a
copy of the pinned official PDF.  Adobe Reader (or another XFA renderer) uses
that data stream to display and print the official form.  It does not flatten,
render or use an XFA layout engine, so the static page content is unchanged and
non-Adobe viewers still show the placeholder.  Values are a review copy and
are not filing-ready.

Pinned sources (not committed; fetched from irs.gov):
  references/federal/irs/2025/f8985.pdf
    SHA-256 fa772c628ab2d5cd856aff361fdccb9a11015d27b4560a8113803dd8ada9c446
    (data/irs-bba-pdf-sha256.json, 88,040 bytes)
  references/federal/irs/2025/f8986.pdf
    SHA-256 23fb978a37e30e76fb43c63bb1884be9300a64aebf85426a6d2afd5051979a73
    (data/irs-niche-2025-pdf-sha256.json, 104,987 bytes)

Mapped from the official template field names:
  Form 8986: Part II items D-G (``Part2_LinesC-G``), Part I item A checkboxes
  from the engine's ``push_out`` value, and the partner's Part V rows
  (``Table_Part4_1/RowN``; the template has 14 rows).  The engine result has no
  partner name, TIN, address, return type or original/corrected flag, so those
  official boxes stay blank and are reported as unmapped.
  Form 8985: ``corrected`` original/corrected boxes, Part I item C
  (``Total8986SubmittedWith8985Cnt``) and item E page numbers, Part II items
  D-G, Part IV rows (``Table_Part4_1/RowN``; 21 rows) and the Part IV totals.
  Entity names, EINs, addresses, submitter type boxes and payment lines are not
  in the engine result and stay blank.
"""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from .individual_payroll import guided

XFA_NS = "http://www.xfa.org/schema/xfa-data/1.0/"
OFFICIAL = {
    "f8985": {
        "path": "references/federal/irs/2025/f8985.pdf",
        "bytes": 88040,
        "sha256": "fa772c628ab2d5cd856aff361fdccb9a11015d27b4560a8113803dd8ada9c446",
        "manifest": "data/irs-bba-pdf-sha256.json",
    },
    "f8986": {
        "path": "references/federal/irs/2025/f8986.pdf",
        "bytes": 104987,
        "sha256": "23fb978a37e30e76fb43c63bb1884be9300a64aebf85426a6d2afd5051979a73",
        "manifest": "data/irs-niche-2025-pdf-sha256.json",
    },
}
UNMAPPED_8986 = (
    "Partner name, TIN and address (not in the engine result)",
    "Part I item B return type and Part III/IV partner details (not in the engine result)",
    "Original/corrected filing check boxes (statements() has no corrected flag)",
)
UNMAPPED_8985 = (
    "Part I item A submitter type check boxes (not in the engine result)",
    "Part I item B return type; entity names, EINs and addresses (not in the engine result)",
    "Part III payment lines and Part V statements (not in the engine result)",
)
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_BATCH = re.compile(r"^(\d+) of (\d+)$")
_ROW_COUNT = {"f8985": 21, "f8986": 14}


def _key(form):
    return "f" + form.lower().split()[-1]


def _local(tag):
    return str(tag).split("}")[-1]


def _direct(element, name):
    for child in element:
        if _local(child.tag) == name:
            return child
    return None


def _template_root(pdf_bytes, form):
    """Return the parsed official XFA template element from a pinned PDF."""
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
        acro = reader.trailer["/Root"]["/AcroForm"]
        xfa = acro["/XFA"]
    except Exception:
        raise guided(form, "Official XFA PDF",
                     f"{form} is not an XFA PDF or its XFA package is unreadable.",
                     f"Use the pinned official IRS {form} PDF.") from None
    for index in range(0, len(xfa), 2):
        if str(xfa[index]) != "template":
            continue
        try:
            raw = xfa[index + 1].get_object().get_data()
            return ET.fromstring(raw)
        except Exception:
            raise guided(form, "Official XFA template",
                         f"{form} has a template stream that is not valid XML.",
                         f"Use the pinned official IRS {form} PDF.") from None
    raise guided(form, "Official XFA template",
                 f"{form} has no XFA template stream.",
                 f"Use the pinned official IRS {form} PDF.")


def _field_default(field):
    value = _direct(field, "value")
    if value is None:
        return ""
    for child in value:
        if _local(child.tag) in ("text", "integer", "decimal", "float", "date", "dateTime", "time"):
            return (child.text or "").strip()
    return ""


def _build_skeleton(template):
    """Build the XFA data tree implied by the template's name bindings.

    Subforms with ``<bind match="none"/>`` (the printed Page1/Page2 wrappers)
    and unnamed subforms do not create data nodes; their children bind into the
    enclosing group.  Fields with ``relevant="-print"`` are non-data buttons and
    are omitted, matching the official Form 8985 data stream.
    """
    top = None
    for element in template.iter():
        if _local(element.tag) == "subform" and element.get("name") == "topmostSubform":
            top = element
            break
    if top is None:
        raise guided("Form 8985/8986", "Official XFA template",
                     "The official XFA template has no topmostSubform.",
                     "Use the pinned official IRS form PDF.")
    root = ET.Element("topmostSubform")

    def append_children(source, target):
        for child in source:
            tag = _local(child.tag)
            if tag not in ("subform", "field", "exclGroup"):
                continue
            name = child.get("name")
            bind = _direct(child, "bind")
            if tag == "subform":
                if bind is not None and bind.get("match") == "none" or not name:
                    append_children(child, target)
                    continue
                node = ET.SubElement(target, name)
                append_children(child, node)
            elif tag == "exclGroup":
                if not name:
                    append_children(child, target)
                    continue
                node = ET.SubElement(target, name)
                append_children(child, node)
            else:
                if bind is not None and bind.get("match") == "none":
                    continue
                if not name or "-print" in (child.get("relevant") or ""):
                    continue
                node = ET.SubElement(target, name)
                node.text = _field_default(child)

    append_children(top, root)
    return root


def _node(root, path, form):
    node = root
    for part in path.split("/"):
        node = _direct(node, part)
        if node is None:
            raise guided(form, "Official XFA template",
                         f"The official {form} XFA template has no data path {path}.",
                         f"Use the pinned official IRS {form} PDF that matches this module.")
    return node


def _assign(root, path, value, form):
    if value is None:
        text = ""
    elif type(value) is bool:
        text = "1" if value else "0"
    elif isinstance(value, (str, int)):
        text = str(value)
    else:
        raise guided(form, path.rsplit("/", 1)[-1],
                     f"The value for {path} is not text, a number or a boolean.",
                     "Correct the engine result before filling the official XFA PDF.")
    _node(root, path, form).text = text


def _dates(root, part_ii, form):
    if type(part_ii) is not dict:
        raise guided(form, "Part II dates", "The result has no Part II date mapping.",
                     "Pass the result of the Form 8986 engine.")
    mapping = (
        ("D_reviewed_year_end", "Part2_LinesC-G/PrtshpReviewTaxYrEndDt"),
        ("E_adjustment_year_end", "Part2_LinesC-G/PrtshpAdjustmentTxYrEndDt"),
        ("F_extended_due_date", "Part2_LinesC-G/PrtshpAdjYrExtendedDueDt"),
        ("G_date_furnished", "Part2_LinesC-G/Form8986StmtFurnishedDt"),
    )
    for key, path in mapping:
        value = part_ii.get(key)
        if type(value) is not str or not _ISO_DATE.fullmatch(value):
            raise guided(form, path.rsplit("/", 1)[-1],
                         f"Part II {key} must be a YYYY-MM-DD date.",
                         "Pass the result of the Form 8986 engine.")
        _assign(root, path, value, form)


def _rows(root, rows, form, limit=None):
    if type(rows) not in (list, tuple):
        raise guided(form, "Part IV/V rows", "The result rows must be a list.",
                     "Pass the result of the Form 8986 engine.")
    limit = _ROW_COUNT[_key(form)] if limit is None else limit
    if len(rows) > limit:
        raise guided(form, "Part IV/V rows",
                     f"The official {form} XFA template has {limit} rows, but the result has {len(rows)}.",
                     "Split the statement or use an additional form; this template cannot add rows.")
    for index, row in enumerate(rows, 1):
        if type(row) is not dict:
            raise guided(form, f"Row {index}", "Each Part IV/V row must be a mapping.",
                         "Pass the result of the Form 8986 engine.")
        if form == "Form 8986":
            fields = (
                ("a_line", "IncomeLineNum"),
                ("b_title", "IncomeLineTitleTxt"),
                ("c_code", "IncomeCd"),
                ("d_as_reported", "IncomeAsReportedAmt"),
                ("f_approved_modifications", "IncomeApprovedModifAmt"),
                ("g_adjustment_net_of_modifications", "IncomeReviewedYrAdjAmt"),
                ("h_as_corrected", "AsCorrectedAmt"),
            )
        else:
            fields = (
                ("a", "IncomeLineNum"),
                ("b", "IncomeLineTitleTxt"),
                ("c", "IncomeCd"),
                ("d", "IncomeAsReportedAmt"),
                ("f", "IncomeApprovedModifAmt"),
                ("g", "IncomeReviewedYrAdjAmt"),
                ("h", "AsCorrectedAmt"),
            )
        for key, name in fields:
            if key not in row:
                raise guided(form, f"Row {index} column {name}",
                             f"The row has no {key} value for official XFA field {name}.",
                             "Pass the result of the Form 8986 engine.")
            _assign(root, f"Row{index}/{name}", row[key], form)


def _datasets_xml(root):
    body = ET.tostring(root, encoding="utf-8", short_empty_elements=True)
    return (b'\n<xfa:datasets xmlns:xfa="' + XFA_NS.encode("ascii") + b'"\n><xfa:data\n>'
            + body + b"</xfa:data\n></xfa:datasets\n>\n")


def _source_bytes(form, source_pdf):
    key = _key(form)
    info = OFFICIAL[key]
    if source_pdf is None:
        path = Path(__file__).resolve().parents[1] / info["path"]
        try:
            data = path.read_bytes()
        except OSError:
            raise guided(form, "Official XFA PDF",
                         f"The pinned official {form} PDF is not available at {info['path']}.",
                         f"Fetch the pinned official {form} PDF from irs.gov and try again.") from None
    elif isinstance(source_pdf, (str, Path)):
        try:
            data = Path(source_pdf).read_bytes()
        except OSError:
            raise guided(form, "Official XFA PDF",
                         f"The {form} PDF path cannot be read.",
                         f"Use the pinned official {form} PDF.") from None
    elif isinstance(source_pdf, (bytes, bytearray)):
        data = bytes(source_pdf)
    else:
        raise guided(form, "Official XFA PDF",
                     "source_pdf must be a path, bytes or omitted.",
                     f"Use the pinned official {form} PDF.")
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != info["bytes"] or digest != info["sha256"]:
        raise guided(form, "Official XFA PDF",
                     f"The {form} PDF is not the pinned official XFA revision.",
                     f"Use the official {form} PDF recorded in {info['manifest']}.")
    return data


def _inject(pdf_bytes, dataset_xml, form):
    message = f"The {form} XFA datasets stream could not be updated."
    fix = f"Use the pinned official {form} PDF."
    try:
        writer = PdfWriter(clone_from=BytesIO(pdf_bytes))
        xfa = writer._root_object["/AcroForm"]["/XFA"]
        found = False
        for index in range(0, len(xfa), 2):
            if str(xfa[index]) != "datasets":
                continue
            xfa[index + 1].get_object().set_data(dataset_xml)
            found = True
            break
        if not found:
            raise guided(form, "Official XFA datasets", message, fix)
        out = BytesIO()
        writer.write(out)
        return out.getvalue()
    except guided as error:
        raise error
    except Exception:
        raise guided(form, "Official XFA datasets", message, fix) from None


def form8986_datasets(result, partner_index=0, *, source_pdf=None):
    """Return the XFA datasets XML for one partner statement result."""
    if type(result) is not dict:
        raise guided("Form 8986", "Result", "Pass the result of form8986.statements().",
                     "Pass the result of form8986.statements().")
    partners = result.get("partners")
    if type(partners) is not list or not partners:
        raise guided("Form 8986", "Partners", "The result has no partner statements.",
                     "Pass the result of form8986.statements().")
    if type(partner_index) is not int or not 0 <= partner_index < len(partners):
        raise guided("Form 8986", "Partner index",
                     f"partner_index must be from 0 to {len(partners) - 1}.",
                     "Choose an existing partner statement.")
    partner = partners[partner_index]
    if type(partner) is not dict or type(partner.get("part_v")) is not list:
        raise guided("Form 8986", "Partner rows", "The partner statement has no Part V rows.",
                     "Pass the result of form8986.statements().")
    pdf_bytes = _source_bytes("Form 8986", source_pdf)
    root = _build_skeleton(_template_root(pdf_bytes, "Form 8986"))
    _dates(root, result.get("part_ii"), "Form 8986")
    push_out = result.get("push_out")
    if push_out == "section_6226_election":
        _assign(root, "LineA/AuditedPBBAInd", "1", "Form 8986")
    elif push_out == "aar":
        _assign(root, "LineA/BBAAARInd", "1", "Form 8986")
    else:
        raise guided("Form 8986", "Push-out type",
                     "push_out must be section_6226_election or aar.",
                     "Pass the result of form8986.statements().")
    _rows(root, partner["part_v"], "Form 8986")
    return _datasets_xml(root)


def fill_form8986(result, partner_index=0, *, source_pdf=None):
    """Return a copy of the official XFA Form 8986 with one partner's data stream.

    Dynamic XFA display/print requires Adobe Reader.  Partner identity boxes
    and the original/corrected check boxes are left blank because the engine
    result has no values for them.
    """
    pdf_bytes = _source_bytes("Form 8986", source_pdf)
    datasets = form8986_datasets(result, partner_index, source_pdf=pdf_bytes)
    return _inject(pdf_bytes, datasets, "Form 8986")


def fill_form8986_all(result, *, source_pdf=None):
    """Return ``[(partner_id, official_xfa_pdf_bytes), ...]`` for every partner."""
    if type(result) is not dict or type(result.get("partners")) is not list:
        raise guided("Form 8986", "Result", "Pass the result of form8986.statements().",
                     "Pass the result of form8986.statements().")
    pdf_bytes = _source_bytes("Form 8986", source_pdf)
    out = []
    for index, partner in enumerate(result["partners"]):
        datasets = form8986_datasets(result, index, source_pdf=pdf_bytes)
        out.append((partner.get("partner_id"), _inject(pdf_bytes, datasets, "Form 8986")))
    return out


def _batch_form8985(result, batch_index):
    if isinstance(result, (list, tuple)):
        if not result:
            raise guided("Form 8985", "Batches", "The Form 8985 batch list is empty.",
                         "Pass the result of form8986.form8985().")
        if type(batch_index) is not int or not 0 <= batch_index < len(result):
            raise guided("Form 8985", "Batch index",
                         f"batch_index must be from 0 to {len(result) - 1}.",
                         "Choose an existing Form 8985 batch.")
        result = result[batch_index]
    elif batch_index != 0:
        raise guided("Form 8985", "Batch index",
                     "A single Form 8985 result has only batch index 0.",
                     "Use batch_index 0 for a single result.")
    if type(result) is not dict:
        raise guided("Form 8985", "Result", "Pass the result of form8986.form8985().",
                     "Pass the result of form8986.form8985().")
    return result


def form8985_datasets(result, batch_index=0, *, source_pdf=None):
    """Return the XFA datasets XML for one Form 8985 result or batch."""
    result = _batch_form8985(result, batch_index)
    parts = ("corrected", "part_i", "part_ii", "part_iv", "part_iv_totals")
    if any(key not in result for key in parts):
        raise guided("Form 8985", "Result",
                     "The result must come from form8986.form8985().",
                     "Pass the result of form8986.form8985().")
    if type(result["corrected"]) is not bool:
        raise guided("Form 8985", "Corrected flag", "corrected must be true or false.",
                     "Pass the result of form8986.form8985().")
    part_i = result["part_i"]
    if type(part_i) is not dict or "C_number_of_forms_8986" not in part_i or "E_batch" not in part_i:
        raise guided("Form 8985", "Part I", "Part I must contain items C and E from form8985().",
                     "Pass the result of form8986.form8985().")
    match = _BATCH.fullmatch(str(part_i["E_batch"]))
    if match is None:
        raise guided("Form 8985", "Item E", "Item E must be a batch such as '1 of 1'.",
                     "Pass the result of form8986.form8985().")
    if type(result["part_iv"]) is not list or type(result["part_iv_totals"]) is not dict:
        raise guided("Form 8985", "Part IV", "Part IV rows and totals must be in the result.",
                     "Pass the result of form8986.form8985().")
    pdf_bytes = _source_bytes("Form 8985", source_pdf)
    root = _build_skeleton(_template_root(pdf_bytes, "Form 8985"))
    corrected = result["corrected"]
    _assign(root, "CheckIfThis/OriginalFilingInd", "0" if corrected else "1", "Form 8985")
    _assign(root, "CheckIfThis/CorrectedFilingInd", "1" if corrected else "0", "Form 8985")
    _assign(root, "Total8986SubmittedWith8985Cnt", str(part_i["C_number_of_forms_8986"]), "Form 8985")
    _assign(root, "LineE/Form8985PageNum", match.group(1), "Form 8985")
    _assign(root, "LineE/TotalForm8985PageNum", match.group(2), "Form 8985")
    _dates(root, result["part_ii"], "Form 8985")
    _rows(root, result["part_iv"], "Form 8985")
    totals = result["part_iv_totals"]
    for key, path in (("f", "TotPartnerIncomeApprvModifAmt"),
                      ("g", "TotPartnerIncmReviewedYrAdjAmt"), ("h", "TotPartnerAsCorrectedAmt")):
        if key not in totals:
            raise guided("Form 8985", "Part IV totals",
                         f"Part IV totals have no {key} value.",
                         "Pass the result of form8986.form8985().")
        _assign(root, path, totals[key], "Form 8985")
    return _datasets_xml(root)


def fill_form8985(result, batch_index=0, *, source_pdf=None):
    """Return a copy of the official XFA Form 8985 with the calculated data stream.

    Dynamic XFA display/print requires Adobe Reader.  Entity identity, submitter
    type and Part III payment boxes are left blank because the engine result has
    no values for them.
    """
    pdf_bytes = _source_bytes("Form 8985", source_pdf)
    datasets = form8985_datasets(result, batch_index, source_pdf=pdf_bytes)
    return _inject(pdf_bytes, datasets, "Form 8985")


__all__ = ["OFFICIAL", "UNMAPPED_8986", "UNMAPPED_8985", "form8986_datasets",
           "form8985_datasets", "fill_form8986", "fill_form8986_all", "fill_form8985"]
