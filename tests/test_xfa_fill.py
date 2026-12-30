"""Official XFA data-fill tests for Forms 8985 and 8986 (pinned December 2024 PDFs).

The official PDFs are dynamic XFA forms: these tests verify the injected datasets
XML and that the rest of the XFA package is preserved.  They do not claim a
rendered or flattened official form; non-Adobe viewers still show the placeholder.
"""
import io
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from pypdf import PdfReader

from taxora.form8986 import form8985, statements
from taxora.individual_payroll import WorkpaperError, digest
from taxora.xfa_fill import (
    OFFICIAL,
    _build_skeleton,
    _source_bytes,
    _template_root,
    fill_form8985,
    fill_form8986,
    fill_form8986_all,
    form8985_datasets,
    form8986_datasets,
)

ROOT = Path(__file__).resolve().parents[1]
PDF85 = ROOT / OFFICIAL["f8985"]["path"]
PDF86 = ROOT / OFFICIAL["f8986"]["path"]
HAVE_PDFS = PDF85.is_file() and PDF86.is_file()


def line(line, code, d, f, g):
    return {"line": line, "code": code, "as_reported": d, "approved_modification": f,
            "share_of_adjustment": g}


def request(**kw):
    q = {"push_out": "section_6226_election", "reviewed_year_end": "2022-12-31",
         "adjustment_year_begins": "2025-01-01", "adjustment_year_end": "2025-12-31",
         "final_determination_date": "2025-10-01", "furnished_date": "2025-11-20",
         "adjustments": [{"line": "1", "title": "Ordinary business income (loss)", "code": None,
                          "total_adjustment": "1000.00"},
                         {"line": "13", "title": "Other deductions", "code": "W",
                          "total_adjustment": "-200.00"}],
         "partners": [
             {"partner_id": "A", "lines": [line("1", None, "5000.00", "100.00", "500.00"),
                                           line("13", "W", "-300.00", "0.00", "-100.00")]},
             {"partner_id": "B", "lines": [line("1", None, "5000.00", "0.00", "400.00"),
                                           line("13", "W", "-300.00", "0.00", "-100.00")]},
         ],
         "source_id": "ws-8986", "reviewed": True}
    q.update(kw)
    return q


def run(q):
    return statements(q, digest(q))


def xfa_streams(pdf_bytes):
    reader = PdfReader(io.BytesIO(pdf_bytes))
    xfa = reader.trailer["/Root"]["/AcroForm"]["/XFA"]
    return {str(xfa[i]): xfa[i + 1].get_object().get_data() for i in range(0, len(xfa), 2)}


def dataset_root(pdf_bytes):
    return ET.fromstring(xfa_streams(pdf_bytes)["datasets"])


def node(root, path):
    if root.tag.split("}")[-1] == "topmostSubform":
        current = root
    else:
        current = next(c for c in root.iter() if c.tag.split("}")[-1] == "data")
    if not path:
        return current
    for part in path.split("/"):
        current = next((c for c in current if c.tag.split("}")[-1] == part), None)
        if current is None:
            return None
    return current


def value(root, path):
    found = node(root, path)
    return None if found is None else (found.text or "").strip()


def leaf_paths(element, prefix=""):
    out = {}
    for child in element:
        path = prefix + "/" + child.tag.split("}")[-1]
        if len(child) == 0:
            out[path] = (child.text or "").strip()
        else:
            out.update(leaf_paths(child, path))
    return out


class SourceAndTemplateTests(unittest.TestCase):
    @unittest.skipUnless(HAVE_PDFS, "pinned official XFA reference PDFs are not present")
    def test_pinned_sources_are_verified(self):
        for form in ("Form 8985", "Form 8986"):
            data = _source_bytes(form, None)
            self.assertGreater(len(data), 80000)
        with self.assertRaisesRegex(WorkpaperError, "not the pinned official XFA revision"):
            _source_bytes("Form 8986", b"not the official PDF")

    @unittest.skipUnless(HAVE_PDFS, "pinned official XFA reference PDFs are not present")
    def test_8985_skeleton_matches_official_data_stream(self):
        pdf = PDF85.read_bytes()
        skeleton = _build_skeleton(_template_root(pdf, "Form 8985"))
        original = ET.fromstring(xfa_streams(pdf)["datasets"])
        original_data = node(original, "")
        original_top = next(c for c in original_data if c.tag.split("}")[-1] == "topmostSubform")
        self.assertEqual(leaf_paths(skeleton), leaf_paths(original_top))

    @unittest.skipUnless(HAVE_PDFS, "pinned official XFA reference PDFs are not present")
    def test_8986_template_has_mapped_fields_and_14_rows(self):
        top = _build_skeleton(_template_root(PDF86.read_bytes(), "Form 8986"))
        for path in ("Part2_LinesC-G/PrtshpReviewTaxYrEndDt",
                     "Part2_LinesC-G/Form8986StmtFurnishedDt",
                     "LineA/AuditedPBBAInd", "LineA/BBAAARInd",
                     "Row1/IncomeLineNum", "Row14/AsCorrectedAmt"):
            self.assertIsNotNone(node(top, path), path)
        self.assertIsNone(node(top, "Row15/IncomeLineNum"))
        self.assertIsNone(node(top, "Table_Part4_1/Row1/IncomeLineNum"))


