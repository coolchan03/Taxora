"""2025 Schedule D (Form 1040) lines 1a-22 and the line 18/19 worksheets, hand-checked.

Sources: 2025 Instructions for Schedule D (i1040sd--2025.pdf, sha256 650643a6...): line 21
(page 14), 28% Rate Gain Worksheet (page 11), Unrecaptured Section 1250 Gain Worksheet (page 12),
Capital Loss Carryover Worksheet (page 10).
"""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.schedule_d_1040 import schedule_d


def row(box, proceeds, cost, adjustment="0", code="", **kw):
    return dict(box=box, description="synthetic", proceeds=proceeds, cost=cost, adjustment=adjustment,
                code=code, reviewed=True, **kw)


class ScheduleD(unittest.TestCase):
    def test_collectibles_and_reported_1250(self):
        # 1b -2,000 = line 7; 8b 30,000 + 10,000 collectibles = 40,000; 13 1,500; 14 (4,000);
        # 15 37,500; 16 35,500. 28%: 1 10,000; 5 (4,000); 6 (2,000); 7 4,000 = line 18.
        # 1250: 11 3,000; 13 3,000; 14 10,000; 15 (2,000); 16 (4,000); 17 0; 18 3,000 = line 19.
        d = schedule_d(filing_status="single",
                       rows=[row("A", "10000", "12000"), row("D", "50000", "20000"),
                             row("D", "15000", "5000", collectible=True)],
                       line13="1500", carryover={"line6": "0", "line14": "4000"},
                       section_1250={"reported_other": "3000"})
        l = d["lines"]
        self.assertEqual((l["7"], l["8b"], l["15"], l["16"], l["18"], l["19"]),
                         ("-2000.00", "40000.00", "37500.00", "35500.00", "4000.00", "3000.00"))
        self.assertEqual(d["worksheets"]["28_rate_gain"]["7"], "4000.00")
        self.assertEqual(d["worksheets"]["unrecaptured_1250"]["17"], "0.00")
        self.assertEqual(d["questions"], {"17": "yes", "20": "no"})
        self.assertEqual(d["1040_line_candidates"], {"7a": "35500.00"})
        self.assertEqual(d["line16_method"], "schedule_d_tax_worksheet")
        self.assertEqual(d["capital_inputs"]["schedule_d_19"], "3000.00")

    def test_loss_limited_on_line_21(self):
        # MFS: 7 (5,000); 15 (1,000); 16 (6,000); 21 = smaller of 6,000 or 1,500 -> (1,500).
        d = schedule_d(filing_status="mfs", rows=[row("A", "1000", "6000"), row("D", "1000", "2000")])
        self.assertEqual(d["lines"]["21"], "-1500.00")
        self.assertEqual(d["1040_line_candidates"]["7a"], "-1500.00")
        self.assertEqual(d["questions"], {"22": "no"})
        d = schedule_d(filing_status="single", rows=[row("A", "1000", "3500")], qualified_dividends="10")
        self.assertEqual((d["lines"]["21"], d["questions"]["22"]), ("-2500.00", "yes"))

    def test_carryover_from_2024_worksheet(self):
        # 2024: line 15 (1,000), line 21 3,000, Schedule D 7 (5,000), 15 (2,000).
        # Worksheet: 3 2,000; 4 2,000; 5 5,000; 7 2,000; 8 3,000 -> line 6; 9 2,000; 13 2,000 -> line 14.
        # 2025: 8b 10,000; 15 = 10,000 - 2,000 = 8,000; 7 (3,000); 16 5,000; 28% line 7 = 0.
        d = schedule_d(filing_status="single", rows=[row("D", "30000", "20000")],
                       prior_year={"f1040_line15": "-1000", "line21_loss": "3000", "sd_line7": "-5000",
                                   "sd_line15": "-2000"})
        self.assertEqual(d["carryover_used"], {"line6": "3000.00", "line14": "2000.00"})
        l = d["lines"]
        self.assertEqual((l["6"], l["7"], l["14"], l["15"], l["16"], l["18"], l["19"]),
                         ("-3000.00", "-3000.00", "-2000.00", "8000.00", "5000.00", "0.00", "0.00"))
        self.assertEqual(d["questions"]["20"], "yes")
        self.assertEqual(d["line16_method"], "qdcgt_worksheet")

    def test_form_4797_section_1250(self):
        # Form 4797 line 7 gain 60,000 on line 11; property line 22 50,000, line 24 80,000, 26g 0.
        # 1250 worksheet: 1 50,000; 3 50,000; 6 50,000; 7 50,000; 8 20,000; 9 30,000; 18 30,000.
        d = schedule_d(filing_status="mfj", line11="60000",
                       section_1250={"properties": [{"line22": "50000", "line24": "80000", "line26g": "0"}],
                                     "form4797_line7": "60000", "form4797_line8": "20000"})
        w = d["worksheets"]["unrecaptured_1250"]
        self.assertEqual((w["3"], w["7"], w["9"], w["18"]), ("50000.00", "50000.00", "30000.00", "30000.00"))
        self.assertEqual(d["lines"]["19"], "30000.00")

    def test_section_1202_exclusion_shares(self):
        # 50% exclusion of 80,000 gain: column (g) (40,000); 28% line 2 = 40,000.
        # 60% exclusion: (48,000) -> 2/3 = 32,000. 75%: (60,000) -> 1/3 = 20,000. 100%: none.
        for pct, adj, want in ((50, "-40000", "40000.00"), (60, "-48000", "32000.00"),
                               (75, "-60000", "20000.00"), (100, "-80000", "0.00")):
            d = schedule_d(filing_status="single",
                           rows=[row("D", "100000", "20000", adj, "Q", section_1202_exclusion_pct=pct),
                                 row("D", "5000", "1000")])
            self.assertEqual(d["worksheets"]["28_rate_gain"]["2"], want, pct)

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):   # collectible held one year or less
            schedule_d(filing_status="single", rows=[row("A", "100", "50", collectible=True)])
        with self.assertRaises(WorkpaperError):   # 1250 inputs with a net loss
            schedule_d(filing_status="single", rows=[row("D", "100", "500")],
                       section_1250={"reported_other": "10"})
        with self.assertRaises(WorkpaperError):   # both carryover forms
            schedule_d(filing_status="single", carryover={"line6": "0", "line14": "0"},
                       prior_year={"f1040_line15": "0", "line21_loss": "0", "sd_line7": "0", "sd_line15": "0"})
        with self.assertRaises(WorkpaperError):   # 1202 exclusion without code Q
            schedule_d(filing_status="single", rows=[row("D", "100", "10", "-45", "X", section_1202_exclusion_pct=50)])
        with self.assertRaises(WorkpaperError):   # line 19 more than the net gain
            schedule_d(filing_status="single", rows=[row("D", "1000", "900")],
                       section_1250={"reported_other": "500"})


if __name__ == "__main__":
    unittest.main()
