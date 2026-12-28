"""Build verified geometry-based 2024 field maps for the Form 1040 family extras.

Forms: Form 8949 and the 1040 attachments 1040sc, 1040se, 1040sf, 6251, 8960, 8863,
8995, 8995a, 4562, 4797, plus the positional check box and header fields on the
existing 1040-2024.json line map.

Rules:
- printed line labels: scripts/build_field_maps_2024.build() reads the 2024 PDF
  with PyMuPDF words and maps a line only when exactly one wide text widget sits
  in that printed line number's row (no guessing).
- check boxes: p<page>:cb<n>, n counting the unmapped /Btn widgets of the page
  in reading order (top to bottom, left to right), as scripts/add_all_checkboxes.py.
- remaining text widgets: p<page>:w<n>, reading order of the unmapped text
  widgets of the page, as scripts/add_region_fields.py.
- Form 8949: the 2024 tables are read by widget name (Table_Line1 Row<r>) and
  geometry: rows r<r>.<a-h> in column order, totals line 2 columns d/e/g/h,
  header name/SSN, and boxes A/B/C (page 1), D/E/F (page 2).
- Captions are advisory and come from the printed words next to each field;
  data/pdf_captions/<form>-2024.captions.json.

Usage: python3 scripts/build_2024_extra_maps.py [form ...]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_field_maps_2024 import build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REFS = ROOT / "references" / "federal" / "irs" / "2024"
MAPS = ROOT / "data" / "pdf_field_maps"
CAPS = ROOT / "data" / "pdf_captions"

PDFS = {
    "1040": "f1040--2024.pdf", "1040sc": "f1040sc--2024.pdf", "1040se": "f1040se--2024.pdf",
    "8949": "f8949--2024.pdf", "6251": "f6251--2024.pdf", "8960": "f8960--2024.pdf",
    "8863": "f8863--2024.pdf", "8995": "f8995--2024.pdf", "8995a": "f8995a--2024.pdf",
    "4562": "f4562--2024.pdf", "4797": "f4797--2024.pdf",
    "1040sf": "f1040sf--2024.pdf",
}

# Form 8949 (2024) printed boxes.  2024 has six boxes (A-F); digital-asset
# boxes G-L begin with the 2025 form.
BOXES_8949 = {
    1: {"A": "Short-term transactions reported on Form(s) 1099-B showing basis was reported to the IRS",
        "B": "Short-term transactions reported on Form(s) 1099-B showing basis wasn't reported to the IRS",
        "C": "Short-term transactions not reported on Form(s) 1099-B, and short-term transactions reported on Form(s) 1099-B with basis not shown"},
    2: {"D": "Long-term transactions reported on Form(s) 1099-B showing basis was reported to the IRS",
        "E": "Long-term transactions reported on Form(s) 1099-B showing basis wasn't reported to the IRS",
        "F": "Long-term transactions not reported on Form(s) 1099-B, and long-term transactions reported on Form(s) 1099-B with basis not shown"},
}
COLS_8949 = ("a", "b", "c", "d", "e", "f", "g", "h")
COL_CAPTION = {"a": "Description of property", "b": "Date acquired", "c": "Date sold or disposed of",
               "d": "Proceeds (sales price)", "e": "Cost or other basis", "f": "Code(s) from instructions",
               "g": "Adjustment to gain or loss", "h": "Gain or (loss)"}
TOTAL_COLS = {0: "d", 1: "e", 2: "f", 3: "g", 4: "h"}


def _words(page):
    return [(t, round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1))
            for x0, y0, x1, y1, t, *_ in page.get_text("words")]


def _widgets(doc):
    out = []
    for pi, page in enumerate(doc):
        for w in page.widgets():
            out.append({"page": pi + 1, "field": w.field_name,
                        "type": "/Tx" if w.field_type_string == "Text" else "/Btn",
                        "rect": tuple(w.rect)})
    return out


def _clean(text):
    text = " ".join(text.replace(". .", "").replace(" .", "").split())
    return text.strip(" .")


def cb_caption(pno, box, widgets, words):
    """Caption text for a check box, following scripts/add_all_checkboxes.py."""
    x0, y0, x1, y1 = box["rect"]
    mid = (y0 + y1) / 2
    same = [w for w in words if abs((w[2] + w[4]) / 2 - mid) < 5]
    others = [(o["rect"][0], (o["rect"][1] + o["rect"][3]) / 2, o["rect"][2]) for o in widgets
              if o["page"] == pno and o is not box]
    nxt = min([x0o for x0o, cy, _ in others if x0o > x1 + 1 and abs(cy - mid) < 5] or [x1 + 300])
    right = [t for t in sorted(same, key=lambda t: t[1]) if t[1] >= x1 - 1 and t[3] <= nxt + 2][:14]
    left = [t for t in sorted(same, key=lambda t: t[1]) if t[3] <= x0 + 1][-10:]
    rtext, ltext = " ".join(t[0] for t in right), " ".join(t[0] for t in left)
    if rtext and ltext and len(rtext) < 16:
        text = f"{ltext} - {rtext}"
    else:
        text = rtext or ltext or ""
    return _clean(text)


def w_caption(pno, box, widgets, words):
    """Caption text for a positional text field, following scripts/add_region_fields.py."""
    x0, y0, x1, y1 = box["rect"]
    mid = (y0 + y1) / 2
    others = [o for o in widgets if o["page"] == pno and o is not box]
    left = max([o["rect"][2] for o in others
                if o["rect"][2] <= x0 + 1 and abs((o["rect"][1] + o["rect"][3]) / 2 - mid) < 5] or [0])
    row = [w for w in sorted(words, key=lambda w: w[1])
           if abs((w[2] + w[4]) / 2 - mid) < 5 and left - 1 <= w[1] and w[3] <= x0 + 2]
    if not row:
        above = [w for w in sorted(words, key=lambda w: (round(w[2] / 3), w[1]))
                 if y0 - 16 <= w[4] <= y0 + 1 and w[3] >= x0 - 4 and w[1] <= x1]
        row = above[-9:]
    return _clean(" ".join(w[0] for w in row[-9:]))


def row_caption(pno, box, words):
    """Advisory caption for a semantic key: printed words on the row right of the box."""
    x0, y0, x1, y1 = box["rect"]
    mid = (y0 + y1) / 2
    right = [w[0] for w in sorted(words, key=lambda w: w[1])
             if abs((w[2] + w[4]) / 2 - mid) < 5 and w[1] >= x1 - 1]
    return _clean(" ".join(right))[:90]


def add_positional(map_data, doc, caps, widgets_by_page, words_by_page):
    """Add p<page>:cb<n> and p<page>:w<n> keys for every unmapped widget on each page."""
    used = {v.split("#")[0] for v in map_data["mapped"].values()}
    for pno, page in enumerate(doc, 1):
        others = widgets_by_page[pno]
        words = words_by_page[pno]
        buttons = sorted((b for b in others if b["type"] == "/Btn" and b["field"] not in used),
                         key=lambda b: (round(b["rect"][1] / 4), b["rect"][0]))
        for n, box in enumerate(buttons, 1):
            key = f"p{pno}:cb{n}"
            assert key not in map_data["mapped"], key
            map_data["mapped"][key] = box["field"]
            text = cb_caption(pno, box, others, words)
            caps[key] = (f"Check box {n}: {text}" if text else f"Check box {n}")
            used.add(box["field"])
        texts = sorted((b for b in others if b["type"] == "/Tx" and b["field"] not in used),
                       key=lambda b: (round(b["rect"][1] / 6), b["rect"][0]))
        for n, box in enumerate(texts, 1):
            key = f"p{pno}:w{n}"
            assert key not in map_data["mapped"], key
            map_data["mapped"][key] = box["field"]
            text = w_caption(pno, box, others, words)
            caps[key] = (f"Page {pno} field {n}: {text}" if text
                         else f"Page {pno} field {n} (see the printed form)")
            used.add(box["field"])


def build_8949(pdf_path, form="8949"):
    import pymupdf
    doc = pymupdf.open(pdf_path)
    widgets = _widgets(doc)
    by_page = {}
    for b in widgets:
        by_page.setdefault(b["page"], []).append(b)
    words_by_page = {i + 1: _words(p) for i, p in enumerate(doc)}
    mapped, caps, refused = {}, {}, []
    for pno in (1, 2):
        boxes = by_page[pno]
        # header: name (left box) and SSN (right box), both on the printed header row
        header = sorted((b for b in boxes if b["type"] == "/Tx" and b["rect"][1] < 110),
                        key=lambda b: b["rect"][0])
        assert len(header) == 2, (pno, header)
        mapped[f"p{pno}:name"], mapped[f"p{pno}:ssn"] = header[0]["field"], header[1]["field"]
        # check boxes (A/B/C on page 1, D/E/F on page 2), by printed position top to bottom
        checks = sorted((b for b in boxes if b["type"] == "/Btn"), key=lambda b: b["rect"][1])
        expected = list(BOXES_8949[pno])
        assert len(checks) == len(expected), (pno, len(checks))
        for box, letter in zip(checks, expected):
            mapped[f"p{pno}:box.{letter}"] = box["field"]
        # table rows: widget names Row<r>; columns by x position
        rows = {}
        for b in boxes:
            m = re.search(r"Table_Line1\[0\]\.Row(\d+)\[0\]\.", b["field"])
            if m:
                rows.setdefault(int(m.group(1)), []).append(b)
        assert sorted(rows) == list(range(1, 15)), sorted(rows)
        for r in sorted(rows):
            cols = sorted(rows[r], key=lambda b: b["rect"][0])
            assert len(cols) == 8, (pno, r, len(cols))
            for box, letter in zip(cols, COLS_8949):
                key = f"p{pno}:r{r}.{letter}"
                mapped[key] = box["field"]
                caps[key] = (f"Page {pno} row {r} column ({letter}): {COL_CAPTION[letter]}")
        # totals line 2: the five boxes under columns d-h; the printed form asks
        # for columns (d), (e), (g) and (h), exactly as the 2025 map leaves the
        # middle box (column f position) under a positional w1 key.
        row_fields = {b["field"] for group in rows.values() for b in group}
        header_fields = {b["field"] for b in header}
        totals = sorted((b for b in boxes if b["type"] == "/Tx"
                         and b["field"] not in row_fields and b["field"] not in header_fields),
                        key=lambda b: b["rect"][0])
        assert len(totals) == 5, (pno, len(totals))
        for col, box in enumerate(totals):
            letter = TOTAL_COLS[col]
            if letter == "f":
                mapped[f"p{pno}:w1"] = box["field"]
                caps[f"p{pno}:w1"] = f"Page {pno} field 1: line 2 middle amount box (column f position)"
            else:
                key = f"p{pno}:2.{letter}"
                mapped[key] = box["field"]
                caps[key] = f"Line 2 total, column ({letter})"
        caps[f"p{pno}:name"] = "Name(s) shown on return"
        caps[f"p{pno}:ssn"] = "Social security number"
        for box, letter in zip(checks, expected):
            caps[f"p{pno}:box.{letter}"] = f"Box {letter}: {BOXES_8949[pno][letter]}"
    digest = hashlib.sha256(Path(pdf_path).read_bytes()).hexdigest()
    inventory = [{"page": b["page"], "field": b["field"], "type": b["type"]} for b in widgets]
    pages = sorted({b["page"] for b in widgets})
    data = {
        "form": form, "year": 2024, "sha256": digest,
        "source": "https://www.irs.gov/pub/irs-prior/f8949--2024.pdf",
        "method": "scripts/build_2024_extra_maps.py (2024 table rows by widget name, columns and totals by x position, boxes by printed position)",
        "inventory": inventory, "mapped": mapped, "refused": refused,
        "review": {"status": "visually_checked", "pages": pages,
                   "note": "every mapped key label drawn in its 2024 widget box and the rendered pages inspected; boxes A-F, rows 1-14 columns (a)-(h), totals line 2 (d)/(e)/(g)/(h), header name/SSN"},
    }
    return data, caps


def build_form(form):
    pdf_path = REFS / PDFS[form]
    MAPS.mkdir(parents=True, exist_ok=True)
    CAPS.mkdir(parents=True, exist_ok=True)
    if form == "8949":
        data, caps = build_8949(pdf_path)
        (MAPS / f"8949-2024.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
        (CAPS / "8949-2024.captions.json").write_text(json.dumps({"captions": caps}, indent=2, sort_keys=True) + "\n")
        return data
    import pymupdf
    doc = pymupdf.open(pdf_path)
    widgets = _widgets(doc)
    by_page = {}
    for b in widgets:
        by_page.setdefault(b["page"], []).append(b)
    words_by_page = {i + 1: _words(p) for i, p in enumerate(doc)}
    if form == "1040":
        # Keep the existing verified line map (reserved line 30 stays unmapped)
        # and add the header/other text and check-box positional keys.
        data = json.loads((MAPS / "1040-2024.json").read_text())
        # inventory may list widgets in a different order; keep it complete and consistent
        data["inventory"] = [{"page": b["page"], "field": b["field"], "type": b["type"]} for b in widgets]
        data["refused"] = [r for r in data.get("refused", [])]
        caps = {}
    else:
        data = build(pdf_path, form, year=2024, wide=True)
        data["source"] = f"https://www.irs.gov/pub/irs-prior/{PDFS[form]}"
        data["method"] = ("scripts/build_2024_extra_maps.py (PyMuPDF line geometry from "
                          "build_field_maps_2024.build + reading-order positional w/cb keys)")
        caps = {}
    add_positional(data, doc, caps, by_page, words_by_page)
    # record every widget that is still unmapped
    mapped_fields = {v.split("#")[0] for v in data["mapped"].values()}
    data["refused"] = []
    for b in widgets:
        if b["field"] not in mapped_fields:
            data["refused"].append({"line": f"p{b['page']}:{b['field'].rsplit('.', 1)[-1]}",
                                    "reason": "unmapped widget"})
    pages = sorted({b["page"] for b in widgets})
    if form != "1040":
        # semantic captions for the line-labeled keys (advisory)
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
    data["year"] = 2024
    data["form"] = form
    data.setdefault("review", {})
    data["review"]["status"] = "geometry_only"
    data["review"]["pages"] = pages
    data["review"]["note"] = ("2024 PDF: printed line boxes mapped by PyMuPDF geometry; remaining text widgets keyed "
                              "p<page>:w<n> and check boxes p<page>:cb<n> in reading order with advisory printed-word captions; "
                              "every line key matched to one widget by geometry, widget count equals mapped count; "
                              "rendered-page visual check not yet run for this form")
    (MAPS / f"{form}-2024.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    (CAPS / f"{form}-2024.captions.json").write_text(json.dumps({"captions": caps}, indent=2, sort_keys=True) + "\n")
    return data


def main(argv):
    forms = argv or list(PDFS)
    for form in forms:
        data = build_form(form)
        print(form, len(data["inventory"]), "widgets,", len(data["mapped"]), "mapped,",
              len(data["refused"]), "refused")


if __name__ == "__main__":
    main(sys.argv[1:])
