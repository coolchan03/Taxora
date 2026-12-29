"""Build data/state_print_maps/<code>-2025.json from a pinned state PDF, and render it for the visual check.

A field is mapped to line N when the nearest printed line number (not a "line N" cross reference) left of it on the same row is N, it is the only
box of at least 40 points for N on the return pages, and the state screen's result has a line N. EXCLUDE and EXTRA
record what the visual check removed or added. Rerun after changing them, and look at the rendered pages again.

A form without fillable fields uses "static" entries: page, label (the x range where a row's printed number ends), box (the
x range of the amount column), and optionally dy (shift down), h (height), centers ("auto" finds the printed digit cells on
the row, or a list of x centers), alias (result line -> printed number), lines (limit to these)
and rows (line -> distance of the row's middle from the top, where no usable number is printed). Such maps are built from
the printed row numbers alone, so the visual check is the only proof. "keep" lists the pages of a booklet to output;
"repeat" maps a second box to the result line it copies ("7a": "7").
"sections" maps schedules whose line numbers repeat or that have amount columns: each entry has prefix (added before the line),
pages, y ([top, bottom] in points from the top of the page), columns ({"a": [x range of the box middle]}, giving "1z_a"),
lines (limit to these) and skip. Static entries also take prefix and suffix. The names must be the schedule's result keys;
"lines" may be left out, and then every box found by a section is mapped.
"parens" lists lines whose parentheses are preprinted. "min_width" (40) skips narrower boxes. "at" names a fillable box by page
and lower left corner. "decimals" marks lines whose point
is preprinted: {"38": {"digits": 4, "whole": [x0, x1]}}. "section" names the nested result a schedule prints from, "title" its name, "order" its place after the main form, "also" other screens that use it.
A key such as NY-IT203 is a second form of that state.

Usage: python3 scripts/build_state_print_maps.py <folder holding code/file.pdf> <png folder> [CODE ...]
"""
import hashlib
import html
import json
import os
import re
import shutil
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
    if shutil.which("pdftotext"):
        text = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True,
                              errors="replace", check=True).stdout
        pattern = r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>'
        return [[(float(a), float(b), float(c), float(d), html.unescape(e)) for a, b, c, d, e in re.findall(pattern, page)]
                for page in text.split("<page ")[1:]]
    import fitz                                           # development tool only, never shipped
    with fitz.open(pdf) as document:
        return [[(float(w[0]), float(w[1]), float(w[2]), float(w[3]), w[4]) for w in page.get_text("words")]
                for page in document]


def cross_references(page):
    """Positions of the words that directly follow "line" or "lines"."""
    ends = [(x1, y0) for _x0, y0, x1, _y1, word in page if re.fullmatch(r"(?i)\(?lines?", word)]
    return {(x0, y0) for x0, y0, *_ in page if any(abs(ey - y0) < 3 and -1 <= x0 - ex < 6 for ex, ey in ends)}


def candidates(pdf, pages, width=40):
    on_page, out = words(pdf), {}
    references = [cross_references(page) for page in on_page]
    for page, box, x0, x1, top, bottom in widgets(pdf):
        if (pages and page not in pages) or x1 - x0 < width:
            continue
        middle, best = (top + bottom) / 2, None
        for wx0, wy0, wx1, wy1, word in on_page[page - 1]:
            # The line number may be glued to its dot leader ("......1").
            m = re.fullmatch(r"(?:\(|\.+)?([1-9]\d?[a-zA-Z]?\d?|\d{3})[.):]?", word)
            if m and (wx0, wy0) in references[page - 1]:
                continue                                  # a cross reference ("from line 19"), not this row's number
            if m and wx1 <= x0 + 4 and abs((wy0 + wy1) / 2 - middle) <= max(5, (bottom - top) / 2 + 1):
                if best is None or wx1 > best[0]:
                    best = (wx1, m.group(1).lower())
        if best:
            out.setdefault(best[1], []).append(box)
    return out


