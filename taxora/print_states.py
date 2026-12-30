"""Print a state workpaper result onto the state's pinned official 2025 PDF.

data/state_print_maps/<code>-2025.json maps result line numbers to fillable fields of one PDF (built by
scripts/build_state_print_maps.py and checked on a rendered page). Only mapped amount lines are written: names, numbers
that identify the filer and check boxes are left blank. Every page carries a review-copy stamp.
A return can have several maps with the same "form": the main one, and one per schedule with "section", the name of the
nested result that holds the schedule's lines. fill_set prints the main form and every schedule that has amounts.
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
from taxora.diagnostics import refuse
from taxora.release_scope import require_state_package

_MAPS = Path(__file__).resolve().parent.parent / "data" / "state_print_maps"
STAMP = "TAXORA REVIEW COPY - partial workpaper, not reviewed, not for filing"


@lru_cache(maxsize=None)
def _maps():
    out = {}
    for path in sorted(_MAPS.glob("*-2025.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for form in (data["form"], *data.get("also", ())):
            out.setdefault(form, []).append(data)
    return {form: sorted(found, key=lambda d: (d.get("order", 0), d.get("section") or "")) for form, found in out.items()}


def parts(key):
    """Every map of a state form: the main form first, then its schedules."""
    return tuple(_maps().get(key, ()))


def printable(key):
    """The first map for a state form, or None when that form has no checked print map."""
    return next(iter(parts(key)), None)


def _amounts(part, result):
    """{map line: text} of the amounts one map can print."""
    section = part.get("section")
    if section:
        result = result.get(section) if isinstance(result, dict) else None
    amounts = line_values(result)
    for line, source in part.get("repeat", {}).items():   # an amount the form asks for again on another page
        if source in amounts:
            amounts.setdefault(line, amounts[source])
    for line in part.get("parens", ()):                    # the form prints the parentheses around this amount
        if line in amounts:
            amounts[line] = amounts[line].lstrip("-")
    return {line: text for line, text in amounts.items() if line in part["lines"]}


def needed(key, result):
    """The maps that have at least one amount in this result; a schedule of zeros only is left out."""
    out = []
    for part in parts(key):
        values = _amounts(part, result)
        if values and (not part.get("section") or any(v.strip("-0.") for v in values.values())):
            out.append(part)
    return out


def fill_set(key, files, result, *, stamp=STAMP, keep_fields=False):
    """Print the form and its schedules from the blank PDFs in `files` (matched by SHA-256).

    Returns (pdf bytes, {official file name: printed lines}, [official file names not found among `files`]).
    """
    require_state_package(entry_states.FORMS[key].code)
    wanted = needed(key, result)
    if not wanted:
        raise refuse(str(key), "Amounts", f"{key}: the result has no amount for any mapped line.",
                     "Enter the amounts on the state form before printing.")
    pins, blanks = {part["sha256"] for part in wanted}, {}
    for path in files:
        blank = Path(path).read_bytes()
        digest = sha256(blank).hexdigest()
        if digest in pins:
            blanks[digest] = blank
    writer, printed, missing = PdfWriter(), {}, []
    for part in wanted:
        if part["sha256"] not in blanks:
            missing.append(part["file"])
            continue
        values = _amounts(part, result)
        copy = render(blanks[part["sha256"]], part["lines"], values, part.get("grouped", False), part.get("keep"),
                      key=str(key), stamp=stamp, keep_fields=keep_fields)
        reader = PdfReader(BytesIO(copy))
        if keep_fields and reader.get_fields():   # two forms must not share a box just because it has the same name
            reader.add_form_topname(f"form{len(printed) + 1}")
        writer.append(reader)
        printed[part.get("title") or part["file"]] = sorted(values)
    if not printed:
        raise refuse(str(key), "Form library",
                     "None of the pinned official PDFs is in that folder. Needed: "
                     + "; ".join(f"{part['file']} ({part['url']})" for part in wanted),
                     "Put the pinned official PDFs in the form library folder, then print again.")
    out = BytesIO()
    writer.write(out)
    return out.getvalue(), printed, missing


def line_values(result):
    """{line number: amount text} from a state result; text results, flags and nested schedules are skipped."""
    out = {}
    if isinstance(result, dict) and isinstance(result.get("lines"), dict):
        result = result["lines"]                          # the Mississippi modules keep their lines one level down
    for name, value in result.items() if isinstance(result, dict) else ():
        line = str(name).lower().removeprefix("line").lstrip("_")
        if isinstance(value, bool) or not isinstance(value, (int, Decimal, str)):
            continue
        if isinstance(value, str) and value.startswith("code:") and value.isascii() and value[5:].isalnum():
            out[line] = value[5:]                         # a printed code (digits or letters) keeps its leading zeros
            continue
        try:
            amount = Decimal(value)
        except ArithmeticError:
            continue
        if amount.is_finite():
            # Whole dollars print without a decimal point: most of these forms preprint the cents.
            # A ratio or percentage keeps its decimals, so exactly 1.000 fills the boxes to the right of the point.
            out[line] = str(int(amount)) if amount == amount.to_integral_value() and amount.as_tuple().exponent > -3 else f"{amount:f}"
    return out


def fill(key, template, result):
    """Return (pdf bytes, list of printed line numbers)."""
    require_state_package(entry_states.FORMS[key].code)
    data = printable(key)
    if data is None:
        raise refuse(str(key), "Print map",
                     f"{key} has no checked print map; copy the amounts onto the official form by hand.",
                     "Copy the amounts onto the official form by hand.")
    blank = Path(template).read_bytes()
    if sha256(blank).hexdigest() != data["sha256"]:
        raise refuse(str(key), "Form library",
                     f"That file is not the pinned official PDF ({data['file']}, {data['url']}).",
                     f"Use the pinned official PDF {data['file']}.")
    values = _amounts(data, result)
    if not values:
        raise refuse(str(key), "Amounts", f"{key}: the result has no amount for any mapped line.",
                     "Enter the mapped amounts before printing.")
    return render(blank, data["lines"], values, data.get("grouped", False), data.get("keep"),
                  key=str(key)), sorted(values)


def render(blank, lines, values, grouped=False, keep=None, key="", stamp=STAMP, keep_fields=False):
    """Stamp `values` into the mapped boxes of a static copy of the PDF. A box is [page, x0, y0, x1, y1, cells]: cells is
    0 for plain right-aligned text, a comb cell count, the list of digit centers, or {"digits": n, "whole": [x0, x1]} for a
    decimal whose point is preprinted, {"cents": [centers]} for dollars and cents over digit boxes ("centers" when its digits have their own boxes). `keep` lists the pages to output (a form printed inside a booklet)."""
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
        here = [line for line in values if lines[line][0] == number]
        texts = [_draw(values[line], lines[line][1:5], lines[line][5], grouped, form=key, line=str(line))
                 for line in here]
        # Fillable boxes under the stamped amounts are removed so nothing stale shows over them. A draft
        # loses all of them; a copy that keeps fields lets names, SSNs and check boxes be typed in.
        taken = [lines[line][1:5] for line in here]
        page[NameObject("/Annots")] = ArrayObject(
            a for a in page.get("/Annots", []) or [] if a.get_object().get("/Subtype") != "/Widget"
            or (keep_fields and not _covers(a.get_object()["/Rect"], taken)))
        box = page.mediabox
        if stamp:   # only an approved filing copy passes stamp=None
            texts.append(f"BT /TxS 8 Tf {float(box.left) + 18:.2f} {float(box.bottom) + 6:.2f} Td ({stamp}) Tj ET")
        _overlay(writer, page, font, "q 0 g " + " ".join(texts) + " Q")
    if not keep_fields:
        writer._root_object.pop("/AcroForm", None)
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def _covers(widget, boxes):
    """True when a fillable box overlaps any stamped box."""
    ax0, ay0, ax1, ay1 = (float(v) for v in widget)
    ax0, ax1, ay0, ay1 = min(ax0, ax1), max(ax0, ax1), min(ay0, ay1), max(ay0, ay1)
    return any(ax0 < x1 and x0 < ax1 and ay0 < y1 and y0 < ay1 for x0, y0, x1, y1 in boxes)


def _text(x, y, size, text):
    return f"BT /TxS {size:.1f} Tf {x:.2f} {y:.2f} Td ({text}) Tj ET"


def _draw(text, rect, cells=0, grouped=False, form="", line=""):
    """Right-aligned Helvetica inside the box. A comb box gets one character per cell; `grouped` leaves the cells
    where the form preprints thousands separators empty."""
    x0, y0, x1, y1 = rect
    size = max(6.0, min(10.0, (y1 - y0) * 0.75))
    y = y0 + max(1.0, (y1 - y0 - size * 0.7) / 2)
    if isinstance(cells, dict) and "cents" in cells:       # digit boxes whose last two are the cents
        text, cells = f"{Decimal(text):.2f}".replace(".", ""), cells["cents"]
    if isinstance(cells, dict):                            # a decimal whose point is printed on the form
        head, _dot, tail = text.partition(".")
        if len(tail.rstrip("0")) > cells["digits"] or (int(head or 0) and "whole" not in cells):
            raise refuse(form or "State form", line or "Print",
                         f"The decimal {text} does not fit its boxes on the form.",
                         "Check the amount; it has too many digits for the printed boxes.")
        tail = tail.ljust(cells["digits"], "0")[:cells["digits"]]
        out = [_text(x - 0.278 * size, y, size, c) for x, c in zip(cells["centers"], tail)] if "centers" in cells else [
            _text(x0 + 2, y, size, tail)]
        if "whole" in cells:
            left, right = cells["whole"]
            out.append(_text(max(left + 1, right - 2 - 0.556 * size * len(head)), y, size, head or "0"))
        return " ".join(out)
    if isinstance(cells, list):
        if len(text) > len(cells):
            raise refuse(form or "State form", line or "Print",
                         f"The amount {text} does not fit its boxes on the form.",
                         "Check the amount; it has too many digits for the printed boxes.")
        return " ".join(_text(x - 0.278 * size, y, size, c) for x, c in zip(cells[len(cells) - len(text):], text))
    if cells:
        if grouped and text.lstrip("-").isdigit():
            text = f"{int(text):,}".replace(",", " ")
        if len(text) > cells:
            raise refuse(form or "State form", line or "Print",
                         f"The amount {text.replace(' ', '')} does not fit its boxes on the form.",
                         "Check the amount; it has too many digits for the printed boxes.")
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
