import unittest
from taxora.form8824_part3 import part3
from taxora.individual_payroll import WorkpaperError

# Instructions' Taylor example: gives up a building (basis 100,000, mortgage 80,000) with 35,000 of 1245 property,
# receives a 250,000 building, 40,000 cash and assumes a 150,000 mortgage.
TAYLOR = dict(basis_like_kind_given="100000", fmv_like_kind_received="250000", cash_received="40000",
              liabilities_assumed_by_other="80000", liabilities_assumed_by_you="150000",
              fmv_non_1245_like_kind_received="250000", line22_character="1231", reviewed=True)


class Form8824Part3Tests(unittest.TestCase):
    def test_taylor_example_35000_recapture(self):
        r = part3(section_1245_recapture="35000", **TAYLOR)
        L = r["lines"]
        self.assertEqual((L["15"], L["17"], L["18"], L["19"], L["20"]), ("40000.00", "290000.00", "170000.00", "120000.00", "40000.00"))
        self.assertEqual((L["21"], L["22"], L["23"], L["24"], L["25"]), ("35000.00", "5000.00", "40000.00", "80000.00", "170000.00"))
        self.assertEqual((r["to_form_4797_line_16"], r["to_form_4797_line_5"]), ("35000.00", "5000.00"))

    def test_taylor_example_50000_recapture(self):
        L = part3(section_1245_recapture="50000", **TAYLOR)["lines"]
        self.assertEqual((L["21"], L["22"], L["23"], L["24"]), ("50000.00", "0.00", "50000.00", "70000.00"))

    def test_lines_25a_to_25c(self):
        # i8824 2025: Taylor's 170,000 all goes on line 25a (only section 1250 property received). With a
        # 200,000 / 50,000 split of the 250,000 FMV: 25a = 170,000 x 200/250 = 136,000, 25b = 34,000.
        r = part3(section_1245_recapture="35000", fmv_received_by_class={"25a": "250000"}, **TAYLOR)
        self.assertEqual(r["lines_25a_25c"], {"25a": "170000.00", "25b": "0.00", "25c": "0.00"})
        r = part3(section_1245_recapture="35000", fmv_received_by_class={"25a": "200000", "25b": "50000"}, **TAYLOR)
        self.assertEqual(r["lines_25a_25c"], {"25a": "136000.00", "25b": "34000.00", "25c": "0.00"})
        with self.assertRaises(WorkpaperError):
            part3(section_1245_recapture="35000", fmv_received_by_class={"25a": "200000"}, **TAYLOR)

    def test_finley_example_cash_paid_offsets_liabilities(self):
        # i8824 2025 Finley: gives a 250,000 building (basis 175,000) subject to a 150,000 mortgage, receives Taylor's
        # 220,000 building (55,000 section 1245, 165,000 section 1250), assumes 80,000 and pays 40,000. Line 15 =
        # 150,000 - 80,000 - 40,000 = 30,000; line 25 = 175,000: 131,250 on 25a and 43,750 on 25b.
        r = part3(basis_like_kind_given="175000", fmv_like_kind_received="220000", cash_paid="40000",
                  liabilities_assumed_by_other="150000", liabilities_assumed_by_you="80000", line22_character="1231",
                  fmv_received_by_class={"25a": "165000", "25b": "55000"}, reviewed=True)
        self.assertEqual((r["lines"]["15"], r["lines"]["20"], r["lines"]["25"]), ("30000.00", "30000.00", "175000.00"))
        self.assertEqual(r["lines_25a_25c"], {"25a": "131250.00", "25b": "43750.00", "25c": "0.00"})

    def test_loss_exchange_has_no_recognized_gain(self):
        r = part3(**dict(TAYLOR, cash_received="0", liabilities_assumed_by_other="0", liabilities_assumed_by_you="0",
                         basis_like_kind_given="300000", fmv_like_kind_received="250000"))
        self.assertEqual((r["lines"]["19"], r["lines"]["20"], r["lines"]["23"], r["lines"]["24"]),
                         ("-50000.00", "0.00", "0.00", "-50000.00"))

    def test_other_property_given_up_is_a_sale(self):
        r = part3(fmv_other_given="8000", basis_other_given="5000", **TAYLOR)
        self.assertEqual(r["line_14_reported_as_sale"], "3000.00")

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            part3(**dict(TAYLOR, reviewed=False))
        with self.assertRaises(WorkpaperError):
            part3(**dict(TAYLOR, line22_character="ordinary"))
        for flag in ("other_recapture_property", "installment_method", "used_as_home", "related_party"):
            with self.subTest(flag=flag), self.assertRaises(WorkpaperError):
                part3(**dict(TAYLOR, **{flag: True}))


if __name__ == "__main__":
    unittest.main()
