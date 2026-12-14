import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.state_ms_corporate_return import (
    FORM_SHA256, INSTRUCTIONS_SHA256, MississippiCorporateReturnError,
    compute_83_105,
)
from taxora.reference_files import reference_path


ROOT = reference_path("state-local", "US-MS", "2025")
FORM = "83105258.pdf"
INSTRUCTIONS = "2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf"
CAPITAL = dict(capital_stock="300000", paid_in_capital="100000", surplus_retained_earnings="100000",
               shareholder_affiliate_loans="0", other_capital_elements="0", treasury_stock="0",
               holding_company_exclusion="0", is_100_percent_mississippi=True,
               assessed_property_by_county=[{"county_code": "25", "real_property": "600000",
                                             "personal_property": "0"}],
               capital_exemption="0", is_initial_return=False, tax_period_months=12)
NO_CAPITAL = dict(CAPITAL, capital_stock="0", paid_in_capital="0", surplus_retained_earnings="0",
                  assessed_property_by_county=[])
BASE = dict(franchise_capital_inputs=CAPITAL, franchise_credit="100", ms_net_taxable_income="30000",
            income_tax_credit="100", prior_year_overpayment="200", estimated_and_extension_payments="500",
            electing_pte_tax_credit="50", underpayment_interest_penalty="20", late_payment_interest="3",
            late_payment_penalty="4", late_filing_penalty="0", overpayment_to_next_year="0")


class MississippiCorporateReturnTests(unittest.TestCase):
    def test_hand_computed_tax_and_balance_due(self):
        # Franchise: 500 excess thousands x $0.75 = $375.00; net $275.
        # Income tax: $200 + 5% x $20,000 = $1,200; net $1,100.
        # Total $1,375 less $750 payments = $625; charges add $27 = $652.
        lines = compute_83_105(**BASE)["lines"]
        self.assertEqual(lines["2"], Decimal("375"))
        self.assertEqual(lines["4"], Decimal("275"))
        self.assertEqual(lines["6"], Decimal("1200"))
        self.assertEqual(lines["8"], Decimal("1100"))
        self.assertEqual(lines["9"], Decimal("1375"))
        self.assertEqual(lines["13"], Decimal("750"))
        self.assertEqual(lines["14"], Decimal("625"))
        self.assertEqual(lines["19"], Decimal("652"))

    def test_franchise_minimum_tax_flows_through_to_return(self):
        lines = compute_83_105(**dict(BASE, franchise_capital_inputs=NO_CAPITAL))["lines"]
        self.assertEqual(lines["2"], Decimal("25"))
        self.assertEqual(lines["4"], Decimal("0"))

    def test_credits_cannot_create_refund(self):
        lines = compute_83_105(**dict(BASE, franchise_credit="9999", income_tax_credit="9999"))["lines"]
        self.assertEqual(lines["4"], Decimal("0"))
        self.assertEqual(lines["8"], Decimal("0"))

    def test_overpayment_and_refund_allocation(self):
        lines = compute_83_105(**dict(BASE, estimated_and_extension_payments="5000",
                                      overpayment_to_next_year="1000"))["lines"]
        self.assertEqual(lines["20"], Decimal("3855"))
        self.assertEqual(lines["21"], Decimal("1000"))
        self.assertEqual(lines["22"], Decimal("2855"))

    def test_overpayment_credit_cannot_exceed_refund(self):
        with self.assertRaisesRegex(MississippiCorporateReturnError, "line 21"):
            compute_83_105(**dict(BASE, estimated_and_extension_payments="5000",
                                  overpayment_to_next_year="9999"))

    def test_every_required_tax_payment_input_is_required(self):
        values = dict(BASE)
        del values["electing_pte_tax_credit"]
        with self.assertRaisesRegex(MississippiCorporateReturnError, "Missing"):
            compute_83_105(**values)

    def test_negative_amounts_refused(self):
        with self.assertRaisesRegex(MississippiCorporateReturnError, "cannot be negative"):
            compute_83_105(**dict(BASE, income_tax_credit="-1"))

    def test_money_rounds_to_whole_dollars(self):
        lines = compute_83_105(**dict(BASE, estimated_and_extension_payments="500.50"))["lines"]
        self.assertEqual(lines["11"], Decimal("501"))

    def test_form_and_instructions_hashes_match_2025_pdfs(self):
        if not ROOT.exists():
            self.skipTest("Mississippi 2025 reference directory unavailable")
        self.assertEqual(hashlib.sha256((ROOT / FORM).read_bytes()).hexdigest(), FORM_SHA256)
        self.assertEqual(hashlib.sha256((ROOT / INSTRUCTIONS).read_bytes()).hexdigest(), INSTRUCTIONS_SHA256)


if __name__ == "__main__":
    unittest.main()
