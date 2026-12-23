"""2026 amounts of the calculators opened for 2026, hand-worked from the pinned 2026 forms and instructions."""
import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora import schedule_f
from taxora.excess_business_loss import calculate as _form461_2025  # noqa: F401  (2025 workpaper stays separate)
from taxora.farm_rental_4835 import farm_rental_4835
from taxora.form1040_from_data import form1040_from_data
from taxora.form2441_dependent_care import benefits, credit as care_credit, decimal_for_agi
from taxora.form461_2026 import excess_business_loss_2026
from taxora.form4970 import calculate as form4970
from taxora.form5329 import Form5329Error, part1, part10, part11, part3, schedule2_lines_2026
from taxora.form8582 import form8582
from taxora.form8801_prior_year_minimum_tax import credit as amt_credit
from taxora.form8829_home_office import home_office
from taxora.form8839_adoption import adoption_credit, employer_benefits
from taxora.form8941_small_employer_health import credit as health_credit
from taxora.schedule_b import schedule_b
from taxora.schedule_c import ScheduleCError, schedule_c
from taxora.schedule_e import ScheduleEError, schedule_e_part1
from taxora.schedule_se import schedule_se

ROOT = Path(__file__).resolve().parents[1]


class Form2441(unittest.TestCase):
    def test_phaseout_schedule_rows(self):
        rows = [("0", ".50", ".50"), ("15000", ".50", ".50"), ("15000.01", ".49", ".49"), ("17000", ".49", ".49"),
                ("41000.01", ".36", ".36"), ("43000", ".36", ".36"), ("43000.01", ".35", ".35"),
                ("75000", ".35", ".35"), ("75000.01", ".34", ".35"), ("77000", ".34", ".35"),
                ("103000", ".21", ".35"), ("103000.01", ".20", ".35"), ("150000", ".20", ".35"),
                ("150000.01", ".20", ".34"), ("154000", ".20", ".34"), ("206000", ".20", ".21"),
                ("206000.01", ".20", ".20"), ("900000", ".20", ".20")]
        for agi, other, joint in rows:
            self.assertEqual(decimal_for_agi(agi, 2026), D(other), agi)
            self.assertEqual(decimal_for_agi(agi, 2026, True), D(joint), agi)
        self.assertEqual(decimal_for_agi("60000"), D("0.20"))  # 2025 unchanged

    def test_credit_and_benefits(self):
        r = care_credit(expenses_by_person=["4000"], earned_income="50000", spouse_earned_income="0",
                        married_filing_jointly=False, agi="50000", qualifying_persons=1, tax_liability_limit="9999",
                        reviewed=True, tax_year=2026)
        self.assertEqual(r["line11"], D("1050.00"))  # 3,000 x .35
        kw = dict(received="8000", carryover_used="0", forfeited_or_carried="0", qualified_expenses="9000",
                  earned_income="60000", spouse_earned_income="60000", plan_maximum="7500",
                  sole_prop_partnership_amount="0", qualifying_persons=2, married_filing_jointly=True, reviewed=True)
        r = benefits(**kw, tax_year=2026)
        self.assertEqual((r["line25"], r["line26"], r["line29"], r["no_credit"]),
                         (D("7500.00"), D("500.00"), D("-1500.00"), True))
        self.assertEqual(benefits(**kw)["line26"], D("3000.00"))  # 2025: 8,000 - 5,000
        with self.assertRaises(ValueError):
            decimal_for_agi("1", 2027)


