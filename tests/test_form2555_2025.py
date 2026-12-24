"""Hand-checked tests for Form 2555 (2025) and the Foreign Earned Income Tax Worksheet
(taxora/form2555_2025.py; f2555--2025, i2555--2025, i1040gi--2025)."""
import unittest
from decimal import Decimal as D

from taxora.form2555_2025 import foreign_earned_income_tax, form2555, housing_limit


class HousingLimit(unittest.TestCase):
    def test_instructions_example_and_full_year(self):
        # i2555 line 29b example: unlisted place, 276 days x $106.85 = 29,490.60 (shown as 29,491).
        self.assertEqual(housing_limit([{"days": 276}])[0], D("29490.60"))
        self.assertEqual(housing_limit([{"days": 365}])[0], D("39000.00"))
        # Listed location (Notice 2025-16 amounts entered) and a move: one worksheet per place.
        total, rows = housing_limit([{"days": 100, "daily_limit": "200"}, {"days": 50}])
        self.assertEqual(total, D("20000.00") + D("5342.50"))


class Form2555(unittest.TestCase):
    def test_full_year_employee(self):
        # Wages 150,000, rent 40,000, all employer-provided: 30 = 39,000; 32 = 20,800; 33 = 18,200;
        # 35 = 1.000; 36 = 18,200; 40 = 130,000; 41 = 131,800; 42 = 130,000; 45 = 148,200.
        r = form2555(income={"19": "150000"}, qualifying_days=365, housing_expenses="40000",
                     employer_provided="150000", reviewed=True)
        self.assertEqual([r[k] for k in ("30", "32", "33", "35", "36", "40", "42", "45", "50")],
                         [D("39000.00"), D("20800.00"), D("18200.00"), D("1.000"), D("18200.00"),
                          D("130000.00"), D("130000.00"), D("148200.00"), D("0.00")])
        self.assertEqual(r["schedule1_line8d"], D("-148200.00"))

    def test_part_year(self):
        # 200 days: 29b 21,370; 32 = 56.99 x 200 = 11,398; 33 = 9,972; 39 = 0.548; 40 = 71,240;
        # 41 = 100,000 - 9,972 = 90,028; 42 = 71,240; 45 = 81,212; no Part IX (33 = 36).
        r = form2555(income={"19": "90000", "22e": "10000"}, qualifying_days=200, housing_expenses="30000",
                     employer_provided="100000", reviewed=True)
        self.assertEqual((r["27"], r["29b"], r["32"], r["33"], r["39"], r["40"], r["42"], r["45"]),
                         (D("100000.00"), D("21370.00"), D("11398.00"), D("9972.00"), D("0.548"),
                          D("71240.00"), D("71240.00"), D("81212.00")))
        self.assertNotIn("46", r)

    def test_self_employed_housing_deduction_and_carryover(self):
        # All self-employment income: line 36 is zero. 42 = 130,000; Part IX: 46 = 18,200;
        # 47 = 30,000; 48 = 18,200. Carryover worksheet: 5,000 - 2,000 = 3,000, against
        # 30,000 - 18,200 = 11,800: line 49 3,000; line 50 21,200.
        r = form2555(income={"20a": "160000"}, qualifying_days=365, housing_expenses="45000",
                     self_employed_only=True, carryover_2024={"line46": "5000", "line48": "2000"},
                     reviewed=True)
        self.assertEqual((r["36"], r["42"], r["46"], r["47"], r["48"], r["49"], r["50"]),
                         (D("0.00"), D("130000.00"), D("18200.00"), D("30000.00"), D("18200.00"),
                          D("3000.00"), D("21200.00")))
        self.assertEqual(r["schedule1_line24j"], D("21200.00"))

    def test_line_44_and_refusals(self):
        r = form2555(income={"19": "50000"}, qualifying_days=365, line44="1000", reviewed=True)
        self.assertEqual((r["42"], r["43"], r["45"]), (D("50000.00"), D("50000.00"), D("49000.00")))
        with self.assertRaisesRegex(ValueError, "reviewed"):
            form2555(income={"19": "1"}, qualifying_days=365)
        with self.assertRaisesRegex(ValueError, "unknown lines"):
            form2555(income={"18": "1"}, qualifying_days=365, reviewed=True)
        with self.assertRaisesRegex(ValueError, "more than line 31"):
            form2555(income={"19": "1"}, qualifying_days=100, housing_expenses="10",
                     housing_locations=[{"days": 101}], reviewed=True)


