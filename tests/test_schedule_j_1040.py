"""Hand-checked tests for Schedule J (Form 1040) 2025, lines 1-23."""
import unittest

from taxora.diagnostics import DiagnosticError
from taxora.schedule_j_1040 import schedule_j


def run(**kw):
    args = dict(filing_status="single", line1="100000", line2a="0",
                line5="0", line9="0", line13="0", line19="0", line20="0", line21="0",
                reviewed=True)
    args.update(kw)
    return schedule_j(**args)


class ScheduleJArithmetic(unittest.TestCase):
    def test_complete_income_averaging_example(self):
        # Single, 2025 taxable income 300,000 and elected farm income 90,000.
        # line 3 = 210,000 -> 40,199 + 32% x (210,000 - 197,300) = 44,263.00.
        # line 6 = 90,000 / 3 = 30,000.00.
        # 2022: 20,000 + 30,000 = 50,000 -> 4,807.50 + 22% x 8,225 = 6,617.00.
        # 2023: 10,000 + 30,000 = 40,000 -> 1,100 + 12% x 29,000 = 4,580.00.
        # 2024: 5,000 + 30,000 = 35,000 -> 1,160 + 12% x 23,400 = 3,968.00.
        # line 17 = 44,263 + 6,617 + 4,580 + 3,968 = 59,428.00.
        r = run(filing_status="single", line1="300000", line2a="90000",
                line5="20000", line9="10000", line13="5000",
                line19="1000", line20="500", line21="200")
        self.assertEqual((r["line3"], r["line4"], r["line6"]),
                         ("210000.00", "44263.00", "30000.00"))
        self.assertEqual((r["line7"], r["line8"], r["line11"], r["line12"]),
                         ("50000.00", "6617.00", "40000.00", "4580.00"))
        self.assertEqual((r["line15"], r["line16"], r["line17"], r["line18"]),
                         ("35000.00", "3968.00", "59428.00", "59428.00"))
        self.assertEqual((r["line22"], r["line23"]), ("1700.00", "57728.00"))
        self.assertNotIn("review_note", r)

    def test_negative_base_year_income_gives_zero_base_year_tax(self):
        # line 3 = 10,000 -> 1,000.00; line 6 = 30,000.00.
        # 2022: -25,000 + 30,000 = 5,000 -> 500.00.
        # 2023: -40,000 + 30,000 = -10,000 -> tax 0.00.
        # 2024: -40,000 + 30,000 = -10,000 -> tax 0.00.
        r = run(line1="100000", line2a="90000", line5="-25000", line9="-40000", line13="-40000")
        self.assertEqual((r["line7"], r["line8"]), ("5000.00", "500.00"))
        self.assertEqual((r["line11"], r["line12"]), ("-10000.00", "0.00"))
        self.assertEqual((r["line15"], r["line16"]), ("-10000.00", "0.00"))
        self.assertEqual((r["line17"], r["line23"]), ("1500.00", "1500.00"))

    def test_line_7_floor_at_zero(self):
        # -100,000 + 30,000 = -70,000 -> line 7 zero and the 2022 tax zero.
        r = run(line1="100000", line2a="90000", line5="-100000")
        self.assertEqual((r["line7"], r["line8"]), ("0.00", "0.00"))

    def test_line_6_rounds_half_up_to_cents(self):
        # 10.01 / 3 = 3.336666... -> 3.34; line 7 = 0 + 3.34.
        r = run(line1="10.01", line2a="10.01")
        self.assertEqual(r["line6"], "3.34")
        self.assertEqual(r["line7"], "3.34")

    def test_tax_rounds_half_up_to_cents(self):
        # 10% of 10.05 = 1.005 -> 1.01.
        r = run(line1="10.05", line2a="0")
        self.assertEqual(r["line4"], "1.01")

    def test_no_elected_farm_income_uses_current_year_tax_only(self):
        # 2025 single on 100,000: 5,578.50 + 22% x (100,000 - 48,475) = 16,914.00.
        r = run(line1="100000", line2a="0")
        self.assertEqual(r["line3"], "100000.00")
        self.assertEqual(r["line4"], "16914.00")
        self.assertEqual((r["line6"], r["line7"], r["line8"], r["line12"], r["line16"]),
                         ("0.00", "0.00", "0.00", "0.00", "0.00"))
        self.assertEqual(r["line23"], "16914.00")

    def test_capital_gain_detail_is_reported_with_review_note(self):
        r = run(line1="100000", line2a="30000", line2b="5000", line2c="2000")
        self.assertEqual((r["line2b"], r["line2c"]), ("5000.00", "2000.00"))
        self.assertTrue(r["schedule_d_tax_worksheet_required"])
        self.assertIn("Schedule D Tax Worksheet", r["review_note"])


