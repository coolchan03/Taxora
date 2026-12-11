"""Item 84 draft: Louisiana IT-540 settlement lines (explicit inputs). Source: IT540WEB-BC-2025-F.pdf
(line 13, 22, 24, 25, 31, 32, 34, 39 printed rules). Line 19 and 20 are inputs (instructions not transcribed)."""
import unittest
from taxora.state_la import individual_settlement, LaInvalidInput


class LaSettlement(unittest.TestCase):
    def test_amount_owed(self):
        # line 11 = 3,000; line 12 = 0 -> line 13 = 3,000; line 19 = 3,000 -> line 22 = 3,000; line 24 = 3,000.
        # line 27 withholding 1,000 -> line 31 = 1,000; line 39 = 3,000 - 1,000 = 2,000; line 32 = 0.
        r = individual_settlement(line11="3000", line19="3000", line27="1000")
        self.assertEqual((r["line13"], r["line24"], r["line31"], r["line39"], r["line32"]),
                         ("3000", "3000", "1000", "2000", "0"))

    def test_overpayment_with_adjusted_line34(self):
        # line 24 = 1,000; line 31 = 1,500 -> line 32 = 500; line 33 = 200 -> line 34 = 300.
        r = individual_settlement(line11="1000", line19="1000", line27="1500", line33="200")
        self.assertEqual((r["line32"], r["line34"], r["line39"]), ("500", "300", "0"))

    def test_line25_defaults_to_line20(self):
        r = individual_settlement(line11="0", line19="0", line20="400", line27="0")
        self.assertEqual(r["line31"], "400")

    def test_negative_input_refused(self):
        with self.assertRaises(LaInvalidInput):
            individual_settlement(line11="-1", line19="0")


if __name__ == "__main__":
    unittest.main()
