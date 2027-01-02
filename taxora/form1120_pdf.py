"""Fill the pinned 2025 Form 1120 PDF set from entered data.

Fills page 1 and Schedule J (page 3) through the visually checked field-map lines,
Schedule C (page 2) from the calculated Schedule C result, Schedule K (pages 4-5)
from the reviewed Schedule K answers and question 13 result, Schedule L placed
totals on page 6 (gross and allowances in columns (a)/(c), the rest in (b)/(d)), and Schedule M-1 / M-2 totals on
page 6 (positional map keys checked against the printed lines by the widget
rectangles and a filled rendered page) with
``taxora.print_set.build_return_set``.  Itemized detail lines on M-1 and M-2
(lines 4/5/7/8 details and the extra itemize rows) have no entered values in the
return inputs and stay blank.  Schedule C and Schedule K use the verified
positional keys p2:w<n>, p4:cb<n>/p4:w<n> and p5:cb<n>/p5:w<n> recorded in
data/pdf_field_maps/1120-2025.json with their printed-form captions; preprinted
percentages and shaded/Reserved boxes stay blank.  Schedule M-3 (separate form)
is placed after the Form 1120 when the return files it, using
data/pdf_field_maps/1120sm3-2025.json.  For 2025 the page 1 A Name line and B
Employer identification number (map keys w4 and w5) come from the return header;
the 2024 map has no w keys, so 2024 leaves them blank.  When the return input has
Form 4562 Part VI amortization or Part V Section C answers, the filled 2025 Form
4562 (data/pdf_field_maps/4562-2025.json, taxora.form4562_pdf) is attached and
required; 2024 has no Part VI/Section C map, so a 2024 Form 4562 attachment is
refused.  Required attachments are refused when absent; attachments are ordered
by IRS attachment sequence.
"""
from decimal import Decimal
from pathlib import Path

from taxora import business_attachments, form1125a_pdf, form1125e_pdf, form4562_pdf
from taxora.form1120_return import build
from taxora.individual_payroll import WorkpaperError, guided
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
        raise guided("Form 1120", "PDF amounts",
            "A money value must be a Decimal or decimal string.",
            "Pass the amount as a Decimal or a decimal string, not another number type.")
    return amount(value)


def _put(out, page, line, value):
    text = _fmt(value)
    if text is not None:
        out[(page, line)] = text


def _raw(out, page, line, value):
    """Write a text or whole-number entry without money formatting (codes, counts, names)."""
    if value is None:
        return
    text = str(value).strip()
    if text:
        out[(page, line)] = text


def page1_values(result):
    out = {}
    for line, value in result["page1"].items():
        if line in ("nol",):
            continue
        _put(out, 1, line, value)
    return out


# Verified 2025 page 1 identity keys: A Name line (f1_4) and B Employer identification number (f1_11).
# The 2024 map has no w keys, so nothing is added for 2024.
_HEADER_KEYS = (("name", "w4"), ("ein", "w5"))


def header_values(header, year=2025):
    """Page 1 Name and EIN from the return header when the year's map has those keys."""
    out = {}
    if not isinstance(header, dict):
        return out
    from taxora.field_map_generated import mapped_lines
    present = set(mapped_lines("1120", year))
    for field, key in _HEADER_KEYS:
        value = header.get(field)
        if isinstance(value, str) and value.strip() and f"p1:{key}" in present:
            out[(1, key)] = value.strip()
    return out


def schedule_j_values(result):
    out = {}
    for line, value in (result.get("schedule_j") or {}).items():
        _put(out, 3, line, value)
    return out


# Form 1120 (2025) page 2 Schedule C: printed line/column -> verified positional map key.
_SCHEDULE_C_FIELDS = {
    "line1a": "w2", "line1c": "w77",
    "line2a": "w4", "line2c": "w6",
    "line4a": "w10", "line4c": "w12",
    "line5a": "w13", "line5c": "w15",
    "line6a": "w16", "line6c": "w18",
    "line7a": "w19", "line7c": "w21",
    "line8a": "w22", "line8c": "w24",
    "line10a": "w28", "line10c": "w30",
    "line11a": "w31", "line11c": "w33",
    "line12a": "w34", "line12c": "w36",
    "line13a": "w38", "line13c": "w39",
}


