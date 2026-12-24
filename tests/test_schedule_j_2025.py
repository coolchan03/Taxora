"""Schedule J (Form 1040) 2025, farm income averaging (taxora/schedule_j_2025.py).

Sources: f1040sj--2025.pdf lines 1-23; i1040sj--2025.pdf Line 4, the 2022-2024 Tax Rate
Schedules and Qualified Dividends and Capital Gain Tax Worksheets. Synthetic figures.

Hand check (single every year): 2025 taxable income 100,000, elected farm income 60,000.
Line 3 40,000: 2025 Tax Table $40,000-40,050 single = 4,565. Line 6 20,000.
2022: 30,000 + 20,000 = 50,000: 4,807.50 + 22% x 8,225 = 6,617.00.
2023: 25,000 + 20,000 = 45,000: 5,147 + 22% x 275 = 5,207.50.
2024: 35,000 + 20,000 = 55,000: 5,426 + 22% x 7,850 = 7,153.00.
Line 17 = 4,565 + 6,617 + 5,207.50 + 7,153 = 23,542.50. Base-year taxes 3,395 + 2,780 + 3,961 =
10,136. Line 23 = 13,406.50, below the 16,914 regular 2025 tax on 100,000.
"""
import unittest
from decimal import Decimal
from decimal import Decimal as D

from taxora.schedule_j_2025 import base_year_qdcg_tax, rate_schedule_tax, schedule_j


def bases(**over):
    b = {2022: {"filing_status": "single", "base": "30000", "tax": "3395"},
         2023: {"filing_status": "single", "base": "25000", "tax": "2780"},
         2024: {"filing_status": "single", "base": "35000", "tax": "3961"}}
    for year, entries in over.items():
        b[int(year[1:])] = dict(b[int(year[1:])], **entries)
    return b


class ScheduleJ(unittest.TestCase):
    def test_hand_check(self):
        r = schedule_j(filing_status="single", taxable_income="100000",
                       elected_farm_income="60000", base_years=bases(),
                       regular_tax_2025="16914")
        self.assertEqual((r["3"], r["4"], r["6"], r["7"], r["8"], r["11"], r["12"], r["15"],
                          r["16"]),
                         (D("40000.00"), D("4565.00"), D("20000.00"), D("50000.00"),
                          D("6617.00"), D("45000.00"), D("5207.50"), D("55000.00"),
                          D("7153.00")))
        self.assertEqual((r["17"], r["22"], r["23"]), (D("23542.50"), D("10136.00"),
                                                       D("13406.50")))
        self.assertTrue(r["schedule_j_lower"])

    def test_base_year_with_qualified_dividends(self):
        # 2024 line 15 of 55,000 with 5,000 of qualified dividends: 50,000 ordinary = 6,053;
        # the 5,000 sits above the 47,025 0% band, so 15% = 750; 6,803 < 7,153.
        self.assertEqual(base_year_qdcg_tax(2024, "single", D("55000"),
                                            qualified_dividends="5000", capital_gain="0"),
                         D("6803.00"))
        r = schedule_j(filing_status="single", taxable_income="100000",
                       elected_farm_income="60000",
                       base_years=bases(y2024={"qualified_dividends": "5000"}))
        self.assertEqual(r["16"], D("6803.00"))

    def test_rate_schedules_by_status(self):
        # 2023 head of household on 100,000: 14,678 + 24% x 4,650 = 15,794.
        self.assertEqual(rate_schedule_tax(2023, "hoh", D("100000")), D("15794.00"))
        # 2022 joint on 100,000: 9,615 + 22% x 16,450 = 13,234; qss uses the joint schedule.
        self.assertEqual(rate_schedule_tax(2022, "qss", D("100000")), D("13234.00"))

    def test_refusals(self):
        for kw, msg in ((dict(capital_gain_in_elected="1"), "Capital gain"),
                        (dict(elected_farm_income="200000"), "Line 2a"),
                        (dict(base_years=bases(y2022={"base": "0"})), "zero or less"),
                        (dict(base_years=bases(y2023={"form2555": True})), "refused"),
                        (dict(base_years={2022: {}}), "2022, 2023 and 2024")):
            args = dict(filing_status="single", taxable_income="100000",
                        elected_farm_income="60000", base_years=bases())
            args.update(kw)
            with self.assertRaisesRegex(ValueError, msg):
                schedule_j(**args)


if __name__ == "__main__":
    unittest.main()


class TaxableIncomeWorksheet(unittest.TestCase):
    def test_instructions_example(self):
        # i1040sj 2025 line 5 example: 2022 line 1 8,150 (850 less the 9,000 NOL carried back),
        # line 2 3,000, line 3 5,150, line 4 8,150, line 5 0; elected farm income 18,000: line 6
        # 6,000 and line 7 6,000.
        from taxora.schedule_j_2025 import schedule_j
        base = {2022: {"filing_status": "single", "tax": "0",
                       "taxable_income_worksheet": {"1": "8150", "2": "3000", "3": "5150"}},
                2023: {"filing_status": "single", "base": "20000", "tax": "2000"},
                2024: {"filing_status": "single", "base": "20000", "tax": "2000"}}
        r = schedule_j(filing_status="single", taxable_income="60000", elected_farm_income="18000",
                       base_years=base)
        self.assertEqual((r["5"], r["6"], r["7"]), (Decimal("0.00"), Decimal("6000.00"), Decimal("6000.00")))
        self.assertEqual(r["2022_taxable_income_worksheet"]["4"], Decimal("8150.00"))
        base[2022]["taxable_income_worksheet"] = {"1": "1000", "2": "3000"}
        with self.assertRaisesRegex(ValueError, "line 4 is more than line 1"):
            schedule_j(filing_status="single", taxable_income="60000", elected_farm_income="18000",
                       base_years=base)
