"""Fill the pinned 2025 Form 1120 PDF set from entered data.

Fills page 1 and Schedule J (page 3) through the visually checked field-map lines,
Schedule L placed totals ((a) beginning, (d) end on page 6), and Schedule M-1 /
M-2 totals on page 6 (positional map keys checked against the printed lines by
the widget rectangles and a filled rendered page) with
``taxora.print_set.build_return_set``.  Itemized detail lines on M-1 and M-2
(lines 4/5/7/8 details and the extra itemize rows) have no entered values in the
return inputs and stay blank.  Schedule C page 2 and Schedule K pages 4-5 are not
line-mapped; Schedule M-3 (separate form) is placed after the Form 1120 when the return
files it, using data/pdf_field_maps/1120sm3-2025.json.  Required
attachments are refused when absent; attachments are ordered by IRS attachment
sequence.
"""
from decimal import Decimal
from pathlib import Path

from taxora import form1125a_pdf, form1125e_pdf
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


# Verified page-6 positional map keys (reading order from the printed 2025 form).
_M1_FIELDS = {"1": "m1_1", "2": "m1_2", "3": "m1_3", "4": "m1_10", "5": "m1_20",
              "6": "m1_22", "7": "m1_8", "8": "m1_18", "9": "m1_21", "10": "m1_23"}
_M2_FIELDS = {"1": "m2_1", "2": "m2_3", "3": "m2_11", "4": "m2_13",
              "6": "m2_9", "7": "m2_12", "8": "m2_14"}
_M2_DISTRIBUTIONS = (("cash_distributions", "m2_2"), ("stock_distributions", "m2_4"),
                     ("property_distributions", "m2_6"))


def schedule_m1_values(result):
    """Schedule M-1 totals on page 6; None when Schedule M-3 replaces it or it is left out."""
    m1 = result.get("schedule_m1")
    if not m1:
        return {}
    out = {}
    for line, field in _M1_FIELDS.items():
        if line in m1:
            _put(out, 6, field, m1[line])
    return out


def schedule_m2_values(result, q):
    """Schedule M-2 on page 6; distributions 5a-5c are the validated entered amounts."""
    m2 = result.get("schedule_m2")
    if not m2:
        return {}
    out = {}
    for line, field in _M2_FIELDS.items():
        if line in m2:
            _put(out, 6, field, m2[line])
    entered = q.get("schedule_m2") or {}
    for key, field in _M2_DISTRIBUTIONS:
        if key in entered:
            _put(out, 6, field, entered[key])
    return out


def schedule_m3_values(result, q):
    """Schedule M-3 page/line values for the separate official form; empty when not filed."""
    m3 = result.get("schedule_m3")
    if not m3:
        return {}
    out = {}
    header = q.get("header") or {}
    for page in (1, 2, 3):
        _put(out, page, "name", header.get("name"))
        _put(out, page, "ein", header.get("ein"))
    raw_part1 = (q.get("schedule_m3") or {}).get("part1") or {}
    for line, value in raw_part1.items():
        _put(out, 1, line, value)
    _put(out, 1, "11", m3["part1"]["11"])
    for part, page in (("part2", 2), ("part3", 3)):
        for line, cols in m3[part].items():
            for col in "abcd":
                if col in cols:
                    _put(out, page, f"{line}.{col}", cols[col])
    return out


def required_from_inputs(q, result):
    required = set()
    if result.get("form_8990") is not None or "form_8990" in q:
        required.add("8990")
    sources = result.get("sources") or {}
    if "form_1125a" in sources:
        required.add("1125a")
    if "form_1125e" in sources:
        required.add("1125e")
    if result.get("schedule_m3") is not None:
        required.add("1120sm3")
    return required


def _header(q):
    header = q.get("header") or {}
    if header.get("name") and header.get("ein"):
        return {"name": header["name"], "ein": header["ein"]}
    return None


def form_values(result, q):
    values = {"1120": {}}
    values["1120"].update(page1_values(result))
    values["1120"].update(schedule_j_values(result))
    values["1120"].update(schedule_l_values(result))
    values["1120"].update(schedule_m1_values(result))
    values["1120"].update(schedule_m2_values(result, q))
    m3 = schedule_m3_values(result, q)
    if m3:
        values["1120sm3"] = m3
    sources = result.get("sources") or {}
    raw_sources = q.get("sources") or {}
    if "form_1125a" in sources:
        values["1125a"] = form1125a_pdf.form_values(
            sources["form_1125a"], raw_sources.get("form_1125a"), header=_header(q))
    if "form_1125e" in sources:
        values["1125e"] = form1125e_pdf.form_values(sources["form_1125e"], header=_header(q))
    return values


def build_1120_pdf(q, template_dir, *, attachments=None, required_attachments=(), copy="client", tax_year=2025):
    """Return (result, pdf_bytes, manifest) for the Form 1120 PDF set (2024 or 2025).

    Page 1, Schedule J (page 3) and Schedule L/M-1/M-2 (page 6) come from the year's
    pinned field map (data/pdf_field_maps/1120-<year>.json). Pages 2, 4 and 5
    (Schedule C and K) are not line-mapped in either year.
    """
    if tax_year not in (2024, 2025):
        raise PrintSetError("Form 1120 PDF set supports tax years 2024 and 2025.")
    result = build(q, tax_year=tax_year)
    values = form_values(result, q)
    if attachments:
        for form, form_values_map in attachments.items():
            if form in values:
                raise PrintSetError(f"Attachment {form!r} is already part of the 1120 set.")
            values[form] = form_values_map
    required = set(required_attachments) | required_from_inputs(q, result)
    pdf, manifest = build_return_set("1120", values, template_dir, required=sorted(required), copy=copy, year=tax_year)
    return result, pdf, manifest


def default_template_dir(root=None, year=2025):
    if year not in (2024, 2025):
        raise PrintSetError("Form 1120 PDF set supports tax years 2024 and 2025.")
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    for folder in (base / "data" / "form_library", base / "references" / "federal" / "irs" / str(year)):
        if (folder / f"f1120--{year}.pdf").is_file():
            return folder
    return None
