import hashlib
import json
import unittest
from pathlib import Path

from taxora import field_map, field_map_generated as g
from taxora.field_map import FieldMapError

MAP = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps" / "1040-2025.json"
# Hash pinned independently in taxora/field_map.py.
PINNED = field_map.F1040_2025_SHA256


class GeneratedFieldMapTests(unittest.TestCase):
    def test_hash_matches_independent_pin(self):
        self.assertEqual(g.pdf_sha256("1040", 2025), PINNED)

    def test_agrees_with_hand_verified_lines(self):
        for line in ("1a", "1z", "9"):
            self.assertEqual(g.field_for("1040", 2025, 1, line), field_map.field_name_for("1040", 2025, line))

    def test_every_mapped_field_exists_and_is_unique(self):
        data = json.loads(MAP.read_text())
        inventory = {i["field"] for i in data["inventory"]}
        fields = list(data["mapped"].values())
        self.assertEqual(len(fields), len(set(fields)))
        self.assertTrue(set(fields) <= inventory)

    def test_visually_checked_lines(self):
        # Each pair was confirmed by filling the field with its label and rendering the page.
        expected = {(1, "8"): "topmostSubform[0].Page1[0].f1_72[0]",
                    (2, "11b"): "topmostSubform[0].Page2[0].f2_01[0]",
                    (2, "24"): "topmostSubform[0].Page2[0].f2_16[0]",
                    (2, "33"): "topmostSubform[0].Page2[0].f2_29[0]",
                    (2, "37"): "topmostSubform[0].Page2[0].f2_35[0]"}
        for (page, line), name in expected.items():
            self.assertEqual(g.field_for("1040", 2025, page, line), name)

    def test_header_and_unknown_lines_refused(self):
        for page, line in ((1, "20"), (2, "3"), (1, "99"), (9, "1a")):
            with self.assertRaises(FieldMapError):
                g.field_for("1040", 2025, page, line)

    def test_unknown_form_or_year_refused(self):
        for form, year in (("1040", 2024), ("9999", 2025)):
            with self.assertRaises(FieldMapError):
                g.field_for(form, year, 1, "1a")

    def test_unreviewed_map_refused_by_default(self):
        data = json.loads(MAP.read_text())
        data["review"] = {"status": "geometry_only"}
        orig = g._load
        g._load = lambda f, y: data
        try:
            with self.assertRaises(FieldMapError):
                g.field_for("1040", 2025, 1, "1a")
            self.assertTrue(g.field_for("1040", 2025, 1, "1a", allow_unreviewed=True))
        finally:
            g._load = orig


if __name__ == "__main__":
    unittest.main()
