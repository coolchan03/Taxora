import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_ne_schedules as sch
from taxora.state_ne_1040n import compute_1040n

P = "Nebraska"
R = dict(filing_status="single", federal_agi="50000", exemptions=1, federal_tax_before_credits="9000", reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: sch.schedule_1(P, {}, {}), lambda: sch.schedule_2(P, {}, tax=D(0), total_income=D(0)),
                         lambda: sch.schedule_3(P, {}, total_income=D(0), taxable_income=D(0), tax=D(0), exemption_credit=D(0)),
                         lambda: sch.form_2441n(P, {}, federal_agi=D(0), persons=1, joint=False)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_schedule_1(self):
        s = sch.schedule_1(P, {"1": "900", "2": "300", "7": "400"}, {"14": "50", "15": "100", "16": "25", "31": "2000", "20": "10000"})
        self.assertEqual((s["3"], s["13"], s["17"], s["44"]), (600, 1000, 125, 12175))
        for up, down, sep in (({"1": "1", "2": "2"}, {}, False), ({}, {"20": "10001"}, False), ({}, {"22": "5001"}, True), ({"14": "1"}, {}, False),
                              ({"5": "-1"}, {}, False)):
            with self.assertRaises(ValueError):
                sch.schedule_1(P, up, down, separate=sep)

    def test_other_states(self):
        r = compute_1040n(**R, other_states={"2": {"a": "10000", "b": "5000"}, "5": {"a": "300", "b": "400"}})
        # tax 1,675; 10,000 / 50,000 = .2 -> 335, paid 300; 5,000 / 50,000 = .1 -> 168 (167.5), paid 400
        self.assertEqual((r["schedule_2"]["6"], r["schedule_2_2"]["6"], r["19"]), (300, 168, 468))
        self.assertEqual(sch.schedule_2(P, {"2": "123467"}, tax=D(100), total_income=D(1000000))["3"], D("0.12347"))      # booklet example

    def test_nonresident(self):
        r = compute_1040n(**R, residency="nonresident", nebraska_income={"1": "20000", "2": "500"}, lump_sum_tax="1000", decreases={"15": "1000"})
        # taxable 40,400: 1,543.28 + 5.2% x 1,530 = 1,622.84; ratio 19,500 / 49,000 = .39796; (1,623 - 171) x ratio = 577.84; 296 x ratio = 117.8
        s = r["schedule_3"]
        self.assertEqual((s["6a"], s["4"], s["9"], s["10"], r["15"], r["16"], r["17"], r["18"]), (1623, D("0.39796"), 578, 118, 578, 118, 696, 0))

    def test_part_year(self):
        r = compute_1040n(filing_status="hoh", federal_agi="20000", exemptions=3, residency="part-year", nebraska_income={"1": "10000"},
                          federal_eic="2000", eic_children=2, early_distribution_tax="3000", federal_tax_before_credits="3000",
                          child_care={"2": "4000", "4": "20000"}, qualifying_persons=2, reviewed=True)
        s = r["schedule_3"]
        # taxable 7,400 -> 182.04; exemption credit 513 leaves 331 unused; 888 - 331 = 557 x .5 = 278.5; EIC 200 x .5
        self.assertEqual((s["6a"], s["8"], s["10e"], s["10f"], s["10"], s["12"], r["44"]), (182, 0, 331, 557, 279, 100, 100))
        # 4,000 x .32 = 1,280 x 1.00 x .5
        self.assertEqual((r["form_2441n"]["11"], r["42"]), (1280, 640))

    def test_2441n_with_benefits(self):
        s = sch.form_2441n(P, {"2": "2500", "4": "15000", "5": "9000", "14": "3000", "18": "5500"}, federal_agi=D(24000), persons=2, joint=True)
        # benefits 3,000 excluded; 6,000 - 3,000 = 3,000; expenses 2,500 x .30 = 750 x .80 = 600
        self.assertEqual((s["27"], s["28"], s["31"], s["33"], s["10"], s["11"]), (3000, 0, 3000, 2500, 750, 600))
        with self.assertRaises(ValueError):
            sch.form_2441n(P, {}, federal_agi=D(100), persons=0, joint=False)

    def test_credits_and_use_tax(self):
        r = compute_1040n(**R, other_credits={"24": "100", "21": "50"}, increases={"1": "200"}, federal_child_care_credit="600",
                          other_refundable={"45": "80"}, use_tax_purchases="1000", use_tax="15")
        # NFC credit is added back: 41,400 + 300 = 41,700 -> 1,690; less 171 + 150 + 150
        self.assertEqual((r["12"], r["15"], r["23"], r["34"], r["35"], r["53"], r["58"], r["59"]), (300, 1690, 150, 471, 1219, 80, 70, 1209))

    def test_refusals(self):
        for kw in (dict(residency="nonresident"), dict(nebraska_income={"1": "1"}), dict(residency="x"),
                   dict(residency="nonresident", nebraska_income={"1": "1"}, federal_eic="5"),
                   dict(residency="part-year", nebraska_income={"1": "1"}, other_state_credit="5"),
                   dict(increases="5", decreases={"14": "1"}), dict(lump_sum_tax="1", lump_sum_and_early_tax="1"),
                   dict(other_state_credit="5", other_states={"2": {"a": "1"}}), dict(child_care={"2": "1"}, qualifying_persons=1)):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_1040n(**{**R, **kw})


if __name__ == "__main__":
    unittest.main()
