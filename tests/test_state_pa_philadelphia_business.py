"""Philadelphia 2025 Net Profits Tax (NPT) and BIRT: official-form calculations, print maps and tests.

Numbers are worked by hand from the pinned official 2025 NPT form (2025-phila-npt.pdf, pages 1-4) and
2025 BIRT form (2025-phila-birt.pdf, pages 1-7) and the 2025 BIRT/NPT general instructions.
"""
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
from taxora import state_pa_phila_business as pb
from taxora.reference_files import reference_path

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})


def npt_example():
    # Resident: 100,000 x 3.74% = 3,740; eligible 20,000 x 1.5% = 300 -> line 5 4,040.
    # Non-resident: 50,000 x 3.43% = 1,715; eligible 10,000 x 1.5% = 150 -> line 10 1,865.
    # Line 11 = 5,905. BIRT credit: 60% of BIRT line 1 (10,000) = 6,000, limited to line 11 -> 5,905;
    # line 13 = 0; line 14a 100 + line 14b (200 + 50 + 25) = 375; line 18 = 375; line 19 = 0 (base is 0);
    # line 20 = 375 split: refund blank takes 375 - 100 - 50 = 225; line 21b 100; line 21c 50.
    return dict(resident_income_not_eligible=100000, resident_income_eligible=20000,
                nonresident_income_not_eligible=50000, nonresident_income_eligible=10000,
                birt_income_tax_base=10000, koz_credits=100, estimated_payments=200,
                extension_payments=50, prior_overpayment_applied=25, applied_to_birt=100,
                applied_to_2026_npt=50, pa_schedule_sp_eligible=True, reviewed=True)


def birt_example():
    # Schedule A: 200,000 - 1,000 - 2,000 - 5,000 = 192,000; less non-business 12,000 = 180,000;
    # x 25% = 45,000 + 3,000 allocated = 48,000; less 2,500 and 500 = 45,000; x 5.71% = 2,569.50.
    # Schedule D: 151,500 - 8,100 = 143,400; alternate receipts 3,400 -> 140,000 x 0.1410% = 197.40,
    # plus alternate-method tax 50 -> 247.40.
    # Schedule SC credits add to 2,800.
    return dict(
        schedule_a=pb.compute_birt_schedule_a(net_income=200000, port_related=1000, puc_icc=2000, pl86_272=5000,
                                              nonbusiness_income=12000, apportionment_factor="0.25",
                                              nonbusiness_allocated_phila=3000, loss_carryforward=2500,
                                              acquired_lcf=500, reviewed=True),
        schedule_d=pb.compute_birt_schedule_d(tangible_receipts=100000, services_receipts=50000,
                                              rental_receipts=5000, port_related=1000, puc_icc=2000,
                                              other_adjustments=500, delivered_outside_phila=5000,
                                              services_outside_phila=2500, rentals_outside_phila=500,
                                              other_exclusions=100, alternate_receipts=3400,
                                              alternate_tax=50, reviewed=True),
        schedule_sc=pb.compute_birt_schedule_sc(community_development=100, new_job_creation=200, green_roof=300,
                                                life_partner=400, distressed_business=500, koz=600,
                                                healthy_beverage=700, reviewed=True))


