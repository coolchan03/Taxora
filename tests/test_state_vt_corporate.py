import unittest
from unittest import mock

from taxora import release_scope
from taxora.state_vt_corporate import compute_vt_corporate as f


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CorporateTests(unittest.TestCase):
    def test_tax(self):
        r = f(federal_taxable_income="200000", sales_in_state=1, sales_everywhere=4, loss_deduction=20000, vermont_gross_receipts=400000, payments=100, reviewed=True)
        # 50,000 - 20,000 = 30,000: 1,650 + 5,000 x 8.5% = 2,075
        self.assertEqual((r["taxable_income"], r["tax"], r["amount_due"]), (30000, 2075, 1975))
        self.assertEqual([f(vermont_gross_receipts=n, reviewed=True)["tax"] for n in (500000, 500001, 1000001, 5000001, 300000001)], [100, 500, 2000, 6000, 100000])
        self.assertEqual([f(entity=e, federal_taxable_income="90000", reviewed=True)["tax"] for e in ("S corporation", "partnership or LLC")], [250, 250])
        self.assertEqual(f(entity="small farm corporation", reviewed=True)["tax"], 75)
        self.assertIn("Official pinned 2025 Vermont", f(reviewed=True)["verification"])

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(sales_in_state=1), dict(additions=-1), dict(entity="x"), dict(credits=1), dict(entity="small farm corporation", vermont_gross_receipts=100000)):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
