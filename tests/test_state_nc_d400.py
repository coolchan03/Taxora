import unittest
from decimal import Decimal as D

from taxora.state_nc_d400 import child_deduction_per_child, compute_d400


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

    def test_refusals(self):
        for kw in (dict(part_year_or_nonresident=True), dict(filing_status="bogus"), dict(credits="999999"),
                   dict(additions="-1"), dict(qualifying_children=-1), dict(reviewed=False)):
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