class OtherCalculators(unittest.TestCase):
    def test_form8829(self):
        kw = dict(area_business="200", area_total="2000", line8="50000", home_basis="250000", land_value="50000",
                  reviewed=True)
        r = home_office(**kw, tax_year=2026)
        self.assertEqual((r["line40"], r["line42"]), (D(20000), D(513)))        # 20,000 x 2.564% = 512.80
        r = home_office(**kw, first_used=3, tax_year=2026)
        self.assertEqual(r["line42"], D(407))                                   # x 2.033% = 406.60
        with self.assertRaises(ValueError):
            home_office(**kw, first_used="before_2025", tax_year=2026)
        self.assertEqual(home_office(**kw)["tax_year"], 2025)

    def test_form8582(self):
        r = form8582(filing_status="single", magi="120000", rental_income="0", rental_loss="-30000", rental_prior="0",
                     other_income="0", other_loss="0", other_prior="0", tax_year=2026)
        self.assertEqual((r["line9"], r["unallowed"], r["tax_year"]), ("15000.00", "15000.00", 2026))

    def test_form461(self):
        r = excess_business_loss_2026(filing_status="single", reviewed=True,
                                      lines={"2": "-400000", "5": "20000", "10": "20000"})
        # 9 = -380,000; 12 = 20,000; 13 = -20,000; 14 = -400,000; 16 = -400,000 + 256,000
        self.assertEqual((r["lines"]["14"], r["schedule1_line_8p"]), (D("-400000.00"), D("144000.00")))
        r = excess_business_loss_2026(filing_status="mfj", reviewed=True, lines={"2": "-400000"})
        self.assertEqual((r["lines"]["16"], r["schedule1_line_8p"]), (D("112000.00"), D("0.00")))
        for bad in ({"7": "1"}, {"10": "-1"}):
            with self.assertRaises(ValueError):
                excess_business_loss_2026(filing_status="mfj", reviewed=True, lines=bad)

    def test_form4970_years(self):
        income = {"2021": "10000", "2022": "20000", "2023": "30000", "2024": "40000", "2025": "50000"}
        rec = dict(tax_with_distribution="900", tax_without_distribution="600", credit_adjustment="0",
                   amt_adjustment="0", reviewed=True)
        kw = dict(distribution="8000", pre_age21_exclusion="0", trust_tax="100", tax_exempt_interest="0",
                  throwback_distributions=["4000", "4000"], reviewed=True,
                  reviewed_tax_by_year={y: dict(rec) for y in ("2022", "2023", "2024")})
        r = form4970(**kw, taxable_income_by_year=income, tax_year=2026)
        self.assertEqual((r["lines"]["25"], r["lines"]["28"]), (D("300.00"), D("500.00")))  # 300 x 2 - 100
        with self.assertRaisesRegex(ValueError, "2020 through 2024"):
            form4970(**kw, taxable_income_by_year=income)

    def test_form8801(self):
        kw = dict(line2="0", line3="0", line12="0", line14="0", line16="50000", line19="0", line20="0",
                  line22="99999", line23="0", reviewed=True, tax_year=2026)
        r = amt_credit(status_2024="single", line1="188100", **kw)
        self.assertEqual((r["line10"], r["line11"], r["line18"]), (D("100000.00"), D("26000.00"), D("24000.00")))
        r = amt_credit(status_2024="mfs", line1="920350", **dict(kw, line16="999999"))
        # The instructions' example: 920,350 becomes 925,350.  7 = 299,000; 8 = 74,750; 9 = 0.
        self.assertEqual((r["line4"], r["line10"], r["line11"]),
                         (D("925350.00"), D("925350.00"), D("256707.00")))     # .28 x 925,350 - 2,391
        r = amt_credit(status_2024="mfs", line1="1174350", **dict(kw, line16="999999"))
        self.assertEqual(r["line4"], D("1242850.00"))
        with self.assertRaises(ValueError):
            amt_credit(status_2024="mfs", line1="920350", **dict(kw, tax_year=2025))

    def test_form8839(self):
        r = adoption_credit([{"expenses": "20000"}], magi="285080", line18_1040="30000", reviewed=True, tax_year=2026)
        c = r["children"][0]  # ratio 20,000/40,000 = .500; 17,670 x .5
        self.assertEqual((c["line6"], c["line11a"], r["line13"], r["line18"], r["carryforward_to_2027"]),
                         (D("17670.00"), D("8835.00"), D("5120.00"), D("3715.00"), D("0.00")))
        r = adoption_credit([{"special_needs": True, "final_2026": True}], magi="265080", reviewed=True,
                            tax_year=2026, prior_carryforward="300",
                            carryforward_buckets={"2021": "100", "2022": "200", "2023": "0", "2024": "0", "2025": "0"})
        self.assertEqual(r["carryforward_to_2027"], D("12750.00"))  # 17,670 - 5,120 + 200; the 2021 100 expires
        with self.assertRaisesRegex(ValueError, "final_2026"):
            adoption_credit([{"final_2025": True}], magi="0", reviewed=True, tax_year=2026)
        b = employer_benefits([{"employer_benefits": "18000"}], magi="0", reviewed=True, tax_year=2026)
        self.assertEqual(b["line31"], D("330.00"))

    def test_form8941(self):
        r = health_credit(shop_yes=True, prior_credit_year=False, employees=12, total_hours="24960",
                          total_wages="528000", premiums_paid="30000", premiums_average="40000", tax_exempt=False,
                          reviewed=True, tax_year=2026)
        # 12 FTEs, average 44,000; 7 = 15,000; 8 = 15,000 - 15,000 x .133333 (2/15 to six places) = 13,000.005;
        # 9 = 13,000.01 - 15,000 x .290323 (9,900/34,100) = 8,645.165
        self.assertEqual((r["line3"], r["line8"], r["line9"]), (D("44000"), D("13000.01"), D("8645.17")))

    def test_form5329(self):
        out = {**part1({"1": "10000", "2": "0"}),
               **part3({"9": "0", "10": "0", "11": "0", "12": "0", "15": "1000", "ira_value": "5000"}),
               **part10({"56": "0", "57": "2000", "59": "500", "trump_account_value": "9000"}),
               **part11({"62": "40"})}
        self.assertEqual((out["61"], out["63"]), ("90.00", "40.00"))
        self.assertEqual(schedule2_lines_2026(out), {"5": "1040.00", "18": "150.00"})
        with self.assertRaises(Form5329Error):
            part10({"56": "1", "57": "0", "59": "0", "trump_account_value": "0"})

    def test_form4835(self):
        r = farm_rental_4835(income={"1": "5000"}, expenses={"19b": "700"}, tax_year=2026)
        self.assertEqual((r["line32"], r["tax_year"]), ("4300.00", 2026))