def schedule_c_values(result):
    """Schedule C (page 2) values from the calculated Schedule C result; empty when not filed."""
    sched = result.get("schedule_c")
    if not sched:
        return {}
    out = {}
    for line, key in _SCHEDULE_C_FIELDS.items():
        if line in sched:
            _put(out, 2, key, sched[line])
    # Line 9 column (a) subtotal adds lines 1-8; column (c) is the calculated line 9.
    line9a = sum((sched[f"line{n}a"] for n in ("1", "2", "4", "5", "6", "7", "8")), Decimal("0.00"))
    _put(out, 2, "w26", line9a)
    _put(out, 2, "w27", sched.get("line9"))
    # Line 22 column (c), line 23 column (a), line 24 column (c).
    _put(out, 2, "w72", sched.get("line22"))
    _put(out, 2, "w75", sched.get("line23"))
    _put(out, 2, "w76", sched.get("line24"))
    return out


# Form 1120 (2025) pages 4-5 Schedule K yes/no pairs -> verified positional map keys.
_SCHEDULE_K_CHOICES = {
    "3": (4, "cb4", "cb5"),
    "4a": (4, "cb6", "cb7"),
    "4b": (4, "cb8", "cb9"),
    "6": (4, "cb14", "cb15"),
    "14": (5, "cb3", "cb4"),
    "15a": (5, "cb5", "cb6"),
    "15b": (5, "cb7", "cb8"),
    "16": (5, "cb9", "cb10"),
    "17": (5, "cb11", "cb12"),
    "18": (5, "cb13", "cb14"),
    "19": (5, "cb15", "cb16"),
    "20": (5, "cb17", "cb18"),
    "22": (5, "cb21", "cb22"),
    "23": (5, "cb23", "cb24"),
    "27": (5, "cb31", "cb32"),
    "28": (5, "cb33", "cb34"),
    "30a": (5, "cb41", "cb42"),
    "30b": (5, "cb43", "cb44"),
    "30c": (5, "cb45", "cb46"),
    "31": (5, "cb47", "cb48"),
}
_SCHEDULE_K_ROWS = {
    "5a": ("w6", "w10", "w14"),
    "5b": ("w18", "w22", "w26"),
}


def _choice(out, page, yes_key, no_key, value):
    if value is True:
        out[(page, yes_key)] = "X"
    elif value is False:
        out[(page, no_key)] = "X"


def _k_rows(out, page, keys, rows, label):
    if len(rows) > len(keys):
        raise PrintSetError(f"Schedule K {label} has {len(rows)} rows; the form prints three. "
                            "Attach a statement for the extra rows or use three or fewer.")
    for row, start in zip(rows, keys):
        number = int(start[1:])
        _raw(out, page, start, row.get("name"))
        _raw(out, page, f"w{number + 1}", row.get("ein"))
        _raw(out, page, f"w{number + 2}", row.get("country"))
        _raw(out, page, f"w{number + 3}", row.get("percent"))


