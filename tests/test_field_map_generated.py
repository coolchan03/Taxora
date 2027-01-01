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
        for form, year in (("1040", 2040), ("9999", 2025)):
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


class AllGeneratedMapsTests(unittest.TestCase):
    def test_every_map_file_is_consistent(self):
        import re
        files = sorted(MAP.parent.glob("*-2025.json"))
        self.assertGreaterEqual(len(files), 27)
        for path in files:
            data = json.loads(path.read_text())
            self.assertEqual(path.name, f"{data['form']}-{data['year']}.json")
            self.assertRegex(data["sha256"], r"^[0-9a-f]{64}$")
            self.assertIn(data["review"]["status"], ("visually_checked", "geometry_only"))
            inventory = {i["field"] for i in data["inventory"]}
            fields = list(data["mapped"].values())
            self.assertTrue(all(g.base_field(f, inventory) for f in fields), path.name)  # name#state = one button of a radio group
            self.assertEqual(len(fields), len(set(fields)), f"{path.name} maps two lines to one field")
            for key in data["mapped"]:
                self.assertRegex(key, r"^p\d+:((?:I|II|III|IV|V|VI|VII)\.)?(\d{1,2}[a-z]{0,2}(?:_[a-z]+)?|[A-N][0-9]?|r\d{1,2}(?:\.[a-f])?|name|ein|ssn|final|amended|box|text|cb\d{1,3}|L\d{1,2}[a-e]?|m[12]_\d{1,2}|M1\.\d[a-z]?|M2\.[a-d]\.\d|an2_\d{1,2}|w\d{1,4})(\.[A-Za-z0-9_]+){0,2}$")  # K-1 boxes add .row.code/.amount; 1120-S page 5 M1/M2 verified keys; 990sr adds Part I-VII prefix

    def test_geometry_only_maps_refused_by_default(self):
        with self.assertRaises(FieldMapError):
            g.field_for("4972", 2025, 3, "w1")  # page 3 was not visually checked
        # allowed only when the caller opts in
        self.assertTrue(g.field_for("4972", 2025, 3, "w1", allow_unreviewed=True))

    def test_8995a_page_2_is_served_after_visual_review(self):
        self.assertTrue(g.field_for("8995a", 2025, 2, "17").endswith("f2_01[0]"))
        self.assertTrue(g.field_for("8995a", 2025, 2, "39").endswith("f2_48[0]"))

    def test_schedule_3_and_f_are_served_after_visual_review(self):
        self.assertTrue(g.field_for("1040s3", 2025, 1, "1").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("1040s3", 2025, 1, "13z").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("1040sf", 2025, 1, "9").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("1040sf", 2025, 2, "50").startswith("topmostSubform[0].Page2"))
        with self.assertRaises(g.FieldMapError):
            g.field_for("1040sf", 2025, 3, "1")

    def test_6251_and_8960_are_served_after_visual_review(self):
        self.assertTrue(g.field_for("6251", 2025, 1, "1a").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("6251", 2025, 2, "40").startswith("topmostSubform[0].Page2"))
        self.assertTrue(g.field_for("8960", 2025, 1, "17").startswith("topmostSubform[0].Page1"))
        with self.assertRaises(g.FieldMapError):
            g.field_for("8960", 2025, 2, "1")

    def test_schedule_c_4562_and_8990_are_served_after_visual_review(self):
        self.assertTrue(g.field_for("1040sc", 2025, 1, "31").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("1040sc", 2025, 2, "42").startswith("topmostSubform[0].Page2"))
        self.assertTrue(g.field_for("4562", 2025, 1, "17").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("8990", 2025, 1, "22").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("8990", 2025, 2, "31").startswith("topmostSubform[0].Page2"))
        with self.assertRaises(g.FieldMapError):
            g.field_for("8990", 2025, 3, "1")      # page 3 (Schedules A and B) was not inspected

    def test_schedules_b_d_e_after_visual_review(self):
        self.assertTrue(g.field_for("1040sb", 2025, 1, "4").startswith("topmostSubform[0].Page1"))
        for refused in ("1", "5"):       # payer lists: only the first row amount, so never served
            with self.assertRaises(g.FieldMapError):
                g.field_for("1040sb", 2025, 1, refused)
        self.assertTrue(g.field_for("1040sd", 2025, 1, "7").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("1040sd", 2025, 2, "16").startswith("topmostSubform[0].Page2"))
        self.assertTrue(g.field_for("1040se", 2025, 1, "26").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("1040se", 2025, 2, "41").startswith("topmostSubform[0].Page2"))

    def test_4797_8995_8995a_after_visual_review(self):
        self.assertTrue(g.field_for("4797", 2025, 1, "18a").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("4797", 2025, 2, "32").startswith("topmostSubform[0].Page2"))
        self.assertTrue(g.field_for("8995", 2025, 1, "15").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("8995a", 2025, 1, "16").startswith("topmostSubform[0].Page1"))
        with self.assertRaises(g.FieldMapError):
            g.field_for("8995a", 2025, 2, "1")        # page 2 not inspected

    def test_no_two_mapped_lines_share_a_field_or_leaf_name(self):
        import glob, json, os, re
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "pdf_field_maps")
        for path in glob.glob(os.path.join(root, "*.json")):
            data = json.load(open(path))
            seen_full, seen_leaf = {}, {}
            for key, field in data["mapped"].items():
                page = key.split(":")[0]
                leaf = (page, field.rsplit(".", 1)[-1])
                self.assertNotIn(field, seen_full, f"{data['form']}: {key} and {seen_full.get(field)} share {field}")
                seen_full[field] = key
                # a repeated leaf is safe only because the filler uses full names; record it so a new collision is noticed
                if not re.match(r"(cb|w)\d", key.split(":", 1)[1]):   # check boxes may repeat a leaf under different parents; full names differ
                    seen_leaf.setdefault(leaf, []).append(key)
            collisions = {k: v for k, v in seen_leaf.items() if len(v) > 1}
            expected = {}
            if data["form"] == "8825":
                expected = {("p1", "f1_99[0]"): ["p1:14", "p1:19"]}
            elif data["form"] == "1120sm3":
                expected = {("p2", "f2_83[0]"): ["p2:22.b", "p2:23a.a"],
                            ("p2", "f2_84[0]"): ["p2:22.c", "p2:23a.b"],
                            ("p2", "f2_85[0]"): ["p2:22.d", "p2:23a.c"]}
            self.assertEqual(collisions, expected, data["form"])

    def test_6765_pages_1_and_2_are_served(self):
        self.assertEqual(g.field_for("6765", 2025, 1, "1"), "topmostSubform[0].Page1[0].f1_03[0]")
        self.assertEqual(g.field_for("6765", 2025, 1, "13"), "topmostSubform[0].Page1[0].f1_15[0]")
        self.assertEqual(g.field_for("6765", 2025, 2, "48"), "topmostSubform[0].Page2[0].f2_19[0]")
        self.assertEqual(g.field_for("6765", 2025, 2, "cb1"), "topmostSubform[0].Page2[0].c2_1[0]")
        self.assertEqual(g.field_for("6765", 2025, 2, "cb4"), "topmostSubform[0].Page2[0].c2_3[1]")
        with self.assertRaises(FieldMapError):
            g.field_for("6765", 2025, 3, "49a")      # Section G business component pages not mapped
        with self.assertRaises(FieldMapError):
            g.field_for("6765", 2025, 1, "99")

    def test_only_reviewed_pages_are_served(self):
        self.assertTrue(g.field_for("1065", 2025, 1, "9").startswith("topmostSubform[0].Page1"))
        with self.assertRaises(FieldMapError):
            g.field_for("1065", 2025, 2, "1")
        with self.assertRaises(FieldMapError):
            g.field_for("1065", 2025, 4, "1")
        self.assertTrue(g.field_for("1120", 2025, 1, "28").startswith("topmostSubform[0].Page1"))
        self.assertTrue(g.field_for("1120s", 2025, 1, "22").startswith("topmostSubform[0].Page1"))
