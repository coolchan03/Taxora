"""A 2024 return built from the 2024 Schedule C, SE and Schedule 1 worksheets."""
import unittest

from taxora.form1040_from_data import form1040_from_data
from taxora.schedule_c import schedule_c
from taxora.schedule_se import schedule_se

ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "25d", "26", "30")}


def sc(year=2024):
    energy = "line27b" if year == 2024 else "line27a"
    return schedule_c(gross_receipts="10000", returns="0", other_income="0", cogs="0", expenses={},
                      other_expenses=[], home_office="0", tax_year=year, **{energy: "0"})


def se(year=2024):
    return schedule_se(line_1a="0", line_1b="0", line_2="10000", line_5a="0", line_8a="0", line_8b="0",
                       line_8c="0", optional_method=False, year=year)


def build(**kw):
    base = dict(filing_status="single", itemized=False, tax_year=2024,
                lines=dict(ZERO, **{"1z": "70000", "12e": "14600"}))
    base.update(kw)
    return form1040_from_data(**base)


class Core2024(unittest.TestCase):
    def test_schedule_c_se_and_student_loan_worksheet(self):
        r = build(schedule_c=sc(), schedule_se=se(),
                  schedule1={"options": {"student_loan": {"interest_paid": "2500"}}})
        # SE tax 9,235 x 15.3% = 1,412.96; half 706.48. 1040 line 9 = 80,000. SLI line 4 =
        # 80,000 - 706.48 = 79,293.52, under 80,000, so the full 2,500 is deductible.
        self.assertEqual((r["schedule1"]["3"], r["schedule1"]["15"], r["schedule1"]["21"]),
                         ("10000.00", "706.48", "2500.00"))
        self.assertEqual((r["form1040"]["11a"], r["form1040"]["15"], r["schedule2"]["4"]),
                         ("76793.52", "62193.52", "1412.96"))

    def test_another_years_workpaper_is_refused(self):
        for kw in ({"schedule_c": sc(2025)}, {"schedule_se": se(2025)}):
            with self.assertRaisesRegex(ValueError, "must be a 2024"):
                build(**kw)

    def test_reserved_2024_schedule_3_line_is_refused(self):
        with self.assertRaisesRegex(ValueError, "reserved"):
            build(schedule3={"6e": "1"})


if __name__ == "__main__":
    unittest.main()
