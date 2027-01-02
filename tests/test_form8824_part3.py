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

    def test_loss_exchange_has_no_recognized_gain(self):
        r = part3(**dict(TAYLOR, cash_received="0", liabilities_assumed_by_other="0", liabilities_assumed_by_you="0",
                         basis_like_kind_given="300000", fmv_like_kind_received="250000"))
        self.assertEqual((r["lines"]["19"], r["lines"]["20"], r["lines"]["23"], r["lines"]["24"]),
                         ("-50000.00", "0.00", "0.00", "-50000.00"))

    def test_other_property_given_up_is_a_sale(self):
        r = part3(fmv_other_given="8000", basis_other_given="5000", **TAYLOR)
        self.assertEqual(r["line_14_reported_as_sale"], "3000.00")

    def test_cash_paid_comes_off_the_debt_the_other_party_took_over(self):
        """The line 15 instructions: net liabilities are the excess over liabilities assumed, cash paid and other property given up."""
        for year in (2024, 2025, 2026):
            L = part3(basis_like_kind_given="100000", fmv_like_kind_received="150000", liabilities_assumed_by_other="80000", cash_paid="30000",
                      line22_character="capital", reviewed=True, tax_year=year)["lines"]
            self.assertEqual((L["15"], L["18"], L["19"], L["22"], L["25"]), ("50000.00", "100000.00", "100000.00", "50000.00", "100000.00"))

    def test_other_property_given_up_comes_off_the_debt_too(self):
        L = part3(fmv_other_given="10000", basis_other_given="10000", basis_like_kind_given="100000", fmv_like_kind_received="150000",
                  liabilities_assumed_by_other="25000", exchange_expenses="5000", line22_character="capital", reviewed=True)["lines"]
        self.assertEqual((L["15"], L["18"], L["20"]), ("10000.00", "100000.00", "10000.00"))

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
