"""List positional (w) widgets whose row starts with a printed line number that has no line key.

Usage: python3 -I scripts/audit_missing_lines.py <pdf dir> <form> [<form> ...]
Prints candidate promotions "form p<page>:w<n> -> <line>" for review; it changes nothing.
"""
import json
import re
import sys
from pathlib import Path

import pypdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_field_maps import words  # noqa: E402

root = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps"
pdfdir = Path(sys.argv[1])
LINE = re.compile(r"^\d{1,2}[a-z]{0,2}$|^[a-z]$")
for form in sys.argv[2:]:
    d = json.load(open(root / f"{form}-2025.json"))
    pdf = pdfdir / f"f{form}--2025.pdf"
    reader = pypdf.PdfReader(str(pdf))
    byfield = {v: k for k, v in d["mapped"].items()}
    for page in d["review"]["pages"]:
        ws = words(str(pdf), page)
        pg = reader.pages[page - 1]
        h = float(pg.mediabox.height)
        for a in pg.get("/Annots", []):
            w = a.get_object()
            if w.get("/FT") != "/Tx":
                continue
            parts, n = [], w
            while n is not None:
                n = n.get_object()
                if n.get("/T") is not None:
                    parts.append(str(n["/T"]))
                n = n.get("/Parent")
            full = ".".join(reversed(parts))
            key = byfield.get(full, "")
            if not re.fullmatch(r"p\d+:w\d+", key):
                continue
            x0, y0, x1, y1 = (float(v) for v in w["/Rect"])
            mid = h - (y0 + y1) / 2
            row = sorted((t for t in ws if abs((t[2] + t[4]) / 2 - mid) < 5 and t[3] <= x0 + 2), key=lambda t: t[1])
            ids = [t[0] for t in row if LINE.match(t[0]) and t[1] < 90]
            if ids and f"p{page}:{ids[-1]}" not in d["mapped"]:
                print(f"{form} {key} -> {'/'.join(ids)}   x0={x0:.0f} w={x1 - x0:.0f}")
