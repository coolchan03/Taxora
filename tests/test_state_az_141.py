"""Hand-checked tests for Arizona 2025 Form 141AZ (taxora/state_az_141.py).

Source (data/az-2025-sources-sha256.json): FORMS_FIDUCIARY_2025_141AZ_i.pdf, "Example of the Computation of
Arizona Fiduciary Income Tax" (Judy Jones estate), and FORMS_FIDUCIARY_2025_141AZ_f.pdf lines 7-31.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_az_141 import compute_az141

JUDY = dict(federal_taxable_income="11957", schedule_b={"B2": "2476", "B6": "8700"},
            beneficiaries=[{"dni": "24000"}, {"dni": "12000"}], fiduciary_dni="13222", reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class AZ141Tests(unittest.TestCase):
    def test_instructions_example(self):
        # B11 = 2,476 - 8,700 = -6,224. DNI 49,222: Jane 48.76%, June 24.38%, estate 26.86%.
        # C16 = -6,224 x 26.86% = -1,671.77 -> 1,672 on line 10b; line 11 = 11,957 - 1,672 = 10,285
        # ("Arizona taxable income $10,285"); tax 2.5% = 257.13 -> 257. Jane's share alone, 48.76%, is -3,035.
        r = compute_az141(**JUDY)
        self.assertEqual((r["B11"], r["C1c"], r["C2c"], r["C12c"]), (-6224, D("48.76"), D("24.38"), D("26.86")))
        self.assertEqual((r["10a"], r["10b"], r["11"], r["16"], r["17"]), (0, 1672, 10285, 10285, 257))
        self.assertEqual(compute_az141(**dict(JUDY, beneficiaries=[{"dni": "24000"}], fiduciary_dni="25222"))["C15"], -3035)

    def test_long_term_gain_subtraction_and_balance(self):
        # Worksheet: 4,000 gain after 2011, nothing on lines 2-4 -> 15d 4,000, 15e 1,000.
        # 16 = 20,000 - 1,000 = 19,000; tax 475; 300 withheld and 100 estimated -> balance due 75.
        r = compute_az141(federal_taxable_income="20000", ltcg_worksheet={"1": "4000"}, lines={"15a": "4000", "15c": "4000"},
                          payments={"21a": "100", "23": "300"}, reviewed=True)
        self.assertEqual((r["15d"], r["15e"], r["16"], r["17"], r["25"], r["28"], r["29"]), (4000, 1000, 19000, 475, 400, 75, 0))
        # A negative worksheet line 5 gives no subtraction; a loss year gives zero taxable income.
        self.assertEqual(compute_az141(federal_taxable_income="5000", ltcg_worksheet={"1": "-500"}, reviewed=True)["15d"], 0)
        self.assertEqual(compute_az141(federal_taxable_income="-2000", reviewed=True)["16"], 0)

    def test_nonresident_schedule_a(self):
        # A6 = Arizona column 16,832 rent - 1,000 fees = 15,832 on line 7; tax 2.5% = 395.80 -> 396.
        r = compute_az141(residency="nonresident", schedule_a={"income": [("32614", "0"), ("16832", "16832")],
                                                                "deductions": [("7500", "1000")]}, reviewed=True)
        self.assertEqual((r["A5"], r["A6"], r["7"], r["17"]), (41946, 15832, 15832, 396))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(residency="nonresident"),
                   dict(schedule_a={"income": [("1", "1")]}),
                   dict(beneficiaries=[{"dni": "10", "percent": "70"}, {"dni": "10", "percent": "40"}]),
                   dict(payments={"30": "10"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_az141(**dict(dict(federal_taxable_income="1000", reviewed=True), **kw))