class ScheduleJRateSchedules(unittest.TestCase):
    def test_2022_single_and_head_of_household_top_brackets(self):
        # 2022 single at 89,075 (line 8): 4,807.50 + 22% x 47,300 = 15,213.50.
        self.assertEqual(run(line1="0", line5="89075")["line8"], "15213.50")
        # 2022 single at 600,000: 162,718 + 37% x 60,100 = 184,955.00.
        self.assertEqual(run(line1="0", line5="600000")["line8"], "184955.00")
        # 2022 HOH at 539,900: 47,836 + 35% x 323,950 = 161,218.50.
        self.assertEqual(run(filing_status="hoh", line1="0", line5="539900")["line8"], "161218.50")
        # 2022 HOH at 600,000: 161,218.50 + 37% x 60,100 = 183,455.50.
        self.assertEqual(run(filing_status="hoh", line1="0", line5="600000")["line8"], "183455.50")

    def test_2022_mfs_top_bracket(self):
        # 2022 MFS at 323,925 (line 8): 49,335.50 + 35% x 107,975 = 87,126.75.
        self.assertEqual(run(filing_status="mfs", line1="0", line5="323925")["line8"], "87126.75")
        # 2022 MFS at 400,000: 87,126.75 + 37% x 76,075 = 115,274.50.
        self.assertEqual(run(filing_status="mfs", line1="0", line5="400000")["line8"], "115274.50")

    def test_2023_joint_bracket_bases_are_consistent(self):
        # 190,750: 10,294 + 22% x 101,300 = 32,580.00 (the next base 74,208.00 confirms it).
        self.assertEqual(run(filing_status="mfj", line1="0", line9="190750")["line12"], "32580.00")
        # 364,200: 32,580 + 24% x 173,450 = 74,208.00.
        self.assertEqual(run(filing_status="mfj", line1="0", line9="364200")["line12"], "74208.00")
        # 462,500: 74,208 + 32% x 98,300 = 105,664.00.
        self.assertEqual(run(filing_status="mfj", line1="0", line9="462500")["line12"], "105664.00")

    def test_2023_single_and_mfs_top_brackets(self):
        # 2023 single at 578,125 (line 12): 52,832 + 35% x 346,875 = 174,238.25.
        self.assertEqual(run(line1="0", line9="578125")["line12"], "174238.25")
        # 2023 MFS at 346,875: 52,832 + 35% x 115,625 = 93,300.75.
        self.assertEqual(run(filing_status="mfs", line1="0", line9="346875")["line12"], "93300.75")
        # 2023 MFS at 400,000: 93,300.75 + 37% x 53,125 = 112,957.00.
        self.assertEqual(run(filing_status="mfs", line1="0", line9="400000")["line12"], "112957.00")

    def test_2024_mfj_and_hoh_top_brackets(self):
        # 2024 MFJ at 731,200 (line 16): 111,357 + 35% x 243,750 = 196,669.50.
        self.assertEqual(run(filing_status="mfj", line1="0", line13="731200")["line16"], "196669.50")
        # 2024 MFJ at 800,000: 196,669.50 + 37% x 68,800 = 222,125.50.
        self.assertEqual(run(filing_status="mfj", line1="0", line13="800000")["line16"], "222125.50")
        # 2024 HOH at 609,350: 53,977 + 35% x 365,650 = 181,954.50.
        self.assertEqual(run(filing_status="hoh", line1="0", line13="609350")["line16"], "181954.50")

    def test_2025_mfs_and_qss(self):
        # 2025 MFS at 375,800: 57,231 + 35% x 125,275 = 101,077.25.
        self.assertEqual(run(filing_status="mfs", line1="375800")["line4"], "101077.25")
        # QSS uses the joint schedule: 2025 at 751,600 = 202,154.50.
        self.assertEqual(run(filing_status="qss", line1="751600")["line4"], "202154.50")
        # Joint at 800,000: 202,154.50 + 37% x 48,400 = 220,062.50.
        self.assertEqual(run(filing_status="qss", line1="800000")["line4"], "220062.50")

    def test_base_year_schedules_are_used_on_each_line(self):
        # line 2a = 30,000 -> line 6 10,000.
        # line 7 = 40,000 (2022 single): 4,807.50 + 22% x (40,000 - 41,775?) no, below 41,775:
        # 1,027.50 + 12% x (40,000 - 10,275) = 4,594.50.
        # line 11 = 100,000 (2023 single): 16,290 + 24% x (100,000 - 95,375) = 17,400.00.
        # line 15 = 200,000 (2024 single): 39,110.50 + 32% x (200,000 - 191,950) = 41,686.50.
        r = run(line1="130000", line2a="30000", line5="30000", line9="90000", line13="190000")
        self.assertEqual((r["line7"], r["line8"]), ("40000.00", "4594.50"))
        self.assertEqual((r["line11"], r["line12"]), ("100000.00", "17400.00"))
        self.assertEqual((r["line15"], r["line16"]), ("200000.00", "41686.50"))


