"""Map a four-column grid (Schedule L balance sheet) into a generated field map.

Usage: python3 -I scripts/build_grid_map.py <form> <pdf> <page> <prefix> <top_y> <bottom_y> <map json in> <out json>
Widgets between top_y and bottom_y (PDF top-origin points) are keyed p<page>:<prefix><line>.<col>, e.g. L2a.a or L15.d. The line id is the
printed line number found at the left margin on the same row (a bare letter continues the previous number: "2a", then "b" -> "2b");
col is a-d by the nearest printed (a)-(d) header. Rows with no printed line id are refused (the script stops) so nothing is guessed.
"""
import json
import re
import sys

import pypdf

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from build_field_maps import words  # noqa: E402

form, pdf, page, prefix, top, bottom, src, out = sys.argv[1:9]
page, top, bottom = int(page), float(top), float(bottom)
d = json.load(open(src))
reader = pypdf.PdfReader(pdf)
pg = reader.pages[page - 1]
h = float(pg.mediabox.height)
ws = words(pdf, page)
hdr = {t[0].strip("()"): (t[1] + t[3]) / 2 for t in ws if t[0] in ("(a)", "(b)", "(c)", "(d)") and top - 5 <= t[2] < top + 40}
assert set(hdr) == set("abcd"), hdr
full = {i["field"].rsplit(".", 1)[1]: i["field"] for i in d["inventory"] if i["page"] == page}
labels = sorted((((t[2] + t[4]) / 2), t[0]) for t in ws if ((t[1] < 70 and re.fullmatch(r"\d{1,2}[a-e]?|[a-e]", t[0])) or (t[1] < 135 and re.fullmatch(r"[a-e]", t[0]))) and top <= t[2] <= bottom)
rows = {}
for a in pg["/Annots"]:
    a = a.get_object()
    if a.get("/Subtype") != "/Widget" or a.get("/FT") != "/Tx":
        continue
    x0, y0, x1, y1 = (float(v) for v in a["/Rect"])
    t = h - y1
    if top <= t <= bottom and x0 >= min(hdr.values()) - 60:
        rows.setdefault(round(t), []).append((x0, x1, str(a["/T"])))
mapped, number = {}, ""
for y in sorted(rows):
    mid = y + 6
    near = [(abs(m - mid), s) for m, s in labels if abs(m - mid) < 6]
    assert near, f"row at {y} has no printed line id"
    letters = [x for x in near if re.fullmatch(r"[a-e]", x[1])]
    digits = [x for x in near if re.fullmatch(r"\d+[a-e]?", x[1])]
    if digits and not any(re.fullmatch(r"\d+[a-e]", x[1]) for x in digits):
        number = re.match(r"\d+", min(digits)[1]).group()   # "22 ... a Preferred stock": the digit starts a new number, the letter is the sub-line
    if letters:
        line = number + min(letters)[1]
    else:
        s = min(near)[1]
        number = re.match(r"\d+", s).group()
        line = s
    for x0, x1, leaf in rows[y]:
        c = min(hdr, key=lambda k: abs(hdr[k] - (x0 + x1) / 2))
        mapped[f"p{page}:{prefix}{line}.{c}"] = full[leaf]
assert len(set(mapped.values())) == len(mapped)
d["mapped"].update(mapped)
d["refused"] = [r for r in d.get("refused", []) if r.get("field") not in set(mapped.values())]
json.dump(d, open(out, "w"), indent=2, sort_keys=True)
print(len(mapped), "grid fields;", sorted({k.split(":")[1].split(".")[0] for k in mapped})[:50])
