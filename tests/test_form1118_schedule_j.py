"""Schedule J (Form 1118) (taxora/form1118_schedule_j.py), checked against Examples 1-3 of the
Instructions for Schedule J (Form 1118) (Rev. Dec. 2020)."""
import unittest
from decimal import Decimal as D

from taxora.form1118_schedule_j import schedule_j


class ScheduleJTests(unittest.TestCase):
    def test_example_1_loss_allocation(self):
        # GEN loss 2,000; PAS 4,000 and treaty-resourced (OTHER) 1,000: 1,600 and 400 allocated; line 3:
        # GEN 0, PAS 2,400, OTHER 600. U.S. source income 10,000 (line 8c 13,000).
        r = schedule_j(line1={"GEN": "-2000", "PAS": "4000", "OTHER": "1000"}, line8c="13000", reviewed=True)
        self.assertEqual((r["2"]["GEN"]["GEN"], r["2"]["GEN"]["PAS"], r["2"]["GEN"]["OTHER"]),
                         (D("2000.00"), D("-1600.00"), D("-400.00")))
        self.assertEqual((r["3"]["GEN"], r["3"]["PAS"], r["3"]["OTHER"]), (D("0.00"), D("2400.00"), D("600.00")))
        self.assertEqual(r["part2"], {"GEN": {"PAS": D("1600.00"), "OTHER": D("400.00")}})

    def test_example_2_ofl_recapture(self):
        # Line 6: GEN 1,000, PAS 400; OFL balances GEN 600, PAS 800: maxima 600 and 400 (sum 1,000); 50% of
        # 1,400 = 700; 420 and 280 recaptured; ending balances 180 and 520.
        r = schedule_j(line1={"GEN": "1000", "PAS": "400"}, line8c="5000",
                       ofl_balances={"GEN": "600", "PAS": "800"}, reviewed=True)
        self.assertEqual((r["7"]["GEN"], r["7"]["PAS"], r["7"]["vi"]), (D("-420.00"), D("-280.00"), D("700.00")))
        self.assertEqual((r["part3"]["GEN"]["5"], r["part3"]["PAS"]["5"]), (D("180.00"), D("520.00")))
        self.assertEqual((r["11"]["GEN"], r["11"]["PAS"]), (D("580.00"), D("120.00")))

    def test_example_3_recharacterization(self):
        # Later year: GEN income 1,500 against Part II balances GEN->PAS 1,600 and GEN->OTHER 400: 1,200 to
        # PAS and 300 to OTHER; balances left 400 and 100.
        r = schedule_j(line1={"GEN": "1500"}, line8c="1500", reviewed=True,
                       recharacterization_balances={"GEN": {"PAS": "1600", "OTHER": "400"}})
        self.assertEqual(r["9"]["GEN"], {"951A": D("0.00"), "FB": D("0.00"), "PAS": D("1200.00"),
                                         "GEN": D("-1500.00"), "OTHER": D("300.00")})
        self.assertEqual(r["part2"], {"GEN": {"PAS": D("400.00"), "OTHER": D("100.00")}})
        self.assertEqual((r["11"]["GEN"], r["11"]["PAS"], r["11"]["OTHER"]),
                         (D("0.00"), D("1200.00"), D("300.00")))

    def test_ofl_odl_creation_and_odl_recapture(self):
        # GEN loss 3,000 with no other category income and U.S. income 2,000: OFL 2,000, NOL 1,000.
        r = schedule_j(line1={"GEN": "-3000"}, line8c="-1000", reviewed=True)
        self.assertEqual((r["4"]["GEN"], r["4"]["vi"], r["nol_from_foreign_losses"], r["part3"]["GEN"]["5"]),
                         (D("2000.00"), D("-2000.00"), D("1000.00"), D("2000.00")))
        # A U.S. loss of 1,000 against PAS income 4,000: ODL 1,000 to PAS.
        r = schedule_j(line1={"PAS": "4000"}, line8c="3000", reviewed=True)
        self.assertEqual((r["5"]["PAS"], r["5"]["vi"], r["part4"]["PAS"]["6"]),
                         (D("-1000.00"), D("1000.00"), D("1000.00")))
        # ODL balance 5,000 in PAS, U.S. income 4,000: recapture 50% = 2,000 moved to PAS.
        r = schedule_j(line1={"PAS": "1000"}, line8c="5000", odl_balances={"PAS": "5000"}, reviewed=True)
        self.assertEqual((r["10"]["PAS"], r["10"]["vi"], r["11"]["PAS"], r["part4"]["PAS"]["6"]),
                         (D("2000.00"), D("-2000.00"), D("3000.00"), D("3000.00")))

    def test_audit_cases(self):
        # Losses above income with two of each: every income category ends at exactly zero.
        r = schedule_j(line1={"PAS": "982.59", "GEN": "4216.24", "FB": "-981.27", "951A": "-2852.29",
                              "OTHER": "-2021.55"}, line8c="100000", reviewed=True)
        self.assertEqual((r["3"]["PAS"], r["3"]["GEN"], r["4"]["PAS"], r["4"]["GEN"]),
                         (D("0.00"), D("0.00"), D("0.00"), D("0.00")))
        self.assertEqual(sum(r["3"].values()), D("982.59") + D("4216.24") - D("981.27") - D("2852.29") - D("2021.55"))
        # ODL limit is 50% of line 6 column (vi) (8,000 -> 4,000), before this year's OFL recapture.
        r = schedule_j(line1={"PAS": "1000", "GEN": "1000"}, line8c="10000", ofl_balances={"GEN": "10000"},
                       odl_balances={"PAS": "100000"}, reviewed=True)
        self.assertEqual(r["10"]["vi"], D("-4000.00"))
        # Recapture can't take an account below zero after other reductions.
        r = schedule_j(line1={"PAS": "10000"}, line8c="29000", odl_balances={"PAS": "5000"},
                       odl_other_reductions={"PAS": "4000"}, reviewed=True)
        self.assertEqual((r["10"]["PAS"], r["part4"]["PAS"]["6"]), (D("1000.00"), D("0.00")))
        r = schedule_j(line1={"PAS": "10000"}, line8c="10000", ofl_balances={"PAS": "5000"},
                       ofl_other_reductions={"PAS": "4000"}, reviewed=True)
        self.assertEqual((r["7"]["PAS"], r["part3"]["PAS"]["5"]), (D("-1000.00"), D("0.00")))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            schedule_j(line1={"XYZ": "1"}, line8c="1", reviewed=True)
        with self.assertRaises(ValueError):
            schedule_j(line1={"PAS": "1"}, line8c="1", elections={"ofl": "more"}, reviewed=True)
