"""Form 8990 checked against the Form 1065 return (synthetic, hand-checked; f8990/i8990 2025, i1065 2025
line 13e code K and box 20 codes AE and AF)."""
from decimal import Decimal as D
import unittest

from taxora.form1065_return import build
from taxora.individual_payroll import WorkpaperError
from test_form1065_return import return_input


def form8990(**over):
    out = {"current_business_interest": "0.00", "floor_plan_interest": "0.00", "business_interest_income": "0.00",
           "excepted_interest_expense": "0.00", "avg_gross_receipts": "40000000", "tax_shelter": False,
           "adjustments": {}, "partners": {"A": {"AE": "40500.00", "AF": "0.00"}, "B": {"AE": "40500.00", "AF": "0.00"}}}
    out.update(over)
    return out


class InTheReturn(unittest.TestCase):
    def test_excess_taxable_income_to_box_20_ae(self):
        # Line 6 = Analysis line 1 81,000 - line 4c 0; no interest, so ATI 81,000, line 26 24,300, line 33 0,
        # line 34 24,300, line 35 1, line 36 excess taxable income 81,000, shared 40,500 each.
        q = return_input()
        q["form_8990"] = form8990()
        r = build(q)["forms"]["form_8990"]
        self.assertEqual(r["part_ii"]["36"], D("81000.00"))
        self.assertEqual(r["k1_box20_163j"]["A"]["AE"], D("40500.00"))
        self.assertEqual(r["schedule_k_13e_code_k"], D("0.00"))

    def test_refusals(self):
        q = return_input()
        q["form_8990"] = form8990(partners={"A": {"AE": "40000.00", "AF": "0.00"}, "B": {"AE": "40500.00", "AF": "0.00"}})
        with self.assertRaises(WorkpaperError):     # AE shares don't add up to line 36
            build(q)
        q["form_8990"] = form8990(current_business_interest="1000.00")
        with self.assertRaises(WorkpaperError):     # page 1 line 15 is 0, not the 1,000 allowed
            build(q)
        q["form_8990"] = form8990(adjustments={"9": "1.00"})
        with self.assertRaises(WorkpaperError):     # a partnership has no NOL deduction
            build(q)


if __name__ == "__main__":
    unittest.main()
