"""Hand-worked cases for Maryland Forms 500, 510 and 511 (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_md_business import compute_md500, compute_md510, compute_md511

get = lambda r, *k: [r[x] for x in k]
HALF = {"1a": {"within": "100000", "everywhere": "300000"}, "2a": {"within": "1", "everywhere": "4"}}


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_md500, compute_md510, compute_md511):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_500(self):
        r = compute_md500(income={"1a": "200000", "1b": "10000", "2b": "5000", "3a": "3000", "5": "20000"}, modifications={"7a": "12000", "8a": "4000"}, schedule_a=HALF, payments={"15a": "6000", "20": "300"}, reviewed=True)
        # 190,000 + 5,000 - 3,000 = 192,000 - 20,000 = 172,000 + 8,000 = 180,000 x .333333 = 59,999.94 -> 60,000 x 8.25% = 4,950
        self.assertEqual(get(r, "4", "6", "10", "11", "12", "14", "17", "21"), [D(192000), D(172000), D(180000), D("0.333333"), D(60000), D(4950), D(1050), D(750)])
        self.assertEqual(r["schedule_a"]["2g_factor"], D("0.25"))
        r = compute_md500(income={"1a": "-50000", "5": "9"}, modifications={"7a": "2000"}, reviewed=True)
        self.assertEqual(get(r, "6", "13", "14", "23", "24"), [D(-50000), D(-48000), D(0), D(50000), D(2000)])
        r = compute_md500(income={"1a": "100000"}, payments={"15a": "8000", "17a": "100", "18": "50"}, reviewed=True)
        self.assertEqual(get(r, "14", "16", "19"), [D(8250), D(250), D(400)])

    def test_510(self):
        r = compute_md510(members={"1a": "1", "1b": "1", "1c": "1"}, federal_income="200000", individual_percent="40", entity_percent="25", payments_510={"16a": "10000"}, reviewed=True)
        # 80,000 x 6.5% = 5,200 + 1,800; 50,000 x 8.25% = 4,125
        self.assertEqual(get(r, "4", "5", "7", "8", "9", "12", "13", "15", "17", "20"), [D(v) for v in (200000, 40, 5200, 1800, 7000, 4125, 11125, 11125, 1125, 1125)])
        r = compute_md510(members={"1b": "2"}, federal_income="90000", schedule_a=HALF, individual_percent="100", cash_flow_limit="1000", reviewed=True)
        self.assertNotIn("5", r)
        self.assertEqual(get(r, "3b", "4", "13", "15"), [D("0.333333"), D(30000), D(2625), D(1000)])
        self.assertEqual(compute_md510(members={"1a": "2"}, federal_income="90000", schedule_a=HALF, reviewed=True)["4"], 90000)   # no nonresident member

    def test_511(self):
        r = compute_md511(members={"1a": "1", "1c": "1"}, federal_income="100000", non_maryland_income="20000", individual_percent="75", entity_percent="25", payments_511={"13a": "8000", "18": "100"}, reviewed=True)
        # 60,000 x 8.75% = 5,250; 20,000 x 8.25% = 1,650
        self.assertEqual(get(r, "3a", "4", "5c", "7", "9", "12", "15", "19"), [D(v) for v in (20000, 80000, 100, 5250, 1650, 6900, 1100, 1000)])

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(income={"9": "1"}), dict(payments={"20": "5"}), dict(schedule_a={"9": {}}), dict(schedule_a={"2a": {"within": "1", "everywhere": "1"}}), dict(special_factor="0.5"),
                    dict(schedule_a=HALF, special_factor="1.5")):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_md500(**{**dict(reviewed=True), **bad})
        for f in (compute_md510, compute_md511):
            for bad in (dict(reviewed=False), dict(individual_percent="50"), dict(members={"1b": "1"}), dict(members={"1b": "1"}, individual_percent="101"),
                        dict(members={"1b": "1", "1c": "1"}, individual_percent="60", entity_percent="60"), dict(schedule_a=HALF, non_maryland_income="5")):
                with self.assertRaises(ValueError, msg=str(bad)):
                    f(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
