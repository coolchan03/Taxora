import unittest
from taxora.schedule_b import schedule_b, review_record, ScheduleBError
from taxora.diagnostics import DiagnosticError

class ScheduleBTests(unittest.TestCase):
    def test_review_record_returns_interest_and_dividend_totals(self):
        result = review_record({"interest": [("Bank", "100.00")], "excludable": "0.00",
                                "dividends": [("Fund", "50.00")], "part3": None})
        self.assertEqual(result["line4"], "100.00")
        self.assertEqual(result["line6"], "50.00")

    def test_review_record_requires_exact_fields(self):
        with self.assertRaises(ScheduleBError):
            review_record({"interest": []})

    def test_small_interest_and_dividends_totals(self):
        r=schedule_b(interest=[("Bank A","400.00"),("Bank B","200.00")],excludable="0.00",
                     dividends=[("Fund X","300.00")])
        self.assertEqual(r["line2"],"600.00"); self.assertEqual(r["line4"],"600.00")
        self.assertEqual(r["line6"],"300.00"); self.assertFalse(r["part3_required"])

    def test_excludable_interest_subtracted(self):
        r=schedule_b(interest=[("Treasury","1000.00")],excludable="250.00",dividends=[])
        self.assertEqual(r["line4"],"750.00")

    def test_excludable_more_than_interest_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            schedule_b(interest=[("A","10.00")],excludable="20.00",dividends=[])
        self.assertEqual(ctx.exception.diagnostic.form, "Schedule B")

    def test_over_1500_requires_part_three_answers(self):
        with self.assertRaises(ScheduleBError):
            schedule_b(interest=[("A","1600.00")],excludable="0.00",dividends=[])

    def test_over_1500_with_answers_accepted(self):
        r=schedule_b(interest=[("A","1600.00")],excludable="0.00",dividends=[],
                     part3={"7a":False,"8":False})
        self.assertTrue(r["part3_required"]); self.assertEqual(r["line4"],"1600.00")

    def test_foreign_account_yes_requires_fincen_answer(self):
        with self.assertRaises(ScheduleBError):
            schedule_b(interest=[("A","1600.00")],excludable="0.00",dividends=[],
                       part3={"7a":True,"8":False})

    def test_negative_or_blank_amount_refused(self):
        with self.assertRaises(ScheduleBError):
            schedule_b(interest=[("A","-1.00")],excludable="0.00",dividends=[])

if __name__=="__main__":
    unittest.main()
