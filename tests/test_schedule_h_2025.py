"""Schedule H (Form 1040) 2025, household employment taxes (taxora/schedule_h_2025.py).

Sources: f1040sh--2025.pdf lines A-26; i1040sh--2025.pdf ($2,800 test, $176,100 wage base,
$200,000 Additional Medicare Tax threshold, $7,000 FUTA base, Worksheets 1 and 2; 2025 credit
reduction rates CA 0.012, VI 0.045). Synthetic figures, checked by hand.
"""
import unittest
from decimal import Decimal as D

from taxora.schedule_h_2025 import schedule_h


def emp(wages, fica_exempt=False, futa_exempt=False, name="Nanny"):
    return {"name": name, "cash_wages": wages, "fica_exempt": fica_exempt,
            "futa_exempt": futa_exempt}


class ScheduleH(unittest.TestCase):
    def test_nanny_section_a(self):
        # 30,000: SS 30,000 x 12.4% = 3,720; Medicare x 2.9% = 870; line 8 4,590.
        # FUTA 7,000 x 0.6% = 42; line 26 4,632.
        r = schedule_h(employees=[emp("30000")], quarter_1000_test=True,
                       futa={"section": "A", "state": "TX", "contributions": "100"})
        self.assertEqual((r["A"], r["2"], r["4"], r["6"], r["8"], r["15"], r["16"], r["26"]),
                         (True, D("3720.00"), D("870.00"), D("0.00"), D("4590.00"),
                          D("7000.00"), D("42.00"), D("4632.00")))
        self.assertEqual(r["schedule2_line9"], D("4632.00"))

    def test_wage_bases_and_credit_reduction_state(self):
        # 210,000 in California: line 1 176,100 x 12.4% = 21,836.40; line 4 210,000 x 2.9% =
        # 6,090; line 5 10,000 x 0.9% = 90; withheld 5,000; line 8 33,016.40.
        # Section B: rate 3.4% on 7,000: (e) 378, (f) 238, (g) 140, (h) 238; line 19 378;
        # lines 21 420 and 22 378; Worksheet 2: 378 - 7,000 x 0.012 (84) = 294; line 24 126;
        # line 26 33,142.40.
        r = schedule_h(employees=[emp("210000")], income_tax_withheld="5000",
                       quarter_1000_test=True,
                       futa={"section": "B",
                             "rows": [{"state": "CA", "taxable_wages": "7000",
                                       "experience_rate": "0.034", "contributions_paid": "238"}],
                             "credit_reduction_wages": {"CA": "7000"}})
        self.assertEqual((r["1"], r["2"], r["4"], r["5"], r["6"], r["8"]),
                         (D("176100.00"), D("21836.40"), D("6090.00"), D("10000.00"),
                          D("90.00"), D("33016.40")))
        row = r["17"][0]
        self.assertEqual((row["e"], row["f"], row["g"], r["19"], r["21"], r["22"]),
                         (D("378.00"), D("238.00"), D("140.00"), D("378.00"), D("420.00"),
                          D("378.00")))
        self.assertEqual((r["worksheet2"]["4"], r["23"], r["24"], r["26"]),
                         (D("84.00"), D("294.00"), D("126.00"), D("33142.40")))

    def test_late_contributions_worksheet_1(self):
        # 300 paid on time, 100 late, no experience rate: line 19 300; Worksheet 1: 378 - 300
        # = 78; smaller of 78 and 100 = 78; 90% = 70.20; 300 + 70.20 = 370.20; line 24 49.80.
        r = schedule_h(employees=[emp("7000")], quarter_1000_test=True,
                       futa={"section": "B", "late_contributions": "100",
                             "rows": [{"state": "NY", "taxable_wages": "7000",
                                       "contributions_paid": "300"}]})
        self.assertEqual((r["19"], r["worksheet1"]["6"], r["23"], r["24"]),
                         (D("300.00"), D("70.20"), D("370.20"), D("49.80")))

    def test_futa_only_under_the_2800_test(self):
        # 2,500 to a housekeeper: line A No, no withholding (line B No), quarterly test met
        # (line C Yes): Part II only, 2,500 x 0.6% = 15; line 25 zero.
        r = schedule_h(employees=[emp("2500")], quarter_1000_test=True,
                       futa={"section": "A", "state": "OH", "contributions": "50"})
        self.assertEqual((r["A"], r["B"], r["C"], r["16"], r["25"], r["26"]),
                         (False, False, True, D("15.00"), D("0.00"), D("15.00")))
        self.assertNotIn("1", r)

    def test_no_schedule_needed(self):
        r = schedule_h(employees=[emp("2000"), emp("10000", True, True, "Spouse")],
                       quarter_1000_test=False)
        self.assertEqual((r["file"], r["26"]), (False, D("0.00")))

    def test_part1_only_when_quarter_test_not_met(self):
        r = schedule_h(employees=[emp("3000")], quarter_1000_test=False)
        self.assertEqual((r["8"], r["9"], r["26"]), (D("459.00"), False, D("459.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "credit reduction"):
            schedule_h(employees=[emp("9000")], quarter_1000_test=True,
                       futa={"section": "A", "state": "CA", "contributions": "1"})
        with self.assertRaisesRegex(ValueError, "Worksheet 2"):
            schedule_h(employees=[emp("9000")], quarter_1000_test=True,
                       futa={"section": "B", "rows": [{"state": "VI", "taxable_wages": "7000",
                                                       "contributions_paid": "0"}]})
        with self.assertRaisesRegex(ValueError, "section"):
            schedule_h(employees=[emp("9000")], quarter_1000_test=True)
        with self.assertRaisesRegex(ValueError, "True or False"):
            schedule_h(employees=[{"cash_wages": "1", "fica_exempt": "no", "futa_exempt": False}],
                       quarter_1000_test=False)


if __name__ == "__main__":
    unittest.main()
