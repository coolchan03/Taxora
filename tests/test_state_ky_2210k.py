"""Kentucky 2025 Form 2210-K: hand-worked underpayment penalty, exceptions and refusals."""
import os
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import entry_states
from taxora.state_ky_2210k import compute_2210k

ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})


class Kentucky2210KTests(unittest.TestCase):
    def test_hand_worked_four_columns(self):
        # Tax 10,000, prior-year tax 9,000: line 6 90% = 9,000; line 8 = 9,000; line 9 = 2,250 each column.
        # No payments: line 17 grows 2,250 -> 4,500 -> 6,750 -> 9,000.
        # Days: A 61 at 10% -> 38; B 92 at 10% -> 113; C 107 days at 10% plus 15 days at 9% -> 223;
        # D 90 days at 9% -> 200. Total 574.
        r = compute_2210k(tax_liability="10000", prior_year_liability="9000", reviewed=True)
        self.assertEqual((r["4"], r["5"], r["6"], r["7"], r["8"]), (0, 10000, 9000, 9000, 9000))
        self.assertEqual([r[f"9_{c}"] for c in "ABCD"], [2250] * 4)
        self.assertEqual([r[f"17_{c}"] for c in "ABCD"], [2250, 4500, 6750, 9000])
        self.assertEqual([r[f"20_{c}"] for c in "ABCD"], [61, 92, 122, 90])
        self.assertEqual((r["21a_C"], r["21b_C"]), (107, 15))
        self.assertEqual([r[f"22_{c}"] for c in "ABCD"], [38, 113, 223, 200])
        self.assertEqual(r["23"], 574)
        self.assertTrue(r["penalty_required"])
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Kentucky Form 2210-K"))
        self.assertIn("https://revenue.ky.gov/Forms/2210-K%20%282025%29.pdf", r["sources"])

    def test_withholding_split_and_column_a_line_14(self):
        r = compute_2210k(tax_liability="10000", prior_year_liability="9000", withholding="4000", reviewed=True)
        self.assertEqual([r[f"10_{c}"] for c in "ABCD"], [1000] * 4)
        self.assertEqual(r["14_A"], 1000)       # column A line 14 is line 10
        self.assertEqual(r["16_A"], 1250)
        self.assertEqual(r["17_A"], 1250)
        self.assertEqual(r["17_B"], 2500)

    def test_credit_forward_goes_to_column_a_only(self):
        r = compute_2210k(tax_liability="10000", prior_year_liability="9000", credit_forward="500", reviewed=True)
        self.assertEqual([r[f"10_{c}"] for c in "ABCD"], [500, 0, 0, 0])

    def test_higher_income_110_percent(self):
        r = compute_2210k(tax_liability="20000", prior_year_liability="17000", prior_year_ky_agi="160000", reviewed=True)
        self.assertEqual((r["6"], r["7"], r["8"]), (18000, 18700, 18000))
        self.assertTrue(r["higher_income_110_percent"])
        r = compute_2210k(tax_liability="20000", prior_year_liability="17000", prior_year_ky_agi="60000", prior_year_mfs=True, reviewed=True)
        self.assertEqual((r["7"], r["8"]), (17000, 17000))
        self.assertFalse(r["higher_income_110_percent"])

    def test_farmer_and_fisherman_66_two_thirds(self):
        r = compute_2210k(tax_liability="10000", prior_year_liability="9000", farmer_fishing=True, reviewed=True)
        self.assertEqual((r["6"], r["8"]), (6667, 6667))

    def test_small_balance_stops_without_penalty(self):
        r = compute_2210k(tax_liability="10000", prior_year_liability="9000", withholding="9600", reviewed=True)
        self.assertEqual(r["5"], 400)
        self.assertFalse(r["penalty_required"])
        self.assertEqual((r["22_A"], r["23"]), (0, 0))

    def test_exceptions(self):
        r = compute_2210k(tax_liability="10000", prior_year_liability="9000", exception_decedent_estate=True, reviewed=True)
        self.assertFalse(r["penalty_required"])
        self.assertEqual(r["23"], 0)
        r = compute_2210k(tax_liability="10000", prior_year_liability="9000", withholding="9000",
                          exception_prepaid_prior_year=True, reviewed=True)
        self.assertFalse(r["penalty_required"])
        with self.assertRaisesRegex(ValueError, "prior-year prepaid exception"):
            compute_2210k(tax_liability="10000", prior_year_liability="9000", withholding="8000",
                          exception_prepaid_prior_year=True, reviewed=True)
        with self.assertRaisesRegex(ValueError, "farming or fishing"):
            compute_2210k(tax_liability="10000", prior_year_liability="9000", exception_farming_filing=True, reviewed=True)

    def test_payment_date_changes_days_and_penalty(self):
        r = compute_2210k(tax_liability="10000", prior_year_liability="9000", payment_date_a="2025-05-15", reviewed=True)
        self.assertEqual((r["20_A"], r["22_A"]), (30, 18))
        self.assertEqual(r["20_B"], 92)
        with self.assertRaisesRegex(ValueError, "before its due date"):
            compute_2210k(tax_liability="10000", prior_year_liability="9000", payment_date_a="2025-04-01", reviewed=True)

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            compute_2210k(tax_liability="10000", prior_year_liability="9000")
        with self.assertRaisesRegex(ValueError, "annualized"):
            compute_2210k(tax_liability="10000", prior_year_liability="9000", annualized=True, reviewed=True)
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            compute_2210k(tax_liability="-1", prior_year_liability="9000", reviewed=True)
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            compute_2210k(tax_liability="10000", prior_year_liability="9000", payment_date_b="bad", reviewed=True)

    def test_refused_when_switched_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_2210k(tax_liability="10000", prior_year_liability="9000", reviewed=True)

    def test_entry_screen_and_new_rows(self):
        with ON:
            for key in ("KY Schedule P", "KY Schedule J", "KY Form 2210-K"):
                self.assertIn(key, entry_states.FORMS)
                self.assertTrue(entry_states.fields(key))
            result = entry_states.compute("KY Form 2210-K", {"tax_liability": "10000", "prior_year_liability": "9000", "reviewed": "1"})
        self.assertEqual(int(result["23"]), 574)
        self.assertEqual(int(result["17_D"]), 9000)


if __name__ == "__main__":
    unittest.main()
