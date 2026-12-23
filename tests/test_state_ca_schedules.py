import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_ca_schedules as s
from taxora.state_ca_540 import compute_540
from taxora.state_ca_540nr import compute_540nr

EITC = dict(identification_valid=True, meets_age_and_residency=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        calls = ((s.schedule_ca_income, dict(income={})), (s.schedule_ca_itemized, dict(filing_status="single", federal_agi="0")),
                 (s.care_credit_3506, dict(filing_status="single", federal_agi="0", qualifying_persons=1, expenses="0", earned_income="0")),
                 (s.eitc_3514, dict(filing_status="single", federal_agi="0")), (s.eitc_table, dict(income=1, children=0)),
                 (s.adjustments_from, dict(l={})),
                 (s.schedule_p, dict(filing_status="single", itemized_used=False, deduction_line_18=0, taxable_before_floor=0,
                                     itemized_limit=0, regular_tax_line_31=0)))
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in calls:
                with self.assertRaisesRegex(ValueError, "not active", msg=fn.__name__):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_income_columns(self):
        r = s.schedule_ca_income(nonresident=True, income={
            "A1a": {"A": "50000", "E": "20000"}, "B7": {"A": "4000", "B": "4000"}, "B8d": {"A": "1000"},
            "9b2": {"B": "500", "E": "200"}, "13": {"A": "2000", "B": "2000"}, "24z": {"A": "300", "E": "100"}})
        # A: 50,000 + 4,000 - 1,000 = 53,000; adjustments 2,300. B: 4,500 less 2,000. D: 50,000 - 1,000 - 500 less 300
        self.assertEqual([r["27_" + c] for c in "ABCDE"], [D(50700), D(2500), D(0), D(48200), D(19700)])
        self.assertEqual((r["9b2_D"], r["B8d_D"], r["10_E"]), (D(-500), D(-1000), D(19800)))
        self.assertEqual(s.adjustments_from({"27_B": D(-300), "27_C": D(50)}), (D(0), D(350)))
        self.assertEqual(s.adjustments_from({"27_B": D(10), "27_C": D(-50)}), (D(60), D(0)))
        for bad in ({"9b1": {"C": "1"}}, {"A2b": {"A": "-1"}}, {"zz": {}}):
            with self.assertRaises(ValueError):
                s.schedule_ca_income(income=bad)

    def test_itemized_and_limit(self):
        lines = {"5a": {"A": "30000", "B": "30000"}, "5b": {"A": "20000"}, "8a": {"A": "24000"}, "11": {"A": "6000"}}
        r = s.schedule_ca_itemized(filing_status="single", federal_agi="300000", lines=lines, medical="25000")
        # medical 25,000 - 22,500 = 2,500; taxes 40,000 cap, B 30,000, C 10,000; 18 = 72,500 - 30,000 + 10,000
        self.assertEqual((r["4_A"], r["5e_C"], r["17_A"], r["18"]), (D(2500), D(10000), D(72500), D(52500)))
        # limit: smaller of 80% x (52,500 - 2,500) and 6% x 47,797 = 2,868
        self.assertEqual(r["29"], D(49632))
        r = s.schedule_ca_itemized(filing_status="single", federal_agi="300000", lines=lines, medical="25000", exempt_from_limit="2500")
        self.assertEqual(r["29"], D(49632))
        r = s.schedule_ca_itemized(filing_status="mfj", federal_agi="100000", job_expenses="3000", other_adjustments="-200")
        self.assertEqual((r["25"], r["29"]), (D(1000), D(800)))
        for bad in (dict(lines={"5b": {"B": "1"}}), dict(lines={"5a": {"A": "1", "B": "2"}}), dict(filing_status="x"), dict(medical="-1")):
            with self.assertRaises(ValueError, msg=str(bad)):
                s.schedule_ca_itemized(**{"filing_status": "single", "federal_agi": "1", **bad})

    def care(self, **kw):
        return s.care_credit_3506(**{**dict(filing_status="mfj", federal_agi="50000", qualifying_persons=2, expenses="8000",
                                            earned_income="30000", spouse_earned_income="20000"), **kw})

    def test_care_credit(self):
        r = self.care()                                     # 6,000 x .20 = 1,200 x .43 = 516
        self.assertEqual((r["3"], r["7"], r["12"]), (D(6000), D("0.2"), D(516)))
        r = self.care(filing_status="hoh", federal_agi="15001", qualifying_persons=1, earned_income="2500")
        self.assertEqual((r["5"], r["7"], r["8"], r["12"]), (D(2500), D("0.34"), D(850), D(425)))
        self.assertEqual(self.care(federal_agi="43000")["7"], D("0.21"))
        self.assertEqual(self.care(federal_agi="100001")["12"], D(0))
        r = self.care(benefits="4000", expenses_incurred="8000", form_2441_line_31="2000", expenses="4000")
        # 4,000 excluded; 6,000 - 4,000 = 2,000; smallest 2,000 x .20 = 400 x .43 = 172
        self.assertEqual((r["26"], r["27"], r["33"], r["12"]), (D(4000), D(0), D(2000), D(172)))
        for bad in (dict(filing_status="mfs"), dict(qualifying_persons=0), dict(spouse_earned_income=None), dict(benefits="1"),
                    dict(federal_agi="100001", prior_year_credit="5"), dict(filing_status="x")):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.care(**bad)

    def eitc(self, **kw):
        return s.eitc_3514(**{**dict(filing_status="hoh", federal_agi="10000", wages="10000", qualifying_children=1), **EITC, **kw})

    def test_eitc(self):
        self.assertEqual((s.eitc_table(50, 0), s.eitc_table(32900, 3), s.eitc_table(32901, 0)), (D(2), D(1), D(0)))
        r = self.eitc(federal_agi="30000", wages="30000", child_under_6=True, foster_youth=1)
        # 2,575 over: 25.75 x 21.71 = 559.03; 1,189 - 559.03 = 629.97
        self.assertEqual((r["26"], r["27"], r["28"], r["39"]), (D("25.75"), D("559.03"), D(630), D(630)))
        r = self.eitc(child_under_6=True, percent_line_38="0.5000")
        self.assertEqual((r["28"], r["30"], r["22"]), (D(1189), D(595), D(int(r["20"]) + 1) // 2))
        # AGI of 6,998 or more with one child: the smaller of the two table amounts
        low = self.eitc(federal_agi="20000", wages="10000")["20"]
        self.assertEqual(low, min(s.eitc_table(20000, 1), s.eitc_table(10000, 1)))
        self.assertEqual(self.eitc(federal_agi="32901")["20"], D(0))
        r = self.eitc(wages="0", federal_agi="0", business_income="-500", child_under_6=True, total_wages="400")
        self.assertEqual((r["20"], r["28"]), (D(0), D(1189)))
        for bad in (dict(identification_valid=False), dict(filing_status="mfs"), dict(investment_income="4815"), dict(ihss_payments="10001"),
                    dict(qualifying_children=0, child_under_6=True), dict(foster_youth=2), dict(filing_status="x"),
                    dict(wages="0", child_under_6=True)):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.eitc(**bad)

    def amt(self, **kw):
        return s.schedule_p(**{**dict(filing_status="single", itemized_used=True, deduction_line_18=0, taxable_before_floor=400000,
                                      itemized_limit=1000, regular_tax_line_31=30000), **kw})

    def test_schedule_p(self):
        r = self.amt(line3="20000", line10="100000")
        # AMTI 120,000 + 400,000 - 1,000 = 519,000; exemption 92,749 - 25% x 171,192 = 49,951; 7% x 469,049 = 32,833
        self.assertEqual((r["21"], r["22"], r["24"], r["26"]), (D(519000), D(49951), D(32833), D(2833)))
        r = self.amt(filing_status="mfs", itemized_used=False, itemized_limit=0, taxable_before_floor=500000)
        self.assertEqual((r["21"], r["22"]), (D(505203), D(0)))
        for bad in (dict(child_under_24=True), dict(line3="-1"), dict(itemized_used=False, line3="1"), dict(line20="400000"),
                    dict(line99="1"), dict(filing_status="x")):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.amt(**bad)

    def test_form_540(self):
        base = dict(filing_status="mfj", federal_agi="60000", reviewed=True)
        income = {"A1a": {"A": "58000"}, "B7": {"A": "2000", "B": "2000"}}
        r = compute_540(**base, income_schedule=income, itemized_schedule={"lines": {"8a": {"A": "15000"}}},
                        care_inputs=dict(qualifying_persons=2, expenses="6000", earned_income="30000", spouse_earned_income="28000"),
                        amt_inputs={})
        self.assertEqual((r["14"], r["18"], r["19"], r["61"]), (D(2000), D(15000), D(43000), D(0)))
        self.assertEqual((r["40"], r["48"]), (r["35"], D(0)))     # 516, limited to the 339 of tax over the AMT amount (zero)
        self.assertEqual((r["schedule_ca"]["D30"], r["schedule_p"]["15"]), (D(15000), D(43000)))
        r = compute_540(filing_status="hoh", federal_agi="10000", reviewed=True, dependents=1,
                        eitc_inputs=dict(wages="10000", qualifying_children=1, child_under_6=True, **EITC))
        self.assertEqual((r["75"], r["76"]), (s.eitc_table(10000, 1), D(1189)))
        for bad in (dict(income_schedule=income, subtractions="1"), dict(income_schedule={"A1a": {"A": "1"}}),
                    dict(itemized_schedule={}, itemized="5"), dict(itemized="20000", amt_inputs={}),
                    dict(amt="5", amt_inputs={}), dict(eitc="5", eitc_inputs=EITC)):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_540(**{**base, **bad})

    def test_form_540nr(self):
        income = {"A1a": {"A": "60000", "E": "30000"}}
        r = compute_540nr(filing_status="single", federal_agi="60000", reviewed=True, income_schedule=income)
        self.assertEqual((r["32"], r["35"], r["schedule_ca"]["T5"]), (D(30000), D(27147), D(27147)))
        r = compute_540nr(filing_status="hoh", federal_agi="14000", reviewed=True, ca_agi="7000",
                          eitc_inputs=dict(wages="14000", qualifying_children=1, **EITC))
        self.assertEqual((r["38"], r["85"]), (D("0.5000"), (s.eitc_table(14000, 1) * r["38"]).quantize(D(1), "ROUND_HALF_UP")))
        for bad in (dict(), dict(income_schedule=income, ca_agi="1"), dict(ca_agi="1", federal_agi="0", eitc_inputs=EITC)):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_540nr(**{**dict(filing_status="single", federal_agi="60000", reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
