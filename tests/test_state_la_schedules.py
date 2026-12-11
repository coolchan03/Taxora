"""Louisiana credit schedules C, F, I, J roll-up (state item 3 draft). Source: IT540WEB-BC-2025-F.pdf printed totals."""
import unittest
from decimal import getcontext
from taxora.state_la_schedules import rollup, LaScheduleError, credit_for_taxes_paid_to_other_states


class LaSchedules(unittest.TestCase):
    def test_each_total_feeds_its_it540_line(self):
        r = rollup(schedule_c={"1B": "100.00", "2": "50.00"},
                   schedule_f={"1": "10.00", "8": "5.00"},
                   schedule_i={"1": "20.00", "5": "3.00"},
                   schedule_j={"2": "7.00", "15": "1.00"})
        self.assertEqual((r["it540_line12"], r["it540_line17"], r["it540_line26"], r["it540_line21"]),
                         ("150.00", "15.00", "23.00", "8.00"))

    def test_schedule_c_line6_excludes_line6_and_up(self):
        with self.assertRaises(LaScheduleError):
            rollup(schedule_c={"6": "1.00"})

    def test_schedule_j_range_enforced(self):
        with self.assertRaises(LaScheduleError):
            rollup(schedule_j={"16": "1.00"})

    def test_negative_refused(self):
        with self.assertRaises(LaScheduleError):
            rollup(schedule_f={"1": "-1.00"})

    def test_other_state_credit_uses_deduction_allocation_and_lesser_of_limit(self):
        out = credit_for_taxes_paid_to_other_states(
            income_base=100000, line8=12500, line9d=5000, taxable_income=82500, louisiana_tax=2475,
            states=[
                {"state": "TX", "income": 30000, "net_tax_paid": 900, "eligible": True},
                {"state": "MS", "income": 10000, "net_tax_paid": 100, "eligible": True},
            ],
        )
        self.assertEqual(out["line1a"], 1000)
        self.assertEqual(out["line1b"], 843)
        self.assertEqual(out["rows"][0]["column4_deductions"], 5250)
        self.assertEqual(out["rows"][0]["column7_louisiana_tax"], 743)
        rolled = rollup(schedule_c={"2": 50}, schedule_c_other_state=out)
        self.assertEqual(rolled["it540_line12"], "893.00")
        self.assertEqual(rolled["schedule_c_line1a"], "1000.00")

    def test_other_state_credit_rounds_percentages_then_dollar_amounts(self):
        out = credit_for_taxes_paid_to_other_states(
            income_base=100000, line8=12500, line9d=5000, taxable_income=82500, louisiana_tax=2475,
            states=[{"state": "AR", "income": 3333, "net_tax_paid": 100, "eligible": True}],
        )
        row = out["rows"][0]
        self.assertEqual(row["column3_income_ratio_percent"], "3.33")
        self.assertEqual(row["column4_deductions"], 583)
        self.assertEqual(row["column5_taxable_income"], 2750)
        self.assertEqual(row["column6_taxable_income_ratio_percent"], "3.33")
        self.assertEqual(row["column7_louisiana_tax"], 82)
        self.assertEqual(row["column9_credit"], 82)

    def test_other_state_credit_refuses_unqualified_state_and_overallocated_income(self):
        args = dict(income_base=100000, line8=12500, line9d=5000, taxable_income=82500, louisiana_tax=2475)
        with self.assertRaises(LaScheduleError):
            credit_for_taxes_paid_to_other_states(**args, states=[
                {"state": "XX", "income": 1000, "net_tax_paid": 10, "eligible": False}])
        with self.assertRaises(LaScheduleError):
            credit_for_taxes_paid_to_other_states(**args, states=[
                {"state": "TX", "income": 100001, "net_tax_paid": 10, "eligible": True}])

    def test_other_state_credit_requires_reviewed_eligibility_and_unique_states(self):
        args = dict(income_base=100000, line8=12500, line9d=5000, taxable_income=82500, louisiana_tax=2475)
        row = {"state": "TX", "income": 1000, "net_tax_paid": 10, "eligible": True}
        with self.assertRaises(LaScheduleError):
            credit_for_taxes_paid_to_other_states(**args, states=[dict(row, eligible="yes")])
        with self.assertRaises(LaScheduleError):
            credit_for_taxes_paid_to_other_states(**args, states=[row, row])

    def test_other_state_credit_must_match_typed_schedule_c_amount(self):
        result = credit_for_taxes_paid_to_other_states(
            income_base=100000, line8=12500, line9d=5000, taxable_income=82500, louisiana_tax=2475,
            states=[{"state": "TX", "income": 30000, "net_tax_paid": 900, "eligible": True}],
        )
        self.assertEqual(rollup(schedule_c={"1A": "900", "1B": "743"},
                                schedule_c_other_state=result)["it540_line12"], "743.00")
        with self.assertRaises(LaScheduleError):
            rollup(schedule_c={"1B": "742"}, schedule_c_other_state=result)

    def test_other_state_credit_is_independent_of_process_decimal_precision(self):
        original = getcontext().prec
        try:
            getcontext().prec = 6
            result = credit_for_taxes_paid_to_other_states(
                income_base=100000, line8=12500, line9d=5000, taxable_income=82500, louisiana_tax=2475,
                states=[{"state": "TX", "income": 30000, "net_tax_paid": 900, "eligible": True}],
            )
        finally:
            getcontext().prec = original
        self.assertEqual(result["rows"][0]["column7_louisiana_tax"], 743)
        self.assertEqual(result["sources"][1]["sha256"],
                         "e59623e11af3ac7138f513c5b7a3fe130a009af7041b17fd36b1510707e97e6c")


if __name__ == "__main__":
    unittest.main()
