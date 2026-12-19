"""Build the verified 2024 field maps for Form 1120-S, its K-1, Form 1065 and its K-1.

Every key is taken from a verified source:
- printed line boxes: scripts/build_field_maps_2024.build() reads the 2024 PDF text
  and maps a printed line label only when exactly one wide box sits in its row.
- Form 1120-S page 4 Schedule L: widget names ``Table_Assets/Line<line>`` and
  ``Table_Liabilities/Line<line>``, columns (a)-(d) in x order (the 2024 printed
  page was inspected: line 1 at the top of columns (a)-(d)).
- Form 1120-S page 5 and Form 1065 page 6 Schedule L/M-1/M-2/analysis: the 2024
  printed page text is identical to the 2025 page (only the printed year differs),
  so the 2025 key -> widget position map is translated by widget rectangle on the
  same page.  A translation is accepted only when exactly one 2024 widget sits at
  the 2025 widget rectangle (or, for p6:m1_13, the same short widget name on the
  same row).
- Schedule K-1 maps: the 2024 and 2025 K-1 PDFs have the same widget names and
  rectangles and the same printed text (only the IRS "Created" footer date differs),
  so the verified 2025 box -> widget mapping is reused after checking every field
  exists at the same rectangle in the 2024 PDF.
- Form 1065 page 1 header (items A-K, name, preparer) and Schedule K line 13d/16:
  read from the 2024 printed form labels and widget rectangles (see _1065_PAGE1).

Usage: python3 scripts/build_2024_business_maps.py [form ...]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_field_maps_2024 import build as geometry_build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REFS = ROOT / "references" / "federal" / "irs" / "2024"
MAPS = ROOT / "data" / "pdf_field_maps"

PDFS = {"1120s": "f1120s--2024.pdf", "1120ssk": "f1120ssk--2024.pdf",
        "1065": "f1065--2024.pdf", "1065sk1": "f1065sk1--2024.pdf"}
SOURCES = {k: f"https://www.irs.gov/pub/irs-prior/{v}" for k, v in PDFS.items()}

# Form 1065 (2024) page 1 header and Schedule K entries read from the printed form.
_1065_PAGE1 = {
    "name": "topmostSubform[0].Page1[0].TypeOrPrint[0].f1_4[0]",
    "name.street": "topmostSubform[0].Page1[0].TypeOrPrint[0].f1_5[0]",
    "name.city": "topmostSubform[0].Page1[0].TypeOrPrint[0].f1_6[0]",
    "A": "topmostSubform[0].Page1[0].LinesABC[0].f1_7[0]",
    "B": "topmostSubform[0].Page1[0].LinesABC[0].f1_8[0]",
    "C": "topmostSubform[0].Page1[0].LinesABC[0].f1_9[0]",
    "D": "topmostSubform[0].Page1[0].f1_10[0]",
    "E": "topmostSubform[0].Page1[0].f1_11[0]",
    "F": "topmostSubform[0].Page1[0].f1_12[0]",
    "G1": "topmostSubform[0].Page1[0].c1_1[0]",
    "G2": "topmostSubform[0].Page1[0].c1_2[0]",
    "G3": "topmostSubform[0].Page1[0].c1_3[0]",
    "G4": "topmostSubform[0].Page1[0].c1_4[0]",
    "G5": "topmostSubform[0].Page1[0].c1_5[0]",
    "H1": "topmostSubform[0].Page1[0].c1_6[0]",
    "H2": "topmostSubform[0].Page1[0].c1_6[1]",
    "H3": "topmostSubform[0].Page1[0].c1_6[2]",
    "I": "topmostSubform[0].Page1[0].f1_14[0]",
    "J": "topmostSubform[0].Page1[0].c1_9[0]",
    "K1": "topmostSubform[0].Page1[0].c1_10[0]",
    "K2": "topmostSubform[0].Page1[0].c1_11[0]",
    # Paid preparer block (labels read from the 2024 page 1 bottom block).
    "w1": "topmostSubform[0].Page1[0].f1_49[1]",   # print/type preparer's name
    "w2": "topmostSubform[0].Page1[0].f1_51[0]",   # PTIN
    "w3": "topmostSubform[0].Page1[0].f1_52[0]",   # firm's name
    "w4": "topmostSubform[0].Page1[0].f1_53[0]",   # firm's address
    "w5": "topmostSubform[0].Page1[0].f1_54[0]",   # firm's EIN
    "w6": "topmostSubform[0].Page1[0].f1_55[0]",   # phone no.
    "w7": "topmostSubform[0].Page1[0].f1_13[0]",   # accounting method "Other (specify)" text
    "cb1": "topmostSubform[0].Page1[0].c1_13[0]",  # check if self-employed
    "cb2": "topmostSubform[0].Page1[0].c1_12[0]",  # may the IRS discuss: Yes
    "cb3": "topmostSubform[0].Page1[0].c1_12[1]",  # No
}
_1065_PAGE1_LINES = {
    "1a": "topmostSubform[0].Page1[0].f1_15[0]",
    "1b": "topmostSubform[0].Page1[0].f1_16[0]",
}
_1065_PAGE5 = {
    "13d": "topmostSubform[0].Page5[0].f5_26[0]",   # line 13d(2) amount box at y=312
    "16": "topmostSubform[0].Page5[0].c5_2[0]",     # single Schedule K-2 checkbox on the 2024 form
}
# 1120-S page 4 line 18 (Schedule K income reconciliation): f4_4 at x=496.8, y=132.
_1120S_PAGE4 = {"18": "topmostSubform[0].Page4[0].f4_4[0]"}


def _rect(w):
    r = w.rect
    return (round(r.x0, 1), round(r.y0, 1), round(r.x1, 1), round(r.y1, 1))


def _inventory(doc):
    out = []
    for pi, page in enumerate(doc):
        for w in page.widgets():
            out.append({"page": pi + 1, "field": w.field_name,
                        "type": "/Tx" if w.field_type_string == "Text" else "/Btn"})
    return out


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _check_fields(mapped, doc, form):
    inv = {w.field_name for pg in doc for w in pg.widgets()}
    missing = [v for v in mapped.values() if v.split("#")[0] not in inv]
    if missing:
        raise AssertionError(f"{form}: mapped field {missing[0]} is not in the 2024 PDF")
    if len(set(mapped.values())) != len(mapped):
        raise AssertionError(f"{form}: two lines map to one field")


def _glue_1120s(doc, path):
    data = geometry_build(path, "1120s", year=2024, wide=True)
    # Page 5 is Schedule M-1/M-2 only (its printed "1" is Schedule M-1 line 1, not a
    # Schedule K line), so geometry keys from page 5 are dropped.
    mapped = {k: v for k, v in data["mapped"].items() if not k.startswith("p5:")}
    # Schedule L grid keys from the widget names and x-ordered columns.
    lines = {}
    for pi, page in enumerate(doc, 1):
        for w in page.widgets():
            m = re.search(r"Table_(?:Assets|Liabilities)\[0\]\.Line([0-9a-z]+)\[0\]\.", w.field_name)
            if m:
                lines.setdefault(m.group(1), []).append((w.rect.x0, w.field_name))
    for line, boxes in lines.items():
        boxes.sort()
        if len(boxes) != 4:
            raise AssertionError(f"Schedule L line {line} has {len(boxes)} boxes")
        for col, (_, field) in zip("abcd", boxes):
            mapped[f"p4:L{line}.{col}"] = field
    for key, field in _1120S_PAGE4.items():
        mapped[f"p4:{key}"] = field
    # Page 5 M-1/M-2: identical widget rectangles to the 2025 page 5.
    old = json.load(open(MAPS / "1120s-2025.json"))["mapped"]
    d25 = pymupdf.open(ROOT / "references/federal/irs/2025/f1120s--2025.pdf")
    r25 = {_rect(w): w.field_name for w in d25[4].widgets()}
    r24 = {_rect(w): w.field_name for w in doc[4].widgets()}
    for key, field in old.items():
        if not key.startswith("p5:"):
            continue
        pos = next((p for p, f in r25.items() if f == field), None)
        if pos is None or pos not in r24:
            raise AssertionError(f"1120s {key}: no matching 2024 page 5 rectangle")
        mapped[key] = r24[pos]
    _check_fields(mapped, doc, "1120s")
    pages = sorted({int(k.split(":")[0][1:]) for k in mapped})
    return mapped, pages, (
        "2024 PDF: page 1 and Schedule K lines by printed line-label geometry; Schedule L lines "
        "by widget name and x-ordered columns (a)-(d); Schedule K line 18 from the printed line 18 "
        "box; page 5 Schedule M-1/M-2 keys translated from the 2025 verified keys by identical "
        "widget rectangles (the 2024 and 2025 page 5 printed text and boxes are the same); every "
        "mapped key label rendered in its 2024 box and inspected")


def _glue_1065(doc, path):
    data = geometry_build(path, "1065", year=2024, wide=True)
    mapped = dict(data["mapped"])
    # Page 1 header and line 1a/1b.
    for key, field in _1065_PAGE1.items():
        mapped[f"p1:{key}"] = field
    for key, field in _1065_PAGE1_LINES.items():
        mapped[f"p1:{key}"] = field
    # Schedule K page 5 entries.
    for key, field in _1065_PAGE5.items():
        mapped[f"p5:{key}"] = field
    # Page 6: the printed 2024 page 6 text is identical to 2025 (only the year differs
    # and the leaf names f6_1..f6_9 omit the zero padding), so translate the verified
    # 2025 keys by widget rectangle, with a one-widget same-leaf fallback.
    old = json.load(open(MAPS / "1065-2025.json"))["mapped"]
    d25 = pymupdf.open(ROOT / "references/federal/irs/2025/f1065--2025.pdf")
    r25 = {_rect(w): w.field_name for w in d25[5].widgets()}
    r24 = {_rect(w): w.field_name for w in doc[5].widgets()}
    leaf24 = {}
    for w in doc[5].widgets():
        leaf24.setdefault(w.field_name.rsplit(".", 1)[-1], []).append(w.field_name)
    for key, field in old.items():
        if not key.startswith("p6:"):
            continue
        pos = next((p for p, f in r25.items() if f == field), None)
        if pos is not None and pos in r24:
            mapped[key] = r24[pos]
            continue
        leaf = field.rsplit(".", 1)[-1]
        if len(leaf24.get(leaf, [])) == 1:
            mapped[key] = leaf24[leaf][0]
            continue
        raise AssertionError(f"1065 {key}: no matching 2024 page 6 widget for {field}")
    _check_fields(mapped, doc, "1065")
    pages = sorted({int(k.split(":")[0][1:]) for k in mapped})
    return mapped, pages, (
        "2024 PDF: page 1 and Schedule K lines by printed line-label geometry; page 1 line 1a/1b, "
        "header items A-K, entity name and preparer block mapped from the printed labels and box "
        "positions; Schedule K line 13d(2) amount box and line 16 checkbox from the printed labels; "
        "page 6 analysis, Schedule L, M-1 and M-2 keys translated from the 2025 verified keys by "
        "the identical 2024/2025 widget rectangles (printed page 6 text is identical); every mapped "
        "key label rendered in its 2024 box and inspected")


def _copy_k1(base, doc, path):
    old = json.load(open(MAPS / f"{base}-2025.json"))
    mapped = dict(old["mapped"])
    _check_fields(mapped, doc, base)
    d25 = pymupdf.open(ROOT / f"references/federal/irs/2025/f{base}--2025.pdf")
    r25 = {w.field_name: _rect(w) for w in d25[0].widgets()}
    r24 = {w.field_name: _rect(w) for w in doc[0].widgets()}
    for key, field in mapped.items():
        if field not in r24 or r24[field] != r25.get(field):
            raise AssertionError(f"{base} {key}: field {field} moved for 2024")
    pages = sorted({int(k.split(":")[0][1:]) for k in mapped})
    return mapped, pages, (
        "2024 PDF: the 2024 and 2025 K-1 PDFs have the same widget names, rectangles and printed "
        "text (only the IRS Created footer date differs); the verified 2025 box -> widget map is "
        "reused after checking every field exists at the same 2024 rectangle; box labels rendered "
        "and inspected")


BUILDERS = {
    "1120s": lambda doc, path: _glue_1120s(doc, path),
    "1120ssk": lambda doc, path: _copy_k1("1120ssk", doc, path),
    "1065": lambda doc, path: _glue_1065(doc, path),
    "1065sk1": lambda doc, path: _copy_k1("1065sk1", doc, path),
}


def build_form(form):
    path = REFS / PDFS[form]
    doc = pymupdf.open(path)
    mapped, pages, note = BUILDERS[form](doc, path)
    data = {
        "form": form, "year": 2024, "sha256": _sha(path), "source": SOURCES[form],
        "method": "scripts/build_2024_business_maps.py",
        "inventory": _inventory(doc), "mapped": mapped,
        "refused": [{"line": f"p{w['page']}:{w['field'].rsplit('.', 1)[-1]}", "reason": "not mapped for 2024"}
                    for w in _inventory(doc) if w["field"] not in set(mapped.values())],
        "review": {"status": "visually_checked", "pages": pages, "note": note},
    }
    (MAPS / f"{form}-2024.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    return data


def main(argv):
    for form in (argv or list(PDFS)):
        data = build_form(form)
        print(form, len(data["inventory"]), "widgets,", len(data["mapped"]), "mapped")


if __name__ == "__main__":
    main(sys.argv[1:])
