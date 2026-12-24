import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_al_form20c_schedules as s


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((s.schedule_b_nol, dict(losses=[])), (s.schedule_c_nonbusiness, dict(items=[])),
                           (s.schedule_d1_factor, dict(alabama={}, everywhere={})),
                           (s.schedule_e_fit, dict(line7_alabama_income="0", line8a_adjusted_total_income="1"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_nol(self):
        r = s.schedule_b_nol(losses=[{"loss_year": 2022, "loss": "5000", "used_prior": "1000", "used_now": "1500"},
                                     {"loss_year": 2010, "loss": "300", "used_now": "300"}], reviewed=True)
        self.assertEqual(r["line13"], D("1800"))
        self.assertEqual([x["5"] for x in r["rows"]], [D("0"), D("2500")])
        for bad in ({"loss_year": 2009, "loss": "1"}, {"loss_year": 2020, "loss": "10", "used_prior": "6", "used_now": "5"}):
            with self.assertRaises(ValueError):
                s.schedule_b_nol(losses=[bad], reviewed=True)

    def test_nonbusiness_signs(self):
        r = s.schedule_c_nonbusiness(items=[{"a": "10000", "b": "4000", "c": "1000", "d": "500"}], reviewed=True)
        self.assertEqual((r["column_e"], r["line5"], r["line9"]), (D("9000"), D("-9000"), D("3500")))

    def test_factor(self):
        r = s.schedule_d1_factor(alabama={"1": "200", "3": "50"}, everywhere={"1": "1000", "3": "200"}, reviewed=True)
        self.assertEqual((r["8a"], r["8b"], r["9"]), (D("250"), D("1200"), D("20.833333")))
        with self.assertRaises(ValueError):
            s.schedule_d1_factor(alabama={"1": "2"}, everywhere={"1": "1"}, reviewed=True)
        with self.assertRaises(ValueError):
            s.schedule_d1_factor(alabama={}, everywhere={}, reviewed=True)

    def test_fit_consolidated(self):
        r = s.schedule_e_fit(consolidated=True, line1_separate_income="250000", line2_group_positive_income="1000000",
                             line4_consolidated_tax="210000", line7_alabama_income="100000",
                             line8a_adjusted_total_income="300000", line8b_excluded_income="100000",
                             line11_refunds="125", reviewed=True)
        self.assertEqual((r["5"], r["10"], r["12"]), (D("52500"), D("13125"), D("13000")))

    def test_fit_separate_and_refusals(self):
        r = s.schedule_e_fit(line6_federal_tax="21000", line7_alabama_income="50000",
                             line8a_adjusted_total_income="150000", reviewed=True)
        self.assertEqual((r["10"], r["12"]), (D("7000"), D("7000")))
        for kw in (dict(line6_federal_tax=None), dict(line7_alabama_income="-1"), dict(line8a_adjusted_total_income="0")):
            base = dict(line6_federal_tax="1", line7_alabama_income="1", line8a_adjusted_total_income="10", reviewed=True)
            base.update(kw)
            with self.assertRaises(ValueError):
                s.schedule_e_fit(**base)
