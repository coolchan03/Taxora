"""Fill the pinned 2025 or 2024 Form 1120-S PDF set from entered data.

Uses only the visually checked field-map lines of ``data/pdf_field_maps`` (through
``taxora.print_set.build_return_set`` and ``taxora.pdf_fill``): page 1, Schedule K
(pages 3-4), Schedule L lines that are placed, and one Schedule K-1 (Form 1120-S)
per shareholder.  Schedule M-1 lines 1-8 (plus detail rows 3a/3b when the return
was given the printed detail inputs) and Schedule M-2 lines 1-8 columns (a)-(d)
are placed on page 5 through the verified map keys M1.* and M2.<col>.<line>
(checked against the rendered page on 2026-12-19).  For 2025 the page 1 Name
and EIN (map keys w5 and w6) come from the return header, and Schedule B is
placed from the computed answers: page 2 questions 1-11 (keys cb1-cb22,
w1-w48) and page 3 questions 12-16 (keys cb1-cb12, w1-w2), checked against
the printed pages of f1120s--2025.pdf on 2026-12-21.  Schedule K lines 14a
and 14b (the Schedules K-2/K-3 check boxes on page 3, keys cb15 and cb16) come
from the computed K-2/K-3 filing-exception result: line 14a ("reporting items
of international tax relevance") is checked when Schedules K-2 and K-3 must be
filed, and line 14b ("qualified for an exception to filing Schedule K-2") when
the domestic or small S corporation exception is met; when the exception facts
were not given, both stay blank.  The 2024 maps have no
Schedule B or header keys, so 2024 keeps those pages blank.

Tax year 2024 uses the 2024 maps (``1120s-2024.json``, ``1120ssk-2024.json``;
verified against the printed 2024 PDFs on 2026-12-19) and the 2024 attachment
sequence table.  The 2024 Schedule K line 14 is a K-2/K-3 checkbox with no
amount box, so a nonzero 2024 Schedule K line 14 is refused; 2024 Form 1125-A/
1125-E printing is refused because the 2024 template files (f1125a--2024.pdf,
f1125e--2024.pdf) are not in the 2024 template folder, although the verified
2024 maps are installed and pin the same PDFs as the 2025 templates.  A verified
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

from taxora import business_attachments, form1125a_pdf, form1125e_pdf
from taxora.field_map_generated import mapped_lines
from taxora.form1120s_return import build
from taxora.individual_payroll import WorkpaperError, guided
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
        raise guided("Form 1120-S", "check boxes",
            "A check box value must be X, not true or false.",
            "Give the check box value as \"X\", or null to leave it unchecked.")
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            value = Decimal(text)
        except Exception:
            return text
    if not isinstance(value, Decimal):
        raise guided("Form 1120-S", "money fields",
            "A money value must be a Decimal or decimal string.",
            "Give the amount as a Decimal or a decimal string.")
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
    if "form_4562" in sources:
        _put_year(out, "1120s", year, 1, "14", sources["form_4562"].get("page1_14"))
    if "form_4797" in sources:
        _put_year(out, "1120s", year, 1, "4", sources["form_4797"].get("17"))
    if "form_1125a" in sources:
        _put_year(out, "1120s", year, 1, "2", sources["form_1125a"].get("8"))
    elif "cost_of_goods_sold" in inputs:
        _put_year(out, "1120s", year, 1, "2", inputs["cost_of_goods_sold"])
    if "form_1125e" in sources:
        _put_year(out, "1120s", year, 1, "7", sources["form_1125e"].get("4"))
    elif "compensation_officers" in inputs:
        _put_year(out, "1120s", year, 1, "7", inputs["compensation_officers"])
    return out


# Verified 2025 page 1 identity keys: Name line (f1_4) and D Employer identification number (f1_13).
# The 2024 map has no w keys, so nothing is added for 2024.
_HEADER_KEYS = (("name", "w5"), ("ein", "w6"))


def header_values(header, year=2025):
    """Page 1 Name and EIN from the return header when the year's map has those keys."""
    out = {}
    if not isinstance(header, dict):
        return out
    present = set(mapped_lines("1120s", year))
    for field, key in _HEADER_KEYS:
        value = header.get(field)
        if isinstance(value, str) and value.strip() and f"p1:{key}" in present:
            out[(1, key)] = value.strip()
    return out


def _yes_no(out, page, yes_key, no_key, value):
    if value is True:
        out[(page, yes_key)] = "X"
    elif value is False:
        out[(page, no_key)] = "X"


