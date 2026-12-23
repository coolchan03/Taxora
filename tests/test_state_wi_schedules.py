import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_wi_schedules as sch
from taxora.state_wi_form1 import compute_form1, dependent_deduction, schedule_1, schedule_2
from taxora.state_wi_form1npr import compute_form1npr

P = "Wisconsin Form 1"
F1 = dict(filing_status="single", federal_agi="50000", exemptions=1, use_tax="0", reviewed=True)
NPR = dict(filing_status="single", residency="part-year", federal={"1": "60000", "2": "1000"}, wisconsin={"1": "30500"}, exemptions=1,
           use_tax="0", reviewed=True)
H = dict(age=40, earned_income=True, full_year_resident=True, reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: compute_form1npr(**NPR), lambda: sch.compute_schedule_h(**H), lambda: sch.ratio(D(1), D(2)),
                         lambda: sch.income_schedule(P, "AD", "0", {}), lambda: sch.school_property(P, False),
                         lambda: sch.child_care(P, False, expenses="1"), lambda: sch.other_state_tax(P, [], D(0), D(0)),
                         lambda: sch.earned_income_credit(P, children=1, federal_credit="1"), lambda: schedule_1(P, {}, D(0)),
                         lambda: schedule_2(P, True, {}), lambda: dependent_deduction(D(0), "0"),
                         lambda: sch.settle(P, {}, "1", "2", "123456", "0", "0"), lambda: sch.typed({}, "15", "16", "25", "0", None, "0")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_printed_tables(self):
        rows = {"7050": (169, 212), "10000": (241, 300), "99": (1, 2), "12500": (300, 300), "0": (0, 0)}
        for rent, (heat, none) in rows.items():
            self.assertEqual(sch.school_property(P, False, rent_heat_included=rent)[0], heat)
            self.assertEqual(sch.school_property(P, False, rent_heat_not_included=rent)[0], none)
        self.assertEqual([sch.school_property(P, False, property_tax=t)[1] for t in ("24", "1000", "2499", "2500")], [2, 122, 299, 300])
        self.assertEqual(sch.school_property(P, True, rent_heat_included="7050", property_tax="1000"), (150, 122, 150))
        h = lambda income, tax: sch.compute_schedule_h(**H, wisconsin_income=income, property_taxes=tax)
        self.assertEqual([h(i, "1460")["17"] for i in ("8059", "8060", "15305", "24620", "24680")], [0, 5, 641, 1457, 1460])
        self.assertEqual([h("0", t)["19"] for t in ("5", "10", "505", "1455", "2000")], [10, 12, 404, 1164, 1168])

    def test_homestead(self):
        r = sch.compute_schedule_h(**H, wisconsin_income="9000", household_income={"9b": "3000", "11h": "500"}, dependents=2,
                                   rent_heat_included="6000", rent_heat_not_included="1000")
        # 12,500 - 1,000 = 11,500: Table A 298; rent 1,200 + 250 = 1,450; 1,152: Table B 924
        self.assertEqual((r["10"], r["12c"], r["15"], r["17"], r["18"], r["19"]), (12000, 11500, 1450, 298, 1152, 924))
        for bad in (dict(reviewed=False), dict(age=17), dict(earned_income=False), dict(full_year_resident=False),
                    dict(claimed_as_dependent=True), dict(nursing_home_medicaid=True),
                    dict(wisconsin_income="1", household_income={"8a": "1"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                sch.compute_schedule_h(**{**H, **bad})

    def test_child_care(self):
        r = sch.child_care(P, True, expenses="12000", persons=1, dependent_care_benefits="1000", earned_income="40000",
                           spouse_earned_income="9000", federal_agi="21001")
        self.assertEqual((r["6"], r["9"], r["11"], r["12"]), (10000, 9000, D("0.31"), 2790))
        self.assertEqual([sch.child_care(P, False, expenses="100", federal_agi=a)["11"] for a in ("15000", "15001", "43000", "43001")],
                         [D("0.35"), D("0.34"), D("0.21"), D("0.20")])
        with self.assertRaisesRegex(ValueError, "qualifying person"):
            sch.child_care(P, False, expenses="1", persons=0)

    def test_form1_with_schedules(self):
        r = compute_form1(**F1, additions={"1": "1000", "32a": "200"}, subtractions={"4": "700", "42a": "300", "49a": "200"},
                          school_property={"rent_heat_included": "7050"}, earned_income_credit={"children": 2, "federal_credit": "1000"},
                          other_states=[dict(state="CA", wages="10000", tax="400"), dict(state="MN", wages="5000", tax="250")],
                          blind_worker_expenses="100", withholding="3000", applied_to_next_year="50")
        self.assertEqual((r["schedule_ad"]["33"], r["schedule_sb"]["44"], r["schedule_sb"]["50"], r["7"]), (1200, 1000, 1200, 50000))
        o = r["schedule_os"]
        self.assertEqual((o["32a"], o["33a"], o["38a"], o["38b"], r["20"]),
                         (D("0.2000"), r["12"] - 169 - 50, min(400, (o["33a"] / 5).quantize(D(1))), 250, o["38a"] + 250))
        self.assertEqual((r["30"], r["16a"], r["15"]), (110, 169, 50))
        self.assertEqual((r["22"], r["41"]), (r["12"] - r["21"], 3110 - r["27"] - 50))

    def test_form1_interest_and_dependent(self):
        r = compute_form1(**F1, withholding="1000", underpayment_interest="12")
        self.assertEqual((r["43"], r["45"], r["40"]), (r["27"] - 1000, r["27"] - 988, 0))
        r = compute_form1(**F1, withholding=str(r["27"] + 100), underpayment_interest="12")
        self.assertEqual((r["40"], r["41"], r["45"]), (88, 88, 0))
        r = compute_form1(**{**F1, "federal_agi": "3000", "exemptions": 0}, claimed_as_dependent=True, earned_income="2000")
        self.assertEqual((r["8"], r["11"]), (2450, 550))

    def test_form1_refusals(self):
        ny = dict(state="NY", wages="1", tax="1")
        for bad in (dict(subtractions={"16": "24000"}, school_property={"property_tax": "500"}), dict(applied_to_next_year="1"),
                    dict(school_property={"property_tax": "500"}, veterans_property_tax_credit="1"), dict(additions={"99": "1"}),
                    dict(homestead_credit="1", farmland_schedule_fc="1"), dict(married_couple={"wages": "1"}),
                    dict(other_states=[ny, ny, ny]), dict(other_states=[ny, ny]), dict(other_states=[dict(state="WI", tax="1")]),
                    dict(other_states=[dict(state="NY", tax="1")]), dict(earned_income_credit={"children": 0, "federal_credit": "1"}),
                    dict(part_year_or_nonresident=True)):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_form1(**F1, **bad)

    def test_1npr(self):
        r = compute_form1npr(**NPR, school_property={"property_tax": "1000"}, itemized={"interest": "20000"}, withholding="2000",
                             retirement_penalty="100")
        self.assertEqual((r["30"], r["31"], r["32"], r["33"]), (30500, 61000, D("0.5000"), 61000))
        self.assertEqual(r["37"], 61000 - r["34c"] - 700)
        self.assertEqual((r["39"], r["43c"]), ((r["38"] / 2).quantize(D(1), "ROUND_HALF_UP"), 61))
        self.assertEqual((r["55"], r["52"], r["70"]), (33, r["39"] - 61 - r["40"], 2000 - r["52"] - 33))

    def test_1npr_joint_schedule_m(self):
        r = compute_form1npr(**{**NPR, "filing_status": "mfj", "exemptions": 2}, schedule_m_additions={"1": "500"},
                             schedule_m_subtractions={"40": "300", "75a": "200"}, full_year_spouse=True, homestead_credit="100",
                             married_couple={"wages": "20000", "spouse_wages": "10500", "spouse_adjustments": "500"})
        self.assertEqual((r["15b"], r["28b"], r["30"], r["48"], r["schedule_m"]["79"]), (500, 500, 30500, 300, 500))
        self.assertEqual(compute_form1npr(**{**NPR, "wisconsin": {"1": "0"}})["45"], 0)

    def test_1npr_refusals(self):
        for bad in (dict(reviewed=False), dict(residency="resident"), dict(use_tax=None), dict(full_year_spouse=True),
                    dict(wisconsin={"14": "1"}), dict(federal={"16": "1"}), dict(age_65_filers=1, exemptions=0),
                    dict(residency="nonresident", school_property={"property_tax": "1"}), dict(homestead_credit="1"),
                    dict(residency="nonresident", other_states=[dict(state="NY", wages="1", tax="1")]),
                    dict(school_property={"property_tax": "1"}, veterans_property_tax_credit="1"),
                    dict(schedule_m_subtractions={"50": "1"}, blind_worker_expenses="100"),
                    dict(wisconsin={"15": "1"}, schedule_m_additions={"1": "1"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_form1npr(**{**NPR, **bad})


if __name__ == "__main__":
    unittest.main()