def schedule_k_values(result):
    """Schedule K pages 4-5 values from the reviewed answers and question 13; empty when absent."""
    out = {}
    k13 = result.get("schedule_k_13")
    if k13:
        out[(5, "cb1" if k13["answer"] == "Yes" else "cb2")] = "X"
        if k13.get("distributions") is not None:
            _put(out, 5, "w1", k13["distributions"])
    sched = result.get("schedule_k")
    if not sched:
        return out
    answers = sched["answers"]
    method = answers["1"]
    out[(4, {"cash": "cb1", "accrual": "cb2", "other": "cb3"}[method])] = "X"
    if method == "other":
        _raw(out, 4, "w1", answers.get("1_other"))
    _raw(out, 4, "w2", answers.get("2a"))
    _raw(out, 4, "w3", answers.get("2b"))
    _raw(out, 4, "w4", answers.get("2c"))

    for question in ("3", "4a", "4b", "6", "14", "15a", "16", "17", "18", "19",
                     "20", "22", "23", "27", "28", "30a", "30b", "30c", "31"):
        page, yes_key, no_key = _SCHEDULE_K_CHOICES[question]
        _choice(out, page, yes_key, no_key, answers.get(question))
    if answers.get("3"):
        parent = answers["3_parent"]
        _raw(out, 4, "w5", f"{parent['name']} ({parent['ein']})")
    for question, yes_key, no_key in (("5a", "cb10", "cb11"), ("5b", "cb12", "cb13")):
        rows = answers.get(question) or []
        out[(4, yes_key if rows else no_key)] = "X"
        _k_rows(out, 4, _SCHEDULE_K_ROWS[question], rows, f"question {question}")
    seven = answers.get("7")
    out[(4, "cb16" if seven is not None else "cb17")] = "X"
    if seven is not None:
        _raw(out, 4, "w30", seven["percent"])
        _raw(out, 4, "w31", seven["country"])
        _raw(out, 4, "w32", seven["forms_5472"])
    if answers.get("8") is True:
        out[(4, "cb18")] = "X"
    if answers.get("11") is True:
        out[(4, "cb19")] = "X"
    _put(out, 4, "w33", answers.get("9"))
    if answers.get("10") is not None:
        _raw(out, 4, "w34", answers["10"])
    _put(out, 4, "w35", answers.get("12"))
    if answers.get("15b") is not None:
        _choice(out, 5, "cb7", "cb8", answers["15b"])
    if answers.get("21") is not None:
        out[(5, "cb19")] = "X"
        _put(out, 5, "w2", answers["21"])
    else:
        out[(5, "cb20")] = "X"
    _choice(out, 5, "cb25", "cb26",
            any(answers.get(q) is True for q in ("24a", "24b", "24c")))
    if answers.get("25") is not None:
        out[(5, "cb27")] = "X"
        _put(out, 5, "w3", answers["25"])
    else:
        out[(5, "cb28")] = "X"
    twenty_six = answers.get("26")
    out[(5, "cb29" if twenty_six is not None else "cb30")] = "X"
    if twenty_six is not None:
        _raw(out, 5, "w4", twenty_six["vote"])
        _raw(out, 5, "w5", twenty_six["value"])
    if answers.get("29a") is True:
        out[(5, "cb35")] = "X"
        if answers.get("29b") is not None:
            _choice(out, 5, "cb37", "cb38", answers["29b"])
    else:
        out[(5, "cb36")] = "X"
    if answers.get("29c") is not None:
        _choice(out, 5, "cb39", "cb40", answers["29c"])
    return out


# Lines whose gross amount and "less" allowance sit in the inner columns (a) and (c).
_L_GROSS = {"2a": "2b", "10a": "10b", "11a": "11b", "13a": "13b"}


def schedule_l_cells(sched):
    """{"line.column": value} for Schedule L: inner columns for gross and allowance, outer for the rest."""
    out = {}
    for side, inner, outer in (("beginning", "a", "b"), ("ending", "c", "d")):
        rows = {line: value for line, value in sched[side].items() if line not in ("balanced", "difference")}
        less = {allowance: gross for gross, allowance in _L_GROSS.items()}
        for line, value in rows.items():
            if line in _L_GROSS:
                out[f"{line}.{inner}"] = value
            elif line in less:
                continue
            else:
                out[f"{line}.{outer}"] = value
        for allowance, gross in less.items():
            if allowance in rows:
                held = abs(Decimal(str(rows[allowance])))
                out[f"{allowance}.{inner}"] = held
                out[f"{allowance}.{outer}"] = Decimal(str(rows.get(gross, 0))) - held
    return out


def schedule_l_values(result):
    sched = result.get("schedule_l")
    if not sched:
        return {}
    out = {}
    for cell, value in schedule_l_cells(sched).items():
        _put(out, 6, f"L{cell}", value)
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


def _form4562_values(result, year=2025):
    """Form 4562 page-3 values from the return's Part VI/Section C wiring; empty when absent or 2024."""
    if year != 2025:
        return {}
    extras = result.get("form4562_amortization")
    if not extras:
        return {}
    return form4562_pdf.form_values(part_vi=extras.get("part_vi"), section_c=extras.get("section_c"))