def _number_text(value):
    """Plain decimal text for a percentage or share count (no exponent, no trailing zeros)."""
    text = format(Decimal(value), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def schedule_b_values(schedule_b, year=2025):
    """Schedule B values from the computed model on the verified 2025 map keys.

    Page 2 (questions 1-11): cb1-cb22 check boxes and w1-w48 text and table boxes.
    Page 3 (questions 12-16): cb1-cb12 check boxes and w1-w2 amounts.  Page 3 keys
    cb13/cb14 are the reserved question 17 boxes, and cb15/cb16 are the Schedule K
    K-2/K-3 boxes, so they are not Schedule B output (``k2k3_values`` prints
    those two boxes from the computed exception result).  Question 4a/4b has four
    printed rows; more rows are refused because this set has no statement page.
    2024 maps have no Schedule B keys, so 2024 adds nothing.
    """
    out = {}
    if not schedule_b or year != 2025:
        return out

    def text(page, key, value):
        if value is None:
            return
        clean = str(value).strip()
        if clean:
            out[(page, key)] = clean

    def amount(page, key, value):
        if value is not None:
            out[(page, key)] = _fmt(value)

    def rows(page, yes_key, no_key, answer_key, rows_key, columns, start, label):
        answered = schedule_b.get(answer_key)
        _yes_no(out, page, yes_key, no_key, answered)
        if not answered:
            return
        found = schedule_b.get(rows_key) or []
        if len(found) > 4:
            raise PrintSetError(f"Schedule B question {label} has {len(found)} rows; the 2025 form "
                                "prints four. Attach a statement for the extra rows or use four or fewer.")
        for index, row in enumerate(found):
            for offset, column in enumerate(columns):
                value = row.get(column)
                if column in ("percent", "max_percent") and value is not None:
                    value = _number_text(value)
                text(page, f"w{start + index * len(columns) + offset}", value)

    method = schedule_b.get("1")
    if method == "cash":
        out[(2, "cb1")] = "X"
    elif method == "accrual":
        out[(2, "cb2")] = "X"
    elif isinstance(method, dict) and method.get("other"):
        out[(2, "cb3")] = "X"
        text(2, "w1", method.get("other"))
    text(2, "w2", schedule_b.get("2a"))
    text(2, "w3", schedule_b.get("2b"))
    _yes_no(out, 2, "cb4", "cb5", schedule_b.get("3"))
    rows(2, "cb6", "cb7", "4a", "4a_rows", ("name", "ein", "country", "percent", "qsub_date"), 4, "4a")
    rows(2, "cb8", "cb9", "4b", "4b_rows", ("name", "ein", "entity_type", "country", "max_percent"), 24, "4b")
    _yes_no(out, 2, "cb10", "cb11", schedule_b.get("5a"))
    if schedule_b.get("5a"):
        lines = schedule_b.get("5a_lines") or {}
        text(2, "w44", lines.get("restricted"))
        text(2, "w45", lines.get("non_restricted"))
    _yes_no(out, 2, "cb12", "cb13", schedule_b.get("5b"))
    if schedule_b.get("5b"):
        lines = schedule_b.get("5b_lines") or {}
        text(2, "w46", lines.get("outstanding"))
        text(2, "w47", lines.get("if_executed"))
    _yes_no(out, 2, "cb14", "cb15", schedule_b.get("6"))
    if schedule_b.get("7") is True:
        out[(2, "cb16")] = "X"
    amount(2, "w48", schedule_b.get("8"))
    _yes_no(out, 2, "cb17", "cb18", schedule_b.get("9"))
    _yes_no(out, 2, "cb19", "cb20", schedule_b.get("10"))
    _yes_no(out, 2, "cb21", "cb22", schedule_b.get("11"))
    _yes_no(out, 3, "cb1", "cb2", schedule_b.get("12"))
    if schedule_b.get("12"):
        amount(3, "w1", schedule_b.get("12_amount"))
    _yes_no(out, 3, "cb3", "cb4", schedule_b.get("13"))
    _yes_no(out, 3, "cb5", "cb6", schedule_b.get("14a"))
    if schedule_b.get("14a"):
        _yes_no(out, 3, "cb7", "cb8", schedule_b.get("14b"))
    _yes_no(out, 3, "cb9", "cb10", schedule_b.get("15"))
    if schedule_b.get("15"):
        amount(3, "w2", schedule_b.get("15_amount"))
    _yes_no(out, 3, "cb11", "cb12", schedule_b.get("16"))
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


def k2k3_values(result, year=2025):
    """Schedule K lines 14a/14b check boxes (page 3 keys cb15/cb16) from the K-2/K-3 result.

    Printed 2025 Form 1120-S page 3, Schedule K line 14 (verified widget rectangles:
    c3_7[2] = cb15 beside line 14a, c3_8[0] = cb16 beside line 14b):
      14a  Attach Schedule K-2 (Form 1120-S) ... and check this box to indicate you
           are reporting items of international tax relevance.
      14b  Check this box if you qualified for an exception to filing Schedule K-2.
    Instructions for Form 1120-S (2025), page 37: check line 14a if reporting items of
    international tax relevance; check line 14b if an exception to filing Schedule K-2
    is met (and attach the statement).  The return's ``k2k3`` result
    (``form1120s_k2k3_exception.compute``) gives ``file_k2_k3``: True when neither the
    domestic filing exception nor the small S corporation filing exception is met, so
    Schedules K-2 and K-3 must be filed (box 14a); False when an exception is met (box
    14b).  When ``k2k3`` is None the exception facts were not given and both boxes stay
    blank.  2024 has no mapped keys for these boxes and its return path refuses k2k3.
    """
    if year != 2025:
        return {}
    k2k3 = result.get("k2k3") if isinstance(result, dict) else None
    if not k2k3:
        return {}
    return {(3, "cb15" if k2k3["file_k2_k3"] else "cb16"): "X"}


def schedule_l_values(result, year=2025):
    """Schedule L totals on page 4, in the columns the printed form leaves open."""
    from taxora.form1120_pdf import schedule_l_cells

    out = {}
    for cell, value in schedule_l_cells(result["schedule_l"]).items():
        _put_year(out, "1120s", year, 4, f"L{cell}", value)
    return out


def _header_text(value):
    if value is None:
        return None
    text = str(value).strip()
    if not text or len(text) > 120 or any(ord(c) < 32 for c in text):
        raise guided("Schedule K-1 (Form 1120-S)", "header",
            "K-1 header text must be one line of at most 120 characters.",
            "Give each K-1 header entry as non-blank text on one line, 120 characters or fewer.")
    return text


def k1_values(boxes, holder, parts, corporation=None):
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
            raise guided("Schedule K-1 (Form 1120-S)", f"box {prefix}",
                f"K-1 box {prefix} has more than {slots} code rows; use a statement.",
                f"Combine or move box {prefix} codes so at most {slots} rows remain, and report the rest on a statement.")
        for index, (code, amount) in enumerate(sorted(rows), 1):
            out[(1, f"{prefix}.{index}.code")] = code
            _put(out, 1, f"{prefix}.{index}.amount", amount)
    name = _header_text((holder or {}).get("name"))
    tin = _header_text((holder or {}).get("tin"))
    if name is None or tin is None:
        raise guided("Schedule K-1 (Form 1120-S)", "Part II",
            "A K-1 needs the shareholder's name and TIN.",
            "Add a non-blank name and tin to this shareholder's entry.")
    # Part I is the corporation (A EIN, B name); Part III's holder is E (TIN) and F1 (name).
    for box, key in (("A", "ein"), ("B", "name")):
        value = _header_text((corporation or {}).get(key))
        if value is not None:
            out[(1, box)] = value
    out[(1, "F1")] = name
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


_ATTACHMENT_2024 = {
    "1125a": ("Form 1125-A", "f1125a--2024.pdf", "f1125a--2025.pdf"),
    "1125e": ("Form 1125-E", "f1125e--2024.pdf", "f1125e--2025.pdf"),
}


def _missing_2024_template(form_key):
    """Refusal for a 2024 Form 1125-A/1125-E attachment whose template file is not installed."""
    name, missing, pinned = _ATTACHMENT_2024[form_key]
    return PrintSetError(
        f"2024 {name} official PDF printing is not enabled: the template {missing} is not in the "
        f"2024 template folder. The verified 2024 field map is installed and pins the same PDF as "
        f"{pinned}, but the pinned 2024 template file is absent. Print the 2024 return without "
        f"{name} or add the pinned template."
    )


def form_values(result, q, year=2025):
    """Map of form key -> value dictionary for the 1120-S set (one K-1 instance per shareholder)."""
    if year not in (2024, 2025):
        raise PrintSetError(f"Form 1120-S printing supports tax years 2024 and 2025, not {year!r}.")
    values = {"1120s": {}}
    values["1120s"].update(page1_values(result, q["page1"], year))
    values["1120s"].update(header_values(q.get("header"), year))
    values["1120s"].update(schedule_b_values(result.get("schedule_b"), year))
    values["1120s"].update(schedule_k_values(result, year))
    values["1120s"].update(k2k3_values(result, year))
    values["1120s"].update(schedule_l_values(result, year))
    values["1120s"].update(schedule_m1_values(result, q.get("schedule_m1"), year))
    values["1120s"].update(schedule_m2_values(result, year))
    k1s = []
    for pid in sorted(result["k1s"]):
        k1s.append(k1_values(result["k1s"][pid], q["shareholders"].get(pid), result["k1_parts"].get(pid), q.get("header")))
    values["1120ssk"] = k1s
    sources = result.get("sources") or {}
    raw_sources = q.get("sources") or {}
    if "form_1125a" in sources:
        if year == 2024:
            raise _missing_2024_template("1125a")
        values["1125a"] = form1125a_pdf.form_values(
            sources["form_1125a"], raw_sources.get("form_1125a"), header=_header(q))
    if "form_1125e" in sources:
        if year == 2024:
            raise _missing_2024_template("1125e")
        values["1125e"] = form1125e_pdf.form_values(sources["form_1125e"], header=_header(q))
    if year == 2025:
        f4562 = business_attachments.form4562(raw_sources.get("form_4562"), result.get("form4562_amortization"),
                                              _header(q), "Form 1120-S trade or business", pass_through=True)
        if f4562:
            values["4562"] = f4562
        f4797 = business_attachments.form4797(raw_sources.get("form_4797"), _header(q), pass_through=True)
        if f4797:
            values["4797"] = f4797
        gains = business_attachments.schedule_d_1120s(raw_sources.get("schedule_d"), _header(q))
        if gains:
            values["1120ssd"] = gains
        sales = business_attachments.form8949((raw_sources.get("schedule_d") or {}).get("form_8949"), _header(q))
        if sales:
            values["8949"] = sales
        if result.get("form8825"):
            values["8825"] = business_attachments.form8825(result["form8825"], _header(q))
    return values


def required_from_inputs(q, result, tax_year=2025):
    """Attachments the entered return calls for among forms whose maps are installed."""
    required = set()
    if "form4797_inputs" in q["page1"]:
        required.add("4797")
    if "form8825" in q:
        required.add("8825")
    sources = result.get("sources") or {}
    if "form_4562" in sources:
        required.add("4562")
    if "form_4797" in sources:
        required.add("4797")
    if "schedule_d" in sources:
        required.add("1120ssd")
        if "form_8949" in sources["schedule_d"]:
            required.add("8949")
    if "form_1125a" in sources:
        if tax_year == 2024:
            raise _missing_2024_template("1125a")
        required.add("1125a")
    if "form_1125e" in sources:
        if tax_year == 2024:
            raise _missing_2024_template("1125e")
        required.add("1125e")
    return required


def build_1120s_pdf(q, template_dir, *, attachments=None, required_attachments=(), copy="client",
                    tax_year=2025, result=None, approval=None):
    """Return (result, pdf_bytes, manifest) for the complete 1120-S PDF set.

    ``attachments`` maps a form key to its print values; ``required_attachments``
    names forms that must be present.  Derived requirements are added.  No
    guessed field is filled: every key comes from the pinned field map.

    Tax years 2024 and 2025 are supported.  For 2024 the verified 2024 maps and
    the 2024 attachment sequence table are used; 2024 Form 1125-A/1125-E
    attachments are refused because the 2024 template files (f1125a--2024.pdf,
    f1125e--2024.pdf) are not in the 2024 template folder (the 2024 maps are
    installed and pin the same PDFs as the 2025 templates), and a nonzero
    Schedule K line 14 (a checkbox on the 2024 form) is refused.  When
    ``result`` is None, ``form1120s_return.build(q, tax_year=tax_year)`` is
    called; a verified 2024 result dictionary may be passed with ``result=``.
    """
    if tax_year not in (2024, 2025):
        raise PrintSetError(f"Form 1120-S PDF set supports tax years 2024 and 2025, not {tax_year!r}.")
    from taxora import corporate_filing, form1120s_filing

    if approval is not None and (attachments or tax_year != 2025):
        raise PrintSetError("A 2025 filing copy holds only what was approved: leave out attachments.")
    if approval is not None or result is None:
        result = build(corporate_filing.core(q), tax_year=tax_year)
    if approval is not None:
        corporate_filing.check("1120s", approval, q, result)
    values = form_values(result, q, year=tax_year)
    if tax_year == 2025:
        values["1120s"].update(corporate_filing.mailing_values("1120s", q, result))
        form1120s_filing.complete(values, q, result)
    if attachments:
        for form, form_values_map in attachments.items():
            if form in values:
                raise PrintSetError(f"Attachment {form!r} is already part of the 1120-S set.")
            values[form] = form_values_map
    required = set(required_attachments) | required_from_inputs(q, result, tax_year=tax_year)
    pdf, manifest = build_return_set("1120s", values, template_dir, required=sorted(required), copy=copy,
                                     year=tax_year)
    pdf, manifest = corporate_filing.finish("1120s", pdf, manifest, q, approval=approval,
                                            result=result if tax_year == 2025 else None)
    return result, pdf, manifest


def default_template_dir(root=None, year=2025):
    """Return the first pinned template folder that holds both 1120-S PDFs for the year."""
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    for folder in (base / "data" / "form_library", base / "references" / "federal" / "irs" / str(year)):
        if (folder / f"f1120s--{year}.pdf").is_file() and (folder / f"f1120ssk--{year}.pdf").is_file():
            return folder
    return None
