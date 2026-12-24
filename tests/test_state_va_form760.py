import unittest
from decimal import Decimal as D

from taxora.state_va_form760 import compute_760, tax_rate_schedule


def run(**kw):
    base = dict(filing_status=1, federal_agi="60000", reviewed=True)
    base.update(kw)
    return compute_760(**base)


class Va760Tests(unittest.TestCase):
    def test_rate_schedule_boundaries(self):
        self.assertEqual(tax_rate_schedule("3000"), D(60))
        self.assertEqual(tax_rate_schedule("5000"), D(120))
        self.assertEqual(tax_rate_schedule("17000"), D(720))
        self.assertEqual(tax_rate_schedule("1000"), D(20))
        self.assertEqual(tax_rate_schedule("0"), D(0))

    @unittest.skipUnless(__import__("os").environ.get("TAXORA_STATES")=="1","state workpaper gated off in v1.0")
    def test_schedule_used_inside_table_range(self):
        # Owner decision: schedule amounts win over the Tax Table (hand-checked):
        self.assertEqual(tax_rate_schedule("2500"), D(50))           # 2% x 2,500
        self.assertEqual(tax_rate_schedule("4000"), D(90))           # 60 + 3% x 1,000
        self.assertEqual(tax_rate_schedule("10000"), D(370))         # 120 + 5% x 5,000
        self.assertEqual(tax_rate_schedule("20000"), D(893))         # 720 + 5.75% x 3,000 = 892.50 -> 893 (half up)

    def test_booklet_example(self):
        self.assertEqual(tax_rate_schedule("90000"), D(4918))    # 720 + 5.75% x 73,000 = 4,917.50 -> 4,918

    def test_single_return(self):
        r = run()
        self.assertEqual(r["line9"], D("60000.00"))
        self.assertEqual(r["line11"], D("8750.00"))
        self.assertEqual(r["line12"], D("930.00"))
        self.assertEqual(r["line14"], D("9680.00"))
        self.assertEqual(r["line15"], D("50320.00"))
        self.assertEqual(r["line16"], D("2636.00"))              # 720 + 5.75% x 33,320 = 2,635.90

    def test_joint_with_exemptions_and_subtractions(self):
        r = run(filing_status=2, federal_agi="100000", additions="500", social_security_subtraction="2000",
                age_deduction="12000", personal_exemptions=4, age_blind_boxes=1)
        self.assertEqual(r["line8"], D("14000.00"))
        self.assertEqual(r["line9"], D("86500.00"))
        self.assertEqual(r["line12"], D("4520.00"))              # 4 x 930 + 800
        self.assertEqual(r["line14"], D("22020.00"))             # 17,500 + 4,520
        self.assertEqual(r["line15"], D("64480.00"))
        self.assertEqual(r["line16"], D("3450.00"))              # 720 + 5.75% x 47,480 = 3,450.10

    def test_itemized_replaces_standard(self):
        r = run(itemized_deductions="20000")
        self.assertEqual((r["line11"], r["line14"]), (D("0.00"), D("20930.00")))

    def test_below_threshold_and_sta(self):
        self.assertEqual(run(below_filing_threshold=True)["line16"], D("0.00"))
        r = run(filing_status=2, spouse_tax_adjustment="100")
        self.assertEqual(r["line18"], r["line16"] - D("100"))

    def test_payments_overpayment_refund_and_contributions(self):
        # Line 18 = 2,636. Withholding 2,000 + estimated 500 + other-state credit 300 = 2,800 -> overpayment 164.
        r = run(line19a_va_withholding="2000", line20_estimated_payments="500", line24_other_state_credit="300",
                line30_commonwealth_savers_contribution="100")
        self.assertEqual(r["line26"], D("2800.00"))
        self.assertEqual((r["line27"], r["line28"]), (D("0.00"), D("164.00")))
        self.assertEqual((r["line34"], r["line35"], r["line36"]), (D("100.00"), D("0.00"), D("64.00")))

    def test_balance_due_adds_penalty_and_use_tax(self):
        r = run(line19a_va_withholding="1000", line32_penalty_interest="50", line33_consumer_use_tax="25")
        self.assertEqual((r["line27"], r["line28"]), (D("1636.00"), D("0.00")))
        self.assertEqual(r["line34"], D("75.00"))
        self.assertEqual((r["line35"], r["line36"]), (D("1711.00"), D("0.00")))

    def test_payments_exceed_overpayment_and_add_penalty(self):
        r = run(line19a_va_withholding="3636", line29_credit_next_year="800", line32_penalty_interest="300")
        self.assertEqual((r["line28"], r["line34"], r["line35"], r["line36"]),
                         (D("1000.00"), D("1100.00"), D("100.00"), D("0.00")))

    def test_overpayment_covers_penalty_with_refund_left(self):
        r = run(line19a_va_withholding="3000", line29_credit_next_year="100", line32_penalty_interest="50",
                line33_consumer_use_tax="25")
        self.assertEqual((r["line28"], r["line34"], r["line35"], r["line36"]),
                         (D("364.00"), D("175.00"), D("0.00"), D("189.00")))

    def test_joint_spouse_withholding_only_on_joint_return(self):
        r = run(filing_status=2, line19a_va_withholding="100", line19b_spouse_va_withholding="50")
        self.assertEqual(r["line26"], D("150.00"))
        with self.assertRaises(ValueError):
            run(filing_status=1, line19b_spouse_va_withholding="50")

    def test_refusals(self):
        for kw in (dict(part_year_or_nonresident=True), dict(filing_status=4), dict(dependent_filer=True),
                   dict(age_blind_boxes=1, low_income_credit_claimed=True), dict(additions="-1"),
                   dict(spouse_tax_adjustment="999999"), dict(personal_exemptions=-1), dict(reviewed=False),
                   dict(line19a_va_withholding="-1"), dict(line29_credit_next_year="1"),
                   dict(line32_penalty_interest="-5"), dict(line30_commonwealth_savers_contribution="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
