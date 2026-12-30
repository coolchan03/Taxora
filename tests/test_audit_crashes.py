"""Crashes found by the 2026-12-30 code audit: each called something that did not exist."""
import unittest
from decimal import Decimal

from taxora.state_ri_schedules import use_tax_schedule_u
from taxora.diagnostics import DiagnosticError
from test_form7004 import request, run


class Form7004Extension(unittest.TestCase):
    def test_estate_additional_extension(self):
        out = run(request(form="1041_estate", request_additional_extension=True))
        self.assertEqual(out["extended_due_date"][:7], "2026-12")


class RhodeIslandScheduleU(unittest.TestCase):
    """2025 RI Schedule U: 7% of actual purchases less other states' tax, or the income table."""

    def test_actual_purchases(self):
        self.assertEqual(use_tax_schedule_u({"purchases": "2000", "sales_tax_paid": "50"}, option=1)["use_tax"], Decimal("90"))
        self.assertEqual(use_tax_schedule_u({"purchases": "100", "sales_tax_paid": "50"}, option=1)["use_tax"], 0)

    def test_lookup_table_and_large_purchases(self):
        for agi, tax in (("0", 0), ("8349", 5), ("8350", 10), ("60000", 40), ("100299", 60), ("200000", 160)):
            self.assertEqual(use_tax_schedule_u({"federal_agi": agi}, option=2)["use_tax"], tax, agi)
        big = {"federal_agi": "60000", "large_purchases": [{"cost": "1500", "sales_tax_paid": "0"}]}
        self.assertEqual(use_tax_schedule_u(big, option=2)["use_tax"], Decimal("145"))

    def test_bad_entries_are_refused(self):
        for entry, option in (({"federal_agi": "1", "large_purchases": [{"cost": "999"}]}, 2),
                              ({"purchases": "1"}, 3), ({}, 1), ({}, 2)):
            with self.assertRaises(DiagnosticError):
                use_tax_schedule_u(entry, option=option)


class BadNumbersAreRefused(unittest.TestCase):
    """Found by random input: junk in a number box raised InvalidOperation or AttributeError."""

    def test_biodiesel_and_mortgage_credit(self):
        from taxora.form8396_mortgage_interest_credit import mortgage_interest_credit
        from taxora.form8864_biodiesel_credit import biodiesel_credit
        for junk in ("abc", "1e999", "NaN", "999999999999999999"):
            with self.assertRaises(DiagnosticError, msg=junk):
                biodiesel_credit(gallons_after_june_2025=junk, reviewed=True)
            with self.assertRaises(DiagnosticError, msg=junk):
                mortgage_interest_credit(interest_paid="1", credit_rate_percent=junk, credit_limit_line8="1", reviewed=True)

    def test_null_json_answer_on_schedule_m3(self):
        from taxora.form1120l_m3 import calculate
        for key in ("part1", "part2", "part3"):
            try:
                calculate({}, {key: "null"})
            except DiagnosticError:
                pass
