"""Delaware 2025 PIT-NON, PIT-RES filing status 4, PIT-RSA, PIT-NSA, PIT-RSS. Figures worked by hand from the form lines and rate schedule."""
import unittest
from decimal import Decimal

from taxora.state_de_schedules import (compute_other_state_credit, compute_pit_non, compute_pit_nsa, compute_pit_rsa, compute_pit_rss,
                                       compute_pitres_combined)
from test_state_mo_schedules import keys


class DelawareSchedules(unittest.TestCase):
    def test_nonresident(self):
        # 80,000 - 3,250 = 76,750: 2,943.50 + 16,750 x 6.6% = 4,049; half is Delaware source: 2,024.50.
        r = keys(compute_pit_non, filing_status="1", line_1a="80000", line_1b="40000", exemptions=1, line_49="2100", line_58="30")
        self.assertEqual((r["30a"], r["30b"], r["42"], r["43x"], r["43"], r["44a"], r["48"]), (40000, 80000, 76750, 4049, 2025, 55, 1970))
        self.assertEqual((r["56"], r["60"], r["61"]), (130, 0, 100))
        # The instruction example: 5,000 / 12,000 = 0.4167.
        self.assertEqual(keys(compute_pit_non, filing_status="1", line_1a="12000", line_1b="5000")["decimal"], Decimal("0.4167"))
        self.assertEqual(keys(compute_pit_non, filing_status="1", line_1a="100", line_1b="500")["decimal"], 1)
        r = keys(compute_pit_non, filing_status="2", line_1a="50000", line_1b="50000", itemize=True, line_31="9000", line_36="1000", age_60_boxes=2)
        self.assertEqual((r["39"], r["42"], r["44b"]), (8000, 42000, 220))
        r = keys(compute_pit_non, filing_status="2", line_1a="50000", line_16a="1000", line_18a="200", line_22a="300", age_65_or_blind_boxes=2)
        self.assertEqual((r["17a"], r["21a"], r["28a"], r["41"], r["43"]), (49000, 49200, 48900, 11500, 0))

    def test_nonresident_refusals(self):
        for kw, words in ((dict(filing_status="4"), "status must be"), (dict(claimed_as_dependent=True, exemptions=1), "no personal credit"),
                          (dict(itemize=True, age_65_or_blind_boxes=1), "not allowed with itemized"), (dict(line_29a="2001"), "line 29"),
                          (dict(line_58="1"), "line 58")):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                keys(compute_pit_non, **{"filing_status": "1", **kw})

    def test_combined_separate(self):
        r = keys(compute_pitres_combined, line_1s="40000", line_1y="70000", line_35s="2000", line_35y="3000")
        self.assertEqual((r["24s"], r["24y"], r["33s"], r["33y"]), (1655, 3389, 1545, 3279))
        self.assertEqual((r["42s"], r["41y"], r["46"], r["47"]), (455, 279, 0, 176))
        r = keys(compute_pitres_combined, line_1s="40000", line_1y="70000", itemize=True, line_13s="5000", line_13y="6000", line_45="7")
        self.assertEqual((r["22s"], r["22y"], r["46"]), (5000, 6000, r["41s"] + r["41y"] + 7))
        with self.assertRaisesRegex(ValueError, "line 21"):
            keys(compute_pitres_combined, itemize=True, your_age_65_or_blind_boxes=1)
        with self.assertRaisesRegex(ValueError, "line 44"):
            keys(compute_pitres_combined, line_44="1")

    def test_schedule_a(self):
        r = keys(compute_pit_rsa, line_1="9000", line_2="100000", line_5a="30000", line_5c="15000", line_8a="7000", line_11="400", line_17bs="20000",
                 filing_status_4=True)
        self.assertEqual((r["4"], r["5f"], r["17a"], r["17by"]), (1500, 40000, 48900, 28900))
        # 540,000: 40,000 - 30% x 40,000 = 28,000; 700,000 stops at 10,000.
        self.assertEqual(keys(compute_pit_nsa, line_2="540000", line_5c="50000")["17"], 28000)
        self.assertEqual(keys(compute_pit_nsa, line_2="700000", line_5c="50000")["17"], 10000)
        self.assertEqual(keys(compute_pit_nsa, line_2="100000", line_5c="50000", married_filing_separately=True)["17"], 20000)
        for f, kw, words in ((compute_pit_nsa, dict(line_5a="1", line_5b="1"), "not both"), (compute_pit_rsa, dict(line_17bs="1"), "only for filing status 4"),
                             (compute_pit_rsa, dict(line_17bs="1", filing_status_4=True), "more than the total")):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                keys(f, **kw)

    def test_credits(self):
        r = keys(compute_pit_rss, line_1s="10", line_2s="5", line_1y="7", line_12="100", line_13="4000")
        self.assertEqual((r["6s"], r["6y"], r["14"], r["15"], r["16"]), (15, 7, 180, 800, 180))
        self.assertEqual(keys(compute_pit_rss, line_12="500", line_13="4000")["17"], 500)
        self.assertEqual(keys(compute_pit_rss, line_12="900", line_13="4000")["17"], 800)
        r = keys(compute_other_state_credit, line_1="20000", line_2="80000", line_5="4000", line_6="900")
        self.assertEqual((r["8"], r["11"]), (1000, 900))
        r = keys(compute_other_state_credit, line_1="20000", line_2="80000", line_3="5000", line_4="20000", line_5="4000", line_6="900", part_year_resident=True)
        self.assertEqual(r["11"], 225)
        with self.assertRaisesRegex(ValueError, "part-year"):
            keys(compute_other_state_credit, line_3="1")


if __name__ == "__main__":
    unittest.main()
