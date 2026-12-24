"""Form 706 Schedule U (taxora/form706_schedule_u.py). Synthetic values, hand-checked.
Source: f706su--2025.pdf and the Schedule U instructions in i706--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form706_schedule_u import schedule_u


def run(**kw):
    a = dict(line2_family_owned_3_years=True, line4="2000000.00", line5="0", line7="0",
             line10="0", line15="0", line16="0", reviewed=True)
    a.update(kw)
    return schedule_u(**a)


class ScheduleUTests(unittest.TestCase):
    def test_easement_at_least_30_percent_gives_040(self):
        # 8 = 2,000,000; 9 = 600,000; 10 = 700,000 >= 9 -> 14 = 0.40; 17 = 100,000 + 50,000 + 250,000
        # = 400,000; 18 = 1,600,000; 19 = 640,000; 20 = min(640,000, 500,000) = 500,000.
        r = run(line10="700000.00", line7="100000.00", line15="50000.00", line16="250000.00")
        self.assertEqual((r["14"], r["18"], r["19"], r["20"]),
                         (D("0.40"), D("1600000.00"), D("640000.00"), D("500000.00")))

    def test_partial_easement_uses_lines_11_to_14(self):
        # 8 = 2,000,000; 9 = 600,000; 10 = 400,000 -> 11 = 0.200; 12 = 0.300 - 0.200 = 0.10;
        # 13 = 0.20; 14 = 0.20; 18 = 2,000,000; 19 = 400,000; 20 = 400,000.
        r = run(line10="400000.00")
        self.assertEqual((r["11"], r["12"], r["13"], r["14"], r["20"]),
                         (D("0.200"), D("0.10"), D("0.20"), D("0.20"), D("400000.00")))
        self.assertEqual(r["part5_item_12"], D("400000.00"))

    def test_line_12_rounds_thousandths_up(self):
        # 10 = 538,000 / 2,000,000 = 0.269; 0.300 - 0.269 = 0.031 -> 0.04.
        r = run(line10="538000.00")
        self.assertEqual((r["11"], r["12"], r["14"]), (D("0.269"), D("0.04"), D("0.32")))
        # 0.300 - 0.270 = 0.030 -> 0.03 exactly.
        r = run(line10="540000.00")
        self.assertEqual((r["11"], r["12"], r["14"]), (D("0.270"), D("0.03"), D("0.34")))

    def test_line_11_at_or_below_point_one_is_no_exclusion(self):
        r = run(line10="200000.00")  # 0.100 exactly
        self.assertEqual(r["20"], D("0.00"))
        self.assertIn("no exclusion", r["reason"])

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 2"):
            run(line2_family_owned_3_years=False)
        with self.assertRaisesRegex(ValueError, "line 8"):
            run(line7="2000000.00")
        with self.assertRaisesRegex(ValueError, "line 18"):
            run(line10="700000.00", line16="2000000.01")
        with self.assertRaises(ValueError):
            run(line5=None)
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()


class ContributionDateWorksheetTests(unittest.TestCase):
    def test_worksheet_line_14_with_estate_tax_values(self):
        # Estate tax values alone: 10 = 100,000 against 8 = 1,000,000 gives line 11 = 0.100, no exclusion.
        # At contribution the land was 800,000 and the easement 240,000 (= 30%), so worksheet line 14 = 0.40;
        # Schedule U lines 18-20 then use the estate tax value: 1,000,000 x 0.40 = 400,000.
        base = dict(line2_family_owned_3_years=True, line4="1000000", line5="0", line7="0", line10="100000",
                    line15="0", line16="0", reviewed=True)
        self.assertEqual(schedule_u(**base)["20"], D("0.00"))
        r = schedule_u(**base, contribution_date_values={"line4": "800000", "line5": "0", "line7": "0",
                                                         "line10": "240000"})
        self.assertEqual((r["worksheet"]["9"], r["14"], r["18"], r["20"], r["worksheet_attached"]),
                         (D("240000.00"), D("0.40"), D("1000000.00"), D("400000.00"), True))
        with self.assertRaises(ValueError):
            schedule_u(**base, contribution_date_values={"line4": "800000"})
