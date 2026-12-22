"""Louisiana IT-540 Lines 23A-47 tests. Synthetic, hand-checked numbers only (no client data)."""
import os
import unittest
from decimal import Decimal
from unittest import mock

from taxora.release_scope import STATES_ENV_VAR, states_active
from taxora.state_la_it540_lines23_40 import (
    use_tax_worksheet, it540_lines_23_to_47, LaLinesInvalidInput,
)

ON = {STATES_ENV_VAR: "1"}


class SwitchTests(unittest.TestCase):
    def test_switch_off_refuses_every_public_function(self):
        with mock.patch.dict(os.environ):
            os.environ.pop(STATES_ENV_VAR, None)
            with self.assertRaisesRegex(ValueError, "LA state workpaper is not active"):
                use_tax_worksheet(taxable_purchases=100, reviewed=True)
            with self.assertRaisesRegex(ValueError, "LA state workpaper is not active"):
                it540_lines_23_to_47(line20=0, line22=0, line23a=0, reviewed=True)


@unittest.skipUnless(states_active(ON), "requires TAXORA_STATES on")
class UseTaxWorksheetTests(unittest.TestCase):
    def setUp(self):
        self._env = mock.patch.dict(os.environ, ON)
        self._env.start()

    def tearDown(self):
        self._env.stop()

    def test_nine_percent_of_taxable_purchases(self):
        # Printed worksheet: taxable purchases x 9 percent = Line 23A.
        self.assertEqual(use_tax_worksheet(taxable_purchases=1000, reviewed=True), Decimal("90.00"))

    def test_half_cent_rounds_up(self):
        # 0.50 x 0.09 = 0.045, which rounds half-up to 0.05.
        self.assertEqual(use_tax_worksheet(taxable_purchases=Decimal("0.50"), reviewed=True), Decimal("0.05"))

    def test_zero_purchases_is_zero(self):
        self.assertEqual(use_tax_worksheet(taxable_purchases=0, reviewed=True), Decimal("0.00"))

    def test_negative_fractional_and_unreviewed_refused(self):
        with self.assertRaises(LaLinesInvalidInput):
            use_tax_worksheet(taxable_purchases=-1, reviewed=True)
        with self.assertRaises(LaLinesInvalidInput):
            use_tax_worksheet(taxable_purchases=Decimal("1.005"), reviewed=True)
        with self.assertRaises(LaLinesInvalidInput):
            use_tax_worksheet(taxable_purchases=100)
        with self.assertRaises(LaLinesInvalidInput):
            use_tax_worksheet(taxable_purchases=True, reviewed=True)


@unittest.skipUnless(states_active(ON), "requires TAXORA_STATES on")
class Lines23To47Tests(unittest.TestCase):
    def setUp(self):
        self._env = mock.patch.dict(os.environ, ON)
        self._env.start()

    def tearDown(self):
        self._env.stop()

    def run_case(self, **kw):
        base = dict(line20=0, line22=1000, line23a=Decimal("90.00"), reviewed=True)
        base.update(kw)
        return it540_lines_23_to_47(**base)

    def test_overpayment_with_credit_to_2026(self):
        # Line 24 = 1000 + 90 = 1090; Line 31 = 800 + 500 = 1300; Line 32 = 210.
        # Line 34 = 210; Line 36 = 210; Line 37 = 10 credited; Line 38 = 200 refund; Line 39 = 0.
        r = self.run_case(line27=800, line29=500, line37=10)
        self.assertEqual(r["24"], Decimal("1090.00"))
        self.assertEqual(r["31"], Decimal("1300.00"))
        self.assertEqual(r["32"], Decimal("210.00"))
        self.assertEqual(r["34"], Decimal("210.00"))
        self.assertEqual(r["36"], Decimal("210.00"))
        self.assertEqual(r["38"], Decimal("200.00"))
        self.assertEqual(r["39"], Decimal("0.00"))
        self.assertEqual(r["47"], Decimal("0.00"))

    def test_amount_owed_with_interest_and_road_fee(self):
        # Line 23B = 10 entered; Line 24 = 1000 + 90 + 10 = 1100; Line 31 = 500; Line 39 = 600.
        # Line 47 = 600 + 12 interest = 612.
        r = self.run_case(line23b=10, line27=500, line43=12)
        self.assertEqual(r["24"], Decimal("1100.00"))
        self.assertEqual(r["39"], Decimal("600.00"))
        self.assertEqual(r["47"], Decimal("612.00"))

    def test_additional_donations_are_added_to_amount_due(self):
        r = self.run_case(line23b=10, line27=500, line43=12, line40=5)
        self.assertEqual(r["47"], Decimal("617.00"))

    def test_underpayment_penalty_exceeding_overpayment_goes_to_line39(self):
        # Line 31 = 1200 > Line 24 = 1090 -> Line 32 = 110. Line 33 = 150 > 110 -> Line 39 = 40.
        r = self.run_case(line27=1200, line33=150)
        self.assertEqual(r["32"], Decimal("110.00"))
        self.assertEqual(r["34"], Decimal("0.00"))
        self.assertEqual(r["36"], Decimal("0.00"))
        self.assertEqual(r["39"], Decimal("40.00"))
        self.assertEqual(r["47"], Decimal("40.00"))

    def test_penalty_below_overpayment_reduces_line34(self):
        # Line 32 = 210, Line 33 = 50 -> Line 34 = 160 (Line 39 stays zero).
        r = self.run_case(line27=1300, line33=50)
        self.assertEqual(r["34"], Decimal("160.00"))
        self.assertEqual(r["39"], Decimal("0.00"))

    def test_equal_payments_and_liability_leave_lines_32_to_39_zero(self):
        # Line 31 = 1090 = Line 24.
        r = self.run_case(line27=1090)
        for line in ("32", "34", "36", "38", "39", "47"):
            self.assertEqual(r[line], Decimal("0.00"), line)

    def test_line20_feeds_line25_and_line31(self):
        r = self.run_case(line20=50, line27=1040)
        self.assertEqual(r["25"], Decimal("50.00"))
        self.assertEqual(r["31"], Decimal("1090.00"))
        self.assertEqual(r["32"], Decimal("0.00"))

    def test_nonzero_line33_refused_when_not_an_overpayment(self):
        # Printed instruction: zeros on Lines 32-38 when Line 31 is less than Line 24.
        with self.assertRaisesRegex(LaLinesInvalidInput, "Line 33"):
            self.run_case(line27=500, line33=50)

    def test_donation_above_line34_refused(self):
        with self.assertRaisesRegex(LaLinesInvalidInput, "Line 35"):
            self.run_case(line27=800, line29=500, line35=300)

    def test_credit_above_line36_refused(self):
        with self.assertRaisesRegex(LaLinesInvalidInput, "Line 37"):
            self.run_case(line27=800, line29=500, line37=300)

    def test_negative_and_non_cent_amounts_refused(self):
        with self.assertRaisesRegex(LaLinesInvalidInput, "Line 27"):
            self.run_case(line27=-1)
        with self.assertRaises(LaLinesInvalidInput):
            self.run_case(line27=Decimal("1.001"))
        with self.assertRaises(LaLinesInvalidInput):
            self.run_case(line27=1.5)

    def test_unreviewed_refused(self):
        with self.assertRaises(LaLinesInvalidInput):
            it540_lines_23_to_47(line20=0, line22=0, line23a=0)


if __name__ == "__main__":
    unittest.main()
