"""Tax year 2026 print gate and read-only status rows. Synthetic bytes only; no official PDF is needed."""
import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest import mock

from taxora import field_map_generated as maps
from taxora import form1040_pdf, print_2026 as p
from taxora.field_map import FieldMapError
from taxora.print_set import PrintSetError

PIN_1040 = "b9c7d6f6027374fdd5dc4688bd9c8b1098084fabe719910aa2607c8e897ee2ef"


class PinTests(unittest.TestCase):
    def test_1040_2026_pin_is_the_pinned_revision(self):
        pin = p._pins()["f1040--2026.pdf"]
        self.assertEqual(pin["sha256"], PIN_1040)
        self.assertEqual(pin["revision_year"], 2026)

    def test_1040_2026_map_carries_the_same_pin(self):
        self.assertEqual(maps.pdf_sha256("1040", 2026), PIN_1040)

    def test_2026_maps_are_visually_checked_and_pinned(self):
        for form in p.PRINT_FORMS_2026:
            self.assertEqual(p.map_state(form), "visually_checked", form)
        self.assertEqual(maps.field_for("1040", 2026, 1, "1a"), "topmostSubform[0].Page1[0].f1_47[0]")
        self.assertEqual(maps.field_for("1040", 2026, 2, "13a"), "topmostSubform[0].Page2[0].f2_04[0]")
        with self.assertRaises(FieldMapError):
            maps.field_for("1040s3", 2026, 1, "5b")   # reserved line


class GateTests(unittest.TestCase):
    def test_missing_pdf_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(p.pdf_state("1040", Path(tmp)), "missing")
            self.assertIn("not in the reference folder", p.refusal("1040", Path(tmp)))

    def test_wrong_bytes_are_a_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "f1040--2026.pdf").write_bytes(b"not the IRS file")
            self.assertEqual(p.pdf_state("1040", Path(tmp)), "hash_mismatch")

    def test_unknown_form_has_no_2026_print(self):
        message = p.refusal("1120")
        self.assertIn("not built", message)
        self.assertIn("Do not use a 2025 map", message)

    def test_printable_only_when_pdf_and_map_both_verified(self):
        payload = b"synthetic 2026 pdf"
        pin = {"file": "f1040--2026.pdf", "sha256": sha256(payload).hexdigest(), "revision_year": 2026}
        with tempfile.TemporaryDirectory() as ref, tempfile.TemporaryDirectory() as maps_dir:
            (Path(ref) / "f1040--2026.pdf").write_bytes(payload)
            good_map = {"form": "1040", "year": 2026, "sha256": pin["sha256"],
                        "review": {"status": "visually_checked", "pages": [1, 2]}}
            (Path(maps_dir) / "1040-2026.json").write_text(json.dumps(good_map))
            with mock.patch.object(p, "_pins", return_value={pin["file"]: pin}), \
                    mock.patch.object(p, "MAPS_DIR", Path(maps_dir)):
                self.assertIsNone(p.refusal("1040", Path(ref)))
                self.assertTrue(p.printable("1040", Path(ref)))
                good_map["review"]["status"] = "geometry_only"
                (Path(maps_dir) / "1040-2026.json").write_text(json.dumps(good_map))
                self.assertIn("geometry_only", p.refusal("1040", Path(ref)))
                good_map["review"]["status"] = "visually_checked"
                good_map["sha256"] = "0" * 64
                (Path(maps_dir) / "1040-2026.json").write_text(json.dumps(good_map))
                self.assertIn("does not match the pinned SHA-256", p.refusal("1040", Path(ref)))


class PrintPathTests(unittest.TestCase):
    def test_build_1040_pdf_for_2026_is_refused_before_any_pdf_work(self):
        with self.assertRaises(PrintSetError) as ctx:
            form1040_pdf.build_1040_pdf({"1a": "100.00"}, tempfile.gettempdir(), year=2026)
        self.assertIn("2026 Form 1040 print is refused", str(ctx.exception))

    def test_2024_and_2025_still_print_paths_unchanged(self):
        self.assertEqual(form1040_pdf._print_module(2025).__name__, "taxora.form1040_print")
        self.assertEqual(form1040_pdf._print_module(2024).__name__, "taxora.form1040_print_2024")

    def test_print_set_has_no_2026_sequence_table(self):
        from taxora import print_set
        with self.assertRaises(PrintSetError):
            print_set.order_forms("1040", [], year=2026)


class StatusRowTests(unittest.TestCase):
    def test_rows_are_read_only_and_refused_without_the_pdfs(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = p.status_rows(Path(tmp))
        self.assertEqual([r["form"] for r in rows], ["1040", "1040s1", "1040s2", "1040s3", "1040s8", "1040sd", "1040sse",
                                                    "6251", "8863", "8889", "4137", "4684", "4952",
                                                    "5695", "6252", "8606", "8824", "8880", "8919", "8959", "1065", "1120s", "1120h",
                                                    "2441", "461", "4835", "4970", "5329", "8582", "8829", "8839",
                                                    "1040sb", "1040sc", "1040se", "1040sf", "1040sei", "8801", "8941", "1040s1a", "8995", "7203"])
        for row in rows:
            self.assertEqual(row["results"], "read-only")
            self.assertFalse(row["printable"])
            self.assertEqual(row["pdf_state"], "missing")
            self.assertEqual(row["map_state"], "visually_checked")


if __name__ == "__main__":
    unittest.main()


class CalculatorPrint(unittest.TestCase):
    def test_lines_come_from_result_keys(self):
        from decimal import Decimal
        got = p.calculation_lines({"line1": Decimal("5"), "line4": Decimal("1.5"), "schedule3_line5a": 1})
        self.assertEqual(got, {"1": "5.00", "4": "1.50"})
        self.assertEqual(p.calculation_lines({"lines": {"19": "0.5000", "28": True}}), {"19": "0.5000"})

    def test_calculator_forms_have_maps(self):
        for form in p.CALCULATOR_FORMS:
            self.assertEqual(p.map_state(form), "visually_checked", form)

    @unittest.skipUnless(all(p.printable(f) for f in p.CALCULATOR_FORMS), "official 2026 PDFs not present")
    def test_every_calculator_prints(self):
        from taxora.form5695_residential_energy import carryforward_2026
        from taxora.form8959 import form8959
        out, manifest = p.calculation_review("5695", carryforward_2026(
            carryforward_from_2025="100", limit_line2="60", reviewed=True))
        self.assertTrue(out.startswith(b"%PDF"))
        self.assertEqual(manifest["not_printed_lines"], [])
        result = dict(form8959("single", tax_year=2026, medicare_wages="300000"), tax_year=2026)
        self.assertEqual(p.calculation_review("8959", result)[1]["not_printed_lines"], [])
