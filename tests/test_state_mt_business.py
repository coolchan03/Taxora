"""Hand-worked cases for Montana Forms CIT and PTE (synthetic amounts; the composite examples are the booklet's)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_mt_business import compute_mt_cit, compute_mt_pte

get = lambda r, *k: [r[x] for x in k]
ds = lambda *v: [D(str(x)) for x in v]
E = lambda everywhere=0, montana=0: {"everywhere": str(everywhere), "montana": str(montana)}
FACTOR = {"1a": E(800000), "1b": E(0, 200000), "1f": E(0, 50000), "3": E(200000, 10000)}      # 260,000 / 1,000,000 = 26%


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_mt_cit, compute_mt_pte):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_cit_multistate(self):
        r = compute_mt_cit(lines_cit={"1": "500000", "2a": "20000", "2b": "5000", "3a": "15000", "3b": "10000", "6": "4000", "12a": "100", "12c": "5000", "12g": "50", "17": "9", "19a": "50", "19b": "3"},
                           receipts={**FACTOR, "10": E(0), "11": E(0)}, losses=[{"period": "2018", "loss": "40000", "elsewhere": "30000"}, {"period": "2024", "loss": "14000"}], oldest_loss_expires=True,
                           credits_c={"4": {"earned": "200", "available": "700", "applied": "500"}, "8": {"available": "90"}, "20": {"earned": "750", "available": "750", "applied": "750"}}, recapture={"22": "40"}, reviewed=True)
        # 500,000 x 26% = 130,000 + 4,000 - 24,000 = 110,000 x 6.75% = 7,425
        self.assertEqual(get(r, "2", "3", "4", "5_percent", "5", "7", "8", "9", "10"), ds(25000, 25000, 500000, 26, 130000, 134000, 24000, 110000, 7425))
        self.assertEqual(get(r["schedule_nol"], "5a", "5b", "5c", "5d", "6c", "6d", "12", "18"), ds(-40000, 30000, 10000, 0, 14000, 0, 24000, 24000))
        self.assertEqual(get(r["schedule_c"], "19_available", "19_applied", "25", "26_applied"), ds(790, 500, 40, 1210))
        self.assertEqual(get(r, "12", "13", "14", "16", "20a", "20b"), ds(5050, 1210, 1165, 1165, 1227, 0))
        r = compute_mt_cit(lines_cit={"1": "100"}, receipts={"1a": E(1000), "1b": E(0, 300), "10": E(100, 50)}, reviewed=True)
        self.assertEqual(get(r["schedule_k"], "10_montana", "total_everywhere", "total_montana", "factor"), ds(-50, 900, 250, "27.7778"))

    def test_cit_losses(self):
        rows = [{"period": "2023", "loss": "1000"}, {"period": "2024", "loss": "600"}]
        r = compute_mt_cit(lines_cit={"1": "1200", "12c": "100", "15": "20"}, losses=rows, reviewed=True)
        self.assertEqual(get(r["schedule_nol"], "5d", "5e", "6c", "6d"), ds(0, 0, 200, -400))
        self.assertEqual(get(r, "9", "10", "14", "16", "20a", "20b"), ds(0, 50, -50, -30, 0, 30))
        r = compute_mt_cit(lines_cit={"1": "-10"}, losses=rows, reviewed=True)
        self.assertEqual(get(r, "8", "9", "10"), ds(0, -10, 50))
        self.assertEqual(r["schedule_nol"]["5e"], -1000)
        r = compute_mt_cit(lines_cit={"1": "900000"}, carrybacks=[{"period": "2026", "loss": "600000"}], reviewed=True)
        self.assertEqual(get(r["schedule_nol"], "13c", "13d", "16", "18"), ds(500000, -100000, 500000, 500000))
        self.assertEqual(r["10"], 27000)

    def test_cit_waters_edge_and_alternative(self):
        r = compute_mt_cit(lines_cit={"1": "100000"}, waters_edge=True, waters_edge_80_20={"1": "50000", "2": "200000", "4": "42000", "6": "500", "8": "1000"}, reviewed=True)
        # 25% x 42,000 = 10,500; 50,000 - 11,000 = 39,000 + 1,000 = 40,000 x 20% = 8,000
        self.assertEqual(get(r["schedule_we"], "3", "5", "7", "9", "10"), ds(25, 10500, 39000, 40000, 8000))
        self.assertEqual(get(r, "2f", "9", "10"), ds(8000, 108000, 7560))
        self.assertEqual(compute_mt_cit(alternative_tax=True, alternative_receipts="8000", reviewed=True)["10"], 40)

    def test_pte_booklet_examples(self):
        # Montana source income 25% of the federal income: ratio 0.250000
        r = compute_mt_pte(lines_pte={"1": "400000"}, activity="multistate", receipts_pte={"1a": E(400), "1b": E(0, 100)},
                           composite_owners=[{"owner": "Y", "share": "100000"}, {"owner": "Z", "share": "50000", "services": "16000"}, {"owner": "Q", "share": "1"}], reviewed=True)
        self.assertEqual(get(r["schedule_iv"], "q4", "1_f", "1_g", "1_h", "2_f", "2_g", "2_h", "3_f", "3_h", "12"), ds("0.25", 84250, 4718, 1179, 18250, 858, 214, 0, 0, 1393))
        self.assertEqual(get(r, "18_percent", "18", "28", "43"), ds(25, 100000, 1393, 1393))

    def test_pte_ptet(self):
        r = compute_mt_pte(lines_pte={"1": "300000", "3a": "9000", "3b": "4000", "4a": "20000", "13a": "10000", "13b": "5000"}, activity="multistate", receipts_pte=FACTOR,
                           other_income={"1": {"k1": "40000", "mt_k1": "30000"}, "4a": {"own": "20000", "mt_own": "20000"}, "2": {"de": "-1000", "mt_de": "-1000"}}, additions=[{"code": "ab", "a": "10000", "c": "500"}],
                           montana_additions=[{"code": "AB", "a": "2600", "c": "400"}], subtractions=[{"code": "SA", "a": "1000"}], montana_subtractions=[{"code": "SA", "a": "260", "b": "100"}],
                           ptet_owners=[{"owner": "A", "share": "60000"}, {"owner": "B", "share": "53200"}, {"owner": "C", "share": "-10"}], payments_received=[{"payer": "L", "a": "100", "b": "200", "c": "1000"}],
                           flow_through={"1a": "80", "1c": "20", "3": "20", "6": "10"}, schedule_ii={"3": "750"}, lines_pte_tax={"21": "5000", "22": "100", "32": "90", "36": "10", "41": "1"}, reviewed=True)
        # 325,000 - 15,000 = 310,000; + 10,000 - (1,000 + 40,000 - 1,000 + 20,000) = 260,000 x 26% = 67,600
        self.assertEqual(get(r, "3", "12", "14", "15", "16", "17", "18"), ds(5000, 325000, 310000, 10000, 60000, 260000, 67600))
        self.assertEqual(get(r, "19a", "19b", "19c", "20"), ds(30400, -1000, 19900, 116900))
        self.assertEqual(get(r["apportionable"], "1_e", "1_g", "13_a", "14_e", "14_g"), ds(260000, 67600, 5000, 251000, 65260))
        self.assertEqual(get(r["montana_source"], "1_e", "14_a", "14_e"), ds(97600, 30000, 114260))
        # 114,260 + 2,600 + 400 - 260 - 100 = 116,900
        self.assertEqual(get(r["adjustments"], "1_1_code", "1_e", "3_e", "4_e"), ["code:AB", D(10500), D(3000), D(360)])
        self.assertEqual(get(r["flow_through"], "r2_a", "r5_c", "r4_c", "r7_c", "r8_a", "r12_a", "r12_c"), ds(80, 40, 0, 30, 1000, 1240, 30))
        # 3,540 + 3,139 = 6,679 - 5,100 - 1,240 = 339; withholding 90 - 30 = 60; + 10 + 1
        self.assertEqual(get(r, "24", "25", "26", "27", "30", "34", "35", "37", "43", "44", "47"), ds(113190, 6679, 1240, 339, 339, 30, 60, 409, 410, 410, 0))

    def test_pte_small(self):
        r = compute_mt_pte(lines_pte={"1": "1000"}, payments_received=[{"payer": "L", "c": "100"}], flow_through={"1b": "50", "1c": "50", "10": "20"}, lines_pte_tax={"39": "5", "38": "2", "46": "3"}, reviewed=True)
        self.assertEqual(get(r["flow_through"], "r9_b", "r11_c", "r12_b", "r12_c"), ds(50, 30, 50, 30))
        self.assertEqual(get(r, "20", "43", "45", "47"), ds(1000, -83, 83, 80))
        self.assertEqual(compute_mt_pte(lines_pte={"1": "1000"}, activity="none", reviewed=True)["20"], 0)

    def test_refusals(self):
        cit = (dict(reviewed=False), dict(more_corporations=True), dict(waters_edge_80_20={"1": "1"}), dict(lines_cit={"3e": "1"}), dict(lines_cit={"6": "1"}), dict(lines_cit={"15": "1"}), dict(receipts={"1a": E(1, 1)}),
               dict(receipts={"1b": E(1)}), dict(receipts={"2": E(1, 2)}), dict(receipts={"x": E(1)}), dict(receipts={"2": E(5), "10": E(0, 1)}), dict(losses=[{"loss": "1"}] * 8), dict(losses=[{"loss": "1", "elsewhere": "2"}]),
               dict(alternative_tax=True), dict(alternative_tax=True, alternative_receipts="100001"), dict(alternative_receipts="1"), dict(credits_c={"1": {"earned": "1", "available": "1"}}), dict(credits_c={"2": {"applied": "1"}}),
               dict(credits_c={"2": {"available": "51", "applied": "51"}}), dict(credits_c={"99": {}}))
        pte = (dict(reviewed=False), dict(activity="x"), dict(activity="multistate"), dict(receipts_pte=FACTOR), dict(other_income={"99": {}}), dict(additions=[{"a": "1"}]), dict(additions=[{"code": "AB", "a": "100"}]),
               dict(additions=[{"code": "AB"}] * 7), dict(payments_received=[{"a": "1"}]), dict(payments_received=[{"a": "1"}] * 5), dict(payments_received=[{"a": "1"}], flow_through={"1a": "100"}),
               dict(payments_received=[{"a": "1"}], flow_through={"1c": "100", "3": "2"}), dict(composite_owners=[{"share": "1"}]), dict(composite_owners=[{}] * 11), dict(lines_pte_tax={"46": "1"}))
        for f, cases in ((compute_mt_cit, cit), (compute_mt_pte, pte)):
            for bad in cases:
                with self.assertRaises(ValueError, msg=str(bad)):
                    f(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
