"""Hand-worked tests for the 2025 North Carolina partnership (D-403) and fiduciary (D-407) returns.

Numbers come from the pinned 2025 forms and instructions in data/nc-2025-sources-sha256.json:
D-403 Web-Fill 9-25, D-403A (Web 1-26), D-403 NC-NPA (Web 7-25), D-407 Web-Fill 9-25 and D-407A (Web 1-26).
The print maps cover Part 1 of D-403 (pages 2-3 of the PDF) and page 1 of D-407 (page 2 of the PDF).
"""
import hashlib
import io
import json
import os
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states
from taxora.reference_files import reference_path
from taxora.state_nc_fiduciary import compute_d407
from taxora.state_nc_partnership import compute_d403

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})


def partner(**kw):
    base = {"name": "P", "id": "1", "share_percent": "100", "entity": "Individual", "resident": False, "npa": False}
    base.update(kw)
    return base


def worked_d403():
    """Part 6 income 115,000; guaranteed payments 5,000; additions 2,000; deductions 1,000; Part 3 10,000/10,000.

    Partner A (Individual, nonresident, 50), share of line 9 50,000, guaranteed payments 3,000 on line 9 and
    2,000 on line 10, share of line 10 6,000 -> line 17 = 61,000, tax 2,592.50 -> 2,593, credits 50 -> 2,543.
    Partner B (C Corp, nonresident, NC-NPA attached) has no Part C tax.  Payments 600 + penalties 35 -> 1,978 due.
    """
    return compute_d403(
        part_6={"1": "100000", "2": "10000", "4": "5000"}, guaranteed_payments="5000",
        additions="2000", deductions="1000",
        nonapportionable=[{"kind": "rent", "gross": "12000", "expenses": "2000", "nc": "10000"}],
        partners=[
            partner(name="A", id="1", share_percent="60", share_line9="50000", gp_apportionable="3000",
                    share_line10="6000", gp_nonapportionable="2000", credits_passed="100", credits_taken="50"),
            partner(name="B", id="2", share_percent="40", entity="C Corp", share_line9="30000", npa=True),
        ],
        payments={"14a": "100", "14c": "200", "14d": "300", "21a": "25", "21b": "10"}, reviewed=True)


def worked_d407():
    """Federal taxable income 50,000; Schedule A fiduciary additions 2,000 and deductions 1,000;
    Schedule B 1,000; tax 4.25% x 50,000 = 2,125; credits and payments 1,050; penalties and interest 30."""
    return compute_d407(
        federal_taxable_income="50000", schedule_a={"3": "50000", "4": "2000", "5": "1000"},
        beneficiaries=[{"id": "1", "name": "Alice", "income": "30000", "additions": "1000", "deductions": "500"}],
        schedule_b={"1": "500", "2": "300", "4": "200"},
        payments={"9a": "100", "9b": "200", "9c": "300", "9d": "400", "9e": "50", "12a": "20", "12b": "10"},
        reviewed=True)


