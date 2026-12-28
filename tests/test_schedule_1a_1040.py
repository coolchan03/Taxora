"""Hand-checked 2025 Schedule 1-A (Form 1040) tests from the pinned printed form."""
import unittest

from taxora.diagnostics import DiagnosticError
from taxora.schedule_1a_1040 import SOURCES, schedule_1a


def run(**kw):
    args = dict(line1="50000", reviewed=True)
    args.update(kw)
    return schedule_1a(**args)


class Schedule1APartIAndTips(unittest.TestCase):
    def test_part1_magi_and_tips_below_threshold(self):
        # Line 1 50,000 + 2e 5,000 = 55,000. Tips: max(4a 3,000, 4b 500) = 3,000 + 5 2,000 = 5,000.
        r = run(line1="50000", line2a="1000", line2b="2000", line2c="1000", line2d="1000",
                line4a="3000", line4b="500", line5="2000")
        self.assertEqual((r["2e"], r["3"]), ("5000.00", "55000.00"))
        self.assertEqual((r["4c"], r["6"], r["7"]), ("3000.00", "5000.00", "5000.00"))
        self.assertEqual((r["9"], r["10"], r["11"], r["12"], r["13"]),
                         ("150000.00", "0.00", "0", "0.00", "5000.00"))

    def test_tips_line4c_reviewed_for_more_than_one_employer(self):
        r = run(line4a="1000", line4b="200", line4c="4000")
        self.assertEqual((r["4c"], r["6"], r["7"]), ("4000.00", "4000.00", "4000.00"))

    def test_tips_cap_25000(self):
        r = run(line4a="20000", line5="10000")
        self.assertEqual((r["6"], r["7"], r["13"]), ("30000.00", "25000.00", "25000.00"))

    def test_tips_floor_phaseout(self):
        # MAGI 151,999: excess 1,999 -> floor 1 -> 100 reduction -> 4,900.
        r = run(line1="151999", line4a="5000")
        self.assertEqual((r["9"], r["10"]), ("150000.00", "1999.00"))
        self.assertEqual((r["11"], r["12"], r["13"]), ("1", "100.00", "4900.00"))
        # MAGI 151,000: excess 1,000 -> floor 1 -> 100.
        r = run(line1="151000", line4a="5000")
        self.assertEqual((r["11"], r["13"]), ("1", "4900.00"))
        # Excess 999 floors to zero and removes nothing.
        r = run(line1="150999", line4a="5000")
        self.assertEqual((r["11"], r["13"]), ("0", "5000.00"))
        # Excess 3,500 floors to 3 -> 300.
        r = run(line1="153500", line4a="5000")
        self.assertEqual((r["11"], r["12"], r["13"]), ("3", "300.00", "4700.00"))

    def test_tips_phaseout_cannot_go_below_zero(self):
        r = run(line1="200000", line4a="5000")
        self.assertEqual((r["11"], r["12"], r["13"]), ("50", "5000.00", "0.00"))
        r = run(line1="250000", line4a="5000")
        self.assertEqual(r["13"], "0.00")

    def test_tips_mfj_threshold_and_cap(self):
        # MFJ threshold 300,000: 301,000 removes 100; no reduction at 300,000.
        r = run(filing_status="mfj", line1="300000", line4a="5000")
        self.assertEqual((r["9"], r["10"], r["13"]), ("300000.00", "0.00", "5000.00"))
        r = run(filing_status="mfj", line1="301000", line4a="5000")
        self.assertEqual((r["11"], r["13"]), ("1", "4900.00"))


