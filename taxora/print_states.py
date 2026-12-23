"""Print a state workpaper result onto the state's pinned official 2025 PDF.

data/state_print_maps/<code>-2025.json maps result line numbers to fillable fields of one PDF (built by
scripts/build_state_print_maps.py and checked on a rendered page). Only mapped amount lines are written: names, numbers
that identify the filer, check boxes and schedules are left blank. Every page carries a review-copy stamp.
Refused (ValueError): states switched off; a form with no map; a PDF whose SHA-256 is not the pin; no mapped amount.
"""
import json
from decimal import Decimal
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject

from taxora import entry_states
from taxora.release_scope import require_state_package

_MAPS = Path(__file__).resolve().parent.parent / "data" / "state_print_maps"
STAMP = "TAXORA REVIEW COPY - partial workpaper, not reviewed, not for filing"


@lru_cache(maxsize=None)
def _maps():
    out = {}
    for path in sorted(_MAPS.glob("*-2025.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        out[data["form"]] = data
    return out


def printable(key):
    """The map for a state form, or None when that form has no checked print map."""
    return _maps().get(key)


def line_values(result):
    """{line number: amount text} from a state result; text results, flags and nested schedules are skipped."""
    out = {}
    if isinstance(result, dict) and isinstance(result.get("lines"), dict):
        result = result["lines"]                          # the Mississippi modules keep their lines one level down
    for name, value in result.items() if isinstance(result, dict) else ():
        line = str(name).lower().removeprefix("line").lstrip("_")
        if isinstance(value, bool) or not isinstance(value, (int, Decimal, str)):
            continue
        try:
            amount = Decimal(value)
        except ArithmeticError:
            continue
        if amount.is_finite():
            # Whole dollars print without a decimal point: most of these forms preprint the cents.
            out[line] = str(int(amount)) if amount == amount.to_integral_value() else str(amount)
    return out


def fill(key, template, result):
    """Return (pdf bytes, list of printed line numbers)."""
    require_state_package(entry_states.FORMS[key].code)
    data = printable(key)
    if data is None:
        raise ValueError(f"{key} has no checked print map; copy the amounts onto the official form by hand.")
    blank = Path(template).read_bytes()
    if sha256(blank).hexdigest() != data["sha256"]:
        raise ValueError(f"That file is not the pinned official PDF ({data['file']}, {data['url']}).")
    amounts = line_values(result)
    for line, source in data.get("repeat", {}).items():   # an amount the form asks for again on another page
        if source in amounts:
            amounts.setdefault(line, amounts[source])
    values = {line: text for line, text in amounts.items() if line in data["lines"]}
    if not values:
        raise ValueError(f"{key}: the result has no amount for any mapped line.")
    return render(blank, data["lines"], values, data.get("grouped", False), data.get("keep")), sorted(values)


def render(blank, lines, values, grouped=False, keep=None):
    """Stamp `values` into the mapped boxes of a static copy of the PDF. A box is [page, x0, y0, x1, y1, cells]: cells is
    0 for plain right-aligned text, a comb cell count, or the list of digit centers. `keep` lists the pages to output (a
    form printed inside a booklet)."""
    reader = PdfReader(BytesIO(blank))
    if reader.is_encrypted:
        reader.decrypt("")
    writer = PdfWriter()
    pages = keep or range(1, len(reader.pages) + 1)
    writer.append(reader, pages=[number - 1 for number in pages])
    font = writer._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica")}))
    for number, page in zip(pages, writer.pages):
        texts = [_draw(text, lines[line][1:5], lines[line][5], grouped)
                 for line, text in values.items() if lines[line][0] == number]
        # The copy is static: fillable boxes are removed so nothing stale shows over the stamped text.
        page[NameObject("/Annots")] = ArrayObject(
            a for a in page.get("/Annots", []) or [] if a.get_object().get("/Subtype") != "/Widget")
        box = page.mediabox
        texts.append(f"BT /TxS 8 Tf {float(box.left) + 18:.2f} {float(box.bottom) + 6:.2f} Td ({STAMP}) Tj ET")
        _overlay(writer, page, font, "q 0 g " + " ".join(texts) + " Q")
    writer._root_object.pop("/AcroForm", None)
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def _text(x, y, size, text):
    return f"BT /TxS {size:.1f} Tf {x:.2f} {y:.2f} Td ({text}) Tj ET"


def _draw(text, rect, cells=0, grouped=False):
    """Right-aligned Helvetica inside the box. A comb box gets one character per cell; `grouped` leaves the cells
    where the form preprints thousands separators empty."""
    x0, y0, x1, y1 = rect
    size = max(6.0, min(10.0, (y1 - y0) * 0.75))
    y = y0 + max(1.0, (y1 - y0 - size * 0.7) / 2)
    if isinstance(cells, list):
        if len(text) > len(cells):
            raise ValueError(f"The amount {text} does not fit its boxes on the form.")
        return " ".join(_text(x - 0.278 * size, y, size, c) for x, c in zip(cells[len(cells) - len(text):], text))
    if cells:
        if grouped and text.lstrip("-").isdigit():
            text = f"{int(text):,}".replace(",", " ")
        if len(text) > cells:
            raise ValueError(f"The amount {text.replace(' ', '')} does not fit its boxes on the form.")
        step = (x1 - x0) / cells
        return " ".join(_text(x0 + step * i + (step - 0.556 * size) / 2, y, size, c)
                        for i, c in enumerate(text.rjust(cells)) if c != " ")
    width = sum(0.278 if c in ".," else 0.333 if c == "-" else 0.556 for c in text) * size
    return _text(max(x0 + 1, x1 - 2 - width), y, size, text)


def _overlay(writer, page, font, commands):
    resources = DictionaryObject(page.get("/Resources", DictionaryObject()).get_object())
    fonts = DictionaryObject(resources.get("/Font", DictionaryObject()).get_object())
    fonts[NameObject("/TxS")] = font
    resources[NameObject("/Font")] = fonts
    page[NameObject("/Resources")] = resources
    # Save and restore around the original content so its transforms cannot move the added text.
    kids = ArrayObject()
    contents = page.get("/Contents")
    for data, ref in (("q", None), (None, contents), ("Q " + commands, None)):
        if data is not None:
            stream = DecodedStreamObject()
            stream.set_data(data.encode("ascii"))
            kids.append(writer._add_object(stream))
        elif ref is not None:
            resolved = ref.get_object()
            kids.extend(resolved if isinstance(resolved, ArrayObject) else [ref])
    page[NameObject("/Contents")] = kids
