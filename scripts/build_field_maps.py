"""Geometry-based line-to-AcroForm-field mapper for official IRS PDFs.

Usage: python3 -I scripts/build_field_maps.py <pdf> <form-id> <year> [--expect pinned.sha256]

A printed line number (such as "1a", "9", "24z") maps to a text field only when exactly one
text widget sits in that line number's row (vertical overlap) to its right, with no other
line number between them, and no second line number in the same row claims the same widget.
Anything ambiguous is reported and left unmapped; nothing is guessed. Output is JSON with the
PDF SHA-256, the full widget inventory, the mapped lines and the refused lines with reasons.
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import pypdf

LINE_RE = re.compile(r"^\d{1,2}[a-z]{0,2}$")
ROW_TOL = 4.0   # points: label centre vs widget centre
MIN_WIDTH = 40.0  # points: narrower fields are header or code boxes, not money lines
MIN_COLUMN = 3   # a label column must hold at least this many matches on the page
ADJ_GAP = 24.0  # points: the box label must end within this distance left of the widget


def words(pdf, page):
    with tempfile.NamedTemporaryFile(suffix=".html") as t:
        subprocess.run(["pdftotext", "-bbox-layout", "-f", str(page), "-l", str(page), pdf, t.name], check=True)
        text = open(t.name, encoding="utf-8").read()
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text)
    text = text.replace('xmlns="http://www.w3.org/1999/xhtml"', "")
    root = ET.fromstring(text)
    out = []
    for w in root.iter("word"):
        out.append((w.text or "", float(w.get("xMin")), float(w.get("yMin")), float(w.get("xMax")), float(w.get("yMax"))))
    return out


def build(pdf, form, year):
    digest = hashlib.sha256(open(pdf, "rb").read()).hexdigest()
    reader = pypdf.PdfReader(pdf)
    inventory, mapped, refused = [], {}, []
    for pi, page in enumerate(reader.pages):
        height = float(page.mediabox.height)
        ws = words(pdf, pi + 1)
        widgets = []
        for a in page.get("/Annots", []) or []:
            a = a.get_object()
            if a.get("/Subtype") != "/Widget":
                continue
            name, node = a.get("/T"), a
            full = []
            while node is not None:
                if node.get("/T") is not None:
                    full.append(str(node["/T"]))
                node = node.get("/Parent")
                node = node.get_object() if node is not None else None
            fname = ".".join(reversed(full))
            x0, y0, x1, y1 = [float(v) for v in a["/Rect"]]
            ft = a.get("/FT") or (a.get("/Parent").get_object().get("/FT") if a.get("/Parent") else None)
            inventory.append({"page": pi + 1, "field": fname, "type": str(ft)})
            if str(ft) == "/Tx":
                widgets.append({"field": fname, "x0": x0, "x1": x1, "top": height - y1, "bot": height - y0})
        labels = [(t, xmin, xmax, (ymin + ymax) / 2) for t, xmin, ymin, xmax, ymax in ws
                  if LINE_RE.match(t) and (ymax - ymin) < 14]
        by_label = {}
        for wd in widgets:
            cy = (wd["top"] + wd["bot"]) / 2
            near = [l for l in labels if abs(l[3] - cy) <= ROW_TOL and 0 <= wd["x0"] - l[2] <= ADJ_GAP]
            if wd["x1"] - wd["x0"] < MIN_WIDTH:
                refused.append({"line": f"p{pi + 1}:{wd['field'].rsplit('.', 1)[-1]}", "reason": "field too narrow for a money line"})
            elif len(near) == 1:
                by_label.setdefault(near[0][0], []).append((wd["field"], round(wd["x0"] - near[0][2])))
            elif near:
                refused.append({"line": f"p{pi + 1}:{'/'.join(sorted(n[0] for n in near))}", "reason": "several labels adjacent"})
            else:
                refused.append({"line": f"p{pi + 1}:{wd['field'].rsplit('.', 1)[-1]}", "reason": "no adjacent line label"})
        col_count = {}
        for label, fl in by_label.items():
            for fld, gap in fl:
                col_count.setdefault(gap // 6, 0)
                col_count[gap // 6] += 1
        for label, fl in by_label.items():
            key = f"p{pi + 1}:{label}"
            fields = [f for f, _ in fl]
            if col_count[fl[0][1] // 6] < MIN_COLUMN:
                refused.append({"line": key, "reason": "label column has fewer than 3 matches on the page"})
            elif len(fields) == 1:
                mapped[key] = fields[0]
            else:
                refused.append({"line": key, "reason": f"{len(fields)} widgets claim this label"})
    return {"form": form, "year": year, "sha256": digest, "inventory": inventory, "mapped": mapped,
            "refused": sorted({r['line']: r for r in refused}.values(), key=lambda r: r['line'])}


if __name__ == "__main__":
    pdf, form, year = sys.argv[1], sys.argv[2], int(sys.argv[3])
    result = build(pdf, form, year)
    if "--expect" in sys.argv:
        want = open(sys.argv[sys.argv.index("--expect") + 1]).read().split()[0]
        if want != result["sha256"]:
            raise SystemExit("PDF hash does not match the pinned value; refusing")
    json.dump(result, sys.stdout, indent=1)