def _schedule_c(year, expenses, **kw):
    return schedule_c(gross_receipts="50000", returns="0", other_income="0", cogs="0", expenses=expenses,
                      other_expenses=[("Dues", "100")], home_office="0", tax_year=year, **kw)


class Schedules(unittest.TestCase):
    def test_schedule_c_and_return(self):
        c = _schedule_c(2026, {"8": "1000", "16b": "300", "16c": "600"}, line27a="0")
        self.assertEqual((c["line27b"], c["line28"], c["line31"], c["tax_year"]),
                         ("100.00", "2000.00", "48000.00", 2026))
        with self.assertRaises(ScheduleCError):
            _schedule_c(2025, {"16c": "600"}, line27a="0")
        se = schedule_se(line_1a="0", line_1b="0", line_2=c["line31"], line_5a="0", line_8a="0", line_8b="0",
                         line_8c="0", optional_method=False, year=2026)
        lines = {k: "0" for k in ("1z", "2b", "3a", "3b", "4b", "5b", "6b", "13b", "25d", "26", "30")}
        r = form1040_from_data(filing_status="single", lines=dict(lines, **{"12e": "16100"}), itemized=False,
                               schedule_c=c, schedule_se=se, tax_year=2026)
        # 48,000 x .9235 x .153 = 6,782.18; AGI = 48,000 - 3,391.09
        self.assertEqual((r["schedule1"]["3"], r["schedule2"]["4"], r["form1040"]["11a"]),
                         ("48000.00", "6782.18", "44608.91"))
        with self.assertRaisesRegex(ValueError, "2026 Schedule C"):
            form1040_from_data(filing_status="single", lines=dict(lines, **{"12e": "16100"}), itemized=False,
                               schedule_c=_schedule_c(2025, {}, line27a="0"), tax_year=2026)

    def test_schedule_e(self):
        p = {"name": "A", "rents": "12000", "expenses": {"12": "3000", "13a": "200", "13b": "300"}}
        self.assertEqual(schedule_e_part1([p], tax_year=2026)["line26"], "8500.00")
        with self.assertRaises(ScheduleEError):
            schedule_e_part1([p], tax_year=2024)
        with self.assertRaises(ScheduleEError):
            schedule_e_part1([dict(p, expenses={"13": "1"})], tax_year=2026)

    def test_schedule_f_2024_and_2026(self):
        income = dict({k: "0" for k in schedule_f.INCOME_LINES}, **{"1a": "10000", "1b": "3000", "2": "20000"})
        for year in (2024, 2026):
            exp = dict({k: "0" for k in schedule_f.EXPENSE_LINES_BY_YEAR[year]}, **{"16": "4000", "21b": "500"})
            r = schedule_f.compute_cash_method(income=income, expenses=exp, tax_year=year)
            self.assertEqual((r["tax_year"], r["lines"]["9"], r["lines"]["34"]), (year, D("27000.00"), D("22500.00")))
        with self.assertRaisesRegex(ValueError, "Missing"):
            schedule_f.compute_cash_method(income=income, tax_year=2026,
                                           expenses={k: "0" for k in schedule_f.EXPENSE_LINES})
        with self.assertRaisesRegex(ValueError, "not built"):
            schedule_f.compute_cash_method(income=income, expenses=exp, tax_year=2023)

    def test_schedule_f_hashes_are_pinned(self):
        for year in (2024, 2026):
            pins = {f["file"]: f["sha256"] for f in
                    json.loads((ROOT / f"data/irs-{year}-pdf-sha256.json").read_text())["files"]}
            self.assertEqual(schedule_f.HASHES[year],
                             (pins[f"f1040sf--{year}.pdf"], pins[f"i1040sf--{year}.pdf"]))

    def test_schedule_b(self):
        r = schedule_b(interest=[("Bank", "1500")], excludable="0", dividends=[], year=2026)
        self.assertEqual((r["line4"], r["part3_required"]), ("1500.00", False))


if __name__ == "__main__":
    unittest.main()
