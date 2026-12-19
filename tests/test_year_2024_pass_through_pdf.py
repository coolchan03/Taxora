"""Tax year 2024 Form 1120-S / Form 1065 official PDF maps and print sets.

The 2024 maps were built by scripts/build_2024_business_maps.py from the pinned
2024 IRS PDFs in references/federal/irs/2024 and every mapped key label was
rendered in its box and inspected.  The 2024 calculation return builders
(form1120s_return.build / form1065_return.build with tax_year=2024) are outside
this module; a verified result dictionary is passed as ``result=`` to exercise
the 2024 PDF fill, exactly as the builders' public keyword allows.
"""
import copy
import hashlib
import io
import json
import re
import sys
import unittest
from pathlib import Path

from pypdf import PdfReader

from taxora.field_map_generated import mapped_lines, pdf_sha256
from taxora.form1065_pdf import (build_1065_pdf, default_template_dir as template_1065,
                                 form_values_2024 as form_values_1065_2024)
from taxora.form1120s_pdf import (build_1120s_pdf, default_template_dir as template_1120s,
                                  required_from_inputs as required_1120s)
from taxora.print_set import PrintSetError
from tests.test_form1065_return import k1_parts, return_input

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "data" / "pdf_field_maps"
REFS = ROOT / "references" / "federal" / "irs" / "2024"
KEY_RE = re.compile(
    r"^p\d+:(\d{1,2}[a-z]{0,2}(?:_[a-z]+)?|[A-N][0-9]?|r\d{1,2}(?:\.[a-f])?|name|ein|ssn|final|"
    r"amended|box|cb\d{1,3}|L\d{1,2}[a-e]?|m[12]_\d{1,2}|M1\.\d[a-z]?|M2\.[a-d]\.\d|an2_\d{1,2}|"
    r"w\d{1,4})(\.[A-Za-z0-9_]+){0,2}$")


def pages_text(pdf):
    return [re.sub(r"\s+", " ", page.extract_text() or "") for page in PdfReader(io.BytesIO(pdf)).pages]


