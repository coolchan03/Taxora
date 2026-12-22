"""Map Form 6765 (Rev. December 2024) Section G business component tables, pages 3-4, to official field names.

Usage: python3 -I scripts/build_6765_section_g_map.py <pinned f6765.pdf> data/pdf_field_maps/6765-2025.json [--reviewed]

Each table cell is read from the widget's own position in the official table: the table part and the row come from the
AcroForm field name (Table_PartI ... Row7, RowTotalFromAttachments, RowTotal, Row16, Row17), and the printed column is the
header whose centre is nearest the widget centre, provided the widget spans that centre. The row label printed at the left
of the widget must read the same row number. Any cell that fails a check is listed as refused and nothing is written for it.
Keys: p<page>:<line>.r<row> for business component rows 1-15, p<page>:<line>.att and .total for the totals rows
(for example p3:49a.r1, p4:53.total). The 2026-12-18 generator (scripts/build_field_maps.py) does not handle these tables.
"""
import json
import re
import sys
from pathlib import Path

import pypdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_field_maps as bfm  # noqa: E402  (word boxes from pdftotext, same as pages 1-2)

ROW_TOL = 4.0
# printed header text, its key label, the page and the vertical band (points from top) where the header sits, per table part
HEADERS = {
    ("PartI", 3): [("49(a)", "49a"), ("49(b)", "49b"), ("49(c)", "49c"), ("49(d)", "49d")],
    ("PartII", 3): [("49(e)", "49e"), ("49(f)", "49f")],
    ("PartIII", 4): [("50", "50"), ("51", "51"), ("52", "52"), ("53", "53")],
    ("PartIV", 4): [("54", "54"), ("55", "55"), ("56", "56")],
}
HEADER_BAND = {("PartI", 3): (80, 105), ("PartII", 3): (325, 340), ("PartIII", 4): (85, 100), ("PartIV", 4): (330, 355)}
NAME_RE = re.compile(r"Table_(Part\w+)\[0\]\.(\w+)\[0\]\.f\d_\d+\[0\]$")


def row_suffix(row):
    if row in {f"Row{n}" for n in range(1, 16)}:
        return "r" + row[3:]
    if row in ("RowTotalFromAttachments", "Row16"):
        return "att"
    if row in ("RowTotal", "Row17"):
        return "total"
    return None


def main(pdf_path, json_path, reviewed):
    reader = pypdf.PdfReader(pdf_path)
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    refused_keep = [r for r in data["refused"] if not re.match(r"p[34]:", r["line"])]
    refused = []
    new = {}
    for page_no in (3, 4):
        page = reader.pages[page_no - 1]
        height = float(page.mediabox.height)
        words = bfm.words(pdf_path, page_no)
        widgets = []
        for a in page.get("/Annots", []) or []:
            a = a.get_object()
            if a.get("/Subtype") != "/Widget" or a.get("/FT") != "/Tx" and not (a.get("/Parent") and a["/Parent"].get_object().get("/FT") == "/Tx"):
                continue
            full, node = [], a
            while node is not None:
                if node.get("/T") is not None:
                    full.append(str(node["/T"]))
                node = node.get("/Parent")
                node = node.get_object() if node is not None else None
            name = ".".join(reversed(full))
            x0, y0, x1, y1 = [float(v) for v in a["/Rect"]]
            widgets.append((name, x0, x1, height - y1, height - y0))
        for name, x0, x1, top, bot in widgets:
            m = NAME_RE.search(name)
            if not m:
                continue
            part, row = m.group(1), m.group(2)
            if (part, page_no) not in HEADERS:
                continue
            suffix = row_suffix(row)
            if suffix is None:
                refused.append({"line": f"p{page_no}:{name}", "reason": f"unrecognised row {row}"})
                continue
            cx, cy = (x0 + x1) / 2, (top + bot) / 2
            lo, hi = HEADER_BAND[(part, page_no)]
            heads = []
            for text, label in HEADERS[(part, page_no)]:
                hits = [w for w in words if w[0] == text and lo <= w[2] <= hi]
                if len(hits) != 1:
                    raise SystemExit(f"header {text} on page {page_no} found {len(hits)} times")
                heads.append((label, (hits[0][1] + hits[0][3]) / 2))
            label, hx = min(heads, key=lambda h: abs(h[1] - cx))
            if not (x0 <= hx <= x1):
                refused.append({"line": f"p{page_no}:{label}.{suffix}", "reason": "widget does not span its column header"})
                continue
            if suffix.startswith("r"):
                n = int(suffix[1:])
                row_nums = [w for w in words if w[0] == str(n) and w[1] < 70 and abs((w[2] + w[4]) / 2 - cy) <= ROW_TOL]
                if len(row_nums) != 1:
                    refused.append({"line": f"p{page_no}:{label}.{suffix}", "reason": "row number label does not match"})
                    continue
            key = f"p{page_no}:{label}.{suffix}"
            if key in new:
                refused.append({"line": key, "reason": "two widgets claim this cell"})
                continue
            new[key] = name
    for key in list(new):
        if sum(1 for v in new.values() if v == new[key]) != 1:
            raise SystemExit(f"field {new[key]} mapped twice")
    if len(new) != 209 or refused:
        raise SystemExit(f"expected 209 cells and no refusals, got {len(new)} and {refused}")
    data["mapped"] = {k: v for k, v in data["mapped"].items() if not k.startswith(("p3:", "p4:"))}
    data["mapped"].update(new)
    data["refused"] = sorted(refused_keep, key=lambda r: r["line"])
    if reviewed:
        data["review"]["pages"] = [1, 2, 3, 4]
        data["review"]["note"] = (data["review"].get("note", "").split(" Pages 3 and 4")[0]
                                  + " Pages 3-4 (Section G business component tables, lines 49(a)-56): 209 cells mapped by"
                                  " scripts/build_6765_section_g_map.py from the widget table positions and rendered at 110 dpi and inspected.")
    Path(json_path).write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(f"mapped {len(new)} Section G cells")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--reviewed" in sys.argv)
