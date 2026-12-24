"""Extract the printed caption beside each mapped line of a pinned IRS PDF.

Usage: python3 -I scripts/build_captions.py <pdf> <map.json> > <data/pdf_captions/FORM-2025.captions.json>

For each "p<page>:<line>" in the map: find the widget's row, take the words printed to the left of the line-number box on that row,
starting after the nearest other widget to the left (two-column schedules), drop dot leaders and the caption's own leading line number.
A caption that begins in lower case or with "(" continues the row above, so that row is prepended. Only the first two printed rows of a
wrapped caption are available. The PDF hash must equal the map's pinned hash.
"""
import hashlib
import json
import re
import sys

import pypdf

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from build_field_maps import ADJ_GAP, LINE_RE, ROW_TOL, words  # noqa: E402

LEADER = re.compile(r"^[.\u2026_\-]+$")
ROW_HEIGHT = 9.5  # points between printed rows
_BARE_NUMBER = re.compile(r"^\d{1,2}[a-z]?$")
_REFERENCE_WORDS = {"line", "lines", "through", "and", "or", "to", "from", "on", "of", "by", "than", "part", "box", "boxes", "form", "schedule"}


def clean(text):
    """A caption is kept only if it reads as one line's caption: no second column's number or sub-letter mixed in, no fragment."""
    if len(text) < 4 or text[0].islower() and not re.match(r"^[a-z] [A-Z]", text) or text[0] in "(\u2022":
        return False
    tokens = text.split()
    for i, tok in enumerate(tokens[1:], start=1):
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        prev = tokens[i - 1].lower().strip(",:")
        if _BARE_NUMBER.match(tok) and nxt[:1].isupper() and prev not in _REFERENCE_WORDS:
            return False
        if re.match(r"^[a-z]$", tok) and nxt[:1].isupper():
            return False
    return True


def widget_rects(reader):
    rects = {}
    for pi, page in enumerate(reader.pages):
        height = float(page.mediabox.height)
        for a in page.get("/Annots", []) or []:
            a = a.get_object()
            if a.get("/Subtype") != "/Widget":
                continue
            node, parts = a, []
            while node is not None:
                if node.get("/T") is not None:
                    parts.append(str(node["/T"]))
                node = node.get("/Parent")
                node = node.get_object() if node is not None else None
            x0, y0, x1, y1 = [float(v) for v in a["/Rect"]]
            rects[".".join(reversed(parts))] = {"page": pi + 1, "x0": x0, "x1": x1, "top": height - y1, "bot": height - y0}
    return rects


def captions(pdf, mapped):
    rects = widget_rects(pypdf.PdfReader(pdf))
    out, cache = {}, {}
    for key, field in mapped.items():
        page, label = key[1:].split(":", 1)
        page = int(page)
        r = rects.get(field)
        if r is None or r["page"] != page:
            continue
        cy = (r["top"] + r["bot"]) / 2
        ws = cache.setdefault(page, words(pdf, page))
        labs = [w for w in ws if w[0] == label and abs((w[2] + w[4]) / 2 - cy) <= ROW_TOL and 0 <= r["x0"] - w[3] <= ADJ_GAP]
        if not labs:
            continue
        lab = min(labs, key=lambda w: r["x0"] - w[3])
        edges = [o["x1"] for f, o in rects.items() if f != field and o["page"] == page
                 and abs((o["top"] + o["bot"]) / 2 - cy) <= ROW_TOL and o["x1"] <= lab[1]]
        start = max(edges) if edges else 0.0

        def row_words(y):
            return sorted((w for w in ws if abs((w[2] + w[4]) / 2 - y) <= ROW_TOL and w[1] >= start - 0.5
                           and w[3] <= lab[1] + 0.5 and not LEADER.match(w[0])), key=lambda w: w[1])

        row = row_words(cy)
        if row and LINE_RE.match(row[0][0]) and row[0][0] == label:
            row = row[1:]
        text = re.sub(r"(?:\s*\.){2,}.*$", "", " ".join(w[0] for w in row).strip(" .")).strip(" .")
        if text and (text[0].islower() or text[0] == "("):
            above = row_words(cy - ROW_HEIGHT)
            if above and not LINE_RE.match(above[0][0]):
                text = (" ".join(w[0] for w in above).strip(" .") + " " + text).strip()
        if text and clean(text):
            out[key] = text
    return out


if __name__ == "__main__":
    pdf, map_path = sys.argv[1], sys.argv[2]
    m = json.load(open(map_path, encoding="utf-8"))
    if hashlib.sha256(open(pdf, "rb").read()).hexdigest() != m["sha256"]:
        raise SystemExit("PDF hash does not match the map's pinned hash; refusing")
    json.dump({"form": m["form"], "year": m["year"], "sha256": m["sha256"],
               "method": "words on the widget row left of the line-number box", "captions": captions(pdf, m["mapped"])},
              sys.stdout, indent=1, ensure_ascii=False)
