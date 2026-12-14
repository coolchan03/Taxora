"""Form 1065 partner outside basis roll-forward. Synthetic amounts only.

Source: references/federal/irs/2025/i1065sk1--2025.pdf, Item K1 (liability shares) and Item L
(tax-basis capital account increases and decreases).
"""
import unittest
from decimal import Decimal

from taxora.form1065_outside_basis import outside_basis_rollforward, tie_ending_basis

BASE = dict(
    beginning_basis="1000.00", cash_contributed="200.00", property_contributed_basis="0.00",
    share_ordinary_income="500.00", share_separately_stated_income="100.00",
    share_ordinary_loss="0.00", share_separately_stated_loss="0.00",
    cash_distributions="150.00", property_distributions_basis="0.00",
    liabilities_increase="50.00", liabilities_decrease="0.00",
)


class OutsideBasisTests(unittest.TestCase):
    def test_rollforward_adds_contributions_income_and_liability_increase(self):
        out = outside_basis_rollforward(BASE)
        self.assertEqual(out["increases"], Decimal("850.00"))
        self.assertEqual(out["decreases"], Decimal("150.00"))
        self.assertEqual(out["ending_basis"], Decimal("1700.00"))
        self.assertEqual(tie_ending_basis(out), [])

    def test_losses_and_liability_decrease_reduce_basis(self):
        kw = dict(BASE, share_ordinary_income="0.00", share_separately_stated_income="0.00",
                  share_ordinary_loss="300.00", liabilities_increase="0.00",
                  liabilities_decrease="25.00")
        out = outside_basis_rollforward(kw)
        self.assertEqual(out["ending_basis"], Decimal("1000.00") + Decimal("200.00")
                         - Decimal("300.00") - Decimal("150.00") - Decimal("25.00"))

    def test_blank_input_refused(self):
        kw = dict(BASE, cash_contributed=None)
        with self.assertRaises(ValueError):
            outside_basis_rollforward(kw)

    def test_negative_ending_basis_is_blocker(self):
        kw = dict(BASE, beginning_basis="0.00", share_ordinary_income="0.00",
                  share_separately_stated_income="0.00", cash_contributed="0.00",
                  share_ordinary_loss="100.00")
        diags = tie_ending_basis(outside_basis_rollforward(kw))
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].line, "Ending outside basis")


if __name__ == "__main__":
    unittest.main()
