import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_dc_business import compute_dc20, compute_dc30, compute_dc40b, compute_dc65


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_dc20, compute_dc30, compute_dc65, compute_dc40b):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class DcBusinessTests(unittest.TestCase):
    def test_d20(self):
        r = compute_dc20(corporation_income={"1": 1000000, "5": 2000, "8a": "-3000"}, cost_of_goods={"1": 50000, "2": 300000, "6": 40000}, dividends={"t": 5000, "f": 1000, "w": 500},
                         corporation_deductions={"13": 200000, "18a": 10000, "18b": 4000, "19": 90000, "23a": 1000}, nonbusiness_income="2000", nonbusiness_expense=500,
                         receipts={"1": {"t": 3000000, "d": 1000000}}, other_dc_income="700", losses_before_2018=10000, losses_2018_and_later=200000,
                         corporation_credits={"3": 500, "5a": 20, "5b": 30, "11": 40}, dc_gross_receipts=1000001, payments={"41c": 2000, "42": 9}, estimated_tax_interest=7, reviewed=True)
        # income 690,000 + 3,500 + 2,000 - 3,000 = 692,500; other deductions 207,000; 15% of 485,500 = 72,825
        self.assertEqual((r["a7"], r["4"], r["11"], r["18c"], r["19"], r["27"], r["28"]), (310000, 3500, 692500, 6000, 72825, 279825, 412675))
        # 411,175 x .333333 = 137,058 + 700 = 137,758; losses 10,000 + 80% (110,206) = 120,206
        self.assertEqual((r["31"], r["32"], r["34"], r["35"], r["36"], r["37"]), (D("0.333333"), 137058, 137758, 120206, 17552, 1448))
        self.assertEqual((r["38"], r["40"], r["43"], r["45"], r["46"], r["48"], r["minus8a"]), (550, 1000, 2040, 0, 1033, 1033, "X"))
        self.assertEqual((r["schedule_ub"]["u5"], r["schedule_ub"]["u12"]), (50, 40))

    def test_d20_small(self):
        r = compute_dc20(corporation_income={"1": 100}, cost_of_goods={"1": 200}, corporation_deductions={"19": 5}, receipts={"2": {"t": 3, "d": 1}, "3": {"t": 2, "d": 1}}, reviewed=True)
        self.assertEqual((r["28"], r["19"], r["35"], r["40"], r["45"], r["minus28"]), (-100, 0, 0, 250, 250, "X"))
        self.assertEqual((r["f2"], r["f4"], r["31"]), (D("0.333333"), D("0.833333"), D("0.416666")))

    def test_d30(self):
        r = compute_dc30(business_income={"1": 200000}, business_cost_of_goods={"1": 1000, "2a": 50000, "2b": 2000, "3": 6000, "7": 5000}, business_deductions={"12": 30000, "15a": 100, "15b": 100},
                         owner_salaries=30000, days_in_dc=73, business_credits={"19": 100, "21": 60}, dc_gross_receipts=1000000, payments={"41a": 9000}, credit_to_2026=1, reviewed=True)
        # 200,000 - 50,000 - 30,000 = 120,000 - 30,000 - 1,000 = 89,000 x 8.25% = 7,343 (7,342.50) - 100
        self.assertEqual((r["a8"], r["25"], r["31"], r["33"], r["36"], r["37"], r["40"], r["43"], r["48"]), (50000, 120000, 120000, 1000, 89000, 7343, 7243, 9060, 1816))
        self.assertEqual(compute_dc30(business_income={"1": 3000}, reviewed=True)["36"], 0)
        self.assertEqual(compute_dc30(business_income={"10": "-3000"}, other_dc_income="9000", reviewed=True)["33"], 0)

    def test_d65_and_d40b(self):
        r = compute_dc65(partnership_income={"1": 100, "2": 40, "5": "-90"}, partnership_deductions={"10": 5, "22": 6}, receipts_total=8, receipts_dc=1, reviewed=True)
        self.assertEqual((r["3"], r["9"], r["23"], r["24"], r["f5"], r["minus24"]), (60, -30, 11, -41, D("0.125"), "X"))
        self.assertEqual(compute_dc40b(tax_withheld=900, estimated_payments=50, reviewed=True)["3"], 950)

    def test_refusals(self):
        for f, bad in ((compute_dc20, dict(reviewed=False)), (compute_dc20, dict(dividends={"f": 1})), (compute_dc20, dict(corporation_deductions={"18b": 1})), (compute_dc20, dict(corporation_deductions={"23b": 1})),
                       (compute_dc20, dict(receipts={"1": {"d": 1}})), (compute_dc20, dict(receipts={"1": {"t": 1}, "2": {"t": 1}})), (compute_dc20, dict(corporation_credits={"10": 1})),
                       (compute_dc20, dict(credit_to_2026=1)), (compute_dc30, dict(reviewed=False)), (compute_dc30, dict(owner_salaries=1)), (compute_dc30, dict(days_in_dc=366)),
                       (compute_dc30, dict(days_in_year=360, days_in_dc=1)), (compute_dc30, dict(business_cost_of_goods={"2b": 1})), (compute_dc30, dict(receipts={"2": {"t": 1}})),
                       (compute_dc65, dict(reviewed=False)), (compute_dc65, dict(partnership_income={"3": 1})), (compute_dc40b, dict(reviewed=False)), (compute_dc40b, dict(tax_withheld=-1))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
