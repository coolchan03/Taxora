import unittest
from decimal import Decimal as D

from taxora.form2441_dependent_care import benefits, credit, decimal_for_agi


class Form2441Tests(unittest.TestCase):
    def test_decimal_table(self):
        for agi, d in (("15000", "0.35"), ("15000.01", "0.34"), ("17000", "0.34"), ("17001", "0.33"), ("29000", "0.28"),
                       ("29001", "0.27"), ("41000", "0.22"), ("41001", "0.21"), ("43000", "0.21"), ("43001", "0.20"),
                       ("500000", "0.20"), ("0", "0.35")):
            self.assertEqual(decimal_for_agi(agi), D(d), agi)

    def test_credit_two_children(self):
        r = credit(expenses_by_person=["4000", "3000"], earned_income="50000", spouse_earned_income="30000",
                   married_filing_jointly=True, agi="80000", qualifying_persons=2, tax_liability_limit="9000", reviewed=True)
        self.assertEqual(r["line3"], D("6000.00"))
        self.assertEqual(r["line6"], D("6000.00"))
        self.assertEqual(r["line8"], D("0.20"))
        self.assertEqual(r["line11"], D("1200.00"))

    def test_credit_limited_by_lower_earner_and_tax(self):
        r = credit(expenses_by_person=["5000"], earned_income="2500", spouse_earned_income="60000",
                   married_filing_jointly=True, agi="30000", qualifying_persons=1, tax_liability_limit="500", reviewed=True)
        self.assertEqual(r["line3"], D("3000.00"))
        self.assertEqual(r["line6"], D("2500.00"))
        self.assertEqual(r["line9a"], D("675.00"))   # 2,500 x .27 (AGI 30,000)
        self.assertEqual(r["line11"], D("500.00"))

    def test_employer_benefits_reduce_expense_limit(self):
        b = benefits(received="5000", carryover_used="0", forfeited_or_carried="0", qualified_expenses="8000",
                     earned_income="60000", spouse_earned_income="0", plan_maximum="5000", sole_prop_partnership_amount="0",
                     qualifying_persons=2, married_filing_jointly=False, reviewed=True)
        self.assertEqual(b["line24"], D("0.00"))
        self.assertEqual(b["line25"], D("5000.00"))
        self.assertEqual(b["line26"], D("0.00"))
        self.assertEqual(b["line29"], D("1000.00"))
        r = credit(expenses_by_person=["4000", "4000"], earned_income="60000", spouse_earned_income="0",
                   married_filing_jointly=False, agi="60000", qualifying_persons=2, tax_liability_limit="9999",
                   line31="1000", reviewed=True)
        self.assertEqual(r["line11"], D("200.00"))

    def test_excess_benefits_are_taxable(self):
        b = benefits(received="7000", carryover_used="0", forfeited_or_carried="0", qualified_expenses="9000",
                     earned_income="60000", spouse_earned_income="0", plan_maximum="5000", sole_prop_partnership_amount="0",
                     qualifying_persons=1, married_filing_jointly=False, reviewed=True)
        self.assertEqual(b["line25"], D("5000.00"))
        self.assertEqual(b["line26"], D("2000.00"))
        self.assertTrue(b["no_credit"])

    def test_refusals(self):
        with self.assertRaises(ValueError):
            credit(expenses_by_person=["1"], earned_income="1", spouse_earned_income="1", married_filing_jointly=False, agi="1",
                   qualifying_persons=1, tax_liability_limit=None, reviewed=True)
        with self.assertRaises(ValueError):
            credit(expenses_by_person=["1"] * 4, earned_income="1", spouse_earned_income="1", married_filing_jointly=False,
                   agi="1", qualifying_persons=4, tax_liability_limit="1", reviewed=True)
        with self.assertRaises(ValueError):
            benefits(received="1", carryover_used="0", forfeited_or_carried="0", qualified_expenses="1", earned_income="1",
                     spouse_earned_income="0", plan_maximum="5000", sole_prop_partnership_amount="0", qualifying_persons=1,
                     married_filing_jointly=False, married_filing_separately=True, reviewed=True)


if __name__ == "__main__":
    unittest.main()
