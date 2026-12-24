"""Form 6251 for 2018-2023 (taxora/prior_years/engine.form1040 with form6251, through
taxora/amt_6251.amt_tcja), hand-checked against each year's f6251 and i6251 PDFs."""
import unittest
from decimal import Decimal as D

from taxora import amt_6251
from taxora.prior_years import engine as e


class Form6251PriorYears(unittest.TestCase):
    def test_exemption_fully_phased_out_2023(self):
        # Single, wages 700,000: taxable 686,150; regular tax 686,150 x 37% - 39,668 = 214,207.50.
        # AMTI = 686,150 + 13,850 (line 2a, the standard deduction) + 300,000 (2i) = 1,000,000;
        # exemption 81,300 - 25% x (1,000,000 - 578,150) is below zero, so 0; line 7 =
        # 1,000,000 x 28% - 4,414 = 275,586; AMT 61,378.50 on Schedule 2 line 1.
        r = e.form1040(2023, "single", lines={"1a": "700000"}, form6251={"adjustments": {"2i": "300000"}})
        f = r["form6251"]
        self.assertEqual((f["line1"], f["line2a"], f["line4"], f["line5"], f["line7"], f["line10"], f["line11"]),
                         ("686150.00", "13850.00", "1000000.00", "0.00", "275586.00", "214207.50", "61378.50"))
        self.assertEqual((r["schedules"][2]["1"], r["lines"]["17"], r["lines"]["24"]),
                         (D("61378.50"), D("61378.50"), D("275586.00")))

    def test_schedule_a_taxes_and_2018_lines(self):
        # 2018 MFJ, wages 300,000, Schedule A 5a 30,000 (limited to 10,000) and 8a 20,000: line 8 =
        # 30,000, taxable 270,000, tax 270,000 x 24% - 11,421 = 53,379. Form 6251: 270,000 + 10,000
        # (Schedule A line 7) + 200,000 (2i) = 480,000, under 1,000,000, so the exemption is 109,400;
        # line 6 = 370,600 x 28% - 3,822 = 99,946; AMT 46,567 on Schedule 2 line 45.
        sa = e.schedule_a(2018, "mfj", "300000", {"5a": "30000", "8a": "20000"})
        r = e.form1040(2018, "mfj", lines={"1": "300000"}, schedule_a_result=sa,
                       form6251={"adjustments": {"2i": "200000"}})
        f = r["form6251"]
        self.assertEqual((f["line2a"], f["line4"], f["line5"], f["line7"], f["line10"], f["line11"]),
                         ("10000.00", "480000.00", "109400.00", "99946.00", "53379.00", "46567.00"))
        self.assertEqual(r["schedules"][2]["45"], D("46567.00"))

    def test_part_iii_with_qualified_dividends_2021(self):
        # Single, wages 100,000, dividends 50,000 all qualified, ISO 150,000. Taxable 137,450;
        # regular tax 7,500 + Tax Table on 87,450 (15,015) = 22,515. AMTI 137,450 + 12,550 + 150,000 =
        # 300,000, exemption 73,600, line 6 = 226,400. Part III: line 17 = 176,400 x 26% = 45,864,
        # line 30 = 50,000 at 15% = 7,500, line 38 = 53,364; line 39 = 226,400 x 28% - 3,998 = 59,394;
        # line 7 = 53,364; AMT = 30,849.
        r = e.form1040(2021, "single", lines={"1": "100000", "3a": "50000", "3b": "50000"},
                       form6251={"adjustments": {"2i": "150000"}})
        f = r["form6251"]
        self.assertEqual(r["lines"]["16"], D("22515.00"))
        self.assertEqual((f["line6"], f["part3"]["lines"]["18"], f["part3"]["lines"]["38"], f["part3"]["lines"]["39"],
                          f["line7"], f["line11"]), ("226400.00", "45864.00", "53364.00", "59394.00", "53364.00",
                                                     "30849.00"))

    def test_no_amt_and_values(self):
        r = e.form1040(2022, "single", lines={"1a": "80000"}, form6251={})
        self.assertEqual((r["form6251"]["line11"], r["schedules"][2].get("1", D("0"))), ("0.00", D("0")))
        # Married filing separately line 4 addition (i6251--2023 line 4): 851,150 becomes 856,150.
        r = amt_6251.amt_tcja(2023, filing_status="mfs", line1="851150", taxes_line2a="0", other_adjustments={},
                              regular_tax="0", net_capital_gain="0", qualified_dividends="0")
        self.assertEqual(r["line4"], "856150.00")
        # Each year's MFS start is its phase-out start plus four times its MFS exemption.
        for year in range(2018, 2024):
            rules = amt_6251._amt_rules(year)
            self.assertEqual(rules["mfs_extra_start"], rules["phase_start"]["mfs"] + 4 * rules["exemption"]["mfs"])
        self.assertEqual(amt_6251._amt_rules(2019)["exemption"]["mfj"], D("111700"))

    def test_refusals(self):
        with self.assertRaisesRegex(e.PriorYearError, "not built"):
            e.form1040(2017, "single", lines={"7": "1"}, exemptions=1, form6251={})
        with self.assertRaisesRegex(e.PriorYearError, "child exemption"):
            e.form1040(2019, "single", lines={"1": "1"}, form6251={"child_under_24_rule": True})
        with self.assertRaisesRegex(e.PriorYearError, "do not also enter"):
            e.form1040(2023, "single", lines={"1a": "1"}, schedules={2: {"1": "5"}}, form6251={})
        with self.assertRaisesRegex(e.PriorYearError, "taxes_line2a"):
            e.form1040(2023, "single", lines={"1a": "100000"}, itemized_deductions="20000", form6251={})
        with self.assertRaisesRegex(e.PriorYearError, "Form 6251"):
            e.form1040(2023, "single", lines={"1a": "1"}, form6251={"adjustments": {"2a": "5"}})


if __name__ == "__main__":
    unittest.main()
