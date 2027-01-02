"""Tax year 2026 printing gate and read-only status rows.

A 2026 official PDF may be printed only when all three hold:
  1. the PDF is in the reference folder (references/federal/irs/2026/) and its SHA-256 matches the pin in
     data/irs-2026-pdf-sha256.json (a pinned 2026 revision, never a 2025 file);
  2. the field map data/pdf_field_maps/<form>-2026.json has the same SHA-256 pin;
  3. the map's review status is "visually_checked" (a geometry_only map is not printable).
Anything else is refused with a message that names the failed check and the blocker. Nothing is filled from a
2025 map, and nothing here guesses a 2026 field name.

The read-only rows describe what the 2026 individual UI may show: the computed Form 1040 results are read-only and
the print action shows the refusal message.
"""
import json
import re
from hashlib import sha256
from pathlib import Path

from taxora.print_set import PrintSetError

from .reference_files import reference_path

ROOT = Path(__file__).resolve().parent.parent
PINS_2026 = ROOT / "data" / "irs-2026-pdf-sha256.json"
MAPS_DIR = ROOT / "data" / "pdf_field_maps"
REFERENCE_DIR = reference_path("federal", "irs", "2026")

# Forms whose 2026 print is considered: those with a visually checked 2026 field map.
PRINT_FORMS_2026 = {form: f"f{form}--2026.pdf" for form in ("1040", "1040s1", "1040s2", "1040s3", "1040s8", "1040sd", "1040sse",
                                                      "6251", "8863", "8889", "4137", "4684", "4952",
                                                      "5695", "6252", "8606", "8824", "8880", "8919",
                                                      "8959", "1065", "1120s", "1120h",
                                                      "2441", "461", "4835", "4970", "5329", "8582", "8829",
                                                      "8839", "1040sb", "1040sc", "1040se", "1040sf", "1040sei",
                                                      "8801", "8941", "1040s1a", "8995", "7203")}


def _pins():
    data = json.loads(PINS_2026.read_text(encoding="utf-8"))
    # Forms that aren't revised each year are listed apart, with the evidence that an older revision is still current.
    return {f["file"]: f for f in [*data["files"], *data.get("current_revisions", ())]}


def pdf_state(form, folder=REFERENCE_DIR):
    """'not_pinned', 'missing', 'hash_mismatch' or 'verified' for the official 2026 PDF of a form."""
    file = PRINT_FORMS_2026[form]
    pin = _pins().get(file)
    if pin is None:
        return "not_pinned"
    path = Path(folder) / file
    if not path.is_file():
        return "missing"
    if sha256(path.read_bytes()).hexdigest() != pin["sha256"]:
        return "hash_mismatch"
    return "verified"


def map_state(form):
    """'no_map', 'hash_mismatch', 'geometry_only' or 'visually_checked' for the 2026 field map of a form."""
    path = MAPS_DIR / f"{form}-2026.json"
    if not path.is_file():
        return "no_map"
    data = json.loads(path.read_text(encoding="utf-8"))
    pin = _pins().get(PRINT_FORMS_2026[form])
    if pin is None or data.get("sha256") != pin["sha256"]:
        return "hash_mismatch"
    return (data.get("review") or {}).get("status", "no_review")


def refusal(form, folder=REFERENCE_DIR):
    """The refusal message for a 2026 print, or None when the form may be printed."""
    if form not in PRINT_FORMS_2026:
        return (f"2026 print for form {form} is not built: no 2026 field map exists. "
                "Do not use a 2025 map for 2026. See YEAR_2026_STATUS.md.")
    pdf = pdf_state(form, folder)
    mapping = map_state(form)
    problems = []
    if pdf == "not_pinned":
        problems.append(f"{PRINT_FORMS_2026[form]} is not pinned in data/irs-2026-pdf-sha256.json")
    elif pdf == "missing":
        problems.append(f"{PRINT_FORMS_2026[form]} is not in the reference folder (references/federal/irs/2026/)")
    elif pdf == "hash_mismatch":
        problems.append(f"{PRINT_FORMS_2026[form]} does not match its pinned SHA-256")
    if mapping == "no_map":
        problems.append(f"no 2026 field map for form {form}")
    elif mapping == "hash_mismatch":
        problems.append(f"the 2026 field map for form {form} does not match the pinned SHA-256")
    elif mapping != "visually_checked":
        problems.append(f"the 2026 field map for form {form} is {mapping}, not visually checked")
    if not problems:
        return None
    return (f"2026 Form {form} print is refused: " + "; ".join(problems) + ". "
            "The computed 2026 results stay read-only. See YEAR_2026_STATUS.md.")


def printable(form, folder=REFERENCE_DIR):
    return refusal(form, folder) is None


def require_printable(form, folder=REFERENCE_DIR):
    message = refusal(form, folder)
    if message is not None:
        raise PrintSetError(message)


