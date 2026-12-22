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

    def test_2026_map_is_geometry_only_and_refused_without_override(self):
        self.assertEqual(p.map_state("1040"), "geometry_only")
        with self.assertRaises(FieldMapError):
            maps.field_for("1040", 2026, 1, "1a")
        self.assertEqual(maps.field_for("1040", 2026, 1, "1a", allow_unreviewed=True),
                         "topmostSubform[0].Page1[0].f1_47[0]")


class GateTests(unittest.TestCase):
    def test_default_container_refuses_2026_1040(self):
        message = p.refusal("1040")
        self.assertIsNotNone(message)
        self.assertIn("refused", message)
        self.assertIn("not visually checked", message)
        self.assertFalse(p.printable("1040"))
        with self.assertRaises(PrintSetError):
            p.require_printable("1040")

    def test_missing_pdf_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(p.pdf_state("1040", Path(tmp)), "missing")
            self.assertIn("not in the reference folder", p.refusal("1040", Path(tmp)))

    def test_wrong_bytes_are_a_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "f1040--2026.pdf").write_bytes(b"not the IRS file")
            self.assertEqual(p.pdf_state("1040", Path(tmp)), "hash_mismatch")

    def test_unknown_form_has_no_2026_print(self):
        message = p.refusal("1065")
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
    def test_rows_are_read_only_and_refused_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = p.status_rows(Path(tmp))
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["form"], "1040")
        self.assertEqual(row["pdf"], "f1040--2026.pdf")
        self.assertEqual(row["results"], "read-only")
        self.assertFalse(row["printable"])
        self.assertTrue(row["refusal"])
        self.assertEqual(row["map_state"], "geometry_only")


if __name__ == "__main__":
    unittest.main()
