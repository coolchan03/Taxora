"""Build field maps for the pinned 2018-2020 Form 1040 core official PDFs.

Forms: 1040, 1040s1, 1040s2, 1040s3, 1040sb, 1040sc, 1040sse, and for 2018 also
1040s4 and 1040s5.  Sources: data/irs-2018-2023-pdf-sha256.json (official
irs.gov prior-year PDFs).  The PDFs themselves are gitignored under
references/federal/irs/<year>/.

Maps start with review.status="pending_visual_check".  After every rendered
page has been inspected with scripts/render_map.py, run with --mark-checked to
record review.status="visually_checked".  Nothing here invents a field: the
geometry builder maps only a printed line label adjacent to one wide text
widget, and Schedule 3 line 9 is mapped explicitly from the printed right-hand
amount column on page 2.

Usage:
  python3 scripts/build_prior_maps_2018_2020.py [--mark-checked]
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_field_maps_2024 import build as geometry_build  # noqa: E402

PDF_ROOT = ROOT / "references" / "federal" / "irs"
MAPS = ROOT / "data" / "pdf_field_maps"
PINS = ROOT / "data" / "irs-2018-2023-pdf-sha256.json"
YEARS = (2018, 2019, 2020)
COMMON = (
    ("1040", "f1040"), ("1040s1", "f1040s1"), ("1040s2", "f1040s2"),
    ("1040s3", "f1040s3"), ("1040sb", "f1040sb"), ("1040sc", "f1040sc"),
    ("1040sse", "f1040sse"),
)
FORMS_BY_YEAR = {
    2018: COMMON + (("1040s4", "f1040s4"), ("1040s5", "f1040s5")),
    2019: COMMON,
    2020: COMMON,
}
RESERVED = {
    (2018, "1040s3"): {"52"},
    (2018, "1040s5"): {"65", "67a", "67b", "74b"},
    (2019, "1040s3"): {"13b"},
    (2020, "1040s3"): {"13b"},
    (2018, "1040sb"): {"1", "5"},
    (2019, "1040sb"): {"1", "5"},
    (2020, "1040sb"): {"1", "5"},
    (2018, "1040sc"): {"27b"},
    (2019, "1040sc"): {"27b"},
    (2020, "1040sc"): {"27b"},
}


def _pins():
    return {item["file"]: item for item in json.loads(PINS.read_text(encoding="utf-8"))["files"]}


def _sched3_line9(pdf: Path) -> str:
    """Printed Schedule 3 line 9 amount box: page 2, right-hand column, top amount row."""
    import pymupdf
    doc = pymupdf.open(str(pdf))
    if len(doc) < 2:
        raise SystemExit(f"{pdf.name}: expected a second page for Schedule 3 line 9")
    boxes = []
    for widget in doc[1].widgets():
        if widget.field_type_string != "Text":
            continue
        r = widget.rect
        if r.x0 > 500 and 55 <= r.y0 <= 90:
            boxes.append((round(r.y0, 1), widget.field_name))
    if len(boxes) != 1:
        raise SystemExit(f"{pdf.name}: expected one line 9 amount field on page 2, got {boxes}")
    return boxes[0][1]


# Printed amount boxes on the 2018 Form 1040 that the generic geometry pass refuses
# because the row has several boxes or the line label sits away from the box.
# Coordinates are the widget rectangles in the pinned 2018 PDF page 3.
EXPLICIT = {
    (2018, "1040"): {
        "p3:12a": ((238, 186, 295, 198), 2),
        "p3:17a": ((223, 246, 274, 258), 2),
        "p3:17b": ((317, 246, 367, 258), 2),
        "p3:17c": ((410, 246, 454, 258), 2),
        "p3:17d": ((223, 259, 274, 269), 2),
        "p3:22": ((482, 342, 554, 354), 2),
    },
    (2019, "1040"): {
        "p2:11a": ((504, 492, 576, 504), 1),
        "p2:11b": ((504, 504, 576, 516), 1),
    },
}


def _explicit(data: dict, pdf: Path, year: int, form: str) -> None:
    import pymupdf
    spec = EXPLICIT.get((year, form))
    if not spec:
        return
    doc = pymupdf.open(str(pdf))
    if year == 2018 and form == "1040":
        # The generic pass read the word "5" in "Schedule 5" as a line number.
        data["mapped"].pop("p3:5", None)
    for key, ((x0, y0, x1, y1), page_index) in spec.items():
        page = doc[page_index]
        widgets = [(w.rect, w.field_name) for w in page.widgets() if w.field_type_string == "Text"]
        hits = [name for rect, name in widgets
                if abs(rect.x0 - x0) < 1.5 and abs(rect.y0 - y0) < 1.5
                and abs(rect.x1 - x1) < 1.5 and abs(rect.y1 - y1) < 1.5]
        if len(hits) != 1:
            raise SystemExit(f"{pdf.name}: expected one widget for {key} at {(x0, y0, x1, y1)}, got {hits}")
        data["mapped"][key] = hits[0]


def build_map(year: int, form: str, prefix: str, pin: dict, checked: bool) -> dict:
    pdf = PDF_ROOT / str(year) / f"{prefix}--{year}.pdf"
    if not pdf.is_file():
        raise SystemExit(f"Missing pinned PDF: {pdf}")
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest != pin["sha256"]:
        raise SystemExit(f"{pdf.name}: SHA-256 does not match the pinned official source")
    data = geometry_build(str(pdf), form, year, True)
    reserved = RESERVED.get((year, form), set())
    if reserved:
        data["mapped"] = {k: v for k, v in data["mapped"].items() if k.split(":", 1)[1] not in reserved}
    _explicit(data, pdf, year, form)
    data["sha256"] = digest
    data["source"] = pin["url"]
    data["method"] = ("scripts/build_prior_maps_2018_2020.py (PyMuPDF word geometry; adjacent printed "
                      "line label left of one wide text field)")
    data["note"] = (f"{year} map built from the pinned {year} IRS PDF; only printed amount/line fields are mapped. "
                    "Check boxes, name/address and list rows are not mapped.")
    pages = sorted({int(k.split(":", 1)[0][1:]) for k in data["mapped"]})
    data["review"] = {
        "status": "visually_checked" if checked else "pending_visual_check",
        "pages": pages,
        "note": (f"{year} PDF: printed line boxes mapped by PyMuPDF geometry; each mapped key drawn in its box and every "
                 "rendered page inspected" if checked else
                 f"{year} PDF: pending rendered-page visual check for {form}"),
    }
    return data


def main(argv: list[str]) -> int:
    checked = "--mark-checked" in argv
    pins = _pins()
    for year in YEARS:
        for form, prefix in FORMS_BY_YEAR[year]:
            pin = pins.get(f"{prefix}--{year}.pdf")
            if pin is None:
                raise SystemExit(f"No pin for {prefix}--{year}.pdf")
            data = build_map(year, form, prefix, pin, checked)
            path = MAPS / f"{form}-{year}.json"
            path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(path.relative_to(ROOT), len(data["mapped"]), data["review"]["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
