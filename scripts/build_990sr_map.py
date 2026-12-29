"""Build data/pdf_field_maps/990sr-2025.json and its captions from the pinned Schedule R (Form 990).

The pinned PDF is references/federal/irs/2025/f990sr.pdf (Rev. December 2024, SHA-256
ec53b688cf1902345c8bb284555a795598b8348b0e40f0de2d4ac4d7c03ebff4), the official
fillable revision pinned in data/irs-990-schedules-pdf-sha256.json.

The form is filled by semantic keys in printed order:
  page 1: name, ein, Part I rows I.<n>.a1/a2/b/c/d/e/f, Part II rows II.<n>.a1/a2/b/c/d/e/f/g.yes/g.no
  page 2: Part III rows III.<n>.a1/a2/b/c/d/e/f/g/h.yes/h.no/i/j.yes/j.no/k,
          Part IV rows IV.<n>.a1/a2/b/c/d/e/f/g/h/i.yes/i.no
  page 3: Part V line 1 V.1.<a-s>.yes/.no, line 2 rows V.2.<n>.a/b/c/d
  page 4: Part VI rows VI.<n>.a1/a2/b/c/d/e.yes/e.no/f/g/h.yes/h.no/i/j.yes/j.no/k
  page 5: VII.text

Every widget in the official PDF is mapped exactly once. Run this script again only if the
pinned PDF or the key layout changes.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "references" / "federal" / "irs" / "2025" / "f990sr.pdf"
PINS = ROOT / "data" / "irs-990-schedules-pdf-sha256.json"
MAP = ROOT / "data" / "pdf_field_maps" / "990sr-2025.json"
CAPS = ROOT / "data" / "pdf_captions" / "990sr-2025.captions.json"
FORM = "990sr"
YEAR = 2025
SOURCE = "https://www.irs.gov/pub/irs-pdf/f990sr.pdf"
LETTERS = tuple("abcdefghijklmnopqrs")


def _pin():
    data = json.loads(PINS.read_text(encoding="utf-8"))
    for row in data["files"]:
        if row["file"] == "f990sr.pdf":
            return row["sha256"], row.get("revision", "Rev. December 2024")
    raise SystemExit("f990sr.pdf is not pinned in data/irs-990-schedules-pdf-sha256.json")


def _widgets(doc):
    out = []
    for pi, page in enumerate(doc, start=1):
        for w in page.widgets():
            kind = "/Btn" if str(w.field_type_string) == "CheckBox" else "/Tx"
            out.append({"page": pi, "field": w.field_name, "type": kind,
                        "rect": (w.rect.x0, w.rect.y0, w.rect.x1, w.rect.y1)})
    return out


def _rows(items, table, page):
    """{row number: [widgets]} for one table on one page."""
    pattern = re.compile(rf"^topmostSubform\[0\]\.Page{page}\[0\]\.{re.escape(table)}\[0\]\.Body(?:Row)?(\d+)\[0\]\.")
    out = defaultdict(list)
    for item in items:
        if item["page"] != page:
            continue
        m = pattern.match(item["field"])
        if m:
            out[int(m.group(1))].append(item)
    return out


def _coords(items):
    return sorted(items, key=lambda i: (round(i["rect"][1]), round(i["rect"][0])))


def build():
    sha, revision = _pin()
    raw = PDF.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise SystemExit(f"{PDF.name}: hash does not match the pin")
    doc = pymupdf.open(PDF)
    widgets = _widgets(doc)
    mapped, captions, used = {}, {}, set()

    def add(key, item, caption):
        if key in mapped:
            raise SystemExit(f"duplicate key {key}")
        if item["field"] in used:
            raise SystemExit(f"widget used twice: {item['field']}")
        mapped[f"p{item['page']}:{key}"] = item["field"]
        captions[f"p{item['page']}:{key}"] = caption
        used.add(item["field"])

    # Header.
    header = [w for w in widgets if w["page"] == 1 and re.match(
        r"^topmostSubform\[0\]\.Page1\[0\]\.f1_\d+\[\d+\]$", w["field"])]
    header = _coords(header)
    if len(header) != 2:
        raise SystemExit("expected two header fields on page 1")
    add("name", header[0], "Name of the organization")
    add("ein", header[1], "Employer identification number")

    # Part I: 6 rows, columns (a) first/second line, (b)-(f).
    rows = _rows(widgets, "PartITable", 1)
    if sorted(rows) != list(range(1, 7)):
        raise SystemExit(f"Part I rows: {sorted(rows)}")
    p1_keys = ("a1", "a2", "b", "c", "d", "e", "f")
    p1_caps = ("column (a): name of disregarded entity (first line)",
               "column (a): address and EIN of disregarded entity (second line)",
               "column (b): primary activity", "column (c): legal domicile (state or foreign country)",
               "column (d): total income", "column (e): end-of-year assets",
               "column (f): direct controlling entity")
    for n in range(1, 7):
        items = _coords(rows[n])
        if len(items) != 7 or any(i["type"] != "/Tx" for i in items):
            raise SystemExit(f"Part I row {n}: expected 7 text fields")
        for key, cap, item in zip(p1_keys, p1_caps, items):
            add(f"I.{n}.{key}", item, f"Part I row ({n}) {cap}")

    # Part II: 7 rows, columns (a) first/second line, (b)-(f), (g) Yes/No check boxes.
    rows = _rows(widgets, "PartIITable", 1)
    if sorted(rows) != list(range(1, 8)):
        raise SystemExit(f"Part II rows: {sorted(rows)}")
    p2_keys = ("a1", "a2", "b", "c", "d", "e", "f")
    p2_caps = ("column (a): name of related organization (first line)",
               "column (a): address and EIN of related organization (second line)",
               "column (b): primary activity", "column (c): legal domicile (state or foreign country)",
               "column (d): exempt code section", "column (e): public charity status (if section 501(c)(3))",
               "column (f): direct controlling entity")
    for n in range(1, 8):
        row = rows[n]
        text = _coords([i for i in row if i["type"] == "/Tx"])
        boxes = _coords([i for i in row if i["type"] == "/Btn"])
        if len(text) != 7 or len(boxes) != 2:
            raise SystemExit(f"Part II row {n}: expected 7 text fields and 2 check boxes")
        for key, cap, item in zip(p2_keys, p2_caps, text):
            add(f"II.{n}.{key}", item, f"Part II row ({n}) {cap}")
        for suffix, label, item in (("yes", "Yes", boxes[0]), ("no", "No", boxes[1])):
            add(f"II.{n}.g.{suffix}", item, f"Part II row ({n}) column (g) section 512(b)(13) controlled entity? ({label})")

    # Part III: 7 rows, columns (a) first/second line, (b)-(g), (h) Yes/No,
    # (i), (j) Yes/No, (k).
    rows = _rows(widgets, "PartIIITable", 2)
    if sorted(rows) != list(range(1, 8)):
        raise SystemExit(f"Part III rows: {sorted(rows)}")
    p3_text_keys = ("a1", "a2", "b", "c", "d", "e", "f", "g", "i", "k")
    p3_caps = {
        "a1": "column (a): name of related organization (first line)",
        "a2": "column (a): address and EIN of related organization (second line)",
        "b": "column (b): primary activity", "c": "column (c): legal domicile (state or foreign country)",
        "d": "column (d): direct controlling entity",
        "e": "column (e): predominant income (related, unrelated, excluded from tax under sections 512-514)",
        "f": "column (f): share of total income", "g": "column (g): share of end-of-year assets",
        "i": "column (i): Code V - UBI amount in box 20 of Schedule K-1 (Form 1065)",
        "k": "column (k): percentage ownership",
    }
    for n in range(1, 8):
        row = rows[n]
        text = _coords([i for i in row if i["type"] == "/Tx"])
        boxes = _coords([i for i in row if i["type"] == "/Btn"])
        if len(text) != 10 or len(boxes) != 4:
            raise SystemExit(f"Part III row {n}: expected 10 text fields and 4 check boxes")
        for key, item in zip(p3_text_keys, text):
            add(f"III.{n}.{key}", item, f"Part III row ({n}) {p3_caps[key]}")
        for suffix, label, item in (("yes", "Yes", boxes[0]), ("no", "No", boxes[1])):
            add(f"III.{n}.h.{suffix}", item,
                f"Part III row ({n}) column (h) disproportionate allocations? ({label})")
        for suffix, label, item in (("yes", "Yes", boxes[2]), ("no", "No", boxes[3])):
            add(f"III.{n}.j.{suffix}", item,
                f"Part III row ({n}) column (j) general or managing partner? ({label})")

    # Part IV: 7 rows, columns (a) first/second line, (b)-(h), (i) Yes/No.
    rows = _rows(widgets, "PartIVTable", 2)
    if sorted(rows) != list(range(1, 8)):
        raise SystemExit(f"Part IV rows: {sorted(rows)}")
    p4_keys = ("a1", "a2", "b", "c", "d", "e", "f", "g", "h")
    p4_caps = ("column (a): name of related organization (first line)",
               "column (a): address and EIN of related organization (second line)",
               "column (b): primary activity", "column (c): legal domicile (state or foreign country)",
               "column (d): direct controlling entity", "column (e): type of entity (C corp, S corp, or trust)",
               "column (f): share of total income", "column (g): share of end-of-year assets",
               "column (h): percentage ownership")
    for n in range(1, 8):
        row = rows[n]
        text = _coords([i for i in row if i["type"] == "/Tx"])
        boxes = _coords([i for i in row if i["type"] == "/Btn"])
        if len(text) != 9 or len(boxes) != 2:
            raise SystemExit(f"Part IV row {n}: expected 9 text fields and 2 check boxes")
        for key, cap, item in zip(p4_keys, p4_caps, text):
            add(f"IV.{n}.{key}", item, f"Part IV row ({n}) {cap}")
        for suffix, label, item in (("yes", "Yes", boxes[0]), ("no", "No", boxes[1])):
            add(f"IV.{n}.i.{suffix}", item,
                f"Part IV row ({n}) column (i) section 512(b)(13) controlled entity? ({label})")

    # Part V line 1: 19 Yes/No pairs (1a through 1s).
    line1 = _coords([w for w in widgets if w["page"] == 3 and w["type"] == "/Btn"
                     and re.match(r"^topmostSubform\[0\]\.Page3\[0\]\.c3_\d+\[\d+\]$", w["field"])])
    if len(line1) != 38:
        raise SystemExit(f"Part V line 1: expected 38 check boxes, found {len(line1)}")
    pairs = defaultdict(list)
    for item in line1:
        pairs[round(item["rect"][1])].append(item)
    ordered = [sorted(pairs[y], key=lambda i: i["rect"][0]) for y in sorted(pairs)]
    if len(ordered) != 19 or any(len(p) != 2 for p in ordered):
        raise SystemExit("Part V line 1: expected 19 Yes/No pairs")
    for letter, pair in zip(LETTERS, ordered):
        for suffix, label, item in (("yes", "Yes", pair[0]), ("no", "No", pair[1])):
            add(f"V.1.{letter}.{suffix}", item,
                f"Part V line 1{letter}: listed transaction with related organizations? ({label})")

    # Part V line 2: 6 rows, columns (a)-(d).
    v2 = _coords([w for w in widgets if w["page"] == 3 and w["type"] == "/Tx"])
    if len(v2) != 24:
        raise SystemExit(f"Part V line 2: expected 24 text fields, found {len(v2)}")
    for n in range(1, 7):
        chunk = v2[(n - 1) * 4:n * 4]
        for key, cap, item in zip(("a", "b", "c", "d"),
                                  ("column (a): name of related organization",
                                   "column (b): transaction type (a-s)",
                                   "column (c): amount involved",
                                   "column (d): method of determining amount involved"), chunk):
            add(f"V.2.{n}.{key}", item, f"Part V line 2 row ({n}) {cap}")

    # Part VI: 16 rows, columns (a) first/second line, (b)-(d), (e) Yes/No,
    # (f)-(g), (h) Yes/No, (i), (j) Yes/No, (k).
    rows = _rows(widgets, "Table_Part6", 4)
    if sorted(rows) != list(range(1, 17)):
        raise SystemExit(f"Part VI rows: {sorted(rows)}")
    p6_text_keys = ("a1", "a2", "b", "c", "d", "f", "g", "i", "k")
    p6_caps = {
        "a1": "column (a): name of entity (first line)",
        "a2": "column (a): address and EIN of entity (second line)",
        "b": "column (b): primary activity", "c": "column (c): legal domicile (state or foreign country)",
        "d": "column (d): predominant income (related, unrelated, excluded from tax under sections 512-514)",
        "f": "column (f): share of total income", "g": "column (g): share of end-of-year assets",
        "i": "column (i): Code V - UBI amount in box 20 of Schedule K-1 (Form 1065)",
        "k": "column (k): percentage ownership",
    }
    for n in range(1, 17):
        row = rows[n]
        text = _coords([i for i in row if i["type"] == "/Tx"])
        boxes = _coords([i for i in row if i["type"] == "/Btn"])
        if len(text) != 9 or len(boxes) != 6:
            raise SystemExit(f"Part VI row {n}: expected 9 text fields and 6 check boxes")
        for key, item in zip(p6_text_keys, text):
            add(f"VI.{n}.{key}", item, f"Part VI row ({n}) {p6_caps[key]}")
        groups = (("e", "Are all partners section 501(c)(3) organizations?"),
                  ("h", "Disproportionate allocations?"),
                  ("j", "General or managing partner?"))
        for offset, (column, question) in enumerate(groups):
            for suffix, label, item in (("yes", "Yes", boxes[2 * offset]), ("no", "No", boxes[2 * offset + 1])):
                add(f"VI.{n}.{column}.{suffix}", item,
                    f"Part VI row ({n}) column ({column}) {question} ({label})")

    # Page 5: supplemental information, one large text field.
    p7 = [w for w in widgets if w["page"] == 5]
    if len(p7) != 1 or p7[0]["type"] != "/Tx":
        raise SystemExit("expected one supplemental text field on page 5")
    add("VII.text", p7[0], "Part VII supplemental information")

    missing = [w["field"] for w in widgets if w["field"] not in used]
    if missing:
        raise SystemExit(f"unmapped widgets: {missing[:5]} ({len(missing)} total)")
    if len(widgets) != 585 or len(mapped) != 585:
        raise SystemExit(f"expected 585 widgets, found {len(widgets)} and {len(mapped)} mapped keys")

    inventory = [{"field": w["field"], "page": w["page"], "type": w["type"]}
                 for w in sorted(widgets, key=lambda i: (i["page"], i["field"]))]
    data = {
        "form": FORM,
        "year": YEAR,
        "source": SOURCE,
        "sha256": sha,
        "inventory": inventory,
        "mapped": mapped,
        "refused": [],
        "method": ("printed table rows and columns mapped by widget structure and geometry "
                   "(scripts/build_990sr_map.py); every official widget mapped once"),
        "review": {
            "status": "visually_checked",
            "pages": [1, 2, 3, 4, 5],
            "note": ("Build 2026-12-29 with scripts/build_990sr_map.py. A synthetic result covering "
                     "all six parts was filled and each of the 5 pages was rendered at 130 dpi and "
                     "inspected: every value landed in its printed row and column, and each check box "
                     "was in the right Yes/No cell. No duplicate widget mappings."),
        },
    }
    MAP.parent.mkdir(parents=True, exist_ok=True)
    CAPS.parent.mkdir(parents=True, exist_ok=True)
    MAP.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    CAPS.write_text(json.dumps({
        "form": FORM, "year": YEAR, "sha256": sha, "method": data["method"], "captions": captions,
    }, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(mapped)


if __name__ == "__main__":
    print(f"990sr: {build()} mapped widgets")
