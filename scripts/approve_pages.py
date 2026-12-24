"""Record the visual check of a drafted map, after its renders were looked at.

Usage: python3 scripts/approve_pages.py <form> <pages, e.g. 1,2> <note> [--text p1:3,p1:4] [--drop p1:5]
--rename gives a positional key its printed line number once the render shows which it is.
--text lists numbered lines whose box holds text or a count, not money; --drop removes keys that sit in the wrong box.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
form, pages, note = sys.argv[1:4]
options = dict(zip(sys.argv[4::2], sys.argv[5::2]))
path = ROOT / "data" / "pdf_field_maps" / f"{form}-2025.json"
data = json.loads(path.read_text())
for key in filter(None, options.get("--drop", "").split(",")):
    del data["mapped"][key]
for pair in filter(None, options.get("--rename", "").split(",")):     # p1:w4=p1:4
    old, new = pair.split("=")
    assert new not in data["mapped"], new
    data["mapped"][new] = data["mapped"].pop(old)
    cap = ROOT / "data" / "pdf_captions" / f"{form}-2025.captions.json"
    caps = json.loads(cap.read_text(encoding="utf-8"))
    if old in caps["captions"]:
        caps["captions"][new] = caps["captions"].pop(old).split(": ", 1)[-1]
    cap.write_text(json.dumps(caps, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
text = sorted(filter(None, options.get("--text", "").split(",")))
assert all(k in data["mapped"] for k in text), text
data["text_lines"] = text
data["review"] = {"status": "visually_checked", "pages": [int(p) for p in pages.split(",")], "note": note}
path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
