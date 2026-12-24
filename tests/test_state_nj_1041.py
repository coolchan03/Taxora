import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_nj_1041 import compute_nj1041, fiduciary_tax


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_nj1041(reviewed=True)
            with self.assertRaisesRegex(ValueError, "not active"):
                fiduciary_tax(1)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Nj1041Tests(unittest.TestCase):
    def test_tax_table_and_rate_schedule(self):
        # 101,000 row: 101,025 x 6.37% - 2,126.25 = 4,309.04; 600,000 x 8.97% - 15,126.25 = 38,693.75
        self.assertEqual([fiduciary_tax(t) for t in ("0", "20000", "101000", "109999", "110000", "600000", "2000000")],
                         [0, 280, 4309, 4879, 4881, 38694, 182074])

    def test_resident_with_losses_and_other_state(self):
        r = compute_nj1041(income={"6": 5000, "7": 3000, "13": 2000}, gains={"43": 20000, "44": 1000, "45": "-500"},
                           business={"1": 40000, "2": "-10000", "3": 6000, "5": 1000},
                           beneficiaries=[{"income": 9000, "tax_paid": 100, "alternative_credit": 50}, {"income": 1000}],
                           deductions={"17": 1500, "19": 200, "21": 300}, other_jurisdiction={"49": 13290, "52": 500},
                           payments={"30": 40, "32": 10, "34": 1000, "35a": 300, "36a": 250, "37": 60, "41": 7}, reviewed=True)
        self.assertEqual((r["9"], r["10"], r["14"], r["15"], r["16"]), (20500, 0, 76500, 10000, 66500))
        # NJ-BUS-2: 46,000 - (40,000 - 10,000 + 6,000 - 1,000) = 11,000 x 50%
        self.assertEqual((r["w6a"], r["w6b"], r["w9"], r["20"], r["w12"]), (46000, 35000, 11000, 5500, 0))
        # 66,500 - 8,500 = 58,000: 58,025 x 5.525% - 1,492.50 = 1,713.38
        self.assertEqual((r["18"], r["22"], r["23"], r["27"]), (1000, 8500, 58000, 1713))
        self.assertEqual((r["51"], r["28"], r["29"], r["31"], r["33"]), (342, 342, 1371, 1331, 1341))         # 1,713 x 13,290 / 66,500
        self.assertEqual((r["35c"], r["36c"], r["38"], r["39"], r["40"], r["42"]), (200, 200, 1460, 0, 119, 112))

    def test_nonresident(self):
        r = compute_nj1041(residency="nonresident", income={"6": 21000}, beneficiaries=[{"income": 1000, "nj_income": 500}], nj_income={"5": 13000}, reviewed=True)
        # tax on 19,000: 19,025 x 1.4% = 266.35; 12,500 / 20,000
        self.assertEqual((r["16a"], r["25"], r["26"], r["27"], r["39"]), (12500, 266, D("62.5"), 166, 166))

    def test_no_tax_at_or_below_10000(self):
        r = compute_nj1041(income={"6": 10000}, payments={"34": 50}, reviewed=True)
        self.assertEqual((r["33"], r["38"], r["40"], "27" in r), (0, 50, 50, False))
        r = compute_nj1041(income={"6": 5001}, months=6, reviewed=True)
        self.assertEqual((r["18"], r["23"], r["27"]), (500, 4501, 63))                                 # 4,525 x 1.4%

    def test_refusals(self):
        for error, kw in (
            ("reviewed", {"reviewed": False}), ("residency", {"residency": "x"}), ("months", {"months": 0}), ("Schedule E", {"nj_income": {"1": 1}}),
            ("Schedule E", {"residency": "nonresident"}), ("Schedule C", {"residency": "nonresident", "nj_income": {"1": 1}, "other_jurisdiction": {"49": 1}}),
            ("four beneficiaries", {"beneficiaries": [{"income": 1}] * 5}), ("line 21", {"income": {"6": 20000}, "deductions": {"21": 10001}}),
            ("line 21", {"income": {"6": 200001}, "deductions": {"21": 1}}), ("line 49", {"income": {"6": 20000}, "other_jurisdiction": {"49": 20001}}),
            ("line 30", {"income": {"6": 20000}, "payments": {"30": 5000}}), ("distributed", {"beneficiaries": [{"tax_paid": 1}]}),
            ("line 41", {"payments": {"41": 1}}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_nj1041(**{"reviewed": True, **kw})


if __name__ == "__main__":
    unittest.main()
