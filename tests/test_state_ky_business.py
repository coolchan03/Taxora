"""Kentucky 2025 business returns: Forms 720, PTE, 720U and the PTE worksheets.

Hand-worked examples come from the pinned 2025 forms and instructions (revenue.ky.gov): Form 720 Part I
lines 1-43, Part II LLET lines 1-23, Part III income tax lines 1-21, Schedule L Sections A-E; Form PTE
Parts I-III, Excess Net Passive Income Tax Worksheet and Built-in Gains Tax Worksheet; Form 720U page 1
and Schedule U9 combined totals.
"""
import io
import json
import os
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states, release_scope
from taxora.reference_files import reference_path
from taxora.state_ky_720 import compute_ky_720, compute_ky_schedule_l
from taxora.state_ky_720u import compute_ky_720u
from taxora.state_ky_pte import (compute_ky_pte, compute_ky_pte_built_in_gains_tax,
                                 compute_ky_pte_excess_net_passive_income_tax)

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})
REF = reference_path("state-local", "US-KY", "2025")
NEEDED = ("720-2025.pdf", "PTE-2025.pdf", "720U-2025.pdf")
MAPS = {"KY-720": ("KY Form 720", 82), "KY-PTE": ("KY Form PTE", 58), "KY-720U": ("KY Form 720U", 17)}
D = lambda v: Decimal(v)


def sl_big():
    """Schedule L: A2 10,000,000, A5 6,000,000; B1 12,000,000, B3 7,000,000 -> C 9,500, D 45,000 -> E 9,500."""
    return compute_ky_schedule_l(gross_receipts=10000000, cogs=4000000, total_gross_receipts=12000000, total_cogs=5000000)


def worked_720():
    """Form 720 hand calculation used by several tests.

    Part I: 100,000 + 5,000 (line 3) = 105,000; - 1,000 (line 22) = 104,000; NOLD 4,000 -> 100,000; tax 5% = 5,000.
    Part II: Schedule L 9,500; 9,500 - 500 - 1,000 = 8,000; paid 2,000 + 300 = 2,300 -> 5,700 due.
    Part III: 5,000 + 100 + 200 = 5,300; line 6 = 8,000 - 175 = 7,825; credits 1,000 + 7,825 + 500 > 5,300 -> 0;
    paid 1,000 -> overpayment 1,000; 200 credited to 2026 -> 800 refunded.
    """
    return compute_ky_720(
        federal_taxable_income=100000, additions={"3": 5000}, subtractions={"22": 1000}, nold=4000,
        schedule_l=sl_big(), llet_k1_credit=500, llet_nonrefundable_credits=1000, llet_estimated=2000,
        llet_refundable_credits=300, recapture=100, lifo_installment=200, llet_credit_corp=1000,
        nonrefundable_credits=500, estimated_tax=1000, credit_to_2026=200, reviewed=True)


