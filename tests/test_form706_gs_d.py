"""Hand-checked synthetic tests for Form 706-GS(D) (2025)."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form706_gs_d import distribution_return

D = Decimal


def dist(value, ratio, item=1, **kw):
    base = {"trust_tin": "00-0000000", "item": item, "date": "2025-06-30", "value": value,
            "inclusion_ratio": ratio}
    base.update(kw)
    return base


EXAMPLE = [dist("10000", "0.250", 1), dist("20000", "0.330", 2), dist("30000", "0.500", 3)]


class GSDTests(unittest.TestCase):
    def test_instructions_line4_example(self):
        # i706gsd example: 8 + 22 + 50 = 80. Line 3 = 2,500 + 6,600 + 15,000 = 24,100.
        out = distribution_return(distributions=EXAMPLE, expenses="200", whole_dollars=True,
                                  payment_7004="10000", reviewed=True)
        self.assertEqual(out["3"], D("24100.00"))
        self.assertEqual(out["4"], D("80"))
        self.assertEqual(out["5"], D("24020.00"))
        self.assertEqual(out["7"], D("9608.00"))
        self.assertEqual(out["9"], D("0.00"))
        self.assertEqual(out["10a"], D("392.00"))

    def test_cents_and_tax_due(self):
        out = distribution_return(distributions=EXAMPLE, expenses="200", reviewed=True)
        self.assertEqual(out["4"], D("80.33"))   # 8.33 + 22.00 + 50.00
        self.assertEqual(out["7"], D("9607.87"))  # 24,019.67 x 40% = 9,607.868
        self.assertEqual(out["9"], D("9607.87"))

    def test_consideration_and_zero_ratio(self):
        out = distribution_return(distributions=[dist("5000", "1.000", consideration="1000"),
                                                 dist("9000", "0.000", 2)], reviewed=True)
        self.assertEqual(out["3"], D("4000.00"))
        self.assertEqual(out["7"], D("1600.00"))
        self.assertEqual(out["zero_ratio_omitted"], [{"trust_tin": "00-0000000", "item": 2}])
        none = distribution_return(distributions=[dist("9000", "0.000")], reviewed=True)
        self.assertFalse(none["filing_required"])
        self.assertEqual(none["7"], D("0.00"))

    def test_refusals(self):
        for kw in ({"distributions": []}, {"distributions": [dist("1", "0.5")]},
                   {"distributions": [dist("1", "0.500", date="2026-01-01")]},
                   {"distributions": [dist("1", "0.500", consideration="2")]},
                   {"distributions": [dist("100", "0.100")], "expenses": "5000"},
                   {"distributions": EXAMPLE, "reviewed": False},
                   {"distributions": [dist("1", "0.500", trust_tin="")]}):
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                distribution_return(**{"reviewed": True, **kw})


if __name__ == "__main__":
    unittest.main()