class ForeignEarnedIncomeTaxWorksheet(unittest.TestCase):
    def test_stacking(self):
        # Line 15 40,000 + 148,200 = 188,200: 17,651 + 24% x 84,850 = 38,015; tax on 148,200 =
        # 17,651 + 24% x 44,850 = 28,415; line 6 9,600.
        r = form2555(income={"19": "150000"}, qualifying_days=365, housing_expenses="40000",
                     employer_provided="150000", reviewed=True)
        w = foreign_earned_income_tax(line15="40000", form2555_results=[r], filing_status="single")
        self.assertEqual((w["3"], w["4"], w["5"], w["6"]),
                         (D("188200.00"), D("38015.00"), D("28415.00"), D("9600.00")))

    def test_capital_gain_excess(self):
        # Line 15 1,000 with 2,000 of qualified dividends: excess 1,000 cuts line 2 to 1,000.
        # Line 3 51,000: ordinary 50,000 by the Tax Table (row 50,000-50,050, midpoint 50,025:
        # 5,919.50 -> 5,920) plus 1,000 at 15% (above the 48,350 zero-rate top) = 150: 6,070.
        # Line 5 on 50,000: 5,920. Line 6 150.
        r = form2555(income={"19": "50000"}, qualifying_days=365, reviewed=True)
        w = foreign_earned_income_tax(line15="1000", form2555_results=[r], filing_status="single",
                                      qualified_dividends="2000")
        self.assertEqual((w["capital_gain_excess"], w["3"], w["4"], w["5"], w["6"]),
                         (D("1000.00"), D("51000.00"), D("6070.00"), D("5920.00"), D("150.00")))


if __name__ == "__main__":
    unittest.main()


class ScheduleDTaxWorksheetRoute(unittest.TestCase):
    def test_capital_gain_excess_with_28_percent_gain(self):
        # Line 15 5,000; Schedule D lines 15 and 16 20,000, line 18 (28% gain) 20,000; excluded
        # 100,000: line 3 105,000. Excess 20,000 - 5,000 = 15,000 cuts line 9 to 5,000 and line 18
        # to 5,000, so line 13 is 0 and line 21 is 105,000: tax 17,651 + 24% x 1,650 = 18,047.
        # Line 5 on 100,000: 5,578.50 + 22% x 51,525 = 16,914. Line 6 1,133.
        from taxora.schedule_d_tax_worksheet import schedule_d_tax
        r = form2555(income={"19": "100000"}, qualifying_days=365, reviewed=True)
        tax = lambda l3: schedule_d_tax(l3, 0, 2000000, 2000000, 2000000, 0, "single", form_2555=True,
                                        feitw_form1040_line15=500000)
        w = foreign_earned_income_tax(line15="5000", form2555_results=[r], filing_status="single", line4_tax=tax)
        sd = w["schedule_d_tax_worksheet"]
        self.assertEqual((sd["capital_gain_excess"], sd["line_candidates"]["9"], sd["line_candidates"]["13"]),
                         ("15000.00", "5000.00", "0.00"))
        self.assertEqual((w["3"], w["4"], w["5"], w["6"]),
                         (D("105000.00"), D("18047.00"), D("16914.00"), D("1133.00")))

    def test_excess_with_unrecaptured_1250_refused(self):
        from taxora.schedule_d_tax_worksheet import schedule_d_tax
        with self.assertRaisesRegex(ValueError, "1250"):
            schedule_d_tax(10500000, 0, 2000000, 2000000, 0, 1000000, "single", form_2555=True,
                           feitw_form1040_line15=500000)
