import unittest

from taxora.field_map import (
    FORM_SOURCES,
    FieldMapError,
    field_name_for,
    inventory,
)

F1040 = "topmostSubform[0].Page1[0]."


class FieldMapTests(unittest.TestCase):
    def test_form_1040_2025_lines_map_to_official_field_names(self):
        self.assertEqual(field_name_for("1040", 2025, "1a"), F1040 + "f1_47[0]")
        self.assertEqual(field_name_for("1040", 2025, "1z"), F1040 + "f1_57[0]")
        self.assertEqual(field_name_for("1040", 2025, "9"), F1040 + "f1_73[0]")

    def test_form_990ez_2025_part_i_lines_map_to_official_widgets(self):
        self.assertEqual(field_name_for("990-EZ", 2025, "1"),
                         "topmostSubform[0].Page1[0].p1-t16[0]")
        self.assertEqual(field_name_for("990-EZ", 2025, "6d"),
                         "topmostSubform[0].Page1[0].p1-t101[0]")
        self.assertEqual(field_name_for("990-EZ", 2025, "21"),
                         "topmostSubform[0].Page1[0].p1-t45[0]")
        self.assertEqual(field_name_for("990-EZ", 2025, "22b"),
                         "topmostSubform[0].Page2[0].p2-t347[0]")
        self.assertEqual(field_name_for("990-EZ", 2025, "27b"),
                         "topmostSubform[0].Page2[0].p2-t359[0]")

    def test_form_990ez_source_hash_and_unmapped_line_refusal(self):
        source = FORM_SOURCES[("990-EZ", 2025)]
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(inventory("990-EZ", 2025)), 40)
        with self.assertRaises(FieldMapError):
            field_name_for("990-EZ", 2025, "28")

    def test_every_mapped_field_exists_in_the_official_inventory(self):
        names = inventory("1040", 2025)
        for line in ("1a", "1z", "9"):
            self.assertIn(field_name_for("1040", 2025, line), names)

    def test_source_is_recorded_with_sha256(self):
        source = FORM_SOURCES[("1040", 2025)]
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        self.assertTrue(source["verified"])

    def test_unknown_line_is_refused(self):
        with self.assertRaises(FieldMapError):
            field_name_for("1040", 2025, "99")

    def test_line_without_verified_field_is_refused(self):
        # Line 1b exists on the form but has no verified mapping yet.
        with self.assertRaises(FieldMapError) as ctx:
            field_name_for("1040", 2025, "1b")
        self.assertEqual(ctx.exception.diagnostic.form, "Official field map")
        self.assertEqual(ctx.exception.diagnostic.line, "1b")

    def test_unknown_form_or_year_is_refused(self):
        with self.assertRaises(FieldMapError):
            field_name_for("9999", 2025, "1a")
        with self.assertRaises(FieldMapError):
            field_name_for("1040", 2024, "1a")

    def test_unverified_form_is_refused(self):
        with self.assertRaises(FieldMapError):
            field_name_for("4797", 2025, "1")

    def test_official_inventory_is_unique_and_mapped(self):
        names = inventory("1040", 2025)
        self.assertEqual(len(names), len(FORM_SOURCES[("1040", 2025)]["fields"]))
        self.assertTrue(FORM_SOURCES[("1040", 2025)]["line_fields"])


if __name__ == "__main__":
    unittest.main()
