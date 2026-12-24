import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ne_business import compute_ne1065n, compute_ne1120n, compute_ne1120sn


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_ne1120n, compute_ne1120sn, compute_ne1065n):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NeBusinessTests(unittest.TestCase):
    def test_corporation(self):
        r = compute_ne1120n(federal_gross_receipts=900000, federal_income="200000", adjustments={"1": 1000, "4": 3000, "5": 200, "6": 100, "9": 700, "11": 500, "14": 900, "15": 100, "18": 50},
                            foreign_dividends={"1": 1000, "2": 500, "4": 300, "8": 10000, "9": 3000}, receipts={"4": {"t": 700000}, "5": {"n": 100000}, "6": {"n": 50000}, "13": {"t": 50000, "n": 1}},
                            capital_loss_carryover=1000, loss_carryover=2000, credits={"12": 100, "21": 50}, payments={"26": 2000}, estimated_tax_penalty=9, reviewed=True)
        # increases 1,000 + 3,300 + 700 = 5,000; Schedule II 800 and 10,000 - 7,000/.79 (8,861) = 1,139; decreases 500 + 800 + 1,139 + 800 + 50
        self.assertEqual((r["3"], r["f7"], r["f12"], r["4"], r["5"]), (5000, 800, 1139, 3289, 201711))
        # 150,001 / 750,000 = 20.0001%; 40,342 (40,342.40) - 3,000 = 37,342 x 5.2% = 1,942 (1,941.78)
        self.assertEqual((r["i15"], r["6"], r["10"], r["11"], r["23"], r["32"], r["35"], r["37"]), (D("20.0001"), 40342, 37342, 1942, 1792, 0, 199, 199))
        self.assertEqual(compute_ne1120n(federal_income="1000", insurance_company_rate="4", reviewed=True)["34"], 40)

    def test_s_corporation_withholding(self):
        r = compute_ne1120sn(federal_income="90000", s_adjustments={"3": 20000, "21": 10000}, owners=[{"name": "A", "percent": "50", "resident": "Y"}, {"name": "B", "percent": "30", "resident": "N"},
                             {"name": "C", "percent": "20", "resident": "N", "form_12n": "Y"}], entity_payments={"23": 1000}, estimated_tax_penalty=5, reviewed=True)
        self.assertEqual((r["5"], r["19"], r["20"], r["21"], r["29"], r["31"]), (100000, 30000, 1560, 1560, 560, 565))
        self.assertEqual([o.get("withheld") for o in r["owners"]], [None, 1560, None])
        none = dict(owners=[{"percent": 100, "resident": "N"}], reviewed=True)
        self.assertEqual(compute_ne1120sn(federal_income="100", portfolio_income_only=True, **none)["20"], 0)
        self.assertEqual(compute_ne1120sn(federal_income="-100", **none)["20"], 0)

    def test_partnership_election(self):
        r = compute_ne1065n(federal_income="90000", partnership_adjustments={"3a": 6000, "3b": 4000, "12": 1000, "15": 1000}, receipts={"4": {"t": 4}, "6": {"n": 3}}, ptet_election=True,
                            entity_credits={"7": 900}, entity_payments={"27": 4000}, ptet_prior_years={"2021": {"p": 500, "r": 100}, "2025": {"r": 40}}, credit_to_2026=10,
                            owners=[{"name": "A", "percent": 60, "resident": "N"}, {"name": "B", "percent": 40}], reviewed=True)
        self.assertEqual((r["a3"], r["2"], r["5"], r["6"], r["17"], r["18"], r["20"], r["21"]), (10000, 11000, 75000, 3900, 3000, 500, 0, 3500))
        self.assertEqual((r["32"], r["34"], r["schedule_ptet"]["3"], r["schedule_ptet"]["4"]), (500, 490, 140, 4540))
        self.assertEqual((r["owners"][0]["2021"], r["owners"][0]["2025"]), (360, 2364))

    def test_refusals(self):
        for f, bad in ((compute_ne1120n, dict(reviewed=False)), (compute_ne1120n, dict(loss_carryover=1)), (compute_ne1120n, dict(insurance_company_rate="6")),
                       (compute_ne1120n, dict(foreign_dividends={"2": 1})), (compute_ne1120n, dict(foreign_dividends={"9": 1})), (compute_ne1120n, dict(credit_to_2026=1)),
                       (compute_ne1120n, dict(receipts={"4": {"n": 1}})), (compute_ne1120n, dict(receipts={"5": {"n": 1}})), (compute_ne1120n, dict(adjustments={"7": 1})),
                       (compute_ne1120sn, dict(reviewed=False)), (compute_ne1120sn, dict(entity_credits={"7": 1})), (compute_ne1120sn, dict(owners=[{"percent": 50}])),
                       (compute_ne1120sn, dict(owners=[{"percent": 100, "resident": "X"}])), (compute_ne1120sn, dict(credit_to_2026=1)),
                       (compute_ne1065n, dict(reviewed=False)), (compute_ne1065n, dict(partnership_adjustments={"13": 1})),
                       (compute_ne1065n, dict(ptet_prior_years={"2025": {"p": 1}}))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{"reviewed": True, **bad})
