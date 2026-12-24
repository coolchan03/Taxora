"""The independent 2011-2023 year-value check (scripts/verify_prior_years_pdftotext.py).

The parsing is tested on small synthetic text shaped like pdftotext's layout output. The full check
against the pinned IRS PDFs runs when TAXORA_PRIOR_PDF_DIR names a folder holding i1040gi--YEAR.pdf,
f1040--YEAR.pdf and f1040sse--YEAR.pdf (they are never committed); on 2026-12-24 it passed for all thirteen years.
"""
import importlib.util
import os
import unittest
from decimal import Decimal as D
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "verify_prior", Path(__file__).resolve().parents[1] / "scripts" / "verify_prior_years_pdftotext.py")
v = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(v)


class Parsing(unittest.TestCase):
    def test_table_rows_stop_at_text(self):
        page = ("2023 Tax Table\nYour tax is—\n"
                " 93,950    94,000     15,982    11,290   15,982   14,376    96,950    97,000     16,674    11,950"
                "   16,674   15,068    99,950 100,000       17,394    12,610   17,394   15,788\n"
                " 94,000    94,050     15,993    11,301   15,993   14,387    97,000    97,050     16,686    11,961"
                "   16,686   15,080                            or over\n")
        rows = v.table_rows(page, 2023)
        self.assertEqual(rows[99950], (99950, 100000, 17394, 12610, 17394, 15788))
        self.assertEqual(rows[97000], (97000, 97050, 16686, 11961, 16686, 15080))
        self.assertEqual(len(rows), 5)

    def test_computation_reads_the_2018_typo(self):
        text = ("2018 Tax Computation Worksheet\nSection A\n"
                "At least $100,000 but not over $157,500 $   × 24% (0.24)  $  $ 5,710.50  $\n"
                "Over $500.000                           $   × 37% (0.37)  $  $ 34,310.50  $\n"
                "Section B\nSection C\nSection D\n")
        self.assertEqual(v.computation(text, 2018)["single"],
                         ((100000, 24, D("5710.50")), (500000, 37, D("34310.50"))))

    def test_qdcgt_and_margin(self):
        text = ("$44,625 if single or married filing separately,\n $89,250 if married filing jointly or qualifying "
                "surviving spouse,   . . 6.\n $59,750 if head of household.\n13. Enter:\n $492,300 if single,\n"
                " $276,900 if married filing separately,   . .\n $553,850 if married filing jointly or qualifying "
                "surviving spouse,\n $523,050 if head of household.\n")
        q = v.qdcgt(text)
        self.assertEqual((q["zero_top"]["hoh"], q["fifteen_top"]["mfs"], q["fifteen_top"]["qss"]),
                         (D("59750"), D("276900"), D("553850")))
        margin = ("Deduction for—  5a\n• Single or   6a\n  $13,850     7\n• Married filing\n"
                  "  $27,700     10\n• Head of\n  $20,800\n")
        self.assertEqual(v.standard_deduction(margin)["hoh"], D("20800"))

    def test_schedule_se(self):
        text = ("compensation. If $160,200 or more, skip lines\n   8b through 10\n"
                "Farm Optional Method. You may use this method only if (a) your gross farm income1 wasn\u2019t more than\n"
                "$9,840, or (b) your net farm profits2 were less than $7,103.\n"
                " 15    Enter the smaller of: two-thirds (2/3) of gross farm income1 (not less than zero) or $6,560.\n")
        self.assertEqual(v.schedule_se(text), {"wage_base": D("160200"), "optional_max": D("6560"),
                                               "farm_gross_limit": D("9840"), "profit_limit": D("7103")})


@unittest.skipUnless(os.environ.get("TAXORA_PRIOR_PDF_DIR"), "pinned 2018-2023 IRS PDFs not present")
class AgainstThePdfs(unittest.TestCase):
    def test_all_years(self):
        for year in range(2011, 2024):
            with self.subTest(year=year):
                self.assertTrue(v.check(os.environ["TAXORA_PRIOR_PDF_DIR"], year))


if __name__ == "__main__":
    unittest.main()
