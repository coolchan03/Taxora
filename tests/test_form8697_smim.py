"""Form 8697 (Rev. 12-2025) Part II, SMIM, for a pass-through entity (synthetic, hand-checked).

Line 1 10,000 for the 2022 year, more than 50% held by individuals: line 2 = 37% = 3,700; line 4 = 28% of
10,000 = 2,800; line 5 = 3,700 = line 7. Interest, compounded daily from March 15, 2023: first accrual period
(to March 15, 2024) at 7%: 291 days in 2023 at /365 and 75 days in 2024 at /366 give a factor of
1.0726642...; 3,700 x 0.0726642 = 268.86."""
from decimal import Decimal as D
import unittest

from taxora.form8697_smim import part2
from taxora.individual_payroll import WorkpaperError

P = [{"through": "2024-03-15", "rate": "7"}, {"through": "2025-03-15", "rate": "8"},
     {"through": "2026-03-15", "rate": "7"}]


def year(**over):
    out = {"year_ended": "2022-12-31", "return_due_date": "2023-03-15", "line1": "10000", "line3": "10000",
           "accrual_periods": P}
    out.update(over)
    return out


class PartII(unittest.TestCase):
    def test_increase_and_interest(self):
        r = part2(years=[year()], held_by_individuals=True, filing_year_due_date="2026-03-15")
        c = r["columns"][0]
        self.assertEqual((c["2"], c["4"], c["5"]), (D("3700.00"), D("2800.00"), D("3700.00")))
        self.assertEqual(c["accrual"][0]["interest"], D("268.86"))
        self.assertEqual(r["11"], c["8"])

    def test_decrease_is_a_refund_and_corporate_rates(self):
        # Not individual-held: 21% and an AMT rate of 0. Line 1 -5,000 gives line 2 -1,050 and line 4 0.00;
        # with one line negative and the other not, line 5 takes the one that isn't negative (0.00).
        r = part2(years=[year(line1="-5000", line3="-5000")], held_by_individuals=False,
                  filing_year_due_date="2026-03-15")
        self.assertEqual(r["columns"][0]["5"], D("0.00"))
        r = part2(years=[year(line1="-5000", line3="-5000")], held_by_individuals=True,
                  filing_year_due_date="2026-03-15")
        self.assertEqual(r["columns"][0]["5"], D("-1850.00"))   # -1,850 and -1,400: the larger in size
        self.assertGreater(r["10a"], D("0"))

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):     # periods don't reach the filing year's due date
            part2(years=[year(accrual_periods=P[:2])], held_by_individuals=True, filing_year_due_date="2026-03-15")
        with self.assertRaises(WorkpaperError):     # a year beginning before 2018
            part2(years=[year(year_ended="2017-12-31")], held_by_individuals=True, filing_year_due_date="2026-03-15")


class InTheForm1065Return(unittest.TestCase):
    def test_line_24(self):
        from taxora.form1065_return import build
        from test_form1065_return import return_input
        q = return_input()
        q["form_8697"] = {"years": [year()], "held_by_individuals": True, "filing_year_due_date": "2026-03-15"}
        r = part2(**q["form_8697"])
        q["tax_payment"]["24"] = f"{r['11']:.2f}"
        self.assertEqual(build(q)["forms"]["form_8697"]["11"], r["11"])
        # 2024: Form 8697 (Rev. November 2018) has the same Part II arithmetic; the interest periods are entered.
        out24 = build(q, tax_year=2024)["forms"]["form_8697"]
        self.assertEqual(out24["11"], r["11"])
        self.assertIn("Rev. November 2018", out24["source"])
        q["tax_payment"]["24"] = "0.00"
        with self.assertRaises((ValueError, WorkpaperError)):
            build(q)


if __name__ == "__main__":
    unittest.main()
