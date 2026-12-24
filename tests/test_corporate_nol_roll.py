"""Corporate NOL carryover roll-forward (Form 1120 line 29a, 80% limit; review-only)."""
import unittest
from decimal import Decimal
from taxora.corporate_nol_roll import eligible_vintages_2025, roll_forward


class NolRollTests(unittest.TestCase):
    def test_use_limited_to_80_percent_of_base(self):
        # Base 100,000; 80% = 80,000; prior 120,000 -> use 80,000, carry 40,000.
        r = roll_forward(prior_balance="120000.00", base="100000.00", generated="0.00")
        self.assertEqual(r["used"], Decimal("80000.00"))
        self.assertEqual(r["carryover_out"], Decimal("40000.00"))

    def test_use_limited_to_available_balance(self):
        r = roll_forward(prior_balance="5000.00", base="100000.00", generated="0.00")
        self.assertEqual(r["used"], Decimal("5000.00"))
        self.assertEqual(r["carryover_out"], Decimal("0.00"))

    def test_generated_loss_added_to_carryover(self):
        r = roll_forward(prior_balance="0.00", base="-30000.00", generated="30000.00")
        self.assertEqual(r["used"], Decimal("0.00"))
        self.assertEqual(r["carryover_out"], Decimal("30000.00"))

    def test_negative_base_uses_nothing(self):
        r = roll_forward(prior_balance="10000.00", base="-1.00", generated="0.00")
        self.assertEqual(r["used"], Decimal("0.00"))

    def test_negative_input_refused(self):
        with self.assertRaises(ValueError):
            roll_forward(prior_balance="-1.00", base="100.00", generated="0.00")

    def test_pre_2018_expiration_boundary_and_indefinite_post_2017(self):
        out = eligible_vintages_2025([
            {"origin_year": 2004, "amount": "10"},
            {"origin_year": 2005, "amount": "20"},
            {"origin_year": 2018, "amount": "30"},
            {"origin_year": 2024, "amount": "40"},
        ])
        self.assertEqual(out["expired"], [{"origin_year": 2004, "amount": Decimal("10.00")}])
        self.assertEqual(out["eligible"], [
            {"origin_year": 2005, "amount": Decimal("20.00")},
            {"origin_year": 2018, "amount": Decimal("30.00")},
            {"origin_year": 2024, "amount": Decimal("40.00")},
        ])

    def test_invalid_vintage_refused(self):
        for rows in (
            [{"origin_year": 2025, "amount": "1"}],
            [{"origin_year": 2010, "amount": "1"}, {"origin_year": 2010, "amount": "2"}],
            [{"origin_year": 2010, "amount": "0"}],
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                eligible_vintages_2025(rows)


if __name__ == "__main__":
    unittest.main()
