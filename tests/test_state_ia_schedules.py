import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_ia_schedules as sch
from taxora.state_ia_1040 import compute_ia1040

P = "Iowa"
BASE = dict(filing_status="single", federal_total_income="25000", federal_agi="25000", federal_taxable_income="9250", deduction_1d="15750", reviewed=True)


def run(**kw):
    return compute_ia1040(**{**BASE, **kw})


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (run, lambda: sch.percent(D(1), D(1)), lambda: sch.surtax_rate(P, "77", "1737"), lambda: sch.schedule_1(P, {}, {}, {}),
                         lambda: sch.ia126(P, iowa_income={}, all_adjustments={}, iowa_adjustments={}, one={}, total_income=D(0), tax=D(0), credits=D(0),
                                           tax_after_credits=D(0), lump_sum=D(0)),
                         lambda: sch.ia130(P, {}, part_year=False, total_income=D(0), balance=D(0))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_surtax_table(self):
        # printed rows: Polk/Des Moines 0%, Buchanan/Wapsie Valley 18%, CAM 10% in Adair and 11% in Cass (EMS)
        self.assertEqual([sch.surtax_rate(P, c, d) for c, d in (("77", "1737"), ("Buchanan", "wapsie valley"), ("1", "914"), ("Cass", "CAM"))],
                         [0, 18, 10, 11])
        self.assertEqual(sum(len(v) for v in sch._table()["rates"].values()), 738)
        for c, d, text in (("Polk", "Sioux City", "Polk County lists"), ("Cook", "1", "not an Iowa county")):
            with self.assertRaisesRegex(ValueError, text):
                sch.surtax_rate(P, c, d)

    def test_schedule_1_and_volunteer(self):
        r = run(additions={"1": "300"}, subtractions={"5": "1000", "4": "200"}, deductions={"14": "500"}, volunteer_months=5, county="Polk", school_district="0720")
        self.assertEqual((r["schedule_1"]["13"], r["schedule_1"]["21"], r["3"], r["4"], r["10"]), (-900, -1400, -1400, 7850, 104))

    def test_out_of_state_example(self):
        # Expanded instructions, IA 130 example 1: 60.0000% and a $187 credit.
        r = run(other_states={"1": {"a": "15000"}, "20": {"a": "250"}})
        self.assertEqual((r["12"], r["ia130"]["17"], r["ia130"]["23"], r["15"], r["16"]), (312, 60, 187, 187, 125))
        r = run(other_states={"1": {"a": "15000", "b": "10000"}, "20": {"a": "250", "b": "300"}})
        self.assertEqual((r["ia130_2"]["19"], r["15"]), (125, 312))

    def test_nonresident(self):
        r = run(federal_total_income="80000", federal_agi="78000", federal_taxable_income="62250", residency="nonresident",
                iowa_income={"1": "30000", "5": "-2000"}, all_adjustments={"18": "2000"}, iowa_adjustments={"18": "500"}, deductions={"14": "1000"})
        s = r["ia126"]
        # tax 3.8% x 61,250 = 2,328 - 40 = 2,288; 28,000 - 1,500 = 26,500; 80,000 - 3,000 = 77,000: 34.4156%; 2,288 x 65.5844% = 1,501
        self.assertEqual((r["12"], s["27"], s["28"], s["29"], s["34"], r["14"]), (2288, 26500, 77000, D("34.4156"), 1501, 787))

    def test_part_year_with_other_state(self):
        r = run(federal_total_income="80000", federal_agi="80000", federal_taxable_income="64250", residency="part-year", iowa_income={"1": "40000"},
                other_states={"8": {"a": "10000"}, "20": {"a": "900"}, "24": {"a": "30000"}}, county="77", school_district="1350")
        # 2,442 - 40 = 2,402 x 50% = 1,201; 10,000/40,000 = 25% = 300; 900 x 33.3333% = 300; 901 x 4% = 36
        self.assertEqual((r["14"], r["ia130"]["19"], r["ia130"]["26"], r["15"], r["19"]), (1201, 300, 300, 300, 36))

    def test_small_iowa_income_is_exempt(self):
        r = run(residency="nonresident", iowa_income={"1": "900"}, withholding="50")
        self.assertEqual((r["ia126"]["30"], r["14"], r["31a"]), (100, 0, 50))

    def test_refusals(self):
        for kw, text in ((dict(residency="x"), "residency"), (dict(federal_total_income="", residency="nonresident"), "line 1a"),
                         (dict(modifications="5", additions={"1": "5"}), "not both"), (dict(iowa_income={"1": "5"}), "nonresidents and part-year"),
                         (dict(residency="nonresident", other_states={"1": {"a": "1"}}), "cannot claim"),
                         (dict(residency="nonresident", surtax_percent="1"), "does not owe"), (dict(additions={"12": "1"}), "no line 12"),
                         (dict(county="77", school_district="1737", surtax_percent="1"), "not both"), (dict(volunteer_months=13), "volunteer")):
            with self.assertRaisesRegex(ValueError, text):
                run(**kw)
