"""Fill the pinned 2025 or 2024 Form 1120-S PDF set from entered data.

Uses only the visually checked field-map lines of ``data/pdf_field_maps`` (through
``taxora.print_set.build_return_set`` and ``taxora.pdf_fill``): page 1, Schedule K
(pages 3-4), Schedule L lines that are placed, and one Schedule K-1 (Form 1120-S)
per shareholder.  Schedule M-1 lines 1-8 (plus detail rows 3a/3b when the return
was given the printed detail inputs) and Schedule M-2 lines 1-8 columns (a)-(d)
are placed on page 5 through the verified map keys M1.* and M2.<col>.<line>
(checked against the rendered page on 2026-12-19).  Page 2 (Schedule B) is not
mapped line by line.

Tax year 2024 uses the 2024 maps (``1120s-2024.json``, ``1120ssk-2024.json``;
verified against the printed 2024 PDFs on 2026-12-19) and the 2024 attachment
sequence table.  The 2024 Schedule K line 14 is a K-2/K-3 checkbox with no
amount box, so a nonzero 2024 Schedule K line 14 is refused; 2024 Form 1125-A/
1125-E printing is refused until a verified 2024 map is installed.  A verified
2024 result dictionary may be passed as ``result=``; otherwise
``form1120s_return.build(q, tax_year=2024)`` is called and its own refusal (if the
assembled return set is not verified yet) is propagated unchanged.

A missing or empty attachment named in ``required_attachments`` is refused, as is
any required attachment derived from the return inputs (Form 4797 when page 1
takes a Form 4797 gain, Form 4562 when the sources include one).  Attachments
whose templates exist are supplied by the caller as ``{form_key: {(page, line): text}}``
and are ordered by IRS attachment sequence through ``build_return_set``.
"""
from decimal import Decimal
from pathlib import Path

from taxora import form1125a_pdf, form1125e_pdf
from taxora.field_map_generated import mapped_lines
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


def _put_year(values, form, year, page, line, value):
    """Put a value only when the year's verified map has that line.

    A zero amount on a line the year's printed form does not have as an amount
    box (for example 2024 Schedule K line 14) is skipped; a nonzero amount is
    refused instead of being silently dropped.
    """
    text = _fmt(value)
    if text is None:
        return
    if f"p{page}:{line}" not in set(mapped_lines(form, year)):
        try:
            zero = Decimal(text) == 0
        except Exception:
            zero = False
        if zero:
            return
        raise PrintSetError(f"Form {form} line {line!r} on page {page} is not printed on the "
                            f"{year} form with an amount box; refusing to drop {text}.")
    values[(page, line)] = text


def page1_values(result, inputs, year=2025):
    """Printed page 1 values from the built return and its entered page 1 inputs."""
    out = {}
    for line in _RESULT_LINES:
        if line in result["page1"]:
            _put_year(out, "1120s", year, 1, line, result["page1"][line])
    for key, line in _INPUT_LINES:
        if key in inputs:
            _put_year(out, "1120s", year, 1, line, inputs[key])
    sources = result.get("sources") or {}
    if "form_1125a" in sources:
        _put_year(out, "1120s", year, 1, "2", sources["form_1125a"].get("8"))
    elif "cost_of_goods_sold" in inputs:
        _put_year(out, "1120s", year, 1, "2", inputs["cost_of_goods_sold"])
    if "form_1125e" in sources:
        _put_year(out, "1120s", year, 1, "7", sources["form_1125e"].get("4"))
    elif "compensation_officers" in inputs:
        _put_year(out, "1120s", year, 1, "7", inputs["compensation_officers"])
    return out


def schedule_k_values(result, year=2025):
    """Schedule K values (pages 3-4) from the built return."""
    out = {}
    k = result["schedule_k"]
    for line, value in k.items():
        if line == "18":
            _put_year(out, "1120s", year, 4, "18", value)
        elif line in ("17a", "17b", "17c"):
            _put_year(out, "1120s", year, 4, line, value)
        elif line not in ("3a", "3b"):
            _put_year(out, "1120s", year, 3, line, value)
    # Lines 3a/3b are not printed on Schedule K (only 3c is); ignore them here.
    return out


def schedule_l_values(result, year=2025):
    """Schedule L totals placed on the verified columns: (a) beginning, (d) end."""
    out = {}
    sched = result["schedule_l"]
    for line, value in sched["beginning"].items():
        if line in ("balanced", "difference"):
            continue
        _put_year(out, "1120s", year, 4, f"L{line}.a", value)
    for line, value in sched["ending"].items():
        if line in ("balanced", "difference"):
            continue
        _put_year(out, "1120s", year, 4, f"L{line}.d", value)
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


def schedule_m1_values(result, inputs=None, year=2025):
    """Schedule M-1 page 5 lines 1-8 from the built return (verified map keys M1.*).

    Detail rows 3a/3b print only when the return was given the printed detail
    inputs (``depreciation_books_not_k``).  Line 8 is the schedule result
    (line 4 less line 7).
    """
    out = {}
    m1 = result.get("schedule_m1") or {}
    for line, key in (("1", "M1.1"), ("2", "M1.2"), ("3", "M1.3"), ("4", "M1.4"),
                      ("5", "M1.5"), ("6", "M1.6"), ("7", "M1.7"), ("result", "M1.8")):
        if line in m1:
            _put_year(out, "1120s", year, 5, key, m1[line])
    if isinstance(inputs, dict) and "depreciation_books_not_k" in inputs:
        if "3a" in m1:
            _put_year(out, "1120s", year, 5, "M1.3a", m1["3a"])
        if "3b" in m1:
            _put_year(out, "1120s", year, 5, "M1.3b", m1["3b"])
    return out


