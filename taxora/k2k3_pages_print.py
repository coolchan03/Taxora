"""Official 2025 Schedule K-2/K-3 (Form 1065) pages beyond Part IV: Parts V and VI.

The pinned 2025 maps (data/pdf_field_maps/1065sk2-2025.json and 1065sk3-2025.json) map
every page, but pages other than Part IV use positional ``wN``/``cbN`` keys.  This module
places the Parts V and VI results from taxora.k2_part5, taxora.k2_part6 and the matching
K-3 results into those positional cells.  The layout tables below were read from the
printed widget geometry of the pinned PDFs:

- Schedule K-2 page 10 (Part V): 15 rows A-O.  Each row has (a)-(e) in the left table and
  (f), (g), (h), (i), (k) plus the (j) qualified-foreign-corporation check box in the
  right table.  Column (k) is reserved and is left blank.
- Schedule K-3 page 11 (Part V): the same 15-row table after the four identity fields
  (partnership name, EIN, partner name, partner TIN/SSN).
- Schedule K-2 page 11 (Part VI): line a separate-category code and line b U.S.-source
  check box; rows A-K in columns (a)-(g) and (h)-(n); line 1 total prints columns (e)-(g)
  and (h)-(n).
- Schedule K-3 page 12 (Part VI): the same table after the four identity fields.

Only Parts V and VI are produced here.  Pages for Parts VII-XIII are not built in this
printer (the remaining maps are positional and no verified semantic layout is written yet),
so their pages are never emitted.  Output is a single official page filled from reviewed
result values; every text is placed through the pinned, visually checked field map and the
pinned official PDF.  Nothing is invented: a missing required result field is refused.

K-3 callers can pass the full per-partner rows returned by k2_part5.schedules_k3 and
k2_part6.schedules_k3.  When a K-3 result came from the smaller k3_part5.part5 /
k3_part6.part6 helpers, pass ``source_rows`` (the reviewed K-2 rows for the same partner)
so the identity columns, and for Part V columns (e)-(g) and the (j) box, are filled from
reviewed input rather than left blank.
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from .individual_payroll import guided
from .pdf_fill import fill_form

PART_V_ROWS = 15
PART_VI_ROWS = 11
PART_V_COLUMNS = ("a_to_e", "f_to_i_k", "j")
PART_VI_COLUMNS = ("a_to_g", "h_to_n")
SUPPORTED = {"1065sk2": ("V", "VI"), "1065sk3": ("V", "VI")}
NOT_BUILT = ("VII", "VIII", "IX", "X", "XI", "XII", "XIII")

# (page, first suffix of the a-f columns, first suffix of the f-k columns, first check box)
_PART_V = {
    "1065sk2": (10, 3, 78, 1),
    "1065sk3": (11, 5, 80, 1),
}
# (page, first suffix of a-g, first suffix of h-n, total e-g suffixes, total h-n first suffix)
_PART_VI = {
    "1065sk2": (11, 4, 84, ("w81", "w82", "w83"), 161),
    "1065sk3": (12, 6, 86, ("w83", "w84", "w85"), 163),
}
_IDENTITY = {
    "1065sk2": (("w1", "name"), ("w2", "ein")),
    "1065sk3": (("w1", "name"), ("w2", "ein"), ("w3", "partner_name"), ("w4", "partner_tin")),
}
_LINE_A = {"1065sk2:VI": "w3", "1065sk3:VI": "w5"}
_LINE_B = {"1065sk2:VI": "cb1", "1065sk3:VI": "cb1"}


def part_v_rows(form: str) -> list[dict]:
    """The Part V row cells for one page: [{'a_to_e': (5 keys), 'f_to_i_k': (5 keys), 'j': key}]."""
    page, a0, f0, c0 = _PART_V[form]
    return [{"a_to_e": tuple(f"w{a0 + 5 * i + j}" for j in range(5)),
             "f_to_i_k": tuple(f"w{f0 + 5 * i + j}" for j in range(5)),
             "j": f"cb{c0 + i}"} for i in range(PART_V_ROWS)]


def part_vi_rows(form: str) -> list[dict]:
    """The Part VI row cells: [{'a_to_g': (7 keys), 'h_to_n': (7 keys)}] for rows A-K."""
    page, a0, h0, _total_eg, _total_hn = _PART_VI[form]
    return [{"a_to_g": tuple(f"w{a0 + 7 * i + j}" for j in range(7)),
             "h_to_n": tuple(f"w{h0 + 7 * i + j}" for j in range(7))} for i in range(PART_VI_ROWS)]


def _identity(form: str, fields: dict) -> dict:
    out = {}
    for suffix, label in _IDENTITY[form]:
        value = fields.get(label)
        if type(value) is not str or not value.strip():
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
                f"The {label.replace('_', ' ')} is required to print this page.",
                f"Enter the {label.replace('_', ' ')} before printing.")
        out[suffix] = value
    return out


def _money(value, label: str) -> str:
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
            f"{label} is not a dollar amount.",
            "Review the calculation result before printing.") from None
    if not amount.is_finite():
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
            f"{label} is not a dollar amount.",
            "Review the calculation result before printing.")
    return f"{amount:.2f}"


def _rate(value, label: str) -> str:
    try:
        rate = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
            f"{label} is not a spot rate.",
            "Review the spot rate before printing.") from None
    if not rate.is_finite():
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
            f"{label} is not a spot rate.",
            "Review the spot rate before printing.")
    return format(rate, "f")


def _date(value, label: str) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y%m%d")
    if isinstance(value, date):
        return value.strftime("%Y%m%d")
    if type(value) is str:
        for pattern in ("%Y%m%d", "%Y-%m-%d"):
            try:
                return datetime.strptime(value, pattern).strftime("%Y%m%d")
            except ValueError:
                pass
    raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
        f"{label} must be a date or YYYYMMDD text.",
        "Enter the printed date as YYYYMMDD.")


def _checkbox(value, label: str) -> str:
    if type(value) is not bool:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
            f"{label} needs an explicit yes/no.",
            "Mark the box fact yes or no before printing.")
    return "X" if value else ""


def _need_reviewed_rows(result, key: str, limit: int, label: str) -> list:
    if type(result) is not dict:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
            "The calculation result must be a mapping.", "Run the correct part calculation first.")
    rows = result.get(key)
    if type(rows) not in (list, tuple):
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
            f"The result has no {key} list.", "Run the correct part calculation first.")
    if len(rows) > limit:
        raise guided("Schedules K-2 and K-3 (Form 1065)", f"{label} print",
            f"{label} prints at most {limit} rows.", "Attach a statement for the extra rows.")
    return list(rows)


def _page(form: str, template_dir, page: int, values: dict) -> bytes:
    filled = fill_form(form, 2025, Path(template_dir) / f"f{form}--2025.pdf", values)
    writer = PdfWriter()
    writer.add_page(PdfReader(BytesIO(filled)).pages[page - 1])
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def _identity_values(form: str, page: int, name, ein, partner_name=None, partner_tin=None) -> dict:
    fields = {"name": name, "ein": ein, "partner_name": partner_name, "partner_tin": partner_tin}
    return {(page, suffix): value for suffix, value in _identity(form, fields).items()}


def k2_part5_page(k2, template_dir, *, name, ein):
    """Schedule K-2 Part V (page 10) from taxora.k2_part5.build()'s result."""
    rows = _need_reviewed_rows(k2, "rows", PART_V_ROWS, "Part V")
    page = _PART_V["1065sk2"][0]
    values = _identity_values("1065sk2", page, name, ein)
    cells = part_v_rows("1065sk2")
    for row, cell in zip(rows, cells):
        try:
            values.update({
                (page, cell["a_to_e"][0]): row["name"], (page, cell["a_to_e"][1]): row["id"],
                (page, cell["a_to_e"][2]): _date(row["date"], "Part V column (c)"),
                (page, cell["a_to_e"][3]): row["currency"],
                (page, cell["a_to_e"][4]): _money(row["e"], "Part V column (e)"),
                (page, cell["f_to_i_k"][0]): _money(row["f"], "Part V column (f)"),
                (page, cell["f_to_i_k"][1]): _rate(row["g"], "Part V column (g)"),
                (page, cell["f_to_i_k"][2]): _money(row["h"], "Part V column (h)"),
                (page, cell["f_to_i_k"][3]): _money(row["i"], "Part V column (i)"),
                (page, cell["j"]): _checkbox(row.get("j_qualified"), "Part V column (j)"),
            })
        except KeyError as exc:
            raise guided("Schedule K-2 (Form 1065)", "Part V print",
                f"Part V row is missing {exc.args[0]!r}.", "Run the reviewed Part V calculation again.") from None
    return _page("1065sk2", template_dir, page, values)


