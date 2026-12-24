import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_dc_schedules as sch
from taxora.state_dc_d40 import compute_d40

P = "DC D-40"
R = dict(filing_status="single", federal_agi="55000", reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: sch.standard_deduction("single", 0), lambda: sch.itemized(P, dc_agi=D(0), separate=False),
                         lambda: sch.calculation_j(P, {}, None), lambda: sch.schedule_i(P, {}, {}),
                         lambda: sch.out_of_state_credit(P, {}, dc_agi=D(0), tax=D(0)), lambda: sch.schedule_u(P, dc_agi=D(0), tax=D(0)),
                         lambda: sch.schedule_h(P, federal_agi="0"), lambda: sch.childless_credit(P, earned_income="0", federal_agi="0")):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_itemized(self):
        amounts = dict(total="30000", state_local="12000", real_estate="8000", other_taxes="500", not_limited="4000")
        self.assertEqual(sch.itemized(P, dc_agi=D(200000), separate=False, **amounts), 26500)
        # 22,500 limited part less 5% x 100,000
        self.assertEqual(sch.itemized(P, dc_agi=D(300000), separate=False, **amounts), 21500)
        self.assertEqual(sch.itemized(P, dc_agi=D(900000), separate=True, **amounts), 4000)

    def test_schedule_h(self):
        h = lambda **k: sch.schedule_h(P, **k)
        self.assertEqual(h(federal_agi="30000", rent="12000")["3"], 1200)          # 2,400 - 1,200
        self.assertEqual(h(federal_agi="60000", property_tax="3500")["7"], 500)    # 3,500 - 3,000
        self.assertEqual(h(federal_agi="60000", property_tax="3500", age_70=True)["7"], 1425)
        for kw in (dict(federal_agi="66001", rent="1"), dict(federal_agi="1", rent="1", property_tax="1")):
            with self.assertRaises(ValueError):
                h(**kw)

    def test_childless_credit(self):
        f = lambda e, g: sch.childless_credit(P, earned_income=e, federal_agi=g)
        self.assertEqual((f("5000", "5000"), f("20000", "20000"), f("25000", "24000")), (383, 649, 504))    # 649 - 1,712 x .0848
        with self.assertRaises(ValueError):
            f("30942", "1")

    def test_schedule_i_limits(self):
        s = sch.schedule_i(P, {"1": "10", "7": "20"}, {"1": "100", "6": "4000", "7a": "9000", "7b": "50000", "15": "5"})
        self.assertEqual((s["a9"], s["b16"]), (30, 13105))
        for down in ({"6": "4001"}, {"7a": "5"}, {"7a": "5", "7b": "100000"}, {"8": "501"}, {"9": "1501"}, {"16": "1"}):
            with self.assertRaises(ValueError):
                sch.schedule_i(P, {}, down)

    def test_return_with_schedules(self):
        r = compute_d40(**R, franchise_tax="500", schedule_i_additions={"3": "1500"}, subtractions={"9": "700", "10": "300"},
                        schedule_i_subtractions={"1": "1000"}, other_states=[dict(state="VA", tax="900", income="11000")],
                        alternative_fuel={"3a": "250"}, contributions={"1": "25"}, noncustodial_eic="100", rent_paid="24000", withholding="3000",
                        apply_to_estimates="50", underpayment_interest="10")
        # 57,000 - 2,000 = 55,000; less 15,000 = 40,000: row midpoint 40,025 -> 2,201.6; 11,000/55,000 = .2 -> 440
        self.assertEqual((r["7"], r["15"], r["16"], r["20"], r["22"], r["24"]), (57000, 2000, 55000, 2202, 690, 1512))
        self.assertEqual((r["28"], r["29"], r["36"], r["38"], r["43"]), (1425, 100, 4525, 3013, 2928))     # 4,800 - 2,750 is over 1,425

    def test_separate_on_the_same_return(self):
        cols = {"a": {"you": "60000", "spouse": "40000"}, "f": {"you": "20000", "spouse": "10000"}}
        r = compute_d40(filing_status="mfs-same", federal_agi="100000", separate_amounts=cols, reviewed=True)
        # 40,025 -> 2,202; 30,025 -> 400 + 1,201.5
        self.assertEqual((r["calculation_j"]["h1"], r["calculation_j"]["h2"], r["20"]), (2202, 1602, 3804))
        with self.assertRaises(ValueError):
            compute_d40(filing_status="mfs-same", federal_agi="90000", separate_amounts=cols, reviewed=True)

    def test_part_year(self):
        r = compute_d40(filing_status="single", federal_agi="20000", residency="part-year", residency_days="71", subtractions={"8": "8000"},
                        childless_eic=True, earned_income="20000", reviewed=True)
        self.assertEqual((r["18"], r["27e"]), (2918, 126))        # 15,000 x .1945 = 2,917.5; booklet example 649 x .1945 = 126

    def test_refusals(self):
        for kw in (dict(subtractions={"8": "1"}), dict(additions="1", schedule_i_additions={"1": "1"}), dict(itemized={"total": "1"}, itemized_deductions="1"),
                   dict(separate_amounts={"a": {"you": "1"}}), dict(other_nonrefundable="1", housing_credit="1"),
                   dict(residency="part-year", rent_paid="1"), dict(residency="part-year", federal_child_care_credit="1"),
                   dict(apply_to_estimates="1"), dict(part_year_child_care="1"), dict(rent_paid="1", property_tax_credit="1"),
                   dict(filing_status="dependent", federal_eic_with_child="1"), dict(childless_eic=True, eic_without_child="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_d40(**{**R, **kw})


if __name__ == "__main__":
    unittest.main()
