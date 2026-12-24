import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ia_1041 import compute_ia1041


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_ia1041(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Ia1041Tests(unittest.TestCase):
    def test_resident(self):
        r = compute_ia1041(income={"1": 10000, "2": 5000, "3": "-2000", "4": 4000, "5": 20000}, deductions={"11": 1000, "12": 2000, "14": 500, "22": 1000},
                           modifications={"a1": 700, "b1": 1200}, distributions={"2": 300, "9": 9000, "10": 3000, "12": 100},
                           lump_sum_tax=401, esbt={"1": 5000, "2": 100, "3": 200, "5b": 6}, taxes={"27": 50, "35": 30, "37": 20},
                           payments={"39": 100, "40": 400, "47a": 5, "47b": 6}, reviewed=True)
        self.assertEqual((r["9"], r["17"], r["18"], r["19"], r["20"]), (37000, 3500, 33500, -500, 33000))
        # distributable net income 33,000 + 300 - 4,000 = 29,300; 11,900 is less than 29,000
        self.assertEqual((r["d1"], r["d6"], r["d7"], r["d11"], r["d13"], r["d14"], r["21"], r["24"], r["25"]),
                         (33000, -4000, 29300, 12000, 11900, 29000, 11900, 12900, 20100))
        # 20,100 x 3.8% = 763.80; 401 / 4 = 100.25; ESBT 4,900 x 3.8% = 186.20 less 6
        self.assertEqual((r["26"], r["28"], r["30"], r["31"], r["32"], r["34"], r["36"], r["38"]), (764, 100, 180, 1094, 40, 1054, 1024, 1004))
        self.assertEqual((r["44"], r["45"], r["46a"], r["47"], r["48"]), (500, 504, 0, 11, 515))

    def test_nonresident_credit_and_refund(self):
        r = compute_ia1041(residency="nonresident", income={"1": 10000, "5": 30000}, deductions={"12": 4000}, iowa_source={"5": 13000, "12": 1300},
                           esbt={"1": 3000, "6": 1000}, payments={"40": 900, "46b": 100}, reviewed=True)
        # 11,700 / 36,000 = 32.5%; 36,000 x 3.8% = 1,368; less 40 = 1,328 x 67.5% = 896.40
        self.assertEqual((r["c24a"], r["c24b"], r["c25"], r["c26"], r["c29"], r["33"]), (36000, 11700, D("32.5"), D("67.5"), 1328, 896))
        self.assertEqual((r["e7"], r["e5c"], r["30"]), (D("33.3333"), 114, 38))                         # 114 x 33.3333%
        self.assertEqual((r["31"], r["34"], r["46a"], r["46c"], r["48"]), (1406, 470, 430, 330, 0))

    def test_losses(self):
        r = compute_ia1041(income={"4": "-3000"}, distributions={"4": "-1"}, payments={"46b": 60}, reviewed=True)
        self.assertEqual((r["d1"], r["d7"], r["21"], r["25"], r["26"], r["32"], r["38"], r["48"]), (-3000, 0, 0, -3000, 0, 0, 0, 60))

    def test_refusals(self):
        for error, kw in (
            ("reviewed", {"reviewed": False}), ("residency", {"residency": "moved"}), ("Schedule C is for", {"iowa_source": {"1": 1}}),
            ("line 35", {"residency": "nonresident", "taxes": {"35": 1}}), ("more than the tax", {"taxes": {"37": 1}}),
            ("income line", {"income": {"9": 1}}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_ia1041(**{"reviewed": True, **kw})


if __name__ == "__main__":
    unittest.main()