def k2_part6_page(k2, template_dir, *, name, ein):
    """Schedule K-2 Part VI (page 11) from taxora.k2_part6.build()'s result."""
    rows = _need_reviewed_rows(k2, "cfcs", PART_VI_ROWS, "Part VI")
    page, _a0, _h0, total_eg, total_h0 = _PART_VI["1065sk2"]
    values = _identity_values("1065sk2", page, name, ein)
    if type(k2.get("separate_category")) is not str or not k2["separate_category"].strip():
        raise guided("Schedule K-2 (Form 1065)", "Part VI print",
            "Part VI line a separate category code is missing.", "Enter the separate category code.")
    values[(page, _LINE_A["1065sk2:VI"])] = k2["separate_category"].strip()
    values[(page, _LINE_B["1065sk2:VI"])] = _checkbox(k2.get("us_source"), "Part VI line b")
    cells = part_vi_rows("1065sk2")
    for row, cell in zip(rows, cells):
        try:
            values.update({
                (page, cell["a_to_g"][0]): row["name"], (page, cell["a_to_g"][1]): row["id"],
                (page, cell["a_to_g"][2]): _date(row["tax_year_end"], "Part VI column (c)"),
            })
            for column, suffix in zip(("d", "e", "f", "g"), cell["a_to_g"][3:]):
                values[(page, suffix)] = _money(row[column], f"Part VI column ({column})")
            for column, suffix in zip(("h", "i", "j", "k", "l", "m", "n"), cell["h_to_n"]):
                values[(page, suffix)] = _money(row[column], f"Part VI column ({column})")
        except KeyError as exc:
            raise guided("Schedule K-2 (Form 1065)", "Part VI print",
                f"Part VI CFC row is missing {exc.args[0]!r}.",
                "Run the reviewed Part VI calculation again.") from None
    total = k2.get("line1_total")
    if type(total) is not dict:
        raise guided("Schedule K-2 (Form 1065)", "Part VI print",
            "Part VI line 1 total is missing.", "Run the reviewed Part VI calculation again.")
    for column, suffix in zip(("e", "f", "g"), total_eg):
        values[(page, suffix)] = _money(total.get(column), f"Part VI line 1 column ({column})")
    for column, suffix in zip(("h", "i", "j", "k", "l", "m", "n"), (f"w{total_h0 + j}" for j in range(7))):
        values[(page, suffix)] = _money(total.get(column), f"Part VI line 1 column ({column})")
    return _page("1065sk2", template_dir, page, values)