class Ky720Tests(unittest.TestCase):
    def test_schedule_l_minimum_phase_in_and_flat(self):
        with ON:
            low = compute_ky_schedule_l(gross_receipts=2000000, total_gross_receipts=3000000)
            self.assertEqual((low["sl_a2"], low["sl_c3"], low["sl_d3"], low["sl_e1"]), (2000000, 0, 0, 175))
            mid = compute_ky_schedule_l(gross_receipts=4000000, total_gross_receipts=4000000)
            # C1 = 4,000,000 x 0.00095 - 2,850 x 2,000,000 / 3,000,000 = 3,800 - 1,900 = 1,900
            # D1 = 4,000,000 x 0.0075 - 22,500 x 2,000,000 / 3,000,000 = 30,000 - 15,000 = 15,000
            self.assertEqual((mid["sl_c1"], mid["sl_d1"], mid["sl_e1"]), (1900, 15000, 1900))
            big = sl_big()
            self.assertEqual((big["sl_c2"], big["sl_d2"], big["sl_e1"]), (9500, 45000, 9500))
            # Section B line 3 at $3,000,000 or less uses the $175 minimum even when receipts are large.
            small_profits = compute_ky_schedule_l(gross_receipts=8000000, cogs=5000000,
                                                  total_gross_receipts=8000000, total_cogs=5000000)
            self.assertEqual((small_profits["sl_b3"], small_profits["sl_e1"]), (3000000, 175))
            # Reductions: A1b and A3b subtract from Kentucky gross receipts and cost of goods sold.
            red = compute_ky_schedule_l(gross_receipts=5000000, gross_receipts_reductions=500000, cogs=2000000,
                                        cogs_reductions=100000, total_gross_receipts=5000000, total_cogs=2000000)
            self.assertEqual((red["sl_a2"], red["sl_a4"], red["sl_a5"]), (4500000, 1900000, 2600000))

    def test_720_hand_worked(self):
        with ON:
            r = worked_720()
        expect = {
            "p1_1": 100000, "p1_3": 5000, "p1_21": 105000, "p1_22": 1000, "p1_40": 104000, "p1_41": 104000,
            "p1_42": 4000, "p1_43": 100000, "p2_1": 9500, "p2_6": 8000, "p2_17": 5700, "p2_18": 0,
            "p3_1": 5000, "p3_4": 5300, "p3_6": 7825, "p3_8": 0, "p3_15": 0, "p3_16": 1000, "p3_21": 800,
        }
        self.assertEqual({k: r[k] for k in expect}, {k: D(v) for k, v in expect.items()})
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Kentucky Form 720"))

    def test_apportioned_income_nold_and_credit_allocations(self):
        with ON:
            # Apportioned income 80,000 replaces line 40; NOLD capped at line 41: 80,000 - 80,000 = 0.
            r = compute_ky_720(federal_taxable_income=100000, apportioned_income=80000, nold=80000, reviewed=True)
            self.assertEqual((r["p1_40"], r["p1_41"], r["p1_43"], r["p3_1"]), (100000, 80000, 0, 0))
            # Loss year: line 43 is zero; no tax; the $175 LLET minimum still applies on Part II line 6.
            loss = compute_ky_720(federal_taxable_income=-5000, reviewed=True)
            self.assertEqual((loss["p1_43"], loss["p3_1"], loss["p2_6"]), (0, 0, 175))
            # Part III overpayment 1,000 split: 300 to LLET, 50 interest, 25 penalty, 100 to 2026 -> 525 refunded.
            # Part II line 13 takes the 300 credit to LLET: due 8,000 less 2,000 estimated and 300 credit = 5,700.
            split = compute_ky_720(schedule_l=sl_big(), llet_estimated=8000, estimated_tax=1000,
                                   credit_to_llet=300, credit_to_interest=50, credit_to_penalty=25,
                                   credit_to_2026=100, reviewed=True)
            self.assertEqual((split["p3_16"], split["p3_21"], split["p2_13"], split["p2_17"], split["p2_18"]),
                             (1000, 525, 300, 1200, 0))
            # Part II overpayment split: LLET 9,500 with 9,700 estimated -> 200 overpayment; 150 to income tax, 25 to interest.
            llet = compute_ky_720(schedule_l=sl_big(), llet_estimated=9700, llet_credit_to_income=150,
                                  llet_credit_to_interest=25, reviewed=True)
            # Part III line 12 = 150 is paid in; tax is zero -> Part III overpayment 150 (no further credits).
            self.assertEqual((llet["p2_18"], llet["p2_23"], llet["p2_19"], llet["p3_12"], llet["p3_16"]),
                             (200, 25, 150, 150, 150))

    def test_720_refusals_and_switch_off(self):
        with ON:
            for error, kw in (
                ("reviewed", {"reviewed": False}),
                ("reserved", {"additions": {"17": 100}}),
                ("reserved", {"subtractions": {"24": 100}}),
                ("has no line 99", {"additions": {"99": 100}}),
                ("cannot be negative", {"federal_taxable_income": 1000, "estimated_tax": -1}),
                ("must be zero when line 41 is negative", {"federal_taxable_income": -100, "nold": 10}),
                ("cannot be more than the taxable income", {"federal_taxable_income": 1000, "nold": 1001}),
                ("lines 17-20 credits", {"federal_taxable_income": 100000, "credit_to_llet": 6000}),
                ("lines 19-22 credits", {"schedule_l": sl_big(), "llet_credit_to_income": 50000}),
                ("Section E line 1", {"schedule_l": {"sl_e1": 100}}),
            ):
                with self.subTest(error=error, kw=kw), self.assertRaisesRegex(ValueError, error):
                    compute_ky_720(**{"reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_ky_720(reviewed=True)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_ky_schedule_l()


def worked_pte():
    """Form PTE S corporation: 200,000 + 10,000 (line 2) = 210,000; - 5,000 (line 13) = 205,000.
    Part III: 500 + 300 + 200 = 1,000; estimated 200 -> 800 due. LLET: 175 minimum; estimated 175 -> 0 due."""
    return compute_ky_pte(entity_type="s_corp", federal_ordinary_income=200000, additions={"2": 10000},
                          subtractions={"13": 5000}, excess_net_passive_income_tax=500, built_in_gains_tax=300,
                          lifo_installment=200, income_estimated=200, llet_estimated=175, reviewed=True)


class KyPteTests(unittest.TestCase):
    def test_pte_s_corp_hand_worked(self):
        with ON:
            r = worked_pte()
        expect = {"p1_1": 200000, "p1_2": 10000, "p1_11": 210000, "p1_13": 5000, "p1_20": 5000, "p1_21": 205000,
                  "p2_1": 175, "p2_6": 175, "p2_17": 0, "p3_1": 500, "p3_2": 300, "p3_3": 200, "p3_4": 1000,
                  "p3_5": 200, "p3_11": 800, "p3_12": 0, "p3_17": 0}
        self.assertEqual({k: r[k] for k in expect}, {k: D(v) for k, v in expect.items()})
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Kentucky Form PTE"))

    def test_pte_partnership_audit_tax_and_credit_flow(self):
        with ON:
            # Partnership skips lines 1-3 and enters the KRS 141.211(4) tax on line 4; 1,000 tax less 200 estimated = 800.
            r = compute_ky_pte(entity_type="partnership", federal_ordinary_income=-20000,
                               partnership_audit_tax=1000, income_estimated=200, reviewed=True)
            self.assertEqual((r["p1_21"], r["p3_1"], r["p3_4"], r["p3_11"], r["p3_12"]), (-20000, 0, 1000, 800, 0))
            # S corporation overpayment 1,000: 200 to LLET (Part II line 12), 50 interest, 25 penalty, 100 to 2026 -> 625 refund.
            # LLET 9,500 less 500 K-1 credit and 1,600 estimated and 200 credit to LLET? p2_6 = 9,000; paid 2,100 -> 6,900 due.
            over = compute_ky_pte(entity_type="s_corp", schedule_l=sl_big(), llet_k1_credit=500,
                                  llet_estimated=2000, income_estimated=1000, credit_to_llet=200,
                                  income_credit_to_interest=50, income_credit_to_penalty=25,
                                  income_credit_to_2026=100, reviewed=True)
            self.assertEqual((over["p3_12"], over["p3_16"], over["p3_17"], over["p2_6"], over["p2_12"], over["p2_16"]),
                             (1000, 100, 625, 9000, 200, 6800))
            # LLET overpayment 300: 150 credited to income tax (Part III line 8), 25 to interest -> 125 refunded.
            llet = compute_ky_pte(entity_type="s_corp", schedule_l=sl_big(), llet_estimated=9800,
                                  llet_credit_to_income=150, llet_credit_to_interest=25, reviewed=True)
            self.assertEqual((llet["p2_17"], llet["p2_22"], llet["p2_18"], llet["p3_8"], llet["p3_12"]),
                             (300, 125, 150, 150, 150))

    def test_pte_worksheets(self):
        with ON:
            big = compute_ky_pte_built_in_gains_tax(built_in_gains=100000, built_in_losses=20000,
                                                    taxable_income=60000, deduction_1374b2=5000,
                                                    apportionment_percent=50)
            # 1 = 80,000; 3 = lesser(80,000, 60,000) = 60,000; 5 = 55,000; 7 = 27,500; 8 = 5% = 1,375.
            self.assertEqual([big[f"big_{n}"] for n in range(1, 9)], [80000, 60000, 60000, 5000, 55000, 50, 27500, 1375])
            enpi = compute_ky_pte_excess_net_passive_income_tax(gross_receipts=1000000, passive_investment_income=400000,
                                                                deductions_directly_connected=100000, taxable_income=200000)
            # 3 = 250,000; 4 = 150,000; 6 = 300,000; 7 = 0.375; 8 = 112,500; 10 = 112,500; 12 = 112,500; 13 = 5% = 5,625.
            self.assertEqual([enpi[f"enpi_{n}"] for n in range(1, 14)],
                             [1000000, 400000, 250000, 150000, 100000, 300000, D("0.375"), 112500, 200000, 112500, 100, 112500, 5625])
            self.assertTrue(enpi["liable"])
            # Passive income below 25% of gross receipts: no tax liability.
            safe = compute_ky_pte_excess_net_passive_income_tax(gross_receipts=1000000, passive_investment_income=200000)
            self.assertFalse(safe["liable"])
            self.assertEqual(safe["enpi_13"], 0)
            # Taxable income below excess net passive income limits line 10.
            limited = compute_ky_pte_excess_net_passive_income_tax(gross_receipts=1000000, passive_investment_income=400000,
                                                                   deductions_directly_connected=100000, taxable_income=50000)
            self.assertEqual((limited["enpi_10"], limited["enpi_13"]), (50000, 2500))

    def test_pte_refusals_and_switch_off(self):
        with ON:
            for error, kw in (
                ("reviewed", {"reviewed": False}),
                ("s_corp or partnership", {"entity_type": "llc"}),
                ("reserved", {"subtractions": {"12": 10}}),
                ("has no line 11", {"additions": {"11": 10}}),
                ("cannot be negative", {"federal_ordinary_income": 1, "income_estimated": -1}),
                ("S corporations only", {"entity_type": "partnership", "built_in_gains_tax": 10}),
                ("partnerships only", {"entity_type": "s_corp", "partnership_audit_tax": 10}),
                ("lines 13-16 credits", {"entity_type": "s_corp", "income_estimated": 1000, "credit_to_llet": 1001}),
                ("lines 18-21 credits", {"schedule_l": sl_big(), "llet_estimated": 9200, "llet_credit_to_income": 500}),
                ("percentage cannot be more than 100", {"built_in_gains": 10}),
            ):
                call = compute_ky_pte_built_in_gains_tax if error == "percentage cannot be more than 100" and kw == {"built_in_gains": 10} else None
                with self.subTest(error=error, kw=kw):
                    if call:
                        with self.assertRaisesRegex(ValueError, error):
                            compute_ky_pte_built_in_gains_tax(built_in_gains=10, apportionment_percent=101)
                    else:
                        with self.assertRaisesRegex(ValueError, error):
                            compute_ky_pte(**{"reviewed": True, **kw})
            with self.assertRaisesRegex(ValueError, "line 11 percentage cannot be more than 100"):
                compute_ky_pte_excess_net_passive_income_tax(gross_receipts=1000000, passive_investment_income=400000,
                                                             apportionment_percent=101)
            with self.assertRaisesRegex(ValueError, "net passive income must be positive"):
                compute_ky_pte_excess_net_passive_income_tax(gross_receipts=1000, passive_investment_income=300,
                                                             deductions_directly_connected=300)
        for function in (compute_ky_pte, compute_ky_pte_built_in_gains_tax, compute_ky_pte_excess_net_passive_income_tax):
            with self.subTest(function=function.__name__), OFF, self.assertRaisesRegex(ValueError, "not active"):
                function()


class Ky720uTests(unittest.TestCase):
    def test_720u_hand_worked(self):
        with ON:
            r = compute_ky_720u(section_a={"1": 9500, "4": 500, "5": 1000, "8": 2000},
                                section_b={"1": 5000, "2": 100, "3": 200, "5": 1000, "7": 500, "9": 1000},
                                reviewed=True)
        # Section A: 3 = 9,500; 6 = max(175, 9,500 - 500 - 1,000) = 8,000; paid 2,000 -> due 6,000 (line 22).
        # Section B: 4 = 5,300; 6 = 8,000 - 175 = 7,825; 8 = 0; paid 1,000 -> overpayment 1,000 (line 25).
        expect = {"a3": 9500, "a6": 8000, "a18": 6000, "a22": 6000, "a27": 0,
                  "b4": 5300, "b6": 7825, "b8": 0, "b16": 0, "b17": 1000, "b20": 0, "b25": 1000,
                  "i_1": 8000, "i_4": 6000, "t_1": 0, "t_4": 0, "t_5": 1000}
        self.assertEqual({k: r[k] for k in expect}, {k: D(v) for k, v in expect.items()})
        self.assertTrue(r["verification"].startswith("Official pinned 2025 Kentucky Form 720U"))

    def test_720u_overpayments_and_cross_references(self):
        with ON:
            # Section A overpayment: 500 tax, 1,000 estimated -> 500 overpayment; 150 to income tax (also b12),
            # 50 to interest -> 300 refunded. Section B: b11 150 prior-year credit plus b12 150 = 300 overpayment.
            r = compute_ky_720u(section_a={"1": 500, "8": 1000, "23": 150, "20": 50},
                                section_b={"11": 150}, reviewed=True)
            self.assertEqual((r["a19"], r["a27"], r["a22"], r["b12"], r["i_5"]), (500, 300, 0, 150, 300))
            self.assertEqual((r["b17"], r["b25"], r["t_5"]), (300, 300, 300))
            # Section B due: b8 1,000 with 200 estimated -> b16 800; + 25 interest + 10 penalty = 835 due.
            due = compute_ky_720u(section_b={"1": 1000, "9": 200, "18": 25, "19": 10}, reviewed=True)
            self.assertEqual((due["t_1"], due["t_2"], due["t_3"], due["t_4"], due["t_5"]), (1000, 25, 10, 835, 0))

    def test_720u_refusals_and_switch_off(self):
        with ON:
            for error, kw in (
                ("reviewed", {"reviewed": False}),
                ("computed by this workpaper", {"section_a": {"6": 100}}),
                ("computed by this workpaper", {"section_b": {"8": 100}}),
                ("reserved", {"section_a": {"7": 100}}),
                ("reserved", {"section_a": {"10": 100}}),
                ("must equal Section B line 21", {"section_a": {"13": 100}, "section_b": {"21": 50}}),
                ("must equal Section B line 12", {"section_a": {"23": 100}, "section_b": {"12": 50}}),
                ("lines 23-26 apply only", {"section_a": {"1": 5000, "8": 1000, "23": 100}}),
                ("cannot be more than the overpayment on line 19", {"section_a": {"1": 500, "8": 1000, "23": 600}}),
                ("lines 21-24 apply only", {"section_b": {"1": 5000, "9": 100, "21": 100}}),
                ("cannot be more than the overpayment on line 17", {"section_b": {"1": 500, "9": 1000, "21": 600}}),
            ):
                with self.subTest(error=error, kw=kw), self.assertRaisesRegex(ValueError, error):
                    compute_ky_720u(**{"reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_ky_720u(reviewed=True)


class KyBusinessScreenTests(unittest.TestCase):
    def test_screens_exist_and_compute(self):
        with ON:
            for key in ("KY Form 720", "KY Form PTE", "KY Form 720U"):
                self.assertIn(key, entry_states.FORMS)
                self.assertTrue(entry_states.fields(key))
            r = entry_states.compute("KY Form 720", {"federal_taxable_income": "100000", "additions": "3=5000",
                                                     "reviewed": "1"})
            self.assertEqual((r["p1_21"], r["p3_1"], r["p3_15"]), (105000, 5250, 5250))
            p = entry_states.compute("KY Form PTE", {"entity_type": "s_corp", "federal_ordinary_income": "200000",
                                                     "additions": "2=10000", "reviewed": "1"})
            self.assertEqual((p["p1_21"], p["p2_6"], p["p3_12"]), (210000, 175, 0))
            u = entry_states.compute("KY Form 720U", {"section_a": "1=9500, 4=500, 5=1000, 8=2000",
                                                      "reviewed": "1"})
            self.assertEqual((u["a6"], u["i_4"]), (8000, 6000))

    def test_screen_refusals(self):
        with ON:
            with self.assertRaisesRegex(ValueError, "reviewed"):
                entry_states.compute("KY Form 720", {"federal_taxable_income": "100000"})
            with self.assertRaisesRegex(ValueError, "computed by this workpaper"):
                entry_states.compute("KY Form 720U", {"section_a": "6=100", "reviewed": "1"})
            with self.assertRaisesRegex(ValueError, "entity_type|s_corp or partnership"):
                entry_states.compute("KY Form PTE", {"entity_type": "x", "reviewed": "1"})


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class KyBusinessPrintTests(unittest.TestCase):
    def setUp(self):
        self.files = [REF / name for name in NEEDED]
        if not all(path.exists() for path in self.files):
            self.skipTest("official Kentucky PDFs are not in this checkout (references/ is gitignored)")

    def _fill(self, key, result, files):
        pdf, printed, missing = print_states.fill_set(key, files, result)
        self.assertEqual(missing, [])
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        return text, printed

    def test_maps_are_pinned_and_printable(self):
        pins = json.loads((ROOT / "data" / "ky-2025-sources-sha256.json").read_text(encoding="utf-8"))
        hashes = {row["sha256"] for row in pins["files"]}
        for key, (form, count) in MAPS.items():
            with self.subTest(key=key):
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                self.assertIn(form, entry_states.FORMS)
                self.assertIn(data["sha256"], hashes)
                self.assertEqual(len(data["lines"]), count)
                self.assertTrue(all(line == line.lower() for line in data["lines"]))

    def test_form_720_prints(self):
        with ON:
            r = worked_720()
            text, printed = self._fill("KY Form 720", r, [REF / "720-2025.pdf"])
        self.assertEqual(list(printed), ["720-2025.pdf"])
        for value in ("100000", "104000", "9500", "5700", "5000", "800"):
            self.assertIn(value, text)

    def test_form_pte_prints(self):
        with ON:
            r = worked_pte()
            text, printed = self._fill("KY Form PTE", r, [REF / "PTE-2025.pdf"])
        self.assertEqual(list(printed), ["PTE-2025.pdf"])
        for value in ("200000", "210000", "205000", "175", "1000", "800"):
            self.assertIn(value, text)

    def test_form_720u_prints(self):
        with ON:
            r = compute_ky_720u(section_a={"1": 9500, "4": 500, "5": 1000, "8": 2000},
                                section_b={"1": 5000, "2": 100, "3": 200, "5": 1000, "7": 500, "9": 1000},
                                reviewed=True)
            text, printed = self._fill("KY Form 720U", r, [REF / "720U-2025.pdf"])
        self.assertEqual(list(printed), ["720U-2025.pdf"])
        for value in ("8000", "6000", "1000"):
            self.assertIn(value, text)


if __name__ == "__main__":
    unittest.main()
