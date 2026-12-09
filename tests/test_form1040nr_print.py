import unittest
from decimal import Decimal

from taxora.form1040nr_print import render
from taxora.diagnostics import DiagnosticError


class Form1040NRPrintTests(unittest.TestCase):
    def test_render_prints_reviewed_income_lines(self):
        result = {line: Decimal("0.00") for line in (
            "1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1z",
            "2b", "3b", "4b", "5b", "7a", "8", "9", "10", "11a", "11b")}
        result.update({"1a": Decimal("50000.00"), "1z": Decimal("50000.00"),
                       "9": Decimal("51000.00"), "11a": Decimal("51000.00"),
                       "11b": Decimal("51000.00"), "non_effectively_connected": Decimal("0.00")})
        text = render(result, fileable=False)
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Form 1040-NR (2025)", text)
        self.assertIn("51000.00", text)
        self.assertIn("Effectively connected", text)
        with self.assertRaises(DiagnosticError) as ctx:
            render(result, fileable=True)
        self.assertEqual(ctx.exception.diagnostic.line, "output format")

    def test_render_accepts_composed_return_and_prints_supported_tax_and_settlement_lines(self):
        income = {line: Decimal("0.00") for line in (
            "1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1z", "2b",
            "3b", "4b", "5b", "7a", "8", "9", "10", "11a", "11b")}
        income["non_effectively_connected"] = Decimal("0.00")
        lines = {"11b": Decimal("51000.00"), "12": Decimal("10000.00"),
                 "13a": Decimal("0.00"), "13b": Decimal("0.00"),
                 "13c": Decimal("0.00"), "14": Decimal("10000.00"),
                 "15": Decimal("41000.00"), "3a": Decimal("0.00"),
                 "16": Decimal("4685.00"), "17": Decimal("0.00"),
                 "18": Decimal("4685.00"), "19": Decimal("0.00"),
                 "20": Decimal("0.00"), "21": Decimal("0.00"),
                 "22": Decimal("4685.00"), "23a": Decimal("0.00"),
                 "23b": Decimal("0.00"), "23c": Decimal("0.00"),
                 "23d": Decimal("0.00"), "24": Decimal("4685.00"),
                 "25a": Decimal("5000.00"), "25b": Decimal("0.00"),
                 "25c": Decimal("0.00"), "25d": Decimal("5000.00"),
                 "25e": Decimal("0.00"), "25f": Decimal("0.00"),
                 "25g": Decimal("0.00"), "26": Decimal("0.00"),
                 "27": Decimal("0.00"), "28": Decimal("0.00"),
                 "29": Decimal("0.00"), "30": Decimal("0.00"),
                 "31": Decimal("0.00"), "32": Decimal("0.00"),
                 "33": Decimal("5000.00"), "34": Decimal("315.00"),
                 "35a": Decimal("315.00"), "36": Decimal("0.00"),
                 "37": Decimal("0.00"), "38": Decimal("0.00")}
        text = render({"income_lines": income, "lines": lines})
        self.assertIn("Line 12", text)
        self.assertIn("Line 16", text)
        self.assertIn("Line 24", text)
        self.assertIn("Line 33", text)
        self.assertIn("Line 34", text)
        self.assertIn("Line 37", text)
        self.assertLess(text.index("Line 2b"), text.index("Line 3a"))
        self.assertLess(text.index("Line 3a"), text.index("Line 3b"))

    def test_missing_line_is_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            render({}, fileable=True)
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040-NR")

    def test_composed_tax_line_requires_complete_taxable_income_chain(self):
        income = {line: Decimal("0.00") for line in (
            "1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1z", "2b",
            "3b", "4b", "5b", "7a", "8", "9", "10", "11a", "11b")}
        income["non_effectively_connected"] = Decimal("0.00")
        with self.assertRaises(DiagnosticError) as ctx:
            render({"income_lines": income, "lines": {"3a": 0, "16": 0}})
        self.assertEqual(ctx.exception.diagnostic.line, "12-16")


if __name__ == "__main__":
    unittest.main()
