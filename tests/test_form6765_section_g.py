"""Form 6765 (Rev. December 2024) Section G business component tables, pages 3-4.

The map is data-only and always runs. The geometry check reads the pinned f6765--2025.pdf from references/ and skips when
it is absent (references are gitignored and never committed).
"""
import unittest
from pathlib import Path

from taxora import field_map_generated as g
from taxora.field_map import FieldMapError
from taxora.form_screens import SECTION_G_REFUSAL, print_values

ROOT = Path(__file__).resolve().parent.parent
PINNED = ROOT / "references" / "federal" / "irs" / "2025" / "f6765--2025.pdf"

# left edge of each printed column (points) on the pinned pages
X0 = {(3, "49a"): 58, (3, "49b"): 130, (3, "49c"): 278, (3, "49d"): 428, (3, "49e"): 58, (3, "49f"): 318,
      (4, "50"): 79, (4, "51"): 203, (4, "52"): 328, (4, "53"): 452, (4, "54"): 79, (4, "55"): 245, (4, "56"): 410}


class Form6765SectionGMapTests(unittest.TestCase):
    def test_every_section_g_cell_is_served(self):
        for row in range(1, 16):
            for col in ["49a", "49b", "49c", "49d", "49e", "49f"]:
                self.assertIn("Page3[0]", g.field_for("6765", 2025, 3, f"{col}.r{row}"))
            for col in ["50", "51", "52", "53", "54", "55", "56"]:
                self.assertIn("Page4[0]", g.field_for("6765", 2025, 4, f"{col}.r{row}"))
        for col in ["50", "51", "52", "53"]:
            self.assertTrue(g.field_for("6765", 2025, 4, f"{col}.att").endswith(".f4_" + {"50": "61", "51": "62", "52": "63", "53": "64"}[col] + "[0]"))
            self.assertTrue(g.field_for("6765", 2025, 4, f"{col}.total").endswith(".f4_" + {"50": "65", "51": "66", "52": "67", "53": "68"}[col] + "[0]"))
        self.assertEqual(g.field_for("6765", 2025, 3, "49a.r1"), "topmostSubform[0].Page3[0].Table_PartI[0].Row1[0].f3_01[0]")
        self.assertEqual(g.field_for("6765", 2025, 4, "56.total"), "topmostSubform[0].Page4[0].Table_PartIV[0].Row17[0].f4_119[0]")

    def test_unknown_section_g_cells_are_refused(self):
        for line in ("49a", "49a.r16", "49g.r1", "54.r0", "53.r1x"):
            with self.assertRaises(FieldMapError, msg=line):
                g.field_for("6765", 2025, 3 if line.startswith("49") else 4, line)

    def test_section_g_has_no_entry_screen(self):
        from taxora.form_screens import sections_for
        self.assertEqual([x.title for x in sections_for("6765")], ["Form 6765 page 1", "Form 6765 page 2"])

    def test_section_g_input_gets_guided_refusal(self):
        with self.assertRaises(ValueError) as ctx:
            print_values("6765", {"6765:p3:49a.r1": "12-3456789"})
        self.assertIn(SECTION_G_REFUSAL, str(ctx.exception))
        self.assertIn("Fix:", str(ctx.exception))
        with self.assertRaises(ValueError):
            print_values("6765", {"6765:p4:53.total": "100"})
        self.assertEqual(print_values("6765", {"6765:p1:6": "0.1234"}), {(1, "6"): "0.1234"})


@unittest.skipUnless(PINNED.is_file(), "needs the pinned f6765--2025.pdf in references/federal/irs/2025")
class Form6765SectionGGeometryTests(unittest.TestCase):
    def test_cells_sit_in_their_printed_columns(self):
        import pypdf
        reader = pypdf.PdfReader(str(PINNED))
        rects = {}
        for page_no in (3, 4):
            for a in reader.pages[page_no - 1].get("/Annots", []) or []:
                a = a.get_object()
                if a.get("/Subtype") != "/Widget":
                    continue
                node, parts = a, []
                while node is not None:
                    if node.get("/T") is not None:
                        parts.append(str(node["/T"]))
                    node = node.get("/Parent")
                    node = node.get_object() if node is not None else None
                rects[".".join(reversed(parts))] = [float(v) for v in a["/Rect"]]
        p3 = [(c, f"r{n}") for c in ("49a", "49b", "49c", "49d", "49e", "49f") for n in range(1, 16)]
        p4 = ([(c, f"r{n}") for c in ("50", "51", "52", "53", "54", "55", "56") for n in range(1, 16)]
              + [(c, s) for c in ("50", "51", "52", "53", "54", "55", "56") for s in ("att", "total")])
        checked = 0
        for page_no, cells in ((3, p3), (4, p4)):
            for col, suffix in cells:
                field = g.field_for("6765", 2025, page_no, f"{col}.{suffix}")
                x0 = rects[field][0]
                self.assertEqual(round(x0), X0[(page_no, col)], f"p{page_no}:{col}.{suffix}")
                checked += 1
        self.assertEqual(checked, 209)


if __name__ == "__main__":
    unittest.main()
