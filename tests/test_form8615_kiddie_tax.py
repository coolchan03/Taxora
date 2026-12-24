import unittest
from decimal import Decimal as D

from taxora.form8615_kiddie_tax import kiddie_tax


def run(**kw):
    base = dict(unearned_income="6000", child_taxable_income="3300", parent_taxable_income="160000",
                parent_tax_line10="25028", parent_status="mfj", child_status="single", reviewed=True)
    base.update(kw)
    return kiddie_tax(**base)


class Form8615Tests(unittest.TestCase):
    def test_parent_rate_applies_to_net_unearned_income(self):
        # 22% worksheet: tax(163,300) = 0.22 x 163,300 - 10,172 = 25,754; minus parent's 25,028 = 726.
        r = run()
        self.assertEqual(r["line3"], D("3300.00"))
        self.assertEqual(r["line5"], D("3300.00"))
        self.assertEqual(r["line9"], D("25754.00"))
        self.assertEqual(r["line11"], D("726.00"))
        self.assertEqual(r["line15"], D("0.00"))
        self.assertEqual(r["line17"], D("333.00"))
        self.assertEqual(r["line18"], D("726.00"))

    def test_other_children_share_proportionally(self):
        r = run(other_children_line5="1700")
        self.assertEqual(r["line9"], D("26128.00"))
        self.assertEqual(r["line12b"], D("0.660000"))
        self.assertEqual(r["line13"], D("726.00"))

    def test_child_income_above_net_unearned(self):
        r = run(child_taxable_income="5000")
        self.assertEqual(r["line14"], D("1700.00"))
        self.assertEqual(r["line15"], D("171.00"))
        self.assertEqual(r["line16"], D("897.00"))
        self.assertEqual(r["line17"], D("503.00"))
        self.assertEqual(r["line18"], D("897.00"))

    def test_stops(self):
        self.assertEqual(run(unearned_income="2700")["stopped"], "line 3 is zero or less")
        self.assertEqual(run(child_taxable_income="0")["stopped"], "line 5 is zero")

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(worksheet_route=True), dict(form_2555=True),
                   dict(parent_status="x"), dict(unearned_income="-1"),
                   dict(form_2555="parent", parent_qualified_dividends="100")):
            with self.assertRaises(ValueError):
                run(**kw)

    def test_parent_files_form_2555(self):
        # i8615 2025 Lines 6 and 10: the parent's Foreign Earned Income Tax Worksheet lines 3 and 4 are entered there;
        # nothing else changes, and only a child's Form 2555 sends line 18 to the child's worksheet.
        self.assertEqual(run(form_2555="parent")["line18"], run()["line18"])
        self.assertNotIn("to_foreign_earned_income_tax_worksheet_line4", run(form_2555="parent"))
        self.assertIn("to_foreign_earned_income_tax_worksheet_line4", run(form_2555="child"))


if __name__ == "__main__":
    unittest.main()


