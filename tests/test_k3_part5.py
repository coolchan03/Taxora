"""K-3 Part V (taxora/k3_part5.py), hand-checked."""
import unittest
from decimal import Decimal as D

from taxora.k3_part5 import part5


def row(**kw):
    a = dict(e="10000.00", f="8000.00", g="1.25", j_qualified=True, pfic_as_to_partner=False)
    a.update(kw)
    return a


class Part5Tests(unittest.TestCase):
    def test_conversion_and_split(self):
        r = part5(rows=[row(), row(e="500.00", f="500.00", g="0.0071", j_qualified=False)], reviewed=True)
        # Row A: 10,000 x 1.25 = 12,500; 8,000 x 1.25 = 10,000 (qualified).
        self.assertEqual((r["rows"][0]["h"], r["rows"][0]["i"]), (D("12500.00"), D("10000.00")))
        # Row B: 500 x 0.0071 = 3.55 (both columns), nonqualified -> ordinary.
        self.assertEqual((r["rows"][1]["h"], r["rows"][1]["i"]), (D("3.55"), D("3.55")))
        self.assertEqual((r["total_h"], r["total_i"]), (D("12503.55"), D("10003.55")))
        self.assertEqual((r["qualified_dividends"], r["ordinary_dividends"]), (D("10000.00"), D("3.55")))

    def test_pfic_overrides_qualified(self):
        r = part5(rows=[row(pfic_as_to_partner=True)], reviewed=True)
        self.assertEqual((r["qualified_dividends"], r["ordinary_dividends"]), (D("0.00"), D("10000.00")))

    def test_half_up_rounding(self):
        # 1.00 x 0.005 = 0.005 -> 0.01 half-up.
        r = part5(rows=[row(e="1.00", f="1.00", g="0.005")], reviewed=True)
        self.assertEqual(r["rows"][0]["h"], D("0.01"))

    def test_refusals(self):
        for bad in (row(g="0"), row(g="1.123456789"), row(f="10000.01"), row(e="-1", f="0"),
                    row(j_qualified=None)):
            with self.assertRaises(ValueError):
                part5(rows=[bad], reviewed=True)
        with self.assertRaises(ValueError):
            part5(rows=[row()] * 16, reviewed=True)
        with self.assertRaises(ValueError):
            part5(rows=[row()], reviewed=False)


if __name__ == "__main__":
    unittest.main()
