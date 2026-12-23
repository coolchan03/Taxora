import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora import state_il_schedules as s
from taxora.state_il_il1040 import compute_il1040


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((s.schedule_m, dict(filing_status="single", amounts={})),
                           (s.schedule_cr, dict(columns={}, tax_paid="0", il_tax_line_12="0")),
                           (s.schedule_nr_lines, dict(columns={}, federal_agi="0", base_income_line_9="0", exemption_line_10="0")),
                           (s.use_tax_worksheet, dict(filing_status="single"))):
                with self.assertRaisesRegex(ValueError, "not active", msg=fn.__name__):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IllinoisScheduleTests(unittest.TestCase):
    def run_(self, **kw):
        return compute_il1040(**{**dict(filing_status="single", federal_agi="60000", use_tax="0", reviewed=True), **kw})

    def test_schedule_m(self):
        amounts = {"4": {"amount": "300"}, "13a": {"amount": "12000"}, "22": {"amount": "500"}, "34c": {"amount": "40"}, "42": {}}
        with self.assertRaises(ValueError):
            s.schedule_m(filing_status="single", amounts=amounts)
        amounts.pop("42")
        r = self.run_(schedule_m=amounts)                    # 10,000 cap + 500 + 40
        self.assertEqual((r["3"], r["7"], r["9"]), (D(300), D(10540), D(49760)))
        self.assertEqual(s.schedule_m(filing_status="mfj", amounts=amounts)["42"], D(12540))
        self.assertEqual(r["schedule_m"]["32"], D(10500))

    def test_schedule_cr(self):
        columns = {"1": {"A": "58000", "B": "15000"}, "2": {"A": "2000"}, "27": {"A": "3000", "B": "0"}}
        r = self.run_(federal_agi="57000", schedule_cr=columns, other_state_tax_paid="900")
        # 15,000 / 57,000 = .263; tax on 54,150 = 2,680; 705 against 900 paid
        self.assertEqual((r["schedule_cr"]["43"], r["12"], r["15"]), (D("0.263"), D(2680), D(705)))
        self.assertEqual(self.run_(federal_agi="57000", schedule_cr=columns, other_state_tax_paid="100")["15"], D(100))
        r = s.schedule_cr(columns={"1": {"A": "40000", "B": "10000"}}, tax_paid="5000", il_tax_line_12="0", part_year=True,
                          base_income_line_9="80000", exemption_line_10="2850")
        # .500 x 2,850 = 1,425; 38,575 x 4.95% = 1,909; x .250 = 477
        self.assertEqual((r["45"], r["48"], r["52"], r["55"]), (D("0.500"), D(38575), D(1909), D(477)))
        with self.assertRaises(ValueError):
            s.schedule_cr(columns={"9": {"B": "1"}}, tax_paid="0", il_tax_line_12="0")

    def test_schedule_nr(self):
        columns = {"5": {"A": "60000", "B": "30000"}, "10": {"A": "-2000", "B": "-2000"}, "32": {"A": "1000", "B": "500"}}
        r = self.run_(federal_agi="57000", nr_lines=columns, nr_is_nonresident=True)
        # B: 28,000 - 500 = 27,500; / 57,000 = .482; exemption 1,374; 26,126 x 4.95% = 1,293
        self.assertEqual((r["NR-48"], r["11"], r["12"]), (D("0.482"), D(26126), D(1293)))
        same = self.run_(federal_agi="57000", nr=dict(illinois_total_income="28000", illinois_adjustments="500"))
        self.assertEqual((same["11"], same["12"]), (r["11"], r["12"]))
        for bad in (dict(federal_agi="1"), dict(nr={}), dict(nr_lines={"5": {"A": "57000"}, "39": {"A": "7"}}),
                    dict(schedule_cr={}), dict(nr_lines={"33": {"A": "1"}})):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**{**dict(federal_agi="57000", nr_lines=columns, nr_is_nonresident=True), **bad})

    def test_use_tax(self):
        r = s.use_tax_worksheet(filing_status="single", federal_agi="60000", general_merchandise="1000", food_and_drugs="250",
                                tax_paid_elsewhere="20", use_table=True)
        self.assertEqual((r["1b"], r["2b"], r["5"], r["total"]), (D(63), D(3), D(46), D(77)))    # table 31
        self.assertEqual(s.use_tax_worksheet(filing_status="single", federal_agi="200000", use_table=True)["total"], D(100))
        with self.assertRaisesRegex(ValueError, "ST-44"):
            s.use_tax_worksheet(filing_status="single", general_merchandise="9700")
        self.assertEqual(self.run_(use_tax=None, use_tax_inputs={"general_merchandise": "1000"})["21"], D(63))
        for bad in (dict(use_tax_inputs={}), dict(schedule_m={}, additions="1"), dict(schedule_cr={}, other_state_credit="1")):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**bad)

    def test_schedules_print(self):
        r = self.run_(schedule_m={"4": {"amount": "300"}}, icr=dict(property_tax="4000"),
                      eitc_inputs=dict(federal_eitc="500", child_under_12=True))
        self.assertEqual([p.get("title") for p in print_states.needed("IL IL-1040", r)],
                         [None, "Schedule M", "Schedule ICR", "Schedule IL-E/EITC"])
        self.assertEqual((r["16"], r["29"], r["30"]), (D(200), D(100), D(40)))


if __name__ == "__main__":
    unittest.main()