class PhilaNPTTests(unittest.TestCase):
    def test_resident_nonresident_rates_credit_and_overpayment(self):
        with ON:
            r = pb.compute_phila_npt(**npt_example())
        got = [r[k] for k in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13",
                              "14a", "14b", "14c", "15", "16", "17", "18", "19", "20", "21a", "21b", "21c")]
        self.assertEqual(got, [D("100000.00"), D("3740.00"), D("20000.00"), D("300.00"), D("4040.00"),
                               D("50000.00"), D("1715.00"), D("10000.00"), D("150.00"), D("1865.00"),
                               D("5905.00"), D("5905.00"), D("0.00"), D("100.00"), D("275.00"), D("375.00"),
                               D("0.00"), D("0.00"), D("0.00"), D("375.00"), D("0.00"), D("375.00"),
                               D("225.00"), D("100.00"), D("50.00")])
        self.assertEqual(r["worksheet_k"], {"1": D("10000.00"), "2": D("6000.00"), "3": D("5905.00"), "4": D("5905.00")})
        self.assertEqual(r["worksheet_c"], {"1": D("5905.00"), "2": D("5905.00"), "3": D("0.00")})

    def test_corporate_member_worksheet_d_estimate_line_and_refund_split(self):
        with ON:
            r = pb.compute_phila_npt(resident_income_not_eligible=200000, birt_income_tax_base=10000,
                                     corporate_member_income=40000, birt_paid_income=100000,
                                     npt_penalty_interest="55.80", reviewed=True)
        # Line 11 7,480; Worksheet K line 2 6,000; corporate share 40% -> line 5 2,400, line 6 3,600 -> line 12.
        self.assertEqual([r[k] for k in ("2", "11", "12", "13", "15", "16", "17")],
                         [D("7480.00"), D("7480.00"), D("3600.00"), D("3880.00"), D("3880.00"), D("55.80"), D("3935.80")])
        self.assertEqual(r["worksheet_d"]["3"], D("40.0000"))
        self.assertEqual([r["worksheet_d"][k] for k in ("4", "5", "6", "7", "8")],
                         [D("6000.00"), D("2400.00"), D("3600.00"), D("7480.00"), D("3600.00")])
        # Worksheet C line 3 = 3,880 (> $100): line 19 = 50% = 1,940.
        self.assertEqual((r["worksheet_c"]["3"], r["19"], r["20"]), (D("3880.00"), D("1940.00"), D("0.00")))
        # 8,880 paid -> line 18 5,000; line 19 1,940; line 20 3,060; 1,000 to BIRT + 500 to 2026 leaves 1,560 refund.
        over = pb.compute_phila_npt(resident_income_not_eligible=200000, birt_income_tax_base=10000,
                                    corporate_member_income=40000, birt_paid_income=100000,
                                    npt_penalty_interest="0", estimated_payments=8880,
                                    applied_to_birt=1000, applied_to_2026_npt=500, reviewed=True)
        self.assertEqual((over["13"], over["18"], over["19"], over["20"], over["21a"], over["21b"], over["21c"]),
                         (D("3880.00"), D("5000.00"), D("1940.00"), D("3060.00"), D("1560.00"),
                          D("1000.00"), D("500.00")))

    def test_losses_and_income_based_gate(self):
        with ON:
            r = pb.compute_phila_npt(resident_income_not_eligible=-5000, nonresident_income_not_eligible=-100,
                                     reviewed=True)
        self.assertEqual((r["1"], r["2"], r["7"], r["11"], r["15"], r["18"]), (D("-5000.00"), 0, 0, 0, 0, 0))
        with ON:
            with self.assertRaisesRegex(ValueError, "PA Schedule SP"):
                pb.compute_phila_npt(resident_income_eligible=1000, reviewed=True)
            with self.assertRaisesRegex(ValueError, "PA Schedule SP"):
                pb.compute_phila_npt(nonresident_income_eligible=1000, reviewed=True)
            # Eligible loss does not need the rate: line 4 is zero.
            loss = pb.compute_phila_npt(resident_income_eligible=-2000, reviewed=True)
            self.assertEqual(loss["4"], 0)

    def test_refusals_and_switch_off(self):
        base = dict(reviewed=True)
        cases = [
            (dict(reviewed=False), "reviewed"),
            (dict(pa_schedule_sp_eligible="yes"), "true or false"),
            (dict(resident_income_not_eligible="oops"), "dollar amount"),
            (dict(koz_credits=-1), "cannot be negative"),
            (dict(birt_credit=100, birt_income_tax_base=1000), "not both"),
            (dict(resident_income_not_eligible=1000, birt_credit=100), "cannot be more than line 11"),
            (dict(birt_income_tax_base=1000, corporate_member_income=200, birt_paid_income=100), "cannot be more than line 2"),
            (dict(estimated_payments=100, refund_21a=90, applied_to_birt=20), "must equal the overpayment"),
            (dict(applied_to_birt=10), "no overpayment"),
            (dict(estimated_payments=100, applied_to_birt=60, applied_to_2026_npt=50), "cannot be more than the overpayment"),
        ]
        for kw, words in cases:
            with self.subTest(kw=kw), ON, self.assertRaisesRegex(ValueError, words):
                pb.compute_phila_npt(**{**base, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            pb.compute_phila_npt(reviewed=True)


class PhilaBIRTTests(unittest.TestCase):
    def test_schedule_d_receipts_exclusions_and_rate(self):
        with ON:
            r = pb.compute_birt_schedule_d(tangible_receipts=100000, services_receipts=50000, rental_receipts=5000,
                                           port_related=1000, puc_icc=2000, other_adjustments=500,
                                           delivered_outside_phila=5000, services_outside_phila=2500,
                                           rentals_outside_phila=500, other_exclusions=100,
                                           alternate_receipts=3400, alternate_tax=50, reviewed=True)
        self.assertEqual([r[k] for k in ("4", "6", "8", "9", "10", "11", "12", "13")],
                         [D("155000.00"), D("151500.00"), D("143400.00"), D("3400.00"), D("140000.00"),
                          D("197.40"), D("50.00"), D("247.40")])
        for kw, words in ((dict(port_related=200000), "line 6 cannot be negative"),
                          (dict(delivered_outside_phila=200000), "line 8 cannot be negative"),
                          (dict(alternate_receipts=200000), "cannot be more than line 8"),
                          (dict(tangible_receipts=-1), "cannot be negative"),
                          (dict(reviewed=False), "reviewed")):
            with self.subTest(kw=kw), ON, self.assertRaisesRegex(ValueError, words):
                pb.compute_birt_schedule_d(**{"reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            pb.compute_birt_schedule_d(reviewed=True)

    def test_schedule_c1_single_sales_factor(self):
        with ON:
            r = pb.compute_birt_schedule_c1(philadelphia_receipts=120000, gross_receipts_everywhere=480000, reviewed=True)
        self.assertEqual(r, {"1": D("120000.00"), "2": D("480000.00"), "3": D("0.250000")})
        for kw, words in ((dict(gross_receipts_everywhere=0), "greater than zero"),
                          (dict(philadelphia_receipts=500000), "cannot be more than line 2"),
                          (dict(reviewed=False), "reviewed")):
            with self.subTest(kw=kw), ON, self.assertRaisesRegex(ValueError, words):
                pb.compute_birt_schedule_c1(**{"philadelphia_receipts": 100, "gross_receipts_everywhere": 100, "reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            pb.compute_birt_schedule_c1(philadelphia_receipts=1, gross_receipts_everywhere=1, reviewed=True)

    def test_schedule_a_method_i(self):
        with ON:
            r = pb.compute_birt_schedule_a(net_income=200000, port_related=1000, puc_icc=2000, pl86_272=5000,
                                           nonbusiness_income=12000, apportionment_factor="0.25",
                                           nonbusiness_allocated_phila=3000, loss_carryforward=2500,
                                           acquired_lcf=500, reviewed=True)
        self.assertEqual([r[k] for k in ("5", "7", "8", "9", "11", "14", "15")],
                         [D("192000.00"), D("180000.00"), D("0.250000"), D("45000.00"), D("48000.00"),
                          D("45000.00"), D("2569.50")])
        loss = pb.compute_birt_schedule_a(net_income=-10000, reviewed=True)
        self.assertEqual((loss["14"], loss["15"]), (D("-10000.00"), 0))
        for kw, words in ((dict(apportionment_factor="1.5"), "from 0 to 1"),
                          (dict(loss_carryforward=-1), "cannot be negative"),
                          (dict(net_income="x"), "dollar amount")):
            with self.subTest(kw=kw), ON, self.assertRaisesRegex(ValueError, words):
                pb.compute_birt_schedule_a(**{"reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            pb.compute_birt_schedule_a(reviewed=True)

    def test_schedule_b_method_ii(self):
        with ON:
            r = pb.compute_birt_schedule_b(federal_net_income=200000, federal_interest_expense=-5000,
                                           port_related=1000, puc_icc=2000, pl86_272=3000,
                                           affiliated_dividends=4000, other_affiliated_receipts=20000,
                                           gross_receipts_base=400000, nonbusiness_income=10500,
                                           apportionment_factor="0.25", nonbusiness_allocated_phila=3000,
                                           loss_carryforward=1000, acquired_lcf=500, reviewed=True)
        self.assertEqual([r[k] for k in ("2a", "2f", "2i", "2j", "3", "5", "7", "9", "12", "13")],
                         [D("0.00"), D("190000.00"), D("0.050000"), D("9500.00"), D("180500.00"),
                          D("170000.00"), D("42500.00"), D("45500.00"), D("44000.00"), D("2512.40")])
        direct = pb.compute_birt_schedule_b(federal_net_income=100000, intercompany_ratio="0.10", reviewed=True)
        self.assertEqual((direct["2i"], direct["2j"], direct["3"]), (D("0.100000"), D("10000.00"), D("90000.00")))
        for kw, words in ((dict(other_affiliated_receipts=10, gross_receipts_base=5), "from zero to the denominator"),
                          (dict(other_affiliated_receipts=10), "line 2h must be greater than zero"),
                          (dict(intercompany_ratio="0.10", other_affiliated_receipts=10, gross_receipts_base=100), "not both"),
                          (dict(intercompany_ratio="1.5"), "from 0 to 1")):
            with self.subTest(kw=kw), ON, self.assertRaisesRegex(ValueError, words):
                pb.compute_birt_schedule_b(**{"reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            pb.compute_birt_schedule_b(reviewed=True)

    def test_schedule_e_alternate_method(self):
        with ON:
            r = pb.compute_birt_schedule_e(manufacturer_receipts=100000, manufacturer_cogs=40000,
                                           wholesaler_receipts=50000, wholesaler_material=20000,
                                           wholesaler_labor=5000, retailer_receipts=30000,
                                           retailer_material=10000, retailer_labor=4000, reviewed=True)
        self.assertEqual([r[k] for k in ("3", "4", "8", "9", "13", "14", "15")],
                         [D("60000.00"), D("1404.00"), D("25000.00"), D("822.50"), D("16000.00"),
                          D("124.80"), D("2351.30")])
        loss = pb.compute_birt_schedule_e(manufacturer_receipts=1000, manufacturer_cogs=2000, reviewed=True)
        self.assertEqual((loss["3"], loss["4"]), (D("-1000.00"), 0))
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            pb.compute_birt_schedule_e(reviewed=True)

    def test_schedule_sc_total(self):
        with ON:
            r = pb.compute_birt_schedule_sc(community_development=100, new_job_creation=200, green_roof=300,
                                            life_partner=400, distressed_business=500, koz=600,
                                            healthy_beverage=700, reviewed=True)
        self.assertEqual([r[str(i)] for i in range(1, 9)], [D(n) for n in (100, 200, 300, 400, 500, 600, 700, 2800)])
        with ON, self.assertRaisesRegex(ValueError, "cannot be negative"):
            pb.compute_birt_schedule_sc(koz=-1, reviewed=True)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            pb.compute_birt_schedule_sc(reviewed=True)

    def test_main_return_prior_filer_estimate_and_overpayment(self):
        with ON:
            parts = birt_example()
            r = pb.compute_phila_birt(prior_birt_filer=True, estimated_and_other_payments=6000,
                                      applied_to_npt=200, applied_to_2026_birt=100, **parts, reviewed=True)
        # Line 3 = 2,569.50 + 247.40 = 2,816.90; credits 2,800 -> line 5 16.90.
        # Prior filer: line 6 = line 3 (before credits) 2,816.90; line 7 = 2,833.80.
        # Paid 6,000 -> overpayment 3,166.20; 12a = 3,166.20 - 200 - 100 = 2,866.20.
        self.assertEqual([r[k] for k in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12a", "12b", "12c")],
                         [D("2569.50"), D("247.40"), D("2816.90"), D("2800.00"), D("16.90"), D("2816.90"),
                          D("2833.80"), D("6000.00"), D("0.00"), D("0.00"), D("0.00"), D("2866.20"),
                          D("200.00"), D("100.00")])
        # First-time filer: no line 6 estimate; line 7 16.90, paid 1,000 -> overpayment 983.10 (refunded); penalty 50.
        first = pb.compute_phila_birt(prior_birt_filer=False, net_income_tax="2569.50", gross_receipts_tax="247.40",
                                      special_credits=2800, estimated_and_other_payments=1000,
                                      birt_penalty_interest=50, reviewed=True)
        self.assertEqual([first[k] for k in ("3", "4", "5", "6", "7", "9", "11", "12a")],
                         [D("2816.90"), D("2800.00"), D("16.90"), D("0.00"), D("16.90"), D("0.00"),
                          D("50.00"), D("983.10")])
        # 1,000 paid, 16.90 + 0 due -> overpayment 983.10; refund blank takes all.

    def test_refusals_and_switch_off(self):
        a = birt_example()["schedule_a"]
        cases = [
            (dict(reviewed=False), "reviewed"),
            (dict(prior_birt_filer="yes"), "true or false"),
            (dict(schedule_a=a, schedule_b={"13": "1"}), "either Schedule A or Schedule B"),
            (dict(net_income_tax="5", schedule_a=a), "not both"),
            (dict(gross_receipts_tax="5", schedule_d=birt_example()["schedule_d"]), "not both"),
            (dict(special_credits=10, schedule_sc=birt_example()["schedule_sc"]), "not both"),
            (dict(net_income_tax=100, special_credits=101, prior_birt_filer=False), "cannot exceed line 3"),
            (dict(net_income_tax=100, estimated_and_other_payments=200, refund_12a=50), "must equal the overpayment"),
            (dict(net_income_tax=100, refund_12a=5, prior_birt_filer=False), "no overpayment"),
            (dict(net_income_tax=100, estimated_and_other_payments=200, applied_to_npt=150, applied_to_2026_birt=100, prior_birt_filer=False), "cannot be more than the overpayment"),
            (dict(schedule_a={"not": 1}), "result of its schedule"),
        ]
        for kw, words in cases:
            with self.subTest(kw=kw), ON, self.assertRaisesRegex(ValueError, words):
                pb.compute_phila_birt(**{"prior_birt_filer": False, "reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            pb.compute_phila_birt(reviewed=True)


class PhilaBusinessScreenAndMapTests(unittest.TestCase):
    REFS = {
        "PA Philadelphia NPT": ("PA-PHINPT", "2025-phila-npt.pdf", 25, 1),
        "PA Philadelphia BIRT": ("PA-BIRT", "2025-phila-birt.pdf", 14, 1),
    }

    def test_maps_are_pinned_and_reachable_from_entry_screens(self):
        for form, (key, filename, count, _pages) in self.REFS.items():
            with self.subTest(form):
                self.assertIn(form, entry_states.FORMS)
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                self.assertEqual(data["file"], filename)
                pins = json.loads((ROOT / "data" / "pa-2025-sources-sha256.json").read_text(encoding="utf-8"))
                self.assertIn(data["sha256"], {row["sha256"] for row in pins["files"]})
                self.assertEqual(len(data["lines"]), count)
                self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count)
        pins = json.loads((ROOT / "data" / "pa-2025-sources-sha256.json").read_text(encoding="utf-8"))
        names = {row["file"] for row in pins["files"]}
        self.assertIn("2025-phila-birt-npt-general-instructions.pdf", names)

    def test_entry_screens_compute_and_validate(self):
        with ON:
            fields = {f.name for f in entry_states.fields("PA Philadelphia NPT")}
            self.assertTrue({"resident_income_not_eligible", "birt_income_tax_base", "pa_schedule_sp_eligible"} <= fields)
            r = entry_states.compute("PA Philadelphia NPT", {
                "resident_income_not_eligible": "100000", "birt_income_tax_base": "0", "reviewed": "1"})
            self.assertEqual((r["2"], r["11"], r["15"]), (D("3740.00"), D("3740.00"), D("3740.00")))
            fields = {f.name for f in entry_states.fields("PA Philadelphia BIRT")}
            self.assertTrue({"prior_birt_filer", "net_income_tax", "gross_receipts_tax", "special_credits"} <= fields)
            r = entry_states.compute("PA Philadelphia BIRT", {
                "net_income_tax": "1000", "gross_receipts_tax": "200", "prior_birt_filer": "1", "reviewed": "1"})
            self.assertEqual((r["3"], r["6"], r["7"]), (D("1200.00"), D("1200.00"), D("2400.00")))
            with self.assertRaisesRegex(ValueError, "Invalid check"):
                entry_states.compute("PA Philadelphia NPT", {
                    "resident_income_not_eligible": "1000", "pa_schedule_sp_eligible": "yes", "reviewed": "1"})
            with self.assertRaisesRegex(ValueError, "Invalid check"):
                entry_states.compute("PA Philadelphia BIRT", {
                    "net_income_tax": "1000", "prior_birt_filer": "yes", "reviewed": "1"})

    def test_printed_values_land_in_the_pdf_text(self):
        with ON:
            npt = pb.compute_phila_npt(**npt_example())
            birt = pb.compute_phila_birt(prior_birt_filer=True, estimated_and_other_payments=6000,
                                         applied_to_npt=200, applied_to_2026_birt=100, **birt_example(), reviewed=True)
        results = {"PA Philadelphia NPT": npt, "PA Philadelphia BIRT": birt}
        expected = {
            "PA Philadelphia NPT": ("100000", "3740", "4040", "1865", "5905", "375", "225", "100", "50"),
            "PA Philadelphia BIRT": ("2569.50", "247.40", "2816.90", "2800", "16.90", "6000", "2866.20", "200", "100"),
        }
        for form, (key, filename, _count, pages) in self.REFS.items():
            with self.subTest(form):
                template = reference_path("state-local", "US-PA", "2025", filename)
                if not template.exists():
                    self.skipTest("official PA PDFs are not in this checkout (references/ is gitignored)")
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
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            print_states.fill("PA Philadelphia NPT", None, npt)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            entry_states.compute("PA Philadelphia BIRT", {"reviewed": "1"})


if __name__ == "__main__":
    unittest.main()
