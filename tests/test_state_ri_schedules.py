import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_ri_schedules as sch
from taxora.state_ri_1040 import compute_ri1040

BASE = dict(filing_status="single", federal_agi="41300", exemptions=1, use_tax="0", mandate_penalty="0", reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: sch.compute_ri1040nr(**BASE), lambda: sch.earned_income_credit("x", "0"),
                         lambda: sch.other_state_credit("x", {}, tax=D(0), modified_agi=D(1)), lambda: sch.allocate_wages(wages="0", days_outside=0),
                         lambda: sch.allocate_business(income="0"), lambda: sch.compute_ri1040h(household={}, persons=1)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class RiScheduleTests(unittest.TestCase):
    def test_resident_schedules(self):
        r = compute_ri1040(**BASE, other_state=dict(state="MA", income="10325", tax="500"), federal_eitc="1000")
        self.assertEqual((r["8"], r["9b"], r["14d"]), (950, 238, 160))        # 950 x .2500 = 237.50
        for kw in (dict(other_state_credit="5", other_state={"tax": "5"}), dict(earned_income_credit="5", federal_eitc="5")):
            with self.assertRaises(ValueError):
                compute_ri1040(**BASE, **kw)

    def test_nonresident(self):
        s2 = {"1": {"rhode_island": "20650", "federal": "40000"}, "2": {"federal": "1800"}, "9": {"federal": "500"}}
        r = sch.compute_ri1040nr(**BASE, schedule_2=s2, federal_eitc="1000", withholding="600")
        self.assertEqual((r["allocation"], r["11"], r["17d"], r["17f"], r["17g"], r["17h"], r["19"]),
                         (D("0.5000"), 475, 80, 680, 0, 680, 205))
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Rhode Island"))
        self.assertEqual(sch.compute_ri1040nr(**BASE)["11"], 950)             # all income from Rhode Island

    def test_part_year(self):
        s3 = {"1": {"resident": "20000", "nonresident": "21300", "ri_source": "4780"}}
        r = sch.compute_ri1040nr(**BASE, schedule_3=s3, other_state=dict(state="MA", income="6195", tax="300", agi="8000"))
        # 24,780 / 41,300 = .6000: 570; 6,195 / 24,780 = .25: 143 (142.50); 300 x .7744 = 232
        self.assertEqual((r["allocation"], r["schedule"]["17"], r["schedule"]["21"], r["schedule"]["26"], r["11"]), (D("0.6000"), 570, 143, 232, 427))

    def test_refusals(self):
        good = {"1": {"rhode_island": "1", "federal": "41300"}}
        for kw in (dict(reviewed=False), dict(amended=True), dict(use_tax=None), dict(schedule_2=good, schedule_3=good), dict(other_state={"tax": "1"}),
                   dict(schedule_2={"1": {"federal": "5"}}), dict(schedule_2={"99": {}}), dict(credit_to_estimated="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                sch.compute_ri1040nr(**{**BASE, **kw})

    def test_allocations(self):
        r = sch.allocate_wages(wages="52000", days_outside=48, sick_days=5, vacation_days=10, other_days=110, reviewed=True)
        self.assertEqual((r["7"], r["9"], r["11"]), (240, 192, 41600))
        r = sch.allocate_business(income="-10000", property=dict(rhode_island="1", everywhere="4"), sales=dict(rhode_island="3", everywhere="4"), reviewed=True)
        self.assertEqual((r["8"], r["amount"]), (D("0.5000"), -5000))
        for call in (lambda: sch.allocate_wages(wages="1", days_outside=400, reviewed=True), lambda: sch.allocate_wages(wages="1", days_outside=1),
                     lambda: sch.allocate_wages(wages="1", days_outside=300, other_days=100, reviewed=True),
                     lambda: sch.allocate_business(income="1", reviewed=True), lambda: sch.allocate_business(income="1"),
                     lambda: sch.allocate_business(income="1", sales=dict(rhode_island="2", everywhere="1"), reviewed=True)):
            with self.assertRaises(ValueError):
                call()

    def test_property_tax_relief(self):
        f = lambda income, persons=1, **k: sch.compute_ri1040h(household={"24": income}, persons=persons, eligible=True, reviewed=True, **k)
        self.assertEqual(f("15000", property_tax="1200")["13"], 300)          # 1,200 - 6%
        self.assertEqual(f("15000", 2, property_tax="1200")["13"], 450)       # 5%
        self.assertEqual(f("10000", rent="4000")["13"], 400)                  # 800 - 4%
        self.assertEqual(f("6990", property_tax="2000")["13"], 700)
        for call in (lambda: f("40731"), lambda: f("1", property_tax="1", rent="1"), lambda: f("1", 0),
                     lambda: sch.compute_ri1040h(household={}, persons=1, reviewed=True), lambda: sch.compute_ri1040h(household={}, persons=1, eligible=True),
                     lambda: sch.compute_ri1040h(household={"99": "1"}, persons=1, eligible=True, reviewed=True)):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
