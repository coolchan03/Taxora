"""Draft field maps and captions for the niche 2025 forms (docs/NICHE_FORMS_INVENTORY.md), from the hash-pinned PDFs.

Usage: python3 scripts/build_niche_maps.py <pdf dir> <form> [form ...]

Printed line numbers are mapped by scripts/build_field_maps.py (nothing guessed). Every other widget gets a positional key in
reading order, p<page>:w<n> (text) or p<page>:cb<n> (check box), with the printed words beside it as an advisory caption.
The map is written with status "geometry_only", which neither prints nor gets an entry screen. A page becomes usable only
after its render (scripts/render_map.py) is looked at and the page is recorded with scripts/approve_pages.py.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_captions  # noqa: E402
import build_field_maps  # noqa: E402


def _clean(text):
    text = " ".join(text.replace(". .", "").replace(" .", "").split())
    return text.strip(" .")


def cb_caption(pno, box, widgets, words):
    """Caption text for a check box, following scripts/add_all_checkboxes.py."""
    x0, y0, x1, y1 = box["rect"]
    mid = (y0 + y1) / 2
    same = [w for w in words if abs((w[2] + w[4]) / 2 - mid) < 5]
    others = [(o["rect"][0], (o["rect"][1] + o["rect"][3]) / 2, o["rect"][2]) for o in widgets
              if o["page"] == pno and o is not box]
    nxt = min([x0o for x0o, cy, _ in others if x0o > x1 + 1 and abs(cy - mid) < 5] or [x1 + 300])
    right = [t for t in sorted(same, key=lambda t: t[1]) if t[1] >= x1 - 1 and t[3] <= nxt + 2][:14]
    left = [t for t in sorted(same, key=lambda t: t[1]) if t[3] <= x0 + 1][-10:]
    rtext, ltext = " ".join(t[0] for t in right), " ".join(t[0] for t in left)
    if rtext and ltext and len(rtext) < 16:
        text = f"{ltext} - {rtext}"
    else:
        text = rtext or ltext or ""
    return _clean(text)


def w_caption(pno, box, widgets, words):
    """Caption text for a positional text field, following scripts/add_region_fields.py."""
    x0, y0, x1, y1 = box["rect"]
    mid = (y0 + y1) / 2
    others = [o for o in widgets if o["page"] == pno and o is not box]
    left = max([o["rect"][2] for o in others
                if o["rect"][2] <= x0 + 1 and abs((o["rect"][1] + o["rect"][3]) / 2 - mid) < 5] or [0])
    row = [w for w in sorted(words, key=lambda w: w[1])
           if abs((w[2] + w[4]) / 2 - mid) < 5 and left - 1 <= w[1] and w[3] <= x0 + 2]
    if not row:
        above = [w for w in sorted(words, key=lambda w: (round(w[2] / 3), w[1]))
                 if y0 - 16 <= w[4] <= y0 + 1 and w[3] >= x0 - 4 and w[1] <= x1]
        row = above[-9:]
    return _clean(" ".join(w[0] for w in row[-9:]))

ROOT = Path(__file__).resolve().parent.parent
FILES = {"990sj": "f990sj--2024.pdf", "990sl": "f990sl--2024.pdf", "8611": "f8611--2021-12.pdf", "8826": "f8826--2017-09.pdf",
         "2439": "f2439--2021-11.pdf", "7205": "f7205-2025.pdf", "8288": "f8288--2023.pdf", "56": "f56--2022.pdf"}
# Where the pinned file is served when that is not its own name (checked: the download has the pinned hash).
URLS = {"8611": "irs-prior/f8611--2021.pdf", "2439": "irs-prior/f2439--2021.pdf", "7203": "irs-prior/f7203--2022.pdf", "7205": "irs-pdf/f7205.pdf",
        "8826": "irs-prior/f8826--2017.pdf", "8995ad": "irs-pdf/f8995ad.pdf", "5884c": "irs-prior/f5884c--2021.pdf"}


def pins():
    out = {}
    for path in sorted((ROOT / "data").glob("irs*sha256.json")):
        for item in json.loads(path.read_text(encoding="utf-8"))["files"]:
            out.setdefault(item["file"], set()).add(item["sha256"])
    return out


def widgets(reader):
    """Every widget: page, fully qualified name, type, rect (top-origin), on-state."""
    out = []
    rects = build_captions.widget_rects(reader)
    for pi, page in enumerate(reader.pages):
        height = float(page.mediabox.height)
        for annot in page.get("/Annots", []) or []:
            w = annot.get_object()
            if w.get("/Subtype") != "/Widget":
                continue
            parts, node, kind = [], w, None
            while node is not None:
                node = node.get_object()
                kind = kind or node.get("/FT")
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
            x0, y0, x1, y1 = (float(v) for v in w["/Rect"])
            state = [k for k in (w.get("/AP", {}).get("/N", {}) or {}) if k != "/Off"]
            out.append({"page": pi + 1, "field": ".".join(reversed(parts)), "type": str(kind),
                        "rect": (min(x0, x1), height - max(y0, y1), max(x0, x1), height - min(y0, y1)),
                        "state": state[0][1:] if state else ""})
    return out


def build(pdf, form):
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    name = pdf.name
    if not any(digest in hashes for hashes in pins().values()):
        raise SystemExit(f"{name}: hash is not the pinned one; refusing")
    data = build_field_maps.build(str(pdf), form, 2025, wide=True)
    reader = build_captions.pypdf.PdfReader(str(pdf))
    caps = build_captions.captions(str(pdf), data["mapped"])
    items = widgets(reader)
    used = set(data["mapped"].values())
    names = [i["field"] for i in items]
    seen = {}
    for item in items:                       # one inventory entry per widget, typed
        seen.setdefault(item["field"], {"page": item["page"], "field": item["field"], "type": item["type"]})
    data["inventory"] = list(seen.values())
    for page in sorted({i["page"] for i in items}):
        words = build_field_maps.words(str(pdf), page)
        here = [i for i in items if i["page"] == page]
        for kind, prefix in (("/Btn", "cb"), ("/Tx", "w")):
            rest = [i for i in here if i["type"] == kind and i["field"] not in used]
            rest.sort(key=lambda i: (round(i["rect"][1] / 4), i["rect"][0]))
            for n, item in enumerate(rest, 1):
                key = f"p{page}:{prefix}{n}"
                field = item["field"]
                if kind == "/Btn" and names.count(field) > 1:
                    field = f"{field}#{item['state']}"
                data["mapped"][key] = field
                text = (cb_caption if kind == "/Btn" else w_caption)(page, item, items, words)
                caps[key] = (f"Check box {n}: {text[:90]}" if kind == "/Btn" else f"Field {n}: {text[:90]}").rstrip(": ")
    data["refused"] = []
    data["source"] = "https://www.irs.gov/pub/" + URLS.get(form, ("irs-prior/" if "--" in name else "irs-pdf/") + name)
    data["method"] = "printed line numbers by geometry; other widgets keyed by position (scripts/build_niche_maps.py)"
    data["review"] = {"status": "geometry_only", "pages": []}
    (ROOT / "data" / "pdf_field_maps" / f"{form}-2025.json").write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    (ROOT / "data" / "pdf_captions" / f"{form}-2025.captions.json").write_text(json.dumps(
        {"form": form, "year": 2025, "sha256": digest, "method": data["method"], "captions": caps},
        indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    return len(data["mapped"])


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for form in sys.argv[2:]:
        for name in (FILES.get(form), f"f{form}--2025.pdf", f"f{form}.pdf"):
            if name and (folder / name).is_file():
                print(form, build(folder / name, form))
                break
        else:
            print(form, "NO PDF")
