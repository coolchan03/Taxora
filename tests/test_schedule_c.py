import unittest
from taxora.schedule_c import schedule_c, review_record, ScheduleCError
from taxora.diagnostics import DiagnosticError

def base(**kw):
    d=dict(gross_receipts="10000.00",returns="0.00",other_income="0.00",cogs="0.00",
           expenses={"8":"500.00","18":"200.00"},line27a="0.00",other_expenses=[],home_office="0.00")
    d.update(kw);return d

class ScheduleCTests(unittest.TestCase):
    def test_review_record_returns_profit(self):
        record = {**base(), "vehicle": None, "form8829": False, "part3": None}
        self.assertEqual(review_record(record)["line31"], "9300.00")

    def test_review_record_requires_complete_inputs(self):
        with self.assertRaises(ScheduleCError):
            review_record({"gross_receipts": "1.00"})

    def test_profit_flows_lines_1_to_31(self):
        r=schedule_c(**base())
        self.assertEqual(r["line3"],"10000.00"); self.assertEqual(r["line7"],"10000.00")
        self.assertEqual(r["line28"],"700.00"); self.assertEqual(r["line29"],"9300.00")
        self.assertEqual(r["line31"],"9300.00")

    def test_returns_reduce_line_3_and_cogs_reduces_gross_profit(self):
        r=schedule_c(**base(returns="500.00",cogs="2000.00"))
        self.assertEqual(r["line3"],"9500.00"); self.assertEqual(r["line5"],"7500.00")

    def test_other_expenses_part_v_flow_to_line_27b(self):
        r=schedule_c(**base(other_expenses=[("Bank fees","150.00"),("Licenses","50.00")]))
        self.assertEqual(r["line27b"],"200.00"); self.assertEqual(r["line28"],"900.00")

    def test_home_office_line_30_reduces_net_profit(self):
        r=schedule_c(**base(home_office="300.00",form8829=True))
        self.assertEqual(r["line31"],"9000.00")

    def test_loss_is_allowed_and_negative(self):
        r=schedule_c(**base(gross_receipts="100.00"))
        self.assertEqual(r["line31"],"-600.00")

    def test_returns_above_receipts_refused(self):
        with self.assertRaises(ScheduleCError):
            schedule_c(**base(returns="20000.00"))

    def test_unknown_expense_line_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            schedule_c(**base(expenses={"99":"1.00"}))
        self.assertEqual(ctx.exception.diagnostic.form, "Schedule C")

    def test_negative_expense_refused(self):
        with self.assertRaises(ScheduleCError):
            schedule_c(**base(expenses={"8":"-1.00"}))

if __name__=="__main__":
    unittest.main()


class ScheduleCPartsIVAndHomeTests(unittest.TestCase):
    def test_car_and_truck_line_9_requires_part_iv(self):
        with self.assertRaises(ScheduleCError):
            schedule_c(**base(expenses={"9":"1200.00"}))

    def test_car_and_truck_with_part_iv_accepted(self):
        r=schedule_c(**base(expenses={"8":"500.00","18":"200.00","9":"1200.00"},vehicle={"line43":"01/15/2025","miles_business":"8000",
                                                               "miles_total":"10000","evidence":True,"other_vehicle":False,
                                                               "available_off_duty":False}))
        self.assertEqual(r["line28"],"1900.00")

    def test_home_office_requires_form_8829(self):
        with self.assertRaises(ScheduleCError):
            schedule_c(**base(home_office="300.00"))

    def test_home_office_with_form_8829_accepted(self):
        r=schedule_c(**base(home_office="300.00",form8829=True))
        self.assertEqual(r["line31"],"9000.00")


class ScheduleCPartIIICogsTests(unittest.TestCase):
    def test_part_iii_computes_cogs_line_42(self):
        part3=dict(line35="1000.00",line36="5000.00",line37="2000.00",line38="500.00",line39="100.00",line41="800.00")
        r=schedule_c(gross_receipts="20000.00",returns="0.00",other_income="0.00",cogs=None,part3=part3,
                     expenses={},line27a="0.00",other_expenses=[],home_office="0.00")
        self.assertEqual(r["line4"],"7800.00"); self.assertEqual(r["line5"],"12200.00")

    def test_part_iii_and_cogs_together_refused(self):
        with self.assertRaises(ScheduleCError):
            schedule_c(gross_receipts="1.00",returns="0.00",other_income="0.00",cogs="1.00",part3={"line35":"0.00"},
                       expenses={},line27a="0.00",other_expenses=[],home_office="0.00")
