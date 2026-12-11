"""Item 21 draft: Form 6251 line 8 (AMT foreign tax credit) is an explicit input subtracted in line 9.
Source: f6251--2025.pdf page 1, line 8 "Alternative minimum tax foreign tax credit (see instructions)",
line 9 "Subtract line 8 from line 7"; line 11 = line 9 minus Form 1040 line 16 (regular tax)."""
import unittest
from taxora.amt_6251 import amt_2025, AmtError


def run(**kw):
    base = dict(filing_status="single", agi="100000.00", line14="0.00", sch1a37="0.00",
                salt_addback="0.00", refund="0.00", nol="0.00", regular_tax="0.00",
                other_adjustments={}, net_capital_gain="0.00", qualified_dividends="0.00")
    base.update(kw)
    return amt_2025(**base)


class Line8(unittest.TestCase):
    def test_no_credit_line9_equals_line7(self):
        r = run()
        self.assertEqual(r["line8"], "0.00")
        self.assertEqual(r["line9"], r["line7"])

    def test_credit_reduces_line9_and_line11(self):
        base = run(regular_tax="1000.00")
        r = run(regular_tax="1000.00", amt_foreign_tax_credit="500.00")
        self.assertEqual(r["line8"], "500.00")
        self.assertEqual(r["line9"], f"{float(base['line9']) - 500:.2f}")
        self.assertEqual(r["line11"], f"{max(0.0, float(base['line9']) - 500 - 1000):.2f}")

    def test_negative_credit_refused(self):
        with self.assertRaises(AmtError):
            run(amt_foreign_tax_credit="-1.00")


if __name__ == "__main__":
    unittest.main()
