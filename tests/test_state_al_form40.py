import unittest
from decimal import Decimal as D

from taxora.state_al_form40 import dependent_amount, federal_tax_deduction, form40, income_lines, standard_deduction, tax_on


def run(**kw):
    base = dict(status="single", agi="60000", reviewed=True)
    base.update(kw)
    return form40(**base)


class AlabamaForm40Tests(unittest.TestCase):
    def test_booklet_tax_table_example(self):
        # printed example: joint, taxable income 23,360 -> 1,088 (single column 1,128 on the same row)
        self.assertEqual(tax_on("23360", "mfj"), D(1088))
        self.assertEqual(tax_on("23360", "single"), D(1128))

    def test_tax_table_matches_statutory_rates(self):
        # row 49,000-49,100, midpoint 49,050: single 10 + 100 + 5% x 46,050 = 2,412.50 -> 2,413; joint 20 + 200 + 5% x 43,050 = 2,372.50 -> 2,373
        self.assertEqual(tax_on("49000", "single"), D(2413))
        self.assertEqual(tax_on("49000", "mfj"), D(2373))

    def test_low_rows_and_over_100000(self):
        self.assertEqual(tax_on("49", "single"), D(0))
        self.assertEqual(tax_on("75", "single"), D(1))
        self.assertEqual(tax_on("100000", "single"), D("4958.00"))
        self.assertEqual(tax_on("100000", "mfj"), D("4918.00"))
        self.assertEqual(tax_on("150000", "mfj"), D("7418.00"))      # 4,918 + 5% x 50,000
        self.assertEqual(tax_on("120000", "hof"), D("5958.00"))

    def test_standard_deduction_charts(self):
        self.assertEqual(standard_deduction("single", "25999"), D(3000))
        self.assertEqual(standard_deduction("single", "26000"), D(2975))
        self.assertEqual(standard_deduction("single", "60000"), D(2500))
        self.assertEqual(standard_deduction("mfj", "26500"), D(8150))     # booklet prints "25,500" for this row (typo)
        self.assertEqual(standard_deduction("mfj", "35500"), D(5000))
        self.assertEqual(standard_deduction("hof", "26000"), D(5065))
        self.assertEqual(standard_deduction("mfs", "13000"), D(4162))
        self.assertEqual(standard_deduction("mfs", "17750"), D(2500))

    def test_dependent_chart(self):
        self.assertEqual((dependent_amount("50000"), dependent_amount("50001"), dependent_amount("100000"),
                          dependent_amount("100001")), (D(1000), D(500), D(500), D(300)))

    def test_full_return_standard_deduction(self):
        # AGI 60,000 single: standard 2,500 + federal tax deduction 5,000 + personal 1,500 + 2 x 500 dependents = 10,000 -> taxable 50,000
        r = run(federal_tax_deduction_line12="5000", dependents=2)
        self.assertEqual(r["line11"], D(2500))
        self.assertEqual(r["line14"], D(1000))
        self.assertEqual(r["line15"], D("10000.00"))
        self.assertEqual(r["line16"], D("50000.00"))
        self.assertEqual(r["line17"], D(2463))     # row 50,000-50,100 midpoint 50,050: 110 + 5% x 47,050 = 2,462.50 -> 2,463

    def test_itemized_and_floor(self):
        r = run(agi="9000", itemized_deductions="15000")
        self.assertEqual(r["deduction_method"], "itemized")
        self.assertEqual(r["line16"], D("0.00"))
        self.assertEqual(r["line17"], D(0))

    def test_federal_tax_deduction_worksheet(self):
        self.assertEqual(federal_tax_deduction(federal_tax_line22="8000", niit_form8960="200", eic="0",
                                               additional_child_credit="1500", american_opportunity="500",
                                               refundable_adoption="0", form_2439_credits="0"), D("6200.00"))
        self.assertEqual(federal_tax_deduction(federal_tax_line22="100", niit_form8960="0", eic="900",
                                               additional_child_credit="0", american_opportunity="0",
                                               refundable_adoption="0", form_2439_credits="0"), D("0.00"))

    def test_amount_owed_with_withholding_estimated_payments_and_penalty(self):
        # AGI 60,000 single -> tax 2,463 (line 17/18). Withholding 1,000 + estimated 500 = 1,500; line 30 = 2,463 - 1,500 + 100.
        r = run(federal_tax_deduction_line12="5000", dependents=2, alabama_withholding="1000", estimated_payments="500", penalties="100")
        self.assertEqual((r["line17"], r["line18"], r["line21"]), (D(2463), D(2463), D(2463)))
        self.assertEqual((r["line27"], r["line29"], r["line30"], r["line32"]), (D("1500.00"), D("1500.00"), D("1063.00"), D("0.00")))
        self.assertEqual(r["line35"], D("0.00"))

    def test_refund_with_campaign_contributions_credit_and_reductions(self):
        # Line 21 = 2,463 + 1 (Democratic) + 2 (Republican) = 2,466 with a joint return; payments 3,000 + 200 credit = 3,200;
        # overpayment 734; applied 234, donations 100, penalty 0 -> refund 400.
        r = run(status="mfj", agi="60000", federal_tax_deduction_line12="5000", dependents=2,
                campaign_democratic="1", campaign_republican="2", alabama_withholding="3000", refundable_credits="200",
                apply_to_2026="234", donations="100")
        # joint: standard 5,000 + 5,000 + 3,000 + 1,000 = 14,000 -> taxable 46,000; row 45,900-46,000 joint 2,223
        self.assertEqual(r["line17"], D(2223))
        self.assertEqual((r["line20a"], r["line20b"], r["line21"]), (D(1), D(2), D(2226)))
        self.assertEqual((r["line27"], r["line32"], r["line33"], r["line34"], r["line35"]),
                         (D("3200.00"), D("974.00"), D(234), D(100), D("640.00")))

    def test_schedule_oc_net_tax_and_amended_return_lines(self):
        # Schedule OC line 18 replaces line 17; amended previous payment 500 and previous refund 100 reduce the balance.
        r = run(agi="60000", schedule_oc_net_tax="1800", prior_payments="500", prior_refund="100", amended=True)
        self.assertEqual((r["line17"], r["line18"], r["line24"], r["line28"], r["line29"], r["line30"]),
                         (D(2763), D("1800.00"), D("500.00"), D("100.00"), D("400.00"), D("1400.00")))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(status="qss"), dict(part_year=True), dict(nol_carryback_or_carryforward=True),
                   dict(status="mfs", mfs_different_deductions=True), dict(dependents=-1), dict(agi="-1"),
                   dict(campaign_republican="2"), dict(prior_payments="10"), dict(amended=True, prior_payments="10", prior_refund="60"), dict(alabama_withholding="5000", apply_to_2026="5000")):
            with self.assertRaises(ValueError):
                run(**kw)

    def test_income_lines_page1_and_page2_details(self):
        # Page 1 line 5b 70,000 + line 6 1,500 + line 7 (page 2 Part I line 8) -2,500 = 69,000; adjustments 3,000 + 500 = 3,500 -> AGI 65,500.
        r = income_lines(wages="70000", interest_and_dividends="1500",
                         other_income={"business_income": "-2500"},
                         adjustments={"your_ira": "3000", "hsa_contributions": "500"})
        self.assertEqual((r["line5b"], r["line6"], r["line7"], r["line8"], r["line9"], r["line10"]),
                         (D("70000.00"), D("1500.00"), D("-2500.00"), D("69000.00"), D("3500.00"), D("65500.00")))
        self.assertEqual(r["other_income_detail"]["business_income"], D("-2500.00"))
        self.assertEqual(r["adjustments_detail"]["your_ira"], D("3000.00"))

    def test_income_lines_all_part_i_and_part_ii_items(self):
        from taxora.state_al_form40 import ADJUSTMENT_LINES, OTHER_INCOME_LINES
        other = {key: "100" for key, _line, _signed in OTHER_INCOME_LINES}
        adj = {key: "10" for key, _line in ADJUSTMENT_LINES}
        r = income_lines(wages="1000", interest_and_dividends="200", other_income=other, adjustments=adj)
        self.assertEqual(r["line7"], D("700.00"))
        self.assertEqual(r["line8"], D("1900.00"))
        self.assertEqual(r["line9"], D("160.00"))
        self.assertEqual(r["line10"], D("1740.00"))
        self.assertEqual(len(OTHER_INCOME_LINES), 7)
        self.assertEqual(len(ADJUSTMENT_LINES), 16)

    def test_form40_from_income_lines_and_line5a_withholding(self):
        # AGI 65,500 single: standard 2,500; federal tax deduction 5,000; personal 1,500; no dependents -> taxable 56,500; row 56,500-56,600 midpoint 56,550: 110 + 5% x 53,550 = 2,787.50 -> 2,788.
        r = run(agi=None, wages="70000", withholding_line5a="1200", interest_and_dividends="1500",
                other_income={"business_income": "-2500"}, adjustments={"your_ira": "3000", "hsa_contributions": "500"},
                federal_tax_deduction_line12="5000")
        self.assertEqual(r["line10"], D("65500.00"))
        self.assertEqual(r["line22"], D("1200.00"))
        self.assertEqual(r["line17"], D(2788))
        self.assertEqual(r["line30"], D("1588.00"))

    def test_income_line_refusals(self):
        for kw in (dict(other_income={"unknown": "1"}), dict(other_income={"alimony_received": "-1"}),
                   dict(other_income={"retirement_income": "-1"}), dict(other_income={"other_income": "100"}, line7_total="50"),
                   dict(adjustments={"unknown": "1"}), dict(adjustments={"your_ira": "-1"}),
                   dict(adjustments={"your_ira": "100"}, line9_total="50"), dict(wages="100", interest_and_dividends="-5"),
                   dict(wages="0", adjustments={"your_ira": "100"})):
            with self.assertRaises(ValueError, msg=str(kw)):
                income_lines(**kw)
        with self.assertRaises(ValueError):
            run(agi=None, wages="100", withholding_line5a="50", alabama_withholding="60")
        with self.assertRaises(ValueError):
            run(agi="65500.00", wages="70000")
        with self.assertRaises(ValueError):
            run(agi=None)


if __name__ == "__main__":
    unittest.main()
