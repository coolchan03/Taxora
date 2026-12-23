import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ak_corporate import compute_ak_corporate as f


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CorporateTests(unittest.TestCase):
    def test_tax(self):
        r = f(federal_taxable_income="600000", property_in_state=1, property_everywhere=2, payroll_in_state=1, payroll_everywhere=4, sales_in_state=1, sales_everywhere=4, loss_deduction=50000, payments=1, reviewed=True)
        # factors .5 + .25 + .25 = 1/3: 200,000 - 50,000 = 150,000: 4,920 + 2,000 x 7% = 5,060
        self.assertEqual((r["apportionment_factor"], r["taxable_income"], r["tax"], r["amount_due"]), (D("0.333333"), 150000, 5060, 5059))
        tax = [f(federal_taxable_income=n, reviewed=True)["tax"] for n in (24999, 49000, 74000, 99000, 124000, 148000, 173000, 198000, 222000, 1222000)]
        self.assertEqual(tax, [0, 480, 1230, 2230, 3480, 4920, 6670, 8670, 10830, 104830])
        self.assertIn("UNVERIFIED LAYOUT", f(reviewed=True)["verification"])

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(sales_in_state=1), dict(additions=-1), dict(credits=1), dict(sales_in_state=1, sales_everywhere=2)):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
