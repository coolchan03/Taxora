"""Official 2025 supporting forms (4562, 4797, 8825 and Schedule D) filled from the reviewed entries a business return already holds.

`corporate_4562` and `corporate_4797` figure each box by its number on the official form (f1_20 is
`{20: ...}`). The print set names boxes by the field map's keys, so this module only translates.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

from . import business_8949, corporate_4562, corporate_4797, corporate_schedule_d, form4562_pdf, form8949_print
from .diagnostics import refuse

MAPS = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps"


@lru_cache(maxsize=None)
def _keys(form):
    """{(page, box number): map key} for a 2025 form's text boxes."""
    out = {}
    mapped = json.loads((MAPS / f"{form}-2025.json").read_text(encoding="utf-8"))["mapped"]
    for name, field in mapped.items():
        found = re.search(r"\.f(\d)_(\d+)\[0\]$", field)
        if found:
            out[int(found[1]), int(found[2])] = name.split(":", 1)[1]
    return out


def _translate(form, pages):
    keys, out = _keys(form), {}
    for page, values in pages.items():
        for number, value in values.items():
            if (page, number) not in keys:
                raise refuse(f"Form {form}", f"page {page}", f"Box {number} on page {page} has no checked position.",
                             f"Prepare Form {form} by hand.")
            out[page, keys[page, number]] = str(value)
    return out


def form4562(source, extras, header, activity, *, pass_through=False):
    """Form 4562 values from the equipment list and the Part VI or Section C entries; {} without either.

    pass_through is the partnership or S corporation return: i4562 (2025) line 22 leaves the section 179
    deduction on line 12 out of the total, because it goes to the owners on Schedule K-1.
    """
    out = {}
    if extras:
        out.update(form4562_pdf.form_values(part_vi=extras.get("part_vi"), section_c=extras.get("section_c")))
    if source is not None:
        fields, total, _ = corporate_4562.prepare(source)
        if pass_through:
            total -= fields.get(20, 0)
        out.update(_translate("4562", {1: fields, 2: {2: total}}))
    if out and header:
        out.update(_translate("4562", {1: {1: header["name"], 2: activity, 3: header["ein"]}}))
    return out


def form4797(source, header, *, pass_through=False):
    """Form 4797 values from the reviewed equipment sales; {} without any."""
    if source is None:
        return {}
    sales = corporate_4797.compute(source, pass_through=pass_through)
    first = {1: header["name"], 2: header["ein"]} if header else {}
    return _translate("4797", {1: {**first, **sales.first}, 2: sales.second})


# Schedule D (Form 1120): the box for column (d) of each Form 8949 line; (e), (g) and (h) follow it.
_FIRST_BOX_1120 = {"1b": 7, "2": 11, "3": 15, "8b": 24, "9": 28, "10": 32}


def schedule_d_1120(source, sales, header):
    """Schedule D (Form 1120) values from the direct sales and the Form 4797 gain; {} without either."""
    gain = corporate_4797.compute(sales).capital if sales is not None else 0
    if source is None and not gain:
        return {}
    lines = corporate_schedule_d.figure(source, equipment_gain=gain)
    out = {(1, "w1"): header["name"], (1, "w2"): header["ein"]} if header else {}
    out[1, "cb2"] = "X"  # direct_only confirms that no qualified opportunity fund was disposed of
    for box, key in (("w4", "1ad"), ("w5", "1ae"), ("w6", "1ah"), ("7", "7"), ("w21", "8ad"), ("w22", "8ae"),
                     ("w23", "8ah"), ("11", "11"), ("14", "14"), ("15", "15"), ("16", "16"), ("17", "17"),
                     ("18", "18")):
        out[1, box] = f"{lines[key]:.2f}"
    for line, columns in lines.get("form_8949", {}).items():
        for column, key in enumerate("degh"):
            out[1, f"w{_FIRST_BOX_1120[line] + column}"] = f"{columns[key]:.2f}"
    return out


def form8949(rows, header):
    """Form 8949 pages for the reviewed sales, one dictionary for each printed form; [] without any."""
    if not rows:
        return []
    business_8949.totals(rows)
    header = header or {"name": "", "ein": ""}
    return form8949_print.sheets(rows, header["name"], header["ein"])


