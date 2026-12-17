"""Form 706 Schedule T (taxora/form706_schedule_t.py), hand-checked synthetic figures."""
import unittest
from decimal import Decimal as D

from taxora.form706_schedule_t import schedule_t

Z3 = {"d": "0", "e": "0", "f": "0"}


def run(**kw):
    a = dict(line2_adjusted_gross_estate="4000000.00",
             line6_rows=[{"d": "1000000", "e": "950000", "f": "400000"},
                         {"d": "500000", "e": "450000", "f": "300000"}],
             line8_additional=Z3,
             line10_rows=[{"d": "400000", "e": "400000", "f": "300000"}], line12_additional=Z3,
             line14_rows=[{"d": "900000"}], line16_additional={"d": "0"}, reviewed=True)
    a.update(kw)
    return schedule_t(**a)


class ScheduleTTests(unittest.TestCase):
    def test_totals_and_tests(self):
        r = run()
        self.assertEqual(r["line9"], (D("1500000.00"), D("1400000.00"), D("700000.00")))
        self.assertEqual(r["line13"], (D("400000.00"), D("400000.00"), D("300000.00")))
        self.assertEqual(r["line17"], D("900000.00"))
        self.assertEqual(r["reduction"], D("800000.00"))
        self.assertTrue(r["within_ceiling"])
        # 7b: (1,400,000 + 400,000) = 1,800,000 / 4,000,000 = 45% >= 25%.
        self.assertEqual(r["test_7b_adjusted_value"], D("1800000.00"))
        self.assertTrue(r["test_7b_met"])
        # 7a: 1,800,000 + 900,000 = 2,700,000 / 4,000,000 = 67.5% >= 50%.
        self.assertEqual(r["test_7a_adjusted_value"], D("2700000.00"))
        self.assertTrue(r["test_7a_met"])

    def test_additional_pages_added(self):
        r = run(line8_additional={"d": "100000", "e": "100000", "f": "50000"})
        self.assertEqual(r["line9"][0], D("1600000.00"))
        self.assertEqual(r["reduction"], D("850000.00"))

    def test_ceiling_exceeded_reported(self):
        r = run(line6_rows=[{"d": "3000000", "e": "3000000", "f": "1000000"}])
        self.assertFalse(r["within_ceiling"])
        self.assertEqual(r["excess_over_ceiling"], D("580000.00"))  # 2,000,000 - 1,420,000

    def test_percentage_boundaries(self):
        # Exactly 50% and 25% pass; one cent less fails.
        r = run(line2_adjusted_gross_estate="3600000.00", line6_rows=[{"d": "900000", "e": "900000", "f": "500000"}],
                line10_rows=[], line14_rows=[{"d": "900000"}])
        self.assertTrue(r["test_7a_met"] and r["test_7b_met"])  # 1,800,000 = 50%; 900,000 = 25%
        r = run(line2_adjusted_gross_estate="3600000.01", line6_rows=[{"d": "900000", "e": "900000", "f": "500000"}],
                line10_rows=[], line14_rows=[{"d": "900000"}])
        self.assertFalse(r["test_7a_met"] or r["test_7b_met"])

    def test_refusals(self):
        with self.assertRaises(ValueError):
            run(reviewed=False)
        with self.assertRaises(ValueError):
            run(line2_adjusted_gross_estate="0")
        with self.assertRaisesRegex(ValueError, "cannot exceed full value"):
            run(line6_rows=[{"d": "100", "e": "100", "f": "200"}])
        with self.assertRaisesRegex(ValueError, "negative"):
            run(line14_rows=[{"d": "-1"}])


if __name__ == "__main__":
    unittest.main()
