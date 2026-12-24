"""Geometry-based 2024 line-to-AcroForm-field mapper (PyMuPDF words).

Same rules as scripts/build_field_maps.py: a printed line number maps to a text
field only when exactly one wide text widget sits in that line number's row to
its right with no other line number between them, and the label column holds at
least MIN_COLUMN matches on the page. Ambiguous rows are refused, never guessed.

Usage: python3 scripts/build_field_maps_2024.py <pdf> <form-id> [--wide]
"""
import hashlib
import json
import re
import sys

import pymupdf

LINE_RE = re.compile(r"^\d{1,2}[a-z]{0,2}$")
ROW_TOL = 4.0
MIN_WIDTH = 40.0
MIN_COLUMN = 3
ADJ_GAP = 24.0
WIDE_MARGIN = 90.0


def build(pdf, form, year=2024, wide=True):
    doc = pymupdf.open(pdf)
    digest = hashlib.sha256(open(pdf, "rb").read()).hexdigest()
    inventory, mapped, refused = [], {}, []
    for pi, page in enumerate(doc):
        pno = pi + 1
        words = page.get_text("words")
        ws = [(w[4], w[0], w[1], w[2], w[3]) for w in words]
        widgets = []
        for w in page.widgets():
            name = w.field_name
            kind = "/Tx" if w.field_type_string == "Text" else "/Btn"
            inventory.append({"page": pno, "field": name, "type": kind})
            if kind != "/Tx":
                continue
            r = w.rect
            if (r.x1 - r.x0) < MIN_WIDTH:
                refused.append({"line": f"p{pno}:{name.rsplit('.', 1)[-1]}", "reason": "field too narrow for a money line"})
                continue
            widgets.append({"field": name, "x0": r.x0, "x1": r.x1, "top": r.y0, "bot": r.y1})
        labels = [(t, xmin, xmax, (ymin + ymax) / 2) for t, xmin, ymin, xmax, ymax in ws
                  if LINE_RE.match(t) and (ymax - ymin) < 14]
        by_label = {}
        unmatched = []
        for wd in widgets:
            cy = (wd["top"] + wd["bot"]) / 2
            near = [l for l in labels if abs(l[3] - cy) <= ROW_TOL and 0 <= wd["x0"] - l[2] <= ADJ_GAP]
            if len(near) > 1:
                gaps = [wd["x0"] - l[2] for l in near]
                closest = [l for l, g in zip(near, gaps) if g == min(gaps)]
                if len(closest) == 1:
                    near = closest
            if len(near) == 1:
                by_label.setdefault(near[0][0], []).append((wd["field"], round(wd["x0"] - near[0][2])))
            elif near:
                refused.append({"line": f"p{pno}:{'/'.join(sorted(n[0] for n in near))}", "reason": "several labels adjacent"})
            else:
                unmatched.append(wd)
                refused.append({"line": f"p{pno}:{wd['field'].rsplit('.', 1)[-1]}", "reason": "no adjacent line label"})
        col_count = {}
        for label, fl in by_label.items():
            for fld, gap in fl:
                col_count.setdefault(gap // 6, 0)
                col_count[gap // 6] += 1
        for label, fl in by_label.items():
            key = f"p{pno}:{label}"
            fields = [f for f, _ in fl]
            if col_count[fl[0][1] // 6] < MIN_COLUMN:
                refused.append({"line": key, "reason": "label column has fewer than 3 matches on the page"})
            elif len(fields) == 1:
                if key in mapped:
                    refused.append({"line": key, "reason": "same line label maps to another field on another page"})
                else:
                    mapped[key] = fields[0]
            else:
                refused.append({"line": key, "reason": f"{len(fields)} widgets claim this label"})
        if wide:
            _wide_rows(pno, widgets, unmatched, ws, mapped, refused)
    return {"form": form, "year": year, "sha256": digest, "inventory": inventory, "mapped": mapped,
            "refused": sorted({r["line"]: r for r in refused}.values(), key=lambda r: r["line"])}


def _wide_rows(pno, widgets, unmatched, ws, mapped, refused):
    labels = [(t, xmin, xmax, (ymin + ymax) / 2) for t, xmin, ymin, xmax, ymax in ws
              if LINE_RE.match(t) and (ymax - ymin) < 14]
    cands = []
    for wd in unmatched:
        cy = (wd["top"] + wd["bot"]) / 2
        row_widgets = [o for o in widgets if abs((o["top"] + o["bot"]) / 2 - cy) <= ROW_TOL]
        if len(row_widgets) != 1:
            refused.append({"line": f"p{pno}:{wd['field'].rsplit('.', 1)[-1]}", "reason": "several boxes on this row (multi-column)"})
            continue
        row_words = [w for w in ws if abs((w[2] + w[4]) / 2 - cy) <= ROW_TOL and w[3] <= wd["x0"]]
        if not row_words:
            continue
        left = min(row_words, key=lambda w: w[1])
        if not LINE_RE.match(left[0]) or wd["x0"] - left[3] > WIDE_MARGIN:
            # A single amount box on a row holds one line label; map it when that
            # label is the row's only line-number word (for example Schedule A line 2).
            row_labels = [w for w in row_words if LINE_RE.match(w[0])]
            if len(row_labels) != 1:
                continue
            left = row_labels[0]
        cands.append((left[0], wd["field"]))
    counts = {}
    for label, _ in cands:
        counts[label] = counts.get(label, 0) + 1
    for label, field in cands:
        key = f"p{pno}:{label}"
        if counts[label] != 1 or key in mapped:
            refused.append({"line": key, "reason": "wide-row label is not unique"})
        else:
            mapped[key] = field


if __name__ == "__main__":
    pdf, form = sys.argv[1:3]
    wide = "--wide" in sys.argv[3:] or len(sys.argv) == 3
    data = build(pdf, form, wide=wide)
    print(json.dumps(data, indent=2, sort_keys=True))