class Map2024Tests(unittest.TestCase):
    def test_every_2024_business_map_is_consistent(self):
        for form in ("1120s", "1120ssk", "1065", "1065sk1"):
            data = json.loads((MAPS / f"{form}-2024.json").read_text())
            self.assertEqual(data["form"], form)
            self.assertEqual(data["year"], 2024)
            self.assertRegex(data["sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(data["review"]["status"], "visually_checked")
            inventory = {i["field"] for i in data["inventory"]}
            fields = list(data["mapped"].values())
            self.assertTrue(set(fields) <= inventory, form)
            self.assertEqual(len(fields), len(set(fields)), form)
            for key in data["mapped"]:
                self.assertRegex(key, KEY_RE)
            ref = REFS / f"f{form}--2024.pdf"
            if ref.is_file():
                self.assertEqual(hashlib.sha256(ref.read_bytes()).hexdigest(), data["sha256"])

    def test_verified_2024_keys_point_to_printed_boxes(self):
        m1120s = json.loads((MAPS / "1120s-2024.json").read_text())["mapped"]
        self.assertEqual(m1120s["p1:22"], "topmostSubform[0].Page1[0].f1_36[0]")
        self.assertIn(".Table_Assets[0].Line1[0].", m1120s["p4:L1.a"])
        self.assertIn(".Table_Liabilities[0].Line27[0].", m1120s["p4:L27.d"])
        self.assertTrue(m1120s["p5:M1.8"].endswith("SchM-1_Right[0].f5_18[0]"))
        self.assertTrue(m1120s["p5:M2.d.8"].endswith("Table_SchM-2[0].Line8[0].f5_50[0]"))
        mssk = json.loads((MAPS / "1120ssk-2024.json").read_text())["mapped"]
        self.assertEqual(len(mssk), 114)
        self.assertIn("p1:13.1.amount", mssk)
        m1065 = json.loads((MAPS / "1065-2024.json").read_text())["mapped"]
        self.assertEqual(m1065["p1:A"], "topmostSubform[0].Page1[0].LinesABC[0].f1_7[0]")
        self.assertEqual(m1065["p5:16"], "topmostSubform[0].Page5[0].c5_2[0]")
        self.assertIn(".Table_Line2[0].BodyRowA[0].f6_2[0]", m1065["p6:an2_1"])
        self.assertIn(".SchM-1_Left[0].f6_126[0]", m1065["p6:m1_1"])
        msk1 = json.loads((MAPS / "1065sk1-2024.json").read_text())["mapped"]
        self.assertEqual(len(msk1), 111)
        self.assertIn("p1:14.1.amount", msk1)

    def test_2024_pdf_sha_pins_are_registered(self):
        self.assertEqual(pdf_sha256("1120s", 2024), json.loads((MAPS / "1120s-2024.json").read_text())["sha256"])
        self.assertEqual(pdf_sha256("1065", 2024), json.loads((MAPS / "1065-2024.json").read_text())["sha256"])
        self.assertIn("p4:L1.a", mapped_lines("1120s", 2024))


def _ats5_without_1125_sources():
    from tests.test_form1120s_return import ats5
    from taxora.form1120s_return import build
    q = ats5()
    result = build(q)
    q2 = copy.deepcopy(q)
    q2.pop("sources", None)
    q2["page1"]["cost_of_goods_sold"] = "669365"
    q2["page1"]["compensation_officers"] = "34973"
    result2 = copy.deepcopy(result)
    result2["sources"] = {}
    return q2, result2


T1120S = template_1120s(year=2024)
T1065 = template_1065(year=2024)


@unittest.skipUnless(T1120S and T1065, "needs pinned 2024 business PDF templates")
class Build2024Tests(unittest.TestCase):
    def test_1120s_2024_set_fills_page1_k_l_m1_m2_and_k1s(self):
        q, result = _ats5_without_1125_sources()
        _, pdf, manifest = build_1120s_pdf(
            q, T1120S, tax_year=2024, result=result,
            attachments={"4797": {(1, "17"): "5179.00"}})
        forms = [entry["form"] for entry in manifest["forms"]]
        self.assertEqual(forms, ["1120s", "4797", "1120ssk", "1120ssk"])
        self.assertEqual(manifest["year"], 2024)
        self.assertEqual(manifest["forms"][0]["template_sha256"], pdf_sha256("1120s", 2024))
        self.assertTrue(all(e["template_sha256"] == pdf_sha256("1120ssk", 2024)
                            for e in manifest["forms"] if e["form"] == "1120ssk"))
        self.assertEqual(manifest["required_forms"], ["4797"])
        pages = pages_text(pdf)
        self.assertGreater(len(pages), 5)
        self.assertIn("1124560", pages[0].replace(",", "").replace(" ", ""))
        k1_pages = [pages[e["first_page"] - 1] for e in manifest["forms"] if e["form"] == "1120ssk"]
        self.assertTrue(any("000-00-0001" in page for page in k1_pages))
        self.assertTrue(any("Mak A Desision" in page for page in k1_pages))
        self.assertTrue(any("43960.00" in page for page in k1_pages))

    def test_1120s_2024_refuses_nonzero_k14_and_1125_attachments(self):
        q, result = _ats5_without_1125_sources()
        bad = copy.deepcopy(result)
        bad["schedule_k"]["14"] = "1.00"
        with self.assertRaises(PrintSetError) as caught:
            build_1120s_pdf(q, T1120S, tax_year=2024, result=bad,
                            attachments={"4797": {(1, "17"): "5179.00"}})
        self.assertIn("line '14'", str(caught.exception))
        with self.assertRaises(PrintSetError):
            required_1120s({"page1": {}}, {"sources": {"form_1125a": {"8": "1.00"}}}, tax_year=2024)
        with self.assertRaises(PrintSetError):
            build_1120s_pdf(q, T1120S, tax_year=2023, result=result)

    def test_1065_2024_set_fills_page1_k_l_m1_m2_and_k1s(self):
        q = return_input()
        q["k1_parts"] = k1_parts()
        from taxora.form1065_return import build
        result = build(q)
        _, pdf, manifest = build_1065_pdf(q, T1065, tax_year=2024, result=result)
        self.assertEqual([e["form"] for e in manifest["forms"]], ["1065", "1065sk1", "1065sk1"])
        self.assertEqual(manifest["year"], 2024)
        self.assertEqual(manifest["pages"], 8)
        self.assertEqual(manifest["forms"][0]["template_sha256"], pdf_sha256("1065", 2024))
        self.assertEqual(manifest["forms"][1]["template_sha256"], pdf_sha256("1065sk1", 2024))
        self.assertEqual(manifest["required_forms"], ["1065sk1"])
        self.assertIn("Schedule B", manifest["unprinted_pages"][0])
        pages = pages_text(pdf)
        self.assertIn("DRAFT - NOT FOR FILING - Example Partners LLC", pages[0])
        for value in ("150000.00", "541600", "Sam Preparer"):
            self.assertIn(value, pages[0])
        self.assertIn("80000.00", pages[4])
        for value in ("81000.00", "101000.00", "51000.00"):
            self.assertIn(value, pages[5])
        for page in pages[6:8]:
            self.assertIn("DRAFT", page)
            self.assertIn("40000.00", page)
            self.assertIn("25500.00", page)
        self.assertTrue(any("000-00-0001" in page for page in pages[6:8]))

    def test_1120s_2024_builds_directly_from_2024_return_input(self):
        from tests.test_year_2024_pass_through_return import scorp_input
        q = scorp_input()
        result, pdf, manifest = build_1120s_pdf(q, T1120S, tax_year=2024)
        self.assertEqual([e["form"] for e in manifest["forms"]], ["1120s", "1120ssk", "1120ssk"])
        self.assertEqual(manifest["pages"], 7)
        self.assertEqual(manifest["year"], 2024)
        pages = pages_text(pdf)
        self.assertIn("100000.00", pages[0])
        k1_pages = [pages[e["first_page"] - 1] for e in manifest["forms"] if e["form"] == "1120ssk"]
        self.assertTrue(any("Alice Owner" in page and "000-00-0001" in page for page in k1_pages))
        # A verified 2024 result dictionary may also be passed explicitly.
        _, pdf2, manifest2 = build_1120s_pdf(q, T1120S, tax_year=2024, result=result)
        self.assertEqual(manifest2["pages"], 7)

    def test_1065_2024_builds_directly_from_2024_return_input(self):
        from tests.test_year_2024_pass_through_return import partnership_2024
        q = partnership_2024()
        result, pdf, manifest = build_1065_pdf(q, T1065, tax_year=2024)
        self.assertEqual([e["form"] for e in manifest["forms"]], ["1065", "1065sk1", "1065sk1"])
        self.assertEqual(manifest["pages"], 8)
        self.assertEqual(manifest["year"], 2024)
        self.assertIn("Schedule B", manifest["unprinted_pages"][0])
        pages = pages_text(pdf)
        self.assertIn("150000.00", pages[0])
        self.assertIn("81000.00", pages[5])
        for page in pages[6:8]:
            self.assertIn("DRAFT", page)
            self.assertIn("40500.00", page)
        _, pdf2, manifest2 = build_1065_pdf(q, T1065, tax_year=2024, result=result)
        self.assertEqual(manifest2["pages"], 8)

    def test_1065_2024_refuses_unsupported_attachments_and_checkbox(self):
        q = return_input()
        q["k1_parts"] = k1_parts()
        from taxora.form1065_return import build
        result = build(q)
        values = form_values_1065_2024(result, q)
        self.assertTrue(all(line != "16" for (page, line) in values["1065"]))
        for key in ("schedule_d", "form8825"):
            q_bad = copy.deepcopy(q)
            q_bad[key] = {}
            with self.assertRaises(PrintSetError):
                build_1065_pdf(q_bad, T1065, tax_year=2024, result=result)
        with self.assertRaises(PrintSetError):
            build_1065_pdf(q, T1065, tax_year=2023, result=result)
        with self.assertRaises(PrintSetError):
            build_1065_pdf(q, T1065, tax_year=2024, result=result,
                           attachments={"8825": {(1, "1"): "1.00"}})
        bad = copy.deepcopy(result)
        bad["forms"]["schedule_k"]["checkboxes"]["16b"] = True
        with self.assertRaises(PrintSetError) as caught:
            build_1065_pdf(q, T1065, tax_year=2024, result=bad)
        self.assertIn("16b", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
