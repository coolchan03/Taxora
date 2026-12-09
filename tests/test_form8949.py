import unittest
from taxora.form8949 import schedule_d_totals, box_totals, review_record, Form8949Error
from taxora.individual_payroll import WorkpaperError
from taxora.diagnostics import DiagnosticError
from taxora.individual_regular_tax import capital_amounts
from test_individual_regular_tax import cap

def row(box,proceeds,cost,adj="0",code=""):
    return dict(box=box,description="sample",proceeds=proceeds,cost=cost,adjustment=adj,code=code,reviewed=True)

class Form8949Tests(unittest.TestCase):
    def test_review_record_returns_schedule_d_totals(self):
        result = review_record({"rows": [row("A", "100.00", "40.00")]})
        self.assertEqual(result["schedule_d_16"], "60.00")
        self.assertEqual(result["form1040_line7a"], "60.00")
        carried = review_record({"rows": [], "line11": "500.00"})
        self.assertEqual(carried["carry_in_lines"]["11"], "500.00")
        self.assertEqual(carried["schedule_d_15"], "500.00")

    def test_review_record_limits_capital_loss_by_filing_status(self):
        result=review_record({"filing_status":"single","rows":[row("A","0.00","5000.00")]})
        self.assertEqual(result["schedule_d_16"],"-5000.00")
        self.assertEqual(result["schedule_d_21"],"-3000.00")
        self.assertEqual(result["form1040_line7a"],"-3000.00")
        mfs=review_record({"filing_status":"mfs","rows":[row("A","0.00","5000.00")]})
        self.assertEqual(mfs["form1040_line7a"],"-1500.00")

    def test_review_record_requires_filing_status_for_capital_loss(self):
        with self.assertRaises(Form8949Error):
            review_record({"rows":[row("A","0.00","5000.00")]})

    def test_review_record_refuses_unknown_fields(self):
        with self.assertRaises(Form8949Error):
            review_record({"rows": [], "unsupported": "1.00"})

    def test_box_totals_compute_gain_per_row_and_sum(self):
        t=box_totals([row("A","1000.00","800.00"),row("A","500.00","550.00")])
        self.assertEqual(t["A"],dict(proceeds="1500.00",cost="1350.00",adjustment="0.00",gain="150.00"))

    def test_adjustment_adds_to_gain_and_requires_code(self):
        t=box_totals([row("F","2000.00","1000.00","50.00","B")])
        self.assertEqual(t["F"]["gain"],"1050.00")
        with self.assertRaises(DiagnosticError) as ctx:
            box_totals([row("F","2000.00","1000.00","50.00","")])
        self.assertEqual(ctx.exception.diagnostic.form, "Form 8949")

    def test_negative_adjustment_allowed_with_code(self):
        t=box_totals([row("D","1000.00","1000.00","-25.00","W")])
        self.assertEqual(t["D"]["gain"],"-25.00")

    def test_unknown_box_rejected(self):
        with self.assertRaises(DiagnosticError):
            box_totals([row("M","1.00","1.00")])

    def test_negative_proceeds_rejected(self):
        with self.assertRaises(WorkpaperError):
            box_totals([row("A","-1.00","0.00")])

    def test_boxes_route_to_schedule_d_lines(self):
        r=schedule_d_totals([row("A","1000.00","800.00"),   # 1b short-term
                             row("B","500.00","600.00"),    # 2 short-term
                             row("C","300.00","100.00"),    # 3 short-term
                             row("D","2000.00","1500.00"),  # 8b long-term
                             row("E","900.00","400.00"),    # 9 long-term
                             row("F","100.00","300.00")])   # 10 long-term
        self.assertEqual(r["lines"]["1b"],"200.00")
        self.assertEqual(r["lines"]["2"],"-100.00")
        self.assertEqual(r["lines"]["3"],"200.00")
        self.assertEqual(r["lines"]["8b"],"500.00")
        self.assertEqual(r["lines"]["9"],"500.00")
        self.assertEqual(r["lines"]["10"],"-200.00")
        self.assertEqual(r["schedule_d_7"],"300.00")
        self.assertEqual(r["schedule_d_15"],"800.00")
        self.assertEqual(r["schedule_d_16"],"1100.00")

    def test_non_8949_entries_and_carryovers_flow_to_lines_7_and_15(self):
        r=schedule_d_totals([row("A","1000.00","800.00")],line1a="50.00",line4="10.00",
                            line5="-5.00",line6="-100.00",line8a="20.00",line11="30.00",
                            line12="0.00",line13="0.00",line14="-40.00")
        self.assertEqual(r["schedule_d_7"],"155.00")   # 200 + 50 + 10 - 5 - 100
        self.assertEqual(r["schedule_d_15"],"10.00")   # 20 + 30 - 40
        self.assertEqual(r["schedule_d_16"],"165.00")

    def test_no_transactions_gives_zero_schedule_d(self):
        r=schedule_d_totals([])
        self.assertEqual((r["schedule_d_7"],r["schedule_d_15"],r["schedule_d_16"]),("0.00","0.00","0.00"))

    def test_schedule_d_output_ties_to_existing_capital_gain_check(self):
        r=schedule_d_totals([row("A","1000.00","300.00"),row("D","500.00","2000.00")])
        net=r["schedule_d_16"]
        c=cap(mode="schedule_d",st=r["schedule_d_7"],lt=r["schedule_d_15"],net=net,seven=net)
        ordinary,qual,seven_out,eligible=capital_amounts(c,"single")
        self.assertEqual(eligible,0)  # net is a loss here: 700 - 1500 = -800
        self.assertEqual(seven_out,-80000)  # capital_amounts returns cents: net -800.00

    def test_mismatched_totals_are_rejected_by_capital_amounts(self):
        r=schedule_d_totals([row("A","1000.00","800.00")])
        c=cap(mode="schedule_d",st=r["schedule_d_7"],lt=r["schedule_d_15"],net="999.00",seven="999.00")
        with self.assertRaises(WorkpaperError):
            capital_amounts(c,"single")

if __name__=="__main__":
    unittest.main()
