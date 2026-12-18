"""Every mapped check box on every mapped form shows its X when text values share the page (needs the templates and pdftoppm).

Fills each page's text keys plus every check box, renders it, and compares each box's dark pixels with a render that has the
text but no X. Added after a bug where only the first X per page survived (707 of 783 boxes were lost before the fix).
"""
import glob
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import pypdf

from taxora import field_map_generated as maps
from taxora.pdf_fill import _qualified, fill_form

ROOT = Path(__file__).resolve().parent.parent
FM = Path(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm"))
DPI = 100

def render(pdfbytes, page):
    d = Path(tempfile.mkdtemp()); f = d / "x.pdf"; f.write_bytes(pdfbytes)
    subprocess.run(["pdftoppm", "-r", str(DPI), "-gray", "-f", str(page), "-l", str(page), str(f), str(d / "p")], check=True)
    pgm = next(d.glob("p*.pgm")).read_bytes(); parts = pgm.split(b"\n", 3); w, h = map(int, parts[1].split()); return w, h, parts[3]
def dark(img, rect, H):
    w, h, data = img; s = DPI / 72; x0, y0, x1, y1 = rect
    px0, px1 = int((x0 + 1.5) * s), int((x1 - 1.5) * s); py0, py1 = int((H - y1 + 1.5) * s), int((H - y0 - 1.5) * s)
    return sum(1 for y in range(max(py0,0), min(py1,h)) for x in range(max(px0,0), min(px1,w)) if data[y * w + x] < 140)


def scan():
    bad = []; total = 0
    for mp in sorted(glob.glob(str(ROOT / "data" / "pdf_field_maps" / "*-2025.json"))):
        d = json.load(open(mp)); form = Path(mp).name[:-10]; tpl = FM / f"f{form}--2025.pdf"
        btn = {k: v for k, v in d["mapped"].items() if maps.field_type(form, 2025, v) == "/Btn"}
        if not btn or not tpl.is_file(): continue
        reader = pypdf.PdfReader(str(tpl))
        pages = sorted({int(k.split(":")[0][1:]) for k in btn})
        for pg in pages:
            page = reader.pages[pg - 1]
            if page.get("/Rotate", 0): bad.append((form, pg, "rotated page not scanned")); continue
            H = float(page.mediabox.height)
            rects = {}
            for a in page.get("/Annots", []):
                w = a.get_object(); q = _qualified(w); states = [k[1:] for k in (w.get("/AP", {}).get("/N", {}) or {}) if k != "/Off"]
                rects.setdefault(q, []).append((states, [float(v) for v in w["/Rect"]]))
            keys = [k for k in btn if k.startswith(f"p{pg}:")]
            texts = [k for k, v in d["mapped"].items() if k.startswith(f"p{pg}:") and k not in btn][:40]
            base_vals = {(pg, k.split(":")[1]): "1" for k in texts}
            try:
                base = render(fill_form(form, 2025, tpl, base_vals or {(pg, keys[0].split(":")[1]): ""}, allow_unreviewed=True), pg)
                vals = dict(base_vals); [vals.__setitem__((pg, k.split(":")[1]), "X") for k in keys]
                chk = render(fill_form(form, 2025, tpl, vals, allow_unreviewed=True), pg)
            except Exception as e:
                bad.append((form, pg, f"fill error {str(e)[:60]}")); continue
            for k in keys:
                field = btn[k]; name, _, st = field.partition("#")
                cands = rects.get(name, [])
                r = next((rc for states, rc in cands if (not st or st in states)), None)
                if r is None: bad.append((form, pg, k, "no rect")); continue
                x0, x1 = sorted((r[0], r[2])); y0, y1 = sorted((r[1], r[3])); rr = (x0, y0, x1, y1)
                total += 1
                if dark(chk, rr, H) - dark(base, rr, H) < 4: bad.append((form, pg, k, dark(base, rr, H), dark(chk, rr, H)))

    return total, bad


@unittest.skipUnless(FM.is_dir() and shutil.which("pdftoppm"), "needs the pinned templates and pdftoppm")
class AllCheckBoxTests(unittest.TestCase):
    def test_every_mapped_check_box_draws(self):
        total, bad = scan()
        self.assertGreater(total, 700)
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
