import unittest
from taxora.diagnostics import DiagnosticError
from taxora.hoa_qualification import evaluate
from taxora.hoa_payments import settle
from taxora.hoa_income_classification import classify, IncomeItem

def ok(**kw):
    base=dict(gross_income="1000.00",exempt_function_income="700.00",expenditures="500.00",qualifying_expenditures="450.00")
    base.update(kw);return base

class HoaDiagnosticTests(unittest.TestCase):
    def assertDiagnostic(self,fn,line):
        with self.assertRaises(DiagnosticError) as cm:
            fn()
        self.assertIsInstance(cm.exception,ValueError)  # existing callers still catch ValueError
        d=cm.exception.diagnostic
        self.assertEqual(d.form,"Form 1120-H")
        self.assertEqual(d.line,line)
        self.assertTrue(d.message)
        self.assertTrue(d.fix)
        self.assertEqual(d.severity,"blocker")

    def test_missing_gross_income_names_line_and_fix(self):
        self.assertDiagnostic(lambda: evaluate(**ok(gross_income=None)),"Item B")

    def test_negative_amount_names_line(self):
        self.assertDiagnostic(lambda: evaluate(**ok(expenditures="-1.00")),"Item C")

    def test_exempt_income_above_gross_names_line(self):
        self.assertDiagnostic(lambda: evaluate(**ok(exempt_function_income="2000.00")),"Item B")

    def test_qualifying_above_total_names_line(self):
        self.assertDiagnostic(lambda: evaluate(**ok(qualifying_expenditures="600.00")),"Item C")

    def test_payment_negative_amount_has_diagnostic(self):
        with self.assertRaises(DiagnosticError) as cm:
            settle(line22="0.00",estimated="-5.00")
        d=cm.exception.diagnostic
        self.assertEqual(d.form,"Form 1120-H")
        self.assertTrue(d.fix)

    def test_unclassified_income_has_diagnostic(self):
        with self.assertRaises(DiagnosticError) as cm:
            classify("condominium",[IncomeItem(label="Misc",category="bogus",amount="10.00")])
        d=cm.exception.diagnostic
        self.assertEqual((d.form,d.line),("Form 1120-H","Item B"))
        self.assertIn("documented category",d.message)
        self.assertTrue(d.fix)

if __name__=="__main__":
    unittest.main()
