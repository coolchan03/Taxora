"""Official 2025 Schedule K-2/K-3 (Form 1065) pages beyond Part IV: Parts V-XIII.

The pinned 2025 maps (data/pdf_field_maps/1065sk2-2025.json and 1065sk3-2025.json) map
every page, but pages other than Part IV use positional ``wN``/``cbN`` keys.  This module
places the Part V-XIII results from the K-2/K-3 calculations into those positional cells
using layouts read from the pinned PDFs' widget geometry.  The layout tables below were read from the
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

Parts VII-XIII layouts were read from the pinned PDF widget geometry: Part VII Sections 1
and 2, Part VIII section 960 lines 1a-5 including unit rows, Part IX Sections 1 and 2,
Part X Sections 1-3 (Section 4 is reserved), Parts XI-XII on one page, and K-3 Part XIII.
Output is a single official page filled from reviewed result values; every text is placed
through the pinned, visually checked field map and the pinned official PDF.  Nothing is
invented: a missing required result field is refused.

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
SUPPORTED = {"1065sk2": ("V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"),
             "1065sk3": ("V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII")}
NOT_BUILT = ()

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


# ---------------------------------------------------------------------------
# Parts VII-XIII: verified layouts from the pinned 2025 widget geometry.
#
# Layouts were read from the pinned maps and widget rectangles.  On Part VIII
# the gray, read-only first cell in each total row is the country-code cell and
# is left blank; the three amount cells follow it.  A unit row has unit, country,
# column (ii), (iii), (iv).  On Part VII page 12 the second table is columns
# (f)-(j): description, dates acquired, shares held, value, election code, then
# four check boxes (k)-(n).  On Part VII page 13 the two tables are columns
# (a)-(i) and (j)-(o) for items A-L.
# ---------------------------------------------------------------------------

_P7 = {
    "1065sk2": {"s1": (12, 3, 63, 1), "s2": (13, 3, 111)},
    "1065sk3": {"s1": (13, 5, 65, 1), "s2": (14, 5, 113)},
}

def _text(value):
    return None if value is None else str(value)


def _put(values, page, suffix, value):
    if value is not None:
        values[(page, suffix)] = value


def _part7_placed(rows, label):
    if type(rows) not in (list, tuple):
        raise guided("Schedules K-2 and K-3 (Form 1065)", f"{label} print",
            f"{label} rows must be a list.", "Pass the reviewed Part VII rows.")
    if len(rows) > 12:
        raise guided("Schedules K-2 and K-3 (Form 1065)", f"{label} print",
            f"{label} prints at most 12 rows (A-L).", "Attach a statement for the extra rows.")
    placed, next_index = [None] * 12, 0
    for row in rows:
        if type(row) is not dict:
            raise guided("Schedules K-2 and K-3 (Form 1065)", f"{label} print",
                "A Part VII row must be a mapping.", "Pass each PFIC row as a mapping.")
        item = row.get("item")
        if type(item) is str and len(item) == 1 and item.upper() in "ABCDEFGHIJKL":
            index = "ABCDEFGHIJKL".index(item.upper())
            if placed[index] is not None:
                raise guided("Schedules K-2 and K-3 (Form 1065)", f"{label} print",
                    f"Part VII item {item.upper()} appears more than once.", "Give each PFIC one item letter.")
        else:
            while next_index < 12 and placed[next_index] is not None:
                next_index += 1
            if next_index == 12:
                raise guided("Schedules K-2 and K-3 (Form 1065)", f"{label} print",
                    "Part VII has no free item row.", "Use item letters A-L.")
            index = next_index
        placed[index] = row
        next_index = max(next_index, index + 1)
    return placed


def _part7_section1_page(form, part7, template_dir, *, name, ein, partner_name=None,
                         partner_tin=None, section1=None):
    page, a0, f0, c0 = _P7[form]["s1"]
    values = _identity_values(form, page, name, ein, partner_name, partner_tin)
    placed = _part7_placed(section1 if section1 is not None else [], "Part VII Section 1")
    for i, row in enumerate(placed):
        if row is None:
            continue
        a = [f"w{a0 + 5 * i + j}" for j in range(5)]
        f = [f"w{f0 + 5 * i + j}" for j in range(5)]
        ident = row.get("id", row.get("ein"))
        _put(values, page, a[0], _text(row.get("name")))
        _put(values, page, a[1], _text(ident))
        _put(values, page, a[2], _text(row.get("address")))
        _put(values, page, a[3], _text(row.get("tax_year_begin", row.get("beginning_of_tax_year"))))
        _put(values, page, a[4], _text(row.get("tax_year_end", row.get("ending_of_tax_year"))))
        _put(values, page, f[0], _text(row.get("share_class", row.get("class_description", row.get("description")))))
        _put(values, page, f[1], _text(row.get("dates_acquired")))
        _put(values, page, f[2], _text(row.get("total_shares", row.get("shares_held"))))
        if row.get("total_value") is not None:
            _put(values, page, f[3], _money(row["total_value"], "Part VII column (i) value"))
        _put(values, page, f[4], _text(row.get("election_code", row.get("election"))))
        for j, column in enumerate(("k", "l", "m", "n")):
            if row.get(column) is not None:
                _put(values, page, f"cb{c0 + 4 * i + j}", _checkbox(row[column], f"Part VII column ({column})"))
    return _page(form, template_dir, page, values)


def _part7_section2_page(form, part7, template_dir, *, name, ein, partner_name=None,
                         partner_tin=None):
    page, a0, h0 = _P7[form]["s2"]
    if type(part7) is not dict:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part VII print",
            "The Part VII result must be a mapping.", "Run the reviewed Part VII calculation first.")
    rows = part7.get("rows")
    if type(rows) not in (list, tuple):
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part VII print",
            "The Part VII result has no rows list.", "Run the reviewed Part VII calculation first.")
    values = _identity_values(form, page, name, ein, partner_name, partner_tin)
    placed = _part7_placed(rows, "Part VII Section 2")
    for i, row in enumerate(placed):
        if row is None:
            continue
        a = [f"w{a0 + 9 * i + j}" for j in range(9)]
        h = [f"w{h0 + 6 * i + j}" for j in range(6)]
        ident = row.get("id", row.get("ein"))
        texts = ((a[0], row.get("name")), (a[1], ident), (a[6], row.get("dates_acquired")),
                 (a[8], row.get("distribution_dates")), (h[2], row.get("disposal_dates")))
        for suffix, value in texts:
            _put(values, page, suffix, _text(value))
        amounts = ((a[2], "ordinary_earnings"), (a[3], "net_capital_gain"),
                   (a[4], "fmv_begin"), (a[5], "fmv_end"), (a[7], "distributions"),
                   (h[0], "creditable_taxes"), (h[1], "prior_distributions"),
                   (h[3], "amount_realized"), (h[4], "tax_basis"), (h[5], "gain_loss"))
        for suffix, key in amounts:
            if row.get(key) is not None:
                _put(values, page, suffix, _money(row[key], f"Part VII {key}"))
    return _page(form, template_dir, page, values)


def k2_part7_pages(part7, template_dir, *, name, ein, section1=None):
    """Schedule K-2 Part VII pages 12-13 (Section 1 from reviewed rows, Section 2 from result)."""
    return (_part7_section1_page("1065sk2", part7, template_dir, name=name, ein=ein, section1=section1),
            _part7_section2_page("1065sk2", part7, template_dir, name=name, ein=ein))


def k3_part7_pages(part7, template_dir, *, name, ein, partner_name, partner_tin, section1=None):
    """Schedule K-3 Part VII pages 13-14 for one partner."""
    return (_part7_section1_page("1065sk3", part7, template_dir, name=name, ein=ein,
                                 partner_name=partner_name, partner_tin=partner_tin, section1=section1),
            _part7_section2_page("1065sk3", part7, template_dir, name=name, ein=ein,
                                 partner_name=partner_name, partner_tin=partner_tin))


_P8 = {
    "1065sk2": {"p1": 14, "p2": 15, "h": ("w3", "w4", "w5", "w6"), "rows1": 7, "rows2": 3},
    "1065sk3": {"p1": 15, "p2": 16, "h": ("w5", "w6", "w7", "w8"), "rows1": 9, "rows2": 5},
}


def _p8_headers(values, form, header):
    cfg = _P8[form]
    page = cfg["p1"]
    h = cfg["h"]
    for suffix, key in zip(h, ("cfc_ein", "category", "grouping", "functional_currency")):
        _put(values, page, suffix, _text(header.get(key)))
    for j, key in enumerate(("multiple_countries", "us_source", "foreign_oil_gas")):
        if header.get(key) is not None:
            _put(values, page, f"cb{j + 1}", _checkbox(header[key], f"Part VIII box {key}"))


def _p8_unit_row(values, page, keys, unit):
    _put(values, page, keys[0], _text(unit.get("unit")))
    _put(values, page, keys[1], _text(unit.get("country")))
    for suffix, key in zip(keys[2:], ("share_net_income", "cfc_total_net_income", "current_year_taxes")):
        if unit.get(key) is not None:
            _put(values, page, suffix, _money(unit[key], f"Part VIII {key}"))


def _p8_total_row(values, page, keys, total):
    for suffix, key in zip(keys[1:], ("share_net_income", "cfc_total_net_income", "current_year_taxes")):
        if total.get(key) is not None:
            _put(values, page, suffix, _money(total[key], f"Part VIII total {key}"))


def _p8_lines(values, page, base, lines, *, page2=False):
    if page2:
        if "2" in lines:
            row = lines["2"].get("row", lines["2"].get("total", {}))
            for j, key in enumerate(("country", "share_net_income", "cfc_total_net_income", "current_year_taxes")):
                suffix = f"w{base + j}"
                if key == "country":
                    _put(values, page, suffix, _text(row.get(key)))
                elif row.get(key) is not None:
                    _put(values, page, suffix, _money(row[key], f"Part VIII line 2 {key}"))
        pos = base + 4
        for number in ("3", "4"):
            if number in lines:
                entry = lines[number]
                _p8_total_row(values, page, [f"w{pos + j}" for j in range(4)], entry.get("total", {}))
                units = entry.get("units", [])
                if len(units) > 2:
                    raise guided("Schedule K-2/K-3 (Form 1065)", "Part VIII print",
                        f"Part VIII line {number} has {len(units)} unit rows; the form has 2.",
                        "Attach an expansion statement for the extra units.")
                for i, unit in enumerate(units):
                    keys = [f"w{pos + 4 + 5 * i + j}" for j in range(5)]
                    _p8_unit_row(values, page, keys, unit)
            pos += 14
        _p8_total_row(values, page, [f"w{base + 32 + j}" for j in range(4)], lines.get("5", {}))
        return
    base0 = base
    for i, sub in enumerate(("a", "b", "c", "d", "e", "f", "g", "h", "i", "j")):
        if f"1{sub}" not in lines:
            continue
        entry = lines[f"1{sub}"]
        pos = base0 + 14 * i
        _p8_total_row(values, page, [f"w{pos + j}" for j in range(4)], entry.get("total", {}))
        units = entry.get("units", [])
        if len(units) > 2:
            raise guided("Schedule K-2/K-3 (Form 1065)", "Part VIII print",
                f"Part VIII line 1{sub} has {len(units)} unit rows; the form has 2.",
                "Attach an expansion statement for the extra units.")
        for u, unit in enumerate(units):
            keys = [f"w{pos + 4 + 5 * u + j}" for j in range(5)]
            _p8_unit_row(values, page, keys, unit)
    pos = base0 + 140
    for sub, offset in (("k", 0), ("l", 4), ("m", 8)):
        entry = lines.get(f"1{sub}")
        if entry:
            _p8_total_row(values, page, [f"w{pos + offset + j}" for j in range(4)], entry.get("total", {}))


def _part8_pages(form, result, template_dir, *, name, ein, partner_name=None, partner_tin=None,
                 header):
    if type(result) is not dict or type(result.get("lines")) is not dict:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part VIII print",
            "The Part VIII result must be a mapping with lines.", "Run the reviewed Part VIII calculation first.")
    cfg = _P8[form]
    lines = {**result["lines"], "5": result.get("5", {})}
    p1, p2 = cfg["p1"], cfg["p2"]
    values1 = _identity_values(form, p1, name, ein, partner_name, partner_tin)
    _p8_headers(values1, form, header)
    _p8_lines(values1, p1, cfg["rows1"], lines)
    values2 = _identity_values(form, p2, name, ein, partner_name, partner_tin)
    _p8_lines(values2, p2, cfg["rows2"], lines, page2=True)
    return (_page(form, template_dir, p1, values1), _page(form, template_dir, p2, values2))


def k2_part8_pages(result, template_dir, *, name, ein, header):
    """Schedule K-2 Part VIII pages 14-15.  ``header`` holds the reviewed top fields."""
    return _part8_pages("1065sk2", result, template_dir, name=name, ein=ein, header=header)


def k3_part8_pages(result, template_dir, *, name, ein, partner_name, partner_tin, header):
    """Schedule K-3 Part VIII pages 15-16 for one partner."""
    return _part8_pages("1065sk3", result, template_dir, name=name, ein=ein,
                        partner_name=partner_name, partner_tin=partner_tin, header=header)


# Part IX (BEAT): page 15/16 on K-2, page 16/17 on K-3.
_P9 = {
    "1065sk2": {"p1": 15, "p2": 16, "s1": 39, "s2": 54, "next": 3},
    "1065sk3": {"p1": 16, "p2": 17, "s1": 41, "s2": 56, "next": 5},
}
_P9_SECTION2 = ("7", "8", "9", "10a", "10b", "11", "12", "13", "14a", "14b", "15")


def _p9_row3(values, page, start, row):
    for j, column in enumerate(("a", "b", "c")):
        if row.get(column) is not None:
            _put(values, page, f"w{start + j}", _money(row[column], f"Part IX column ({column})"))


def _part9_pages(form, result, template_dir, *, name, ein, partner_name=None, partner_tin=None):
    cfg = _P9[form]
    if type(result) is not dict:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part IX print",
            "The Part IX result must be a mapping.", "Run the reviewed Part IX calculation first.")
    p1, p2 = cfg["p1"], cfg["p2"]
    values1 = _identity_values(form, p1, name, ein, partner_name, partner_tin)
    s1 = result.get("section1", {}).get("lines", {}) if isinstance(result.get("section1"), dict) else {}
    for i in range(4):
        _p9_row3(values1, p1, cfg["s1"] + 3 * i, s1.get(str(i + 1), {}))
    _p9_row3(values1, p1, cfg["s1"] + 12, s1.get("5", {}))
    s2 = result.get("section2", {}).get("lines", {}) if isinstance(result.get("section2"), dict) else {}
    for i, line in enumerate(_P9_SECTION2):
        _p9_row3(values1, p1, cfg["s2"] + 3 * (i + 1), s2.get(line, {}))
    desc = result.get("line16_description")
    _put(values1, p1, f"w{cfg['s2'] + 36}", _text(desc))
    _p9_row3(values1, p1, cfg["s2"] + 37, s2.get("16", {}))
    _p9_row3(values1, p1, cfg["s2"] + 40, s2.get("17", {}))
    values2 = _identity_values(form, p2, name, ein, partner_name, partner_tin)
    line19 = result.get("section2", {}).get("line19", {}) if isinstance(result.get("section2"), dict) else {}
    rows2 = ((cfg["next"], s2.get("18", {})), (cfg["next"] + 3, line19))
    for start, row in rows2:
        _p9_row3(values2, p2, start, row)
    return (_page(form, template_dir, p1, values1), _page(form, template_dir, p2, values2))


def k2_part9_pages(result, template_dir, *, name, ein):
    """Schedule K-2 Part IX pages 15-16."""
    return _part9_pages("1065sk2", result, template_dir, name=name, ein=ein)


def k3_part9_pages(result, template_dir, *, name, ein, partner_name, partner_tin):
    """Schedule K-3 Part IX pages 16-17 for one partner."""
    return _part9_pages("1065sk3", result, template_dir, name=name, ein=ein,
                        partner_name=partner_name, partner_tin=partner_tin)


# Part X: page 16/17/18 on K-2, page 17/18/19 on K-3.
_P10 = {
    "1065sk2": {"p1": 16, "p2": 17, "p3": 18, "s1": 18, "s2": 3,
                "s3": {"1a": "w3", "1b": "w4", "2a": "w11", "2b": "w12", "3a": "w17", "3b": "w18",
                        "4a": "w21", "4b": "w24", "5a": ("w25", "w26", "w27"),
                        "5b": ("w28", "w29", "w30"), "6a": ("w5", "w6", "w7"),
                        "6b": ("w8", "w9", "w10"), "7a": ("w13", "w14"), "7b": ("w15", "w16"),
                        "8a": ("w19", "w20"), "8b": ("w22", "w23")}},
    "1065sk3": {"p1": 17, "p2": 18, "p3": 19, "s1": 20, "s2": 5,
                "s3": {"1a": "w5", "1b": "w6", "2a": "w13", "2b": "w14", "3a": "w19", "3b": "w20",
                        "4a": "w23", "4b": "w26", "5a": ("w27", "w28", "w29"),
                        "5b": ("w30", "w31", "w32"), "6a": ("w7", "w8", "w9"),
                        "6b": ("w10", "w11", "w12"), "7a": ("w15", "w16"), "7b": ("w17", "w18"),
                        "8a": ("w21", "w22"), "8b": ("w24", "w25")}},
}
_P10_COLUMNS = ("a", "b", "c", "d", "e", "f", "g")
_P10_1_TO_14 = tuple(str(i) for i in range(1, 15))


def _p10_row(values, page, start, row):
    if not isinstance(row, dict):
        return
    for j, column in enumerate(_P10_COLUMNS):
        if row.get(column) is not None:
            _put(values, page, f"w{start + j}", _money(row[column], f"Part X column ({column})"))


def _part10_pages(form, result, template_dir, *, name, ein, partner_name=None, partner_tin=None,
                  section2_rows=None, section3=None):
    cfg = _P10[form]
    if type(result) is not dict:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part X print",
            "The Part X result must be a mapping.", "Run the reviewed Part X calculation first.")
    s1 = result.get("section1") if isinstance(result.get("section1"), dict) else {}
    s2 = result.get("section2") if isinstance(result.get("section2"), dict) else {}
    extra = section2_rows if isinstance(section2_rows, dict) else {}
    p1, p2, p3 = cfg["p1"], cfg["p2"], cfg["p3"]
    values1 = _identity_values(form, p1, name, ein, partner_name, partner_tin)
    for line in range(1, 21):
        _p10_row(values1, p1, cfg["s1"] + 7 * (line - 1), s1.get(str(line), {}))
    _p10_row(values1, p1, cfg["s1"] + 140, result.get("21", {}))
    values2 = _identity_values(form, p2, name, ein, partner_name, partner_tin)
    base = cfg["s2"]
    for i, line in enumerate(_P10_1_TO_14):
        _p10_row(values2, p2, base + 7 * i, s2.get(line, {}))
    for line, offset in (("15a", 98), ("15b", 106)):
        row = s2.get(line, {})
        _put(values2, p2, f"w{base + offset}", _text(extra.get(line, row.get("description"))))
        _p10_row(values2, p2, base + offset + 1, row)
    _p10_row(values2, p2, base + 114, s2.get("16", {}))
    for line, offset in (("17", 121), ("18", 129)):
        row = s2.get(line, {})
        _put(values2, p2, f"w{base + offset}", _text(extra.get(line, row.get("description"))))
        _p10_row(values2, p2, base + offset + 1, row)
    for i, line in enumerate(("19", "20", "21", "22", "23")):
        _p10_row(values2, p2, base + 137 + 7 * i, s2.get(line, {}))
    _p10_row(values2, p2, base + 172, result.get("24", {}))
    _p10_row(values2, p2, base + 179, result.get("25", {}))
    values3 = _identity_values(form, p3, name, ein, partner_name, partner_tin)
    start = result.get("section3_start", {})
    s3 = section3 if isinstance(section3, dict) else {}
    s3map = cfg["s3"]
    for key in ("1a", "1b"):
        if start.get(key) is not None:
            _put(values3, p3, s3map[key], _money(start[key], f"Part X Section 3 line {key}"))
    for key in ("2a", "2b", "3a", "3b", "4a", "4b"):
        if s3.get(key) is not None:
            _put(values3, p3, s3map[key], _money(s3[key], f"Part X Section 3 line {key}"))
    for key in ("5a", "5b"):
        row = s3.get(key)
        if isinstance(row, dict):
            for suffix, field in zip(s3map[key], ("sic", "eci", "worldwide")):
                if row.get(field) is not None:
                    _put(values3, p3, suffix, _text(row[field]) if field == "sic" else
                         _money(row[field], f"Part X Section 3 line {key} {field}"))
    for key in ("7a", "7b", "8a", "8b"):
        row = s3.get(key)
        if isinstance(row, dict):
            for suffix, field in zip(s3map[key], ("key_factor", "allocation")):
                if row.get(field) is not None:
                    _put(values3, p3, suffix, _text(row[field]))
    return (_page(form, template_dir, p1, values1), _page(form, template_dir, p2, values2),
            _page(form, template_dir, p3, values3))


def k2_part10_pages(result, template_dir, *, name, ein, section2_rows=None, section3=None):
    """Schedule K-2 Part X pages 16-18."""
    return _part10_pages("1065sk2", result, template_dir, name=name, ein=ein,
                         section2_rows=section2_rows, section3=section3)


def k3_part10_pages(result, template_dir, *, name, ein, partner_name, partner_tin,
                    section2_rows=None, section3=None):
    """Schedule K-3 Part X pages 17-19 for one partner."""
    return _part10_pages("1065sk3", result, template_dir, name=name, ein=ein,
                         partner_name=partner_name, partner_tin=partner_tin,
                         section2_rows=section2_rows, section3=section3)


# Parts XI and XII share one page: K-2 page 19, K-3 page 20.
_P11_12 = {
    "1065sk2": {"page": 19, "units": "w3", "periods": 4, "qdd": 36, "schedule": "w37",
                "of": "w38", "dates": ("w39", "w40", "w41", "w42"), "line1": 43, "line5": 55,
                "line6": ("w83", "w84", "w85")},
    "1065sk3": {"page": 20, "units": "w5", "periods": 6, "qdd": 38, "schedule": "w39",
                "of": "w40", "dates": ("w41", "w42", "w43", "w44"), "line1": 45, "line5": 57,
                "line6": ("w85", "w86", "w87")},
}


def _four_parts(value, label):
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Parts XI-XII print",
            f"{label} is not a four-decimal amount.", "Review the Part XI result.") from None
    if not amount.is_finite():
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Parts XI-XII print",
            f"{label} is not a four-decimal amount.", "Review the Part XI result.")
    text = f"{amount:.4f}"
    whole, frac = text.split(".")
    return whole, frac


def _year2(value):
    if value is None:
        return None
    text = str(value).replace("-", "").replace("/", "")
    return text[-2:] if len(text) >= 2 else text


def _parts11_12_page(form, part11, part12, template_dir, *, name, ein, partner_name=None,
                     partner_tin=None):
    cfg = _P11_12[form]
    page = cfg["page"]
    values = _identity_values(form, page, name, ein, partner_name, partner_tin)
    if type(part11) is not dict:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part XI print",
            "The Part XI result must be a mapping.", "Run the reviewed Part XI calculation first.")
    if part11.get("covered") is not None:
        values[(page, "cb1")] = _checkbox(part11["covered"], "Part XI line 1")
    _put(values, page, cfg["units"], _text(part11.get("units")))
    periods = part11.get("line3", [])
    if type(periods) not in (list, tuple) or len(periods) > cfg["periods"]:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part XI print",
            f"Part XI line 3 prints at most {cfg['periods']} allocation periods.",
            "Attach a statement for the extra periods.")
    for i, period in enumerate(periods):
        base = cfg["periods"] + 8 * i
        _put(values, page, f"w{base}", _text(period.get("begin")))
        _put(values, page, f"w{base + 1}", _text(period.get("end")))
        for j, field in enumerate(("dividends", "dividend_equivalents", "total")):
            if period.get(field) is not None:
                whole, frac = _four_parts(period[field], f"Part XI line 3 {field}")
                _put(values, page, f"w{base + 2 + 2 * j}", whole)
                _put(values, page, f"w{base + 3 + 2 * j}", frac)
    if type(part12) is not dict:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part XII print",
            "The Part XII result must be a mapping.", "Run the reviewed Part XII calculation first.")
    qdd = part12.get("qdd")
    if type(qdd) is not dict:
        raise guided("Schedules K-2 and K-3 (Form 1065)", "Part XII print",
            "Part XII needs the reviewed QDD name, schedule, year and period.",
            "Pass qdd metadata to part12_qdd.")
    _put(values, page, f"w{cfg['qdd']}", _text(qdd.get("name")))
    _put(values, page, cfg["schedule"], _text(qdd.get("schedule")))
    _put(values, page, cfg["of"], _text(qdd.get("of")))
    d0, d1, d2, d3 = cfg["dates"]
    _put(values, page, d0, _text(qdd.get("begin")))
    _put(values, page, d1, _year2(qdd.get("begin_year")))
    _put(values, page, d2, _text(qdd.get("end")))
    _put(values, page, d3, _year2(qdd.get("end_year")))
    lines = part12.get("lines", {})
    for i, key in enumerate(("1", "2", "3", "4")):
        row = lines.get(key)
        if not isinstance(row, dict):
            continue
        base = cfg["line1"] + 3 * i
        if row.get("gross") is not None:
            _put(values, page, f"w{base}", _money(row["gross"], f"Part XII line {key} gross"))
        if row.get("rate") is not None:
            _put(values, page, f"w{base + 1}", _rate(row["rate"], f"Part XII line {key} rate"))
        if row.get("tax") is not None:
            _put(values, page, f"w{base + 2}", _money(row["tax"], f"Part XII line {key} tax"))
    for i, key in enumerate(("5a", "5b", "5c", "5d", "5e", "5f", "5g")):
        row = lines.get(key)
        if not isinstance(row, dict):
            continue
        base = cfg["line5"] + 4 * i
        _put(values, page, f"w{base + 1}", _money(row.get("gross"), f"Part XII line {key} gross"))
        _put(values, page, f"w{base + 2}", _rate(row.get("rate"), f"Part XII line {key} rate"))
        _put(values, page, f"w{base + 3}", _money(row.get("tax"), f"Part XII line {key} tax"))
    if part12.get("6") is not None:
        _put(values, page, cfg["line6"][2], _money(part12["6"], "Part XII line 6 total"))
    return _page(form, template_dir, page, values)


def k2_part11_12_page(part11, part12, template_dir, *, name, ein):
    """Schedule K-2 Parts XI and XII on page 19."""
    return _parts11_12_page("1065sk2", part11, part12, template_dir, name=name, ein=ein)


def k3_part11_12_page(part11, part12, template_dir, *, name, ein, partner_name, partner_tin):
    """Schedule K-3 Parts XI and XII on page 20 for one partner."""
    return _parts11_12_page("1065sk3", part11, part12, template_dir, name=name, ein=ein,
                            partner_name=partner_name, partner_tin=partner_tin)


def k3_part13_page(result, template_dir, *, name, ein, partner_name, partner_tin,
                   lines=None, transfer=None):
    """Schedule K-3 Part XIII page 21 for one partner.

    ``lines`` maps printed line numbers to amounts; otherwise the printed lines the engine
    returned in ``result['printed_lines']`` are used.  ``transfer`` holds the reviewed A/B/C
    entries: date, percentage, units and the capital, preferred, profits, other and
    material_change check boxes.
    """
    page = 21
    if type(result) is not dict:
        raise guided("Schedule K-3 (Form 1065)", "Part XIII print",
            "The Part XIII result must be a mapping.", "Run the reviewed Part XIII calculation first.")
    values = _identity_values("1065sk3", page, name, ein, partner_name, partner_tin)
    line_values = lines if isinstance(lines, dict) else result.get("printed_lines", {})
    if not isinstance(line_values, dict):
        line_values = {}
    for key in ("1", "2", "3", "4", "5", "7", "8"):
        value = line_values.get(key)
        if value is not None:
            _put(values, page, key, _money(value, f"Part XIII line {key}"))
    transfer = transfer if isinstance(transfer, dict) else {}
    _put(values, page, "w5", _text(transfer.get("date")))
    _put(values, page, "w6", _text(transfer.get("percentage")))
    _put(values, page, "w7", _text(transfer.get("units")))
    for j, key in enumerate(("capital", "preferred", "profits", "other")):
        if transfer.get(key) is not None:
            _put(values, page, f"cb{j + 1}", _checkbox(transfer[key], f"Part XIII box {key}"))
    if transfer.get("material_change") is not None:
        _put(values, page, "cb5", _checkbox(transfer["material_change"], "Part XIII line 6"))
    return _page("1065sk3", template_dir, page, values)
