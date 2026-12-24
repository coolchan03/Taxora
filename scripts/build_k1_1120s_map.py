"""Write the Schedule K-1 (Form 1120-S) 2025 field map by box (same key scheme as scripts/build_k1_map.py).

Usage: python3 -I scripts/build_k1_1120s_map.py <existing 1120ssk map json> <out json>
Layout read from the widget rectangles and printed box numbers of the pinned PDF. Check boxes are not mapped.
"""
import json
import sys

src, out = sys.argv[1:3]
d = json.load(open(src))
full = {f["field"].rsplit(".", 1)[1]: f["field"] for f in d["inventory"]}


def f(n):
    return full[f"f1_{n:02d}[0]"] if f"f1_{n:02d}[0]" in full else full[f"f1_{n}[0]"]


m = {}
for i, box in enumerate(["1", "2", "3", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9"]):
    m[f"p1:{box}"] = f(21 + i)
m["p1:11"] = f(43)


def rows(box, first, count, code_first):
    for r in range(count):
        c, a = first + 2 * r, first + 2 * r + 1
        m[f"p1:{box}.{r + 1}.code"] = f(c)
        m[f"p1:{box}.{r + 1}.amount"] = f(a)


rows("10", 33, 5, True)      # left code (310-331) + amount (331-445)
rows("12", 44, 8, True)
rows("13", 60, 5, True)      # right code (446-468) + amount (468-575)
rows("15", 70, 5, True)
rows("16", 80, 5, True)
rows("17", 90, 10, True)
for k, n in {"A": 6, "B": 7, "C": 8, "D.begin": 9, "D.end": 10, "E": 11, "F1": 12, "F2.tin": 13, "F2.name": 14,
             "F3": 15, "G": 16, "H.begin": 17, "H.end": 18, "I.begin": 19, "I.end": 20}.items():
    m[f"p1:{k}"] = f(n)
d["mapped"] = m
used = set(m.values())
d["refused"] = [r for r in d["refused"] if r.get("field") not in used]
d["review"] = {"status": "geometry_only", "note": "built by scripts/build_k1_1120s_map.py; not yet visually inspected"}
d["method"] = "scripts/build_k1_1120s_map.py (box layout from widget rectangles)"
json.dump(d, open(out, "w"), indent=2, sort_keys=True)
print(len(m), "mapped")
