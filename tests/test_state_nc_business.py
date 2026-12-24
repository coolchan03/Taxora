"""Hand-worked cases for North Carolina Forms CD-405 and CD-401S (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora.state_nc_business import compute_cd401s, compute_cd405, franchise_tax_c, franchise_tax_s

get = lambda r, *k: [r[x] for x in k]


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (lambda: compute_cd405(reviewed=True), lambda: compute_cd401s(reviewed=True), lambda: franchise_tax_c(D(1)), lambda: franchise_tax_s(D(1))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_franchise_edges(self):
        self.assertEqual([franchise_tax_c(D(v)) for v in (0, 133333, 200000, 333334, 1000000, 1200000)], [D(v) for v in (200, 200, 300, 500, 500, 800)])
        self.assertEqual([franchise_tax_s(D(v)) for v in (0, 1000000, 1200000)], [D(v) for v in (200, 200, 500)])

    def test_cd405(self):
        r = compute_cd405(net_worth={"1": "900000", "2": "500000"}, schedule_g={"1a": "500000", "2": "200000", "13": "150000", "19": "4000"}, adjustments={"1a": "6000", "1b": "4000", "3a": "1000"},
                          contributions={"1a": "9000", "2a": "9000", "2d": "500"}, tax_lines={"24b": "2000", "3": "700"}, reviewed=True)
        # 146,000 + 9,000 = 155,000; 5% = 7,750; 147,250; 5% = 7,362.50 -> 7,363 + 500; net 139,387 x 2.25% = 3,136.21; franchise 600 -> 500, overpaid 200
        self.assertEqual(get(r, "2", "6", "9", "10", "20", "21", "22", "23", "26", "28", "30", "33"), [D(v) for v in (500, 200, 155000, 7750, 147250, 7863, 139387, 3136, 1136, -200, 936, 936)])
        self.assertEqual(get(r["schedule_h"], "2", "4", "5"), [D(10000), D(1000), D(9000)])

    def test_apportioned(self):
        r = compute_cd405(net_worth={"1": "3000000"}, federal_income="100000", receipts={"1": {"nc": "100000", "everywhere": "300000"}}, nonapportionable=[{"kind": "rent", "gross": "12000", "expenses": "2000", "nc": "10000"}],
                          tax_lines={"19": "5000"}, reviewed=True)
        # 90,000 x 33.3333% = 29,999.97 -> 30,000 + 10,000 - 5,000 = 35,000 x 2.25% = 787.50; net worth 999,999 -> 500 maximum
        self.assertEqual(get(r, "14w", "14f", "15", "17", "20", "23", "1", "2", "33"), [D(33), "code:3333", D(30000), D(40000), D(35000), D(788), D(999999), D(500), D(1288)])
        self.assertEqual([m.get("title") for m in print_states.needed("NC Form CD-405", r)][1:], ["Schedule C", "Schedule N", "Schedule O"])

    def test_cd401s(self):
        r = compute_cd401s(net_worth={"1": "1200000"}, schedule_g_s={"1a": "300000", "8": "200000"}, schedule_h={"4": "1000"}, additions="2000", deductions="500", income_tax="taxed_s_corporation",
                           tax_lines_s={"20b": "5000", "31": "100"}, reviewed=True)
        # 101,000 + 1,500 = 102,500 x 4.25% = 4,356.25; overpaid 644; franchise 500
        self.assertEqual(get(r, "2", "9", "17", "19", "23", "26", "30", "34"), [D(v) for v in (500, 102500, 102500, 4356, 644, -144, 144, 44)])
        c = compute_cd401s(ordinary_income="100000", income_tax="composite", nonresident_income="40000", reviewed=True)
        self.assertEqual(get(c, "15", "16", "19", "29"), [D(100000), D(40000), D(1700), D(1900)])

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(federal_income="5", schedule_g={"1a": "5"}), dict(net_worth={"9": "5"}), dict(tax_lines={"4": "300"}), dict(tax_lines={"19": "5"}), dict(tax_lines={"24e": "5"}),
                    dict(tax_lines={"35": "5"}), dict(special_percent="101"), dict(special_percent="5", receipts={"1": {"nc": "1", "everywhere": "1"}}), dict(receipts={"9": {}}),
                    dict(schedule_g={"1a": "500", "19": "5"}, contributions={"2a": "5"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_cd405(**{**dict(reviewed=True), **bad})
        for bad in (dict(reviewed=False), dict(income_tax="x"), dict(nonresident_income="5"), dict(tax_lines_s={"18": "5"}), dict(ordinary_income="5", income_tax="composite", nonresident_income="6"), dict(tax_lines_s={"20e": "5"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_cd401s(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
