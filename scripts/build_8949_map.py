"""Write the Form 8949 (2025) field map: transaction rows r1..r11 with columns a-h on each of the two pages.

Usage: python3 -I scripts/build_8949_map.py <8949 pdf> <existing 8949 map json> <out json>
Keys: p<page>:r<row>.<col> for the 11 rows (description (a) sits on the first line of each row, columns (b)-(h) on the
second); p<page>:2.d|e|g|h for the line 2 totals (line 2 on both pages); p<page>:name and p<page>:ssn for the header. Column (f)
of the totals row is not a total field and is not mapped. Check boxes (A-I) are not mapped.
"""
import json
import sys

import pypdf

pdf, src, out = sys.argv[1:4]
d = json.load(open(src))
reader = pypdf.PdfReader(pdf)
m = {}
full = {(i["page"], i["field"].rsplit(".", 1)[1]): i["field"] for i in d["inventory"]}
for pno, page in enumerate(reader.pages, 1):
    h = float(page.mediabox.height)
    ws = []
    for a in page["/Annots"]:
        a = a.get_object()
        if a.get("/Subtype") != "/Widget" or a.get("/FT") != "/Tx":
            continue
        x0, y0, x1, y1 = (float(v) for v in a["/Rect"])
        ws.append((round(h - y1), round(x0), round(x1), a["/T"]))
    ws.sort()
    head = [w for w in ws if w[0] < 150]
    body = [w for w in ws if w[0] >= 150]
    # rows: description widget is the 36-172 one; the next seven on the following line are (b)-(h)
    desc = [w for w in body if w[1] == 36 and w[2] in (172, 173)]
    totals = [w for w in body if w[0] > max(x[0] for x in desc) + 12]
    prefix = f"p{pno}:"
    m[prefix + "name"], m[prefix + "ssn"] = (full[(pno, str(w[3]))] for w in head[:2])
    for n, dw in enumerate(desc, 1):
        m[f"{prefix}r{n}.a"] = full[(pno, str(dw[3]))]
        line = sorted(w for w in body if w[0] == dw[0] + 12)
        assert len(line) == 7, (pno, n, len(line))
        for col, w in zip("bcdefgh", line):
            m[f"{prefix}r{n}.{col}"] = full[(pno, str(w[3]))]
    totals.sort(key=lambda w: w[1])
    assert len(totals) == 5, (pno, len(totals))
    for col, w in zip("degh", [totals[0], totals[1], totals[3], totals[4]]):
        m[f"{prefix}2.{col}"] = full[(pno, str(w[3]))]
inv = {i["field"] for i in d["inventory"]}
miss = [v for v in m.values() if v not in inv]
assert not miss, miss[:3]
d["mapped"] = m
d["refused"] = [r for r in d.get("refused", []) if r.get("field") not in set(m.values())]
d["review"] = {"status": "geometry_only", "note": "built by scripts/build_8949_map.py; not yet visually inspected"}
d["method"] = "scripts/build_8949_map.py (row grid from widget rectangles)"
json.dump(d, open(out, "w"), indent=2, sort_keys=True)
print(len(m), "mapped")
