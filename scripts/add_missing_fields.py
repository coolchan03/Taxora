"""Key every text widget still unmapped on the visually checked pages of every generated map (names, SSNs, addresses, codes, table cells).

Usage: python3 -I scripts/add_missing_fields.py <pdf dir>
Runs add_region_fields.py (prefix w) over each checked page, so a printed form can fill every box. Existing keys are untouched; new keys
continue the page's p<page>:w<n> numbering.
"""
import glob
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent / "data"
pdfdir = Path(sys.argv[1])
for path in sorted(glob.glob(str(root / "pdf_field_maps" / "*.json"))):
    d = json.load(open(path))
    if d["review"]["status"] != "visually_checked":
        continue
    used = {v.split("#")[0] for v in d["mapped"].values()}
    pages = sorted({i["page"] for i in d["inventory"] if i["type"] == "/Tx" and i["field"] not in used and i["page"] in d["review"]["pages"]})
    for page in pages:
        pdf = pdfdir / f"f{d['form']}--2025.pdf"
        subprocess.run([sys.executable, "-I", str(Path(__file__).parent / "add_region_fields.py"), str(pdf), str(page), "w", "0", "2000", path, path,
                        str(root / "pdf_captions" / f"{d['form']}-2025.captions.json")], check=True, stdout=subprocess.DEVNULL)
    if pages:
        print(d["form"], pages)
