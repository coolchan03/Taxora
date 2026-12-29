"""Hand-worked checks and official-PDF printing for 2025 Missouri Schedule PTE-BD and St. Louis E-1CR,
New Mexico Form PTE, and the NM CIT-1 and Texas Form 05-169 print maps."""
import io
import json
import os
import re
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states
from taxora import state_mo_e1cr as e1cr
from taxora import state_mo_pte_bd as pte_bd
from taxora import state_nm_cit1 as nm_cit1
from taxora import state_nm_pte as nm_pte
from taxora import state_pa_philadelphia as phila
from taxora.reference_files import reference_path
from taxora.state_tx_report import compute_tx_05_169
from test_state_mo_schedules import keys as run

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})


def pte_example():
    # Section 1: 200,000 + 10,000 + 2,000 = 212,000; less 1,000 + 5,000 + 2,000 + 4,000 = 200,000;
    # x 25% = 50,000 + 2,500 = 52,500. Withholding: 30,000 x 5.9% = 1,770 less 270 = 1,500.
    # Composite: 5,000 x 5.9% = 295. Entity-level: 52,500 - 1,000 - 500 = 51,000 x 5.9% = 3,009.
    return dict(line_1=200000, line_2=10000, line_3=2000, line_5=1000, line_6=5000, line_7=2000, line_8=4000,
                line_10=25, line_12=2500, withholding=True, line_14=30000, line_17=270, composite=True,
                line_19=5000, entity_level=True, line_22=52500, line_25=1000, line_26=500, line_30=100,
                line_31=50, line_32=400, line_33=200, line_35=50, line_41=80, line_42=16)


class MissouriPTEBDTests(unittest.TestCase):
    def test_columns_and_deduction(self):
        # Column C: 60,000 + 5,000 - 4,000 - 1,000 = 60,000; 20% = 12,000.
        r = run(pte_bd.compute_pte_bd, line_1a=100000, line_1b=80000, line_1c=60000, line_2a=20000, line_2b=20000,
                line_2c=5000, line_6a=-10000, line_6b=-8000, line_6c=-4000, line_7a=-3000, line_7b=-2000, line_7c=-1000)
        self.assertEqual((r["8"], r["9"]), (60000, 12000))
        r = run(pte_bd.compute_pte_bd, line_1a=-5000, line_1b=-5000, line_1c=-5000)
        self.assertEqual((r["8"], r["9"]), (0, 0), "a column C loss leaves no Missouri business income deduction")
        r = run(pte_bd.compute_pte_bd, line_1a=7500, line_1c=7500)
        self.assertEqual((r["8"], r["9"]), (7500, 1500))

    def test_refusals_and_switch_off(self):
        for kw, words in ((dict(line_1a=100, line_1b=101), "column B"), (dict(line_1a=-100, line_1b=-101), "column B"),
                          (dict(line_1a=100, line_1b=50, line_1c=51), "column C"),
                          (dict(line_1a=100, line_1b=50, line_1c=-1), "column C")):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, words):
                run(pte_bd.compute_pte_bd, **kw)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            pte_bd.compute_pte_bd(reviewed=True)


class StLouisE1CRTests(unittest.TestCase):
    def test_credit(self):
        # Line 2: 400; line 5: 2,500 - 600 = 1,900; credit is the smaller of 400 and 1,900 = 400.
        r = run(e1cr.compute_st_louis_e1cr, line_1=40000, line_3=2500, line_4=600)
        self.assertEqual([r[k] for k in ("2", "5", "6")], [400, 1900, 400])
        # Line 2: 1,000; line 5: 200; credit is 200.
        r = run(e1cr.compute_st_louis_e1cr, line_1=100000, line_3=300, line_4=100)
        self.assertEqual([r[k] for k in ("2", "5", "6")], [1000, 200, 200])
        r = run(e1cr.compute_st_louis_e1cr, line_1="12345.67", line_3="300.10", line_4="0.10")
        self.assertEqual([r[k] for k in ("2", "5", "6")], [D("123.46"), D("300.00"), D("123.46")])

    def test_refusal_and_switch_off(self):
        with self.assertRaisesRegex(ValueError, "line 4"):
            run(e1cr.compute_st_louis_e1cr, line_1=100, line_3=10, line_4=11)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            e1cr.compute_st_louis_e1cr(reviewed=True)


