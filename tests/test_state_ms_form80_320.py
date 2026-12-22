import hashlib
import os
import unittest
from decimal import Decimal
from unittest import mock

from taxora.state_ms_form80_320 import FORM_SHA256, MississippiForm80320Error, compute_80_320
from taxora.reference_files import reference_path

ROOT = reference_path("state-local", "US-MS", "2025")
FORM = ROOT / "80320258.pdf"


def _columns(paid, months):
    return {col: {"withheld_or_paid": p, "months": m}
            for col, p, m in zip("ABCD", paid, months)}


def _worked_example(**overrides):
    """Synthetic copy of the printed Form 80-320 example (instructions page 3): 2025 liability 6520, 2024 liability 4510."""
    args = dict(liability_2025="6520.00", liability_2024="4510.00",
                installments=_columns(["1500.00", "1000.00", "500.00", "0.00"], [2, 3, 4, 3]),
                balance_due="0", late_filing_months=0, late_payment_months=0)
    args.update(overrides)
    return args


class Mississippi80320Tests(unittest.TestCase):
    def test_printed_example_underestimate_lines_reproduce(self):
        result = compute_80_320(**_worked_example())
        self.assertEqual(result["line2"], Decimal("5216.00"))
        self.assertEqual(result["line4"], Decimal("4510.00"))
        cols = result["installments"]
        self.assertEqual([cols[c]["line5"] for c in "ABCD"], [Decimal("1127.50")] * 4)
        self.assertEqual([cols[c]["line8"] for c in "ABCD"],
                         [Decimal("-372.50"), Decimal("-245.00"), Decimal("382.50"), Decimal("1510.00")])
        self.assertEqual([cols[c]["line10"] for c in "ABCD"],
                         [Decimal("0.00"), Decimal("0.00"), Decimal("7.65"), Decimal("22.65")])
        self.assertEqual(result["line11"], Decimal("30.30"))
        self.assertEqual(result["line19"], Decimal("30.30"))

    def test_liability_at_or_below_200_has_no_underestimate_interest(self):
        result = compute_80_320(**_worked_example(liability_2025="200.00", liability_2024="0.00"))
        self.assertEqual(result["line11"], Decimal("0"))
        self.assertIn("$200 or less", result["threshold_note"])

    def test_home_buyer_penalty_is_ten_percent_of_entered_withdrawal(self):
        result = compute_80_320(**_worked_example(liability_2025="0", liability_2024="0",
                                                  unqualified_home_withdrawal="500.00"))
        self.assertEqual(result["line12"], Decimal("50.00"))
        self.assertEqual(result["line19"], Decimal("50.00"))

    def test_late_filing_and_late_payment_hand_checked(self):
        # Balance 1000: late filing 2 months = 10% of 1000 = 100 (above the $100 minimum, below the 25% cap).
        # Late payment 4 months = 2% interest (20) + 2% penalty (20) = 40. Line 19 = 100 + 40 = 140.
        result = compute_80_320(**_worked_example(liability_2025="0", liability_2024="0",
                                                  balance_due="1000.00", late_filing_months=2,
                                                  late_payment_months=4))
        self.assertEqual(result["line14"], Decimal("100.00"))
        self.assertEqual(result["line16"], Decimal("20.00"))
        self.assertEqual(result["line17"], Decimal("20.00"))
        self.assertEqual(result["line18"], Decimal("40.00"))
        self.assertEqual(result["line19"], Decimal("140.00"))

    def test_penalties_stop_at_25_percent_cap(self):
        result = compute_80_320(**_worked_example(liability_2025="0", liability_2024="0",
                                                  balance_due="1000.00", late_filing_months=10,
                                                  late_payment_months=60))
        self.assertEqual(result["line14"], Decimal("250.00"))
        self.assertEqual(result["line17"], Decimal("250.00"))
        self.assertEqual(result["line16"], Decimal("300.00"))

    def test_no_balance_means_no_late_charges(self):
        result = compute_80_320(**_worked_example(late_filing_months=5, late_payment_months=5))
        self.assertEqual(result["line19"], Decimal("30.30"))

    def test_minimum_and_cap_conflict_is_refused(self):
        with self.assertRaisesRegex(MississippiForm80320Error, "minimum and the 25% cap conflict"):
            compute_80_320(**_worked_example(liability_2025="0", liability_2024="0",
                                             balance_due="300.00", late_filing_months=1))

    def test_line_3_zero_with_liability_over_200_is_refused(self):
        with self.assertRaisesRegex(MississippiForm80320Error, "line 3 is zero"):
            compute_80_320(**_worked_example(liability_2024="0"))

    def test_quarter_that_does_not_split_into_cents_is_refused(self):
        with self.assertRaisesRegex(MississippiForm80320Error, "whole-cent"):
            compute_80_320(**_worked_example(liability_2024="4510.01", liability_2025="6520.01"))

    def test_exceptions_are_refused_not_computed(self):
        with self.assertRaisesRegex(MississippiForm80320Error, "farming or fishing"):
            compute_80_320(**_worked_example(farming_or_fishing_exception=True))
        with self.assertRaisesRegex(MississippiForm80320Error, "after due date"):
            compute_80_320(**_worked_example(filed_after_due_exception=True))

    def test_negative_amounts_and_bad_months_refused(self):
        with self.assertRaisesRegex(MississippiForm80320Error, "cannot be negative"):
            compute_80_320(**_worked_example(liability_2025="-1"))
        with self.assertRaisesRegex(MississippiForm80320Error, "whole number of months"):
            compute_80_320(**_worked_example(late_payment_months=-1))
        bad = _worked_example()
        bad["installments"]["B"]["months"] = 2.5
        with self.assertRaisesRegex(MississippiForm80320Error, "whole number of months"):
            compute_80_320(**bad)

    def test_missing_and_incomplete_inputs_refused(self):
        with self.assertRaisesRegex(MississippiForm80320Error, "Missing"):
            compute_80_320(**_worked_example(balance_due=None))
        with self.assertRaisesRegex(MississippiForm80320Error, "columns A, B, C and D"):
            compute_80_320(**_worked_example(installments=_columns(["0", "0", "0"], [1, 1, 1])))

    def test_pinned_hash_matches_the_pin_file(self):
        self.assertEqual(FORM_SHA256, "9c2c621d0a9f8927f0fd71d954a12998f6420af1e1b0f49e3e308d2bdf9ddc78")
        if not FORM.exists():
            self.skipTest("official PDF is not in this checkout (references/ is gitignored)")
        self.assertEqual(hashlib.sha256(FORM.read_bytes()).hexdigest(), FORM_SHA256)

    def test_refused_with_state_switch_off(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "MS state workpaper is not active"):
                compute_80_320(**_worked_example())


if __name__ == "__main__":
    unittest.main()
