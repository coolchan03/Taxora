import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ny_it205 import compute_it205


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            compute_it205(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class It205Tests(unittest.TestCase):
    def test_resident_trust(self):
        r = compute_it205(nyc_resident=True, yonkers_resident=True, income={"43": 20000, "46": "30000"}, deductions={"54": 3000, "58": 7000, "60": 100}, adjustment={"63": 1000, "67": 400},
                          beneficiaries=[{"income": 7000}], fiduciary_income=13000, principal_modifications="-100", federal_agi="40000", state_taxes={"10": 50}, city_taxes={"28": 3},
                          payments={"30": 5000, "31": 500, "33": 100, "42": 10, "40": 5}, reviewed=True)
        self.assertEqual((r["51"], r["62"], r["70"], r["c4x"], r["c5x"], r["c5f"]), (50000, 39900, 600, 35, 210, 390))
        # 39,900 - 100 + 390 = 40,190: 600 + 26,290 x 5.5% = 2,045.95; City 858 + 15,190 x 3.819% = 1,438.11; Yonkers (1,996 - 100) x 16.75% = 317.58
        self.assertEqual((r["5"], r["b"], r["6"], r["14"], r["15a"], r["25"], r["29"]), (40190, 40290, 2046, 1996, 1438, 318, 3755))
        self.assertEqual((r["37"], r["38"], r["39"], r["41"]), (4600, 835, 830, 0))

    def test_recapture_worksheets(self):
        f = lambda t, agi: compute_it205(income={"50": t}, federal_agi=agi, reviewed=True)["6"]
        self.assertEqual(f("100000", "157650"), 6000)                                       # worksheet 1, flat 6%
        self.assertEqual(f("100000", "132650"), 5431 + 285)                                 # 5,431 + half of 569 (284.50)
        self.assertEqual(f("300000", "240400"), 12356 + 5795 + 568 + 916)                   # worksheet 2: 1,831 x .5
        self.assertEqual(f("26000000", "26000000"), 2834000)                                # worksheet 5

    def test_nonresident(self):
        r = compute_it205(residency="nonresident or part-year", income={"44": 1000}, state_taxes={"9": 400, "10": 100, "12": 5}, payments={"34": 200, "42a": 7}, reviewed=True)
        self.assertEqual((r["11"], r["14"], r["29"], r["41"], "6" in r), (300, 305, 305, 112, False))

    def test_shares_without_fiduciary(self):
        r = compute_it205(adjustment={"65": 100}, beneficiaries=[{"income": 1}, {"income": 1}, {"income": 1}], reviewed=True)
        self.assertEqual((r["c5x"], r["c5z"], r["c5f"], r["c4z"], r["4"]), (33, 34, 0, D("33.34"), 0))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(residency="x"), dict(beneficiaries=[1, 1, 1, 1]), dict(beneficiaries=[0]), dict(state_taxes={"9": 1}), dict(state_taxes={"10": 1}),
                    dict(residency="nonresident or part-year", state_taxes={"7": 1}), dict(nyc_resident=True, city_taxes={"15b": 1}), dict(payments={"31": 1}), dict(payments={"40": 1}),
                    dict(yonkers_resident=True, claim_of_right_credit=1), dict(income={"51": 1})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_it205(**{"reviewed": True, **bad})
