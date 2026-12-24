"""Tax year 2024 Form 1120 official-PDF set tests (synthetic data only).

The 2024 Form 1120 PDF (https://www.irs.gov/pub/irs-prior/f1120--2024.pdf,
sha256 abf0266b...) uses different AcroForm field names from the 2025 form.
Page 1 lines 1a-37 and Schedule J (page 3) lines 1a-23 come from the geometry
mapper (scripts/build_field_maps_2024.py); page 6 Schedule L (L<line>.<a-d>),
M-1 (m1_<n>) and M-2 (m2_<n>) reuse the 2025 keys matched to the same unique
f6_<n> widget in the 2024 PDF.  Values were read back and the filled pages 1,
3 and 6 were rendered and inspected (2026-12-19).
"""
import io
import json
import re
import unittest
from hashlib import sha256
from pathlib import Path

from pypdf import PdfReader

from taxora.field_map_generated import mapped_lines, pdf_sha256
from taxora.form1120_pdf import build_1120_pdf, default_template_dir, form_values
from taxora.form1120_return import ReturnError, build
from taxora.form1125a import cost_of_goods_sold
from taxora.form1125a_pdf import form_values as cogs_values
from taxora.form1125e import compute as officers_compute
from taxora.form1125e_pdf import form_values as officers_values
from taxora.pdf_fill import fill_form
from taxora.print_set import PrintSetError
from test_form1120_return import tiny

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "data" / "pdf_field_maps"
REFS = ROOT / "references" / "federal" / "irs" / "2024"
TEMPLATES = default_template_dir(year=2024)
HAVE_TEMPLATES = bool(TEMPLATES) and all(
    (TEMPLATES / f"f{name}--2024.pdf").is_file() for name in ("1120", "1125a", "1125e"))
COGS = dict(line1="10000.00", line2="40000.00", line3="12000.00", line4="2000.00", line5="3000.00", line7="15000.00")
OFFICERS = {"officers": [
    {"name": "Pat Officer", "ssn": "***-**-1234", "percent_time": "100", "percent_common": "50",
     "percent_preferred": "10.5", "compensation": "250000.00"}], "claimed_elsewhere": "0.00"}


class Map2024Tests(unittest.TestCase):
    def test_1120_map_is_consistent_and_pinned(self):
        data = json.loads((MAPS / "1120-2024.json").read_text())
        self.assertEqual((data["form"], data["year"]), ("1120", 2024))
        self.assertEqual(data["sha256"], "abf0266bdbea750c05e53fc9f771f428d32d18e4508d1c0dd4827486aba2d7fc")
        self.assertEqual(data["review"]["status"], "visually_checked")
        self.assertEqual(data["review"]["pages"], [1, 3, 6])
        inventory = {i["field"]: i for i in data["inventory"]}
        mapped = data["mapped"]
        self.assertTrue(set(mapped.values()) <= set(inventory))
        self.assertEqual(len(mapped), len(set(mapped.values())))
        self.assertTrue(all(inventory[f]["type"] == "/Tx" for f in mapped.values()))
        for key in mapped:
            self.assertRegex(key, r"^p(1|3|6):[0-9A-Za-z_]+(\.[a-z0-9]+)*$")
            self.assertEqual(f"p{inventory[mapped[key]]['page']}:", key.split(":")[0] + ":")
        if (REFS / "f1120--2024.pdf").is_file():
            self.assertEqual(sha256((REFS / "f1120--2024.pdf").read_bytes()).hexdigest(), data["sha256"])
        manifest = json.loads((ROOT / "data" / "irs-2024-pdf-sha256.json").read_text())
        pins = {x["file"]: x["sha256"] for x in manifest["files"] if "file" in x}
        self.assertEqual(pins.get("f1120--2024.pdf"), data["sha256"])

    def test_1120_lines_cover_page1_schedule_j_and_page6(self):
        lines = set(mapped_lines("1120", 2024))
        for line in ("1a", "1b", "1c", "2", "5", "11", "27", "28", "29a", "29b", "29c", "30", "31",
                     "32", "33", "34", "35", "36", "37"):
            self.assertIn(f"p1:{line}", lines)
        for line in ("1a", "1z", "2", "4", "5a", "5f", "6", "7", "8", "9z", "10", "11a", "11c", "12",
                     "13", "19", "20a", "21", "22", "23"):
            self.assertIn(f"p3:{line}", lines)
        for key in ("p6:L1.a", "p6:L1.d", "p6:L15.a", "p6:L15.d", "p6:L28.d", "p6:m1_1", "p6:m1_23",
                    "p6:m2_1", "p6:m2_14"):
            self.assertIn(key, lines)
        # 2025-only printed lines do not exist on the 2024 form.
        for key in ("p1:37b", "p3:22a", "p3:22b"):
            self.assertNotIn(key, lines)
        # Pages 2, 4 and 5 (Schedule C and K) are not line-mapped in either year.
        self.assertFalse([k for k in lines if k.startswith(("p2:", "p4:", "p5:"))])

    def test_1125_maps_2024_reuse_the_same_official_pdfs(self):
        for form, digest in (("1125a", "447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2"),
                             ("1125e", "7d3295ba7039b4b0e84786f75f481dd1ca98df10c0695fade6fdaacc6817e729")):
            data = json.loads((MAPS / f"{form}-2024.json").read_text())
            old = json.loads((MAPS / f"{form}-2025.json").read_text())
            self.assertEqual((data["form"], data["year"], data["sha256"]), (form, 2024, digest))
            self.assertEqual(data["mapped"], old["mapped"])
            self.assertEqual(pdf_sha256(form, 2024), pdf_sha256(form, 2025))
            self.assertEqual(data["review"]["status"], "visually_checked")