def section_boxes(found, section, tops):
    """{prefix + line + "_column": box} for one block of a schedule."""
    out, columns = {}, section.get("columns")
    low, high = section.get("y", (0, 10000))
    for line, boxes in found.items():
        if line in section.get("skip", ()) or line not in section.get("lines", (line,)):
            continue
        for box in boxes:
            middle = tops[box[0]] - (box[2] + box[4]) / 2
            if box[0] not in section.get("pages", (box[0],)) or not low <= middle <= high:
                continue
            names = [""] if columns is None else [
                "_" + name for name, (x0, x1) in columns.items() if x0 <= (box[1] + box[3]) / 2 <= x1]
            for name in names[:1]:
                out.setdefault(section.get("prefix", "") + line + name, []).append(box)
    one_row = lambda boxes: columns is None and len({(b[0], round(b[2])) for b in boxes}) == 1
    out = {line: max(boxes, key=lambda b: b[1]) for line, boxes in out.items() if len(boxes) == 1 or one_row(boxes)}
    lost = [line for line in section.get("lines", ()) if not any(k.split("_")[0] == section.get("prefix", "") + line for k in out)]
    if lost:
        print("  section", section.get("prefix", ""), "pages", section.get("pages"), "not found:", " ".join(lost))
    return out


def static_boxes(pdf, entry, wanted):
    """{line: box} for one amount column of a page that has no fillable fields."""
    import fitz                                           # development tool only, never shipped
    page = fitz.open(pdf)[entry["page"] - 1]
    top, (low, high), (x0, x1) = page.rect.height, entry.get("label", (0, 0)), entry["box"]
    alias, rows = entry.get("alias", {}), {}
    for word in words(pdf)[entry["page"] - 1]:
        m = re.search(r"(?:^\(?|\.{2,}|[.)])(\d{1,2}[a-zA-Z]?)[.):]?$", word[4])
        if m and low <= word[2] <= high:
            rows.setdefault(m.group(1).lower(), []).append(word)
    cells = [d["rect"] for d in page.get_drawings() if 7 < d["rect"].width < 18 and 9 < d["rect"].height < 24
             and x0 - 2 <= d["rect"].x0 and d["rect"].x1 <= x1 + 2] if entry.get("centers") == "auto" else []
    out = {}
    for line, middle in entry.get("rows", {}).items():
        rows[line] = [(0, 0, 0, middle + 5, line)]
    for line in entry.get("lines", entry.get("rows", wanted)):
        found = rows.get(alias.get(line, line), [])
        if line not in wanted or len(found) != 1:
            continue
        height, bottom = entry.get("h", 12), found[0][3] + entry.get("dy", 0)
        centers = entry.get("centers", 0)
        if centers == "auto":
            middle = bottom - 5
            row = sorted({round((c.x0 + c.x1) / 2, 1): c for c in cells if c.y0 - 2 <= middle <= c.y1 + 2}.items())
            if not row:
                continue
            centers, height, bottom = [x for x, _c in row], row[0][1].height, row[0][1].y1
        out[line] = [entry["page"], x0, round(top - bottom, 2), x1, round(top - bottom + height, 2), centers]
    return out


