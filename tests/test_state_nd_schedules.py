import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora.state_nd_nd1 import compute_nd1
from taxora.state_nd_schedules import nd1cr, nd1nr, nd1sa, nd1tc

A = lambda v: {"amount": v}


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn in (lambda: nd1sa({}), lambda: nd1tc({}), lambda: nd1nr({}, exempt_interest=D(0), taxable_income=D(0), tax=D(0)),
                       lambda: nd1cr({}, federal_agi=D(0), resident_base=D(0), tax=D(0), part_year=False)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_part_year(self):
        r = compute_nd1(filing_status="single", federal_agi="116250", federal_taxable_income="100500", us_interest="500", part_year_or_nonresident=True,
                        schedule_nr={"1": {"a": "115000", "b": "40000"}, "2": {"a": "2250", "b": "300"}, "13": {"a": "1000", "b": "0"}},
                        schedule_cr=[{"other_state_income": "20000", "while_resident": "10000", "tax_paid": "900"}], reviewed=True)
        # line 19 100,000: (100,000 - 48,475) x 1.95% = 1,004.74; ratio 40,300 / 115,750 = .3482; 1,005 x .3482 = 349.94
        nr, cr = r["schedule_nr"], r["schedule_cr_1"]
        self.assertEqual((nr["16"], nr["19"], nr["18"], nr["20"], r["20"]), (D(116250), D(115750), D(40300), D("0.3482"), D(350)))
        # 10,000 / 40,300 = .2481 x 350 = 86.84; 900 x .5 = 450
        self.assertEqual((cr["2"], cr["3"], cr["5"], cr["9"], cr["10"], cr["11"], r["21"], r["25"]),
                         (D(40300), D("0.2481"), D(87), D("0.5"), D(450), D(87), D(87), D(263)))
        self.assertEqual([p["title"] for p in print_states.needed("ND ND-1", r) if p.get("title")], ["Schedule ND-1NR", "Schedule ND-1CR (first state)"])

    def test_resident_schedules(self):
        r = compute_nd1(filing_status="single", federal_agi="116250", federal_taxable_income="100500", schedule_sa={"1": A("500"), "9": A("1000")},
                        schedule_cr=[{"other_state_income": "23250", "while_resident": "23250", "tax_paid": "150"}],
                        schedule_tc={"1": A("40"), "15a": A("60")}, reviewed=True)
        # 100,000 -> 1,005; 23,250 / 116,250 = .2 -> 201, tax paid 150 is smaller
        self.assertEqual([r[k] for k in ("3", "16", "19", "20", "21", "23", "25")], [D(v) for v in (500, 1000, 100000, 1005, 150, 100, 755)])

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="100", federal_taxable_income="0", reviewed=True)
        nr = {"1": {"a": "100", "b": "50"}}
        for bad in (dict(part_year_or_nonresident=True), dict(schedule_nr=nr), dict(part_year_or_nonresident=True, schedule_nr={"1": {"a": "99"}}),
                    dict(schedule_sa={"3": A("1")}), dict(schedule_tc={"26": A("1")}), dict(schedule_sa={"1": A("1")}, other_additions="5"),
                    dict(schedule_cr=[{"other_state_income": "1", "while_resident": "2"}]),
                    dict(full_year_nonresident=True, schedule_nr=nr, schedule_cr=[{"tax_paid": "1"}]), dict(schedule_nr={"9": {"a": "1"}}, part_year_or_nonresident=True)):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_nd1(**{**base, **bad})


if __name__ == "__main__":
    unittest.main()