def schedule_m2_values(result, year=2025):
    """Schedule M-2 page 5 lines 1-8, columns (a)-(d), from the derived return."""
    out = {}
    lines = (result.get("schedule_m2") or {}).get("lines") or {}
    for col in "abcd":
        column = lines.get(col) or {}
        for line in "12345678":
            if line in column:
                _put_year(out, "1120s", year, 5, f"M2.{col}.{line}", column[line])
    return out


def _header(q):
    header = q.get("header") or {}
    if header.get("name") and header.get("ein"):
        return {"name": header["name"], "ein": header["ein"]}
    return None


def form_values(result, q, year=2025):
    """Map of form key -> value dictionary for the 1120-S set (one K-1 instance per shareholder)."""
    if year not in (2024, 2025):
        raise PrintSetError(f"Form 1120-S printing supports tax years 2024 and 2025, not {year!r}.")
    values = {"1120s": {}}
    values["1120s"].update(page1_values(result, q["page1"], year))
    values["1120s"].update(schedule_k_values(result, year))
    values["1120s"].update(schedule_l_values(result, year))
    values["1120s"].update(schedule_m1_values(result, q.get("schedule_m1"), year))
    values["1120s"].update(schedule_m2_values(result, year))
    k1s = []
    for pid in sorted(result["k1s"]):
        k1s.append(k1_values(result["k1s"][pid], q["shareholders"].get(pid), result["k1_parts"].get(pid)))
    values["1120ssk"] = k1s
    sources = result.get("sources") or {}
    raw_sources = q.get("sources") or {}
    if "form_1125a" in sources:
        if year == 2024:
            raise PrintSetError("2024 Form 1125-A official PDF printing is not verified: no 2024 "
                                "field map is installed. Use the 2024 calculation result without printing 1125-A.")
        values["1125a"] = form1125a_pdf.form_values(
            sources["form_1125a"], raw_sources.get("form_1125a"), header=_header(q))
    if "form_1125e" in sources:
        if year == 2024:
            raise PrintSetError("2024 Form 1125-E official PDF printing is not verified: no 2024 "
                                "field map is installed. Use the 2024 calculation result without printing 1125-E.")
        values["1125e"] = form1125e_pdf.form_values(sources["form_1125e"], header=_header(q))
    return values


def required_from_inputs(q, result, tax_year=2025):
    """Attachments the entered return calls for among forms whose maps are installed."""
    required = set()
    if "form4797_inputs" in q["page1"]:
        required.add("4797")
    sources = result.get("sources") or {}
    if "form_4562" in sources:
        required.add("4562")
    if "form_1125a" in sources:
        if tax_year == 2024:
            raise PrintSetError("2024 Form 1125-A official PDF printing is not verified: no 2024 field map.")
        required.add("1125a")
    if "form_1125e" in sources:
        if tax_year == 2024:
            raise PrintSetError("2024 Form 1125-E official PDF printing is not verified: no 2024 field map.")
        required.add("1125e")
    return required


def build_1120s_pdf(q, template_dir, *, attachments=None, required_attachments=(), copy="client",
                    tax_year=2025, result=None):
    """Return (result, pdf_bytes, manifest) for the complete 1120-S PDF set.

    ``attachments`` maps a form key to its print values; ``required_attachments``
    names forms that must be present.  Derived requirements are added.  No
    guessed field is filled: every key comes from the pinned field map.

    Tax years 2024 and 2025 are supported.  For 2024 the verified 2024 maps and
    the 2024 attachment sequence table are used; 2024 Form 1125-A/1125-E
    attachments are refused because no 2024 map is installed, and a nonzero
    Schedule K line 14 (a checkbox on the 2024 form) is refused.  When
    ``result`` is None, ``form1120s_return.build(q, tax_year=tax_year)`` is
    called; a verified 2024 result dictionary may be passed with ``result=``.
    """
    if tax_year not in (2024, 2025):
        raise PrintSetError(f"Form 1120-S PDF set supports tax years 2024 and 2025, not {tax_year!r}.")
    if result is None:
        result = build(q, tax_year=tax_year)
    values = form_values(result, q, year=tax_year)
    if attachments:
        for form, form_values_map in attachments.items():
            if form in values:
                raise PrintSetError(f"Attachment {form!r} is already part of the 1120-S set.")
            values[form] = form_values_map
    required = set(required_attachments) | required_from_inputs(q, result, tax_year=tax_year)
    pdf, manifest = build_return_set("1120s", values, template_dir, required=sorted(required), copy=copy,
                                     year=tax_year)
    return result, pdf, manifest


def default_template_dir(root=None, year=2025):
    """Return the first pinned template folder that holds both 1120-S PDFs for the year."""
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    for folder in (base / "data" / "form_library", base / "references" / "federal" / "irs" / str(year)):
        if (folder / f"f1120s--{year}.pdf").is_file() and (folder / f"f1120ssk--{year}.pdf").is_file():
            return folder
    return None
