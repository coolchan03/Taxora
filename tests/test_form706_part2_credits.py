"""Form 706 Part II lines 13-23a (taxora/form706_part2_credits.py). Hand-checked values.
Source: f706--2025.pdf Part II; i706--2025.pdf Schedule P line 9."""
import unittest
from decimal import Decimal as D

from taxora.form706_part2_credits import part2_credits


def run(**kw):
    a = dict(line12="1000000.00", line13="0", line14="0", line15="0", line16="0", line19="0",
             line21="0", reviewed=True)
    a.update(kw)
    return part2_credits(**a)


class Part2CreditsTests(unittest.TestCase):
    def test_hand_case_tax_due(self):
        # 12 = 1,000,000; credits 100,000 + 50,000 + 5,000 + 0 = 155,000 -> 18 = 845,000;
        # GST 20,000 -> 20 = 865,000; prior payments 800,000 -> due 65,000.
        r = run(line13="100000.00", line14="50000.00", line15="5000.00", line19="20000.00",
                line21="800000.00")
        self.assertEqual((r["17"], r["18"], r["20"], r["22"], r["23a"]),
                         (D("155000.00"), D("845000.00"), D("865000.00"), D("65000.00"), D("0.00")))

    def test_overpayment(self):
        r = run(line21="1010000.00")
        self.assertEqual((r["22"], r["23a"]), (D("0.00"), D("10000.00")))

    def test_ties_to_estate_tax_line_12(self):
        from taxora.form706_tax import estate_tax
        e = estate_tax({"1": "20000000.00", "2": "0", "3b": "0", "4": "0", "7": "0",
                        "9a": "13990000.00", "9b": "0", "9c": "0", "10": "0"})
        r = part2_credits(line12=e["12"], line13="0", line14="0", line15="0", line16="0",
                          line19="0", line21="0", reviewed=True)
        # 2,404,000.0000 from the Table A math rounds to 2,404,000.00 (hand check: 20,000,000 tax
        # 7,945,800 less credit 5,541,800).
        self.assertEqual(r["18"], D("2404000.00"))

    def test_refuses_credit_over_tax_and_line_13_over_cap(self):
        with self.assertRaisesRegex(ValueError, "line 17"):
            run(line13="600000.00", line14="400000.01")
        # Schedule P line 9 cap (line 13 <= line 12 - line 15) is the same test as line 17 <= 12.
        with self.assertRaisesRegex(ValueError, "line 17"):
            run(line13="900000.00", line15="200000.00")

    def test_refuses_missing_negative_unreviewed(self):
        with self.assertRaises(ValueError):
            run(line14=None)
        with self.assertRaises(ValueError):
            run(line16="-1.00")
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()
