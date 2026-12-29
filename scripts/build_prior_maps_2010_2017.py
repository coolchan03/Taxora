"""Build field maps for the pinned 2010-2017 Form 1040 core official PDFs.

Forms: Form 1040 (pages 1-2 or 1-3 depending on the year's print layout),
Schedule B, Schedule C and Schedule SE.  Sources: data/irs-2010-2017-pdf-sha256.json
(official irs.gov prior-year PDFs).  The PDFs themselves are gitignored under
references/federal/irs/<year>/.

Maps start with review.status="pending_visual_check".  After every rendered
page has been inspected with scripts/render_map.py, run with --mark-checked to
record review.status="visually_checked".  Nothing here invents a field: the
geometry builder maps only a printed line label adjacent to one wide text
widget.  Schedule B lines 1 and 5 are payer-list lines, not amount lines, and
are never mapped.

Usage:
  python3 scripts/render_map.py <pdf> <map.json> <prefix> [dpi]  # for each map
  python3 scripts/build_prior_maps_2010_2017.py [--mark-checked]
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
PINS = ROOT / "data" / "irs-2010-2017-pdf-sha256.json"
YEARS = tuple(range(2010, 2018))
FORMS = (("1040", "f1040"), ("1040sb", "f1040sb"), ("1040sc", "f1040sc"), ("1040sse", "f1040sse"))
# Schedule B lines 1 and 5 are payer-list lines on every 2010-2017 print.
# On Form 1040 the geometry pass also sees two non-amount header fields: filing
# status line 3 (the separate-return SSN box) and, for 2011 and 2012, the
# "ending, 20__" tax-year suffix box that follows the printed word "20".
RESERVED_BY_YEAR = {
    "1040": {2011: {"20"}, 2012: {"20"}},
}
RESERVED = {
    "1040sb": {"1", "5"},
    "1040": {"3"},
    # Schedule C line 27b prints "Reserved for future use" from 2011 through 2017.
    "1040sc": {"27b"},
}


def _pins():
    return {item["file"]: item for item in json.loads(PINS.read_text(encoding="utf-8"))["files"]}


def build_map(year: int, form: str, prefix: str, pin: dict, checked: bool) -> dict:
    pdf = PDF_ROOT / str(year) / f"{prefix}--{year}.pdf"
    if not pdf.is_file():
        raise SystemExit(f"Missing pinned PDF: {pdf}")
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest != pin["sha256"]:
        raise SystemExit(f"{pdf.name}: SHA-256 does not match the pinned official source")
    data = geometry_build(str(pdf), form, year, True)
    reserved = RESERVED.get(form, set()) | RESERVED_BY_YEAR.get(form, {}).get(year, set())
    if reserved:
        data["mapped"] = {k: v for k, v in data["mapped"].items() if k.split(":", 1)[1] not in reserved}
    data["sha256"] = digest
    data["source"] = pin["url"]
    data["method"] = ("scripts/build_prior_maps_2010_2017.py (PyMuPDF word geometry; adjacent printed "
                      "line label left of one wide text field)")
    data["note"] = (f"{year} map built from the pinned {year} IRS PDF; only printed amount/line fields are mapped. "
                    "Check boxes, name/address and list rows are not mapped.")
    if year == 2013 and form == "1040":
        data["note"] += (" The pinned 2013 IRS PDF starts with a one-page IRS notice; its pages 2 and 3 are "
                        "Form 1040 pages 1 and 2, so the map keys are p2:* and p3:*.")
    pages = sorted({int(k.split(":", 1)[0][1:]) for k in data["mapped"]})
    data["review"] = {
        "status": "visually_checked" if checked else "pending_visual_check",
        "pages": pages,
        "note": (f"{year} PDF: printed line boxes mapped by PyMuPDF geometry; each mapped key drawn in its box and "
                 "every rendered page inspected" if checked else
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
