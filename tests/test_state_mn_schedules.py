import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora import state_mn_schedules as s
from taxora.state_mn_m1 import compute_m1


def amounts(**kw):
    return {k.lstrip("_"): {"amount": v} for k, v in kw.items()}


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        a = dict(federal_agi="0", filing_status="single")
        calls = (lambda: s.schedule_m1m(), lambda: s.schedule_m1mb({}), lambda: s.schedule_m1sa({}, **a), lambda: s.schedule_m1w(),
                 lambda: s.schedule_m1nr({}, minnesota_gross_income="0"), lambda: s.schedule_m1c({}), lambda: s.finish_m1c({}, D(0)),
                 lambda: s.schedule_m1ref({}), lambda: s.schedule_m1cwfc(**a), lambda: s.schedule_m1rent(dependents=0, **a),
                 lambda: s.schedule_m1cd(**a), lambda: s.schedule_m1ma({}, taxable_income=D(0), tax_line_10=D(0)), lambda: s.schedule_m1lti({}),
                 lambda: s.schedule_m1cr(state="IA", base=D(1), tax_after_credits=D(1), line_4a=D(1), line_4b=D(0)), lambda: s.rate_tax(D(1)),
                 lambda: s.military_credit(1, "0"), lambda: s.credit_rent(D(0), D(0)), lambda: s.five_places(D(1), D(2)),
                 lambda: s.social_security_subtraction(**a))
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for n, fn in enumerate(calls):
                with self.assertRaisesRegex(ValueError, "not active", msg=str(n)):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleTests(unittest.TestCase):
    def test_social_security(self):
        f = s.social_security_subtraction
        self.assertEqual(f(filing_status="single", federal_agi="84490", taxable="9000"), D(9000))
        # 12,000 over: 3 steps, 70% of 20,000 = 14,000; the alternative is phased out
        self.assertEqual(f(filing_status="single", federal_agi="96490", taxable="20000", benefits="30000", total_income="96490"), D(14000))
        # alternative: 60,000 - 17,000 + 10,000 + 20,000 - 1,000 = 72,000; 4,560 - 550 = 4,010
        self.assertEqual(f(filing_status="single", federal_agi="130000", taxable="17000", benefits="20000", total_income="60000",
                           exempt_interest="20000", adjustments="1500", student_loan_interest="500"), D(4010))
        for bad in (dict(federal_agi="90000", taxable="5"), dict(federal_agi="1", taxable="9", benefits="5")):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(filing_status="single", **bad)

    def test_renter_table_cells(self):
        # printed cells of the Renter's Credit Table
        for income, rent, credit in ((0, 0, 0), (100, 1, 1), (8860, 1050, 858), (20000, 360, 58), (46540, 1775, 542), (66480, 2250, 501),
                                     (75350, 2499, 270), (77570, 2400, 0)):
            self.assertEqual(s.credit_rent(D(income), D(rent)), D(credit), (income, rent))
        self.assertEqual(s.credit_rent(D(30000), D(3000)), D(2016))                # (3,000 - 480) x .80
        self.assertEqual(s.credit_rent(D(1000), D(5000)), D(2720))

    def test_marriage_table_cells(self):
        for low, joint, credit in ((31000, 48000, 29), (41999, 67999, 151), (59000, 148000, 191), (71000, 168000, 107), (121000, 400000, 20)):
            grid = {"1": {"a": str(low), "b": "200000"}}
            self.assertEqual(s.schedule_m1ma(grid, taxable_income=D(joint), tax_line_10=D(0))[1], D(credit), (low, joint))
        # above the table: 135,050 -> tax 6,802.95 + 28,060 x .0785 = 9,005.66 -> 9,006 on each half
        l, credit = s.schedule_m1ma({"1": {"a": "150000", "b": "150000"}}, taxable_income=D(270100), tax_line_10=D(20000))
        self.assertEqual((l["12"], l["16"], l["18"], credit), (D(9006), D(9006), D(18012), D(1851)))
        self.assertEqual(s.schedule_m1ma({"1": {"a": "30999", "b": "90000"}}, taxable_income=D(90000), tax_line_10=D(1))[1], D(0))

    def test_itemized(self):
        l = s.schedule_m1sa(amounts(_1="30000", _5="15000", _11="10000", _13="1000", _20="6000"), filing_status="single", federal_agi="248950")
        # medical 5,105; taxes 10,000; interest 11,000; employee 1,021; limit 3% x 10,000
        self.assertEqual([l[k] for k in ("4", "10", "14", "23", "25", "26", "27")], [D(5105), D(10000), D(11000), D(1021), D(27126), D(300), D(26826)])
        l = s.schedule_m1sa(amounts(_15="1000"), filing_status="single", federal_agi="2000000")
        self.assertEqual(l["27"], D(200))
        with self.assertRaisesRegex(ValueError, "line 99"):
            s.schedule_m1sa(amounts(_99="1"), filing_status="single", federal_agi="0")

    def test_child_credits(self):
        f = lambda **kw: s.schedule_m1cwfc(**{**dict(federal_agi="35000", filing_status="single", earned_income="35000", children=2), **kw})
        l, credit, repay = f()
        self.assertEqual((l["4"], l["14"], credit, repay), (D(379), D(366), D(3513), D(0)))           # 3,879 - 3,050 x 12%
        self.assertEqual(f(children=0, older_children=1)[1], D(1379 - 275))                             # 274.50 rounds up
        l, credit, repay = f(federal_agi="60000", advance_received="1500", prior_base="1200", prior_children=4)
        # 3,879 - 3,366 = 513; child share 463; 1,200 x 1/2 = 600; 50 + 600 = 650 against 1,500
        self.assertEqual((l["18"], l["22"], l["24"], credit, repay), (D(463), D(600), D(650), D(0), D(850)))
        l, *_ = f(elect_advance=True, children_under_17=1)
        self.assertEqual((l["18"], l["28"], l["30"], l["31"]), (D(3170), D(1585), D(793), D(264)))
        self.assertEqual(f(part_year_ratio=D("0.50000"))[1], D(1757))
        for bad in (dict(filing_status="mfs"), dict(advance_received="5"), dict(children=0, elect_advance=True)):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**bad)

    def test_dependent_care(self):
        f = lambda **kw: s.schedule_m1cd(**{**dict(federal_agi="42000", filing_status="mfj", persons=2, expenses="9000", earned_income="30000",
                                                  spouse_earned_income="12000"), **kw})
        self.assertEqual(f()[1], D(1260))                                                              # 6,000 x .21
        self.assertEqual(f(federal_agi="70150")[1], D(900))                                            # 1,200 - 5% x 6,000
        l, credit = f(benefits="4000", incurred="9000")
        self.assertEqual((l["26"], l["27"], l["30"], l["32"], credit), (D(0), D(4000), D(2000), D(2000), D(420)))
        self.assertEqual(f(part_year_or_nonresident=True, minnesota_earned_income="21000")[1], D(630))
        for bad in (dict(federal_agi="88150"), dict(filing_status="mfs"), dict(persons=0)):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**bad)

    def test_small_credits(self):
        self.assertEqual(s.military_credit(2, "33000"), D(900))
        l, credit = s.schedule_m1lti({"a": {"premiums": "1000", "itemized": "1000"}, "b": {"premiums": "200"}}, medical_deduction="1400")
        self.assertEqual((l["4_A"], l["8_A"], l["8_B"], credit), (D(700), D(75), D(50), D(125)))
        with self.assertRaisesRegex(ValueError, "37,500"):
            s.military_credit(1, "37500")
        with self.assertRaisesRegex(ValueError, "Wisconsin"):
            s.schedule_m1cr(state="WI", base=D(1), tax_after_credits=D(1), line_4a=D(1), line_4b=D(0))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class FormM1Tests(unittest.TestCase):
    def run_(self, **kw):
        return compute_m1(**{**dict(filing_status="single", federal_agi="50000", reviewed=True), **kw})

    def test_resident(self):
        r = self.run_(m1m=amounts(_1="500", _14="200"), charitable_contributions="1500", other_states=[dict(state="IA", income="10060", tax="300")],
                      renter=dict(rent="12000"), w2s=[dict(payer="A", income="50000", tax="2000")])
        # 50,500 - 14,950 - 700 = 34,850; tax 1,742.50 + 2,280 x .068 = 1,897.54; 10,060 / 50,300 = .2
        self.assertEqual([r[k] for k in ("2", "7", "9", "10", "16", "20")], [D(500), D(700), D(34850), D(1898), D(300), D(2000)])
        self.assertEqual((r["schedule_m1cr_1"]["5"], r["schedule_m1rent"]["12"], r["22"]), (D(380), D(2040), D(676)))
        # household income row 48,760-50,970, rent 2,040: (2,037.50 - 997.30) x .65 = 676.13

    def test_refusals(self):
        for bad in (dict(additions="1", m1m=amounts(_1="1")), dict(withholding="1", w2s=[dict(tax="1")]), dict(federal=amounts(z="1")),
                    dict(m1nr={"1": {"a": "1"}}), dict(claimed_as_dependent=True, dependent_earned_income="5", dependents=1),
                    dict(marriage={"1": {"a": "1"}}), dict(itemized_deductions="5", m1sa=amounts(_1="1")), dict(apply_to_estimates="1"),
                    dict(m1sa=amounts(_15="1"), charitable_contributions="5"), dict(part_year_or_nonresident=True, m1nr={"1": {"a": "1"}}),
                    dict(part_year_or_nonresident=True, full_year_nonresident=True, m1nr={"1": {"a": "1"}}, minnesota_gross_income="1",
                         renter=dict(rent="1"))):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.run_(**bad)

    def test_dependent(self):
        r = self.run_(federal_agi="8000", claimed_as_dependent=True, dependent_earned_income="5000")
        self.assertEqual((r["4"], r["9"]), (D(5350), D(2650)))
        self.assertEqual(self.run_(federal_agi="3000", claimed_as_dependent=True, dependent_earned_income="900")["4"], D(1250))

    def test_part_year(self):
        r = self.run_(part_year_or_nonresident=True, minnesota_gross_income="20000", penalty_m15="10", estimated_payments="1000",
                      m1nr={"1": {"a": "50000", "b": "20000"}})
        self.assertEqual([r[k] for k in ("12", "13", "13a", "13b", "24")], [D(1911), D(764), D(20000), D(50000), D(226)])
        self.assertEqual(r["schedule_m1nr"]["30"], D("0.40000"))
        r = self.run_(part_year_or_nonresident=True, minnesota_gross_income="14000", m1nr={"1": {"a": "50000", "b": "14000"}},
                      child_credits=dict(earned_income="14000", children=3))
        # below the minimum: no tax; the credit keeps the .28 share of 5,629 - 18,050 x 12%
        self.assertEqual((r["13"], r["22"]), (D(0), D(970)))
        self.assertEqual([p.get("title") for p in print_states.needed("MN Form M1", r)], [None, "Schedule M1NR", "Schedule M1REF", "Schedule M1CWFC"])


if __name__ == "__main__":
    unittest.main()
