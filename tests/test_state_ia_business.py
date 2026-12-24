import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ia_business import compute_ia1065, compute_ia1120, compute_ia1120s


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_ia1120, compute_ia1120s, compute_ia1065):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IaBusinessTests(unittest.TestCase):
    def test_corporation(self):
        r = compute_ia1120(federal_income="900000", corporation_modifications={"9": {"a": 5000}, "8": {"a": 20000, "r": 7000}, "14": {"r": 1000}},
                           foreign_dividends={"1": 10000, "2": 10000, "4": 500}, nonbusiness_income="5000",
                           receipts={"1a": {"a": 1234505, "b": 9000000}, "8": {"b": 1000000}}, iowa_nonbusiness_income="2000", loss_carryforward=500,
                           credits={"1": 10, "2": 40}, payments={"a": 100, "c": 5000, "3": 50}, interest=5, reviewed=True)
        # 925,000 - 7,000 - 1,000 - 12,000 (5,000 + 6,500 + 500) = 905,000; less 5,000 = 900,000 x 12.3451% = 111,106 (111,105.90)
        self.assertEqual((r["2"], r["b2x"], r["4"], r["8"], r["9"], r["13"]), (25000, 6500, 20000, D("12.3451"), 111106, 112606))
        # 112,606 x 7.1% = 7,995.03 - 1,600 = 6,395; less 50 credits and 5,150 payments
        self.assertEqual((r["14"], r["17"], r["18"], r["23"], r["26"]), (6395, 5200, 1195, 1200, 0))
        r = compute_ia1120(federal_income="100000", payments={"2": 6000}, estimated_tax_penalty=20, credit_to_next_period=80, amended=True,
                           refunds_and_carryforwards=100, filing_and_payment_penalties=7, reviewed=True)
        self.assertEqual((r["14"], r["17b"], r["18"], r["24"], r["26"], r["23"]), (5500, 5900, -400, 380, 300, 7))
        self.assertEqual(compute_ia1120(federal_income="100000", pl_86_272=True, reviewed=True)["14"], 0)

    def test_s_corporation(self):
        r = compute_ia1120s(federal_line_1="300000", federal_line_2="100000", s_items={"1": {"a": "200000"}, "4": {"a": 5000, "n": 1000}, "7": {"a": "-3000"},
                            "11": {"a": 12000}, "12": {"a": 1000}, "17": {"n": 100}}, pass_through_modifications={"7": {"a": 1100}, "11": {"r": 100}},
                            receipts={"1b": {"a": 1, "b": 4}}, iowa_nonbusiness_income="600", built_in_gains=500000, loss_carryforward=5000, credit_carryforward=70,
                            ptet_election=True, payments={"b": 9000}, late_filing_penalty=30, estimated_tax_penalty=2, credits_earned=[{"code": "20", "amount": 9}],
                            credits_from_others=[{"code": "61", "certificate": "X1", "amount": 1}], composite_tax_paid=3, reviewed=True)
        # income 202,000 less deductions 13,000 = 189,000 + 1,000 = 190,000; nonbusiness 1,100; 188,900 x 25% = 47,225 + 600 = 47,825 x 3.8%
        self.assertEqual([r[str(n)] for n in range(13, 28)], [202000, 12000, 1000, 13000, 189000, 1100, 100, 1000, 190000, 1100, 188900, 25, 47225, 600, 47825])
        self.assertEqual((r["kbab"], r["k17b"], r["k4d"], r["k18"], r["b9"], r["b5certificate"]), (188000, 900, 1000, 600, 10, "X1"))
        # 125,000 - 5,000 = 120,000 x 7.1% - 1,600 = 6,920 - 70; PTET 1,817
        self.assertEqual((r["35"], r["37"], r["40"], r["42"], r["45"], r["50"], r["k20"]), (6920, 6850, 1817, 8667, -333, -301, 1748))
        self.assertEqual((r["51"], r["53"], r["28"]), (301, 301, 500000))

    def test_partnership(self):
        r = compute_ia1065(partnership_items={"1": {"a": 100000}, "4": {"a": 7000}, "5": {"a": 3000}, "6": {"a": 10}, "12": {"a": 5}, "13": {"a": 15}}, ptet_election=True,
                           franchise_tax_credit=180, audit_tax=20, composite_and_ptet_credits=100, payments={"2": 200}, amended=True, refunds_and_carryforwards=50, interest=1,
                           reviewed=True)
        self.assertEqual((r["6"], r["7"], r["13"], r["14"], r["15"], r["18"], r["22"], r["25"], r["28"]), (10000, 10, 5, 110015, 15, 110000, 110000, 100, 110000))
        self.assertEqual((r["29"], r["31"], r["33"], r["35b"], r["36"], r["41"], r["44"], r["k22"]), (4180, 4000, 4020, 150, 3770, 3771, 0, 3848))
        self.assertEqual(compute_ia1065(partnership_items={"1": {"a": "-5"}}, ptet_election=True, reviewed=True)["31"], 0)

    def test_refusals(self):
        for f, bad in ((compute_ia1120, dict(reviewed=False)), (compute_ia1120, dict(corporation_modifications={"1": {"a": 1}})),
                       (compute_ia1120, dict(corporation_modifications={"5": {"r": 1}})), (compute_ia1120, dict(loss_carryforward=1)),
                       (compute_ia1120, dict(credits={"2": 1})), (compute_ia1120, dict(refunds_and_carryforwards=1)), (compute_ia1120, dict(credit_to_next_period=1)),
                       (compute_ia1120, dict(payments={"a": 5}, estimated_tax_penalty=6)), (compute_ia1120, dict(receipts={"1a": {"a": 1}})),
                       (compute_ia1120s, dict(reviewed=False)), (compute_ia1120s, dict(federal_line_1="5")), (compute_ia1120s, dict(franchise_tax_credit=1)),
                       (compute_ia1120s, dict(credits_earned=[{"amount": 1}] * 5)), (compute_ia1120s, dict(credit_to_next_period=1)),
                       (compute_ia1120s, dict(s_items={"17": {"a": 1}})), (compute_ia1065, dict(reviewed=False)),
                       (compute_ia1065, dict(pass_through_modifications={"7": {"r": 1}}))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