class QualifiedDividendRoutes(unittest.TestCase):
    """i8615 2025: Line 5 Worksheets #1 and #3 and the Qualified Dividends and Capital Gain Tax
    Worksheet on lines 9, 15 and 17."""

    def test_worksheet_1(self):
        # Child: 10,000 of qualified dividends, line 4 8,650; line 3 = line 5 = 7,300. Worksheet #1:
        # 2,700 x 1.000 = 2,700; 10,000 - 2,700 = 7,300 qualified dividends on line 5. Line 9 on
        # 107,300 (MFJ): 100,000 ordinary 11,828 + 7,300 at 15% = 1,095 -> 12,923. Line 11 1,095.
        # Line 14 1,350 holds 2,700 of dividends: 0% tax; line 17 on 8,650 of dividends: 0%.
        from decimal import Decimal as Dec
        r = kiddie_tax(unearned_income="10000", child_taxable_income="8650", parent_taxable_income="100000",
                       parent_tax_line10="11828", parent_status="mfj", child_status="single",
                       child_qualified_dividends="10000", reviewed=True)
        self.assertEqual(r["line5_worksheet"]["8"], Dec("7300.00"))
        self.assertEqual((r["line9"], r["line11"], r["line15"], r["line17"], r["line18"]),
                         (Dec("12923.00"), Dec("1095.00"), Dec("0.00"), Dec("0.00"), Dec("1095.00")))

    def test_worksheet_3(self):
        # Line 5 (6,650) under line 3 (7,300): Worksheet #3 with 6,000 of dividends, AGI 8,000 and a
        # 1,350 standard deduction: line 14 0.750; line 15 1,012.50; line 16 1,012.50; line 18
        # 6,000 - 1,012.50 = 4,987.50 qualified dividends on line 5.
        from decimal import Decimal as Dec
        r = kiddie_tax(unearned_income="10000", child_taxable_income="6650", parent_taxable_income="100000",
                       parent_tax_line10="11828", parent_status="mfj", child_status="single",
                       child_qualified_dividends="6000", child_standard_deduction="1350", child_agi="8000",
                       reviewed=True)
        w = r["line5_worksheet"]
        self.assertEqual((w["form"], w["14"], w["15"], w["18"]), ("#3", Dec("0.750"), Dec("1012.50"), Dec("4987.50")))
        self.assertEqual(r["line8_qualified_dividends"], Dec("4987.50"))
        with self.assertRaisesRegex(ValueError, "standard deduction and AGI"):
            kiddie_tax(unearned_income="10000", child_taxable_income="6650", parent_taxable_income="100000",
                       parent_tax_line10="11828", parent_status="mfj", child_status="single",
                       child_qualified_dividends="6000", reviewed=True)


class ItemizingChild(unittest.TestCase):
    """i8615 2025 line 2 and Line 5 Worksheet #2 for a child who itemized."""

    def test_roger_example(self):
        # i8615 Line 2 Example 1: 8,000 of unearned income and 300 of directly connected itemized
        # deductions: 1,350 + 300 = 1,650 is less than 2,700, so line 2 is 2,700.
        r = kiddie_tax(unearned_income="8000", child_taxable_income="7700", parent_taxable_income="100000",
                       parent_tax_line10="11828", parent_status="mfj", child_status="single",
                       child_itemized=True, directly_connected_itemized="300", reviewed=True)
        from decimal import Decimal as Dec
        self.assertEqual((r["line2"], r["line3"]), (Dec("2700.00"), Dec("5300.00")))

    def test_worksheet_2(self):
        # 20,000 of qualified dividends; 2,000 of itemized deductions connected with them (2,500 in
        # all): line 2 = 1,350 + 2,000 = 3,350; line 3 = line 5 = 16,650. Worksheet #2: line 6 2,000;
        # line 9 18,000; line 13 1,350; line 15 16,650 of qualified dividends on line 5.
        from decimal import Decimal as Dec
        r = kiddie_tax(unearned_income="20000", child_taxable_income="17500", parent_taxable_income="100000",
                       parent_tax_line10="11828", parent_status="mfj", child_status="single",
                       child_itemized=True, directly_connected_itemized="2000", itemized_connected_qdcg="2000",
                       child_qualified_dividends="20000", reviewed=True)
        w = r["line5_worksheet"]
        self.assertEqual((r["line2"], r["line5"]), (Dec("3350.00"), Dec("16650.00")))
        self.assertEqual((w["form"], w["6"], w["9"], w["13"], w["15"]),
                         ("#2", Dec("2000.00"), Dec("18000.00"), Dec("1350.00"), Dec("16650.00")))


