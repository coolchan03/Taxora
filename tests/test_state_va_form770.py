import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_va_form770 import compute_770


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            compute_770(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Va770Tests(unittest.TestCase):
    def test_resident(self):
        r = compute_770(federal_taxable_income="20000", modifications={"1": 300, "3": 50, "6": 1350}, other_state={"1": 4750, "3": 250}, credits={"5e": 20},
                        payments={"5a": 500, "5b": 400, "8": 5, "11": 100}, reviewed=True)
        self.assertEqual((r["c5"], r["c10"], r["c11"], r["2b"], "2a" in r, r["2fa"], r["3"]), (350, 1350, -1000, 1000, False, 50, 19000))
        # 720 + 2,000 x 5.75% = 835; 4,750 / 19,000 = 25.0% = 208.75
        self.assertEqual((r["4"], r["d5"], r["d6"], r["5d"], r["5"]), (835, 25, 209, 209, 1129))
        self.assertEqual((r["6"], r["7"], r["12"], r["13"], r["14"]), (0, 294, 105, 0, 189))

    def test_nonresident(self):
        r = compute_770(residency="nonresident", virginia_income={"1": {"a": 13000, "b": 2000}, "2": {"a": 1000, "b": 500}},
                        distributable_net_income={"a": 6000, "b": 3000}, exemption=300, other_state={"1": 10000, "3": 400}, payments={"8": 7}, reviewed=True)
        self.assertEqual((r["b3a"], r["b3b"], r["b4a3"], r["b4b3"], r["b4a4"], r["b4b4"]), (12000, 1500, D("66.67"), D("33.33"), 8000, 4000))
        # deduction: lesser of 8,000 and 6,000; fiduciary: lesser of 4,000 and 3,000, plus 1,500
        self.assertEqual((r["b5"], r["b6"], r["b8"], r["1"], r["4"]), (6000, 4500, 4200, 4200, 96))
        self.assertEqual((r["d5"], r["d6"], r["5d"], r["6"], r["13"]), (42, 168, 96, 0, 7))

    def test_overpayment_smaller_than_additions(self):
        r = compute_770(federal_taxable_income="3000", payments={"5a": 70, "9": 25}, reviewed=True)
        self.assertEqual((r["4"], r["7"], r["12"], r["13"], r["14"]), (60, 10, 25, 15, 0))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(residency="x"), dict(exemption=5), dict(residency="nonresident"), dict(credits={"5e": 1}), dict(payments={"11": 1}),
                    dict(residency="nonresident", exemption=5, federal_taxable_income="1"), dict(residency="nonresident", virginia_income={"1": {"a": 5}}),
                    dict(modifications={"5": 1})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_770(**{"reviewed": True, **bad})