class NewMexicoPTETests(unittest.TestCase):
    def test_all_sections(self):
        r = run(nm_pte.compute, **pte_example())
        self.assertEqual([r[k] for k in ("4", "9", "11", "13")], [212000, 200000, 50000, 52500])
        self.assertEqual([r[k] for k in ("16", "18", "21", "24", "27", "29")], [1770, 1500, 295, 52500, 51000, 3009])
        self.assertEqual([r[k] for k in ("36", "37", "39", "40", "43", "44", "46")], [800, 4804, 4804, 4004, 4100, 0, 0])

    def test_overpayment_and_no_elections(self):
        # 1,000 x 100% = 1,000; payments 1,500 give 1,500 over; 500 applied to 2026 leaves 1,000 refunded.
        r = run(nm_pte.compute, line_1=1000, line_10=100, line_32=1500, line_45=500)
        self.assertEqual([r[k] for k in ("9", "11", "13", "36", "40", "44", "45", "46")],
                         [1000, 1000, 1000, 1500, 0, 1500, 500, 1000])
        self.assertEqual([r[k] for k in ("16", "18", "21", "29")], [0, 0, 0, 0])

    def test_refusals_and_switch_off(self):
        for kw, words in (
            (dict(line_10=101), "100 percent"),
            (dict(line_1=100, line_10=100, line_14=5), "withholding is elected"),
            (dict(line_1=100, line_10=100, withholding=True, line_14=101), "line 13 net income"),
            (dict(line_1=100, line_10=100, withholding=True, line_14=100, line_17=7), "line 16 withholding tax"),
            (dict(line_19=5), "composite income tax is elected"),
            (dict(line_1=1000, line_10=100, entity_level=True), "line 22 has to equal"),
            (dict(line_1=1000, line_10=100, entity_level=True, line_22=1000, line_25=800, line_26=300), "lines 25 and 26"),
            (dict(line_1=1000, line_10=100, line_45=5), "line 44 overpayment"),
        ):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, words):
                run(nm_pte.compute, **kw)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            nm_pte.compute(reviewed=True)


class PhiladelphiaTests(unittest.TestCase):
    def test_sit(self):
        # 6,000 + 5,000 + 1,000 = 12,000; less 1,200 = 10,800 x 3.74% = 403.92; less 100 credit = 303.92.
        r = run(phila.compute_philadelphia_sit, line_1=6000, line_2=5000, line_3=1000, line_10=1200, line_13=100)
        self.assertEqual([r[k] for k in ("9", "11", "12", "14", "15a")], [12000, 10800, D("403.92"), D("303.92"), 0])
        # 1,000 less 200 = 800 x 3.74% = 29.92; credit 100 gives 70.08 over; 20 applied to 2026 leaves 50.08 refunded.
        r = run(phila.compute_philadelphia_sit, line_2=1000, line_10=200, line_13=100, line_15b=20)
        self.assertEqual([r[k] for k in ("12", "14", "15a", "15b")], [D("29.92"), 0, D("50.08"), 20])
        with self.assertRaisesRegex(ValueError, "line 9"):
            run(phila.compute_philadelphia_sit, line_2=100, line_10=101)
        with self.assertRaisesRegex(ValueError, "line 13 overpayment"):
            run(phila.compute_philadelphia_sit, line_2=1000, line_13=100, line_15b=75)

    def test_earnings_resident(self):
        # 40,000 x 3.75% = 1,500 and 40,000 x 3.74% = 1,496; 2,996 less 1,000 withheld = 1,996; less 500 paid = 1,496.
        r = run(phila.compute_philadelphia_earnings, line_1=80000, line_4=40000, line_7=40000, line_17=1000, line_19=500)
        self.assertEqual([r[k] for k in ("3", "6", "9", "16", "18", "20", "21a")],
                         [80000, D("1500.00"), D("1496.00"), D("2996.00"), D("1996.00"), D("1496.00"), 0])

    def test_earnings_income_based_and_overpayment(self):
        # Income-based rate: enter eligible compensation on lines 5, 8, 11 and 14 only (lines 4, 7, 10, 13 blank).
        # 10,000 x 1.5% = 150; 5,000 x 1.5% = 75; 5,000 x 1.5% = 75; total 300; less 219 = 81.
        r = run(phila.compute_philadelphia_earnings, line_1=110000, line_2=10000, line_5=10000,
                line_8=5000, line_11=5000, line_17=219, income_based_rate_claimed=True)
        self.assertEqual([r[k] for k in ("3", "6", "9", "12", "15", "16", "18", "20")],
                         [100000, D("150.00"), D("75.00"), D("75.00"), 0, D("300.00"), D("81.00"), D("81.00")])
        # Resident pay 10,000 x 3.75% = 375; paid 400 gives 25 over; 10 applied to 2026 leaves 15 refunded.
        r = run(phila.compute_philadelphia_earnings, line_1=10000, line_4=10000, line_19=400, line_21b=10)
        self.assertEqual([r[k] for k in ("16", "18", "20", "21a", "21b")], [D("375.00"), D("375.00"), 0, D("15.00"), 10])

    def test_earnings_refusals_and_switch_off(self):
        for kw, words in (
            (dict(line_1=100, line_2=101), "line 1 gross compensation"),
            (dict(line_1=100, line_4=10, line_5=10, income_based_rate_claimed=True), "must be zero"),
            (dict(line_1=100, line_5=101, income_based_rate_claimed=True), "line 3 gross taxable compensation"),
            (dict(line_1=100, line_4=10, line_5=1), "income_based_rate_claimed"),
            (dict(line_1=100, line_4=10, line_7=10, line_10=81), "line 3 gross taxable compensation"),
            (dict(line_1=100, line_4=100, line_19=10, line_21b=11), "line 19 overpayment"),
            (dict(income_based_rate_claimed="yes"), "true or false"),
        ):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, words):
                run(phila.compute_philadelphia_earnings, **kw)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            phila.compute_philadelphia_sit(reviewed=True)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            phila.compute_philadelphia_earnings(reviewed=True)


