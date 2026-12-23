import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ny_corporation import compute_ct3, compute_ct3s, filing_fee

REC = {"1": {"a": "600000", "b": "1000000"}, "55": {"a": "150000", "b": "200000"}}


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_ct3, compute_ct3s, filing_fee):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NyCorporationTests(unittest.TestCase):
    def test_ct3_income_base(self):
        r = compute_ct3(federal_taxable_income="400000", part3={"2": "20000", "4": "10000", "18": "50000"}, receipts=REC,
                        assets={"1": {"a": "900000", "b": "1100000"}, "2": {"a": "100000", "b": "100000"}, "4": {"a": "300000", "b": "500000"},
                                "6": {"a": "200000", "b": "400000"}},
                        investment_capital={"17": {"a": "60000", "b": "10000"}, "20": {"a": "5000", "b": "1000"}},
                        payments={"11": "4000", "12": "12000"}, penalties={"6": "10"}, gifts="5", reviewed=True)
        # 750,000 / 1,200,000 = .625; 410,000 x .625 = 256,250 - 50,000 = 206,250 x 6.5% = 13,406.25
        self.assertEqual((r["p6_58"], r["p3_15"], r["p3_19"], r["1a"], r["1c"], r["2"]), (D(".625"), 256250, 206250, 13406, 500, 13406))
        # average 1,000,000 - 100,000 + 400,000 - 300,000 = 1,000,000 - 50,000 + 4,000 = 954,000 x .625 = 596,250 x .1875% = 1,117.97
        self.assertEqual((r["p4_7"], r["p4_11"], r["p4_13"], r["1b"]), (1000000, 954000, 596250, 1118))
        self.assertEqual((r["10"], r["18"], r["20a"], r["20c"], r["24"]), (13421, 16000, 2579, 2579, 2579))

    def test_ct3_rates_and_minimum(self):
        f = lambda income, kind="general", **k: compute_ct3(kind=kind, federal_taxable_income=income, receipts={"1": {"a": "90", "b": "90"}}, reviewed=True, **k)
        self.assertEqual([f(x)["2"] for x in ("5000000", "5000001", "-10", "0")], [325000, 362500, 25, 25])
        self.assertEqual((f("100000", "emerging technology")["2"], f("100000", "manufacturer")["2"], f("100000", "innovation hot spot")["2"]), (4875, 19, 25))
        self.assertEqual((f("0", "homeowners association")["2"], f("1", "homeowners association")["2"]), (0, 25))
        big = lambda a, m=12, **k: compute_ct3(months=m, receipts={"1": {"a": a, "b": a}}, reviewed=True, **k)["1c"]
        self.assertEqual([big(a) for a in ("100000", "100001", "1000000000", "1000000001")], [25, 75, 100000, 200000])
        self.assertEqual((big("400000", 6), big("400000", 9), big("400000", 10)), (250, 375, 175))    # annualized 800,000, 533,333, 480,000 -> 175

    def test_ct3_payments_and_credits(self):
        k = dict(federal_taxable_income="100000", receipts={"1": {"a": "90", "b": "90"}}, reviewed=True)
        r = compute_ct3(**k, credits=[{"form": "CT-633", "amount": "500"}], payments={"11": "6100"}, next_first_installment="300")
        self.assertEqual((r["4"], r["20a"], r["19c"], r["20c"]), (6000, 100, 200, 0))
        r = compute_ct3(**k, payments={"11": "6000"}, next_first_installment="300")
        self.assertEqual((r["19a"], r["19c"]), (500, 800))
        with self.assertRaises(ValueError):
            compute_ct3(**k, credits=[{"form": "CT-633", "amount": "6480"}])
        self.assertEqual(compute_ct3(**k, credits=[{"form": "CT-638", "amount": "6500"}], credits_below_minimum=True)["4"], 0)

    def test_ct3_refusals(self):
        k = dict(federal_taxable_income="100", receipts={"1": {"a": "90", "b": "90"}})
        for bad in (dict(), dict(reviewed=True, kind="x"), dict(reviewed=True, months=0), dict(reviewed=True, receipts={}), dict(reviewed=True, part3={"8": "101"}),
                    dict(reviewed=True, part3={"18": "101"}), dict(reviewed=True, part3={"3": "1"}), dict(reviewed=True, receipts={"1": {"a": "9", "b": "8"}}),
                    dict(reviewed=True, receipts={"44": {"a": "1", "b": "8"}}), dict(reviewed=True, receipts={"8": {"a": "1"}}),
                    dict(reviewed=True, kind="small business", federal_taxable_income="390001"), dict(reviewed=True, kind="small business", capital_contributions="1000001"),
                    dict(reviewed=True, credit_to_next_period="1"), dict(reviewed=True, credits=[{"amount": "1"}]), dict(reviewed=True, assets={"3": {"a": "1"}}),
                    dict(reviewed=True, investment_capital={"19": {"a": "1"}}), dict(reviewed=True, payments={"18": "1"}),
                    dict(reviewed=True, assets={"1": {"a": "3000000000", "b": "3000000000"}})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_ct3(**{**k, **bad})

    def test_ct3s(self):
        r = compute_ct3s(receipts=REC, federal={"1": "-500"}, schedule_m2={"14": {"a": "1000", "d": "-5"}, "15": {"a": "300"}, "17": {"a": "100"}, "20": {"a": "200"}},
                         balance_sheet={"12": {"a": "7", "b": "8"}}, optional_installment="75", s_payments={"33": "400"}, s_penalties={"41": "3"},
                         credit_to_next_period="10", reviewed=True)
        self.assertEqual((r["22"], r["23"], r["31"], r["39"], r["45"], r["47"], r["49"]), (750000, 300, 375, 0, 378, 22, 12))
        self.assertEqual((r["1"], r["m19a"], r["m21a"], r["m21d"], r["b12b"]), (-500, 1200, 1000, -5, 8))
        fee = lambda a, kind="general", m=12: compute_ct3s(s_kind=kind, months=m, receipts={"1": {"a": a, "b": a}}, reviewed=True)["23"]
        self.assertEqual([fee(a) for a in ("100000", "250000", "500000", "1000000", "5000000", "25000000", "25000001")], [25, 50, 175, 300, 1000, 3000, 4500])
        self.assertEqual((fee("25000001", "manufacturer or emerging technology"), fee("600000", m=6)), (3375, 500))
        r = compute_ct3s(receipts=REC, recaptured_credits="100", mortgage_recording_credit="60", reviewed=True)
        self.assertEqual((r["27"], r["46"]), (340, 340))

    def test_ct3s_refusals(self):
        k = dict(receipts=REC, reviewed=True)
        for bad in (dict(reviewed=False), dict(s_kind="x"), dict(mortgage_recording_credit="1"), dict(extension_installment="1", optional_installment="1"),
                    dict(credit_to_next_period="1"), dict(federal={"11": "1"}), dict(schedule_m2={"15": {"b": "1"}}), dict(balance_sheet={"14": {"a": "1"}}),
                    dict(s_payments={"38": "1"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_ct3s(**{**k, **bad})

    def test_filing_fee(self):
        f = lambda v, o="LLC or LLP": filing_fee(owner=o, income={"w1": v}, reviewed=True)["5"]
        self.assertEqual([f(v) for v in ("0", "100000", "100001", "500000", "1000000", "1000001", "25000001")], [25, 25, 50, 175, 500, 1500, 4500])
        self.assertEqual([f(v, "regular partnership") for v in ("999999", "1000000", "1000001", "5000001")], [0, 500, 1500, 3000])
        self.assertEqual(filing_fee(owner="disregarded LLC", reviewed=True), {"7": 25, "8": 25})
        for bad in (dict(), dict(reviewed=True, owner="x"), dict(reviewed=True, owner="disregarded LLC", income={"w1": "1"}), dict(reviewed=True, income={"w15": "1"})):
            with self.assertRaises(ValueError):
                filing_fee(**bad)
