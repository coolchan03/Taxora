import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_mi_schedules as sch
from taxora.state_mi_1040 import compute_mi1040

P = "Michigan"
R = dict(federal_agi="53000", exemptions=1, use_tax="0", reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: sch.schedule_1(P, {}, {}), lambda: sch.standard_deduction(P, joint=False, exemptions=D(0)),
                         lambda: sch.other_state_credit(P, {}, income=D(1), tax=D(1)), lambda: sch.property_tax_credit(P, {})):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MiScheduleTests(unittest.TestCase):
    def test_booklet_other_state_example(self):
        r = compute_mi1040(**R, other_states=[dict(state="OH", tax="700", income="10000")])
        self.assertEqual((r["17"], r["18a"], r["18b"], r["21"]), (2006, 700, 381, 1625))      # booklet page 10: 19% x 2,006

    def test_standard_deductions(self):
        f = lambda **k: sch.standard_deduction(P, **{**dict(joint=False, exemptions=D(5800)), **k})
        self.assertEqual(f(birth_year=1950, military_pay="1000", line_11="2000"), ("25", D(17000)))
        self.assertEqual(f(birth_year="1955", social_security="4000"), ("26", D(10200)))
        self.assertEqual(f(birth_year=1951, joint=True, boxes=2), ("25", D(70000)))
        for kw in (dict(birth_year=1945), dict(birth_year=1950, boxes=2)):
            with self.assertRaises(ValueError):
                f(**kw)

    def test_schedule_1(self):
        r = compute_mi1040(**R, schedule_1_additions={"1": "500", "2": "300"}, schedule_1_subtractions={"10": "1000", "11": "5000"},
                           senior_investment={"income": "12000"})
        # 14,688 - 5,000 = 9,688 is less than 12,000
        self.assertEqual((r["11"], r["schedule_1"]["28"], r["13"], r["14"]), (800, 9688, 15688, 38112))
        for kw in (dict(schedule_1_subtractions={"17": "10001"}), dict(additions="1", schedule_1_additions={"1": "1"}), dict(schedule_1_additions={"9": "1"}),
                   dict(schedule_1_subtractions={"27": "1"}, standard_deduction={"birth_year": 1950}),
                   dict(other_government_credit="1", other_states=[{"tax": "1"}])):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_mi1040(**R, **kw)

    def test_property_tax_credit(self):
        f = lambda amounts, **k: sch.property_tax_credit(P, amounts, **k)
        # 3,000 - 3.2% x 40,000 = 1,720 x 60%
        self.assertEqual(f({"9": "90000", "10": "3000", "14": "40000"})["44"], 1032)
        # senior at 25,000: 84% of 3,000 - 800; at 64,000 a 20% cut of 60% x 952
        self.assertEqual((f({"10": "3000", "21": "25000"}, senior=True)["44"], f({"10": "3000", "18": "64000"}, senior=True)["44"]), (1848, 457))
        self.assertEqual(f({"10": "3000", "21": "3500"}, disabled=True)["34"], 35)            # 1%
        # FIP: 25% of resources: 2,000 - 640 = 1,360 x .6 = 816 x 75%
        self.assertEqual(f({"10": "2000", "14": "15000", "27": "5000"})["44"], 612)
        # renter 65+: rent 12,000 - 40% x 26,000 = 1,600; regular 2,760 - 832 = 1,928 x 80% = 1,542
        self.assertEqual(f({"rent": "12000", "21": "26000"}, senior=True)["44"], 1600)
        for amounts in ({"9": "165401"}, {"14": "71501"}, {"99": "1"}):
            with self.assertRaises(ValueError):
                f(amounts)
        r = compute_mi1040(**R, property_tax_claim={"10": "3000", "14": "40000"})
        self.assertEqual(r["26"], 1032)
        with self.assertRaises(ValueError):
            compute_mi1040(**R, property_tax_credit="1", property_tax_claim={"10": "3000"})


if __name__ == "__main__":
    unittest.main()
