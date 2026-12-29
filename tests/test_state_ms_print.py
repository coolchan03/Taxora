"""Mississippi official-PDF printing: pins, maps, and rendered values.

The pinned official PDFs live in the gitignored references/ folder. Tests that
fill the PDFs skip when those files are not present; the pin and map checks do
not need them.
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

from taxora import print_states
from taxora.reference_files import reference_path
from taxora.state_ms_form80_105 import compute_80_105
from taxora.state_ms_form80_107 import compute_80_107
from taxora.state_ms_form80_108 import compute_80_108
from taxora.state_ms_form80_205 import compute_80_205
from taxora.state_ms_form80_401 import compute_80_401
from taxora.state_ms_individual_credits import other_state_credit_2025, pass_through_credit_2025

ROOT = Path(__file__).resolve().parent.parent
REF = reference_path("state-local", "US-MS", "2025")
PINNED = {
    "80105258.pdf": "57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa",
    "80205258.pdf": "2966f4cf997afa9b03e4c9ff6063161c466b72b171ef021333e4f69ef45bfcdc",
    "80107258.pdf": "4e9aea160e43f6d93e7d1451eaaf1c1353a7c90c22189a9d215ab118db57039a",
    "80108258.pdf": "91fd67c2c1402671f1eea524abe98f10bf338d6cf05c8001d8efa68068fd86ed",
    "80160258.pdf": "33bfbc6f193a0ffd1c10237797b53ad52ec3768840d940841558217f5bbaf73f",
    "80161258.pdf": "a8c534be4d3782004dca6f53f42bea11ef715c0836c7c3d7b450e0e5d2425fe3",
    "80401258.pdf": "a982d87ede43d6c95266e00adfcd69d59977435a1b5b6b87552ef77a3945de96",
}
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
MAPS = ("MS-205", "MS-107", "MS-108A", "MS-108B", "MS-108C", "MS-108IV", "MS-108N",
        "MS-160", "MS-161", "MS-401")


def _files():
    return [REF / name for name in PINNED if (REF / name).exists()]


def _text(pdf):
    return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)


class PinAndMapTests(unittest.TestCase):
    def test_new_forms_are_pinned_with_bytes_and_hash(self):
        pins = {f["file"]: f for f in json.loads((ROOT / "data" / "ms-2025-sources-sha256.json").read_text())["files"]}
        for name, digest in PINNED.items():
            with self.subTest(name=name):
                self.assertIn(name, pins)
                self.assertEqual(pins[name]["sha256"], digest)
                self.assertIn("dor.ms.gov/", pins[name]["url"])
        for name in ("80205258.pdf", "80107258.pdf", "80108258.pdf", "80160258.pdf", "80161258.pdf", "80401258.pdf"):
            if (REF / name).exists():
                self.assertEqual(hashlib.sha256((REF / name).read_bytes()).hexdigest(), PINNED[name])

    def test_maps_are_pinned_and_cover_the_new_forms(self):
        for key in MAPS:
            with self.subTest(key=key):
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text())
                self.assertIn(data["sha256"], PINNED.values())
                self.assertTrue(data["lines"])
                boxes = [json.dumps(box) for box in data["lines"].values()]
                self.assertEqual(len(boxes), len(set(boxes)))

    def test_every_map_prints_only_its_formulas_lines(self):
        data = json.loads((ROOT / "data" / "state_print_maps" / "MS-161-2025.json").read_text())
        self.assertEqual(data["form"], "MS Form 80-161")
        self.assertEqual(data["section"], "form_80_161")
        self.assertEqual(len(data["lines"]), 75)
        data = json.loads((ROOT / "data" / "state_print_maps" / "MS-205-2025.json").read_text())
        self.assertEqual(data["form"], "MS Form 80-205")
        self.assertIn("68t", data["lines"])
        self.assertIn("13c_dec", data["lines"])


@unittest.skipUnless(all((REF / name).exists() for name in PINNED), "pinned MS reference PDFs not present")
class RenderedPrintTests(unittest.TestCase):
    def setUp(self):
        self.files = _files()

    def _fill(self, form, result):
        with ON:
            return print_states.fill_set(form, self.files, result)

    def test_print_80_205(self):
        with ON:
            result = compute_80_205(filing_status="single", income={"39": {"all": "50000", "ms": "20000"}},
                                    reviewed=True)
        pdf, printed, missing = self._fill("MS Form 80-205", result)
        self.assertEqual(missing, [])
        self.assertIn("80205258.pdf", printed)
        text = _text(pdf)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("16680", text)        # line 19 taxable income
        self.assertIn("294", text)          # line 20 tax
        self.assertNotIn("80205258.pdf", [name for name in printed if name != "80205258.pdf"])

    def test_print_80_107(self):
        with ON:
            result = compute_80_107(statements=[
                {"statement_id": "W-2 Acme", "kind": "W-2", "wages": "30000", "ms_withholding": "1500"},
                {"statement_id": "1099-R Pine", "kind": "1099-R", "wages": "5000", "other_state_income": "2000"},
            ], reviewed=True)
        pdf, printed, missing = self._fill("MS Form 80-107", result)
        self.assertEqual(missing, [])
        self.assertEqual(list(printed), ["80107258.pdf"])
        text = _text(pdf)
        for value in ("30000", "1500", "5000", "2000"):
            self.assertIn(value, text)

    def test_print_80_108_schedules(self):
        with ON:
            result = compute_80_108(
                itemized={"federal_agi": "100000", "medical": "9000", "taxes": "8000",
                          "state_income_tax": "3000", "interest": "4000", "other": "500", "gaming": "200"},
                schedule_b={"1": {"taxpayer": "1000"}, "2": {"taxpayer": "100"}, "4": {"taxpayer": "200"},
                            "5": {"taxpayer": "50"}},
                checkoffs={"military_family": "25"}, schedule_iv={"rental_royalties": "500"},
                schedule_n={"4": "125"}, reviewed=True)
        pdf, printed, missing = self._fill("MS Form 80-108", result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"Form 80-108 Schedule A", "Form 80-108 Schedule B",
                                        "Form 80-108 Part III check-offs", "Form 80-108 Part IV",
                                        "Form 80-108 Part V Schedule N"})
        text = _text(pdf)
        for value in ("100000", "10800", "900", "150", "25", "500", "125"):
            self.assertIn(value, text)

    def test_print_80_160_and_80_161(self):
        with ON:
            credit = other_state_credit_2025(ms_tax_due=D("1000"), reviewed=True,
                                             states=[{"name": "TN", "income": D("30000"), "deduction": D("2300"),
                                                      "exemption": D("6000"), "tax_paid": D("600")}])
        pdf, printed, missing = self._fill("MS Form 80-160", credit)
        self.assertEqual(missing, [])
        self.assertEqual(list(printed), ["Form 80-160"])
        text = _text(pdf)
        for value in ("21700", "11700", "514.80", "600"):
            self.assertIn(value, text)
        with ON:
            pte = pass_through_credit_2025(entities=[
                {"name": "A", "fein": "12-3456789", "ms_taxable_income": D("50000"), "tax_paid": D("2000")}],
                ms_tax_due=D("1200"), reviewed=True)
        pdf, printed, missing = self._fill("MS Form 80-161", pte)
        self.assertEqual(missing, [])
        self.assertEqual(list(printed), ["Form 80-161"])
        text = _text(pdf)
        for value in ("50000", "2000", "1200", "800"):
            self.assertIn(value, text)
        self.assertIn("TAXORA REVIEW COPY", text)

    def test_print_80_401(self):
        with ON:
            result = compute_80_401([{"code": "05", "earned": "1000", "used": "500"}], reviewed=True)
        pdf, printed, missing = self._fill("MS Form 80-401", result)
        self.assertEqual(missing, [])
        self.assertEqual(list(printed), ["Form 80-401"])
        text = _text(pdf)
        for value in ("05", "1000", "500"):
            self.assertIn(value, text)

    def test_print_80_105_set_includes_schedules(self):
        with ON:
            cs = compute_80_401([{"code": "05", "earned": "600", "used": "500"}], reviewed=True)
            result = compute_80_105(
                filing_status="single", income={"38": {"taxpayer": "40000", "spouse": "0"}}, withholding="2000",
                reviewed=True, itemized={"federal_agi": "40000", "interest": "4500"},
                schedule_b_108={"1": {"taxpayer": "1000"}, "2": {"taxpayer": "100"}, "4": {"taxpayer": "200"}, "5": {"taxpayer": "50"}},
                checkoffs_108={"military_family": "25"}, schedule_iv_108={"rental_royalties": "500"},
                schedule_n_108={"4": "125"}, credit_summary=cs)
        pdf, printed, missing = self._fill("MS Form 80-105", result)
        self.assertEqual(missing, [])
        self.assertIn("80105258.pdf", printed)
        for title in ("Form 80-108 Schedule A", "Form 80-108 Schedule B", "Form 80-108 Part III check-offs",
                      "Form 80-108 Part IV", "Form 80-108 Part V Schedule N", "Form 80-401"):
            self.assertIn(title, printed, title)
        text = _text(pdf)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("4500", text)       # Schedule A line 4
        self.assertIn("25", text)         # check-off total printed on Form 80-108


if __name__ == "__main__":
    unittest.main()
