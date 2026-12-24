import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora import state_ma_schedules as s
from taxora.state_ma_form1 import compute_ma1, detail_lines
from taxora.state_ma_form1nr import compute_1nrpy


def amounts(**kw):
    return {k.lstrip("_"): {"amount": v} for k, v in kw.items()}


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        calls = (lambda: s.schedules_b_d(), lambda: s.schedule_x(amounts={}), lambda: s.schedule_y(amounts={}),
                 lambda: s.finish_schedule_y({}, D(0)), lambda: s.surtax(D(0), D(0), D(0)), lambda: s.other_state_credit(states=()),
                 lambda: s.schedule_cb(filing_status="single", five_percent_income=D(0), agi_adjustments=D(0), b=None, d=None, line_20=D(0), exemptions=D(0)),
                 lambda: s.health_penalty(), lambda: s.health_lines(), lambda: detail_lines("x", {}, {}),
                 lambda: s.nts_nr(filing_status="single", dependents=0, line_12=D(0), adjustments=D(0), line_5=D(0), line_6=D(0), tax=D(0)),
                 lambda: compute_1nrpy(filing_status="single", residency="nonresident"))
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for n, fn in enumerate(calls):
                with self.assertRaisesRegex(ValueError, "not active", msg=str(n)):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_instruction_example(self):
        # Jack: collectibles 1,000, short-term loss 100, prior loss 200 -> line 27 is 350
        b, _d, i85, i12 = s.schedules_b_d(b=amounts(_16="100", _18="200"), d=amounts(_6="1000", _12="1000"))
        self.assertEqual((b["19c"], b["27"], b["28"], i85, i12), (D(700), D(350), D(350), D(0), D(350)))

    def test_short_term_loss(self):
        b, d, i85, i12 = s.schedules_b_d(b=amounts(_1="3000", _16="9000"), d=amounts(_6="4000"))
        # 2,000 against interest, 4,000 against long-term gain, 3,000 carried over
        self.assertEqual([b[k] for k in ("20", "21", "22", "23", "38", "40")], [D(2000), D(-7000), D(4000), D(-3000), D(1000), D(3000)])
        self.assertEqual((d["15"], d["21"], i85, i12), (D(0), D(0), D(0), D(0)))

    def test_long_term_loss(self):
        b, d, i85, _ = s.schedules_b_d(b=amounts(_2="1500", _10="1000"), d=amounts(_4="-5000", _8="200"))
        # 1,000 against short-term gain, 1,500 against dividends, 2,700 carried over
        self.assertEqual((b["25"], b["32"], b["38"], i85, d["17"], d["23"]), (D(1000), D(1500), D(0), D(0), D(-2700), D(2700)))

    def test_excess_exemptions(self):
        b, d, i85, _ = s.schedules_b_d(b=amounts(_1="500", _10="300"), d=amounts(_6="5000"), excess_exemptions="1000")
        self.assertEqual((b["36"], b["38"], i85, d["20"], d["21"], d["22"]), (D(800), D(0), D(0), D(200), D(4800), D(240)))
        for bad in (dict(b=amounts(_99="1")), dict(b=amounts(_1="-1")), dict(b=amounts(_6b="1")), dict(d=amounts(_10b="1"))):
            with self.assertRaises(ValueError, msg=str(bad)):
                s.schedules_b_d(**bad)

    def test_health_penalty(self):
        person = [dict(gaps=0, months=12), dict(gaps=1, months=7)]
        self.assertEqual(s.health_penalty(federal_agi="60000", family_size=2, people=person), (D(876), D(292)))     # column C, $73
        self.assertEqual(s.health_penalty(federal_agi="30660", family_size=2, people=person), (D(0), D(0)))
        self.assertEqual(s.health_penalty(federal_agi="75301", people=person[:1]), (D(2244), D(0)))
        for bad in (dict(people=[dict(gaps=2, months=7)]), dict(family_size=0)):
            with self.assertRaises(ValueError, msg=str(bad)):
                s.health_penalty(**bad)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form1Tests(unittest.TestCase):
    def run_(self, **kw):
        return compute_ma1(**{**dict(filing_status="single", wages="50000", reviewed=True), **kw})

    def test_schedules(self):
        r = self.run_(schedule_b=amounts(_1="2000", _5="0", _10="1000"), schedule_d=amounts(_6="3000"), schedule_x=amounts(_3="400"),
                      schedule_y=amounts(_10="1400", _11="20000", _15="100"), details=amounts(_38a="2000", _38b="50", _33a="10"),
                      health=dict(federal_agi="60000", people=[dict(gaps=0, months=12)]))
        # AGI 50,400 - 1,400 + 3,000 + 3,000 = 55,000; tuition 20,000 - 13,750 = 6,250; 15 = 7,750
        self.assertEqual((r["ma_agi"], r["schedule_y"]["11"], r["15"], r["19"], r["20"]), (D(55000), D(6250), D(7750), D(38250), D(2000)))
        # 40,250 x .05 = 2,012.50; 8.5% of 1,000; 3,000 x .05; column D $113 x 12
        self.assertEqual([r[k] for k in ("22", "23", "24", "28", "35", "33", "38")], [D(2013), D(85), D(150), D(2248), D(1356), D(10), D(2050)])
        for bad in (dict(other_income="5", schedule_x=amounts(_3="400")), dict(interest_dividends="1", schedule_b=amounts(_1="2")),
                    dict(details=amounts(_33z="1")), dict(withholding="1", details=amounts(_38a="1")), dict(schedule_y=amounts(_1="1")),
                    dict(schedule_d=amounts(_6="3"), long_term_gain_tax="1")):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**bad)

    def test_optional_rate_and_other_state(self):
        r = self.run_(optional_rate=True, other_states=[dict(state="NH", income_5="10000", tax_5="900")])
        # 45,600 x .0585 = 2,667.60; one fifth
        self.assertEqual((r["22"], r["30"], r["32"]), (D(2668), D(534), D(2134)))
        for bad in (dict(other_states=[dict(tax_5="1")]), dict(wages="2000000", other_states=[dict(income_5="1", tax_5="1")]),
                    dict(other_state_credit="1", other_states=[dict(income_5="1000", tax_5="10")])):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**bad)

    def test_circuit_breaker(self):
        home = dict(home_value="500000", social_security="20000", real_estate_tax="6000", tax_adjustments="500", water_sewer="1000")
        r = self.run_(wages="10000", age_65_boxes=1, schedule_cb=home)
        # 30,000 - 1,700 = 28,300; 5,500 + 500 - 2,830 = 3,170, limited to 2,820
        self.assertEqual((r["schedule_cb"]["9"], r["schedule_cb"]["16"], r["44"]), (D(28300), D(3170), D(2820)))
        r = self.run_(wages="10000", schedule_cb=dict(renter=True, rent="12000"))
        self.assertEqual(r["44"], D(2000))
        self.assertEqual([p.get("title") for p in print_states.needed("MA Form 1", r)], [None, "Schedule CB"])
        for bad in (dict(schedule_cb=dict(home, home_value="1298001")), dict(schedule_cb=dict(home, social_security="99999")),
                    dict(filing_status="mfs", schedule_cb=home), dict(circuit_breaker="5", schedule_cb=home)):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**{**dict(wages="10000"), **bad})

    def test_surtax_schedule(self):
        r = self.run_(wages="1000000", schedule_d=amounts(_6="200000"))
        # 995,600 + 200,000 - 1,083,150 = 112,450
        self.assertEqual((r["schedule_4"]["6"], r["28b"]), (D(112450), D(4498)))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NonresidentTests(unittest.TestCase):
    def test_nonresident(self):
        r = compute_1nrpy(
            filing_status="single", residency="nonresident", apportioned_wages="80000", days_inside=120, days_outside=120,
            other_state_income="40000", schedule_y=amounts(_10="1000"), retirement_paid="6120", details=amounts(_42a="2000"), reviewed=True)
        # 13g 40,000; 14g .5; 40,000 - 2,000 - 500 = 37,500; less 2,200 = 35,300 x .05
        self.assertEqual([r[k] for k in ("13e", "5", "14g", "19", "22", "23", "32", "56")],
                         [D("0.5000"), D(40000), D("0.5000"), D(500), D(2200), D(35300), D(1765), D(235)])
        for bad in (dict(residency="both"), dict(resident_days=5), dict(federal_eic="1"), dict(rent_paid="5"), dict(composite_tax="1"),
                    dict(schedule_y=amounts(_16="1")), dict(reviewed=False), dict(apply_to_estimates="1"), dict(apportioned_wages="5"),
                    dict(spouse_retirement_paid="1")):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_1nrpy(**{**dict(filing_status="single", residency="nonresident", wages="1000", reviewed=True), **bad})

    def test_part_year(self):
        r = compute_1nrpy(filing_status="single", residency="part-year", resident_days=146, wages="20000", dependents=1, federal_eic="500",
                          child_family_persons=1, schedule_b=amounts(_1="700", _6b="200"), unreported_income="30000",
                          other_states=[dict(income_5="5000", tax_5="100")], reviewed=True)
        # line 3 .4; exemptions 5,400 x .4 = 2,160; 17,840 + 500 = 18,340 (row middle 18,325) -> 916; EIC 200 x .4; 440 x .4
        self.assertEqual([r[k] for k in ("3", "22", "23", "24", "26", "34", "47", "50")],
                         [D("0.4000"), D(2160), D(17840), D(500), D(916), D(100), D(80), D(176)])
        self.assertEqual([p.get("title") for p in print_states.needed("MA Form 1-NR/PY", r)], [None, "Schedule B", "Schedule OJC"])

    def test_no_tax_and_limited_income(self):
        base = dict(filing_status="single", residency="part-year", resident_days=365, reviewed=True)
        self.assertEqual(compute_1nrpy(**base, wages="7900")["32"], D(0))
        r = compute_1nrpy(**base, wages="10000")
        self.assertEqual((r["26"], r["33"], r["36"]), (D(279), D(79), D(200)))
        r = compute_1nrpy(**base, wages="7900", unreported_income="500", unreported_adjustments="100")
        self.assertEqual((r["26"], r["33"]), (D(174), D(144)))                     # 3,500: row middle 3,475; 8,300 - 8,000


if __name__ == "__main__":
    unittest.main()
