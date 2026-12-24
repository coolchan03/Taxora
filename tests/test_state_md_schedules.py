import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora import state_md_schedules as s
from taxora.state_md_502 import compute_502, income_factor, local_rate
from taxora.state_md_505 import compute_505, compute_515


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        calls = (lambda: s.form_502su(amounts={}), lambda: s.form_502cg(federal_agi="0"), lambda: s.pension_exclusion([]),
                 lambda: s.two_income("mfj", []), lambda: s.personal_credits(filing_status="single", line_7="0", tax="0", local_rate=D(0)),
                 lambda: s.care_decimal(True, 0), lambda: s.form_502cr(filing_status="single", federal_agi="0", taxable=0, gain=0, tax=0, surtax=0),
                 lambda: local_rate("howard"), lambda: income_factor(D(1), D(1)),
                 lambda: compute_505(filing_status="single", income={}, exemptions=1),
                 lambda: compute_515(filing_status="single", income={}, exemptions=1, county="howard"))
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for n, fn in enumerate(calls):
                with self.assertRaisesRegex(ValueError, "not active", msg=str(n)):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form502Tests(unittest.TestCase):
    def run_(self, **kw):
        return compute_502(**{**dict(filing_status="single", federal_agi="56525", county="howard", exemptions=1, reviewed=True), **kw})

    def test_lines_and_worksheets(self):
        r = self.run_(filing_status="mfj", federal_agi="120000", exemptions=2, lines={"2": {"amount": "500"}, "11": {"amount": "8000"},
                      "42": {"amount": "100"}, "35": {"amount": "25"}, "51a": {"amount": "7"}},
                      worksheets=dict(pensions=[dict(pension="45000", benefits="10000"), dict(pension="4000", ranger="20000")],
                                      incomes=[dict(agi="60000", additions="500", subtractions="39200"), dict(agi="60000", subtractions="59100")]),
                      form_502su={"kk": {"amount": "300"}, "xa": {"amount": "2500"}})
        # 13A: 31,200 + 4,000; 13E: 15,000; 13D: smaller of 21,300 and 900
        self.assertEqual([r[k] for k in ("6", "10a", "10b", "13", "14", "15")], [D(500), D(35200), D(15000), D(2800), D(900), D(61900)])
        self.assertEqual((r["40"] - r["34"], r["46"], r["52"] - r["47"]), (D(25), D(100), D(7)))
        for bad in (dict(additions="1", lines={"2": {"amount": "1"}}), dict(lines={"6": {"amount": "1"}}), dict(lines={"12": {"amount": "5"}}),
                    dict(lines={"49": {"amount": "99999"}}), dict(worksheets=dict(incomes=[{}, {}])), dict(form_502su={"zz": {"amount": "1"}}),
                    dict(form_502su={"a": {"amount": "1"}}, lines={"13": {"amount": "1"}})):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**bad)

    def test_part_year(self):
        r = self.run_(federal_agi="60000", part_year=True, lines={"12": {"amount": "20000"}})
        # factor .666667: 3,350 -> 2,233; 3,200 -> 2,133; 40,000 - 4,366
        self.assertEqual((r["17"], r["19"], r["20"]), (D(2233), D(2133), D(35634)))

    def test_earned_income_and_poverty(self):
        r = self.run_(federal_agi="14000", worksheets=dict(federal_eic="300", earned_income="14000", household=1))
        # taxable 7,450: 90 + 4,475 x .0475 = 302.56 (row 7,450-7,500, middle 7,475); 18A.1 credit 300; poverty 700; local .032
        self.assertEqual([r[k] for k in ("21", "22", "23", "29", "30", "27", "33")], [D(303), D(300), D(700), D(96), D(448), D(0), D(0)])
        r = self.run_(filing_status="hoh", exemptions=3, federal_agi="22000", worksheets=dict(
            federal_eic="5000", qualifying_child=True, earned_income="22000", household=3, children=2))
        # taxable 5,700; tax 90 + 2,725 x .0475 = 219; 22 = 2,500; 44 = 2,250 - 219; child 2 x (500 - 350)
        self.assertEqual([r[k] for k in ("21", "22", "44", "45")], [D(219), D(2500), D(2031), D(300)])
        self.assertNotIn("23", r)
        for bad in (dict(household=9), dict(federal_eic="-1"), dict(children=-1)):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(federal_agi="1000", worksheets=bad)

    def test_502cr(self):
        r = self.run_(form_502cr=dict(states=[dict(income="10000", tax="600")], b2="600", seniors=1, k1="40",
                                      teachers=[dict(tuition="2000", reimbursed="300")], insured=[dict(age=40, premium="900"), dict(age=41, premium="100")],
                                      easements=[dict(conveyed="9000", received="8900")], i2="1000", dd1="10", cc9="75"))
        c = r["form_502cr"]
        # line 3 39,975: 90 + 36,975 x .0475 = 1,846.31; 2,321 - 1,846 = 475; local 1,599 - 1,279 = 320
        self.assertEqual([c[k] for k in ("a4", "a10", "a13", "a16", "a17", "a18")], [D(1846), D(475), D(320), D(600), D(475), D(125)])
        # AGI 56,525: 14 steps from .3200 -> .2752
        self.assertEqual([c[k] for k in ("b3", "b4", "c7", "e5", "f6", "i5", "m1", "aa14")],
                         [D("0.2752"), D(165), D(1500), D(580), D(100), D(250), D(1000), D(4110)])
        self.assertEqual((r["21a"], r["24"], r["31"], r["45"], r["27"]), (D(10), D(4110), D(125), D(75), D(0)))
        two = self.run_(form_502cr=dict(states=[dict(income="10000", tax="600"), dict(income="10000", tax="200")]))
        self.assertEqual((two["24"], two["form_502cr"]["a17"], "a4" in two["form_502cr"]), (D(675), D(675), False))
        for bad in (dict(form_502cr=dict(b9="1")), dict(form_502cr=dict(dd1="1"), recapture="1"), dict(form_502cr=dict(b2="-1")),
                    dict(form_502cr=dict(k1="1"), state_credits="5")):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**bad)

    def test_502cg(self):
        r = self.run_(federal_agi="500000", form_502cg=dict(line_1="100000", line_2="30000", line_6="5000"))
        self.assertEqual((r["20a"], r["21b"]), (D(65000), D(1300)))
        for bad in (dict(federal_agi="350000", form_502cg=dict(line_1="5")), dict(federal_agi="500000", form_502cg=dict(line_9="5")),
                    dict(federal_agi="500000", form_502cg=dict(line_1="5"), capital_gain_surtax_base="5")):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**bad)
        self.assertEqual([p.get("title") for p in print_states.needed("MD Form 502", r)], [None, "Form 502CG"])


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NonresidentTests(unittest.TestCase):
    INCOME = {"1": {"A": "80000", "B": "50000"}, "2": {"A": "1000"}, "7": {"A": "-3000"}, "16": {"A": "2000", "B": "500"}}

    def test_505(self):
        r = compute_505(filing_status="single", income=self.INCOME, exemptions=1, withholding="4000", applied="5", reviewed=True)
        n = r["form_505nr"]
        # 17: 76,000 / 49,500 / 26,500; 18 = 3,000 + 1,500; 25 = 80,500 -> factor 1; 31 = 80,500 - 3,350 - 3,200
        self.assertEqual([r[k] for k in ("17_A", "17_B", "17_C", "18", "21", "29", "31")],
                         [D(76000), D(49500), D(26500), D(4500), D(80500), D(1), D(73950)])
        # 6b = 31,000; 8 = 49,500; 9 = .651316; 10a = 2,182; 12 = 2,084; 13 = 45,234; 15 = .611684
        self.assertEqual([n[k] for k in ("6b", "8", "9", "10a", "12", "13", "15")],
                         [D(31000), D(49500), D("0.651316"), D(2182), D(2084), D(45234), D("0.611684")])
        # tax at 73,975: 90 + 70,975 x .0475 = 3,461; x .611684 = 2,117; 2.25% x 45,234 = 1,018
        self.assertEqual([r[k] for k in ("32a", "32b", "32e", "51", "53")], [D(2117), D(1018), D(3135), D(865), D(860)])
        self.assertEqual([p.get("title") for p in print_states.needed("MD Form 505", r)], [None, "Form 505NR"])
        for bad in (dict(income={"9": {"B": "1"}}), dict(income={"15": {"A": "1"}}), dict(reviewed=False), dict(applied="99999"),
                    dict(form_502cr=dict(seniors=1)), dict(form_502cr=dict(b2="1")), dict(subtracted_in_column_3="1"),
                    dict(form_502cg=dict(line_1="1"))):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_505(**{**dict(filing_status="single", income=self.INCOME, exemptions=1, reviewed=True), **bad})

    def test_505_itemized_and_poverty(self):
        r = compute_505(filing_status="mfj", income={"1": {"A": "20000", "B": "10000"}}, exemptions=2, itemized_total="9000",
                        itemized_income_taxes="1000", earned_income="20000", household=2, other_subtractions="1000", reviewed=True)
        # 25 = 19,000, factor .95; 505NR line 8 = 20,000 - 1,000 - 10,000 = 9,000, factor .45; 1,000 x .45
        self.assertEqual((r["26e"], r["26"], r["form_505nr"]["9"], r["33"]), (D(8000), D(7600), D("0.450000"), D(450)))

    def test_515(self):
        income = {"1": {"A": "60000", "B": "60000"}, "2": {"A": "500"}}
        r = compute_515(filing_status="single", income=income, exemptions=1, county="howard", withholding="4000",
                        pennsylvania_resident=True, reviewed=True)
        n = r["form_505nr"]
        # 32 = 60,500 - 6,550 = 53,950; 8 = 60,000, 9 = .991736; 10 = 3,322; 12 = 3,174; 13 = 53,504; 15 = .991733
        self.assertEqual([n[k] for k in ("1", "9", "13", "15")], [D(53950), D("0.991736"), D(53504), D("0.991733")])
        # tax at 53,975: 90 + 50,975 x .0475 = 2,511; x .991733 = 2,490; local 53,504 x .032 = 1,712
        self.assertEqual([r[k] for k in ("33", "39", "48", "51", "55")], [D(2490), D(1712), D(4202), D(2490), D(2288)])
        r = compute_515(filing_status="single", income={"1": {"A": "12000", "B": "12000"}}, exemptions=1, county="frederick",
                        earned_income="12000", household=1, reviewed=True)
        self.assertEqual((r["34"], r["40"]), (D(600), D(270)))                    # 5% and .0225
        for bad in (dict(income={"2": {"B": "1"}}), dict(county="x"), dict(reviewed=False), dict(applied="1")):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_515(**{**dict(filing_status="single", income=income, exemptions=1, county="howard", reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
