import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora.state_mt_form2 import compute_mt2
from taxora.state_mt_schedules import other_state, schedule_2ec, schedule_i, schedule_ii, schedule_iii, schedule_iv

A = lambda v: {"amount": str(v)}
SHEET = {"2": D(10000), "11": D(300), "12": D(2000)}


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn in (lambda: schedule_i({}), lambda: schedule_ii({}, worksheet=SHEET), lambda: schedule_iii({}, [], worksheet=SHEET),
                       lambda: other_state({}, worksheet=SHEET), lambda: schedule_iv({}), lambda: schedule_2ec({})):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MontanaScheduleTests(unittest.TestCase):
    def test_nonresident(self):
        r = compute_mt2(filing_status="single", federal_agi="70000", deductions_12e_13b="15000", net_long_term_gain="10000", part_year_or_nonresident=True,
                        nonresident=True, sch_ii={"1": A(20000), "16a": A(70000), "21": A(2500)}, sch_iv={"1a": A(20), "3": A(50)}, reviewed=True)
        # ordinary 45,000 x .059 - 253 = 2,402; gain 10,000 x .041 = 410; 20,000/60,000 and 2,500/10,000
        two = r["schedule_ii"]
        self.assertEqual([two[k] for k in ("15", "16", "17", "18", "19", "22", "23", "24")],
                         [D(20000), D(60000), D("0.333333"), D(2402), D(801), D("0.25"), D(410), D(103)])
        self.assertEqual((r["8"], r["19"], r["22"]), (D(904), D(70), D(974)))
        self.assertEqual([p["title"] for p in print_states.needed("MT Form 2", r) if p.get("title")], ["Form 2 page 2 tax worksheet", "Schedule II", "Schedule IV"])

    def test_resident_with_schedules(self):
        r = compute_mt2(filing_status="mfj", federal_agi="100000", deductions_12e_13b="31500", sch_i={"4": A(3000), "9": A(500), "msa2": A(6000), "msa3": A(100), "msa6": A(400), "msa7": A(150)},
                        other_states=[{"state": "ID", "income": "20000", "state_income": "20000", "montana_income": "100000", "tax": "900"}],
                        sch_iii={"4": A(750), "15": A(1000)}, sch_2ec=None, reviewed=True)
        self.assertEqual((r["4"], r["5"], r["7"]), (D(3250), D(6600), D(65150)))
        # 65,150 x .059 - 506 = 3,337.85 -> 3,338; x .2 = 667.6 -> 668
        self.assertEqual((r["8"], r["other_state_1"]["9"], r["other_state_1"]["10"], r["9"], r["10"], r["17"]), (D(3338), D(668), D(668), D(1418), D(1920), D(1000)))

    def test_other_state_gains(self):
        c = other_state({"state": "ID", "gain": "5000", "state_gain_income": "20000", "gain_tax": "800"}, worksheet=SHEET)
        self.assertEqual([c[k] for k in ("16", "17", "18", "19", "20", "21")], [D("0.25"), D(200), D("0.5"), D(150), D(150), D(150)])

    def test_2ec(self):
        e = schedule_2ec({"6": A(20000), "5": A(16000), "23": A(1000), "24": A(4000)})
        # 36,000 - 12,600 = 23,400 x .05 = 1,170; 1,600 - 1,170 = 430 x .40 = 172
        self.assertEqual([e[k] for k in ("20", "22", "26", "27", "29", "30")], [D(23400), D(1170), D(1600), D(430), D("0.4"), D(172)])
        self.assertEqual([schedule_2ec({"6": A(v)})["21"] for v in (14599, 14600, 24599, 24600)], [D(v) for v in ("0", "0.006", "0.048", "0.05")])
        self.assertEqual(schedule_2ec({"6": A(13000), "23": A(3000)})["30"], D(1150))

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="50000", deductions_12e_13b="15000", reviewed=True)
        for bad in (dict(part_year_or_nonresident=True), dict(sch_ii={"1": A(5)}), dict(additions="5", sch_i={"1": A(5)}), dict(nonrefundable_credits="5", sch_iii={"2": A(5)}),
                    dict(sch_i={"msa2": A(4601)}), dict(sch_i={"msa7": A(1)}), dict(sch_i={"99": A(1)}), dict(sch_2ec={"1": A(45000)}), dict(other_states=[{"tax": "5"}]),
                    dict(part_year_or_nonresident=True, sch_ii={"21": A(5)}), dict(other_states=[{"state": "ID"}] * 4),
                    dict(part_year_or_nonresident=True, nonresident=True, sch_ii={"1": A(5)}, other_states=[{"state": "ID"}])):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_mt2(**{**base, **bad})


if __name__ == "__main__":
    unittest.main()
