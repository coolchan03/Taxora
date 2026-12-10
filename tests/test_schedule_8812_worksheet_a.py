"""Schedule 8812 Credit Limit Worksheet A (2025), cross-checked against OpenTaxSolver 2025.

OpenTaxSolver's Form_8812_example (taxsolve_f8812_2025) prints Schedule 8812 line 13 = 100.00
with tax 100.00 and no Schedule 3 credits, the same case test_individual_credits_ots.py uses.
Only the printed numbers are used here; no OpenTaxSolver files are copied.
"""
import unittest

from taxora.schedule_8812_worksheet_a import Schedule8812WorksheetAError, credit_limit_worksheet_a as wa


class CreditLimitWorksheetA(unittest.TestCase):
    def test_ots_example_line13(self):
        r = wa(line18_tax="100.00")
        self.assertEqual(r["5"], "100.00")  # OTS Form 8812 example line 13

    def test_schedule3_lines_are_subtracted(self):
        r = wa(line18_tax="1500.00", schedule3={"3": "500.00", "6d": "200.00"})
        self.assertEqual((r["2"], r["3"], r["5"]), ("700.00", "800.00", "800.00"))

    def test_all_schedule3_keys_summed(self):
        keys = {"1": "10", "2": "20", "3": "30", "4": "40", "5b": "50",
                "6d": "60", "6f": "70", "6l": "80", "6m": "90"}
        r = wa(line18_tax="1000.00", schedule3={k: v + ".00" for k, v in keys.items()})
        self.assertEqual(r["2"], "450.00")
        self.assertEqual(r["5"], "550.00")

    def test_worksheet_b_not_needed_without_child_ctc(self):
        r = wa(line18_tax="900.00", schedule8812_line4_count=0, worksheet_b_credits_claimed=("8396",))
        self.assertEqual((r["4"], r["5"]), ("0.00", "900.00"))

    def test_worksheet_b_not_needed_without_listed_credit(self):
        r = wa(line18_tax="900.00", schedule8812_line4_count=2, worksheet_b_credits_claimed=())
        self.assertEqual(r["5"], "900.00")

    def test_worksheet_b_refused_when_required(self):
        for credit in ("8396", "8839", "5695_part_1", "8859"):
            with self.subTest(credit=credit):
                with self.assertRaises(Schedule8812WorksheetAError):
                    wa(line18_tax="900.00", schedule8812_line4_count=1,
                       worksheet_b_credits_claimed=(credit,))

    def test_negative_line3_refused(self):
        with self.assertRaises(Schedule8812WorksheetAError):
            wa(line18_tax="100.00", schedule3={"1": "150.00"})

    def test_unknown_schedule3_line_refused(self):
        with self.assertRaises(Schedule8812WorksheetAError):
            wa(line18_tax="100.00", schedule3={"7": "1.00"})

    def test_bad_money_refused(self):
        with self.assertRaises(Schedule8812WorksheetAError):
            wa(line18_tax="1e3")

    def test_negative_line4_count_refused(self):
        with self.assertRaises(Schedule8812WorksheetAError):
            wa(line18_tax="100.00", schedule8812_line4_count=-1)


if __name__ == "__main__":
    unittest.main()
