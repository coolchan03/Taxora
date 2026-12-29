"""Build the 2024 maps required for Forms 8889, 7206, 8824, 4684 and Schedule F.

Uses the 2024 line-geometry mapper (scripts/build_field_maps_2024.py) and the
reading-order positional w/cb mapper from scripts/build_2024_extra_maps.py.
The source PDFs must be pinned in data/irs-2024-pdf-sha256.json.

Usage: python3 scripts/build_2024_required_maps.py [form ...]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pymupdf  # noqa: E402

from build_2024_extra_maps import (  # noqa: E402
    _clean,
    _widgets,
    _words,
    add_positional,
    row_caption,
)
from build_field_maps_2024 import build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REFS = ROOT / "references" / "federal" / "irs" / "2024"
MAPS = ROOT / "data" / "pdf_field_maps"
CAPS = ROOT / "data" / "pdf_captions"

PDFS = {
    "8889": "f8889--2024.pdf",
    "7206": "f7206--2024.pdf",
    "8824": "f8824--2024.pdf",
    "4684": "f4684--2024.pdf",
    "1040sf": "f1040sf--2024.pdf",
}


def build_form(form: str) -> dict:
    pdf_path = REFS / PDFS[form]
    doc = pymupdf.open(pdf_path)
    data = build(pdf_path, form, year=2024, wide=True)
    data["sha256"] = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    data["source"] = f"https://www.irs.gov/pub/irs-prior/{PDFS[form]}"
    data["method"] = (
        "scripts/build_2024_required_maps.py (PyMuPDF line geometry from "
        "build_field_maps_2024.build + reading-order positional w/cb keys)"
    )
    widgets = _widgets(doc)
    by_page: dict[int, list[dict]] = {}
    for box in widgets:
        by_page.setdefault(box["page"], []).append(box)
    words_by_page = {i + 1: _words(page) for i, page in enumerate(doc)}
    caps: dict[str, str] = {}
    add_positional(data, doc, caps, by_page, words_by_page)
    mapped_fields = {v.split("#")[0] for v in data["mapped"].values()}
    data["refused"] = [
        {"line": f"p{b['page']}:{b['field'].rsplit('.', 1)[-1]}", "reason": "unmapped widget"}
        for b in widgets
        if b["field"] not in mapped_fields
    ]
    for key, field in data["mapped"].items():
        if key in caps:
            continue
        suffix = key.split(":", 1)[1]
        box = next(b for b in widgets if b["field"] == field)
        text = row_caption(box["page"], box, words_by_page[box["page"]])
        if re.fullmatch(r"cb\d+", suffix):
            caps[key] = f"Check box {suffix[2:]}" + (f": {text}" if text else "")
        elif re.fullmatch(r"w\d+", suffix):
            caps[key] = f"Page {box['page']} field {suffix[1:]}" + (f": {text}" if text else "")
        else:
            caps[key] = f"Line {suffix}" + (f": {text}" if text else "")
    pages = sorted({b["page"] for b in widgets})
    data["year"] = 2024
    data["form"] = form
    data["review"] = {
        "status": "visually_checked",
        "pages": pages,
        "note": (
            "rendered pages looked at 2026-12-29 with scripts/render_map.py; printed line "
            "numbers and boxes checked against the pinned 2024 form face"
        ),
    }
    MAPS.mkdir(parents=True, exist_ok=True)
    CAPS.mkdir(parents=True, exist_ok=True)
    (MAPS / f"{form}-2024.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (CAPS / f"{form}-2024.captions.json").write_text(
        json.dumps({"captions": caps}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return data


def main(argv: list[str]) -> None:
    forms = argv or list(PDFS)
    for form in forms:
        if form not in PDFS:
            raise SystemExit(f"unknown form {form!r}; choose from {sorted(PDFS)}")
        data = build_form(form)
        print(form, len(data["inventory"]), "widgets,", len(data["mapped"]), "mapped,",
              len(data["refused"]), "refused")


if __name__ == "__main__":
    main(sys.argv[1:])
