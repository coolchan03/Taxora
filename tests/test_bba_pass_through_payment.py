"""Form 8985 pass-through partner payment (taxora/bba_pass_through_payment.py).
Source: Instructions for Form 8985 (Rev. December 2024), "Example calculation of amount due, penalty, and
interest by pass-through partner"."""
import unittest
from datetime import date
from decimal import Decimal as D

from taxora.bba_pass_through_payment import pass_through_payment

START, PAID = date(2025, 3, 15), date(2028, 4, 1)
PERIODS = [(date(2025, 3, 15), date(2028, 3, 31), "0.025")]


def run(**kw):
    a = dict(kind="audit", total_netted_adjustments="100000.00", highest_rate="0.37",
             penalty_rate="0.20", start=START, paid=PAID, short_term_periods=PERIODS,
             reviewed=True)
    a.update(kw)
    return pass_through_payment(**a)


class PaymentTests(unittest.TestCase):
    def test_instructions_example(self):
        r = run()
        self.assertEqual((r["imputed_underpayment"], r["penalty"], r["iu_and_penalty"]),
                         (D("37000.00"), D("7400.00"), D("44400.00")))
        self.assertEqual(r["days"], 1113)
        self.assertEqual(r["interest"], D("11407.85"))
        # The instructions show whole dollars: 11,408 interest and 55,808 total.
        self.assertEqual(r["interest"].quantize(D("1")), D("11408"))
        self.assertEqual(r["total_due"].quantize(D("1")), D("55808"))

    def test_aar_uses_three_points(self):
        # 2.5% + 3% = 5.5% daily compounded over 1,113 days on 44,400 is less than the audit figure.
        r = run(kind="aar")
        self.assertLess(r["interest"], D("11407.85"))
        self.assertGreater(r["interest"], D("7000.00"))

    def test_rate_change_midway(self):
        # Two periods: the second at 4.5% + 5 points from 2027-01-01.
        r = run(short_term_periods=[(date(2025, 3, 15), date(2026, 12, 31), "0.025"),
                                    (date(2027, 1, 1), date(2028, 3, 31), "0.045")])
        self.assertGreater(r["interest"], D("11407.85"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "gap"):
            run(short_term_periods=[(date(2025, 3, 15), date(2027, 1, 1), "0.025")])
        with self.assertRaisesRegex(ValueError, "overlap"):
            run(short_term_periods=PERIODS + [(date(2026, 1, 1), date(2026, 1, 5), "0.03")])
        with self.assertRaisesRegex(ValueError, "after the interest start"):
            run(paid=START)
        with self.assertRaisesRegex(ValueError, "zero or less"):
            run(total_netted_adjustments="0")
        with self.assertRaisesRegex(ValueError, "kind"):
            run(kind="push")
        with self.assertRaises(ValueError):
            run(highest_rate="1.2")
        with self.assertRaises(ValueError):
            run(penalty_rate="-0.1")
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()
