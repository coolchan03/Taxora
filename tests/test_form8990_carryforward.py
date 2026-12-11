"""Form 8990 carryforward across years (item 75 draft). Source: f8990--2025.pdf Part I captions lines 2, 5,
25, 26, 29, 31. Line 30 rule is an interpretation (see module docstring). Hand traces in each test."""
import unittest
from taxora.form8990_carryforward import roll, Form8990Error


class Carryforward(unittest.TestCase):
    def test_disallowed_carried_to_next_year(self):
        # Year 1: line 1 = 1,000; ATI 2,000 x 30% = 600 -> line 29 = 600; line 5 = 1,000; line 30 = 600;
        # line 31 = 400 carried. Year 2: line 2 = 400; line 1 = 0; ATI 4,000 x 30% = 1,200;
        # line 5 = 400; line 29 = 1,200; line 30 = 400; line 31 = 0.
        r = roll([{"line1": "1000.00", "adjusted_taxable_income": "2000.00", "applicable_percentage": "0.30"},
                  {"line1": "0.00", "adjusted_taxable_income": "4000.00", "applicable_percentage": "0.30"}])
        y1, y2 = r["years"]
        self.assertEqual((y1["line30"], y1["line31"]), ("600.00", "400.00"))
        self.assertEqual((y2["line2"], y2["line30"], y2["line31"]), ("400.00", "400.00", "0.00"))
        self.assertEqual(r["carryforward_out"], "0.00")

    def test_no_disallowance_when_within_limit(self):
        r = roll([{"line1": "100.00", "adjusted_taxable_income": "1000.00", "applicable_percentage": "0.30"}])
        self.assertEqual((r["years"][0]["line30"], r["years"][0]["line31"]), ("100.00", "0.00"))

    def test_invalid_percentage_refused(self):
        with self.assertRaises(Form8990Error):
            roll([{"line1": "1.00", "adjusted_taxable_income": "1.00", "applicable_percentage": "1.5"}])

    def test_negative_line_refused(self):
        with self.assertRaises(Form8990Error):
            roll([{"line1": "-1.00", "adjusted_taxable_income": "1.00", "applicable_percentage": "0.30"}])


if __name__ == "__main__":
    unittest.main()
