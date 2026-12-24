import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora import state_nc_schedules as s
from taxora.state_nc_d400 import compute_d400


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((s.schedule_s, dict(amounts={})), (s.schedule_pn, dict(columns={})), (s.d400tc, dict(tax_line_15="0"))):
                with self.assertRaisesRegex(ValueError, "not active", msg=fn.__name__):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NorthCarolinaScheduleTests(unittest.TestCase):
    AMOUNTS = {"3": {"amount": "8500"}, "14": {"amount": "100"}, "19": {"amount": "12000"}, "23d": {"amount": "400"},
               "23e": {"amount": "600"}, "38b": {"amount": "250"}}

    def run_(self, **kw):
        return compute_d400(**{**dict(filing_status="single", federal_agi="60000", reviewed=True), **kw})

    def test_schedule_s(self):
        r = self.run_(schedule_s=self.AMOUNTS)
        self.assertEqual((r["line7"], r["line9"], r["line12b"]), (D(8600), D(13250), D(42600)))
        self.assertEqual((r["schedule_s"]["23f"], r["schedule_s"]["38c"]), (D(1000), D(250)))
        for bad in (dict(additions="1"), dict(schedule_s={"15": {"amount": "1"}}), dict(schedule_s={"1": {"amount": "-1"}}),
                    dict(schedule_s={}, pn_columns={}), dict(schedule_s=None, pn_columns={}, deductions="4")):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**{"schedule_s": self.AMOUNTS, **bad})

    def test_schedule_pn(self):
        columns = {"1": {"A": "50000", "B": "20000"}, "6": {"A": "-2000", "B": "-2000"}, "14": {"A": "12000", "B": "3000"},
                   "S3": {"B": "8500"}, "S19": {"B": "3000"}, "S38b": {"B": "50"}}
        r = self.run_(schedule_s=self.AMOUNTS, pn_columns=columns, part_year_or_nonresident=True)
        pn, pn1 = r["schedule_pn"], r["schedule_pn1"]
        # A: 60,000 + 8,600 - 13,250 = 55,350; B: 21,000 + 8,500 - 3,050 = 26,450; .4779
        self.assertEqual((pn["21_A"], pn["21_B"], r["line13"]), (D(55350), D(26450), D("0.4779")))
        self.assertEqual((pn1["12_A"], pn1["30_A"], pn1["30_B"]), (D(100), D(250), D(50)))
        self.assertEqual(r["line14"], D(20359))                                    # 42,600 x .4779 = 20,358.54
        for bad in ({"1": {"A": "5", "B": "6"}}, {"S3": {"A": "5"}}, {"S3": {"B": "9000"}}, {"17a": {}}, {"3": {"A": "-1"}},
                    {"6": {"A": "-99999"}}):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(schedule_s=self.AMOUNTS, pn_columns=bad)
        with self.assertRaises(ValueError):
            self.run_(pn_columns=columns, schedule_pn=dict(total_income_a="1", total_income_b="1"))

    def test_credits(self):
        one = dict(total_income="60000", taxed_income="15000", net_tax_paid="700")
        r = self.run_(credit_inputs=dict(states=[one], line_14="50"))              # tax 2,008 x .25 = 502
        self.assertEqual((r["line15"], r["d400tc"]["3"], r["d400tc"]["7a"], r["line16"]), (D(2008), D("0.2500"), D(502), D(552)))
        r = self.run_(credit_inputs=dict(states=[one, dict(one, net_tax_paid="100")]))
        self.assertEqual((r["line16"], r["d400tc"]["7b"], "5" in r["d400tc"]), (D(602), D(2), False))
        for bad in (dict(credits="1"), dict(nonresident_all_year=True), dict(credit_inputs=dict(line_19="9999")),
                    dict(credit_inputs=dict(line_99="1")), dict(credit_inputs=dict(states=[dict(total_income="1", taxed_income="2")]))):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**{"credit_inputs": dict(states=[one]), **bad})

    def test_schedule_a_and_printing(self):
        r = self.run_(schedule_a_inputs=dict(mortgage_interest="12000", real_estate_tax="11000", charitable="2000"))
        self.assertEqual((r["line11"], r["line11_method"]), (D(22000), "itemized"))
        self.assertEqual([p.get("title") for p in print_states.needed("NC D-400", r)], [None, "Schedule A"])
        with self.assertRaises(ValueError):
            self.run_(schedule_a_inputs={}, itemized_deductions="1")


if __name__ == "__main__":
    unittest.main()
