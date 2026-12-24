import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_mi_city import allocate_city_wages, compute_gr1040nr, compute_gr1040py, compute_gr1040r, compute_mi_other_city

ALL = (compute_gr1040r, compute_gr1040nr, compute_gr1040py, allocate_city_wages, compute_mi_other_city)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in ALL:
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CityTests(unittest.TestCase):
    def test_resident(self):
        r = compute_gr1040r(income={"1": {"a": 60000}, "2": {"a": 500, "b": 100}, "5": {"a": "-3000"}}, other_income={"4": {"a": 200}, "2": {"a": "-50"}}, deductions={"1": 2000}, exemptions=3,
                            payments={"19a": 700, "19b": 100, "19c": 120, "20a": 2, "23a": 5, "24": 10}, reviewed=True)
        # 60,000 + 400 - 3,000 + 150 = 57,550 - 2,000 - 1,800 = 53,750 x 1.5% = 806.25
        self.assertEqual((r["11c"], r["12c"], r["13c"], r["17"], r["18b"], r["19d"], r["22"], r["25"]), (150, -2450, 57550, 53750, 806, 920, 112, 97))

    def test_nonresident(self):
        r = compute_gr1040nr(income={"1": {"a": 40000, "b": 10000}, "2": {"a": 90, "b": 90}}, payments={"19a": 100}, reviewed=True)
        self.assertEqual((r["17"], r["18b"], r["21"]), (29400, 221, 121))
        self.assertEqual(compute_gr1040nr(income={"4": {"a": "-10"}}, reviewed=True)["18b"], 0)

    def test_part_year(self):
        r = compute_gr1040py(part_year_income={"1": {"a": 50000, "c": 20000, "d": 10000}, "4": {"a": "-1000", "c": "-1000"}}, part_year_deductions={"14": {"a": 3000, "c": 1000, "d": 500}, "16": {"c": 100}},
                             exemptions=2, payments={"19a": 300}, reviewed=True)
        t = r["schedule_tc"]
        # resident 19,000 - 1,100 - 1,200 = 16,700 x 1.5% = 250.50; nonresident 9,500 x .75% = 71.25
        self.assertEqual((t["1b"], t["14b"], t["21c"], t["23a"], t["24a"], t["23b"], t["24b"], r["18b"], r["21"]), (20000, 1500, 17900, 16700, 251, 9500, 71, 322, 22))
        t = compute_gr1040py(part_year_income={"1": {"a": 5000, "c": 200, "d": 4800}}, exemptions=1, reviewed=True)["schedule_tc"]
        self.assertEqual((t["22c"], t["23a"], t["23b"]), (400, 0, 4400))

    def test_wages(self):
        r = allocate_city_wages(employers={"8": {"1": 52000, "2": 1000}, "11": {"1": 260}, "12": {"1": 20}, "14": {"1": 80}, "18": {"2": 100}}, reviewed=True)
        # 80 / 240 = 33.33%: 17,331.60
        self.assertEqual((r["151"], r["161"], r["171"], r["212"], r["22"], r["23"], r["24"]), (D("33.33"), 17332, 34668, 900, 53000, 34768, 18232))

    def test_other_city(self):
        r = compute_mi_other_city(resident_rate="1", exemption_amount=1000, income={"1": {"a": 21000}}, reviewed=True)
        self.assertEqual((r["18b"], "UNVERIFIED" in r["verification"]), (200, True))
        self.assertEqual(compute_mi_other_city(residency="nonresident", nonresident_rate="0.5", income={"1": {"a": 21000}}, reviewed=True)["18b"], 105)

    def test_refusals(self):
        for f in ALL:
            with self.assertRaises(ValueError):
                f(**({"resident_rate": "1"} if f is compute_mi_other_city else {}))
        for f, bad in ((compute_gr1040nr, dict(payments={"19c": 1})), (compute_gr1040r, dict(payments={"19c": 1})), (compute_gr1040r, dict(payments={"24": 1})), (compute_gr1040r, dict(income={"1": {"a": -1}})),
                       (compute_gr1040r, dict(income={"5": {"a": -3001}})), (compute_gr1040py, dict(part_year_income={"1": {"a": 1, "c": 2}})), (compute_gr1040py, dict(part_year_deductions={"14": {"d": 2}})),
                       (allocate_city_wages, dict(employers={"8": {"1": 1}, "11": {"1": 1}, "14": {"1": 2}})), (allocate_city_wages, dict(employers={"8": {"1": 1}, "18": {"1": 2}})),
                       (compute_mi_other_city, dict()), (compute_mi_other_city, dict(resident_rate="4")), (compute_mi_other_city, dict(residency="x"))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(reviewed=True, **bad)