def build(code, pdf, png):
    cfg = CONFIG[code]
    found = {} if "static" in cfg else candidates(pdf, cfg.get("pages"), cfg.get("min_width", 40))
    mapped = {}
    if "sections" in cfg:
        tops = {n: float(p.mediabox.top) for n, p in enumerate(pypdf.PdfReader(pdf).pages, 1)}
        for section in cfg["sections"]:
            mapped.update(section_boxes(found, section, tops))
        wanted = cfg.setdefault("lines", list(mapped))
        mapped = {line: box for line, box in mapped.items() if line in wanted}
        found = {}
    for line in cfg.setdefault("lines", []):
        boxes = [b for b in found.get(line, []) if b[1] >= cfg.get("min_x", 0)]
        if cfg.get("right_column") and len({(b[0], round(b[2])) for b in boxes}) == 1:
            boxes = [max(boxes, key=lambda b: b[1])]       # columns on one row: take the filer's (right) column
        if len(boxes) == 1:
            mapped[line] = boxes[0]
    for entry in cfg.get("static", ()):
        head, tail = entry.get("prefix", ""), entry.get("suffix", "")
        wanted = [line[len(head):len(line) - len(tail)] for line in cfg["lines"] if line.startswith(head) and line.endswith(tail)]
        for line, box in static_boxes(pdf, entry, wanted).items():
            line = head + line + tail
            if line in mapped:
                raise SystemExit(f"{code} line {line} is found twice; limit the static entries with \"lines\".")
            mapped[line] = box
    mapped = {line: f for line, f in mapped.items() if line not in cfg.get("exclude", ())}
    mapped.update(cfg.get("extra", {}))
    fields = [box for _n, box, *_rest in widgets(pdf)] if cfg.get("at") else []
    for line, (page, x, y) in cfg.get("at", {}).items():
        near = [b for b in fields if b[0] == page and abs(b[1] - x) < 2 and abs(b[2] - y) < 2]
        if len(near) != 1:
            raise SystemExit(f"{code} line {line}: {len(near)} boxes at {page, x, y}.")
        mapped[line] = near[0]
    for line, spec in cfg.get("decimals", {}).items():
        mapped[line] = [*mapped[line][:5], spec]
    pins = json.loads((ROOT / "data" / f"{code[:2].lower()}-2025-sources-sha256.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    pin = next(f for f in pins.get("files", pins.get("sources", [])) if f.get("sha256") == digest)
    out = ROOT / "data" / "state_print_maps" / f"{code}-2025.json"
    out.parent.mkdir(exist_ok=True)
    data = {"form": cfg["form"], "file": pdf.name, "url": pin.get("url") or "", "sha256": digest,
            "grouped": cfg.get("grouped", False), "lines": mapped}
    data.update({name: cfg[name] for name in ("also", "parens", "keep", "repeat", "section", "title", "order") if cfg.get(name)})
    out.write_text(json.dumps(data, indent=None) + "\n", encoding="utf-8")
    missing = [line for line in cfg["lines"] if line not in mapped]
    print(code, "mapped", len(mapped), "not mapped:", " ".join(missing))
    render(code, pdf, mapped, png, cfg.get("grouped", False))


def render(code, pdf, mapped, png, grouped):
    """Each mapped box filled with its own line number; one image per page that has any."""
    blank = pdf.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "f.pdf").write_bytes(print_states.render(blank, mapped, {line: sample(line, box[5]) for line, box in mapped.items()}, grouped))
        if shutil.which("pdftoppm"):
            for page in sorted({box[0] for box in mapped.values()}):
                subprocess.run(["pdftoppm", "-r", os.environ.get("DPI", "60"), "-f", str(page), "-l", str(page), "-png", "-singlefile",
                                f"{tmp}/f.pdf", str(Path(png) / f"{code}-p{page:02d}")], check=True)
        else:
            import fitz                                   # development tool only, never shipped
            dpi = int(os.environ.get("DPI", "60"))
            with fitz.open(Path(tmp, "f.pdf")) as document:
                for page in sorted({box[0] for box in mapped.values()}):
                    document[page - 1].get_pixmap(dpi=dpi).save(str(Path(png) / f"{code}-p{page:02d}.png"))


def sample(line, cells=0):
    """A value that names its line: the line itself, or in digit cells 9<line number> without letters, cut to fit."""
    if not cells:
        return line
    if isinstance(cells, dict) and "cents" in cells:
        return "9" + "".join(c for c in line if c.isdigit()) + ".45"
    if isinstance(cells, dict):
        return "0." + "123456"[:cells["digits"]]
    text = "9" + re.sub(r"\D", "", line).zfill(3)
    return text[-(len(cells) if isinstance(cells, list) else cells):]


def main():
    # One extra config file per workstream, so parallel work never edits the same file.
    for path in [ROOT / "data" / "state_print_maps.config.json",
                 *sorted((ROOT / "data" / "state_print_maps.config.d").glob("*.json"))]:
        CONFIG.update(json.loads(path.read_text(encoding="utf-8")))
    folder, png = Path(sys.argv[1]), sys.argv[2]
    for code in sys.argv[3:] or CONFIG:
        build(code, folder / code[:2].lower() / CONFIG[code]["file"], png)


if __name__ == "__main__":
    main()
