"""Form 8949 print sheets: paging, boxes, totals and the print set's repeated-instance support (synthetic rows)."""
import os
import unittest
from pathlib import Path

from taxora.form8949_print import sheets
from taxora.individual_payroll import WorkpaperError


def row(box, proceeds="100.00", cost="60.00", adj="0.00", code=""):
    return dict(box=box, description="10 sh. EXAMPLE", acquired="01/02/2024", sold="03/04/2025", proceeds=proceeds,
                cost=cost, adjustment=adj, code=code, reviewed=True)


class Form8949PrintTests(unittest.TestCase):
    def test_totals_and_boxes(self):
        out = sheets([row("A"), row("A", "50.00", "70.00"), row("D", "10.00", "4.00", "1.00", "W")], "Pat Example", "000-00-0000")
        self.assertEqual(len(out), 1)
        s = out[0]
        self.assertEqual(s[(1, "box.A")], "X")
        self.assertEqual((s[(1, "2.d")], s[(1, "2.e")], s[(1, "2.g")], s[(1, "2.h")]), ("150.00", "130.00", "0.00", "20.00"))
        self.assertEqual(s[(1, "r2.h")], "-20.00")
        self.assertEqual(s[(2, "box.D")], "X")
        self.assertEqual((s[(2, "r1.f")], s[(2, "r1.g")], s[(2, "r1.h")]), ("W", "1.00", "7.00"))
        self.assertEqual(s[(2, "2.h")], "7.00")
        self.assertEqual(s[(2, "name")], "Pat Example")

    def test_continuation_pages(self):
        out = sheets([row("B")] * 12 + [row("A")] + [row("E")] * 13, "Pat", "1")
        # short-term: A (1 page), B (2 pages) = 3 pages; long-term: E 2 pages -> 3 sheets
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0][(1, "box.A")], "X")
        self.assertEqual(out[1][(1, "box.B")], "X")
        self.assertEqual(out[1][(1, "2.d")], "1100.00")      # 11 rows of 100.00
        self.assertEqual(out[2][(1, "2.d")], "100.00")       # the 12th B row alone
        self.assertEqual(out[0][(2, "2.d")], "1100.00")
        self.assertEqual(out[1][(2, "2.d")], "200.00")
        self.assertNotIn((2, "box.E"), out[2])

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            sheets([], "Pat", "1")
        with self.assertRaises(WorkpaperError):
            sheets([row("Z")], "Pat", "1")
        bad = row("A"); bad["reviewed"] = False
        with self.assertRaises(WorkpaperError):
            sheets([bad], "Pat", "1")
        with self.assertRaises(WorkpaperError):
            sheets([row("A", adj="5.00", code="")], "Pat", "1")
        with self.assertRaises(WorkpaperError):
            sheets([row("A")], "Pat\nExample", "1")

    def test_print_set_repeats_form(self):
        from taxora.print_set import build_print_set
        d = Path(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm"))
        if not (d / "f8949--2025.pdf").exists() or not (d / "f1040--2025.pdf").exists():
            self.skipTest("pinned PDFs not present")
        pages = sheets([row("B")] * 12, "Pat Example", "000-00-0000")
        pdf, manifest = build_print_set("1040", {"1040": {(1, "1a"): "100.00"}, "8949": pages}, d)
        eight = [f for f in manifest["forms"] if f["form"] == "8949"]
        self.assertEqual([f["instance"] for f in eight], [1, 2])
        self.assertTrue(pdf.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
