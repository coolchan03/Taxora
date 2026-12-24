"""Hand-checked tests for North Carolina 2025 Form D-407 (taxora/state_nc_d407.py).

Sources (data/nc-2025-sources-sha256.json): the 2025 D-407 (line 8 rate 4.25%) and D-407A (Schedule A apportionment by
the share of total income to adjusted total income).
"""
import unittest

from taxora import release_scope
from taxora.state_nc_d407 import compute_d407


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class D407Tests(unittest.TestCase):
    def test_trust_with_beneficiary_ratio(self):
        # A beneficiary with 20,000 of 60,000 adjusted total income takes 1/3: additions 1,000, deductions
        # 333.33 -> 333. Fiduciary 2,000 and 667. 3 = 42,000; 5 = 41,333; Schedule B line 2 5,000; 7 = 36,333;
        # 8 = 1,544.15 -> 1,544. Payments 1,600 -> overpayment 56, 6 to the wildlife fund, 50 refunded.
        r = compute_d407(federal_taxable_income="40000", additions="3000", deductions="1000",
                         adjusted_total_income="60000", beneficiaries=[{"total_income": "20000"}],
                         schedule_b={"2": "5000"}, payments={"9d": "1000", "9e": "600", "15": "6"}, reviewed=True)
        self.assertEqual((r["A4_1"], r["A5_1"], r["2"], r["4"], r["5"], r["6"], r["7"], r["8"], r["14"], r["17"]),
                         (1000, 333, 2000, 667, 41333, 5000, 36333, 1544, 56, 50))

    def test_estate_class_apportionment_and_due(self):
        # The will gives the dividend class to one beneficiary: its 400 addition goes there. 7 = 10,000 + 100 = 10,100;
        # 8 = 429.25 -> 429; 100 penalty -> 529 due.
        r = compute_d407(federal_taxable_income="10000", additions="500", beneficiaries=[{"additions": "400"}],
                         payments={"12a": "100"}, reviewed=True)
        self.assertEqual((r["2"], r["7"], r["8"], r["11"], r["13"]), (100, 10100, 429, 429, 529))

    def test_loss_has_no_tax(self):
        r = compute_d407(federal_taxable_income="-2000", reviewed=True)
        self.assertEqual((r["7"], r["8"], r["13"]), (-2000, 0, 0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(beneficiaries=[{"total_income": "5"}]),
                   dict(adjusted_total_income="10", beneficiaries=[{"total_income": "20"}]),
                   dict(beneficiaries=[{"additions": "5"}]), dict(payments={"15": "1"}),
                   dict(schedule_b={"5": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_d407(**dict(dict(federal_taxable_income="1000", reviewed=True), **kw))
