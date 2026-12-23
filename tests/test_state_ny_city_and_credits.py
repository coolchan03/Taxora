"""New York 2025 forms IT-196, IT-203 columns, IT-203-B, IT-203-ATT, IT-215 City, IT-216, IT-360.1 and Y-203. Synthetic."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ny_city_taxes import compute_it3601, compute_y203, mctmt, yonkers_resident_surcharge
from taxora.state_ny_credits import nyc_earned_income_credit, nyc_eic_rate
from taxora.state_ny_it196 import compute_it196
from taxora.state_ny_it201 import compute_it201
from taxora.state_ny_it203 import allocate_wages, compute_it203, compute_it203_att
from taxora.state_ny_it216 import city_decimal, compute_it216, state_decimal


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        calls = ((compute_it196, dict(filing_status="single", federal_agi="1", ny_agi="1")),
                 (compute_it216, dict(filing_status="single", qualifying_persons=1, expenses="1", earned_income="1",
                                      federal_agi="1", ny_agi="1")),
                 (compute_it3601, dict(filing_status="single", all_sources={})), (compute_y203, {}), (mctmt, {}),
                 (yonkers_resident_surcharge, dict(line_46="1")), (allocate_wages, dict(total_days=1, wages="1")),
                 (compute_it203_att, dict(it203_line_46="1")), (nyc_eic_rate, dict(ny_agi="1")),
                 (nyc_earned_income_credit, dict(federal_eic="1", ny_agi="1")), (state_decimal, dict(ny_agi="1")),
                 (city_decimal, dict(federal_agi="1")))
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in calls:
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NyCityAndCreditTests(unittest.TestCase):
    def refused(self, fn, base, cases):
        for kw in cases:
            with self.assertRaises(ValueError, msg=str(kw)):
                fn(**{**base, **kw})

    def test_it203_columns(self):
        r = compute_it203(filing_status="single", reviewed=True,
                          federal={"1": "35000", "2": "500", "4": "300", "18": "1000", "20": "50"},
                          new_york={"1": "12000", "4": "300"})
        # 35,800 - 1,000 = 34,800; + 50 - 300 (line 24) = 34,550. New York 12,300 - 300 = 12,000.
        self.assertEqual((r["17"], r["19"], r["23"], r["24"], r["31"]), (D(35800), D(34800), D(34850), D(300), D(34550)))
        self.assertEqual((r["19-ny"], r["31-ny"], r["45"]), (D(12300), D(12000), D("0.3473")))
        base = dict(filing_status="single", reviewed=True, federal={"4": "300"}, new_york={"1": "1"})
        self.refused(compute_it203, base, (dict(federal={"24": "5"}), dict(federal={"99": "5"}), dict(federal_agi="1"),
                                           dict(new_york=None), dict(federal={"20": "-1"}), dict(additions="4")))
        self.refused(compute_it203, dict(filing_status="single", reviewed=True), ({},))

    def test_wage_days_and_att(self):
        r = allocate_wages(total_days="365", nonworking_days="125", days_worked_outside="100", days_at_home="20", wages="60000")
        self.assertEqual((r["1h"], r["1k"], r["1l"], r["1n"], r["1p"]), (240, 80, 160, D("0.6667"), D(40002)))
        self.refused(allocate_wages, dict(total_days=100, wages="1"), (dict(nonworking_days=100), dict(days_at_home=1)))
        r = compute_it203_att(it203_line_46="100", resident_credit="150", other_taxes="80", excess_care_credit="10",
                              refundable={"9": "40", "10": "5"}, reviewed=True)
        # 150 - 100 = 50 used against the 80 of other taxes; 30 - 10 = 20
        self.assertEqual((r["8"], r["23"], r["24"], r["33"], r["17"]), (150, 50, 30, 20, 45))
        self.refused(compute_it203_att, dict(it203_line_46="1", reviewed=True), (
            dict(reviewed=False), dict(lump_sum_resident_credit="1"), dict(refundable={"8": "1"})))

    def test_it201_line_detail(self):
        r = compute_it201(filing_status="single", federal_income={"1": "50000", "7": "-3000", "12": "9", "18": "1000"},
                          additions={"20": "100", "22": "50"}, refundable_credits={"63": "330", "65": "20"}, reviewed=True)
        self.assertEqual((r["17"], r["19"], r["24"], r["33"], r["63"], r["76"]),
                         (D(47000), D(46000), D(46150), D(46150), D(330), D(350)))
        self.refused(compute_it201, dict(filing_status="single", federal_income={"1": "5"}, reviewed=True),
                     (dict(federal_agi="4"), dict(federal_income=None), dict(subtractions={"20": "1"}), dict(gifts_trust="1")))
        r = compute_it201(filing_status="single", federal_agi="100000", itemized="20000", gifts_trust="5000",
                          nyc_resident=True, reviewed=True)
        self.assertEqual((r["38"], r["47"]), (D(80000), D(85000)))

    def test_it216(self):
        base = dict(filing_status="mfj", qualifying_persons=2, expenses="7000", earned_income="30000",
                    spouse_earned_income="5000", federal_agi="28000", ny_agi="28000", reviewed=True)
        r = compute_it216(**base)
        # smallest of 7,000, 6,000, 30,000, 5,000 = 5,000 x .28 = 1,400 x 1.081 (27,800-28,000) = 1,513.4
        self.assertEqual((r["5"], r["8"], r["10"], r["11"], r["13"], r["14"]),
                         (6000, 5000, D("0.28"), 1400, D("1.081"), 1513))
        r = compute_it216(**base, nyc_resident="full", expenses_under_4="3500")
        # 1,513 x .5 = 757 (756.5) x .315 (27,800-28,000) = 238.455
        self.assertEqual((r["24"], r["25"]), (238, 1751))
        r = compute_it216(**base, nyc_resident="part", expenses_under_4="3500", nyc_part_year_tax="100",
                          nyc_resident_period_agi="14000", nyc_whole_year_agi="28000")
        self.assertEqual((r["26"], r["24"]), (100, 69))
        r = compute_it216(**base, state_part_year=True, it203_line_40="1000", it203_att_line_29="13",
                          resident_period_agi="7000")
        self.assertEqual((r["16"], r["18"], r["21"], r["22"]), (513, 500, D("0.2500"), 125))
        for agi, value in (("25000", "1.100"), ("25001", "1.099"), ("40000", "1.001"), ("45000", "1.000"),
                           ("50001", "1.162"), ("56100", "0.859"), ("60001", "1.070"), ("65000", "0.476"),
                           ("65001", "0.600"), ("150001", "0.200")):
            self.assertEqual(state_decimal(agi), D(value), agi)
        for agi, value in (("25000", "0.750"), ("25200", "0.735"), ("26300", "0.555"), ("30000", "0.015"), ("30001", "0")):
            self.assertEqual(city_decimal(agi), D(value), agi)
        self.refused(compute_it216, base, (
            dict(reviewed=False), dict(filing_status="x"), dict(qualifying_persons=0), dict(expenses="-1"),
            dict(spouse_earned_income=None), dict(employer_benefits=True), dict(nyc_resident="maybe"),
            dict(nyc_resident="full", expenses_under_4="7001"), dict(nyc_resident="part"), dict(state_part_year=True)))

    def test_city_eic(self):
        for agi, rate in (("0", "0.30"), ("5000", "0.30"), ("6000", "0.2800"), ("7500", "0.25"), ("16000", "0.2300"),
                          ("21000", "0.1800"), ("41000", "0.1300"), ("42500", "0.10")):
            self.assertEqual(nyc_eic_rate(agi), D(rate), agi)
        self.assertEqual(nyc_earned_income_credit(federal_eic="1000", ny_agi="30000", reviewed=True)["27"], 150)
        self.assertEqual(nyc_earned_income_credit(federal_eic="1000", ny_agi="30000", resident_period_ny_agi="10000",
                                                  reviewed=True)["27"], 50)

    def test_it3601_city(self):
        r = compute_it3601(filing_status="mfj", all_sources={"1": "100000", "19": "1000"},
                           nyc_resident_period={"1": "70000"}, nyc_months=9, dependents=2, reviewed=True)
        # printed chart: joint 9 months 12,038; exemption 750 each. 70,000 - 12,038 - 1,500 = 56,462
        self.assertEqual((r["20"], r["44"], r["40"], r["47"]), (101000, 12038, 750, 56462))
        self.assertEqual(r["55"], 1983)                 # 1,545 + 3.819% of 11,462 = 1,982.73
        r = compute_it3601(filing_status="single", all_sources={"1": "11000"}, nyc_resident_period={"1": "6000"},
                           nyc_months=6, reviewed=True)
        self.assertEqual((r["49"], r["47"], r["50"]), (5, 2000, 57))         # instruction example: $10 x 6/12
        base = dict(filing_status="single", all_sources={"1": "5"}, nyc_resident_period={"1": "5"}, nyc_months=6, reviewed=True)
        self.refused(compute_it3601, base, (
            dict(reviewed=False), dict(nyc_months=0), dict(nyc_months=13), dict(nyc_resident_period=None),
            dict(all_sources={"16": "4"}), dict(filing_status="mfj", claimed_dependent=True), dict(filing_status="z")))

    def test_it3601_yonkers(self):
        kw = dict(filing_status="single", all_sources={"1": "60000"}, yonkers_resident_period={"1": "20000"}, reviewed=True)
        r = compute_it3601(**kw, state_taxes="3000", state_credits="300")
        self.assertEqual((r["65"], r["73"], r["74"], r["77"]), (2700, D("0.3333"), 900, 151))     # 899.91; 150.75
        r = compute_it3601(**kw, state_full_year=False, state_base_tax="2000", state_other_taxes="100", state_refundable_credits="50",
                           nyc_school_credit="50")
        self.assertEqual((r["72"], r["75"], r["77"]), (2000, 667, 112))

    def test_y203(self):
        r = compute_y203(wages="18000", nonresident_months=6, reviewed=True)
        self.assertEqual((r["4"], r["5"], r["6"]), (1000, 17000, 85))
        r = compute_y203(total_days=260, nonworking_days=20, days_worked_outside=60, wages_to_allocate="80000",
                         net_earnings_to_allocate="10000", property_total="15000", property_yonkers="10000",
                         payroll_total="100", payroll_yonkers="50", reviewed=True)
        # 180/240 = .75 -> 60,000; (66.67 + 50) / 2 = 58.335 -> 58.34% -> 5,834; no exclusion over 30,000
        self.assertEqual((r["22"], r["30"], r["32"], r["4"], r["6"]), (60000, D("58.34"), 5834, 0, 329))
        self.assertEqual(compute_y203(wages="10000", nonresident_months=11, reviewed=True)["4"], 2750)
        self.refused(compute_y203, dict(wages="5", reviewed=True), (
            dict(reviewed=False), dict(nonresident_months=0), dict(start_up_ny_wages="6"),
            dict(net_earnings_to_allocate="5"), dict(net_earnings_to_allocate="5", payroll_total="1", payroll_yonkers="2")))

    def test_resident_surcharge_and_mctmt(self):
        self.assertEqual(yonkers_resident_surcharge(line_46="4000", child_credit="330", nyc_school_credits="70"), 603)
        self.assertEqual(yonkers_resident_surcharge(line_46="100", eitc="200"), 0)
        # both printed examples
        self.assertEqual(mctmt(zone_1_net_earnings="40000", zone_2_net_earnings="70000")["54e"], 238)
        self.assertEqual(mctmt(zone_1_net_earnings="53000", zone_2_net_earnings="57000")["54e"], 512)

    def test_it196(self):
        base = dict(filing_status="single", federal_agi="90000", ny_agi="90000", medical="10000", income_or_sales_tax="6000",
                    other_taxes_paid={"6": "7000"}, interest={"10": "8000"}, gifts={"16": "2000"}, reviewed=True)
        r = compute_it196(**base)
        # 1,000 + 13,000 + 8,000 + 2,000 = 24,000 less the 6,000 income tax
        self.assertEqual((r["4"], r["9"], r["40"], r["41"], r["49"]), (1000, 13000, 24000, 6000, 18000))
        r = compute_it196(**{**base, "federal_agi": "125000", "ny_agi": "125000", "medical": "0"})
        self.assertEqual((r["45"], r["46"], r["49"]), (17000, 2125, 14875))         # 25% x 25,000/50,000
        r = compute_it196(**{**base, "federal_agi": "440700", "ny_agi": "440700", "medical": "0"})
        # limit: smaller of 80% x 23,000 and 3% x 100,000 = 3,000; line 41 = 6,000 less 6,000 x .1304 = 5,218
        self.assertEqual((r["40"], r["41"], r["45"], r["46"]), (20000, 5218, 14782, 3696))
        r = compute_it196(**{**base, "federal_agi": "300000", "ny_agi": "500000", "medical": "0"})
        self.assertEqual(r["46"], 6375)                                             # 4,250 + 4,250 x .5
        r = compute_it196(**{**base, "federal_agi": "300000", "ny_agi": "1000001", "medical": "0", "tuition_deduction": "100"})
        self.assertEqual((r["47"], r["49"]), (1000, 1100))
        self.assertEqual(compute_it196(**{**base, "ny_agi": "10000001"})["47"], 500)
        r = compute_it196(**{**base, "federal_agi": "0", "long_term_care": "2500", "nonresident_form": True,
                             "tuition_deduction": "100"})
        self.assertEqual((r["41"], r["43"], r["48"]), (8500, 100, 0))
        self.refused(compute_it196, base, (
            dict(reviewed=False), dict(filing_status="q"), dict(medical="-1"), dict(qualified_gifts="2001"),
            dict(foreign_income_tax="7001"), dict(long_term_care="10001"), dict(subtractions_d_e="90000")))


if __name__ == "__main__":
    unittest.main()
