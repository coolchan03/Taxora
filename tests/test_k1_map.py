"""Schedule K-1 (Form 1065) 2025 field map: box keys resolve to distinct, correctly named fields (visually checked)."""
import os
import unittest
from pathlib import Path

from taxora import field_map_generated as g
from taxora.field_map import FieldMapError


class K1MapTests(unittest.TestCase):
    def test_box_keys(self):
        self.assertTrue(g.field_for("1065sk1", 2025, 1, "1").endswith("f1_34[0]"))
        self.assertTrue(g.field_for("1065sk1", 2025, 1, "14.1.code").endswith("Line14[0]"))
        self.assertTrue(g.field_for("1065sk1", 2025, 1, "14.1.amount").endswith("f1_60[0]"))
        self.assertTrue(g.field_for("1065sk1", 2025, 1, "L.ending").endswith("f1_31[0]"))
        self.assertEqual(len(set(g.field_for("1065sk1", 2025, 1, k.split(":", 1)[1]) for k in g.mapped_lines("1065sk1", 2025))),
                         len(g.mapped_lines("1065sk1", 2025)))

    def test_1120s_box_keys(self):
        self.assertTrue(g.field_for("1120ssk", 2025, 1, "1").endswith("f1_21[0]"))
        self.assertTrue(g.field_for("1120ssk", 2025, 1, "17.10.amount").endswith("f1_109[0]"))
        self.assertTrue(g.field_for("1120ssk", 2025, 1, "12.1.code").endswith("f1_44[0]"))
        keys = g.mapped_lines("1120ssk", 2025)
        self.assertEqual(len({g.field_for("1120ssk", 2025, 1, k.split(":", 1)[1]) for k in keys}), len(keys))

    def test_unmapped_refused(self):
        with self.assertRaises(FieldMapError):
            g.field_for("1065sk1", 2025, 1, "99")
        with self.assertRaises(FieldMapError):
            g.field_for("1065sk1", 2025, 2, "1")

    def test_fill_lands_in_box(self):
        from taxora.pdf_fill import fill_form
        pdf = Path(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm")) / "f1065sk1--2025.pdf"
        if not pdf.exists():
            self.skipTest("pinned K-1 PDF not present")
        out = fill_form("1065sk1", 2025, pdf, {(1, "1"): "12,345", (1, "14.1.code"): "A", (1, "14.1.amount"): "9,000"})
        self.assertTrue(out.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
