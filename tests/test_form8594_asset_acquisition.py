import unittest
from decimal import Decimal as D

from taxora.form8594_asset_acquisition import original_statement, supplemental_statement

FMV = {"I": "10000", "II": "5000", "III": "20000", "IV": "30000", "V": "100000", "VI": "40000"}


def orig(total="500000", **kw):
    return original_statement(total_consideration=total, class_fmv=kw.pop("class_fmv", FMV), reviewed=True, **kw)


class Form8594Tests(unittest.TestCase):
    def test_full_residual_to_goodwill(self):
        r = orig()
        # I..VI sum to 205,000; residual 295,000 to Class VII
        self.assertEqual(r["class_vii_residual"], D("295000.00"))
        self.assertEqual(r["rows"]["VI_VII"]["allocation"], D("335000.00"))
        self.assertEqual(r["total_allocation"], D("500000.00"))

    def test_shortfall_stops_in_class_order(self):
        # 10,000 class I, then 5,000 II, 20,000 III, 30,000 IV, 25,000 of 100,000 V, nothing left
        r = orig(total="90000")
        self.assertEqual(r["rows"]["V"]["allocation"], D("25000.00"))
        self.assertEqual(r["rows"]["VI_VII"]["allocation"], D("0.00"))
        self.assertEqual(r["total_allocation"], D("90000.00"))

    def test_class_vii_fmv_shown_in_total(self):
        r = orig(class_vii_fmv="295000")
        self.assertEqual(r["rows"]["VI_VII"]["fmv"], D("335000.00"))
        self.assertEqual(r["total_fmv"], D("500000.00"))

    def test_supplement_increase_goes_to_vii(self):
        prev = {"I": "10000", "II": "5000", "III": "20000", "IV": "30000", "V": "100000", "VI_VII": "335000"}
        s = supplemental_statement(previous_allocation=prev, new_total_consideration="550000", class_fmv=FMV, reviewed=True)
        self.assertEqual(s["rows"]["VI_VII"]["change"], D("50000.00"))
        self.assertEqual(s["rows"]["V"]["change"], D("0.00"))
        self.assertEqual(s["total_change"], D("50000.00"))

    def test_supplement_decrease_reduces_vii_then_up(self):
        prev = {"I": "10000", "II": "5000", "III": "20000", "IV": "30000", "V": "100000", "VI_VII": "335000"}
        s = supplemental_statement(previous_allocation=prev, new_total_consideration="150000", class_fmv=FMV, reviewed=True)
        # new: I 10000, II 5000, III 20000, IV 30000, V 85000, VI 0
        self.assertEqual(s["rows"]["V"]["redetermined"], D("85000.00"))
        self.assertEqual(s["rows"]["VI_VII"]["redetermined"], D("0.00"))
        self.assertEqual(s["total_change"], D("-350000.00"))

    def test_refusals(self):
        for call in (lambda: orig(total="5000"), lambda: orig(class_fmv={"VII": "1"}),
                     lambda: orig(class_fmv={"I": "-1"}), lambda: original_statement(
                         total_consideration="1", class_fmv={}, reviewed=False)):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
