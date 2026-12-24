"""Hand-checked tests for Form 2210-F (2025), taxora/form2210f_2025.py (f2210f--2025, i2210f--2025)."""
import unittest
from datetime import date
from decimal import Decimal as D

from taxora.form2210f_2025 import form2210f


def run(**kw):
    base = dict(tax_after_credits="9000", other_taxes="3000", refundable_credits="0", withholding="0",
                prior_year_tax="10000", payments=[(date(2025, 12, 1), "2000")], paid_on=date(2026, 3, 1),
                qualifies_as_farmer_or_fisher=True, reviewed=True)
    base.update(kw)
    return form2210f(**base)


class Form2210F(unittest.TestCase):
    def test_penalty(self):
        # Line 6 12,000 x 0.667 = 8,004 (under the 10,000 prior-year tax); paid by January 15:
        # 2,000; line 13 6,004; paid March 1: 45 days; 6,004 x 45 / 365 x 0.07 = 51.82.
        r = run()
        self.assertEqual((r["7"], r["11"], r["12"], r["13"], r["15"], r["16"]),
                         (D("8004.00"), D("8004.00"), D("2000.00"), D("6004.00"), 45, D("51.82")))

    def test_no_penalty_and_waiver(self):
        self.assertEqual(run(withholding="8100")["reason"], "line 8 is at least line 11")
        self.assertEqual(run(tax_after_credits="500", other_taxes="0")["penalty"], D("0.00"))
        r = run(paid_on=None)          # unpaid: April 15, 2026, 90 days
        self.assertEqual((r["15"], r["16"]), (90, D("103.63")))
        self.assertEqual(run(waiver_amount="20")["penalty"], D("31.82"))
        with self.assertRaisesRegex(ValueError, "farmers and fishers"):
            run(qualifies_as_farmer_or_fisher=False)


if __name__ == "__main__":
    unittest.main()