class Schedule1APartIIIAndIV(unittest.TestCase):
    def test_overtime_below_threshold(self):
        r = run(line14a="3000", line14b="1000")
        self.assertEqual((r["14c"], r["15"], r["21"]), ("4000.00", "4000.00", "4000.00"))
        self.assertEqual((r["17"], r["18"], r["19"], r["20"]), ("150000.00", "0.00", "0", "0.00"))

    def test_overtime_caps_single_and_mfj(self):
        self.assertEqual(run(line14a="20000")["15"], "12500.00")
        self.assertEqual(run(filing_status="mfj", line14a="20000")["15"], "20000.00")
        self.assertEqual(run(filing_status="mfj", line14a="30000")["15"], "25000.00")

    def test_overtime_floor_phaseout(self):
        # MAGI 152,500: excess 2,500 floor 2 -> 200; 12,500 - 200 = 12,300.
        r = run(line1="152500", line14a="15000")
        self.assertEqual((r["15"], r["18"], r["19"], r["20"], r["21"]),
                         ("12500.00", "2500.00", "2", "200.00", "12300.00"))
        # Excess 999 floors to zero.
        r = run(line1="150999", line14a="5000")
        self.assertEqual((r["13"], r["21"]), ("0.00", "5000.00"))

    def test_car_loan_interest_below_threshold(self):
        r = run(line1="90000", line22a_ii="500", line22a_iii="4000",
                line22b_ii="0", line22b_iii="3000")
        self.assertEqual(("22a.ii", r["22a.ii"]), ("22a.ii", "500.00"))
        self.assertEqual((r["22a.iii"], r["22b.ii"], r["22b.iii"]), ("4000.00", "0.00", "3000.00"))
        self.assertEqual((r["23"], r["24"], r["26"], r["27"], r["28"], r["29"], r["30"]),
                         ("7000.00", "7000.00", "100000.00", "0.00", "0", "0.00", "7000.00"))

    def test_car_loan_cap_10000(self):
        r = run(line1="50000", line22a_iii="7000", line22b_iii="8000")
        self.assertEqual((r["23"], r["24"], r["30"]), ("15000.00", "10000.00", "10000.00"))

    def test_car_loan_rounds_excess_up(self):
        # MAGI 100,001: excess 1 -> ceil 1 -> 200 reduction -> 9,800.
        r = run(line1="100001", line22a_iii="10000")
        self.assertEqual((r["27"], r["28"], r["29"], r["30"]), ("1.00", "1", "200.00", "9800.00"))
        # Excess 1,001 -> ceil 2 -> 400.
        r = run(line1="101001", line22a_iii="10000")
        self.assertEqual((r["28"], r["29"], r["30"]), ("2", "400.00", "9600.00"))
        # Exact 1,000 -> ceil 1.
        r = run(line1="101000", line22a_iii="10000")
        self.assertEqual((r["28"], r["29"], r["30"]), ("1", "200.00", "9800.00"))
        # MFJ threshold 200,000.
        r = run(filing_status="mfj", line1="200500", line22a_iii="5000")
        self.assertEqual((r["26"], r["27"], r["28"], r["30"]), ("200000.00", "500.00", "1", "4800.00"))

    def test_car_loan_floor_zero(self):
        r = run(line1="200000", line22a_iii="10000")
        self.assertEqual((r["27"], r["28"], r["29"], r["30"]), ("100000.00", "100", "20000.00", "0.00"))


