"""Map every remaining check box on the visually checked pages of the generated maps, with a caption read from the printed text.

Usage: python3 -I scripts/add_all_checkboxes.py <pdf dir>   (edits data/pdf_field_maps/*.json and data/pdf_captions/*.captions.json)
A check box gets the key p<page>:cb<n>, n counting the unmapped /Btn widgets of that page in reading order (top to bottom, left to
right). Its caption is the printed words on the same row to the right of the box, up to the next widget; failing that the words to the
left; failing that "Check box n". Captions are advisory (the official PDF governs). Run build_checkbox_review.py-style renders to check.
"""
import json
import sys
from pathlib import Path

import pypdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_field_maps import words  # noqa: E402

pdfdir = Path(sys.argv[1])
root = Path(__file__).resolve().parent.parent / "data"
for path in sorted((root / "pdf_field_maps").glob("*.json")):
    data = json.loads(path.read_text())
    form, pages = data["form"], data["review"].get("pages", [])
    pdf = pdfdir / f"f{form}--2025.pdf"
    if not pdf.exists():
        print("skip (no pdf)", form)
        continue
    reader = pypdf.PdfReader(str(pdf))
    used = {v.split("#")[0] for v in data["mapped"].values()}
    capfile = root / "pdf_captions" / f"{form}-2025.captions.json"
    caps = json.loads(capfile.read_text()) if capfile.exists() else {"captions": {}}
    added = 0
    for page in pages:
        pg = reader.pages[page - 1]
        h = float(pg.mediabox.height)
        widgets = []
        for annot in pg.get("/Annots", []):
            w = annot.get_object()
            if w.get("/Subtype") != "/Widget":
                continue
            x0, y0, x1, y1 = (float(v) for v in w["/Rect"])
            parts, node = [], w
            while node is not None:
                node = node.get_object()
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
            ft = w.get("/FT") or (w["/Parent"].get_object().get("/FT") if w.get("/Parent") else None)
            state = [k for k in (w.get("/AP", {}).get("/N", {}) or {}) if k != "/Off"]
            widgets.append((round(h - y1, 1), x0, x1, round(h - y0, 1), ".".join(reversed(parts)), ft, state[0][1:] if state else ""))
        names = [w[4] for w in widgets if w[5] == "/Btn"]
        boxes = sorted(w for w in widgets if w[5] == "/Btn" and w[4] not in used)
        boxes.sort(key=lambda w: (round(w[0] / 4), w[1]))
        ws = words(str(pdf), page)
        for n, (top, x0, x1, bottom, name, _, state) in enumerate(boxes, 1):
            if names.count(name) > 1:                  # radio group: every button shares one field name; the on-state tells them apart
                name = f"{name}#{state}"
            mid = (top + bottom) / 2
            same = [t for t in ws if abs((t[2] + t[4]) / 2 - mid) < 5]
            nxt = min([w[1] for w in widgets if w[1] > x1 + 1 and abs((w[0] + w[3]) / 2 - mid) < 5] or [x1 + 300])
            right = [t for t in sorted(same, key=lambda t: t[1]) if t[1] >= x1 - 1 and t[3] <= nxt + 2][:14]
            left = [t for t in sorted(same, key=lambda t: t[1]) if t[3] <= x0 + 1][-10:]
            rtext, ltext = " ".join(t[0] for t in right), " ".join(t[0] for t in left)
            if rtext and ltext and len(rtext) < 16:      # a bare "Yes"/"No": the question is on the same row, to the left
                text = f"{ltext} - {rtext}"
            else:
                text = rtext or ltext or f"Check box {n}"
            text = f"Check box {n}: " + " ".join(text.replace(". .", "").replace(" .", "").split())[:90] if text != f"Check box {n}" else text
            key = f"p{page}:cb{n}"
            data["mapped"][key] = name
            caps["captions"][key] = text
            added += 1
    path.write_text(json.dumps(data, indent=2, sort_keys=True))
    capfile.write_text(json.dumps(caps, indent=2, sort_keys=True))
    print(form, added)
