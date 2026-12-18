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

    def test_refusals(self):
        for kw in (dict(part_year_or_nonresident=True), dict(filing_status=4), dict(dependent_filer=True),
                   dict(age_blind_boxes=1, low_income_credit_claimed=True), dict(additions="-1"),
                   dict(spouse_tax_adjustment="999999"), dict(personal_exemptions=-1), dict(reviewed=False)):
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