class ScheduleDTaxWorksheetRoute(unittest.TestCase):
    """i8615 2025, Using the Schedule D Tax Worksheet for line 9 and line 15 tax. Child (single): 20,000 net capital
    gain, taxable income 18,650; line 5 = 17,300 (Worksheet #1 line 9). Parents (MFJ): 150,000 taxable, tax 22,828."""

    BASE = dict(unearned_income="20000", child_taxable_income="18650", parent_taxable_income="150000",
                parent_tax_line10="22828", parent_status="mfj", child_status="single", reviewed=True,
                child_net_capital_gain="20000")

    def test_parent_unrecaptured_1250_gain(self):
        # Line 8 = 167,300 with 27,300 net capital gain; line 11 = 3,000 (parent's Schedule D line 19); 13 = 24,300;
        # 21 = 143,000; 30 = 24,300 at 15% = 3,645; 35 = 3,000, 38 = 3,000, 39 = 0; 44 = 21,288; 47 = 24,933.
        from decimal import Decimal as D
        r = kiddie_tax(**self.BASE, parent_net_capital_gain="10000", sdtw={"parent_1250": "3000"})
        w = r["line9_worksheet"]["line_candidates"]
        self.assertEqual((w["13"], w["21"], w["30"], w["39"], w["47"]),
                         ("24300.00", "143000.00", "24300.00", "0.00", "24933.00"))
        self.assertEqual((r["line9"], r["line11"], r["line18"]), (D("24933.00"), D("2105.00"), D("2105.00")))

    def test_child_28_rate_gain(self):
        # Worksheet 1: 4,000 x 17,300 / 20,000 = 3,460 on line 11; line 9 = 25,665.20. Line 15 (line 14 = 1,350):
        # worksheet line 11 = 4,000 - 3,460 = 540, all at 0%. Line 17 = the child's own worksheet, 266.
        from decimal import Decimal as D
        r = kiddie_tax(**self.BASE, sdtw={"child_28": "4000", "child_sd15": "20000", "child_sd16": "20000"})
        self.assertEqual(r["worksheet1_28"]["5"], D("3460.00"))
        self.assertEqual((r["line9"], r["line15"], r["line17"], r["line18"]),
                         (D("25665.20"), D("0.00"), D("266.00"), D("2837.20")))

    def test_child_unrecaptured_1250_gain_is_refused(self):
        # Line 35 takes all Schedule D line 19 amounts (5,000) but only 4,325 is on line 8: the worksheet's rate
        # amounts then add up to more than line 1, so it is refused rather than taxing 675 twice.
        with self.assertRaises(Exception):
            kiddie_tax(**self.BASE, sdtw={"child_1250": "5000", "child_sd15": "20000", "child_sd16": "20000"})


class Line9BySchedule(unittest.TestCase):
    def test_worksheet_schedule_j(self):
        # Line 5 = 3,300 (6,000 - 2,700, limited by line 4); line 8 = 163,300. Parent's Schedule J: line 2a 30,000,
        # lines 8/12/16 = 1,500/1,600/1,700, lines 19-21 = 1,000/1,100/1,200. Worksheet line 3 = 133,300; line 4 =
        # MFJ tax on 133,300 = 19,154 (2025 Tax Computation Worksheet: 22% x 133,300 - 10,172); line 17 = 23,954;
        # line 22 = 3,300; line 23 = 20,654 = Form 8615 line 9. The parent's own Schedule J tax (line 3 130,000, tax
        # 18,428, line 23 19,928) is line 10, so line 11 = 726 (22% of 3,300).
        pj = {"2a": "30000", "8": "1500", "12": "1600", "16": "1700", "19": "1000", "20": "1100", "21": "1200"}
        r = run(worksheet_route=True, parent_schedule_j=pj, parent_tax_line10="19928")
        self.assertEqual((str(r["line9_worksheet"]["4"]), str(r["line9"]), r["line9_box"], str(r["line11"])),
                         ("19154.00", "20654.00", "Schedule J", "726.00"))
        with self.assertRaises(ValueError):
            run(worksheet_route=True, parent_schedule_j=dict(pj, **{"2b": "100"}))
        with self.assertRaises(ValueError):
            run(parent_schedule_j=pj)