def required_from_inputs(q, result, year=2025):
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
    if "form_4797" in sources:
        required.add("4797")
    if "schedule_d" in sources and year == 2025:
        required.add("1120sd")
        if "form_8949" in sources["schedule_d"]:
            required.add("8949")
    if "form_4562" in sources or _form4562_values(result, year):
        required.add("4562")
    return required


def _header(q):
    header = q.get("header") or {}
    if header.get("name") and header.get("ein"):
        return {"name": header["name"], "ein": header["ein"]}
    return None


def form_values(result, q, year=2025):
    values = {"1120": {}}
    values["1120"].update(page1_values(result))
    values["1120"].update(header_values(q.get("header"), year))
    values["1120"].update(schedule_j_values(result))
    values["1120"].update(schedule_c_values(result))
    values["1120"].update(schedule_k_values(result))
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
    if year == 2025:
        f4562 = business_attachments.form4562(raw_sources.get("form_4562"), result.get("form4562_amortization"),
                                              _header(q), "Form 1120 trade or business")
        if f4562:
            values["4562"] = f4562
        f4797 = business_attachments.form4797(raw_sources.get("form_4797"), _header(q))
        if f4797:
            values["4797"] = f4797
        if "schedule_d" in sources:
            values["1120sd"] = business_attachments.schedule_d_1120(
                raw_sources.get("schedule_d"), raw_sources.get("form_4797"), _header(q))
            sales = business_attachments.form8949((raw_sources.get("schedule_d") or {}).get("form_8949"), _header(q))
            if sales:
                values["8949"] = sales
    return values


def build_1120_pdf(q, template_dir, *, attachments=None, required_attachments=(), copy="client", tax_year=2025,
                   approval=None):
    """Return (result, pdf_bytes, manifest) for the Form 1120 PDF set (2024 or 2025).

    Page 1, Schedule J (page 3) and Schedule L/M-1/M-2 (page 6) come from the year's
    pinned field map (data/pdf_field_maps/1120-<year>.json). For 2025, the page 1
    Name and EIN, Schedule C (page 2) and Schedule K (pages 4-5) are filled from the
    return header, the calculated Schedule C result and reviewed Schedule K answers;
    2024 pages 2, 4 and 5 and the 2024 Name/EIN stay blank.
    """
    if tax_year not in (2024, 2025):
        raise PrintSetError("Form 1120 PDF set supports tax years 2024 and 2025.")
    if tax_year != 2025 and attachments and "4562" in attachments:
        raise PrintSetError("Form 4562 official PDF fill (Part VI and Section C) is built for tax year 2025 only.")
    from taxora import corporate_filing

    if approval is not None and (attachments or tax_year != 2025):
        raise PrintSetError("A 2025 filing copy holds only what was approved: leave out attachments.")
    result = build(corporate_filing.core(q), tax_year=tax_year)
    if approval is not None:
        corporate_filing.check("1120", approval, q, result)
    values = form_values(result, q, year=tax_year)
    if tax_year == 2025:
        values["1120"].update(corporate_filing.mailing_values("1120", q, result))
    if attachments:
        for form, form_values_map in attachments.items():
            if form in values:
                raise PrintSetError(f"Attachment {form!r} is already part of the 1120 set.")
            values[form] = form_values_map
    required = set(required_attachments) | required_from_inputs(q, result, tax_year)
    pdf, manifest = build_return_set("1120", values, template_dir, required=sorted(required), copy=copy, year=tax_year)
    pdf, manifest = corporate_filing.finish("1120", pdf, manifest, q, approval=approval)
    return result, pdf, manifest


def default_template_dir(root=None, year=2025):
    if year not in (2024, 2025):
        raise PrintSetError("Form 1120 PDF set supports tax years 2024 and 2025.")
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    for folder in (base / "data" / "form_library", base / "references" / "federal" / "irs" / str(year)):
        if (folder / f"f1120--{year}.pdf").is_file():
            return folder
    return None
