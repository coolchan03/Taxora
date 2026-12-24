"""Add check box keys to an existing generated map (Form 8949 and the two Schedule K-1 maps).

Usage: python3 -I scripts/add_checkbox_keys.py   (edits data/pdf_field_maps/{8949,1065sk1,1120ssk}-2025.json in place)
Keys are p<page>:box.<name>; the value written is the fully qualified widget name from the map's own inventory. A key is added
only when its widget is in the inventory as a /Btn; the layout was read from the printed labels and widget rectangles.
"""
import json
from pathlib import Path

BOXES = {
    "8949": {
        1: {"box.A": "c1_1[0]", "box.B": "c1_1[1]", "box.C": "c1_1[2]", "box.G": "c1_1[3]", "box.H": "c1_1[4]", "box.I": "c1_1[5]"},
        2: {"box.D": "c2_1[0]", "box.E": "c2_1[1]", "box.F": "c2_1[2]", "box.J": "c2_1[3]", "box.K": "c2_1[4]", "box.L": "c2_1[5]"},
    },
    "1065sk1": {1: {
        "final": "c1_1[0]", "amended": "c1_2[0]", "D.ptp": "c1_3[0]", "G.general": "c1_4[0]", "G.limited": "c1_4[1]",
        "H1.domestic": "c1_5[0]", "H1.foreign": "c1_5[1]", "H2.de": "c1_6[0]", "I2": "c1_7[0]", "J.sale": "c1_8[0]",
        "J.exchange": "c1_8[1]", "K2": "c1_9[0]", "K3": "c1_10[0]", "M.yes": "c1_11[0]", "M.no": "c1_11[1]",
        "16": "c1_12[0]", "22": "c1_13[0]", "23": "c1_14[0]"}},
    "1120ssk": {1: {"final": "c1_01[0]", "amended": "c1_02[0]", "14": "c1_03[0]", "18": "c1_04[0]", "19": "c1_05[0]"}},
}
root = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps"
for form, pages in BOXES.items():
    path = root / f"{form}-2025.json"
    data = json.loads(path.read_text())
    full = {(i["page"], i["field"].rsplit(".", 1)[1]): i for i in data["inventory"]}
    for page, keys in pages.items():
        for key, leaf in keys.items():
            item = full[(page, leaf)]
            assert item.get("type") == "/Btn", (form, leaf, item.get("type"))
            data["mapped"][f"p{page}:{key}"] = item["field"]
    path.write_text(json.dumps(data, indent=2, sort_keys=True))
    print(form, len(data["mapped"]))
