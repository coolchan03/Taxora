"""Fill the pinned 2025 Form 1120-S PDF set from entered data.

Uses only the visually checked field-map lines of ``data/pdf_field_maps`` (through
``taxora.print_set.build_return_set`` and ``taxora.pdf_fill``): page 1, Schedule K
(pages 3-4), Schedule L lines that are placed, and one Schedule K-1 (Form 1120-S)
per shareholder.  Schedule M-1/M-2 fields on page 5 use positional keys whose
line-by-line placement is not yet verified for printing, so they are left blank;
the return's calculated M-1/M-2 stay in the review text.  Page 2 (Schedule B) is
not mapped line by line.

A missing or empty attachment named in ``required_attachments`` is refused, as is
any required attachment derived from the return inputs (Form 4797 when page 1
takes a Form 4797 gain, Form 4562 when the sources include one).  Attachments
whose templates exist are supplied by the caller as ``{form_key: {(page, line): text}}``
and are ordered by IRS attachment sequence through ``build_return_set``.
"""
from decimal import Decimal
from pathlib import Path

from taxora.form1120s_return import build
from taxora.individual_payroll import WorkpaperError
from taxora.money import amount, money
from taxora.print_set import PrintSetError, build_return_set

# Page 1 input key -> printed line (lines 1c, 3, 6, 21-27 come from the chain result).
_INPUT_LINES = (
    ("gain_form_4797", "4"), ("other_income", "5"), ("salaries", "8"), ("repairs", "9"),
    ("bad_debts", "10"), ("rents", "11"), ("taxes_licenses", "12"), ("interest", "13"),
    ("depreciation", "14"), ("depletion", "15"), ("advertising", "16"), ("pension", "17"),
    ("employee_benefits", "18"), ("energy_efficient_buildings", "19"), ("other_deductions", "20"),
)
_RESULT_LINES = ("1c", "3", "6", "21", "22", "23a", "23b", "23c", "24z", "25", "26", "27")
_K1_SIMPLE = ("1", "2", "3", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9", "11")
_K1_CODED = {"10": 5, "12": 8, "13": 5, "15": 5, "16": 5, "17": 10}


def _fmt(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise WorkpaperError("A check box value must be X, not true or false.")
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


def _put(values, page, line, value):
    text = _fmt(value)
    if text is not None:
        values[(page, line)] = text


def page1_values(result, inputs):
    """Printed page 1 values from the built return and its entered page 1 inputs."""
    out = {}
    for line in _RESULT_LINES:
        if line in result["page1"]:
            _put(out, 1, line, result["page1"][line])
    for key, line in _INPUT_LINES:
        if key in inputs:
            _put(out, 1, line, inputs[key])
    sources = result.get("sources") or {}
    if "form_1125a" in sources:
        _put(out, 1, "2", sources["form_1125a"].get("8"))
    elif "cost_of_goods_sold" in inputs:
        _put(out, 1, "2", inputs["cost_of_goods_sold"])
    if "form_1125e" in sources:
        _put(out, 1, "7", sources["form_1125e"].get("4"))
    elif "compensation_officers" in inputs:
        _put(out, 1, "7", inputs["compensation_officers"])
    return out


def schedule_k_values(result):
    """Schedule K values (pages 3-4) from the built return."""
    out = {}
    k = result["schedule_k"]
    for line, value in k.items():
        if line == "18":
            _put(out, 4, "18", value)
        elif line in ("17a", "17b", "17c"):
            _put(out, 4, line, value)
        elif line not in ("3a", "3b"):
            _put(out, 3, line, value)
    # Lines 3a/3b are not printed on Schedule K (only 3c is); ignore them here.
    return out


def schedule_l_values(result):
    """Schedule L totals placed on the verified columns: (a) beginning, (d) end."""
    out = {}
    sched = result["schedule_l"]
    for line, value in sched["beginning"].items():
        if line in ("balanced", "difference"):
            continue
        _put(out, 4, f"L{line}.a", value)
    for line, value in sched["ending"].items():
        if line in ("balanced", "difference"):
            continue
        _put(out, 4, f"L{line}.d", value)
    return out


def _header_text(value):
    if value is None:
        return None
    text = str(value).strip()
    if not text or len(text) > 120 or any(ord(c) < 32 for c in text):
        raise WorkpaperError("K-1 header text must be one line of at most 120 characters.")
    return text


def k1_values(boxes, holder, parts):
    """One Schedule K-1 (Form 1120-S) page from the allocation's K-1 boxes and header parts."""
    out = {}
    for box in _K1_SIMPLE:
        if box in boxes:
            _put(out, 1, box, boxes[box])
    for prefix, slots in _K1_CODED.items():
        rows = []
        for key, amount in boxes.items():
            if not key.startswith(prefix) or len(key) != len(prefix) + 1 or not key[len(prefix):].isalpha():
                continue
            code = key[len(prefix):].upper()
            if not code.isalpha() or not code.isupper():
                continue
            if Decimal(str(amount)) == 0:
                continue
            rows.append((code, amount))
        if len(rows) > slots:
            raise WorkpaperError(f"K-1 box {prefix} has more than {slots} code rows; use a statement.")
        for index, (code, amount) in enumerate(sorted(rows), 1):
            out[(1, f"{prefix}.{index}.code")] = code
            _put(out, 1, f"{prefix}.{index}.amount", amount)
    name = _header_text((holder or {}).get("name"))
    tin = _header_text((holder or {}).get("tin"))
    if name is None or tin is None:
        raise WorkpaperError("A K-1 needs the shareholder's name and TIN.")
    out[(1, "A")] = name
    out[(1, "E")] = tin
    part = parts or {}
    shares = part.get("D") or {}
    for side, key in (("begin", "D.begin"), ("end", "D.end")):
        if shares.get("beginning" if side == "begin" else "ending") is not None:
            out[(1, key)] = str(shares["beginning" if side == "begin" else "ending"])
    if part.get("G") is not None:
        out[(1, "G")] = f"{Decimal(part['G']):.4f}"
    for block, prefix in (("H", "H"), ("I", "I")):
        row = part.get(block) or {}
        for side, suffix in (("beginning", "begin"), ("ending", "end")):
            if row.get(side) is not None:
                out[(1, f"{prefix}.{suffix}")] = f"{Decimal(row[side]):.0f}" if block == "H" else f"{row[side]}"
    f3 = part.get("F3")
    if f3:
        out[(1, "F3")] = str(f3)
    return out


def form_values(result, q):
    """Map of form key -> value dictionary for the 1120-S set (one K-1 instance per shareholder)."""
    values = {"1120s": {}}
    values["1120s"].update(page1_values(result, q["page1"]))
    values["1120s"].update(schedule_k_values(result))
    values["1120s"].update(schedule_l_values(result))
    k1s = []
    for pid in sorted(result["k1s"]):
        k1s.append(k1_values(result["k1s"][pid], q["shareholders"].get(pid), result["k1_parts"].get(pid)))
    values["1120ssk"] = k1s
    return values


def required_from_inputs(q, result):
    """Attachments the entered return calls for among forms whose maps are installed."""
    required = set()
    if "form4797_inputs" in q["page1"]:
        required.add("4797")
    if "form_4562" in (result.get("sources") or {}):
        required.add("4562")
    return required


def build_1120s_pdf(q, template_dir, *, attachments=None, required_attachments=(), copy="client"):
    """Return (result, pdf_bytes, manifest) for the complete 1120-S PDF set.

    ``attachments`` maps a form key to its print values; ``required_attachments``
    names forms that must be present.  Derived requirements are added.  No
    guessed field is filled: every key comes from the pinned field map.
    """
    result = build(q)
    values = form_values(result, q)
    if attachments:
        for form, form_values_map in attachments.items():
            if form in values:
                raise PrintSetError(f"Attachment {form!r} is already part of the 1120-S set.")
            values[form] = form_values_map
    required = set(required_attachments) | required_from_inputs(q, result)
    try:
        pdf, manifest = build_return_set("1120s", values, template_dir, required=sorted(required), copy=copy)
    except PrintSetError:
        raise
    return result, pdf, manifest


def default_template_dir(root=None):
    """Return the first pinned template folder that holds both 1120-S PDFs."""
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    for folder in (base / "data" / "form_library", base / "references" / "federal" / "irs" / "2025"):
        if (folder / "f1120s--2025.pdf").is_file() and (folder / "f1120ssk--2025.pdf").is_file():
            return folder
    return None
