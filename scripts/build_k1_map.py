"""Write the Schedule K-1 (Form 1065) 2025 field map by box.

Usage: python3 -I scripts/build_k1_map.py <existing 1065sk1 map json> <out json>
Boxes are keyed p1:<box> for single amounts and p1:<box>.<row>.code / p1:<box>.<row>.amount for code rows; Part I-III
header fields use their printed letter (p1:A, p1:E ...). Layout read from the widget rectangles of the pinned PDF.
Check boxes are not mapped (text fields only).
"""
import json
import sys

src, out = sys.argv[1:3]
d = json.load(open(src))
full = {f["field"].rsplit(".", 1)[1]: f["field"] for f in d["inventory"]}


def f(leaf):
    return full[leaf + "[0]"] if leaf + "[0]" in full else full[leaf]


single = ["1", "2", "3", "4a", "4b", "4c", "5", "6a", "6b", "6c", "7", "8", "9a", "9b", "9c", "10"]
m = {}
for i, box in enumerate(single):
    m[f"p1:{box}"] = f(f"f1_{34 + i}")
m["p1:12"] = f("f1_54")
m["p1:21"] = f("f1_66")
coded = {
    "11": [("f1_50", "f1_51"), ("f1_52", "f1_53")],
    "13": [("Line13", "f1_55"), ("f1_56", "f1_57"), ("f1_58", "f1_59")],
    "14": [("Line14", "f1_60"), ("f1_61", "f1_62")],
    "15": [("Line15", "f1_63"), ("f1_64", "f1_65")],
    "17": [("Line17", "f1_79"), ("f1_80", "f1_81"), ("f1_82", "f1_83")],
    "18": [("Line18", "f1_84"), ("f1_85", "f1_86"), ("f1_87", "f1_88")],
    "19": [("Line19", "f1_89"), ("f1_90", "f1_91")],
    "20": [("Line20", "f1_92"), ("f1_93", "f1_94"), ("f1_95", "f1_96"), ("f1_97", "f1_98")],
}
for box, rows in coded.items():
    for n, (c, a) in enumerate(rows, 1):
        m[f"p1:{box}.{n}.code"] = f(c)
        m[f"p1:{box}.{n}.amount"] = f(a)
header = {"A": "f1_6", "B": "f1_7", "C": "f1_8", "E": "f1_9", "F": "f1_10", "H2.tin": "f1_11", "H2.name": "f1_12",
          "I1": "f1_13", "J.profit.begin": "f1_14", "J.profit.end": "f1_15", "J.loss.begin": "f1_16",
          "J.loss.end": "f1_17", "J.capital.begin": "f1_18", "J.capital.end": "f1_19",
          "K1.nonrecourse.begin": "f1_20", "K1.nonrecourse.end": "f1_21", "K1.qualified.begin": "f1_22",
          "K1.qualified.end": "f1_23", "K1.recourse.begin": "f1_24", "K1.recourse.end": "f1_25",
          "L.beginning": "f1_26", "L.contributed": "f1_27", "L.net_income": "f1_28", "L.other": "f1_29",
          "L.withdrawals": "f1_30", "L.ending": "f1_31", "N.beginning": "f1_32", "N.ending": "f1_33"}
for k, leaf in header.items():
    m[f"p1:{k}"] = f(leaf)
d["mapped"] = m
used = set(m.values())
d["refused"] = [r for r in d["refused"] if r.get("field") not in used]
d["review"] = {"status": "geometry_only", "note": "built by scripts/build_k1_map.py; not yet visually inspected"}
d["method"] = "scripts/build_k1_map.py (box layout from widget rectangles)"
json.dump(d, open(out, "w"), indent=2, sort_keys=True)
print(len(m), "mapped")