@unittest.skipUnless(HAVE_PDFS, "pinned official XFA reference PDFs are not present")
class Form8986XfaTests(unittest.TestCase):
    def test_fill_injects_dates_boxes_and_partner_rows(self):
        result = run(request())
        original = PDF86.read_bytes()
        pdf = fill_form8986(result, 0)
        self.assertNotEqual(pdf, original)
        before, after = xfa_streams(original), xfa_streams(pdf)
        self.assertEqual(list(before), list(after))
        self.assertEqual(before["template"], after["template"])
        self.assertEqual(before["config"], after["config"])
        self.assertNotEqual(before["datasets"], after["datasets"])
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 1)
        self.assertEqual(reader.metadata.title, "Form 8986 (December 2024)")
        # The static placeholder page stays unchanged: dynamic XFA needs Adobe Reader.
        self.assertIn("Adobe Reader", reader.pages[0].extract_text())

        root = dataset_root(pdf)
        self.assertEqual(value(root, "topmostSubform/Part2_LinesC-G/PrtshpReviewTaxYrEndDt"), "2022-12-31")
        self.assertEqual(value(root, "topmostSubform/Part2_LinesC-G/PrtshpAdjustmentTxYrEndDt"), "2025-12-31")
        self.assertEqual(value(root, "topmostSubform/Part2_LinesC-G/PrtshpAdjYrExtendedDueDt"), "2026-09-15")
        self.assertEqual(value(root, "topmostSubform/Part2_LinesC-G/Form8986StmtFurnishedDt"), "2025-11-20")
        self.assertEqual(value(root, "topmostSubform/LineA/AuditedPBBAInd"), "1")
        self.assertEqual(value(root, "topmostSubform/LineA/BBAAARInd"), "0")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeLineNum"), "1")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeLineTitleTxt"), "Ordinary business income (loss)")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeCd"), "")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeAsReportedAmt"), "5000.00")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeApprovedModifAmt"), "100.00")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeReviewedYrAdjAmt"), "500.00")
        self.assertEqual(value(root, "topmostSubform/Row1/AsCorrectedAmt"), "5500.00")
        self.assertEqual(value(root, "topmostSubform/Row2/IncomeCd"), "W")
        self.assertEqual(value(root, "topmostSubform/Row2/AsCorrectedAmt"), "-400.00")
        # Unmapped official boxes stay blank/default; no values are invented.
        self.assertEqual(value(root, "topmostSubform/Part4_LineA/PersonFirstNm"), "")
        self.assertEqual(value(root, "topmostSubform/CheckIfThis/OriginalFilingInd"), "0")
        self.assertEqual(value(root, "topmostSubform/CheckIfThis/CorrectedFilingInd"), "0")

    def test_each_partner_gets_own_official_pdf(self):
        result = run(request())
        pairs = fill_form8986_all(result)
        self.assertEqual([pid for pid, _ in pairs], ["A", "B"])
        a, b = dataset_root(pairs[0][1]), dataset_root(pairs[1][1])
        self.assertEqual(value(a, "topmostSubform/Row1/IncomeApprovedModifAmt"), "100.00")
        self.assertEqual(value(b, "topmostSubform/Row1/IncomeApprovedModifAmt"), "0.00")
        self.assertEqual(value(b, "topmostSubform/Row2/IncomeCd"), "W")

    def test_aar_checks_aar_box(self):
        result = run(request(push_out="aar", final_determination_date=None, furnished_date="2026-03-15"))
        root = dataset_root(fill_form8986(result, 0))
        self.assertEqual(value(root, "topmostSubform/LineA/AuditedPBBAInd"), "0")
        self.assertEqual(value(root, "topmostSubform/LineA/BBAAARInd"), "1")

    def test_refusals(self):
        result = run(request())
        with self.assertRaisesRegex(WorkpaperError, "partner_index"):
            fill_form8986(result, 2)
        too_many = run(request(push_out="aar", final_determination_date=None, furnished_date="2026-03-15"))
        for i in range(15):
            too_many["partners"][0]["part_v"].append(dict(too_many["partners"][0]["part_v"][0]))
        with self.assertRaisesRegex(WorkpaperError, "14 rows"):
            fill_form8986(too_many, 0)
        bad = run(request())
        bad["partners"][0]["part_v"][0].pop("d_as_reported")
        with self.assertRaisesRegex(WorkpaperError, "d_as_reported"):
            fill_form8986(bad, 0)
        bad = run(request())
        bad["part_ii"]["D_reviewed_year_end"] = "12/31/2022"
        with self.assertRaisesRegex(WorkpaperError, "YYYY-MM-DD"):
            fill_form8986(bad, 0)
        bad = run(request())
        bad["push_out"] = "other"
        with self.assertRaisesRegex(WorkpaperError, "push_out"):
            fill_form8986(bad, 0)


