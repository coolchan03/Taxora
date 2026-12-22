"""Hand-checked synthetic tests for Form 4972."""
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import form4972
from taxora.diagnostics import DiagnosticError


def run(**kw):
    args = {"entire_balance": True, "rolled_over": False, "born_before_1936_qualifies": True,
            "used_before": False, "use_10_year": True, "reviewed": True, **kw}
    return form4972.figure(**args)["lines"]


class Test4972(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, form4972)

    def test_schedule_is_continuous(self):
        for (over, base, rate), (next_over, next_base, _) in zip(form4972.SCHEDULE, form4972.SCHEDULE[1:]):
            self.assertEqual(base + (next_over - over) * rate, next_base)

    def test_ten_year_with_allowance(self):
        # 30,000: allowance 10,000 - 2,000 = 8,000; 22,000 x 10% = 2,200; tax 252.10 x 10.
        out = run(ordinary="30000", capital_gain="1000")
        self.assertEqual((out["16"], out["23"], out["29"], out["30"]), (D("8000"), D("2200"), D("2521.00"), D("2721.00")))

    def test_annuity_and_refusal(self):
        out = run(ordinary="80000", annuity_value="20000")
        # 25 = 10 x tax(10,000); 22 = 20,000, 26 = 2,000, 28 = 10 x tax(2,000) = 2,281.
        self.assertEqual((out["25"], out["28"], out["29"]), (D("14471.00"), D("2281.00"), D("12190.00")))
        with self.assertRaises(DiagnosticError):
            run(rolled_over=True)
