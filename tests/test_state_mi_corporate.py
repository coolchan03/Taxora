import unittest
from unittest import mock

from taxora import release_scope
from taxora.state_mi_corporate import compute_mi_corporate as f


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CorporateTests(unittest.TestCase):
    def test_tax(self):
        r = f(federal_taxable_income="500000", additions=10000, sales_in_state=1, sales_everywhere=2, loss_deduction=55000, apportioned_gross_receipts=350000, credits=2000, payments=9000, reviewed=True)
        self.assertEqual((r["taxable_income"], r["tax"], r["amount_due"], r["return_required"]), (200000, 12000, 1000, "yes"))
        r = f(federal_taxable_income="500000", apportioned_gross_receipts=349999, payments=5, reviewed=True)
        self.assertEqual((r["tax"], r["amount_due"], r["overpayment"], r["return_required"]), (30000, 0, 5, "no"))
        self.assertEqual(f(federal_taxable_income="1667", apportioned_gross_receipts=400000, reviewed=True)["return_required"], "no")
        self.assertIn("UNVERIFIED LAYOUT", f(reviewed=True)["verification"])

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(sales_in_state=1), dict(additions=-1), dict(credits=1)):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