class LocalMapTests(unittest.TestCase):
    REFS = {
        "MO Schedule PTE-BD": ("MO-PTEBD", "US-MO", "Schedule-PTE-BD_2025.pdf", 23, 1),
        "MO St. Louis E-1CR": ("MO-STLE1CR", "US-MO", "stl-e1cr-2026.pdf", 6, 1),
        "NM Form PTE": ("NM-PTE", "US-NM", "2025pte.pdf", 43, 3),
        "NM Form CIT-1": ("NM-CIT1", "US-NM", "2025cit-1.pdf", 41, 2),
        "TX Form 05-169": ("TX-05169", "US-TX", "05-169-a.pdf", 17, 1),
        "PA Philadelphia SIT": ("PA-PHLSIT", "US-PA", "2025-phila-sit.pdf", 16, 1),
        "PA Philadelphia Earnings": ("PA-PHLEARN", "US-PA", "2025-phila-earnings.pdf", 22, 1),
    }

    def test_maps_are_pinned_and_reachable_from_entry_screens(self):
        for form, (key, _folder, _filename, count, _pages) in self.REFS.items():
            with self.subTest(form):
                self.assertIn(form, entry_states.FORMS)
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                pins = json.loads((ROOT / "data" / f"{form[:2].lower()}-2025-sources-sha256.json").read_text(encoding="utf-8"))
                self.assertIn(data["sha256"], {row["sha256"] for row in pins["files"]})
                self.assertEqual(len(data["lines"]), count)
                self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count)

    def test_printed_values_land_in_the_pdf_text(self):
        with ON:
            results = {
                "MO Schedule PTE-BD": run(pte_bd.compute_pte_bd, line_1a=100000, line_1b=80000, line_1c=60000,
                                           line_2a=20000, line_2b=20000, line_2c=5000, line_6a=-10000, line_6b=-8000,
                                           line_6c=-4000, line_7a=-3000, line_7b=-2000, line_7c=-1000),
                "MO St. Louis E-1CR": run(e1cr.compute_st_louis_e1cr, line_1=40000, line_3=2500, line_4=600),
                "NM Form PTE": run(nm_pte.compute, **pte_example()),
                "NM Form CIT-1": run(nm_cit1.compute, apportionment="none", line_1=100000, line_21=500, line_27=2000,
                                      line_32=150, line_33=25),
                "TX Form 05-169": compute_tx_05_169(revenue={"1": "10000000"}, receipts={"24": "1", "25": "2"}, reviewed=True),
                "PA Philadelphia SIT": run(phila.compute_philadelphia_sit, line_1=6000, line_2=5000, line_3=1000,
                                             line_10=1200, line_13=100),
                "PA Philadelphia Earnings": run(phila.compute_philadelphia_earnings, line_1=80000, line_4=40000,
                                                line_7=40000, line_17=1000, line_19=500),
            }
        expected = {
            "MO Schedule PTE-BD": ("60000", "12000", "80000"),
            "MO St. Louis E-1CR": ("40000", "400", "2500", "600", "1900"),
            "NM Form PTE": ("212000", "200000", "50000", "52500", "1770", "1500", "295", "3009", "4804", "4004", "4100"),
            "NM Form CIT-1": ("100000", "5900", "5400", "3450", "3625"),
            "TX Form 05-169": ("10000000", "5000000", "16550"),
            "PA Philadelphia SIT": ("12000", "10800", "403.92", "303.92"),
            "PA Philadelphia Earnings": ("80000", "40000", "1500", "1496", "2996", "1996"),
        }
        for form, (_key, folder, filename, _count, pages) in self.REFS.items():
            with self.subTest(form):
                template = reference_path("state-local", folder, "2025", filename)
                if not template.exists():
                    self.skipTest("official state PDFs are not in this checkout (references/ is gitignored)")
                with ON:
                    out, printed = print_states.fill(form, template, results[form])
                reader = PdfReader(io.BytesIO(out))
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
                self.assertIn("TAXORA REVIEW COPY", text)
                self.assertEqual(len(reader.pages), pages)
                flat = re.sub(r"\s+", "", text)
                for value in expected[form]:
                    self.assertTrue(value in text or value in flat, f"{form}: {value} not in the printed PDF text")
                self.assertTrue(printed)


if __name__ == "__main__":
    unittest.main()
