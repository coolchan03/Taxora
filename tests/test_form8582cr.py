"""Hand-checked synthetic tests for Form 8582-CR with a flat 10% tax."""
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import form8582cr


def run(credits, **kw):
    args = {"filing_status": "single", "taxable_income": "90000", "net_passive_income": "1000",
            "magi": "120000", "form8582_line9": "5000", "tax_of": lambda x: x / 10, "reviewed": True, **kw}
    return form8582cr.limit(credits, **args)


class Test8582CR(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, form8582cr)

    def test_active_participation(self):
        # 6 = 100; 12 = 15,000; 14 = 10,000; 15 = 1,000; allowed 100 + 1,000.
        out = run({"1a": "3000"})
        self.assertEqual((out["lines"]["16"], out["lines"]["37"], out["unallowed"]), (D("1000"), D("1100"), D("1900")))

    def test_low_income_housing_after_1989(self):
        # 35 = tax on 20,000 = 2,000 less line 16 (1,000).
        out = run({"1a": "1000", "3a": "5000"})
        self.assertEqual((out["lines"]["16"], out["lines"]["36"], out["lines"]["37"]),
                         (D("1000"), D("1000"), D("2100")))

    def test_separate_lived_together_and_small_credit(self):
        self.assertEqual(run({"1a": "3000"}, filing_status="mfs", lived_with_spouse=True)["lines"]["37"], D("100"))
        self.assertEqual(run({"4a": "40"})["lines"]["37"], D("40"))
