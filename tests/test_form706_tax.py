"""Form 706 Part 2 tax computation lines 1-12. Synthetic amounts only.

Sources: references/federal/irs/2025/f706--2025.pdf (Part 2 lines 1-12); i706--2025.pdf (Table A
unified rate schedule; basic exclusion $13,990,000; basic credit $5,541,800).
"""
import unittest
from decimal import Decimal

from taxora.form706_tax import estate_tax

BASE = {"1": "20000000", "2": "1000000", "3b": "0", "4": "0", "7": "0",
        "9a": "13990000", "9b": "0", "9c": "0", "10": "0"}


class EstateTaxTests(unittest.TestCase):
    def test_taxable_estate_line_flow(self):
        out = estate_tax(BASE)
        self.assertEqual(out["3c"], Decimal("19000000.00"))
        self.assertEqual(out["5"], Decimal("19000000.00"))
        # Table A tax on 19,000,000 = 345,800 + 40% of 18,000,000
        self.assertEqual(out["6"], Decimal("345800") + Decimal("0.40") * Decimal("18000000"))
        self.assertEqual(out["12"], out["8"] - out["11"])

    def test_basic_exclusion_gives_basic_credit(self):
        # Table A on 13,990,000 = 5,541,800 (i706 basic credit amount for 2025).
        self.assertEqual(estate_tax(dict(BASE))['9e'], Decimal('5541800.00'))

    def test_credit_limited_to_tax_and_line12_not_negative(self):
        out = estate_tax(dict(BASE, **{"1": "5000000", "2": "0"}))
        self.assertEqual(out["12"], Decimal("0.00"))

    def test_line10_cap_enforced(self):
        with self.assertRaises(ValueError):
            estate_tax(dict(BASE, **{"10": "6001"}))

    def test_missing_line_refused(self):
        kw = dict(BASE)
        kw["4"] = None
        with self.assertRaises(ValueError):
            estate_tax(kw)


if __name__ == "__main__":
    unittest.main()
