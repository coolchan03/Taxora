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

    def test_form_1041_2025_page_one_lines_use_verified_widgets(self):
        prefix = "topmostSubform[0].Page1[0]."
        self.assertEqual(field_name_for("1041", 2025, "1"), prefix + "f1_16[0]")
        self.assertEqual(field_name_for("1041", 2025, "24"), prefix + "f1_43[0]")
        self.assertEqual(field_name_for("1041", 2025, "30b"), prefix + "f1_51[0]")
        self.assertEqual(field_name_for("1041", 2025, "2b-beneficiaries"),
                         prefix + "LinesA-B[0].f1_18[0]")

    def test_form_1041_source_hash_and_inventory(self):
        source = FORM_SOURCES[("1041", 2025)]
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(inventory("1041", 2025)), 35)

    def test_form_1120s_2025_page_one_lines_use_verified_widgets(self):
        prefix = "topmostSubform[0].Page1[0]."
        self.assertEqual(field_name_for("1120-S", 2025, "1a"), prefix + "f1_17[0]")
        self.assertEqual(field_name_for("1120-S", 2025, "22"), prefix + "f1_40[0]")
        self.assertEqual(field_name_for("1120-S", 2025, "28b"), prefix + "f1_53[0]")

    def test_form_1120s_source_hash_and_inventory(self):
        source = FORM_SOURCES[("1120-S", 2025)]
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(inventory("1120-S", 2025)), 37)

    def test_form_1065_2025_page_one_lines_use_verified_widgets(self):
        prefix = "topmostSubform[0].Page1[0]."
        self.assertEqual(field_name_for("1065", 2025, "1a"), prefix + "f1_19[0]")
        self.assertEqual(field_name_for("1065", 2025, "23"), prefix + "f1_45[0]")
        self.assertEqual(field_name_for("1065", 2025, "32a"), prefix + "f1_54[0]")

    def test_form_1065_source_hash_and_inventory(self):
        source = FORM_SOURCES[("1065", 2025)]
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(inventory("1065", 2025)), 36)

    def test_form_1120_2025_page_one_lines_use_verified_widgets(self):
        prefix = "topmostSubform[0].Page1[0]."
        self.assertEqual(field_name_for("1120", 2025, "1c"), prefix + "f1_18[0]")
        self.assertEqual(field_name_for("1120", 2025, "29c"), prefix + "f1_48[0]")
        self.assertEqual(field_name_for("1120", 2025, "36"), prefix + "f1_55[0]")

    def test_form_1120_source_hash_and_inventory(self):
        source = FORM_SOURCES[("1120", 2025)]
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(inventory("1120", 2025)), 40)

    def test_form_1120h_2025_lines_use_verified_widgets(self):
        prefix = "topmostSubform[0].Page1[0]."
        self.assertEqual(field_name_for("1120-H", 2025, "B"), prefix + "f1_13[0]")
        self.assertEqual(field_name_for("1120-H", 2025, "8"), prefix + "f1_24[0]")
        self.assertEqual(field_name_for("1120-H", 2025, "23g"), prefix + "f1_45[0]")
        self.assertEqual(field_name_for("1120-H", 2025, "26b"), prefix + "f1_49[0]")

    def test_form_1120h_source_hash_and_inventory(self):
        source = FORM_SOURCES[("1120-H", 2025)]
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(inventory("1120-H", 2025)), 37)

    def test_form_709_2025_page1_tax_lines_use_verified_widgets(self):
        prefix = "topmostSubform[0].Page1[0]."
        self.assertEqual(field_name_for("709", 2025, "1"), prefix + "f1_17[0]")
        self.assertEqual(field_name_for("709", 2025, "12"), prefix + "f1_28[0]")
        self.assertEqual(field_name_for("709", 2025, "20a"), prefix + "f1_36[0]")

    def test_form_709_source_hash_and_inventory(self):
        source = FORM_SOURCES[("709", 2025)]
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(inventory("709", 2025)), 20)

    def test_form_706_2025_page1_tax_lines_use_verified_widgets(self):
        prefix = "topmostSubform[0].Page1[0]."
        self.assertEqual(field_name_for("706", 2025, "1"), prefix + "f1_33[0]")
        self.assertEqual(field_name_for("706", 2025, "9e"), prefix + "f1_47[0]")
        self.assertEqual(field_name_for("706", 2025, "12"), prefix + "f1_50[0]")

    def test_form_706_source_hash_and_inventory(self):
        source = FORM_SOURCES[("706", 2025)]
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(len(inventory("706", 2025)), 18)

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