class Value2024Tests(unittest.TestCase):
    def test_form_values_2024_cover_page1_schedule_j_and_m1_m2(self):
        q = tiny()
        result = build(q, tax_year=2024)
        values = form_values(result, q)["1120"]
        self.assertEqual(values[(1, "1a")], "200000.00")
        self.assertEqual(values[(1, "28")], "20000.00")
        self.assertEqual(values[(1, "31")], "4200.00")
        self.assertEqual(values[(1, "32")], "0.00")
        self.assertEqual(values[(3, "1a")], "4200.00")
        self.assertEqual(values[(3, "12")], "4200.00")
        self.assertEqual(values[(6, "L1.a")], "30000.00")
        self.assertEqual(values[(6, "L1.d")], "38800.00")
        self.assertEqual(values[(6, "L15.d")], "38800.00")
        self.assertEqual(values[(6, "m1_1")], "15800.00")
        self.assertEqual(values[(6, "m1_23")], "20000.00")
        self.assertEqual(values[(6, "m2_1")], "20000.00")
        self.assertEqual(values[(6, "m2_14")], "28800.00")

    def test_unknown_year_and_2025_only_workpaper_are_refused(self):
        with self.assertRaisesRegex(PrintSetError, "2024 and 2025"):
            build_1120_pdf(tiny(), "ignored", tax_year=2023)
        with self.assertRaisesRegex(ReturnError, "not verified for tax year 2024"):
            build_1120_pdf(dict(tiny(), form_8990={}), "ignored", tax_year=2024)

    def test_1125_values_are_produced_for_2024_forms(self):
        cogs = cogs_values(cost_of_goods_sold(**COGS), COGS, header={"name": "X", "ein": "00-0000001"})
        self.assertEqual(cogs[(1, "8")], "52000.00")
        officers = officers_values(officers_compute(OFFICERS))
        self.assertEqual(officers[(1, "4")], "250000.00")


@unittest.skipUnless(HAVE_TEMPLATES, "needs the pinned 2024 Form 1120, 1125-A and 1125-E templates")
class Build2024Tests(unittest.TestCase):
    def test_1120_2024_pdf_set_fills_and_reads_back(self):
        q = tiny()
        result, pdf, manifest = build_1120_pdf(q, TEMPLATES, tax_year=2024)
        self.assertEqual(manifest["year"], 2024)
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1120"])
        self.assertEqual(manifest["pages"], 6)
        self.assertEqual(manifest["forms"][0]["template_sha256"], pdf_sha256("1120", 2024))
        self.assertTrue(pdf.startswith(b"%PDF"))
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 6)
        page1 = reader.pages[0].extract_text()
        self.assertIn("Form 1120", page1)
        self.assertIn("200000.00", page1)
        page3 = reader.pages[2].extract_text()
        self.assertIn("Schedule J", page3)
        self.assertIn("4200.00", page3)
        page6 = reader.pages[5].extract_text()
        self.assertIn("Schedule M-1", page6)
        self.assertIn("28800.00", page6)
        self.assertEqual(result["page1"]["31"], result["schedule_j"]["12"])

    def test_1125_2024_pdfs_fill_through_the_2024_maps(self):
        cogs = cogs_values(cost_of_goods_sold(**COGS), COGS, header={"name": "X", "ein": "00-0000001"})
        filled = fill_form("1125a", 2024, TEMPLATES / "f1125a--2024.pdf", {(1, k): v for (_, k), v in cogs.items()})
        text = PdfReader(io.BytesIO(filled)).pages[0].extract_text()
        self.assertIn("52000.00", text)
        officers = officers_values(officers_compute(OFFICERS))
        filled = fill_form("1125e", 2024, TEMPLATES / "f1125e--2024.pdf", {(1, k): v for (_, k), v in officers.items()})
        self.assertTrue(filled.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