def _merged(rows, source_rows, required_fields):
    """Pair result rows with optional reviewed source rows; return merged dicts or refuse."""
    if source_rows is not None and len(source_rows) != len(rows):
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
            "source_rows must have one row per result row.",
            "Pass the reviewed K-2 rows for this partner in the same order.")
    out = []
    for index, row in enumerate(rows):
        if type(row) is not dict:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
                "A result row is not a mapping.", "Run the reviewed calculation again.")
        src = source_rows[index] if source_rows is not None else {}
        if type(src) is not dict:
            raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
                "A source row is not a mapping.", "Pass the reviewed K-2 rows as mappings.")
        merged = {**src, **{k: v for k, v in row.items() if v is not None}}
        for field in required_fields:
            if field not in merged or merged[field] in (None, ""):
                raise guided("Schedules K-2 and K-3 (Form 1065)", "Print",
                    f"Row {index + 1} is missing {field} for printing; pass it in source_rows.",
                    "Pass the reviewed K-2 rows in source_rows (or use the schedules_k3 result) so the printed columns are complete.")
        out.append(merged)
    return out


def k3_part5_page(k3, template_dir, *, name, ein, partner_name, partner_tin, source_rows=None):
    """Schedule K-3 Part V (page 11) from a partner's Part V result.

    Pass the part from k2_part5.schedules_k3 (full identity columns), or a result from
    k3_part5.part5 plus source_rows with the same reviewed row fields.
    """
    rows = _need_reviewed_rows(k3, "rows", PART_V_ROWS, "Part V")
    page = _PART_V["1065sk3"][0]
    values = _identity_values("1065sk3", page, name, ein, partner_name, partner_tin)
    cells = part_v_rows("1065sk3")
    merged = _merged(rows, source_rows, ("name", "id", "date", "currency", "e", "f", "g", "h", "i", "j_qualified"))
    for row, cell in zip(merged, cells):
        values.update({
            (page, cell["a_to_e"][0]): row["name"], (page, cell["a_to_e"][1]): row["id"],
            (page, cell["a_to_e"][2]): _date(row["date"], "Part V column (c)"),
            (page, cell["a_to_e"][3]): row["currency"],
            (page, cell["a_to_e"][4]): _money(row["e"], "Part V column (e)"),
            (page, cell["f_to_i_k"][0]): _money(row["f"], "Part V column (f)"),
            (page, cell["f_to_i_k"][1]): _rate(row["g"], "Part V column (g)"),
            (page, cell["f_to_i_k"][2]): _money(row["h"], "Part V column (h)"),
            (page, cell["f_to_i_k"][3]): _money(row["i"], "Part V column (i)"),
            (page, cell["j"]): _checkbox(row["j_qualified"], "Part V column (j)"),
        })
    return _page("1065sk3", template_dir, page, values)


