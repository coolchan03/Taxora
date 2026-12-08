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

    def test_missing_line_is_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            render({}, fileable=True)
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040-NR")


if __name__ == "__main__":
    unittest.main()
