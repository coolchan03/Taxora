"""Map every unmapped text widget in a page region (Schedule M-1 / M-2) with a positional key and a printed-words caption.

Usage: python3 -I scripts/add_region_fields.py <pdf> <page> <prefix> <top_y> <bottom_y> <map json in> <out map json> <captions json>
Key p<page>:<prefix><n>, n counting the region's unmapped text widgets in reading order (rows top to bottom, left to right). The caption is
the printed words on the same row between the previous widget (or the left margin) and this widget, e.g. "Depreciation $" or "Net income
(loss) per books"; a widget with no printed words gets "Itemize or amount, row n". Captions are advisory; the official PDF governs.
"""
import json
import sys

import pypdf

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from build_field_maps import words  # noqa: E402

pdf, page, prefix, top, bottom, src, out, capfile = sys.argv[1:9]
page, top, bottom = int(page), float(top), float(bottom)
d = json.load(open(src))
caps = json.load(open(capfile)) if __import__("os").path.exists(capfile) else {"captions": {}}
pg = pypdf.PdfReader(pdf).pages[page - 1]
h = float(pg.mediabox.height)
used = {v.split("#")[0] for v in d["mapped"].values()}
ws = words(pdf, page)
wid = []
for a in pg.get("/Annots", []):
    a = a.get_object()
    if a.get("/Subtype") != "/Widget" or a.get("/FT") != "/Tx":
        continue
    x0, y0, x1, y1 = (float(v) for v in a["/Rect"])
    parts, node = [], a
    while node is not None:
        node = node.get_object()
        if node.get("/T") is not None:
            parts.append(str(node["/T"]))
        node = node.get("/Parent")
    wid.append((h - y1, x0, x1, h - y0, ".".join(reversed(parts))))
region = sorted((w for w in wid if top <= w[0] <= bottom and w[4] not in used), key=lambda w: (round(w[0] / 6), w[1]))
import re as _re
start = 1 + max([int(k.split(":w")[1]) for k in d["mapped"] if _re.fullmatch(rf"p{page}:w\d+", k)] or [0]) if prefix == "w" else 1
for n, (t, x0, x1, b, name) in enumerate(region, start):
    mid = (t + b) / 2
    left = max([w[2] for w in wid if w[2] <= x0 + 1 and abs((w[0] + w[3]) / 2 - mid) < 5] or [0])
    row = [w for w in sorted(ws, key=lambda w: w[1]) if abs((w[2] + w[4]) / 2 - mid) < 5 and left - 1 <= w[1] and w[3] <= x0 + 2]
    if not row:      # nothing to the left: the label printed just above the box (names, addresses, SSNs)
        above = [w for w in sorted(ws, key=lambda w: (round(w[2] / 3), w[1])) if t - 16 <= w[4] <= t + 1 and w[3] >= x0 - 4 and w[1] <= x1]
        row = above[-9:]
    text = " ".join(w[0] for w in row[-9:])
    text = " ".join(text.replace(". .", "").replace(" .", "").split()).strip(" .")
    key = f"p{page}:{prefix}{n}"
    d["mapped"][key] = name
    label = {"w": f"Page {page} field {n}"}.get(prefix, f"{prefix.upper().rstrip('_')} item {n}")
    caps["captions"][key] = f"{label}: {text}" if text else (f"{label}: itemize or amount" if prefix != "w" else f"{label} (see the printed form)")
d["refused"] = [r for r in d.get("refused", []) if r.get("field") not in {w[4] for w in region}]
json.dump(d, open(out, "w"), indent=2, sort_keys=True)
json.dump(caps, open(capfile, "w"), indent=2, sort_keys=True)
print(len(region), "fields")
