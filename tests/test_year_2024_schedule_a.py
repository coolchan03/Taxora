"""2024 Schedule A, hand-checked against f1040sa--2024.pdf and i1040sca--2024.pdf."""
import unittest

from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.individual_payroll import WorkpaperError
from taxora.individual_schedule_a import calculate

from test_individual_schedule_a import expense, fixture, loan, pins, vintage


def pair_2024(**kw):
    a, p = fixture(**kw)
    a["tax_year"], p["tax_year"] = 2024, 2023
    return a, p


def run(pair, **kw):
    a, p = pair
    return calculate(a, p, pins(a, p), **kw)


class ScheduleA2024(unittest.TestCase):
    def test_full_form(self):
        # 1: 9,000 less 7.5% of 100,000 = 1,500. 5d 15,000 -> 5e 10,000. 8a 30,000.
        # 11: 60% of 100,000 = 60,000 of 70,000; no room for the 2019 carryover, which expires.
        r = run(pair_2024(expenses=[expense("medical", "9000"), expense("state_income", "12000"),
                                    expense("real_estate", "3000"), expense("cash_charity60", "70000")],
                          mortgages=[loan()], prior=[vintage(2019, "500")]))
        l = r["line_candidates"]
        self.assertEqual((l["4"], l["5d"], l["5e"], l["8e"], l["11"], l["13"], l["17"]),
                         ("1500.00", "15000.00", "10000.00", "30000.00", "60000.00", "0.00", "101500.00"))
        self.assertEqual(r["charity"]["expired_after_2024_if_itemized"], "500.00")
        self.assertEqual(r["tax_year"], 2024)

    def test_salt_cap_has_no_magi_phaseout_and_mfs_is_half(self):
        for status, agi, want in (("single", "900000", "10000.00"), ("mfs", "900000", "5000.00")):
            r = run(pair_2024(agi=agi, status=status, expenses=[expense("state_income", "60000")]))
            self.assertEqual(r["line_candidates"]["5e"], want)

    def test_carryover_years(self):
        self.assertEqual(run(pair_2024(prior=[vintage(2023, "100")]))["line_candidates"]["13"], "100.00")
        for bad in (2018, 2024):
            with self.assertRaises(WorkpaperError):
                run(pair_2024(prior=[vintage(bad, "100")]))

    def test_casualty_input_must_be_a_2024_result(self):
        with self.assertRaises(WorkpaperError):
            run(pair_2024(), casualty_loss={"to_schedule_a_line_16": "1"})
        r = run(pair_2024(), casualty_loss={"tax_year": 2024, "to_schedule_a_line_16": "250.00"})
        self.assertEqual(r["line_candidates"]["16"], "250.00")

    def test_feeds_form_1040(self):
        sa = run(pair_2024(expenses=[expense("state_income", "12000"), expense("cash_charity60", "10000")]))
        lines = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "25d", "26", "30")}
        lines["1z"] = "100000"
        out = form1040_from_data(filing_status="single", lines=lines, itemized=True, schedule_a=sa, tax_year=2024)
        self.assertEqual(out["form1040"]["12e"], "20000.00")
        self.assertEqual(out["form1040"]["15"], "80000.00")
        with self.assertRaises(FromDataError):
            form1040_from_data(filing_status="single", lines=lines, itemized=True, schedule_a=sa, tax_year=2025)
