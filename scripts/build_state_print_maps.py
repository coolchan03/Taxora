"""Build data/state_print_maps/<code>-2025.json from a pinned state PDF, and render it for the visual check.

A field is mapped to line N when the nearest printed line number (not a "line N" cross reference) left of it on the same row is N, it is the only
box of at least 40 points for N on the return pages, and the state screen's result has a line N. EXCLUDE and EXTRA
record what the visual check removed or added. Rerun after changing them, and look at the rendered pages again.

Usage: python3 scripts/build_state_print_maps.py <folder holding code/file.pdf> <png folder> [CODE ...]
"""
import hashlib
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from taxora import print_states  # noqa: E402

CONFIG = {}   # code -> dict(form=, file=, pages=, lines=, exclude=, extra=); filled from data/state_print_maps.config.json


def widgets(pdf):
    reader = pypdf.PdfReader(pdf)
    if reader.is_encrypted:
        reader.decrypt("")
    for number, page in enumerate(reader.pages, 1):
        top = float(page.mediabox.top)
        for ref in page.get("/Annots", []) or []:
            w = ref.get_object()
            if w.get("/Subtype") != "/Widget":
                continue
            node, kind, flags, length = w, None, 0, 0
            while node is not None:
                node = node.get_object()
                kind = kind or node.get("/FT")
                flags, length = flags or node.get("/Ff", 0), length or node.get("/MaxLen", 0)
                node = node.get("/Parent")
            x0, y0, x1, y1 = (float(v) for v in w["/Rect"])
            if kind == "/Tx":
                cells = int(length) if flags & (1 << 24) else 0
                box = [number] + [round(v, 2) for v in (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))] + [cells]
                yield number, box, min(x0, x1), max(x0, x1), top - max(y0, y1), top - min(y0, y1)


def words(pdf):
    text = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True,
                          errors="replace", check=True).stdout
    pattern = r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>'
    return [[(float(a), float(b), float(c), float(d), html.unescape(e)) for a, b, c, d, e in re.findall(pattern, page)]
            for page in text.split("<page ")[1:]]


def cross_references(page):
    """Positions of the words that directly follow "line" or "lines"."""
    ends = [(x1, y0) for _x0, y0, x1, _y1, word in page if re.fullmatch(r"(?i)\(?lines?", word)]
    return {(x0, y0) for x0, y0, *_ in page if any(abs(ey - y0) < 3 and -1 <= x0 - ex < 6 for ex, ey in ends)}


def candidates(pdf, pages):
    on_page, out = words(pdf), {}
    references = [cross_references(page) for page in on_page]
    for page, box, x0, x1, top, bottom in widgets(pdf):
        if (pages and page not in pages) or x1 - x0 < 40:
            continue
        middle, best = (top + bottom) / 2, None
        for wx0, wy0, wx1, wy1, word in on_page[page - 1]:
            # The line number may be glued to its dot leader ("......1").
            m = re.fullmatch(r"(?:\(|\.{2,})?(\d{1,2}[a-zA-Z]?)[.):]?", word)
            if m and (wx0, wy0) in references[page - 1]:
                continue                                  # a cross reference ("from line 19"), not this row's number
            if m and wx1 <= x0 + 4 and abs((wy0 + wy1) / 2 - middle) <= max(5, (bottom - top) / 2 + 1):
                if best is None or wx1 > best[0]:
                    best = (wx1, m.group(1).lower())
        if best:
            out.setdefault(best[1], []).append(box)
    return out


def build(code, pdf, png):
    cfg = CONFIG[code]
    found = candidates(pdf, cfg.get("pages"))
    mapped = {}
    for line in cfg["lines"]:
        boxes = [b for b in found.get(line, []) if b[1] >= cfg.get("min_x", 0)]
        if cfg.get("right_column") and len({(b[0], round(b[2])) for b in boxes}) == 1:
            boxes = [max(boxes, key=lambda b: b[1])]       # columns on one row: take the filer's (right) column
        if len(boxes) == 1:
            mapped[line] = boxes[0]
    mapped = {line: f for line, f in mapped.items() if line not in cfg.get("exclude", ())}
    mapped.update(cfg.get("extra", {}))
    pins = json.loads((ROOT / "data" / f"{code.lower()}-2025-sources-sha256.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    pin = next(f for f in pins.get("files", pins.get("sources", [])) if f.get("sha256") == digest)
    out = ROOT / "data" / "state_print_maps" / f"{code}-2025.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"form": cfg["form"], "file": pdf.name, "url": pin.get("url", ""), "sha256": digest,
                               "grouped": cfg.get("grouped", False), "lines": mapped}, indent=None) + "\n", encoding="utf-8")
    missing = [line for line in cfg["lines"] if line not in mapped]
    print(code, "mapped", len(mapped), "not mapped:", " ".join(missing))
    render(code, pdf, mapped, png, cfg.get("grouped", False))


def render(code, pdf, mapped, png, grouped):
    """Each mapped box filled with its own line number; one image per page that has any."""
    blank = pdf.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "f.pdf").write_bytes(print_states.render(blank, mapped, {line: sample(line) for line in mapped}, grouped))
        for page in sorted({box[0] for box in mapped.values()}):
            subprocess.run(["pdftoppm", "-r", "60", "-f", str(page), "-l", str(page), "-png", "-singlefile",
                            f"{tmp}/f.pdf", str(Path(png) / f"{code}-p{page:02d}")], check=True)


def sample(line):
    """A value that names its line: 9<line number>, with the letter dropped."""
    return "9" + re.sub(r"\D", "", line).zfill(3)


def main():
    CONFIG.update(json.loads((ROOT / "data" / "state_print_maps.config.json").read_text(encoding="utf-8")))
    folder, png = Path(sys.argv[1]), sys.argv[2]
    for code in sys.argv[3:] or CONFIG:
        build(code, folder / code.lower() / CONFIG[code]["file"], png)


if __name__ == "__main__":
    main()
