"""On a page with text values AND several check boxes, every checked box must show its X (regression: only the first did)."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from taxora.pdf_fill import fill_form

FM = Path(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm"))
TEMPLATE = FM / "f1040es--2025.pdf"
# page 8 check box rectangles (points): 14a Yes, 14a No, 14b Yes, 14b No
BOXES = {"cb1": (67.2, 302.0, 75.2, 310.0), "cb2": (67.2, 290.0, 75.2, 298.0),
         "cb3": (67.2, 254.0, 75.2, 262.0), "cb4": (67.2, 242.0, 75.2, 250.0)}


def _dark_pixels(pdf_path, rect, dpi=144):
    out = Path(tempfile.mkdtemp()) / "p"
    subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-f", "8", "-l", "8", str(pdf_path), str(out)], check=True)
    pgm = next(out.parent.glob("p*.pgm")).read_bytes()
    parts = pgm.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    data = parts[3]
    s = dpi / 72
    x0, y0, x1, y1 = rect
    px0, px1 = int((x0 + 2) * s), int((x1 - 2) * s)
    py0, py1 = int((792 - y1 + 2) * s), int((792 - y0 - 2) * s)
    return sum(1 for y in range(py0, py1) for x in range(px0, px1) if data[y * w + x] < 128)


@unittest.skipUnless(TEMPLATE.is_file() and shutil.which("pdftoppm"), "needs the 1040-ES template and pdftoppm")
class ChecksWithTextTests(unittest.TestCase):
    def test_every_checked_box_is_drawn_when_text_is_on_the_page(self):
        values = {(8, "1"): "90000", (8, "2a"): "12000", (8, "cb2"): "X", (8, "cb3"): "X", (8, "cb4"): "X"}
        out = Path(tempfile.mkdtemp()) / "f.pdf"
        out.write_bytes(fill_form("1040es", 2025, TEMPLATE, values, allow_unreviewed=True))
        for key in ("cb2", "cb3", "cb4"):
            with self.subTest(box=key):
                self.assertGreater(_dark_pixels(out, BOXES[key]), 6)
        unchecked = Path(tempfile.mkdtemp()) / "u.pdf"
        unchecked.write_bytes(fill_form("1040es", 2025, TEMPLATE, {(8, "1"): "1", (8, "cb2"): "X"}, allow_unreviewed=True))
        self.assertLess(_dark_pixels(unchecked, BOXES["cb4"]), 3)       # an unchecked box stays empty


if __name__ == "__main__":
    unittest.main()
