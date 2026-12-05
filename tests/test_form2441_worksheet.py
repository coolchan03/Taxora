"""Form 2441 (2025) Credit Limit Worksheet (line 10), from the 2025 instructions.

Expected values are worked by hand from the worksheet lines in i2441--2025.pdf.
"""
import unittest

from taxora.form2441_worksheet import Form2441WorksheetError, credit_limit


class CreditLimitWorksheetTests(unittest.TestCase):
    def test_line10_is_line18_less_credits(self):
        r = credit_limit(form1040_line18="4000.00", schedule3_line1="150.00", form8978_line14="50.00")
        self.assertEqual(r["3"], "3800.00")
        self.assertEqual(r["10"], "3800.00")
        self.assertTrue(r["allowed"])

    def test_zero_or_less_stops_the_credit(self):
        r = credit_limit(form1040_line18="250.00", schedule3_line1="300.00")
        self.assertEqual(r["3"], "-50.00")
        self.assertEqual(r["10"], "0.00")
        self.assertFalse(r["allowed"])

    def test_exactly_zero_stops_the_credit(self):
        r = credit_limit(form1040_line18="300.00", schedule3_line1="300.00")
        self.assertFalse(r["allowed"])

    def test_negative_input_refused(self):
        with self.assertRaises(Form2441WorksheetError):
            credit_limit(form1040_line18="-1")


if __name__ == "__main__":
    unittest.main()