def k3_part6_page(k3, template_dir, *, name, ein, partner_name, partner_tin,
                  source_rows=None, us_source=None):
    """Schedule K-3 Part VI (page 12) from a partner's Part VI result.

    The full result from k2_part6.schedules_k3 carries the separate category, us_source and
    each CFC's id and tax year end.  A result from k3_part6.part6 lacks those fields; pass
    source_rows (the reviewed K-2 CFC rows) or us_source (a bool) to complete the page.
    """
    rows = _need_reviewed_rows(k3, "cfcs", PART_VI_ROWS, "Part VI")
    page, _a0, _h0, total_eg, total_h0 = _PART_VI["1065sk3"]
    values = _identity_values("1065sk3", page, name, ein, partner_name, partner_tin)
    if type(k3.get("separate_category")) is not str or not k3["separate_category"].strip():
        raise guided("Schedule K-3 (Form 1065)", "Part VI print",
            "Part VI line a separate category code is missing.", "Enter the separate category code.")
    values[(page, _LINE_A["1065sk3:VI"])] = k3["separate_category"].strip()
    merged = _merged(rows, source_rows, ("name", "tax_year_end"))
    source_us = source_rows[0].get("us_source") if source_rows and type(source_rows[0]) is dict else None
    line_b = k3["us_source"] if "us_source" in k3 else (us_source if us_source is not None else source_us)
    if line_b is None:
        raise guided("Schedule K-3 (Form 1065)", "Part VI print",
            "Part VI line b U.S.-source answer is missing.",
            "Pass us_source=True or False (or use the schedules_k3 result).")
    values[(page, _LINE_B["1065sk3:VI"])] = _checkbox(line_b, "Part VI line b")
    cells = part_vi_rows("1065sk3")
    for row, cell in zip(merged, cells):
        ident = row.get("id") if row.get("id") not in (None, "") else row.get("ein")
        if ident in (None, ""):
            raise guided("Schedule K-3 (Form 1065)", "Part VI print",
                f"Part VI CFC {row['name']} is missing its EIN or reference ID for printing.",
                "Pass source_rows (the reviewed K-2 CFC rows) so column (b) is complete.")
        values.update({
            (page, cell["a_to_g"][0]): row["name"], (page, cell["a_to_g"][1]): ident,
            (page, cell["a_to_g"][2]): _date(row["tax_year_end"], "Part VI column (c)"),
        })
        for column, suffix in zip(("d", "e", "f", "g"), cell["a_to_g"][3:]):
            if column not in row:
                raise guided("Schedule K-3 (Form 1065)", "Part VI print",
                    f"Part VI CFC {row['name']} is missing column ({column}).",
                    "Run the reviewed Part VI calculation again.")
            values[(page, suffix)] = _money(row[column], f"Part VI column ({column})")
        for column, suffix in zip(("h", "i", "j", "k", "l", "m", "n"), cell["h_to_n"]):
            if column not in row:
                raise guided("Schedule K-3 (Form 1065)", "Part VI print",
                    f"Part VI CFC {row['name']} is missing column ({column}).",
                    "Run the reviewed Part VI calculation again.")
            values[(page, suffix)] = _money(row[column], f"Part VI column ({column})")
    total = k3.get("line1_total")
    if type(total) is not dict:
        raise guided("Schedule K-3 (Form 1065)", "Part VI print",
            "Part VI line 1 total is missing.", "Run the reviewed Part VI calculation again.")
    for column, suffix in zip(("e", "f", "g"), total_eg):
        values[(page, suffix)] = _money(total.get(column), f"Part VI line 1 column ({column})")
    for column, suffix in zip(("h", "i", "j", "k", "l", "m", "n"), (f"w{total_h0 + j}" for j in range(7))):
        values[(page, suffix)] = _money(total.get(column), f"Part VI line 1 column ({column})")
    return _page("1065sk3", template_dir, page, values)
