"""Form 1040 (2025) line arithmetic from 1z through 37, given line inputs. Synthetic values only."""
import unittest

from taxora.form1040_chain import chain, review_record, ChainError
from taxora.diagnostics import DiagnosticError


class ChainTests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"lines":self.base(),"schedule2":None})
        self.assertEqual(result["9"],"103500.00")
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(ChainError):
            review_record({"lines":self.base(),"schedule2":None,"extra":{}})
    def base(self, **over):
        v = {"1z": "100000.00", "2b": "1000.00", "3b": "500.00", "4b": "0", "5b": "0",
             "6b": "0", "7a": "2000.00", "8": "0", "10": "3000.00", "12e": "15750.00",
             "13a": "0", "13b": "0", "16": "10000.00", "17": "0", "19": "0", "20": "0",
             "23": "0", "25d": "12000.00", "26": "0", "27a": "0", "28": "0", "29": "0",
             "30": "0", "31": "0"}
        v.update(over)
        return v

    def test_total_income_and_agi(self):
        r = chain(self.base())
        self.assertEqual(r["9"], "103500.00")   # 100000+1000+500+2000
        self.assertEqual(r["11a"], "100500.00")  # 103500-3000

    def test_taxable_income_floors_at_zero(self):
        r = chain(self.base(**{"1z": "1000.00", "2b": "0", "3b": "0", "7a": "0",
                               "10": "0", "12e": "15750.00"}))
        self.assertEqual(r["15"], "0.00")

    def test_tax_and_total_tax(self):
        r = chain(self.base())
        # 14 = 12e + 13a + 13b; 15 = 11a - 14; 16 = tax; 18 = 16 + 17; 22 = 18 - 21 floored; 24 = 22 + 23
        self.assertEqual(r["14"], "15750.00")
        self.assertEqual(r["15"], "84750.00")
        self.assertEqual(r["18"], "10000.00")
        self.assertEqual(r["24"], "10000.00")

    def test_refund_when_payments_exceed_tax(self):
        r = chain(self.base())
        # 33 = 25d + 26 + 32 = 12000; 34 = 33 - 24 = 2000 overpaid; 35a is the refund
        self.assertEqual(r["33"], "12000.00")
        self.assertEqual(r["34"], "2000.00")
        self.assertEqual(r["37"], "0.00")

    def test_amount_owed_when_tax_exceeds_payments(self):
        r = chain(self.base(**{"25d": "4000.00"}))
        self.assertEqual(r["37"], "6000.00")
        self.assertEqual(r["34"], "0.00")

    def test_line32_sums_refundable_credits(self):
        r = chain(self.base(**{"27a": "100.00", "28": "200.00", "29": "300.00", "30": "400.00", "31": "500.00"}))
        self.assertEqual(r["32"], "1500.00")

    def test_line19_plus_20_and_line21(self):
        r = chain(self.base(**{"19": "2000.00", "20": "300.00"}))
        self.assertEqual(r["21"], "2300.00")
        self.assertEqual(r["22"], "7700.00")

    def test_missing_input_is_refused_not_zeroed(self):
        v = self.base()
        del v["16"]
        with self.assertRaises(ChainError):
            chain(v)

    def test_negative_input_refused(self):
        with self.assertRaises(ChainError):
            chain(self.base(**{"2b": "-1.00"}))

    def test_capital_loss_and_other_income_loss_are_valid(self):
        result=chain(self.base(**{"7a":"-3000.00","8":"-500.00"}))
        self.assertEqual(result["9"],"98000.00")

    def test_unknown_line_refused(self):
        with self.assertRaises(ChainError):
            chain(self.base(**{"99": "1.00"}))

    def test_refusal_has_form_diagnostic(self):
        with self.assertRaises(DiagnosticError) as ctx:
            chain(self.base(**{"2b": "bad"}))
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040")
        self.assertEqual(ctx.exception.diagnostic.line, "2b")


if __name__ == "__main__":
    unittest.main()
