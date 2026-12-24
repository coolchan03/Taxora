"""Hand-worked cases for Illinois Forms IL-1120, IL-1120-ST and IL-1065 (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora.state_il_business import compute_il1065, compute_il1120, compute_il1120st

get = lambda r, *k: [r[x] for x in k]
ALL = (compute_il1120, compute_il1120st, compute_il1065)


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in ALL:
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_corporation_inside_illinois(self):
        r = compute_il1120(income={"1": "200000", "4": "10000"}, subtractions={"10": "4000"}, tax_lines={"38": "6000", "48": "500", "61b": "18000", "59": "30"}, reviewed=True)
        # 206,000 - 6,000 = 200,000: 5,000 replacement + 14,000 - 500 = 18,500; + 30 - 18,000
        self.assertEqual(get(r, "23", "39", "44", "49", "58", "60", "67"), [D(v) for v in (206000, 200000, 5000, 13500, 18500, 18530, 530)])
        self.assertEqual([m["form"] for m in print_states.needed("IL Form IL-1120", r)], ["IL Form IL-1120"])

    def test_corporation_apportioned(self):
        r = compute_il1120(income={"1": "100000"}, apportionment={"24": "10000", "28": "3000", "29": "1000", "32": "2000"}, tax_lines={"61a": "3500", "64": "100"}, reviewed=True)
        # 90,000 x .333333 = 29,999.97 -> 30,000 + 2,000 = 32,000; 800 + 2,240 = 3,040; overpaid 460
        self.assertEqual(get(r, "30f", "31", "35", "58", "63", "65"), ["code:333333", D(30000), D(32000), D(3040), D(460), D(360)])

    def test_loss(self):
        r = compute_il1120(income={"1": "-50000"}, tax_lines={"36": "20000"}, reviewed=True)
        self.assertEqual(get(r, "37", "39", "60"), [D(-30000), D(-30000), D(0)])

    def test_s_corporation(self):
        r = compute_il1120st(federal={"1": "150000", "8": "5000"}, changes_st={"16": "2000", "24": "7000"}, tax_lines_st={"60": "140000", "65b": "9000"}, reviewed=True)
        # 145,000 + 2,000 - 7,000 = 140,000 x 1.5% = 2,100; entity tax 6,930; due 30
        self.assertEqual(get(r, "13", "35", "56", "61", "64", "71"), [D(v) for v in (145000, 140000, 2100, 6930, 9030, 30)])

    def test_partnership(self):
        r = compute_il1065(federal={"1": "100000"}, changes_1065={"20": "20000", "26": "20000"}, allocation={"40": "4", "41": "1"}, tax_lines_1065={"59a": "300"}, reviewed=True)
        # 100,000 x 25% = 25,000; exemption 1,000 x .25 = 250; 24,750 x 1.5% = 371.25
        self.assertEqual(get(r, "47", "51f", "52", "53", "58", "62", "71"), [D(25000), "code:250000", D(250), D(24750), D(371), D(671), D(671)])
        self.assertEqual(compute_il1065(federal={"1": "250001"}, reviewed=True)["52"], D(0))
        self.assertEqual(compute_il1065(federal={"1": "250000"}, reviewed=True)["52"], D(1000))
        self.assertEqual(compute_il1065(investment_partnership=True, federal={"1": "50000"}, tax_lines_1065={"59b": "70"}, reviewed=True)["64"], D(70))

    def test_refusals(self):
        for f in ALL:
            with self.assertRaises(ValueError):
                f()
        for bad in (dict(income={"9": "1"}), dict(income={"1": "900000"}, tax_lines={"38": "500001"}), dict(income={"1": "5"}, tax_lines={"38": "6"}), dict(tax_lines={"36": "5"}), dict(tax_lines={"64": "5"}),
                    dict(tax_lines={"51": "5"}), dict(apportionment={"28": "1", "29": "2"}), dict(apportionment={"24": "1"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_il1120(**bad, reviewed=True)
        for bad in (dict(tax_lines_1065={"59b": "5"}), dict(investment_partnership=True, tax_lines_1065={"57": "5"}), dict(tax_lines_1065={"60": "100", "59a": "5"}), dict(tax_lines_1065={"61": "5"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_il1065(**bad, reviewed=True)


if __name__ == "__main__":
    unittest.main()
