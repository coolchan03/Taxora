"""Item 12.4 extension: synthetic return from entered data to a printed PDF set.

Enter a synthetic Form 1120-S return (IRS ATS scenario 5, synthetic test data), figure a
Form 6765 research credit, then fill the pinned official PDFs into one client copy:
1120-S page 1 from the return result and Form 6765 pages 1-2 from the credit result.
Verified against the pinned templates in data/form_library or references/federal/irs/2025.
"""
import json
import unittest
from io import BytesIO
from pathlib import Path

from test_form1120s_return import ats5
from taxora.form1120s_return import build as build_1120s
from taxora.form6765_research_credit import research_credit
from taxora.print_set import order_forms, build_print_set
from taxora.field_map_generated import pdf_sha256

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "data" / "form_library"
REF = ROOT / "references" / "federal" / "irs" / "2025"


def template_dir():
    for folder in (LIB, REF):
        if (folder / "f1120s--2025.pdf").is_file() and (folder / "f6765--2025.pdf").is_file():
            return folder
    return None


TEMPLATES = template_dir()


@unittest.skipUnless(TEMPLATES, "needs the pinned 2025 IRS templates (run scripts/fetch_form_library.py)")
class EnteredDataToPrintedSet(unittest.TestCase):
    def test_1120s_and_6765_print_set(self):
        r = build_1120s(ats5())
        # Page 1 result -> printed line boxes (all lines are mapped and visually checked).
        p1 = r["page1"]
        s_corp = {(1, line): f"{p1[line]:.2f}" for line in
                  ("1c", "3", "6", "21", "22", "23a", "23b", "23c", "24z", "25", "26", "27")}
        credit = research_credit(method="regular", qres="100000", base_period_amount="0",
                                 fixed_base_percentage="0.10", average_gross_receipts="400000",
                                 reviewed=True)
        self.assertEqual(tuple(f"{x:.2f}" for x in (credit["line8"], credit["line11"], credit["line13"])),
                         ("40000.00", "50000.00", "10000.00"))
        form6765 = {
            (1, "5"): f"{credit['line48']:.2f}", (1, "6"): "0.10", (1, "7"): "400000.00",
            (1, "8"): f"{credit['line8']:.2f}", (1, "9"): f"{credit['line9']:.2f}",
            (1, "10"): f"{credit['line10']:.2f}", (1, "11"): f"{credit['line11']:.2f}",
            (1, "12"): f"{credit['line12']:.2f}", (1, "13"): f"{credit['line13']:.2f}",
            (2, "28"): f"{credit['line28']:.2f}", (2, "30"): f"{credit['line30']:.2f}",
            (2, "42"): "100000.00", (2, "48"): f"{credit['line48']:.2f}",
        }
        pdf, manifest = build_print_set("1120s", {"1120s": s_corp, "6765": form6765}, TEMPLATES, copy="client")
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1120s", "6765"])
        self.assertEqual(manifest["forms"][0]["first_page"], 1)
        self.assertEqual(manifest["forms"][-1]["last_page"], manifest["pages"])
        self.assertEqual(manifest["forms"][0]["template_sha256"], pdf_sha256("1120s", 2025))
        self.assertEqual(manifest["forms"][1]["template_sha256"], pdf_sha256("6765", 2025))
        self.assertGreater(manifest["pages"], 4)

    def test_6765_follows_earlier_attachments_in_sequence_order(self):
        self.assertEqual(order_forms("1040", ["6765", "4562"]), ["1040", "4562", "6765"])


if __name__ == "__main__":
    unittest.main()
