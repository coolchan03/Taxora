"""Schedule C Part II-A (taxora/form990_schedule_c_part2a.py), hand-checked against the form's table."""
import unittest
from decimal import Decimal as D

from taxora.form990_schedule_c_part2a import nontaxable_amount, part2a_averaging, part2a_limits


def lim(**kw):
    a = dict(line1a="10000", line1b="20000", line1d="470000", form4720_filed_4911=None, reviewed=True)
    a.update(kw)
    return part2a_limits(**a)


class Part2ATests(unittest.TestCase):
    def test_table_bands_and_boundaries(self):
        self.assertEqual(nontaxable_amount("500000"), D("100000.00"))        # 20% of 500,000
        self.assertEqual(nontaxable_amount("1000000"), D("175000.00"))       # 100,000 + 15% x 500,000
        self.assertEqual(nontaxable_amount("1500000"), D("225000.00"))       # 175,000 + 10% x 500,000
        self.assertEqual(nontaxable_amount("17000000"), D("1000000.00"))     # 225,000 + 5% x 15,500,000
        self.assertEqual(nontaxable_amount("20000000"), D("1000000.00"))
        self.assertEqual(nontaxable_amount("750000"), D("137500.00"))        # 100,000 + 15% x 250,000

    def test_within_limits(self):
        r = lim()  # 1c = 30,000; 1e = 500,000; 1f = 100,000; 1g = 25,000; 1h = 0; 1i = 0.
        self.assertEqual((r["1c"], r["1e"], r["1f"], r["1g"]), (D("30000.00"), D("500000.00"), D("100000.00"),
                                                                D("25000.00")))
        self.assertEqual((r["1h"], r["1i"]), (D("0.00"), D("0.00")))

    def test_excess_requires_line_1j(self):
        # Grassroots 40,000 against 1g of 25,000 -> 1h = 15,000; 1c = 60,000 under 1f.
        with self.assertRaisesRegex(ValueError, "line 1j"):
            lim(line1a="40000", line1b="20000", line1d="440000")
        r = lim(line1a="40000", line1b="20000", line1d="440000", form4720_filed_4911=True)
        self.assertEqual(r["1h"], D("15000.00"))
        self.assertTrue(r["excess_grassroots"])
        with self.assertRaisesRegex(ValueError, "line 1j"):
            lim(form4720_filed_4911=False)

    def test_averaging(self):
        yrs = {y: {"2a": "100000", "2c": "90000", "2d": "25000", "2f": "20000"} for y in (2022, 2023, 2024, 2025)}
        r = part2a_averaging(years=yrs, reviewed=True)
        self.assertEqual(r["2b"], D("600000.00"))   # 150% of 400,000
        self.assertEqual(r["2e"], D("150000.00"))   # 150% of 100,000
        self.assertTrue(r["lobbying_test_met"] and r["grassroots_test_met"])
        yrs[2025]["2c"] = "300000"                   # 2c total 570,000 still under; make it exceed
        yrs[2025]["2f"] = "100000"                   # 2f total 160,000 over 150,000
        r = part2a_averaging(years=yrs, reviewed=True)
        self.assertTrue(r["lobbying_test_met"])
        self.assertFalse(r["grassroots_test_met"])

    def test_refusals(self):
        with self.assertRaises(ValueError):
            lim(line1a="-1")
        with self.assertRaises(ValueError):
            lim(reviewed=False)
        with self.assertRaisesRegex(ValueError, "four years"):
            part2a_averaging(years={2025: {"2a": "0", "2c": "0", "2d": "0", "2f": "0"}}, reviewed=True)
        bad = {y: {"2a": "0", "2c": "0", "2d": "0"} for y in (2022, 2023, 2024, 2025)}
        with self.assertRaisesRegex(ValueError, "missing"):
            part2a_averaging(years=bad, reviewed=True)


if __name__ == "__main__":
    unittest.main()
