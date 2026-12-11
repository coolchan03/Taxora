"""Item 84 draft: Louisiana IT-540 settlement lines (explicit inputs). Source: IT540WEB-BC-2025-F.pdf
(line 13, 22, 24, 25, 31, 32, 34, 39 printed rules). Line 19 and 20 are inputs (instructions not transcribed)."""
import unittest
from taxora.state_la import individual_settlement, LaInvalidInput


class LaSettlement(unittest.TestCase):
    def test_amount_owed(self):
        # line 11 = 3,000; line 12 = 0 -> line 13 = 3,000; line 19 = 3,000 -> line 22 = 3,000; line 24 = 3,000.
        # line 27 withholding 1,000 -> line 31 = 1,000; line 39 = 3,000 - 1,000 = 2,000; line 32 = 0.
        r = individual_settlement(line11="3000", line19="3000", line27="1000")
        self.assertEqual((r["line13"], r["line24"], r["line31"], r["line39"], r["line32"]),
                         ("3000", "3000", "1000", "2000", "0"))

    def test_overpayment_with_adjusted_line34(self):
        # line 24 = 1,000; line 31 = 1,500 -> line 32 = 500; line 33 = 200 -> line 34 = 300.
        r = individual_settlement(line11="1000", line19="1000", line27="1500", line33="200")
        self.assertEqual((r["line32"], r["line34"], r["line39"]), ("500", "300", "0"))

    def test_line25_defaults_to_line20(self):
        r = individual_settlement(line11="0", line19="0", line20="400", line27="0")
        self.assertEqual(r["line31"], "400")

    def test_negative_input_refused(self):
        with self.assertRaises(LaInvalidInput):
            individual_settlement(line11="-1", line19="0")


if __name__ == "__main__":
    unittest.main()


class LaSettlementTail(unittest.TestCase):
    # Lines 35-37 and 47 printed in IT540WEB-BC-2025-F.pdf: line 36 = line 34 minus line 35;
    # line 47 = add lines 39 through 46.
    def test_balance_due_line47(self):
        r = individual_settlement(line11="3000", line19="3000", line27="1000", line43="50", line44="100")
        self.assertEqual(r["line39"], "2000")
        self.assertEqual(r["line47"], "2150")

    def test_overpayment_refund_after_line37(self):
        # line 34 = 300 (overpayment 1,500 - 1,000 earlier example); line 35 = 100 -> line 36 = 200;
        # line 37 = 50 credited to 2026 -> refund 150.
        r = individual_settlement(line11="1000", line19="1000", line27="1500", line33="200", line35="100", line37="50")
        self.assertEqual((r["line36"], r["line37"], r["refund"]), ("200", "50", "150"))


class LaRefundableTotal(unittest.TestCase):
    # Line 18 printed: "Add lines 14 and 15 through 17" (IT540WEB-BC-2025-F.pdf).
    def test_line18_adds_refundable_lines(self):
        r = individual_settlement(line11="3000", line19="3000", line14="100", line15="0", line16="200", line17="50")
        self.assertEqual(r["line18"], "350")


class LaCreditScheduleIntegration(unittest.TestCase):
    def test_other_state_credit_flows_through_schedule_c_to_it540_tax_liability(self):
        from taxora.state_la_schedules import credit_for_taxes_paid_to_other_states, rollup
        workpaper = credit_for_taxes_paid_to_other_states(
            income_base=100000, line8=12500, line9d=5000, taxable_income=82500, louisiana_tax=2475,
            states=[
                {"state": "TX", "income": 30000, "net_tax_paid": 900, "eligible": True},
                {"state": "MS", "income": 10000, "net_tax_paid": 100, "eligible": True},
            ],
        )
        credits = rollup(schedule_c={"2": 50}, schedule_c_other_state=workpaper)
        settlement = individual_settlement(line11="2475", line12=credits["it540_line12"],
                                           line19="1582", line21="0")
        self.assertEqual(workpaper["line1b"], 843)
        self.assertEqual(credits["it540_line12"], "893.00")
        self.assertEqual(settlement["line13"], "1582.00")
