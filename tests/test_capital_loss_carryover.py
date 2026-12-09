import unittest
from taxora.capital_loss_carryover import carryover_2025,review_record
from taxora.individual_payroll import WorkpaperError
from taxora.diagnostics import DiagnosticError

class CapitalLossCarryoverTests(unittest.TestCase):
    def test_review_record(self):
        inputs={"f1040_line15":"20000.00","line21_loss":"3000.00","sd_line7":"-2000.00","sd_line15":"-4000.00"}
        self.assertEqual(review_record({"inputs":inputs})["line14"],"3000.00")
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(WorkpaperError):
            review_record({"inputs":{"f1040_line15":"0","line21_loss":"0","sd_line7":"0","sd_line15":"0","extra":"0"}})
    def test_no_loss_no_carryover(self):
        r=carryover_2025(f1040_line15="20000.00",line21_loss="0.00",sd_line7="1000.00",sd_line15="500.00")
        self.assertEqual(r,dict(line6="0.00",line14="0.00"))

    def test_loss_below_limit_on_line_21_without_schedule_d_loss(self):
        r=carryover_2025(f1040_line15="-5000.00",line21_loss="3000.00",sd_line7="-10000.00",sd_line15="0.00")
        self.assertEqual(r,dict(line6="10000.00",line14="0.00"))

    def test_short_and_long_term_carryovers_follow_worksheet(self):
        # Worksheet hand trace: L3=23000, L4=3000, L5=2000, L7=3000, L8=0;
        # L9=4000, L11=1000, L12=1000, L13=3000.
        r=carryover_2025(f1040_line15="20000.00",line21_loss="3000.00",sd_line7="-2000.00",sd_line15="-4000.00")
        self.assertEqual(r,dict(line6="0.00",line14="3000.00"))

    def test_short_term_carryover_when_long_term_is_gain(self):
        # L1=0, L2=3000, L3=3000, L4=3000, L5=5000, L6=1000, L7=4000, L8=1000.
        r=carryover_2025(f1040_line15="0.00",line21_loss="3000.00",sd_line7="-5000.00",sd_line15="1000.00")
        self.assertEqual(r,dict(line6="1000.00",line14="0.00"))

    def test_negative_line_21_loss_rejected(self):
        with self.assertRaises(DiagnosticError) as ctx:
            carryover_2025(f1040_line15="0.00",line21_loss="-3000.00",sd_line7="0.00",sd_line15="0.00")
        self.assertIsInstance(ctx.exception, WorkpaperError)
        self.assertEqual(ctx.exception.diagnostic.line, "Capital Loss Carryover Worksheet")

if __name__=="__main__":
    unittest.main()
