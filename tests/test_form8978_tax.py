"""Form 8978 lines 6 and 7 figured from line 5 (taxora/form8978_tax.py; synthetic, hand-checked).

Sources: Instructions for Form 8978 (Rev. December 2024) lines 6 and 7; 2024 and 2025 Instructions for
Form 1040 line 16 (Tax Table, Qualified Dividends and Capital Gain Tax Worksheet); 26 U.S.C. 11(b).
"""
import unittest

from taxora.individual_payroll import WorkpaperError
from tests.test_form8978 import column, request, run


def individual(status="single", qd="0.00", ncg="0.00", **kw):
    d = {"kind": "individual", "filing_status": status, "qualified_dividends": qd, "net_capital_gain": ncg,
         "schedule_d_tax_worksheet_needed": False, "other_line16_taxes": False}
    d.update(kw)
    return d


def year2026(**kw):
    return request(reporting_year_begins="2026-01-01", reporting_year_end="2026-12-31",
                   form_8986_furnished_date="2026-11-20", **kw)


class Form8978TaxTests(unittest.TestCase):
    def test_individual_2024_tax_table(self):
        # Line 5 = 100,000 - 20,000 = 80,000. 2024 Tax Table, single, 80,000-80,050: 12,659
        # (10% of 11,600 + 12% of 35,550 + 22% of 32,875 at the 80,025 midpoint = 12,658.50, rounded).
        r = run(year2026(columns=[column("2024-12-31", income_tax=individual(), tax_shown="12000.00")]))
        c = r["columns"][0]
        self.assertEqual((c["5"], c["6"], c["8"], c["13"]), ("80000.00", "12659.00", "12659.00", "659.00"))
        self.assertEqual(c["line6_statement"]["method"], "irs_tax_table")
        self.assertEqual(r["14"], "659.00")

    def test_individual_2025_qualified_dividends(self):
        # MFJ 2025, taxable 80,000 with 10,000 qualified dividends: all under the 96,700 zero-rate top, so
        # tax is on 70,000 ordinary: 2,385 + 12% of 46,175 at the 70,025 midpoint = 7,926.
        r = run(year2026(columns=[column("2025-12-31", income_tax=individual("mfj", qd="10000.00"),
                                         tax_shown="7926.00")]))
        c = r["columns"][0]
        self.assertEqual((c["6"], c["13"]), ("7926.00", "0.00"))
        self.assertEqual(c["line6_statement"]["method"], "qualified_dividends_capital_gain_tax_worksheet")

    def test_individual_2023_prior_year_engine(self):
        # 2023 Tax Table, single, 80,000-80,050: 10% of 11,000 + 12% of 33,725 + 22% of 35,300 at the
        # 80,025 midpoint = 12,913.
        r = run(year2026(columns=[column("2023-12-31", income_tax=individual(), tax_shown="12913.00")]))
        self.assertEqual((r["columns"][0]["6"], r["columns"][0]["13"]), ("12913.00", "0.00"))

    def test_corporation_21_percent(self):
        r = run(request(columns=[column("2023-12-31", income_tax={"kind": "corporation"}, tax_shown="16000.00")]))
        self.assertEqual((r["columns"][0]["6"], r["columns"][0]["13"]), ("16800.00", "800.00"))

    def test_individual_form_6251_line_7(self):
        # Form 6251 (2025) single, AGI 300,000, line 14 20,000: line 4 280,000, exemption 88,100,
        # line 6 191,900 at 26% = 49,894 less regular tax 40,000 = AMT 9,894.
        amt = {"kind": "individual_form_6251", "filing_status": "single", "agi": "300000.00",
               "line14": "20000.00", "sch1a37": "0.00", "salt_addback": "0.00", "refund": "0.00",
               "nol": "0.00", "regular_tax": "40000.00", "other_adjustments": {},
               "net_capital_gain": "0.00", "qualified_dividends": "0.00"}
        r = run(year2026(columns=[column("2025-12-31", income_tax="40000.00", alternative_minimum_tax=amt,
                                         tax_shown="40000.00")]))
        c = r["columns"][0]
        self.assertEqual((c["7"], c["8"], c["13"]), ("9894.00", "49894.00", "9894.00"))
        self.assertFalse(any("Form 6251 line 10" in n for n in r["review_notes"]))
        amt["regular_tax"] = "39000.00"
        r = run(year2026(columns=[column("2025-12-31", income_tax="40000.00", alternative_minimum_tax=amt,
                                         tax_shown="40000.00")]))
        self.assertTrue(any("Form 6251 line 10" in n for n in r["review_notes"]))

    def test_refusals(self):
        for spec, year in ((individual(), "2012-12-31"), (individual(), "2023-06-30"), (individual(other_line16_taxes=True), "2024-12-31"),
                           (individual(schedule_d_tax_worksheet_needed=True), "2024-12-31"),
                           ({"kind": "corporation"}, "2018-06-30"), ({"kind": "trust"}, "2024-12-31"),
                           (individual(status="widow"), "2024-12-31")):
            with self.subTest(spec=spec, year=year), self.assertRaises(WorkpaperError):
                run(year2026(columns=[column(year, income_tax=spec)]))
        with self.assertRaises(WorkpaperError):
            run(year2026(columns=[column("2025-12-31", alternative_minimum_tax={"kind": "individual_form_6251"})]))


if __name__ == "__main__":
    unittest.main()
