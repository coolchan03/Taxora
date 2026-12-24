import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_va_760py import compute_760py, resident_ratio
from taxora.state_va_form760 import compute_760
from taxora.state_va_form763 import compute_763
from taxora.state_va_schedules import other_state_credit


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: compute_760py(filing_status_code=1), lambda: resident_ratio(1),
                         lambda: other_state_credit("x", "760", [], D(0), D(0))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class PartYearTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status_code="1", income_as_resident={"1": "30000"}, income_not_resident={"1": "30000"}, days=184,
                    reviewed=True)
        return compute_760py(**{**base, **kw})

    def test_booklet_ratio(self):
        self.assertEqual([resident_ratio(d) for d in (184, 364, 337, 365)], [D("0.504"), D("0.997"), D("0.923"), D("1.000")])

    def test_single(self):
        r = self.run_(withholding="1500")
        # 60,000 - 30,000 = 30,000; half of 8,750 = 4,375; 930 x .504 = 468.72; 25,156 -> 720 + 5.75% of 8,156
        self.assertEqual((r["1a"], r["7a"], r["10a"], r["12a"], r["13a"], r["16a"], r["18"], r["36"]),
                         (60000, 30000, 30000, 4375, 469, 25156, 1189, 311))

    def test_combined_return_two_columns(self):
        r = self.run_(filing_status_code="4", dependents=1, spouse_days=184, spouse_income_as_resident={"1": "20000"},
                      spouse_income_not_resident={"1": "20000"})
        # standard deduction 17,500 x 50% = 8,750; you 30,000 - 937 = 29,063; spouse 20,000 - 469 = 19,531: all to column A
        self.assertEqual((r["13a"], r["13b"], r["12a"], r["12b"], r["16a"], r["16b"]), (937, 469, 8750, 0, 20313, 19531))
        # 720 + 5.75% x 3,313 = 910.50 (190.4975, so 910); 720 + 145.53
        self.assertEqual((r["17a"], r["17b"], r["18"]), (910, 866, 1776))
        r = self.run_(filing_status_code="4", spouse_days=365, spouse_income_as_resident={"1": "30000"}, standard_deduction_to_spouse="5000")
        self.assertEqual((r["13b"], r["12b"], r["12a"]), (930, 5000, 6672))        # 66.7% of 17,500 = 11,672.50

    def test_age_deduction_and_credits(self):
        r = self.run_(birth_date="01/01/1939", income_as_resident={"1": "10000", "3": "10000"})
        self.assertEqual(r["4aa"], 6048)                                            # 12,000 x .504
        r = self.run_(income_as_resident={"1": "15000"}, income_not_resident={"1": "5000"}, days=365, family_income="20000",
                      family_size=2, dependents=1, federal_eic="1000",
                      other_states=[dict(state="MD", income="5000", tax="100")])
        # 15,000 - 6,562 (6,562.50 rounds down) - 1,860 = 6,578: 120 + 78.85 = 199; 76.0% of 199 = 151, tax paid 100; credit 600 limited to 99
        self.assertEqual((r["16a"], r["18"], r["24"], r["schedule_adj"]["13"], r["23"], r["35"]), (6578, 199, 100, 600, 99, 0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(filing_status_code="5"), dict(days=0), dict(spouse_deductions="1"),
                   dict(dependent_filer=True), dict(birth_date="1950"), dict(spouse_withholding="1"), dict(credit_next_year="1"),
                   dict(age_blind_boxes=1, federal_eic="1"), dict(income_as_resident={"4": "1"}),
                   dict(filing_status_code="4", spouse_days=10, standard_deduction_to_spouse="99999"),
                   dict(filing_status_code="3", birth_date="01/01/1950")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_form760_schedules(self):
        r = compute_760(filing_status=1, federal_agi="60000", additions={"1": "500", "2b": "100"}, reviewed=True,
                        schedule_adj_subtractions={"4": "600"}, schedule_adj_deductions={"8a": "320"},
                        other_states=[dict(state="nc", income="25000", tax="900")], line32_penalty_interest="40")
        # 50,320 - 320 = 50,000: 720 + 1,897.50 = 2,618; 50.0% = 1,309, limited to the 900 paid
        self.assertEqual((r["line15"], r["line16"], r["schedule_osc"]["8"], r["line24"]), (50000, 2618, D("50.0"), 900))
        self.assertEqual((r["schedule_adj"]["3"], r["schedule_adj"]["7"], r["schedule_adj"]["9"], r["schedule_adj"]["21"]),
                         (600, 600, 320, 40))

    def test_form760_low_income_and_eic(self):
        kw = dict(filing_status=2, federal_agi="26000", personal_exemptions=4, family_vagi="26000", family_size=4, reviewed=True)
        r = compute_760(**kw, federal_eic="5000")
        # 26,000 - 17,500 - 3,720 = 4,780: 60 + 53.40 = 113; refundable 1,000 beats the 113 limit
        self.assertEqual((r["line16"], r["schedule_adj"]["13"], r["line23"], r["line36"]), (113, 1200, 1000, 887))
        self.assertEqual(compute_760(**kw)["line23"], 113)
        self.assertNotIn("12", compute_760(**{**kw, "family_vagi": "32151"})["schedule_adj"])
        for bad in (dict(age_blind_boxes=1), dict(line23_low_income_or_eic_credit="1"), dict(family_size=0),
                    dict(age_deduction="1")):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_760(**{**kw, **bad})

    def test_form760_threshold_age_and_spouse_adjustment(self):
        self.assertEqual(compute_760(filing_status=1, federal_agi="11949", reviewed=True)["line16"], 0)
        r = compute_760(filing_status=2, federal_agi="80000", personal_exemptions=2, birth_date="03/01/1955",
                        spouse_birth_date="1956-01-01", spouse_vagi="30000", reviewed=True)
        self.assertEqual((r["line4"], r["line4-you"], r["line17"], r["line17-vagi"]), (19000, 9500, 259, 30000))
        self.assertEqual(compute_760(filing_status=1, federal_agi="20000", dependent_filer=True, earned_income="1200",
                                     reviewed=True)["line11"], 1200)

    def test_form763_schedules(self):
        r = compute_763(filing_status_code=1, federal_agi="60000", all_source_income={"1": "55000", "8": "5000"},
                        virginia_source_income={"1": "30000"}, other_states=[dict(state="CA", income="50320", tax="1500")],
                        reviewed=True)
        # 50.0% of 50,320 = 25,160: 720 + 469.20 = 1,189; 25,160 / 50,320 = 50.0% of 1,500 = 750
        self.assertEqual((r["16"], r["18"], r["24"], r["alloc-14b"]), (D("50.0"), 1189, 750, 30000))
        base = dict(filing_status_code=1, federal_agi="60000", all_source_income="60000", virginia_source_income="1", reviewed=True)
        for bad in (dict(other_states=[dict(state="MD", income="1", tax="1")]), dict(virginia_source_income={"8": "1"}),
                    dict(other_states=[dict(state="CA", income="0", tax="1")]), dict(birth_date="01/01/1950", age_deduction="1")):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_763(**{**base, **bad})


if __name__ == "__main__":
    unittest.main()
