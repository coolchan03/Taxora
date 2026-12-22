import os
import unittest
from pathlib import Path

from pypdf import PdfReader

from taxora.print_set import PrintSetError, build_print_set, order_forms, plan_pages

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


class WriterTests(unittest.TestCase):
    """Runs the real writer with fill_form stubbed to blank PDFs of chosen lengths (no IRS files needed)."""

    def _build(self, counts, duplex):
        import tempfile
        from io import BytesIO
        from unittest import mock
        from pypdf import PdfWriter
        from taxora import print_set

        def blank_pdf(n):
            w = PdfWriter()
            for _ in range(n):
                w.add_blank_page(width=612, height=792)
            out = BytesIO()
            w.write(out)
            return out.getvalue()

        forms = ["1040", "4562", "1040sc"]
        values = {f: {(1, "1"): "1"} for f in forms}
        with tempfile.TemporaryDirectory() as tmp:
            for f in forms:
                Path(tmp, f"f{f}--2025.pdf").write_bytes(f.encode())
            seq = iter(counts)
            with mock.patch.object(print_set, "fill_form", side_effect=lambda *a, **k: blank_pdf(next(seq))):
                return build_print_set("1040", values, tmp, duplex=duplex)

    def test_writer_matches_plan_without_duplex(self):
        pdf, m = self._build([3, 1, 2], duplex=False)
        self.assertEqual([(f["form"], f["first_page"], f["last_page"]) for f in m["forms"]],
                         [("1040", 1, 3), ("1040sc", 4, 4), ("4562", 5, 6)])
        self.assertEqual(m["pages"], len(PdfReader(__import__("io").BytesIO(pdf)).pages))
        self.assertEqual(m["blank_pages"], [])

    def test_writer_inserts_duplex_blanks_and_counts_them(self):
        from io import BytesIO
        pdf, m = self._build([3, 1, 2], duplex=True)
        # Order is 1040, 1040sc (sequence 09), 4562 (sequence 179); the blanks land before the 1040sc and 4562 starts.
        self.assertEqual([(f["form"], f["first_page"], f["last_page"]) for f in m["forms"]],
                         [("1040", 1, 3), ("1040sc", 5, 5), ("4562", 7, 8)])
        self.assertEqual(m["blank_pages"], [4, 6])
        self.assertEqual(m["blank_page_count"], 2)
        self.assertEqual(m["pages"], 8)
        self.assertEqual(len(PdfReader(BytesIO(pdf)).pages), 8)


class PagePlanTests(unittest.TestCase):
    """Synthetic page counts only; no PDFs."""

    def test_sequential_numbers_without_duplex(self):
        self.assertEqual(plan_pages([3, 1, 2]), ([1, 4, 5], [], 6))

    def test_duplex_starts_each_instance_on_a_front_page(self):
        # 3 pages end on page 3 (front), so page 4 is blank and part 2 starts on page 5.
        # Part 2 ends on page 5 (front), so page 6 is blank and part 3 starts on page 7.
        starts, blanks, total = plan_pages([3, 1, 2], duplex=True)
        self.assertEqual((starts, blanks, total), ([1, 5, 7], [4, 6], 8))
        self.assertTrue(all(s % 2 == 1 for s in starts))

    def test_no_blank_when_previous_part_ends_on_a_back_page(self):
        # 2 pages end on page 2 (back of sheet 1), so the next part starts on page 3 with no filler.
        self.assertEqual(plan_pages([2, 2], duplex=True), ([1, 3], [], 4))
        self.assertEqual(plan_pages([2, 3], duplex=True), ([1, 3], [], 5))

    def test_warning_cover_is_page_one(self):
        self.assertEqual(plan_pages([2, 2], lead_pages=1), ([2, 4], [], 5))
        # The cover is page 1, so a duplex part would start on page 2 and needs a filler first.
        self.assertEqual(plan_pages([2], duplex=True, lead_pages=1), ([3], [2], 4))

    def test_refusals(self):
        with self.assertRaises(PrintSetError):
            plan_pages([2, 0])
        with self.assertRaises(PrintSetError):
            plan_pages([2.0])
        with self.assertRaises(PrintSetError):
            plan_pages([2], lead_pages=-1)


@unittest.skipUnless(HAVE, "needs the pinned 2025 IRS PDFs (set TAXORA_FM_DIR)")
class BuildTests(unittest.TestCase):
    def test_duplex_set_numbers_and_blank_pages_match_the_pdf(self):
        values = {"1040": {(1, "1a"): "50000.00"}, "4562": {(1, "17"): "100.00"}, "1040sc": {(1, "1"): "9000.00"}}
        pdf, m = build_print_set("1040", values, FM, duplex=True)
        self.assertTrue(m["duplex"])
        self.assertEqual(m["pages"], len(PdfReader(__import__("io").BytesIO(pdf)).pages))
        self.assertEqual(m["blank_page_count"], len(m["blank_pages"]))
        for entry in m["forms"]:
            self.assertEqual(entry["first_page"] % 2, 1)
            self.assertNotIn(entry["first_page"], m["blank_pages"])
        plain_pdf, plain = build_print_set("1040", values, FM)
        self.assertFalse(plain["duplex"])
        self.assertEqual(plain["blank_pages"], [])
        self.assertEqual(plain["pages"], plain["forms"][-1]["last_page"])
        self.assertEqual(m["pages"], plain["pages"] + m["blank_page_count"])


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
