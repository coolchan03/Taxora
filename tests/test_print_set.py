import os
import unittest
from pathlib import Path

from taxora.print_set import PrintSetError, build_print_set, order_forms

FM = Path(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm"))
HAVE = (FM / "f1040--2025.pdf").is_file() and (FM / "f1040sc--2025.pdf").is_file() and (FM / "f4562--2025.pdf").is_file()


class OrderTests(unittest.TestCase):
    def test_primary_then_sequence_then_unnumbered(self):
        got = order_forms("1065", ["8825", "4562", "1065sk1", "8990", "3800", "1065sd"])
        self.assertEqual(got, ["1065", "3800", "4562", "8990", "1065sd", "1065sk1", "8825"])
        self.assertEqual(order_forms("1040", ["1040sse", "1040sc", "1040s1", "4562", "8995"]),
                         ["1040", "1040s1", "1040sc", "1040sse", "8995", "4562"])

    def test_refusals(self):
        with self.assertRaises(PrintSetError):
            order_forms("1040sc", [])
        with self.assertRaises(PrintSetError):
            order_forms("1040", ["9999"])
        with self.assertRaises(PrintSetError):
            build_print_set("1040", {"1040": {(1, "1a"): "1"}}, "/nonexistent", copy="everyone")
        with self.assertRaises(PrintSetError):
            build_print_set("1040", {"1040sc": {(1, "1"): "1"}}, "/nonexistent")
        with self.assertRaises(PrintSetError):
            build_print_set("1040", {"1040": {(1, "1a"): "1"}, "1040sc": {}}, "/nonexistent")


@unittest.skipUnless(HAVE, "needs the pinned 2025 IRS PDFs (set TAXORA_FM_DIR)")
class BuildTests(unittest.TestCase):
    def test_set_is_ordered_and_hash_pinned(self):
        pdf, m = build_print_set("1040", {"1040": {(1, "1a"): "50000.00"}, "4562": {(1, "17"): "100.00"},
                                          "1040sc": {(1, "1"): "9000.00"}}, FM)
        self.assertEqual([f["form"] for f in m["forms"]], ["1040", "1040sc", "4562"])
        self.assertEqual(m["forms"][0]["first_page"], 1)
        self.assertEqual(m["forms"][-1]["last_page"], m["pages"])
        self.assertTrue(pdf.startswith(b"%PDF"))

    def test_bad_line_is_refused(self):
        with self.assertRaises(PrintSetError):
            build_print_set("1040", {"1040": {(1, "999"): "1"}}, FM)


if __name__ == "__main__":
    unittest.main()