class PartnershipD403Tests(unittest.TestCase):
    def test_part1_parts2_to6_and_partners(self):
        with ON:
            r = worked_d403()
        self.assertEqual([r[k] for k in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10")],
                         [115000, 5000, 110000, 2000, 112000, 1000, 111000, 10000, 101000, 10000])
        self.assertEqual(r["part_2"], {"9": "code:100.0000"})
        self.assertEqual((r["part_3"]["1"], r["part_3"]["2"]), (10000, 10000))
        self.assertEqual(r["part_3"]["rows"], [{"kind": "rent", "b": D(12000), "c": D(2000), "d": D(10000), "e": D(10000)}])
        self.assertEqual([r[k] for k in ("11", "12", "13")], [2593, 50, 2543])
        self.assertEqual([r[k] for k in ("14e", "16", "18", "19", "20", "21d", "22", "23", "27")],
                         [600, 600, 600, 1943, 0, 35, 1978, 0, 0])
        a, b = r["partners"]
        self.assertEqual([a[k] for k in ("4", "11", "12", "13", "17", "18", "19", "20")],
                         [60, 53000, D("100.0000"), 53000, 61000, 2593, 50, 2543])
        self.assertEqual([b[k] for k in ("4", "11", "13", "17", "18", "19", "20", "25")], [40, 30000, 30000, 30000, 0, 0, 0, 0])

    def test_apportionment_receipts_and_special_percent(self):
        with ON:
            r = compute_d403(income="100000", receipts={"1": {"nc": "30000", "everywhere": "120000"},
                                                        "7": {"nc": "5000", "everywhere": "80000"}},
                             partners=[partner(share_line9="50000")], reviewed=True)
            s = compute_d403(income="100000", special_percent="12.3456",
                             partners=[partner(share_line9="100000")], reviewed=True)
        # 35,000 / 200,000 = 17.5000%; 50,000 x 17.5% = 8,750; 4.25% = 371.875 -> 372.
        self.assertEqual((r["part_2"]["8_nc"], r["part_2"]["8_everywhere"], r["part_2"]["9"]), (35000, 200000, "code:17.5000"))
        self.assertEqual([r["partners"][0][k] for k in ("12", "13", "17", "18")], [D("17.5000"), 8750, 8750, 372])
        # Special factor 12.3456%: 100,000 x 12.3456% = 12,345.6 -> 12,346; 4.25% = 524.705 -> 525.
        self.assertEqual(s["part_2"], {"9": "code:12.3456"})
        self.assertEqual([s["partners"][0][k] for k in ("12", "13", "17", "18")], [D("12.3456"), 12346, 12346, 525])

    def test_taxed_partnership_parts_c_d_e(self):
        with ON:
            r = compute_d403(income="100000", taxed_partnership=True, partners=[
                partner(name="P1", entity="Individual", resident=True, share_line9="50000", entity_credits="100"),
                partner(name="P2", entity="C Corp", share_line9="30000", credits_taken="100"),
                partner(name="P3", entity="Partnership", share_line9="20000", npa=True),
            ], reviewed=True)
        p1, p2, p3 = r["partners"]
        # P1 is resident but not a corporation or partnership: Part E tax 4.25% x 50,000 = 2,125 less 100 credits.
        self.assertEqual([p1[k] for k in ("17", "18", "24", "25", "26", "27")], [50000, 0, 50000, 2125, 100, 2025])
        # P2 is a nonresident C corporation without NC-NPA: Part C tax 1,275 less 100 credits.
        self.assertEqual([p2[k] for k in ("18", "19", "20", "25")], [1275, 100, 1175, 0])
        # P3 is a partnership with NC-NPA attached: no tax on the return.
        self.assertEqual([p3[k] for k in ("18", "20", "25", "27")], [0, 0, 0, 0])
        self.assertEqual([r[k] for k in ("11", "12", "13")], [3400, 200, 3200])

    def test_part_e_partner_loss_produces_no_negative_tax(self):
        # A loss partner's line 17 is negative: line 24 is negative but line 25 (tax due) is clamped to zero,
        # so the Partners' Total does not net losses (documented in compute_d403).
        with ON:
            r = compute_d403(income="100000", taxed_partnership=True, partners=[
                partner(name="L", id="1", share_percent="50", share_line9="-20000"),
                partner(name="G", id="2", share_percent="50", share_line9="40000"),
            ], reviewed=True)
        self.assertEqual([(p["17"], p["24"], p["25"]) for p in r["partners"]],
                         [(-20000, -20000, 0), (40000, 40000, 1700)])

    def test_overpayment_uses_penalties_and_amended_lines(self):
        with ON:
            paid = compute_d403(income="100000", partners=[partner(share_line9="100000")],
                                payments={"14a": "2000", "14b": "500", "14c": "600", "14d": "1900",
                                          "24": "200", "25": "50", "26": "100"}, reviewed=True)
            penalized = compute_d403(income="100000", partners=[partner(share_line9="100000")],
                                     payments={"14a": "4350", "21a": "120", "21b": "5"}, reviewed=True)
            amended = compute_d403(income="100000", payments={"14a": "1000", "15": "500", "17": "200"},
                                   amended=True, reviewed=True)
            loss = compute_d403(income="-5000", partners=[partner(share_line9="-5000")], reviewed=True)
            part6 = compute_d403(part_6={"1": "-12000", "8": "3000"}, partners=[], reviewed=True)
        # Tax 4,250; payments 5,000 -> overpayment 750; 350 applied/contributed -> refund 400.
        self.assertEqual([paid[k] for k in ("14e", "18", "19", "20", "22", "23", "27")], [5000, 5000, 0, 750, 0, 750, 400])
        # Overpayment 100 with penalties and interest 125 -> 25 due on line 22 and no overpayment.
        self.assertEqual([penalized[k] for k in ("20", "21d", "22", "23", "27")], [100, 125, 25, 0, 0])
        # Amended return: 16 = 1,000 + 500; 18 = 1,500 - 200; overpayment 1,300.
        self.assertEqual([amended[k] for k in ("14e", "16", "18", "20", "23", "27")], [1000, 1500, 1300, 1300, 1300, 1300])
        # A loss gives zero tax and no Part C tax.
        self.assertEqual([loss[k] for k in ("7", "9", "11", "13")], [-5000, -5000, 0, 0])
        self.assertEqual([loss["partners"][0][k] for k in ("17", "18", "20")], [-5000, 0, 0])
        self.assertEqual([part6[k] for k in ("1", "7", "9")], [-9000, -9000, -9000])

    def test_refusals(self):
        cases = [
            (dict(reviewed=False), "reviewed"),
            (dict(income="oops"), "finite decimal"),
            (dict(income="5", part_6={"1": "5"}), "not both"),
            (dict(part_6=["x"]), "table of lines 1 to 11"),
            (dict(part_6={"12": "5"}), "no such line: 12"),
            (dict(receipts={"8": {}}), "no such line: 8"),
            (dict(receipts={"1": {"nc": "10", "everywhere": "5"}}), "cannot be more than the everywhere"),
            (dict(receipts={"1": {"nc": "10", "everywhere": "0"}}), "above zero"),
            (dict(special_percent="12.34567"), "special apportionment percent"),
            (dict(special_percent="101"), "special apportionment percent"),
            (dict(special_percent="5", receipts={"1": {"nc": "1", "everywhere": "1"}}), "not together"),
            (dict(nonapportionable="x"), "Part 3 must be a list of rows"),
            (dict(nonapportionable=["x"]), "Part 3 row 1 must be an object"),
            (dict(payments={"99": "1"}), "no such line: 99"),
            (dict(partners="x"), "Part 4 partners must be a list"),
            (dict(partners=["x"]), "partner 1 must be an object"),
            (dict(partners=[partner(bogus="1")]), "no such box: bogus"),
            (dict(partners=[partner(entity="LLC")]), "entity type must be one of"),
            (dict(partners=[partner(share_percent="101")]), "share percent must be from 0 to 100"),
            (dict(partners=[partner(share_percent="oops")]), "share percent must be a number"),
            (dict(partners=[partner(resident="yes")]), "must be true or false"),
            (dict(partners=[partner(resident=True, npa=True)]), "NC-NPA applies only to a nonresident partner"),
            (dict(partners=[partner(npa=True)]), "NC-NPA relief applies only"),
            (dict(partners=[partner(resident=True, credits_taken="10")]), "line 19 credits apply only"),
            (dict(partners=[partner(entity_credits="10")]), "line 26 credits apply only"),
            (dict(income="10000", partners=[partner(share_line9="10000", credits_taken="500")]), "cannot be more than line 18 tax"),
            (dict(income="10000", taxed_partnership=True, partners=[partner(share_line9="10000", entity_credits="500")]),
             "cannot be more than line 25 tax"),
            (dict(taxed_partnership=True, publicly_traded=True, partners=[partner()]), "publicly traded partnership cannot elect"),
            (dict(taxed_partnership=True), "needs at least one partner row"),
            (dict(taxed_partnership=True, partners=[partner(entity="Foreign Gov")]), "Foreign Gov partner cannot"),
            (dict(taxed_partnership=True, partners=[partner(npa=True)]), "applies only to a corporate or partnership partner"),
            (dict(payments={"15": "5"}), "amended returns only"),
            (dict(payments={"17": "5"}), "amended returns only"),
            (dict(payments={"21c": "5"}), "Taxed Partnership only"),
            (dict(payments={"24": "5"}), "cannot be more than the line 23 overpayment"),
        ]
        with ON:
            for kw, words in cases:
                with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                    compute_d403(**{"reviewed": True, **kw})


class FiduciaryD407Tests(unittest.TestCase):
    def test_page1_and_schedules(self):
        with ON:
            r = worked_d407()
        self.assertEqual([r[k] for k in ("1", "2", "3", "4", "5", "6", "7", "8")], [50000, 2000, 52000, 1000, 51000, 1000, 50000, 2125])
        self.assertEqual([r[k] for k in ("9a", "9b", "9c", "9d", "9e", "10", "11", "14")], [100, 200, 300, 400, 50, 1050, 1075, 0])
        self.assertEqual([r[k] for k in ("12a", "12b", "12c", "13", "15", "16", "17")], [20, 10, 30, 1105, 0, 0, 0])
        self.assertEqual(r["schedule_b"], {"1": 500, "2": 300, "3": 0, "4": 200, "5": 1000})
        self.assertEqual(r["schedule_a"]["fiduciary"], {"3": 50000, "4": 2000, "5": 1000})
        self.assertEqual(r["schedule_a"]["beneficiaries"][0],
                         {"id": "1", "name": "Alice", "3": 30000, "4": 1000, "5": 500})

    def test_overpayment_three_columns_negative_schedule_b_and_exact_credits(self):
        with ON:
            over = compute_d407(federal_taxable_income="100000", schedule_a={"4": "0", "5": "0"},
                                beneficiaries=[{"name": "A"}, {"name": "B"}, {"name": "C"}],
                                schedule_b={"2": "-250", "3": "100", "4": "50"},
                                payments={"9b": "4000", "9c": "500", "9d": "200", "9e": "100",
                                          "15": "100", "16": "50"}, reviewed=True)
            exact = compute_d407(federal_taxable_income="100000", payments={"9a": "4250"}, reviewed=True)
            negative = compute_d407(federal_taxable_income="10000", schedule_b={"2": "-500"}, reviewed=True)
        # Schedule B = 100 + 50 - 250 = -100 -> line 7 = 100,100; tax 4.25% = 4,254.25 -> 4,254.
        self.assertEqual([over[k] for k in ("6", "7", "8")], [-100, 100100, 4254])
        self.assertEqual([over[k] for k in ("10", "11", "14", "17")], [4800, 0, 546, 396])
        self.assertEqual(len(over["schedule_a"]["beneficiaries"]), 3)
        # Credits equal to the tax leave zero due and no overpayment.
        self.assertEqual([exact[k] for k in ("8", "10", "11", "14", "13", "17")], [4250, 4250, 0, 0, 0, 0])
        # A negative Schedule B line raises taxable income: 10,000 - (-500) = 10,500; 4.25% = 446.25 -> 446.
        self.assertEqual([negative[k] for k in ("6", "7", "8")], [-500, 10500, 446])

    def test_refusals(self):
        cases = [
            (dict(reviewed=False), "reviewed"),
            (dict(federal_taxable_income="oops"), "finite decimal"),
            (dict(schedule_a=[]), "table of lines 3 to 5"),
            (dict(schedule_a={"6": "1"}), "no such line: 6"),
            (dict(schedule_a={"4": "-5"}), "line 4 cannot be negative"),
            (dict(beneficiaries="x"), "list of beneficiary rows"),
            (dict(beneficiaries=[{}] * 4), "three beneficiary columns"),
            (dict(beneficiaries=["x"]), "beneficiary 1 must be an object"),
            (dict(beneficiaries=[{"bogus": "1"}]), "no such box: bogus"),
            (dict(beneficiaries=[{"income": "oops"}]), "finite decimal"),
            (dict(beneficiaries=[{"additions": "-5"}]), "line 4 cannot be negative"),
            (dict(schedule_b=[]), "table of lines 1 to 4"),
            (dict(schedule_b={"5": "1"}), "no such line: 5"),
            (dict(payments={"13": "5"}), "no such line: 13"),
            (dict(payments={"9b": "-5"}), "line 9b cannot be negative"),
            (dict(federal_taxable_income="1000", payments={"9a": "100"}), "cannot be more than the line 8 income tax"),
            (dict(payments={"9b": "100", "15": "60", "16": "50"}), "cannot be more than the line 14 overpayment"),
        ]
        with ON:
            for kw, words in cases:
                with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                    compute_d407(**{"reviewed": True, **kw})


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_states_are_off(self):
        with OFF:
            for call in (lambda: compute_d403(reviewed=True), lambda: compute_d407(reviewed=True),
                         lambda: entry_states.compute("NC D-403", {"reviewed": "1"}),
                         lambda: entry_states.compute("NC D-407", {"reviewed": "1"})):
                with self.subTest(call=call), self.assertRaisesRegex(ValueError, "not active"):
                    call()


class PrintAndEntryTests(unittest.TestCase):
    REFS = {
        "NC D-403": ("NC-D403", "2025-d-403-web-fill-version.pdf", 34, 2),
        "NC D-407": ("NC-D407", "2025-d-407-web-fill-version.pdf", 23, 1),
    }

    def test_maps_pins_and_entry_screens(self):
        pins = json.loads((ROOT / "data" / "nc-2025-sources-sha256.json").read_text(encoding="utf-8"))
        files = {row["file"]: row for row in pins["files"]}
        self.assertIn("2025-d-403-nc-npa-nonresident-partner-affirmation.pdf", files)
        npa = reference_path("state-local", "US-NC", "2025", "2025-d-403-nc-npa-nonresident-partner-affirmation.pdf")
        if npa.exists():
            self.assertEqual(hashlib.sha256(npa.read_bytes()).hexdigest(), files[npa.name]["sha256"])
        for form, (key, filename, count, pages) in self.REFS.items():
            with self.subTest(form):
                self.assertIn(form, entry_states.FORMS)
                self.assertEqual(entry_states.FORMS[form].function, "compute_d403" if form.endswith("D-403") else "compute_d407")
                self.assertEqual(entry_states.FORMS[form].module, "taxora.state_nc_partnership" if form.endswith("D-403") else "taxora.state_nc_fiduciary")
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                self.assertEqual(data["file"], filename)
                self.assertIn(data["sha256"], {row["sha256"] for row in files.values()})
                self.assertEqual(files[filename]["sha256"], data["sha256"])
                self.assertEqual(len(data["lines"]), count)
                self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count)
                self.assertEqual(len(data["keep"]), pages)

    def test_printed_values_land_in_the_pdf_text(self):
        with ON:
            results = {"NC D-403": worked_d403(), "NC D-407": worked_d407()}
        expected = {
            "NC D-403": (["115000", "1943", "1978", "2593", "2543"], 34),
            "NC D-407": (["50000", "2125", "1075", "1105"], 23),
        }
        for form, (_key, filename, _count, pages) in self.REFS.items():
            with self.subTest(form):
                template = reference_path("state-local", "US-NC", "2025", filename)
                if not template.exists():
                    self.skipTest("official North Carolina PDFs are not in this checkout (references/ is gitignored)")
                with ON:
                    out, printed = print_states.fill(form, template, results[form])
                reader = PdfReader(io.BytesIO(out))
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
                self.assertIn("TAXORA REVIEW COPY", text)
                self.assertEqual(len(reader.pages), pages)
                self.assertEqual(len(printed), expected[form][1])
                for value in expected[form][0]:
                    self.assertIn(value, text)

    def test_entry_screens_compute(self):
        with ON:
            r = entry_states.compute("NC D-403", {
                "part_6.1": "100000", "part_6.4": "5000", "guaranteed_payments": "5000", "additions": "2000",
                "deductions": "1000", "receipts.1.nc": "30000", "receipts.1.everywhere": "120000",
                "partners.1.name": "A", "partners.1.id": "1", "partners.1.share_percent": "100",
                "partners.1.entity": "Individual", "partners.1.resident": "0", "partners.1.npa": "0",
                "partners.1.share_line9": "50000", "reviewed": "1"})
            d = entry_states.compute("NC D-407", {
                "federal_taxable_income": "50000", "schedule_a.4": "2000", "schedule_a.5": "1000",
                "beneficiaries.1.name": "Alice", "beneficiaries.1.income": "30000", "schedule_b.1": "500",
                "payments.9a": "100", "reviewed": "1"})
        self.assertEqual([r[k] for k in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10")],
                         [105000, 5000, 100000, 2000, 102000, 1000, 101000, 0, 101000, 0])
        self.assertEqual((r["part_2"]["9"], r["partners"][0]["12"], r["partners"][0]["18"], r["11"], r["13"]),
                         ("code:25.0000", D("25.0000"), 531, 531, 531))
        self.assertEqual([d[k] for k in ("1", "2", "3", "4", "5", "6", "7", "8", "10", "11")],
                         [50000, 2000, 52000, 1000, 51000, 500, 50500, 2146, 100, 2046])


if __name__ == "__main__":
    unittest.main()
