import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_nc_d400 import child_deduction_per_child, compute_d400, other_state_credit, taxable_percentage


def run(**kw):
    base = dict(filing_status="single", federal_agi="60000", reviewed=True)
    base.update(kw)
    return compute_d400(**base)


class NcD400Tests(unittest.TestCase):
    def test_single_standard_deduction_and_tax(self):
        r = run()
        self.assertEqual(r["line11"], D("12750.00"))
        self.assertEqual(r["line12b"], D("47250.00"))
        self.assertEqual(r["line15"], D("2008.00"))      # 47,250 x 0.0425 = 2,008.125 -> 2,008
        self.assertEqual(r["line19"], D("2008.00"))

    def test_filing_status_standard_amounts(self):
        self.assertEqual(run(filing_status="mfj")["line11"], D("25500.00"))
        self.assertEqual(run(filing_status="hoh")["line11"], D("19125.00"))
        self.assertEqual(run(filing_status="mfs", spouse_itemizes=True)["line11"], D("0.00"))
        self.assertEqual(run(eligible_for_federal_standard=False)["line11"], D("0.00"))

    def test_child_deduction_table_boundaries(self):
        self.assertEqual(child_deduction_per_child("single", "20000"), D("3000"))
        self.assertEqual(child_deduction_per_child("single", "20000.01"), D("2500"))
        self.assertEqual(child_deduction_per_child("single", "70000"), D("500"))
        self.assertEqual(child_deduction_per_child("single", "70001"), D("0"))
        self.assertEqual(child_deduction_per_child("mfj", "140000"), D("500"))
        self.assertEqual(child_deduction_per_child("hoh", "105001"), D("0"))
        r = run(filing_status="mfj", federal_agi="90000", qualifying_children=2)
        self.assertEqual(r["line10b"], D("3000.00"))      # 2 x 1,500 (over 80,000 up to 100,000)

    def test_itemized_additions_and_deductions(self):
        r = run(additions="1000", deductions="2000", itemized_deductions="20000")
        self.assertEqual(r["line8"], D("61000.00"))
        self.assertEqual(r["line12a"], D("22000.00"))
        self.assertEqual(r["line12b"], D("39000.00"))
        self.assertEqual(r["line15"], D("1658.00"))       # 39,000 x 0.0425 = 1,657.50 -> 1,658

    def test_negative_taxable_income_has_zero_tax(self):
        r = run(federal_agi="5000")
        self.assertEqual(r["line12b"], D("-7750.00"))
        self.assertEqual(r["line15"], D("0.00"))

    def test_credits_and_use_tax(self):
        r = run(credits="500", consumer_use_tax="30")
        self.assertEqual(r["line17"], D("1508.00"))
        self.assertEqual(r["line19"], D("1538.00"))

    def test_refund_with_withholding_and_contributions(self):
        # MFJ tax 1,466 (34,500 x 4.25%); withholding 2,500; overpayment 1,034; apply 200 and give 100 to Education Fund.
        r = run(filing_status="mfj", nc_withholding="2000", spouse_withholding="500", apply_to_2026="200",
                education_contribution="100")
        self.assertEqual((r["line20a"], r["line20b"], r["line23"], r["line25"]),
                         (D("2000.00"), D("500.00"), D("2500.00"), D("2500.00")))
        self.assertEqual((r["line26a"], r["line27"], r["line28"]), (D("0.00"), D("0.00"), D("1034.00")))
        self.assertEqual((r["line33"], r["line34"]), (D("300.00"), D("734.00")))

    def test_balance_due_with_estimated_payments_penalty_and_interest(self):
        # Tax 2,008; withholding 1,000 + estimated 500; balance 508; penalties 25, interest 10, underpayment 5.
        r = run(nc_withholding="1000", estimated_tax="500", penalties="25", interest="10", underpayment_interest="5")
        self.assertEqual((r["line21a"], r["line23"], r["line25"]), (D("500.00"), D("1500.00"), D("1500.00")))
        self.assertEqual((r["line26a"], r["line26d"], r["line27"]), (D("508.00"), D("35.00"), D("548.00")))
        self.assertEqual((r["line28"], r["line34"]), (D("0.00"), D("0.00")))

    def test_all_other_payments_and_amended_lines(self):
        r = run(nc_withholding="1000", paid_with_extension="100", partnership_payment="50", scorp_payment="50",
                additional_payments="200", previous_refunds="100", amended=True)
        self.assertEqual((r["line21b"], r["line21c"], r["line21d"]), (D("100.00"), D("50.00"), D("50.00")))
        self.assertEqual((r["line23"], r["line24"], r["line25"]), (D("1400.00"), D("100.00"), D("1300.00")))
        self.assertEqual((r["line26a"], r["line27"]), (D("708.00"), D("708.00")))

    def test_underpayment_interest_reduces_overpayment(self):
        r = run(nc_withholding="2500", underpayment_interest="100")
        self.assertEqual((r["line26e"], r["line28"]), (D("100.00"), D("392.00")))
        with self.assertRaises(ValueError):
            run(nc_withholding="2100", underpayment_interest="100")  # 2,100 - 2,008 - 100 = -8

    def test_refusals(self):
        for kw in (dict(part_year_or_nonresident=True), dict(filing_status="bogus"), dict(credits="999999"),
                   dict(additions="-1"), dict(qualifying_children=-1), dict(reviewed=False),
                   dict(spouse_withholding="100"), dict(additional_payments="100"),
                   dict(previous_refunds="100"), dict(nc_withholding="2500", apply_to_2026="600"),
                   dict(nc_withholding="2100", underpayment_interest="100"), dict(penalties="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NcSchedulePnTests(unittest.TestCase):
    def test_percentage_on_return(self):
        r = compute_d400(filing_status="single", federal_agi="60000", reviewed=True,
                         part_year_or_nonresident=True,
                         schedule_pn=dict(total_income_a="60000", total_income_b="20000"))
        # line 12b 47,250 (60,000 - 12,750) x .3333 = 15,748; 4.25% = 669
        self.assertEqual((str(r["line13"]), int(r["line14"]), int(r["line15"])), ("0.3333", 15748, 669))
        self.assertEqual(str(taxable_percentage(total_income_a="10", total_income_b="-5")), "0.0000")
        self.assertEqual(str(taxable_percentage(total_income_a="10", total_income_b="15")), "1.5000")

    def test_other_state_credit_and_refusals(self):
        self.assertEqual(int(other_state_credit(total_income="60000", other_state_income="20000",
                                                nc_tax_line_15="2000", net_tax_paid="900")), 667)
        for kw in (dict(total_income_a="0", total_income_b="1"),):
            with self.assertRaises(ValueError):
                taxable_percentage(**kw)
        with self.assertRaises(ValueError):
            other_state_credit(total_income="1", other_state_income="2", nc_tax_line_15="1", net_tax_paid="1")
        with self.assertRaises(ValueError):
            compute_d400(filing_status="single", federal_agi="1", reviewed=True, part_year_or_nonresident=True)
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((taxable_percentage, dict(total_income_a="1", total_income_b="1")),
                           (other_state_credit, dict(total_income="1", other_state_income="1", nc_tax_line_15="1",
                                                     net_tax_paid="1"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)
