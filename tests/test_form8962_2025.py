"""Form 8962 (2025) rough draft: annual reconciliation lines 24-29 and the line 5 percentage."""
import unittest

from taxora.form8962_2025 import Form8962Error, premium_tax_credit as p


def run(**kw):
    base = dict(line1_family_size=2, line2a_magi="30000.00", line4_fpl="21150.00",
                line7_applicable_pct="0.0200", line24_total_ptc="1000.00", line25_advance="800.00",
                line28_repayment_limit="500.00")
    base.update(kw)
    return p(**base)


class Form8962Draft(unittest.TestCase):
    def test_net_ptc_to_schedule3(self):
        r = run()
        # line 26 = 1,000 - 800 = 200 -> Schedule 3 line 9
        self.assertEqual((r["26"], r["27"], r["schedule3_line9"]), ("200.00", "0.00", "200.00"))

    def test_excess_advance_capped_by_limit(self):
        r = run(line24_total_ptc="500.00", line25_advance="1200.00", line28_repayment_limit="300.00")
        # line 27 = 700; line 29 = min(700, 300) = 300 -> Schedule 2 line 1a
        self.assertEqual((r["27"], r["29"], r["schedule2_line1a"]), ("700.00", "300.00", "300.00"))

    def test_percentage_and_annual_contribution(self):
        r = run()
        # line 5 = 30,000 / 21,150 x 100 = 141.84 -> 142 ; line 8a = 30,000 x 0.02 = 600.00 ; 8b = 50.00
        self.assertEqual((r["5"], r["8a"], r["8b"]), ("142", "600.00", "50.00"))

    def test_refusals(self):
        with self.assertRaises(Form8962Error):
            run(line1_family_size=0)
        with self.assertRaises(Form8962Error):
            run(line4_fpl="0")
        with self.assertRaises(Form8962Error):
            run(line7_applicable_pct="2")


if __name__ == "__main__":
    unittest.main()
