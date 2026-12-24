"""Hand-checked synthetic tests for Form 1045 (2025) lines 10-32 (Instructions for Form 1045 2025)."""
import unittest
from decimal import Decimal as D

from taxora import individual_regular_tax
from taxora.form1045_2025 import Form1045Error, form1045, tax_on_ordinary_rates


def farm_2023(**after):
    # 2023 single: AGI 60,000, standard deduction 13,850, taxable 46,150. Tax Table row 46,150-46,200:
    # 5,147 + 22% of (46,175 - 44,725) = 5,466. Self-employment tax 3,000 (not adjusted).
    return {"year": 2023, "filing_status": "single", "ordinary_rates_only": True,
            "before": {"11": "60000", "12": "13850", "16": "5466", "25": "3000"},
            "after": dict({"10": "35000", "11": "25000", "12": "13850"}, **after)}


class Form1045Tests(unittest.TestCase):
    def test_tax_table_rebuilt_from_rate_schedule_matches_2024_table(self):
        for row in individual_regular_tax._TABLES[2024][0][::97]:
            for st in ("single", "mfj", "mfs", "hoh"):
                self.assertEqual(tax_on_ordinary_rates(2024, st, row[0]),
                                 D(row[individual_regular_tax.COL[st]]))

    def test_farming_loss_carried_to_2023(self):
        # i1045 example: a 35,000 farming loss goes back 2 years to 2023 first. After: taxable
        # 25,000 - 13,850 = 11,150; Tax Table row 11,150-11,200: 1,100 + 12% of 175 = 1,121.
        # Line 30 before 8,466, after 4,121; decrease 4,345. Nothing left for 2024 (taxable 55,400,
        # row 55,400-55,450: 5,426 + 22% of 8,275 = 7,247 both ways).
        out = form1045(carryback={"1a": "35000"}, reviewed=True, columns={
            "2nd_preceding": farm_2023(),
            "1st_preceding": {"year": 2024, "filing_status": "single", "ordinary_rates_only": True,
                              "before": {"11": "70000", "12": "14600", "16": "7247"},
                              "after": {"11": "70000", "12": "14600"}}})
        c = out["2nd_preceding"]
        self.assertEqual((c["after"]["15"], c["after"]["16"], c["before"]["30"], c["31"], c["32"]),
                         (D("11150.00"), D("1121.00"), D("8466.00"), D("4121.00"), D("4345.00")))
        self.assertEqual(c["after"]["16_method"], "Tax Table--2023")
        self.assertEqual(out["1st_preceding"]["32"], D("0.00"))

    def test_refusals(self):
        with self.assertRaises(Form1045Error):  # line 16 before isn't the ordinary-rate tax
            form1045(carryback={"1a": "35000"}, reviewed=True,
                     columns={"2nd_preceding": dict(farm_2023(), before={"11": "60000", "12": "13850", "16": "5000"})})
        with self.assertRaises(Form1045Error):  # uses more NOL than line 1a
            form1045(carryback={"1a": "30000"}, reviewed=True, columns={"2nd_preceding": farm_2023()})
        with self.assertRaises(Form1045Error):  # AGI fell by less than the NOL deduction
            form1045(carryback={"1a": "35000"}, reviewed=True, columns={"2nd_preceding": farm_2023(**{"11": "30000"})})
        with self.assertRaises(Form1045Error):  # self-employment tax isn't adjusted
            form1045(carryback={"1a": "35000"}, reviewed=True, columns={"2nd_preceding": farm_2023(**{"25": "0"})})

    def test_entered_tax_method_and_credit_only(self):
        col = dict(farm_2023(**{"16": "1000"}), ordinary_rates_only=False, after_16_method="QDCG Worksheet--2023")
        out = form1045(carryback={"1a": "35000"}, reviewed=True, columns={"2nd_preceding": col})
        self.assertEqual(out["2nd_preceding"]["32"], D("4466.00"))
        # Unused general business credit only: lines 10-15 are skipped; the credit rises 1,500.
        out = form1045(carryback={"1b": "1500"}, reviewed=True, columns={"1st_preceding": {
            "year": 2024, "before": {"16": "9000", "20": "500"},
            "after": {"16": "9000", "20": "2000"}, "after_16_method": "as filed"}})
        self.assertEqual(out["1st_preceding"]["32"], D("1500.00"))


if __name__ == "__main__":
    unittest.main()


class Form172Link(unittest.TestCase):
    def test_estate_carryback_ties_to_form_172_part_ii(self):
        # An estate's 35,000 farming NOL: Form 172 Part II absorbs 20,000 in the second preceding
        # year (line 9 20,000) and the remaining 15,000 in the first preceding year.
        from taxora.form1041_nol import form172_part2_estate_trust
        p2 = form172_part2_estate_trust(nol="35000", columns=[{"taxable_income": "20000"},
                                                             {"taxable_income": "40000"}])
        col = lambda year, ti, used: {"year": year, "before": {"11": ti, "12": "0", "16": "1"},
                                      "after": {"10": used, "11": str(int(ti) - int(used)), "12": "0",
                                                "16": "0"}, "after_16_method": "Schedule G"}
        out = form1045(carryback={"1a": "35000"}, reviewed=True, form172_part2=p2,
                       columns={"2nd_preceding": col(2023, "20000", "20000"),
                                "1st_preceding": col(2024, "40000", "15000")})
        self.assertEqual(out["1st_preceding"]["after"]["13"], D("25000.00"))
        with self.assertRaises(Form1045Error):
            form1045(carryback={"1a": "35000"}, reviewed=True, form172_part2=p2,
                     columns={"2nd_preceding": col(2023, "20000", "15000"),
                              "1st_preceding": col(2024, "40000", "20000")})