@unittest.skipUnless(HAVE_PDFS, "pinned official XFA reference PDFs are not present")
class Form8985XfaTests(unittest.TestCase):
    def test_fill_injects_part_i_ii_iv_and_totals(self):
        result = form8985(run(request()))
        pdf = fill_form8985(result)
        before, after = xfa_streams(PDF85.read_bytes()), xfa_streams(pdf)
        self.assertEqual(list(before), list(after))
        self.assertEqual(before["template"], after["template"])
        self.assertNotEqual(before["datasets"], after["datasets"])
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 1)
        self.assertIn("Please wait", reader.pages[0].extract_text())
        root = dataset_root(pdf)
        self.assertEqual(value(root, "topmostSubform/CheckIfThis/OriginalFilingInd"), "1")
        self.assertEqual(value(root, "topmostSubform/CheckIfThis/CorrectedFilingInd"), "0")
        self.assertEqual(value(root, "topmostSubform/Total8986SubmittedWith8985Cnt"), "2")
        self.assertEqual(value(root, "topmostSubform/LineE/Form8985PageNum"), "1")
        self.assertEqual(value(root, "topmostSubform/LineE/TotalForm8985PageNum"), "1")
        self.assertEqual(value(root, "topmostSubform/Part2_LinesC-G/PrtshpReviewTaxYrEndDt"), "2022-12-31")
        self.assertEqual(value(root, "topmostSubform/Part2_LinesC-G/Form8986StmtFurnishedDt"), "2025-11-20")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeLineNum"), "1")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeCd"), "NA")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeApprovedModifAmt"), "100.00")
        self.assertEqual(value(root, "topmostSubform/Row1/IncomeReviewedYrAdjAmt"), "900.00")
        self.assertEqual(value(root, "topmostSubform/Row1/AsCorrectedAmt"), "10900.00")
        self.assertEqual(value(root, "topmostSubform/Row2/IncomeCd"), "W")
        self.assertEqual(value(root, "topmostSubform/TotPartnerIncomeApprvModifAmt"), "100.00")
        self.assertEqual(value(root, "topmostSubform/TotPartnerIncmReviewedYrAdjAmt"), "700.00")
        self.assertEqual(value(root, "topmostSubform/TotPartnerAsCorrectedAmt"), "10100.00")
        self.assertEqual(value(root, "topmostSubform/LineA/AuditedPBBAInd"), "0")

    def test_corrected_flag_and_batch_pages(self):
        result = form8985(run(request()), corrected=True)
        root = dataset_root(fill_form8985(result))
        self.assertEqual(value(root, "topmostSubform/CheckIfThis/OriginalFilingInd"), "0")
        self.assertEqual(value(root, "topmostSubform/CheckIfThis/CorrectedFilingInd"), "1")

        partners = [{"partner_id": f"P{i:03d}", "lines": [
            line("1", None, "0.00", "0.00", "1.00")]} for i in range(501)]
        q = request(adjustments=[{"line": "1", "title": "Ordinary business income (loss)", "code": None,
                                  "total_adjustment": "501.00"}], partners=partners)
        forms = form8985(run(q))
        self.assertEqual(len(forms), 2)
        root = dataset_root(fill_form8985(forms, batch_index=1))
        self.assertEqual(value(root, "topmostSubform/Total8986SubmittedWith8985Cnt"), "1")
        self.assertEqual(value(root, "topmostSubform/LineE/Form8985PageNum"), "2")
        self.assertEqual(value(root, "topmostSubform/LineE/TotalForm8985PageNum"), "2")
        self.assertEqual(value(root, "topmostSubform/TotPartnerAsCorrectedAmt"), "1.00")

    def test_refusals(self):
        result = form8985(run(request()))
        with self.assertRaisesRegex(WorkpaperError, "batch index"):
            fill_form8985(result, 1)
        with self.assertRaisesRegex(WorkpaperError, "must come from"):
            form8985_datasets({"part_i": {}})
        bad = dict(result)
        bad["part_i"] = {"C_number_of_forms_8986": 2, "E_batch": "page one"}
        with self.assertRaisesRegex(WorkpaperError, "Item E"):
            form8985_datasets(bad)
        bad = dict(result)
        bad["part_iv"] = [dict(result["part_iv"][0]) for _ in range(22)]
        with self.assertRaisesRegex(WorkpaperError, "21 rows"):
            form8985_datasets(bad)
        with self.assertRaisesRegex(WorkpaperError, "not the pinned official XFA revision"):
            fill_form8985(result, source_pdf=b"not official")


if __name__ == "__main__":
    unittest.main()
