"""Hand-worked cases for California Forms 100, 100S, 565 and 568 (synthetic amounts)."""
import unittest
from decimal import Decimal as D

from taxora import print_states, release_scope
from taxora import state_ca_business as ca

get = lambda r, *k: [r[x] for x in k]
titles = lambda form, r: [m["title"] for m in print_states.needed(form, r) if m.get("title")]


@unittest.skipIf(release_scope.states_active(), "only with state packages off")
class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        for f in (ca.compute_form_100, ca.compute_form_100s, ca.compute_form_565, ca.compute_form_568):
            with self.assertRaisesRegex(ValueError, "not active"):
                f(reviewed=True)
        with self.assertRaisesRegex(ValueError, "not active"):
            ca.llc_fee(D(1))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_form_100(self):
        r = ca.compute_form_100(schedule_f={"1a": "900000", "13": "300000", "17": "20000", "19": "5000", "21a": "0"}, schedule_v={"1": "50000", "2": "400000", "6": "60000"},
                                adjustments={"3": "8000", "8": "5000"}, contributions="30000", tax_lines={"19": "10000", "24": "1000", "32": "9000", "42": "0"}, reviewed=True)
        # cost 390,000; gross profit 510,000; net 185,000; line 9 198,000; contributions limited to 19,800; 178,200 - 10,000 = 168,200 x 8.84% = 14,868.88
        self.assertEqual(get(r["schedule_v"], "5", "7"), [D(450000), D(390000)])
        self.assertEqual(get(r, "1", "9", "14", "18", "22", "23", "28", "40", "45"), [D(v) for v in (185000, 198000, 19800, 178200, 168200, 14869, 13869, 4869, 4869)])
        self.assertEqual(titles("CA Form 100", r), ["Schedule F", "Schedule V"])

    def test_minimum_first_year_and_loss(self):
        self.assertEqual(ca.compute_form_100(net_income="-5000", reviewed=True)["30"], D(800))
        self.assertEqual(ca.compute_form_100(net_income="-5000", franchise_tax="first_year", reviewed=True)["30"], D(0))
        self.assertEqual(ca.compute_form_100(net_income="5000", franchise_tax="first_year", reviewed=True)["30"], D(442))
        self.assertEqual(ca.compute_form_100(net_income="100000", kind="financial", reviewed=True)["30"], D(10840))
        self.assertEqual(ca.compute_form_100(kind="inactive_mining", reviewed=True)["30"], D(25))

    def test_schedule_r_and_contributions(self):
        r = ca.compute_form_100(net_income="100000", contributions="4000", schedule_r={"3": "6000", "19b": "6000"}, sales={"1a": "800000", "ca": "200000", "aii": "200000", "ci": "50000"}, reviewed=True)
        s = r["schedule_r"]
        # 96,000 less 6,000 = 90,000 x 25% = 22,500 + 6,000 = 28,500; R-6: line 11 = 28,500 + 1,000 = 29,500; 4,000 x 29,500 / 100,000 = 1,180; adjustment 1,000 - 1,180 = -180
        self.assertEqual(get(s, "1c", "17", "18aw", "18af", "18b", "33", "r6_14b", "34", "35"), [D(96000), D(90000), D(25), "code:0000", D(22500), D(28500), D(1180), D(-180), D(28320)])
        self.assertEqual(r["23"], D(2503))                                                             # 28,320 x 8.84% = 2,503.49
        self.assertIn("Schedule R", titles("CA Form 100", r))

    def test_form_100s(self):
        # booklet page 19: 100,000 of income and one QSub: 1,500 + 800 = 2,300
        self.assertEqual(ca.compute_form_100s(net_income="100000", qsubs=1, reviewed=True)["21"], D(2300))
        # booklet page 19: no income, two QSubs: 800 + 1,600
        self.assertEqual(ca.compute_form_100s(qsubs=2, reviewed=True)["21"], D(2400))
        r = ca.compute_form_100s(schedule_f_100s={"1a": "200000", "8": "100000"}, elective_income="100000", tax_lines_100s={"35": "9300"}, schedule_k_100s={"1": {"federal": "101000", "adjustment": "-1000"},
                                 "12a": {"federal": "500"}}, schedule_j={"5": "100"}, reviewed=True)
        self.assertEqual(get(r, "21", "29", "30", "40", "45"), [D(v) for v in (1500, 9300, 10800, 1600, 1600)])
        self.assertEqual(get(r["schedule_k"], "1_d", "19_b", "19_d"), [D(100000), D(100500), D(99500)])
        self.assertEqual(titles("CA Form 100S", r), ["Schedule F", "Schedule J", "Schedule K"])

    def test_form_565(self):
        r = ca.compute_form_565(income={"1a": "100000", "5": "2000", "14": "30000", "17a": "9000", "17b": "4000"}, elective_income="50000", payments={"29": "800", "30": "4000", "32": "50"}, reviewed=True)
        self.assertEqual(get(r, "12", "22", "23", "25", "27", "33", "35", "38"), [D(v) for v in (98000, 35000, 63000, 4650, 5450, 4750, 700, 700)])

    def test_llc_fee_edges(self):
        self.assertEqual([ca.llc_fee(D(v)) for v in (249999, 250000, 499999, 500000, 999999, 1000000, 4999999, 5000000)], [D(v) for v in (0, 900, 900, 2500, 2500, 6000, 6000, 11790)])

    def test_form_568(self):
        r = ca.compute_form_568(income={"1a": "400000", "13": "50000"}, cost_of_goods={"2": "150000"}, worksheet_iw={"1a": "250000", "1b": "150000", "8a": "120000"},
                                nonconsenting=[{"name": "A", "kind": "other", "income": "10000", "withheld": "700"}, {"name": "B", "kind": "s_corporation", "income": "1000", "withheld": "90"}],
                                payments_568={"8": "3300", "10": "1000"}, schedule_k={"1": {"federal": "200000"}}, reviewed=True)
        # income 250 + 150 + 120 = 520,000: fee 2,500; member A 1,230 - 700 = 530, B 15 - 90 = 0
        self.assertEqual(get(r, "1", "2", "3", "5", "7", "17", "19"), [D(v) for v in (520000, 2500, 800, 530, 3830, 470, 470)])
        self.assertEqual(titles("CA Form 568", r), ["Schedule A", "Schedule B", "Schedule T", "Schedule K", "Schedule IW"])
        self.assertEqual(ca.compute_form_568(deployed_military=True, worksheet_iw={"1a": "900000"}, reviewed=True)["7"], D(0))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(kind="x"), dict(franchise_tax="x"), dict(net_income="5", schedule_f={"1a": "1"}), dict(schedule_v={"1": "1"}), dict(adjustments={"9": "1"}),
                    dict(net_income="1000000", tax_lines={"19": "5"}), dict(net_income="100", tax_lines={"21": "500"}), dict(net_income="10000", tax_lines={"24": "500"}),
                    dict(schedule_f={"1a": "100", "19": "5"}, contributions="5"), dict(tax_lines={"42": "5"}), dict(sales={"1a": "5", "ci": "6"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                ca.compute_form_100(**{**dict(reviewed=True), **bad})
        for bad in (dict(reviewed=False), dict(kind="inactive_mining"), dict(tax_lines_100s={"33": "900"}), dict(net_income="50", schedule_k_100s={"1": {"federal": "40"}})):
            with self.assertRaises(ValueError, msg=str(bad)):
                ca.compute_form_100s(**{**dict(reviewed=True), **bad})
        for bad in (dict(reviewed=False), dict(payments={"28": "900"}), dict(sales={"1a": "5"}), dict(schedule_k={"1": {"federal": "5"}}), dict(schedule_k={"99": {}})):
            with self.assertRaises(ValueError, msg=str(bad)):
                ca.compute_form_565(**{**dict(reviewed=True), **bad})
        for bad in (dict(reviewed=False), dict(income={"1a": "5"}), dict(nonconsenting=[{"name": "A", "kind": "x", "income": "1"}]), dict(payments_568={"18": "5"}), dict(payments_568={"11": "5000"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                ca.compute_form_568(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
