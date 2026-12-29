import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_me_schedules as sch
from taxora.state_me_1040me import compute_1040me

BASE = dict(filing_status="single", federal_agi="50000", exemptions=1, use_tax="0", reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: sch.schedules_1({}, {}), lambda: sch.schedule_nr({}, maine_agi=D(1), tax=D(1)),
                         lambda: sch.other_jurisdiction_credit((), maine_agi=D(1), tax=D(1)), lambda: sch.adult_dependent_care("0", 1, federal_agi=D(0)),
                         lambda: sch.dependent_exemption_credit("single", 0, maine_agi=D(0)), lambda: sch.sales_tax_fairness_credit("single", {}),
                         lambda: sch.property_tax_fairness_credit("single", {}), lambda: sch.child_care_credit("0", "0", "0", "0"),
                         lambda: sch.earned_income_credit("0")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MeScheduleTests(unittest.TestCase):
    def test_schedules_1(self):
        r = compute_1040me(**BASE, schedule_1a={"1": "500"}, schedule_1s={"1": "200", "2": "300"},
                           pensions=[dict(military="1000", other="60000", social_security="40000")])
        # 1,000 + (48,216 - 40,000); federal AGI 50,000 is under the pension phaseout threshold
        self.assertEqual((r["schedule_1"]["S4"], r["15a"], r["15b"], r["16"]), (9216, 500, 9716, 40784))
        # Phaseout worksheet: single, federal AGI 175,000 is 50,000 over 125,000 / 100,000 = .5000.
        phased = compute_1040me(**{**BASE, "federal_agi": "175000"}, pensions=[dict(military="1000", other="60000", social_security="40000")])
        self.assertEqual(phased["schedule_1"]["S4"], 5108)                  # 8,216 x 50% = 4,108 + 1,000
        capped = sch.schedules_1({}, {}, [dict(military="1000", other="60000", social_security="40000")],
                                 filing_status="single", federal_agi="225000")
        self.assertEqual(capped["S4"], 1000)                               # phaseout ratio capped at 1.0000
        self.assertEqual(sch.schedules_1({}, {}, [dict(military="1000", other="60000", social_security="40000")],
                                         filing_status="mfs", federal_agi="200000")["S4"], 1000)  # 75,000 / 50,000 = 1
        for call in (lambda: sch.schedules_1({"11": "1"}, {}), lambda: sch.schedules_1({}, {"4": "1"}), lambda: sch.schedules_1({}, {"16": "1466"}),
                     lambda: sch.schedules_1({}, {}, [{}] * 3), lambda: compute_1040me(**BASE, additions="1", schedule_1a={"1": "1"})):
            with self.assertRaises(ValueError):
                call()

    def test_printed_other_jurisdiction_examples(self):
        f = lambda tax: sch.other_jurisdiction_credit([dict(place="MA", income="10000", tax="456")], maine_agi=D(50000), tax=D(tax))
        self.assertEqual((f(1760), f(2500)), (352, 456))

    def test_nonresident_credit(self):
        r = compute_1040me(**BASE, residency="nonresident", schedule_nr=dict(maine="13000", non_maine="39000", adjustments="2000"))
        # 39,000 / 52,000 = .75; 39,000 - 1,500 = 37,500 / 50,000 = .75; taxable 29,850: 1,554 + 6.75% x 3,050 = 1,760 (1,759.88)
        self.assertEqual((r["20"], r["schedule_nr"]["6"], r["21"], r["22"]), (1760, 37500, 1320, 440))
        self.assertEqual(sch.schedule_nr(dict(maine="-5", non_maine="100"), maine_agi=D(95), tax=D(10))["9"], 10)
        self.assertEqual(sch.schedule_nr(dict(maine="100", non_maine="-5"), maine_agi=D(95), tax=D(10))["9"], 0)
        for kw in (dict(residency="nonresident"), dict(schedule_nr={"maine": "1"}), dict(residency="x"),
                   dict(residency="part-year", schedule_nr={"maine": "1"}, other_jurisdictions=[{"tax": "1"}])):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_1040me(**BASE, **kw)

    def test_adult_care(self):
        self.assertEqual(sch.adult_dependent_care("9000", 2, federal_agi=D(15000)), (500, 25))          # 6,000 x 35% x 25%
        self.assertEqual(sch.adult_dependent_care("3000", 1, federal_agi=D(17001)), (248, 0))           # 33%: 990 x 25% = 247.50
        self.assertEqual(sch.adult_dependent_care("3000", 1, federal_agi=D(90000)), (150, 0))
        r = compute_1040me(**BASE, adult_care=dict(expenses="3000", people=1))
        self.assertEqual((r["25c"], r["23"]), (150, 0))
        with self.assertRaises(ValueError):
            sch.adult_dependent_care("1", 0, federal_agi=D(0))

    def test_dependent_exemption(self):
        f = lambda agi, status="hoh", d=2, y=1: sch.dependent_exemption_credit(status, d, y, maine_agi=D(agi))
        self.assertEqual((f(125000), f(125001), f(126000), f(200000), f(75500, "mfs", 1, 0)), (915, 895, 875, 0, 285))
        self.assertEqual(compute_1040me(**BASE, dependents=1)["25c"], 305)
        with self.assertRaises(ValueError):
            f(1, "single", 1, 2)

    def test_sales_tax_fairness_tables(self):
        f = lambda status, income, dependents=0: sch.sales_tax_fairness_credit(status, dict(total_income=str(income), dependents=dependents))
        self.assertEqual([f("single", x) for x in (25450, 25451, 32450, 32950, 32951)], [155, 145, 15, 5, 0])
        self.assertEqual([f("mfj", 59900, d) for d in (0, 1, 2, 3)], [35, 70, 100, 100])                # printed example: $100
        self.assertEqual([f("hoh", 48700, d) for d in (0, 1, 2, 3)] + [f("hoh", 51700, 3)], [5, 5, 40, 70, 10])
        for call in (lambda: f("mfs", 0), lambda: compute_1040me(**BASE, sales_tax_credit="1", sales_tax_fairness={"total_income": "1"})):
            with self.assertRaises(ValueError):
                call()

    def test_property_tax_fairness_credit(self):
        # Official Schedule PTFC/STFC lines 4-16: single, total income 30,000, property tax 1,500.
        f = lambda **k: sch.property_tax_fairness_credit("single", {**{"total_income": "30000", "property_tax": "1500"}, **k})
        r = f()
        self.assertEqual((r["8"], r["9"], r["10"], r["11"], r["12"], r["13"], r["16"]), (2550, 1500, 1200, 300, 1000, 300, 300))
        self.assertTrue(r["eligible"])
        self.assertEqual(f(disabled_veteran=True)["16"], 600)                 # line 14a adds line 13
        self.assertEqual(f(age_65=True)["16"], 300)                             # line 8 4,100, line 12 2,000
        self.assertEqual(f(total_income="63750")["16"], 0)                     # limit is strictly less than 63,750
        self.assertFalse(f(total_income="63750")["eligible"])
        # Rent 12,000 including utilities with no known part: 15% = 1,800; net rent 10,200; 15% = 1,530.
        r = sch.property_tax_fairness_credit("single", dict(total_income="30000", rent="12000", rent_includes_utilities=True))
        self.assertEqual((r["5c"], r["5d"], r["5e"], r["6"], r["9"], r["11"], r["16"]), (1800, 10200, 1530, 1530, 1530, 330, 330))
        self.assertEqual(sch.property_tax_fairness_credit("hoh", dict(total_income="82500", dependents=2, property_tax="2000"))["eligible"], True)
        self.assertEqual(sch.property_tax_fairness_credit("hoh", dict(total_income="82500", dependents=1, property_tax="2000"))["eligible"], False)
        for call in (lambda: sch.property_tax_fairness_credit("mfs", {}),
                     lambda: f(rent="100", rent_includes_utilities=True, utilities_part="101")):
            with self.assertRaises(ValueError):
                call()

    def test_child_care_and_earned_income_credit(self):
        # Official Child Care Credit Worksheet: 6,000 total, column A 4,000, column B 2,000, federal credit 1,200.
        cc = sch.child_care_credit("6000", "4000", "2000", "1200")
        self.assertEqual((cc["1b_a"], cc["1b_b"], cc["2a_a"], cc["2a_b"], cc["3_a"], cc["3_b"], cc["4"], cc["5"], cc["6"]),
                         (D("0.6667"), D("0.3333"), D(800), D(400), D(200), D(200), D(400), D(400), D(0)))
        cc = sch.child_care_credit("6000", "6000", "0", "2400")
        self.assertEqual((cc["4"], cc["5"], cc["6"]), (600, 500, 100))       # $500 refundable limit
        r = compute_1040me(**BASE, child_care=dict(total_expenses="6000", regular_expenses="6000", star5_expenses="0", federal_credit="2400"))
        self.assertEqual((r["25c"], r["23"]), (500, 100))
        self.assertEqual(sch.earned_income_credit("1000"), 250)                 # 25% with a qualifying child
        self.assertEqual(sch.earned_income_credit("1000", False), 500)          # 50% without
        r = compute_1040me(**BASE, federal_eitc="1000", eitc_has_qualifying_child=False)
        self.assertEqual(r["25c"], 500)
        with self.assertRaises(ValueError):
            sch.child_care_credit("1000", "600", "500", "100")

    def test_property_tax_fairness_wiring(self):
        r = compute_1040me(**BASE, property_tax_fairness=dict(total_income="30000", property_tax="1500"))
        self.assertEqual(r["25d"], 300)
        self.assertEqual(r["property_tax_fairness"]["16"], 300)
        for kw in (dict(property_tax_credit="1", property_tax_fairness={"total_income": "1"}),
                   dict(property_tax_fairness={"total_income": "1"}, residency="nonresident", schedule_nr={"maine": "0", "non_maine": "1"})):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_1040me(**BASE, **kw)


if __name__ == "__main__":
    unittest.main()