class Schedule1APartVAndTotal(unittest.TestCase):
    def test_senior_below_threshold(self):
        r = run(line1="70000", line36a_eligible=True)
        self.assertEqual((r["33"], r["34"], r["35"], r["36a"], r["36b"], r["37"]),
                         ("0.00", "0.00", "6000.00", "6000.00", "0.00", "6000.00"))

    def test_senior_phaseout_six_percent(self):
        # MAGI 100,000: excess 25,000; 6% = 1,500; 6,000 - 1,500 = 4,500.
        r = run(line1="100000", line36a_eligible=True)
        self.assertEqual((r["32"], r["33"], r["34"], r["35"], r["37"]),
                         ("75000.00", "25000.00", "1500.00", "4500.00", "4500.00"))

    def test_senior_rounds_to_cents_and_floors_zero(self):
        # Excess 1.01 -> 0.0606 -> 0.06; 6,000 - 0.06 = 5,999.94 (half-up).
        r = run(line1="75001.01", line36a_eligible=True)
        self.assertEqual((r["33"], r["34"], r["35"]), ("1.01", "0.06", "5999.94"))
        r = run(line1="200000", line36a_eligible=True)
        self.assertEqual((r["33"], r["34"], r["35"]), ("125000.00", "7500.00", "0.00"))

    def test_senior_mfj_both_spouses(self):
        r = run(filing_status="mfj", line1="160000", line36a_eligible=True, line36b_eligible=True)
        self.assertEqual((r["32"], r["33"], r["34"], r["35"]), ("150000.00", "10000.00", "600.00", "5400.00"))
        self.assertEqual((r["36a"], r["36b"], r["37"]), ("5400.00", "5400.00", "10800.00"))

    def test_senior_both_flags_false_gives_zero(self):
        r = run(line36a_eligible=False, line36b_eligible=False)
        self.assertEqual((r["35"], r["36a"], r["36b"], r["37"]), ("6000.00", "0.00", "0.00", "0.00"))

    def test_total_line38_adds_parts(self):
        # MAGI 100,000, below all thresholds: tips 5,000 + overtime 3,000 + car 2,000 + senior 4,500 = 14,500.
        r = run(line1="100000", line4a="5000", line14a="3000", line22a_iii="2000", line36a_eligible=True)
        self.assertEqual((r["13"], r["21"], r["30"], r["37"], r["38"]),
                         ("5000.00", "3000.00", "2000.00", "4500.00", "14500.00"))

    def test_zero_inputs_and_defaults(self):
        r = run(line1="0")
        for line in ("2e", "3", "4c", "6", "7", "13", "14c", "15", "21", "23", "24", "30", "37", "38"):
            self.assertEqual(r[line], "0.00", line)
        self.assertEqual(r["35"], "6000.00")  # line 35 is 6,000 before the 36a/36b eligibility amounts
        self.assertEqual(r["36a"], "0.00")
        self.assertEqual(r["36b"], "0.00")
        self.assertEqual(r["11"], "0")
        self.assertEqual(r["19"], "0")
        self.assertEqual(r["28"], "0")
        self.assertEqual(r["sources"]["file"], "f1040s1a--2025.pdf")
        self.assertEqual(r["sources"]["sha256"], "64f97b38ff4218e2f188fd55a8aab7043556687487c82bbefe0b6dd1a956ecd4")


class Schedule1ARefusals(unittest.TestCase):
    def assertRefused(self, regex, **kw):
        with self.assertRaisesRegex(DiagnosticError, regex):
            run(**kw)

    def test_mfs_refuses_parts_ii_iii_v(self):
        self.assertRefused("Part II.*married filing separately", filing_status="mfs", line4a="100")
        self.assertRefused("Part II.*married filing separately", filing_status="mfs", line5="100")
        self.assertRefused("Part III.*married filing separately", filing_status="mfs", line14b="100")
        self.assertRefused("Part V.*married filing separately", filing_status="mfs", line36a_eligible=True)
        # Zero or absent claims on MFS are allowed.
        r = run(filing_status="mfs", line1="50000")
        self.assertEqual(r["38"], "0.00")
        # Part IV is allowed on MFS.
        r = run(filing_status="mfs", line1="50000", line22a_iii="1000")
        self.assertEqual(r["30"], "1000.00")

    def test_line36b_only_mfj(self):
        self.assertRefused("Line 36b is only for a married filing jointly return",
                           filing_status="single", line36b_eligible=True)
        self.assertRefused("Line 36b is only for a married filing jointly return",
                           filing_status="hoh", line36b_eligible=True)

    def test_line1_required_and_bad_amounts(self):
        self.assertRefused("Form 1040 line 11b is required", line1=None)
        self.assertRefused("Form 1040 line 11b is required", line1="")
        self.assertRefused("Line 1.*cannot be negative", line1="-1")
        self.assertRefused("Line 4a.*cannot be negative", line4a="-5")
        self.assertRefused("Line 22a column \\(iii\\).*cannot be negative", line22a_iii="-1")
        self.assertRefused("Line 1.*at most two decimals", line1="1.005")
        self.assertRefused("Line 1.*must be an amount", line1=True)

    def test_bad_status_flags_year_review(self):
        self.assertRefused("Choose single, mfj, mfs, hoh or qss", filing_status="widow")
        self.assertRefused("eligibility flags must be true or false", line36a_eligible=1)
        self.assertRefused("built for 2025", tax_year=2024)
        with self.assertRaisesRegex(DiagnosticError, "mark the workpaper reviewed"):
            schedule_1a(line1="100", reviewed=False)


if __name__ == "__main__":
    unittest.main()
