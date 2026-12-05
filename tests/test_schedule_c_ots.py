"""Schedule C (2025) checked against OpenTaxSolver 2025's Schedule C example.

Expected values are the numbers printed by OpenTaxSolver's taxsolve_US_1040_Sched_C_2025 run on
its synthetic example. Only numbers are used; no OpenTaxSolver files are copied. The vehicle and
Form 8829 detail are not computed by taxora.schedule_c, so placeholder presence values are passed
only to satisfy the module's required-input checks; this test asserts arithmetic lines only.
"""
import unittest

from taxora.schedule_c import schedule_c


class OpenTaxSolverScheduleC(unittest.TestCase):
    def test_example_lines_match(self):
        expenses = {"8": "655.56", "9": "13099.32", "10": "1813.19", "11": "0", "12": "0",
                    "13": "3195.00", "14": "0", "15": "1456.00", "16a": "2489.45", "16b": "0",
                    "17": "3220.54", "18": "1929.00", "19": "0", "20a": "5923.99", "20b": "819.11",
                    "21": "423.76", "22": "0", "23": "45.00", "24a": "500.00", "24b": "40.00",
                    "25": "787.44", "26": "11978.03"}
        vehicle = {"line43": "synthetic", "miles_business": "0", "miles_total": "0",
                   "evidence": "synthetic", "other_vehicle": "no", "available_off_duty": "no"}
        r = schedule_c(gross_receipts="64518.01", returns="1563.15", other_income="0",
                       cogs="12000.00", expenses=expenses, line27a="0",
                       other_expenses=[("48a", "380.34"), ("48b", "171.10")],
                       home_office="450.00", vehicle=vehicle, form8829=True)
        self.assertEqual(r["line3"], "62954.86")    # OTS L3
        self.assertEqual(r["line4"], "12000.00")    # OTS L4
        self.assertEqual(r["line5"], "50954.86")    # OTS L5
        self.assertEqual(r["line7"], "50954.86")    # OTS L7
        self.assertEqual(r["line27b"], "551.44")    # OTS L27b (= L48)
        self.assertEqual(r["line28"], "48926.83")   # OTS L28
        self.assertEqual(r["line29"], "2028.03")    # OTS L29
        self.assertEqual(r["line31"], "1578.03")    # OTS L31 (net profit)


if __name__ == "__main__":
    unittest.main()