class ScheduleJRefusals(unittest.TestCase):
    def assertRefused(self, **kw):
        with self.assertRaises(DiagnosticError):
            run(**kw)

    def test_missing_line_1_refuses(self):
        self.assertRefused(line1="")

    def test_line_2a_cannot_be_above_line_1(self):
        self.assertRefused(line1="100", line2a="100.01")

    def test_capital_gain_detail_order(self):
        self.assertRefused(line1="100", line2a="50", line2b="50.01")
        self.assertRefused(line1="100", line2a="50", line2b="20", line2c="20.01")

    def test_negative_amounts_refused_where_not_allowed(self):
        self.assertRefused(line1="-1")
        self.assertRefused(line2a="-1")
        self.assertRefused(line19="-1")
        self.assertRefused(line20="-0.01")
        self.assertRefused(line21="-1")

    def test_bad_status_and_tax_year(self):
        self.assertRefused(filing_status="married")
        self.assertRefused(tax_year=2024)

    def test_review_is_required(self):
        self.assertRefused(reviewed=False)

    def test_bad_amount_text(self):
        self.assertRefused(line1="100.001")
        self.assertRefused(line5="abc")
        self.assertRefused(line1=True)


class ScheduleJSources(unittest.TestCase):
    def test_sources_carry_the_pinned_hashes(self):
        s = run()["sources"]
        self.assertEqual(s["form_sha256"], "5c888d02d8f12d997a6f3bcfc07896e28a6914f99b5732610619d60e49dc821f")
        self.assertEqual(s["instructions_sha256"], "c5152385331a2ed517245a89a1ba597f0493b240dfe57edec1416e16baa3f870")
        self.assertEqual(s["form_1040_instructions_sha256"],
                         "482e9c487c608f1bbeaceef35bc3c0933e8b35443cfff447e4279d590468364a")


if __name__ == "__main__":
    unittest.main()
