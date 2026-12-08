import unittest
from decimal import Decimal

from taxora import form1041_print as p
from taxora.diagnostics import DiagnosticError


class Form1041PrintTests(unittest.TestCase):
    def test_render_prints_page_one_and_schedule_b_lines(self):
        result = {"9": Decimal("1000.00"), "16": Decimal("100.00"), "17": Decimal("900.00"),
                  "18": Decimal("0.00"), "19": Decimal("0.00"), "20": Decimal("0.00"),
                  "21": Decimal("100.00"), "22": Decimal("100.00"), "23": Decimal("800.00"),
                  "24": Decimal("80.00"), "schedule_b": {"1": Decimal("900.00"), "6": Decimal("0.00"),
                  "7": Decimal("900.00"), "11": Decimal("0.00"), "13": Decimal("0.00"),
                  "14": Decimal("900.00"), "15": Decimal("0.00")}}
        text = p.render(result, entity_type="other_trust", fileable=False)
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Form 1041 (2025)", text)
        self.assertIn("Schedule B", text)
        self.assertIn("800.00", text)

    def test_missing_required_output_is_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            p.render({}, entity_type="other_trust")
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1041")
        self.assertEqual(ctx.exception.diagnostic.line, "page 1")

    def test_render_prints_schedule_g_tax_lines_when_reviewed(self):
        result = {"9": Decimal("1000.00"), "16": Decimal("100.00"), "17": Decimal("900.00"),
                  "18": Decimal("0.00"), "19": Decimal("0.00"), "20": Decimal("0.00"),
                  "21": Decimal("100.00"), "22": Decimal("100.00"), "23": Decimal("800.00"),
                  "24": Decimal("80.00"), "schedule_g": {"1a": Decimal("80.00"), "9": Decimal("80.00")}}
        text = p.render(result, entity_type="other_trust")
        self.assertIn("Schedule G - Tax Computation", text)
        self.assertIn("Total tax", text)

    def test_schedule_g_total_must_tie_to_page_one_tax(self):
        result = {"9": "1000.00", "16": "100.00", "17": "900.00", "18": "0.00",
                  "19": "0.00", "20": "0.00", "21": "100.00", "22": "100.00",
                  "23": "800.00", "24": "80.00",
                  "schedule_g": {"1a": "80.00", "9": "81.00"}}
        with self.assertRaises(DiagnosticError) as ctx:
            p.render(result, entity_type="other_trust")
        self.assertEqual(ctx.exception.diagnostic.line, "24")


if __name__ == "__main__":
    unittest.main()
