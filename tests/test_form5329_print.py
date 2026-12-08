"""Printable Form 5329 (2025) captions, ordering, refusals and wiring to Schedule 2 line 8.
Synthetic values only."""
import unittest

from taxora import form5329_print as p
from taxora.form5329 import part1, part3, part9, schedule2_line8
from taxora.diagnostics import DiagnosticError


class CaptionTests(unittest.TestCase):
    def test_captions_are_the_printed_2025_text(self):
        table = dict(p.LINE_CAPTIONS)
        self.assertEqual(table["4"], "Additional tax. Enter 10% (0.10) of line 3. Include this amount on Schedule 2 (Form 1040), line 8")
        self.assertEqual(table["17"].split(". Include")[0], "Additional tax. Enter 6% (0.06) of the smaller of line 16 or the value of your traditional IRAs on December 31, 2025 (including 2025 contributions made in 2026)")
        self.assertEqual(table["52a"].split(" during")[0], "Minimum required distribution for 2025 from all qualified plans for which you received a distribution of the full amount of the excess accumulation")
        self.assertEqual(table["55"], "Add lines 54a and 54b. Include the total on Schedule 2 (Form 1040), line 8, or Form 1041, Schedule G, line 8")

    def test_no_duplicate_and_all_lines_present(self):
        ids = [line for line, _ in p.LINE_CAPTIONS]
        self.assertEqual(len(ids), len(set(ids)))
        for n in list(range(1, 52)):
            self.assertIn(str(n), ids)
        for part in ("52a", "52b", "53a", "53b", "54a", "54b", "55"):
            self.assertIn(part, ids)

    def test_every_caption_is_nonempty(self):
        for line, caption in p.LINE_CAPTIONS:
            self.assertTrue(caption.strip(), line)

    def test_tax_lines_name_schedule2_line8(self):
        table = dict(p.LINE_CAPTIONS)
        for line in ("4", "8", "17", "25", "33", "41", "49", "51"):
            self.assertIn("Schedule 2 (Form 1040), line 8", table[line], line)


class RenderTests(unittest.TestCase):
    def test_printed_in_form_order_with_cents(self):
        rows = p.render_lines({"55": "575", "4": "800", "3": "8000.00"})
        self.assertEqual([r.line for r in rows], ["3", "4", "55"])
        self.assertEqual([r.amount for r in rows], ["8000.00", "800.00", "575.00"])

    def test_unknown_line_refused(self):
        with self.assertRaises(p.UnknownLineError):
            p.render_lines({"56": "1.00"})

    def test_print_refusal_has_form_diagnostic(self):
        with self.assertRaises(DiagnosticError) as ctx:
            p.render_lines({"56": "1.00"})
        self.assertEqual(ctx.exception.diagnostic.form, "Form 5329")
        self.assertEqual(ctx.exception.diagnostic.line, "56")

    def test_none_amount_refused_not_printed_as_zero(self):
        with self.assertRaises(p.MissingAmountError):
            p.render_lines({"4": None})

    def test_render_text_has_title_sequence_and_draft_marker(self):
        text = p.render({"4": "800.00"})
        self.assertIn("Form 5329 (2025)", text)
        self.assertIn("Attachment Sequence No. 29", text)
        self.assertIn("DRAFT", text)
        self.assertIn("800.00", text)


class WiringTests(unittest.TestCase):
    def test_printed_schedule2_line8_total_matches_computed_total(self):
        merged = {**part1({"1": "10000.00", "2": "2000.00"}),
                  **part3({"9": "1000.00", "10": "100.00", "11": "200.00", "12": "100.00",
                            "15": "300.00", "ira_value": "5000.00"}),
                  **part9({"52a": "5000.00", "53a": "3000.00", "52b": "2000.00", "53b": "500.00"})}
        total = schedule2_line8(merged)
        self.assertEqual(total, "1429.00")  # 800.00 + 54.00 + 575.00
        printed = p.render_lines(merged)
        printed_tax = [r for r in printed if r.line in ("4", "17", "55")]
        self.assertEqual([r.amount for r in printed_tax], ["800.00", "54.00", "575.00"])


if __name__ == "__main__":
    unittest.main()