def status_rows(folder=REFERENCE_DIR):
    """Read-only rows for the individual UI: one per 2026 print form, with its state and refusal (or None)."""
    rows = []
    for form in PRINT_FORMS_2026:
        message = refusal(form, folder)
        rows.append({
            "form": form,
            "pdf": PRINT_FORMS_2026[form],
            "pdf_state": pdf_state(form, folder),
            "map_state": map_state(form),
            "printable": message is None,
            "refusal": message,
            "results": "read-only",
        })
    return rows


def too_wide(form, template, values):
    """[(key, text)] for entries that would run out of their box, by the widget widths of the official page."""
    from pypdf import PdfReader

    from taxora.text_fit import width

    data, out = json.loads((MAPS_DIR / f"{form}-2026.json").read_text(encoding="utf-8")), []
    wanted = {data["mapped"][f"p{page}:{key}"]: (key, text) for (page, key), text in values.items() if text != "X"}
    for page in PdfReader(str(template)).pages:
        for item in page.get("/Annots") or ():
            widget = item.get_object()
            names, node = [], widget
            while node is not None:
                if node.get("/T") is not None:
                    names.append(str(node["/T"]))
                node = node["/Parent"].get_object() if "/Parent" in node else None
            key, text = wanted.get(".".join(reversed(names)), (None, ""))
            left, _, right, _ = (float(v) for v in widget["/Rect"])
            size = re.search(r"([\d.]+) Tf", str(widget.get("/DA", "")))
            if key and width(text, float(size[1]) if size and float(size[1]) else 9) > right - left - 1.5:
                out.append((key, text))
    return out


# Calculator results that can be printed on their own review copy (taxora.print_2026.calculation_review).
CALCULATOR_FORMS = ("4137", "4684", "4952", "5695", "6252", "8606", "8824", "8880", "8919", "8959",
                    "1065", "1120s", "1120h", "2441", "461", "4835", "4970", "5329", "8582", "8829",
                    "8839", "8889", "1040sb", "1040sc", "1040se", "1040sf", "8801", "8941")


def calculation_lines(result):
    """{printed line: text} from a calculator result: its "lines" mapping, or its "lineNN" keys."""
    source = result.get("lines") if isinstance(result.get("lines"), dict) else {
        k[4:]: v for k, v in result.items() if k.startswith("line")}
    out = {}
    for key, value in source.items():
        if isinstance(value, (bool, dict, list, tuple)) or value is None:
            continue
        out[str(key)] = f"{value:.2f}" if hasattr(value, "quantize") and value.as_tuple().exponent >= -2 else str(value)
    return out


def calculation_review(form, result, folder=REFERENCE_DIR):
    """(pdf_bytes, manifest): one calculator result filled on the official 2026 form, behind a review cover.

    Only the amounts the result carries are filled; names, numbers, descriptions and check boxes stay blank.
    Lines with no box are listed on the cover and in the manifest, never dropped silently.
    """
    from io import BytesIO

    from pypdf import PdfReader, PdfWriter

    from taxora import field_map_generated as maps
    from taxora.pdf_fill import fill_form
    from taxora.print_set import text_page

    if form not in CALCULATOR_FORMS:
        raise PrintSetError(f"2026 calculator print is not built for form {form}.")
    require_printable(form, folder)
    year = result.get("tax_year", 2026)
    if year != 2026:
        raise PrintSetError(f"2026 print is refused: the result is for tax year {year}.")
    boxes = {}
    for key in maps.mapped_lines(form, 2026):
        page, _, line = key.partition(":")
        boxes.setdefault(line, []).append(int(page[1:]))
    from taxora.individual_attachments_2026 import form_lines
    lines = form_lines(form, result)
    values, unprinted = {}, []
    for line, text in lines.items():
        if len(boxes.get(line, ())) == 1:
            values[(boxes[line][0], line)] = text
        else:
            unprinted.append(line)
    if not values:
        raise PrintSetError(f"2026 print is refused: the result has no amount with a box on form {form}.")
    cover = ["2026 REVIEW COPY - NOT FOR FILING",
             f"Form {form}: computed amounts only. Names, numbers, descriptions and check boxes are blank."]
    if result.get("unverified"):
        cover.append(str(result["unverified"]))
    if unprinted:
        cover.append("Computed lines with no box, not printed: " + ", ".join(sorted(unprinted)))
    writer = PdfWriter()
    writer.add_page(text_page(cover))
    writer.append(PdfReader(BytesIO(fill_form(form, 2026, Path(folder) / PRINT_FORMS_2026[form], values))))
    out = BytesIO()
    writer.write(out)
    return out.getvalue(), {"form": form, "year": 2026, "review_copy": True, "not_printed_lines": sorted(unprinted)}
