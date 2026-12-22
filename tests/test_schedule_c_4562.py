"""Form 4562 Part VI line 44 and Section C wired into Schedule C (Form 1040), 2025.

Sources: Instructions for Form 4562 (2025) page 19 line 44 ("Other Deductions or Other
Expenses"); Instructions for Schedule C (2025) page 16 Part V line 48 ("Amortization.
Include amortization in this part."); printed Schedule C (2025) page 2 Part V (9 rows,
line 48 "Total other expenses. Enter here and on line 27b").
"""
import unittest
from decimal import Decimal

from taxora.schedule_c import ScheduleCError, schedule_c


def base(**kw):
    data = dict(gross_receipts="10000.00", returns="0.00", other_income="0.00", cogs="0.00",
                expenses={"8": "500.00", "18": "200.00"}, line27a="0.00", other_expenses=[],
                home_office="0.00")
    data.update(kw)
    return data


def amortization_row():
    """18,000 of startup costs over 180 months from 2025-07-01: July-December = 6 months -> 600.00."""
    return {"description": "Startup costs", "date_amortization_begins": "2025-07-01",
            "amortizable_amount": "18000.00", "code_section": "195", "period_months": 180,
            "percentage": None}


SECTION_C = {"answers": {"37": "No", "38": "No", "39": "No", "40": "Yes", "41": "No"}}


class ScheduleC4562Tests(unittest.TestCase):
    def test_line44_is_added_to_part_v_line48_and_line27b(self):
        rows = [("Bank fees", "150.00")]
        r = schedule_c(**base(other_expenses=rows,
                              form4562_amortization={"part_vi": {"current_year": [amortization_row()]}}))
        # Part V: 150 bank fees + 600 amortization = 750 (line 48); line 28 = 700 + 750 = 1,450.
        self.assertEqual(r["line27b"], "750.00")
        self.assertEqual(r["line28"], "1450.00")
        self.assertEqual(r["line31"], "8550.00")
        self.assertEqual(r["form4562_amortization"]["line44"], "600.00")
        self.assertEqual(r["form4562_amortization"]["part_vi"]["line42"][0]["f"], "600.00")
        self.assertEqual(len(rows), 1)  # the caller's list is not changed

    def test_part_vi_only_makes_other_expenses_the_base(self):
        # No other expenses given: line 27b and line 28 carry only the 600 amortization.
        r = schedule_c(**base(form4562_amortization={"part_vi": {"current_year": [amortization_row()]}}))
        self.assertEqual((r["line27b"], r["line28"], r["line31"]), ("600.00", "1300.00", "8700.00"))

    def test_section_c_records_exceptions_without_changing_any_amount(self):
        r = schedule_c(**base(form4562_amortization={"section_c": SECTION_C}))
        self.assertEqual((r["line27b"], r["line28"], r["line31"]), ("0.00", "700.00", "9300.00"))
        extras = r["form4562_amortization"]
        self.assertEqual(extras["line44"], "0.00")
        self.assertIsNone(extras["part_vi"])
        self.assertEqual(extras["section_c"]["exceptions"], ["40"])
        self.assertTrue(extras["section_c"]["skip_section_b_for_covered_vehicles"])

    def test_both_part_vi_and_section_c(self):
        r = schedule_c(**base(form4562_amortization={
            "part_vi": {"current_year": [amortization_row()]}, "section_c": SECTION_C}))
        self.assertEqual(r["line27b"], "600.00")
        self.assertEqual(r["form4562_amortization"]["section_c"]["exceptions"], ["40"])

    def test_bad_rows_are_refused(self):
        bad = dict(amortization_row(), percentage="0.10")
        with self.assertRaisesRegex(ScheduleCError, "Form 4562 amortization"):
            schedule_c(**base(form4562_amortization={"part_vi": {"current_year": [bad]}}))
        with self.assertRaisesRegex(ScheduleCError, "Form 4562 amortization"):
            schedule_c(**base(form4562_amortization={"part_vi": {"current_year": [amortization_row()]},
                                                     "unknown": 1}))
        with self.assertRaisesRegex(ScheduleCError, "Form 4562 amortization"):
            schedule_c(**base(form4562_amortization={"section_c": {"answers": {"37": "Yes"}}}))

    def test_tax_year_2024_refuses_the_2025_pinned_input(self):
        with self.assertRaisesRegex(ScheduleCError, "not verified for tax year 2024"):
            schedule_c(**base(form4562_amortization={"part_vi": {"current_year": [amortization_row()]}}),
                       tax_year=2024)
        # Without Form 4562, 2024 uses its own line layout: Form 7205 is line 27b.
        inputs = base()
        inputs["line27b"] = inputs.pop("line27a")
        self.assertEqual(schedule_c(**inputs, tax_year=2024)["line31"], "9300.00")

    def test_existing_form_4562_row_refuses_double_counting(self):
        rows = [("Amortization from Form 4562, line 44", "600.00")]
        with self.assertRaisesRegex(ScheduleCError, "already lists a Form 4562 amortization row"):
            schedule_c(**base(other_expenses=rows,
                              form4562_amortization={"part_vi": {"current_year": [amortization_row()]}}))
        # Section C alone adds no row, so an existing row is not a conflict.
        r = schedule_c(**base(other_expenses=rows, form4562_amortization={"section_c": SECTION_C}))
        self.assertEqual(r["line27b"], "600.00")
        self.assertEqual(r["line28"], "1300.00")

    def test_nine_printed_part_v_rows_limit(self):
        eight = [(f"Item {n}", "10.00") for n in range(1, 9)]
        r = schedule_c(**base(other_expenses=eight,
                              form4562_amortization={"part_vi": {"current_year": [amortization_row()]}}))
        self.assertEqual(r["line27b"], "680.00")  # 8 rows (80) + 600 amortization
        nine = [(f"Item {n}", "10.00") for n in range(1, 10)]
        with self.assertRaisesRegex(ScheduleCError, "9 printed other-expense rows"):
            schedule_c(**base(other_expenses=nine,
                              form4562_amortization={"part_vi": {"current_year": [amortization_row()]}}))
        # Section C alone adds no row, so nine rows still compute.
        r = schedule_c(**base(other_expenses=nine, form4562_amortization={"section_c": SECTION_C}))
        self.assertEqual(r["line27b"], "90.00")

    def test_result_shape_without_the_input_is_unchanged(self):
        r = schedule_c(**base(other_expenses=[("Bank fees", "150.00")]))
        self.assertNotIn("form4562_amortization", r)
        self.assertEqual((r["line27b"], r["line28"]), ("150.00", "850.00"))
        self.assertEqual(Decimal(r["line31"]), Decimal("9150.00"))


if __name__ == "__main__":
    unittest.main()
