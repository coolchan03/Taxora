"""Form 7004 application lines (synthetic)."""
import unittest

from taxora.form7004 import application
from taxora.individual_payroll import WorkpaperError, digest


def request(form="1065", begins="2025-01-01", ends="2025-12-31", reason=None, tax="0.00", paid="0.00", **kw):
    q = {"return_form": form, "irs_assigned_form_type": None, "tax_year_begins": begins, "tax_year_ends": ends,
         "short_year_reason": reason, "short_year_explanation": None, "foreign_corporation_without_us_office": False,
         "consolidated_parent_members": None, "tentative_total_tax": tax, "total_payments_and_credits": paid,
         "source_id": "ws-7004", "reviewed": True}
    q.update(kw)
    return q


def run(q):
    return application(q, digest(q))


class Form7004Tests(unittest.TestCase):
    def test_calendar_year_partnership(self):
        out = run(request())
        self.assertEqual((out["lines"]["1"], out["lines"]["5a_calendar_year"], out["lines"]["8"]), ("09", 2025, "0.00"))
        self.assertEqual((out["form_7004_due"], out["extended_due_date"]), ("2026-03-16", "2026-09-15"))

    def test_line_4_section_1_6081_5(self):
        # i7004 line 4: file and pay by the 15th day of the 6th month; 3 more months for a partnership or S
        # corporation, 4 for a C corporation.
        out = run(request(section_1_6081_5="partnership_books_outside_us"))
        self.assertTrue(out["lines"]["4"])
        self.assertEqual((out["form_7004_due"], out["pay_by"], out["extended_due_date"]),
                         ("2026-06-15", "2026-06-15", "2026-09-15"))
        out = run(request(form="1120", section_1_6081_5="domestic_corporation_income_from_territories"))
        self.assertEqual((out["form_7004_due"], out["extended_due_date"]), ("2026-06-15", "2026-10-15"))
        with self.assertRaises(WorkpaperError):
            run(request(form="1120", section_1_6081_5="partnership_books_outside_us"))
        self.assertFalse(run(request())["lines"]["4"])

    def test_hoa_uses_assigned_form_type(self):
        out = run(request(form="1120-H", irs_assigned_form_type="1120", tax="1200.00", paid="200.00"))
        self.assertEqual((out["lines"]["1"], out["lines"]["8"]), ("12", "1000.00"))
        self.assertEqual(out["form_7004_due"], "2026-04-15")
        out = run(request(form="1120-H", irs_assigned_form_type="1120-H"))
        self.assertEqual(out["lines"]["1"], "17")
        with self.assertRaises(WorkpaperError):
            run(request(form="1120-H"))

    def test_short_fiscal_year(self):
        out = run(request(form="1120-S", begins="2025-03-10", ends="2025-09-30", reason="initial_return"))
        self.assertEqual((out["lines"]["1"], out["lines"]["5a"], out["lines"]["5b"]),
                         ("25", {"begins": "2025-03-10", "ends": "2025-09-30"}, "initial_return"))
        self.assertEqual(out["form_7004_due"], "2025-12-15")
        with self.assertRaises(WorkpaperError):
            run(request(begins="2025-03-10", ends="2025-09-30"))
        with self.assertRaises(WorkpaperError):
            run(request(begins="2025-03-10", ends="2025-09-30", reason="other"))
        out = run(request(begins="2025-03-10", ends="2025-09-30", reason="other", short_year_explanation="Merger."))
        self.assertEqual(out["lines"]["5b"], "other")

    def test_consolidated_parent_and_refusals(self):
        member = {"name": "Sub Co", "address": "1 Main St", "ein": "00-0000000"}
        out = run(request(form="1120", consolidated_parent_members=[member], tax="500.00", paid="800.00"))
        self.assertEqual((out["lines"]["3"], out["lines"]["8"]), (True, "0.00"))
        for q in (request(tax="1.00"), request(form="1120-F"), request(consolidated_parent_members=[member]),
                  request(foreign_corporation_without_us_office=True), request(reason="final_return"),
                  request(irs_assigned_form_type="1120")):
            with self.assertRaises(WorkpaperError):
                run(q)


if __name__ == "__main__":
    unittest.main()
