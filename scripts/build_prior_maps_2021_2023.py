"""Build field maps for the pinned 2021-2023 Form 1040 core official PDFs.

Forms: 1040, 1040s1, 1040s2, 1040s3, 1040sb, 1040sc, 1040sse.
Sources: data/irs-2018-2023-pdf-sha256.json (official irs.gov prior-year PDFs).
The PDFs themselves are gitignored under references/federal/irs/<year>/.

Maps start with review.status="pending_visual_check".  After every rendered
page has been inspected with scripts/render_map.py, run with --mark-checked to
record review.status="visually_checked".  Nothing here invents a field: the
geometry builder maps only a printed line label adjacent to one wide text
widget, and Schedule 3 line 9 is mapped explicitly from the printed right-hand
amount column on page 2.

Usage:
  python3 scripts/build_prior_maps_2021_2023.py [--mark-checked]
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
YEARS = (2021, 2022, 2023)
FORMS = (
    ("1040", "f1040"), ("1040s1", "f1040s1"), ("1040s2", "f1040s2"),
    ("1040s3", "f1040s3"), ("1040sb", "f1040sb"), ("1040sc", "f1040sc"),
    ("1040sse", "f1040sse"),
)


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
        if r.x0 > 500 and 65 <= r.y0 <= 80:
            boxes.append(widget.field_name)
    if len(boxes) != 1:
        raise SystemExit(f"{pdf.name}: expected one line 9 amount field on page 2, got {boxes}")
    return boxes[0]


def build_map(year: int, form: str, prefix: str, pin: dict, checked: bool) -> dict:
    pdf = PDF_ROOT / str(year) / f"{prefix}--{year}.pdf"
    if not pdf.is_file():
        raise SystemExit(f"Missing pinned PDF: {pdf}")
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest != pin["sha256"]:
        raise SystemExit(f"{pdf.name}: SHA-256 does not match the pinned official source")
    data = geometry_build(str(pdf), form, year, True)
    # Printed "Reserved for future use" lines, list-entry rows and non-amount lines are not print targets.
    reserved = {
        (2021, "1040s1"): {"22"}, (2022, "1040s1"): {"22"}, (2023, "1040s1"): {"22"},
        (2022, "1040s2"): {"19"}, (2023, "1040s2"): {"19"},
        (2021, "1040s3"): {"13e"}, (2022, "1040s3"): {"13c", "13e", "13g"}, (2023, "1040s3"): {"6e"},
        (2021, "1040sc"): {"27b"}, (2022, "1040sc"): {"27b"},
        (2021, "1040sb"): {"1", "5"}, (2022, "1040sb"): {"1", "5"}, (2023, "1040sb"): {"1", "5"},
    }.get((year, form), set())
    if reserved:
        data["mapped"] = {k: v for k, v in data["mapped"].items() if k.split(":", 1)[1] not in reserved}
    data["sha256"] = digest
    data["source"] = pin["url"]
    data["method"] = "scripts/build_prior_maps_2021_2023.py (PyMuPDF word geometry; adjacent printed line label left of one wide text field)"
    data["note"] = (f"{year} map built from the pinned {year} IRS PDF; only printed amount/line fields are mapped. "
                    "Check boxes, name/address and list rows are not mapped.")
    if form == "1040s3":
        field = _sched3_line9(pdf)
        data["mapped"]["p2:9"] = field
        data["refused"] = [r for r in data["refused"] if r["line"] != "p2:9"]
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
        for form, prefix in FORMS:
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
