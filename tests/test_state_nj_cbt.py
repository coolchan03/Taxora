import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_nj_cbt import compute_cbt100, compute_cbt100s

J = {"1": "300000", "7": "1000000"}
C = dict(receipts=J, reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_cbt100, compute_cbt100s):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NjCbtTests(unittest.TestCase):
    def test_c_corporation(self):
        r = compute_cbt100(**C, income={"1a": "1000000", "4": "20000", "10": "5000", "12": "100000", "26": "225000"},
                           goods={"1": "50000", "2": "300000", "7": "40000"}, changes={"4": "8000", "15": "3000"},
                           dividends={"1": "20000", "4": "10000", "5": "6000"}, payments="8000", penalty_interest="20")
        # 1,000,000 - 310,000 + 25,000 = 715,000 - 325,000 = 390,000; exclusion 10,000 + 3,000 - 1,000 = 12,000
        self.assertEqual((r["a_11"], r["a_28"], r["r_9"], r["b_17"]), (715000, 390000, 12000, 383000))
        # x .3 = 114,900 x 9% = 10,341
        self.assertEqual((r["j_8"], r["1"], r["2a"], r["2b"], r["9"], r["11"], r["13"]), (D(".3"), 114900, 10341, 1000, 10341, 2341, 2361))

    def test_rates_and_minimum(self):
        f = lambda v, **k: compute_cbt100(receipts={"1": "1", "7": "1"}, nonoperational_income=v, reviewed=True, **k)
        self.assertEqual([f(v)["2a"] for v in ("50000", "50001", "100000", "100001")], [3250, 3750, 7500, 9000])
        self.assertEqual((f("24996", months=6)["2a"], f("24997", months=6)["2a"]), (1625, 1875))
        g = lambda v, f=compute_cbt100, **k: f(receipts={"1": v, "7": "2000000"}, reviewed=True, **k)["2b"]
        self.assertEqual([g(v) for v in ("99999", "100000", "250000", "500000", "1000000")], [500, 750, 1000, 1500, 2000])
        self.assertEqual([g(v, compute_cbt100s) for v in ("99999", "100000", "250000", "500000", "1000000")], [375, 562, 750, 1125, 1500])
        self.assertEqual((g("0", large_group=True), g("0", compute_cbt100s, large_group=True)), (2000, 2000))

    def test_transit_fee_and_kinds(self):
        k = dict(receipts={"1": "1", "7": "1"}, reviewed=True)
        r = compute_cbt100(**k, income={"10": "20000000"})
        self.assertEqual((r["2a"], r["5"], r["6"]), (1800000, 500000, 2300000))
        self.assertEqual(compute_cbt100(**k, income={"10": "20000000"}, public_utility=True)["5"], 0)
        self.assertEqual(compute_cbt100(**k, income={"10": "10000000"})["5"], 0)
        self.assertEqual((compute_cbt100(**k, income={"10": "1000000"}, kind="investment company")["1"],
                          compute_cbt100(**k, income={"10": "1000000"}, kind="real estate investment trust")["1"]), (400000, 40000))

    def test_losses(self):
        r = compute_cbt100(receipts={"1": "1", "7": "1"}, income={"10": "100000"}, losses={"a1": "15000", "a3": "5000", "b2": "90000", "b11": "80000"}, reviewed=True)
        # 10,000 older; 90,000 left: 10,000 in full + min(80,000, 80% of 80,000)
        self.assertEqual((r["l_a7"], r["l_b13"], r["l_b15"], r["b_20"], r["1"]), (10000, 64000, 74000, 84000, 16000))

    def test_payments_and_credits(self):
        r = compute_cbt100(**C, half_payment=True, payments="2500", credit_to_2026="400")
        self.assertEqual((r["6"], r["7"], r["9"], r["14"], r["15"]), (1000, 500, 1500, 1000, 600))
        r = compute_cbt100(**C, nonoperational_income="200000", credits="17000")
        self.assertEqual(r["4"], 1000)
        self.assertEqual(compute_cbt100(**C, credits="1000", credits_below_minimum=True)["4"], 0)

    def test_s_corporation(self):
        r = compute_cbt100s(**C, s_income={"1a": "500000", "2": "100000", "8": "150000", "14a": "20000", "14b": "5000", "22a": "30000", "22b": "10000", "23a": "2000",
                                           "26": "7000", "30": "1000"},
                            s_changes={"34": "4000", "38b": "-1000"}, federally_taxed_income="100000", nonoperational_income="25000", nonconsenting_income="10000",
                            entity_tax_credit="75", professional_fees="150", payments="1000", schedule_k={"2a": "20000", "2c": "2000", "4b": "4000", "6c": "7000", "1a": "5000", "5": "300"})
        self.assertEqual((r["a_21"], r["a_29"], r["a_31"], r["a_39"], r["a_43"]), (235000, 250000, 249000, 252000, 75600))
        # 30,000 at 7.5% because 30,000 + 25,000 is over 50,000
        self.assertEqual((r["1"], r["2a"], r["4"], r["7"], r["9"], r["11a"], r["11c"], r["13"]), (30000, 2250, 2250, 2400, 1400, 1075, 1000, 2400))
        self.assertEqual((r["k_3"], r["k_8"], r["k3_2"], r["k3_4"], r["k3_6"], r["k3_7"], r["k3_8"], r["k3_9"]), (257000, 254000, 249000, 74700, 75000, 2250, 72750, 179000))
        r = compute_cbt100s(**C, entities=3, qsss_minimum_tax="2250", half_payment=True, payments="5000")
        self.assertEqual((r["2b"], r["5a"], r["5b"], r["14"]), (2250, 4500, 1125, 1625))

    def test_refusals(self):
        for f, bad in ((compute_cbt100, dict(reviewed=False)), (compute_cbt100, dict(kind="x")), (compute_cbt100, dict(months=0)), (compute_cbt100, dict(receipts={})),
                       (compute_cbt100, dict(receipts={"1": "2", "7": "1"})), (compute_cbt100, dict(income={"3": "1"})), (compute_cbt100, dict(income={"2": "1"}, goods={"2": "3"})),
                       (compute_cbt100, dict(losses={"a1": "1"})), (compute_cbt100, dict(dividends={"1": "1", "4": "2"})), (compute_cbt100, dict(credits="1")),
                       (compute_cbt100, dict(nonoperational_income="50000", half_payment=True)), (compute_cbt100, dict(payments="1010", penalty_interest="20")),
                       (compute_cbt100, dict(credit_to_2026="1")), (compute_cbt100, dict(income={"10": "9"}, losses={"b2": "1", "b11": "2"})),
                       (compute_cbt100s, dict(reviewed=False)), (compute_cbt100s, dict(entities=2)), (compute_cbt100s, dict(qsss_minimum_tax="5")),
                       (compute_cbt100s, dict(loss_deduction="1")), (compute_cbt100s, dict(s_changes={"42": "1"})), (compute_cbt100s, dict(s_income={"30": "1"})),
                       (compute_cbt100s, dict(entity_tax_credit="1")), (compute_cbt100s, dict(schedule_k={"8": "1"})),
                       (compute_cbt100s, dict(federally_taxed_income="900000", half_payment=True))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{**C, **bad})
