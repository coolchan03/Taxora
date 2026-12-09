import unittest
from taxora.farm_rental_4835 import farm_rental_4835, review_record, FarmRentalError
from taxora.diagnostics import DiagnosticError

class FarmRental4835Tests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"income":{"1":"100.00"},"expenses":{"8":"25.00"}})
        self.assertEqual(result["line32"],"75.00")
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(FarmRentalError):
            review_record({"income":{},"expenses":{},"extra":{}})
    def test_gross_income_minus_expenses_is_line_32(self):
        r=farm_rental_4835(income={"6":"1000.00","1":"2000.00"},expenses={"14":"500.00","23":"200.00"})
        self.assertEqual(r["line7"],"3000.00"); self.assertEqual(r["line31"],"700.00")
        self.assertEqual(r["line32"],"2300.00")

    def test_loss_is_negative(self):
        r=farm_rental_4835(income={"1":"100.00"},expenses={"14":"500.00"})
        self.assertEqual(r["line32"],"-400.00")

    def test_line_24_seeds_admitted(self):
        self.assertEqual(farm_rental_4835(income={"1":"10.00"},expenses={"24":"4.00"})["line32"],"6.00")

    def test_lines_26_27_and_19a_now_admitted(self):
        r=farm_rental_4835(income={"1":"100.00"},expenses={"26":"10.00","27":"5.00","19a":"20.00"})
        self.assertEqual(r["line31"],"35.00")

    def test_unbuilt_line_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            farm_rental_4835(income={"2a":"1.00"},expenses={})
        self.assertEqual(ctx.exception.diagnostic.line, "2a")

    def test_negative_amount_refused(self):
        with self.assertRaises(FarmRentalError):
            farm_rental_4835(income={"1":"-5.00"},expenses={})

if __name__=="__main__":
    unittest.main()
