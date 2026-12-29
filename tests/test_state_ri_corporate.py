import unittest
from unittest import mock

from taxora import release_scope
from taxora.state_ri_corporate import compute_ri_corporate as f


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CorporateTests(unittest.TestCase):
    def test_tax(self):
        r = f(federal_taxable_income="100000", loss_deduction=20000, sales_in_state=1, sales_everywhere=2, credits=400, payments=3000, reviewed=True)
        self.assertEqual((r["apportioned_income"], r["tax"], r["amount_due"], r["overpayment"]), (40000, 2800, 0, 600))
        self.assertEqual(f(federal_taxable_income="900000", s_corporation=True, reviewed=True)["amount_due"], 400)
        self.assertEqual(f(federal_taxable_income="5000", reviewed=True)["tax"], 400)
        self.assertTrue(f(reviewed=True)["verification"].startswith("Official pinned 2025 Rhode Island"))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(sales_in_state=1), dict(additions=-1), dict(credits=1)):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