_GAIN_ROWS = ("1a", "1b", "2", "3", "8a", "8b", "9", "10")


def schedule_d_1065(model, header):
    """Schedule D (Form 1065) values from a `form1065_schedule_d.calculate` result."""
    out = {(1, "w1"): header["name"], (1, "w2"): header["ein"]} if header else {}
    out[1, "cb1" if model["qof_disposed"] else "cb2"] = "X"
    lines = model["lines"]
    for row, line in enumerate(_GAIN_ROWS):
        if not any(float(value) for value in lines[line].values()):
            continue
        for column, key in enumerate("degh"):
            if key == "g" and line in ("1a", "8a"):
                continue  # shaded: these lines take no adjustments
            out[1, f"w{3 + 4 * row + column}"] = lines[line][key]
    for line in ("4", "5", "6", "7", "11", "12", "13", "14", "15"):
        if line in ("7", "15") or float(lines[line]):
            out[1, line] = lines[line]
    return out


def schedule_d_1120s(source, header):
    """Schedule D (Form 1120-S) values from the reviewed direct sales; {} without any."""
    if source is None:
        return {}
    gains = corporate_schedule_d.figure(source)
    out = {(1, "w1"): header["name"], (1, "w2"): header["ein"]} if header else {}
    out[1, "cb2"] = "X"  # direct_only confirms that no qualified opportunity fund was disposed of
    for line, key in (("1a.d", "1ad"), ("1a.e", "1ae"), ("1a.h", "1ah"), ("7", "7"), ("8a.d", "8ad"),
                      ("8a.e", "8ae"), ("8a.h", "8ah"), ("13", "14"), ("15", "15")):
        out[1, line] = f"{gains[key]:.2f}"
    for line, columns in gains.get("form_8949", {}).items():
        out.update({(1, f"{line}.{key}"): f"{columns[key]:.2f}" for key in "degh"})
    return out


def statement_rows(sources):
    """[(title, [(text, amount)])]: section 179 property that doesn't fit Form 4562 line 6."""
    source = (sources or {}).get("form_4562")
    rows = corporate_4562.prepare(source)[2] if source is not None else []
    if len(rows) <= 2:
        return []
    return [("Form 4562, line 6 - property, cost, elected cost",
             [(f"{name}, cost {cost:,.2f}", f"{elected:,.2f}") for name, cost, elected in rows])]


_RENTAL_LINES = ("2a", "2b", "2c", *(str(n) for n in range(3, 20)))


def form8825(model, header):
    """Form 8825 values from a `form8825.calculate` result: properties A to D on page 1, E to H on page 2."""
    props = model["properties"]
    if len(props) > 8:
        raise refuse("Form 8825", "line 1", "This set prints one Form 8825, which holds eight properties.",
                     "Prepare the additional Forms 8825 by hand.")
    if len(model["line_22b"]) > 3:
        raise refuse("Form 8825", "line 22b", "Form 8825 line 22b holds three entities.",
                     "Prepare the rest of line 22b on a statement by hand.")
    out = {(1, "w1"): header["name"], (1, "w2"): header["ein"]} if header else {}
    for index, prop in enumerate(props):
        page, column = divmod(index, 4)
        page += 1
        start = 3 + 5 * column if page == 1 else 1 + 6 * column
        kind = prop["type_description"]
        row = (prop["address"] + (f" ({kind})" if kind else ""), prop["type_code"], prop["other_information_code"],
               prop["fair_rental_days"], prop["personal_use_days"])
        out.update({(page, f"w{start + n}"): str(value) for n, value in enumerate(row) if value is not None})
        if page == 2:
            letter = "EFGH"[column]
            out[2, f"w{start + 5}"] = out[2, f"w{25 + column}"] = letter
        for n, line in enumerate(_RENTAL_LINES):
            if line in ("15", "16"):
                continue  # reserved for future use
            key = line if column == 0 else f"w{(23 if page == 1 else 29) + 3 * n + column - 1}"
            out[page, key] = prop["lines"][line]
    out.update({(1, line): value for line, value in model["summary"].items()})
    for n, row in enumerate(model["line_22b"]):
        out[1, f"w{83 + 2 * n}"], out[1, f"w{84 + 2 * n}"] = row["name"], row["ein"]
    return out
