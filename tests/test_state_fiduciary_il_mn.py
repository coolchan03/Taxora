"""2025 state fiduciary returns: Illinois Form IL-1041 and Minnesota Form M2.

Rules and hand-worked examples are cited from the pinned official 2025 forms and instructions in
data/il-2025-sources-sha256.json and data/mn-2025-sources-sha256.json (files under references/state-local/).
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
from taxora.state_il_1041 import compute_il1041
from taxora.state_mn_m2 import compute_m2

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})


def D(v):
    return Decimal(str(v))


class Illinois1041Tests(unittest.TestCase):
    def test_trust_main_return(self):
        # Federal taxable 50,000 + federal exemption 100 + IL tax addback 200 + exempt interest 300 = 50,600;
        # less U.S. Treasury interest 400 = 50,200 base income; standard exemption 1,000 (AGI 200,000 <= 250,000)
        # -> 49,200 net income. Trust replacement tax 1.5% = 738; income tax 4.95% = 2,435.40 -> 2,435;
        # total 3,173 less 3,000 withholding = 173 due.
        r = compute_il1041(federal_taxable_income=50000, federal_agi=200000, entity_type="trust",
                           federal_exemption=100, il_tax_deducted=200, exempt_interest=300,
                           us_treasury_interest=400, il_withholding=3000, reviewed=True)
        self.assertEqual([r[k] for k in ("11", "12", "25", "26", "27", "31", "33")],
                         [50600, 50600, 400, 50200, 50200, 1000, 49200])
        self.assertEqual([r[k] for k in ("34", "36", "40", "41", "42", "44", "48")],
                         [738, 738, 738, 49200, 2435, 2435, 2435])
        self.assertEqual([r[k] for k in ("49", "50", "54", "56", "57", "59", "61")],
                         [738, 2435, 3173, 3000, 0, 0, 173])
        self.assertEqual((r["5b"], r["10b"], r["13b"], r["24b"]), (200, 0, 0, 0))

    def test_estate_high_agi_exemption_zero_and_overpayment(self):
        # Estate: Step 5 replacement tax lines are zero. AGI 260,000 > 250,000 -> exemption 0.
        # 30,000 + 100 = 30,100; 4.95% = 1,489.95 -> 1,490; payments 100 + 600 + 1,000 = 1,700 ->
        # overpayment 210; 60 credited forward; refund 150.
        r = compute_il1041(federal_taxable_income=30000, federal_agi=260000, entity_type="estate",
                           federal_exemption=100, payments_prior_overpayment=100, payments_before_filing=600,
                           il_withholding=1000, credit_forward=60, reviewed=True)
        self.assertEqual([r[k] for k in ("11", "26", "29", "31", "33")], [30100, 30100, 30100, 0, 30100])
        self.assertEqual([r[k] for k in ("34", "35", "36", "37", "38", "39", "40", "49")], [0, 0, 0, 0, 0, 0, 0, 0])
        self.assertEqual([r[k] for k in ("42", "48", "54", "56", "57", "58", "59", "61")],
                         [1490, 1490, 1490, 1700, 210, 60, 150, 0])

    def test_rounding_credits_and_surcharges(self):
        # 10,100 x 4.95% = 499.95 -> 500; credits above the tax leave line 48 at zero (form floor).
        r = compute_il1041(federal_taxable_income=10100, federal_agi=300000, entity_type="estate",
                           income_tax_credits=9999, cannabis_surcharge=10, gaming_surcharge=20,
                           pass_through_withholding=30, reviewed=True)
        self.assertEqual((r["31"], r["33"], r["42"], r["44"], r["47"], r["48"]), (0, 10100, 500, 500, 9999, 0))
        self.assertEqual((r["51"], r["52"], r["53"], r["54"], r["61"]), (10, 20, 30, 60, 60))

    def test_refusals(self):
        base = dict(federal_taxable_income=1000, federal_agi=10000, reviewed=True)
        cases = [
            ("reviewed", dict(reviewed=False)),
            ("entity_type", dict(entity_type="partnership")),
            ("residency", dict(residency="other")),
            ("Schedule NR", dict(residency="nonresident")),
            ("short tax year", dict(short_tax_year=True)),
            ("federal adjusted gross income", dict(federal_agi=None)),
            ("line 2 cannot be negative", dict(federal_nol_deduction=-1)),
            ("line 30", dict(federal_taxable_income=-500, il_net_loss_deduction=10)),
            ("trusts only", dict(entity_type="estate", replacement_recapture=10)),
            ("line 58", dict(payments_before_filing=300, credit_forward=400)),
            ("enter a dollar amount", dict(federal_nol_deduction="oops")),
        ]
        for words, kw in cases:
            with self.subTest(words=words, kw=kw), self.assertRaisesRegex(ValueError, words):
                compute_il1041(**{**base, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_il1041(**base)

    def test_short_tax_year_refused_and_loss_income(self):
        # Line 1 may be a loss; line 33 floors at zero; no tax or replacement tax.
        r = compute_il1041(federal_taxable_income=-5000, federal_agi=1000, entity_type="trust", reviewed=True)
        self.assertEqual((r["11"], r["26"], r["29"], r["33"], r["42"], r["61"]), (-5000, -5000, -5000, 0, 0, 0))
        with self.assertRaisesRegex(ValueError, "short tax year"):
            compute_il1041(federal_taxable_income=1000, federal_agi=1000, short_tax_year=True, reviewed=True)

    def test_public_function_is_gated(self):
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_il1041(federal_taxable_income=1, federal_agi=1, reviewed=True)


class MinnesotaM2Tests(unittest.TestCase):
    def test_rate_schedule(self):
        # 2025 M2 instructions p. 21: 5.35% to 23,810; 1,273.84 + 6.80% to 94,590;
        # 6,086.88 + 7.85% to 165,205; 11,630.16 + 9.85% above.
        f = lambda income: compute_m2(federal_taxable_income=income, reviewed=True)["10"]
        self.assertEqual((f(0), f(-5000)), (0, 0))
        self.assertEqual(f(10000), 535)                         # 10,000 x 5.35%
        self.assertEqual(f(50000), 3055)                        # 1,273.84 + 26,190 x 6.80% = 3,054.76
        self.assertEqual(f(100000), 6512)                       # 6,086.88 + 5,410 x 7.85% = 6,511.57 -> 6,512
        self.assertEqual(f(200000), 15057)                      # 11,630.16 + 34,795 x 9.85% = 15,057.47

    def test_trust_main_return_and_credits(self):
        # 60,000 + additions 1,000 = 61,000; less subtractions 500 = 60,500 taxable;
        # tax 1,273.84 + 36,690 x 6.80% = 3,768.76 -> 3,769.
        # Nonrefundable credits 100 + 50 + 25 + 25 = 200 -> 26 = 3,569.
        # Payments 500 + 3,000 = 3,500 -> line 35 = 69; charges 10 + 5 + 20 = 35 -> amount due 104.
        r = compute_m2(federal_taxable_income=60000, entity_type="trust", additions=1000, subtractions=500,
                       other_state_credit=100, research_credit_nonrefundable=50, other_nonrefundable_credits=25,
                       carryover_credits=25, mn_withholding=500, estimated_payments=3000, penalty=10,
                       interest=5, additional_est_charge=20, reviewed=True)
        self.assertEqual([r[k] for k in ("1", "4", "5", "6", "8", "9", "10", "15")],
                         [60000, 1000, 61000, 500, 500, 60500, 3769, 3769])
        self.assertEqual([r[k] for k in ("25", "26", "34", "35", "36", "37", "38", "39", "40", "42")],
                         [200, 3569, 3500, 69, 10, 5, 20, 104, 0, 0])

    def test_estate_overpayment_and_extra_taxes(self):
        # 20,000 x 5.35% = 1,070; withholding 1,200 -> overpayment 130; 30 applied to 2026 -> refund 100.
        # Line 13 = M1LS 0 + M2MT 0; ESBT, NIIT and composite taxes enter line 15.
        r = compute_m2(federal_taxable_income=20000, entity_type="estate", mn_withholding=1200,
                       apply_to_2026=30, reviewed=True)
        self.assertEqual([r[k] for k in ("10", "15", "26", "34", "35", "39", "40", "41", "42")],
                         [1070, 1070, 1070, 1200, 0, 0, 130, 30, 100])
        e = compute_m2(federal_taxable_income=20000, entity_type="estate", m1ls_tax=100, m2mt_tax=50,
                       esbt_tax=10, niit=20, composite_tax=30, reviewed=True)
        self.assertEqual((e["13a"], e["13b"], e["13"], e["15"]), (100, 50, 150, 1280))
        # Negative Schedule M2NM income (loss) reduces the subtraction: 50,000 - (-5,000) = 55,000.
        n = compute_m2(federal_taxable_income=50000, non_minnesota_income=-5000, reviewed=True)
        self.assertEqual((n["7"], n["8"], n["9"]), (-5000, -5000, 55000))

    def test_refusals(self):
        base = dict(federal_taxable_income=1000, reviewed=True)
        cases = [
            ("reviewed", dict(reviewed=False)),
            ("entity_type", dict(entity_type="partnership")),
            ("line 2 cannot be negative", dict(m2nm_deductions=-1)),
            ("line 3 cannot be negative", dict(lump_sum_capital_gain=-1)),
            ("line 4 cannot be negative", dict(additions=-1)),
            ("line 36 cannot be negative", dict(penalty=-1)),
            ("line 38", dict(entity_type="estate", additional_est_charge=10)),
            ("line 41", dict(federal_taxable_income=1000, mn_withholding=60, apply_to_2026=100)),
            ("enter a dollar amount", dict(additions="oops")),
        ]
        for words, kw in cases:
            with self.subTest(words=words, kw=kw), self.assertRaisesRegex(ValueError, words):
                compute_m2(**{**base, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_m2(**base)

    def test_public_function_is_gated(self):
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_m2(federal_taxable_income=1, reviewed=True)


class FiduciaryIlMnPrintAndEntryTests(unittest.TestCase):
    REFS = {
        "IL": ("US-IL", "il-1041.pdf", "IL IL-1041", "IL-1041", 64),
        "MN": ("US-MN", "m2-25.pdf", "MN Form M2", "MN-M2", 42),
    }

    def test_maps_are_pinned_and_reachable_from_entry_screens(self):
        for code, (_folder, _filename, form, key, count) in self.REFS.items():
            with self.subTest(code):
                self.assertIn(form, entry_states.FORMS)
                pins = json.loads((ROOT / "data" / f"{code.lower()}-2025-sources-sha256.json").read_text(encoding="utf-8"))
                sha = {row["sha256"] for row in pins["files"]}
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                self.assertIn(data["sha256"], sha)
                self.assertEqual(len(data["lines"]), count)
                self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count)

    def test_printed_values_land_in_the_pdf_text(self):
        results = {
            "IL": compute_il1041(federal_taxable_income=50000, federal_agi=200000, entity_type="trust",
                                 federal_exemption=100, il_tax_deducted=200, exempt_interest=300,
                                 us_treasury_interest=400, il_withholding=3000, reviewed=True),
            "MN": compute_m2(federal_taxable_income=60000, entity_type="trust", additions=1000, subtractions=500,
                             other_state_credit=100, research_credit_nonrefundable=50,
                             other_nonrefundable_credits=25, carryover_credits=25, mn_withholding=500,
                             estimated_payments=3000, penalty=10, interest=5, additional_est_charge=20,
                             reviewed=True),
        }
        expected = {"IL": ("50600", "49200", "2435", "3173", "173"), "MN": ("60500", "3769", "3569", "104")}
        for code, (folder, filename, form, _key, _count) in self.REFS.items():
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
                self.assertEqual(len(PdfReader(io.BytesIO(pdf)).pages), 3)

    def test_entry_screens_compute(self):
        with ON:
            il = entry_states.compute("IL IL-1041", {"federal_taxable_income": "50000", "federal_agi": "200000",
                                                     "reviewed": "1"})
            self.assertEqual((il["33"], il["42"], il["61"]), (49000, 2426, 3161))
            mn = entry_states.compute("MN Form M2", {"federal_taxable_income": "50000", "reviewed": "1"})
            self.assertEqual((mn["9"], mn["10"], mn["39"]), (50000, 3055, 3055))

    def test_refuse_when_switched_off(self):
        for form, values in (("IL IL-1041", {"federal_taxable_income": "1", "federal_agi": "1"}),
                             ("MN Form M2", {"federal_taxable_income": "1"})):
            with self.subTest(form), OFF, self.assertRaisesRegex(ValueError, "not active"):
                entry_states.compute(form, values)


if __name__ == "__main__":
    unittest.main()
