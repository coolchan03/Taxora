import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_fl_f1120_schedules as s


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            calls = [(s.schedules_i_ii, {}),
                     (s.property_factor_amounts, dict(florida_beginning={}, florida_end={}, everywhere_beginning={}, everywhere_end={})),
                     (s.apportionment_fraction, dict(property_florida=0, property_everywhere=1, payroll_florida=0,
                                                     payroll_everywhere=1, sales_florida=0, sales_everywhere=1)),
                     (s.schedule_iv, dict(adjusted_federal_income=1, apportionment="1"))]
            for fn, kw in calls:
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def frac(self, pf=100, pe=400, rf=300, re_=1000, sf=200, se=2000):
        return s.apportionment_fraction(property_florida=pf, property_everywhere=pe, payroll_florida=rf,
                                        payroll_everywhere=re_, sales_florida=sf, sales_everywhere=se, reviewed=True)

    def test_sums(self):
        r = s.schedules_i_ii(schedule_i={"1": "100", "25": "50"}, schedule_ii={"7": "30"}, reviewed=True)
        self.assertEqual((r["schedule_i"]["26"], r["schedule_ii"]["13"]), (D(150), D(30)))
        with self.assertRaises(ValueError):
            s.schedules_i_ii(schedule_ii={"13": "1"}, reviewed=True)

    def test_property_average_and_rent(self):
        r = s.property_factor_amounts(florida_beginning={"2": "1000"}, florida_end={"2": "2001"},
                                      everywhere_beginning={"2": "5000"}, everywhere_end={"3": "5000"},
                                      florida_annual_rent="100", everywhere_annual_rent="200", reviewed=True)
        self.assertEqual((r["6a"], r["8a"], r["8b"]), (D(1501), D(2301), D(6600)))

    def test_weights(self):
        self.assertEqual(self.frac()["line4"], D("0.1875"))  # .0625 + .075 + .05
        r = self.frac(pf=0, pe=0)  # payroll 1/3 of .3, sales 2/3 of .1
        self.assertEqual(r["line4"], D("0.166667"))
        self.assertEqual(self.frac(sf=0, se=0)["line4"], D("0.275"))
        self.assertEqual(self.frac(pf=0, pe=0, rf=0, re_=0)["line4"], D("0.1"))
        with self.assertRaises(ValueError):
            self.frac(pf=0, pe=0, rf=0, re_=0, sf=0, se=0)

    def test_schedule_iv_nol_order(self):
        r = s.schedule_iv(adjusted_federal_income="1000000", apportionment="0.5", capital_loss="100000",
                          nol_pre_2018="100000", nol_post_2017="500000", reviewed=True)
        self.assertEqual((r["line3"], r["line4_pre_2018"], r["line4_post_2017"], r["line9"]),
                         (D(500000), D(100000), D(240000), D(60000)))
        loss = s.schedule_iv(adjusted_federal_income="-1000", apportionment="0.5", nol_post_2017="1", reviewed=True)
        self.assertEqual((loss["line4"], loss["line9"]), (D(0), D(-500)))
        with self.assertRaises(ValueError):
            s.schedule_iv(adjusted_federal_income="10", apportionment="1", charitable="11", reviewed=True)
