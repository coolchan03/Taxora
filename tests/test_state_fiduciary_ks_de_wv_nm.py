"""2025 fiduciary returns: Kansas K-41, Delaware FID-TAX, West Virginia IT-141 and New Mexico FID-1.

Rules and hand-worked examples are cited in each test class. Official 2025 PDFs are pinned in
data/<state>-2025-sources-sha256.json and stored under the gitignored references/ folder.
"""
import io
import json
import os
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states
from taxora.reference_files import reference_path
from taxora.state_de_fiduciary import compute_fid_tax, tax_on_income as de_tax
from taxora.state_ks_fiduciary import compute_k41, tax_on_income as ks_tax
from taxora.state_nm_fiduciary import compute_fid1, tax_on_income as nm_tax
from taxora.state_wv_fiduciary import compute_it141, rate_schedule_tax

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})


class KansasK41Tests(unittest.TestCase):
    def test_tax_computation_schedule(self):
        # Form K-41 last page: 5.2% to $23,000; $1,196 plus 5.58% over $23,000.
        self.assertEqual(ks_tax(0), 0)
        self.assertEqual(ks_tax(23000), 1196)
        self.assertEqual(ks_tax(50000), 2703)            # 1,196 + 27,000 x 5.58% = 2,702.60
        self.assertEqual(ks_tax(89000), 4879)            # 1,196 + 66,000 x 5.58% = 4,878.80

    def test_main_return_part_i_and_refund(self):
        # 25a = 1,000 -> 25f = 1,000, 26h = 0, 27 = 1,000; line 2 = 1,000; line 3 = 51,000;
        # line 4 = 1,196 + 28,000 x 5.58% = 2,758.40 -> 2,758; line 7 = 2,758; line 11 = 2,758;
        # line 19 = 3,000 withholding; line 24 = 3,000 - 2,758 = 242.
        r = compute_k41(federal_taxable_income=50000, additions_25a=1000, kansas_withholding=3000, reviewed=True)
        self.assertEqual((r["1"], r["2"], r["3"], r["4"], r["7"]), (50000, 1000, 51000, 2758, 2758))
        self.assertEqual((r["10"], r["11"], r["19"], r["20"], r["23"], r["24"]), (0, 2758, 3000, 0, 0, 242))
        self.assertEqual((r["25a"], r["25f"], r["26h"], r["27"]), (1000, 1000, 0, 1000))

    def test_direct_modification_and_other_state_worksheet(self):
        # Direct line 2 modification 200: 50,200 -> 1,196 + 27,200 x 5.58% = 2,713.76 -> 2,714.
        r = compute_k41(federal_taxable_income=50000, modifications=200, reviewed=True)
        self.assertEqual((r["2"], r["3"], r["4"], r["25f"], r["27"]), (200, 50200, 2714, 0, 0))
        # Other state credit worksheet: tax 2,758; paid 500; ratio 25,500 / 51,000 = 50%;
        # limitation 2,758 x 50% = 1,379; credit = lesser of 500 and 1,379 = 500.
        w = compute_k41(federal_taxable_income=50000, additions_25a=1000, other_state_tax_paid=500,
                        other_state_taxable_income=25500, reviewed=True)
        self.assertEqual((w["7"], w["8"], w["10"], w["11"]), (2758, 500, 500, 2258))
        # Ratio over 100% is capped at 100%: credit cannot exceed the Kansas tax (2,758).
        capped = compute_k41(federal_taxable_income=50000, additions_25a=1000, other_state_tax_paid=5000,
                             other_state_taxable_income=60000, reviewed=True)
        self.assertEqual((capped["8"], capped["11"]), (2758, 0))

    def test_lump_sum_and_months_interest_penalty(self):
        # Line 5 = 13% of the federal Form 4972 tax: 1,000 x 13% = 130.
        r = compute_k41(federal_taxable_income=20000, lump_sum_federal_tax=1000, reviewed=True)
        self.assertEqual((r["4"], r["5"], r["7"]), (1040, 130, 1170))
        # Underpayment 2,758 with 2 whole months: penalty 1%/month = 55.16 -> 55; interest is entered (37);
        # line 23 = 2,850. The pinned booklet gives no interest rate, so interest_months is refused.
        late = compute_k41(federal_taxable_income=50000, additions_25a=1000, interest="37",
                           penalty_months=2, reviewed=True)
        self.assertEqual((late["20"], late["21"], late["22"], late["23"]), (2758, 37, 55, 2850))
        with self.assertRaisesRegex(ValueError, "interest amount"):
            compute_k41(federal_taxable_income=50000, additions_25a=1000, interest_months=2, reviewed=True)
        # Penalty is capped at 24% of line 20: 2,758 x 24% = 661.92 -> 662.
        capped = compute_k41(federal_taxable_income=50000, additions_25a=1000, penalty_months=120, reviewed=True)
        self.assertEqual(capped["22"], 662)

    def test_refusals_and_switch(self):
        for error, kw in (
            ("reviewed", {"reviewed": False}),
            ("nonresident", {"residency": "nonresident"}),
            ("either the direct modification", {"modifications": 10, "additions_25a": 10}),
            ("line 10", {"federal_taxable_income": 10000, "other_nonrefundable_credits": 600}),
            ("lines 21-22", {"federal_taxable_income": 10000, "estimated_tax_paid": 10000, "penalty": 5}),
            ("enter a dollar amount", {"federal_taxable_income": "oops"}),
            ("line 25a cannot be negative", {"federal_taxable_income": 1000, "additions_25a": -1}),
            ("line 18", {"federal_taxable_income": 1000, "kansas_withholding": 100, "overpayment_original": 200}),
            ("line 8", {"federal_taxable_income": 1000, "other_state_credit": 10, "other_state_tax_paid": 20}),
            ("line 5", {"federal_taxable_income": 1000, "lump_sum_tax": 10, "lump_sum_federal_tax": 100}),
            ("line 21", {"federal_taxable_income": 1000, "interest_months": 1, "interest": 5}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_k41(**{"federal_taxable_income": 1000, "reviewed": True, **kw})
        # A negative line 2 modification reduces taxable income: 50,000 - 2,000 = 48,000;
        # tax = 1,196 + 25,000 x 5.58% = 2,591.
        negative = compute_k41(federal_taxable_income=50000, modifications=-2000, reviewed=True)
        self.assertEqual((negative["2"], negative["3"], negative["4"]), (-2000, 48000, 2591))
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            compute_k41(federal_taxable_income=-500, other_state_tax_paid=10, other_state_taxable_income=10, reviewed=True)
        with self.assertRaisesRegex(ValueError, "enter the Kansas taxable income"):
            ks_tax("oops")
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_k41(federal_taxable_income=1, reviewed=True)


class DelawareFidTaxTests(unittest.TestCase):
    def test_rate_schedule(self):
        # FID-TAX page 2 rate schedule. Whole dollars, half-up like PIT-RES.
        self.assertEqual(de_tax(2000), 0)
        self.assertEqual(de_tax(5000), 66)
        self.assertEqual(de_tax(10000), 261)
        self.assertEqual(de_tax(20000), 741)
        self.assertEqual(de_tax(25000), 1001)
        self.assertEqual(de_tax(50000), 2389)             # 1,001 + 25,000 x 5.55% = 2,388.50 -> 2,389
        self.assertEqual(de_tax(60000), 2944)             # 2,943.50 -> 2,944
        self.assertEqual(de_tax(70000), 3604)             # 2,943.50 + 660 = 3,603.50 -> 3,604

    def test_main_return_and_overpayment(self):
        r = compute_fid_tax(federal_taxable_income=50000, reviewed=True)
        self.assertEqual((r["1"], r["4"], r["7"], r["8"], r["10"], r["12"]), (50000, 50000, 50000, 2389, 2389, 2389))
        # 4 = 50,000 + 1,000 - 500 = 50,500; 7 = 50,500 + 200 - 300 = 50,400;
        # 8 = 1,001 + 25,400 x 5.55% = 2,410.70 -> 2,411; 11 = 2,000 -> 12 = 411;
        # 17 = 500 -> overpayment 19a = 89; 19c = 40 -> 19b = 49.
        r = compute_fid_tax(federal_taxable_income=50000, esbt_income=1000, esbt_net_modification=-500,
                            fiduciary_modifications=200, income_nonresident_beneficiaries=300,
                            nonrefundable_credits=2000, estimated_payments=500, credit_to_2026=40, reviewed=True)
        self.assertEqual((r["4"], r["7"], r["8"], r["11"], r["12"]), (50500, 50400, 2411, 2000, 411))
        self.assertEqual((r["15"], r["17"], r["18"], r["19a"], r["19b"], r["19c"]), (500, 500, 0, 89, 49, 40))

    def test_refusals_and_switch(self):
        for error, kw in (
            ("reviewed", {"reviewed": False}),
            ("nonresident", {"residency": "nonresident"}),
            ("line 7", {"federal_taxable_income": 0, "income_nonresident_beneficiaries": 100}),
            ("line 11", {"federal_taxable_income": 1000, "nonrefundable_credits": 10}),
            ("line 16", {"federal_taxable_income": 1000, "previous_refunds": 100}),
            ("line 19c", {"federal_taxable_income": 10000, "estimated_payments": 500, "credit_to_2026": 500}),
            ("line 2 cannot be negative", {"federal_taxable_income": 1000, "esbt_income": -1}),
            ("enter a dollar amount", {"federal_taxable_income": "oops"}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_fid_tax(**{"federal_taxable_income": 1000, "reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_fid_tax(federal_taxable_income=1, reviewed=True)


class WestVirginiaIT141Tests(unittest.TestCase):
    def test_rate_schedule(self):
        # IT-141 instructions page 8: 2.22% / $222 + 2.96% / $666 + 3.33% / $1,165.50 + 4.44% / $2,053.50 + 4.82%.
        self.assertEqual(rate_schedule_tax(0), 0)
        self.assertEqual(rate_schedule_tax(10000), 222)
        self.assertEqual(rate_schedule_tax(25000), 666)
        self.assertEqual(rate_schedule_tax(40000), 1166)       # 1,165.50 -> 1,166
        self.assertEqual(rate_schedule_tax(50000), 1610)       # 1,165.50 + 444 = 1,609.50 -> 1,610
        self.assertEqual(rate_schedule_tax(60000), 2054)       # 2,053.50 -> 2,054
        self.assertEqual(rate_schedule_tax(70000), 2536)       # 2,053.50 + 482 = 2,535.50 -> 2,536

    def test_combined_tax_and_beneficiary_withholding(self):
        # 4 = 50,000 + 1,000 = 51,000; 5 = 1,165.50 + 11,000 x 4.44% = 1,653.90 -> 1,654; 7 = 1,654 - 100 = 1,554;
        # 9 = 10,000 x 4.82% = 482; 10 = 2,036; 16 = 200; 17 = 1,836.
        r = compute_it141(federal_taxable_income=50000, additions=1000, credits=100, nonresident_beneficiary_income=10000,
                          west_virginia_withholding=200, reviewed=True)
        self.assertEqual((r["4"], r["5"], r["6"], r["7"]), (51000, 1654, 100, 1554))
        self.assertEqual((r["8"], r["9"], r["10"], r["16"], r["17"], r["18"]), (10000, 482, 2036, 200, 1836, 0))

    def test_overpayment_and_final_figures(self):
        # Tax 1,610; estimated 2,000 -> overpayment 390; 100 credited to next year -> refund 290.
        r = compute_it141(federal_taxable_income=50000, estimated_payments=2000, credit_to_next_year=100, reviewed=True)
        self.assertEqual((r["5"], r["10"], r["16"], r["17"], r["18"], r["19"], r["20"]), (1610, 1610, 2000, 0, 390, 100, 290))
        # Federal 10,000: tax 222; credits 22 -> 200; payments 100 + 50 + 25 + 10 - 5 = 180 -> balance 20.
        r = compute_it141(federal_taxable_income=10000, credits=22, west_virginia_withholding=100, refundable_credits=50,
                          estimated_payments=25, paid_with_original=10, overpayment_previously_refunded=5, reviewed=True)
        self.assertEqual((r["5"], r["7"], r["16"], r["17"]), (222, 200, 180, 20))

    def test_refusals_and_switch(self):
        for error, kw in (
            ("reviewed", {"reviewed": False}),
            ("nonresident", {"residency": "nonresident"}),
            ("line 6", {"federal_taxable_income": 1000, "credits": 100}),
            ("line 15", {"federal_taxable_income": 1000, "overpayment_previously_refunded": 10}),
            ("line 19", {"federal_taxable_income": 1000, "estimated_payments": 100, "credit_to_next_year": 200}),
            ("line 2 cannot be negative", {"federal_taxable_income": 1000, "additions": -1}),
            ("enter a dollar amount", {"federal_taxable_income": "oops"}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_it141(**{"federal_taxable_income": 1000, "reviewed": True, **kw})
        with self.assertRaisesRegex(ValueError, "enter the West Virginia taxable income"):
            rate_schedule_tax("oops")
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_it141(federal_taxable_income=1, reviewed=True)


class NewMexicoFID1Tests(unittest.TestCase):
    def test_tax_rate_table(self):
        # 2025 FID-1 instructions page 9: 1.5% / $82.50 + 3.2% / $434.50 + 4.3% / $1,165.50 + 4.7% /
        # $2,716.50 + 4.9% / $9,748 + 5.9%.
        self.assertEqual(nm_tax(0), 0)
        self.assertEqual(nm_tax(5500), 83)                    # 82.50 -> 83
        self.assertEqual(nm_tax(16500), 435)                  # 434.50 -> 435
        self.assertEqual(nm_tax(33500), 1166)                 # 1,165.50 -> 1,166
        self.assertEqual(nm_tax(50000), 1941)                 # 1,165.50 + 16,500 x 4.7% = 1,941
        self.assertEqual(nm_tax(66500), 2717)                 # 2,716.50 -> 2,717
        self.assertEqual(nm_tax(210000), 9748)
        self.assertEqual(nm_tax(250000), 12108)               # 9,748 + 40,000 x 5.9%

    def test_main_return_percentage_and_details(self):
        r = compute_fid1(federal_taxable_income=50000, reviewed=True)
        self.assertEqual((r["4"], r["5"], r["7"], r["9"], r["12"], r["22"], r["29"], r["35"]),
                         (50000, 1941, 1941, 1941, 1941, 1941, 1941, 0))
        self.assertNotIn("6", r)
        # Additions detail: 1,000 NOL + 500 U.S. interest -> line 2 = 1,000, line 3 = 500, line 4 = 50,500;
        # tax = 1,165.50 + 17,000 x 4.7% = 1,964.50 -> 1,965; 50% -> line 7 = 982.50 -> 983; payments 500 -> due 483.
        p = compute_fid1(federal_taxable_income=50000, nm_percentage="50", federal_nol_carryover="1000",
                         us_obligation_interest="500", total_payments="500", reviewed=True)
        self.assertEqual((p["2"], p["3"], p["4"], p["5"], p["6"], p["7"]), (1000, 500, 50500, 1965, Decimal("50.0000"), 983))
        self.assertEqual((p["12"], p["28"], p["29"], p["33"], p["35"]), (983, 500, 483, 0, 0))

    def test_withholding_composite_and_refund(self):
        # Tax on 20,000 = 434.50 + 3,500 x 4.3% = 585; withholding: 5,000 x 5.9% = 295, passed 200 -> 18 = 95;
        # composite: 1,000 x 5.9% = 59; line 22 = 585 + 95 + 59 = 739.
        # Payments: 300 + 10 + 20 + 30 - 15 = 345; due 394 + penalty 10 + interest 5 = 409.
        r = compute_fid1(federal_taxable_income=20000, distributions_withholding=5000,
                         withholding_passed_to_beneficiaries=200, composite_distributions=1000,
                         total_payments=300, withholding_other=10, withholding_oil_gas=20, withholding_pte=30,
                         passed_to_beneficiaries=15, penalty=10, interest=5, reviewed=True)
        self.assertEqual((r["5"], r["16"], r["18"], r["21"], r["22"]), (585, 295, 95, 59, 739))
        self.assertEqual((r["28"], r["29"], r["32"], r["33"]), (345, 394, 409, 0))
        # Refund: tax on 10,000 = 82.50 + 4,500 x 3.2% = 226.50 -> 227; payments 500 -> 33 = 273;
        # 73 applied to 2026 -> 33b = 200; refundable credits 50 -> line 35 = 250.
        f = compute_fid1(federal_taxable_income=10000, total_payments=500, apply_to_2026=73, refundable_credits=50, reviewed=True)
        self.assertEqual((f["5"], f["12"], f["33"], f["33a"], f["33b"], f["34"], f["35"]), (227, 227, 273, 73, 200, 50, 250))

    def test_refusals_and_switch(self):
        for error, kw in (
            ("reviewed", {"reviewed": False}),
            ("either the direct total", {"additions": 10, "federal_nol_carryover": 10}),
            ("either the direct total", {"deductions": 10, "us_obligation_interest": 10}),
            ("line 4", {"federal_taxable_income": 100, "nm_nol_deduction": 200}),
            ("line 6", {"federal_taxable_income": 1000, "nm_percentage": "101"}),
            ("line 6", {"federal_taxable_income": 1000, "nm_percentage": "abc"}),
            ("lines 10-11", {"federal_taxable_income": 1000, "other_state_credit": 500}),
            ("line 17", {"federal_taxable_income": 1000, "distributions_withholding": 100,
                         "withholding_passed_to_beneficiaries": 10}),
            ("line 27", {"federal_taxable_income": 1000, "withholding_other": 5, "passed_to_beneficiaries": 10}),
            ("lines 30-31", {"federal_taxable_income": 1000, "total_payments": 1000, "penalty": 5}),
            ("line 33a", {"federal_taxable_income": 10000, "total_payments": 500, "apply_to_2026": 300}),
            ("line 2 cannot be negative", {"federal_taxable_income": 1000, "federal_nol_carryover": -1}),
            ("enter a dollar amount", {"federal_taxable_income": "oops"}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_fid1(**{"federal_taxable_income": 1000, "reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_fid1(federal_taxable_income=1, reviewed=True)


class FiduciaryBPrintAndEntryTests(unittest.TestCase):
    REFS = {
        "KS": ("US-KS", "k-4125.pdf", "KS K-41", 39),
        "DE": ("US-DE", "FID-TAX_2025.pdf", "DE FID-TAX", 21),
        "WV": ("US-WV", "it141.2025.pdf", "WV IT-141", 20),
        "NM": ("US-NM", "2025fid-1.pdf", "NM FID-1", 34),
    }
    KEYS = {"KS": "KS-K41", "DE": "DE-FID", "WV": "WV-IT141", "NM": "NM-FID1"}

    def test_maps_are_pinned_and_reachable_from_entry_screens(self):
        for code, (_folder, _filename, form, count) in self.REFS.items():
            with self.subTest(code):
                self.assertIn(form, entry_states.FORMS)
                pins = json.loads((ROOT / "data" / f"{code.lower()}-2025-sources-sha256.json").read_text(encoding="utf-8"))
                sha = {row["sha256"] for row in pins["files"]}
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{self.KEYS[code]}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                self.assertIn(data["sha256"], sha)
                self.assertEqual(len(data["lines"]), count)
                self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count)

    def test_printed_values_land_in_the_pdf_text(self):
        results = {
            "KS": compute_k41(federal_taxable_income=50000, additions_25a=1000, kansas_withholding=3000, reviewed=True),
            "DE": compute_fid_tax(federal_taxable_income=50000, nonrefundable_credits=2000, estimated_payments=500,
                                  credit_to_2026=40, reviewed=True),
            "WV": compute_it141(federal_taxable_income=50000, additions=1000, credits=100,
                                nonresident_beneficiary_income=10000, west_virginia_withholding=200, reviewed=True),
            "NM": compute_fid1(federal_taxable_income=50000, nm_percentage="50", federal_nol_carryover="1000",
                               us_obligation_interest="500", total_payments="500", reviewed=True),
        }
        expected = {
            "KS": ("51000", "2758", "3000", "242", "1000"),
            "DE": ("2389", "389", "111", "71", "40"),
            "WV": ("51000", "1654", "1554", "482", "2036", "1836"),
            "NM": ("50500", "1965", "983", "483"),
        }
        for code, (folder, filename, form, _count) in self.REFS.items():
            with self.subTest(code):
                template = reference_path("state-local", folder, "2025", filename)
                if not template.exists():
                    self.skipTest("official fiduciary PDFs are not in this checkout (references/ is gitignored)")
                with ON:
                    pdf, printed = print_states.fill(form, template, results[code])
                text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
                self.assertIn("TAXORA REVIEW COPY", text)
                for value in expected[code]:
                    self.assertIn(value, text)
                if code == "KS":
                    self.assertEqual(len(PdfReader(io.BytesIO(pdf)).pages), 2)   # page 1 and Part I page 2

    def test_entry_screens_compute(self):
        with ON:
            self.assertEqual(entry_states.compute("KS K-41", {"federal_taxable_income": "10000", "reviewed": "1"})["4"], 520)
            self.assertEqual(entry_states.compute("DE FID-TAX", {"federal_taxable_income": "10000", "reviewed": "1"})["8"], 261)
            self.assertEqual(entry_states.compute("WV IT-141", {"federal_taxable_income": "10000", "reviewed": "1"})["5"], 222)
            self.assertEqual(entry_states.compute("NM FID-1", {"federal_taxable_income": "10000", "reviewed": "1"})["5"], 227)

    def test_all_public_functions_are_gated(self):
        for module in ("state_ks_fiduciary", "state_de_fiduciary", "state_wv_fiduciary", "state_nm_fiduciary"):
            with self.subTest(module), OFF, self.assertRaisesRegex(ValueError, "not active"):
                if module == "state_ks_fiduciary":
                    ks_tax(1000)
                elif module == "state_de_fiduciary":
                    de_tax(1000)
                elif module == "state_wv_fiduciary":
                    rate_schedule_tax(1000)
                else:
                    nm_tax(1000)


if __name__ == "__main__":
    unittest.main()
