import unittest
from unittest import mock

from taxora import release_scope
from taxora.state_me_corporate import compute_me_corporate as f


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CorporateTests(unittest.TestCase):
    def test_tax(self):
        r = f(federal_taxable_income="400000", additions=20000, subtractions=10000, loss_deduction=10000, sales_in_state=1, sales_everywhere=4, credits=1, payments=5000, reviewed=True)
        # 400,000: 12,250 + 50,000 x 7.93% = 16,215; one quarter = 4,053.75
        self.assertEqual((r["taxable_income"], r["tax_on_all_income"], r["tax"], r["tax_after_credits"], r["overpayment"]), (400000, 16215, 4054, 4053, 947))
        # each bracket start equals the bracket before it, within the dollar the statute rounds
        self.assertEqual([f(federal_taxable_income=n, reviewed=True)["tax"] for n in ("350000", "1050000", "3500000", "-5")], [12250, 67760, 271845, 0])
        self.assertTrue(f(reviewed=True)["verification"].startswith("Official pinned 2025 Maine"))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(sales_in_state=1), dict(additions=-1), dict(credits=1)):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
