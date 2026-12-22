"""Hand-checked synthetic tests for Schedule B (Form 990) and the extension payment forms."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import extension_forms, form990_schedule_b
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


class PinTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"]
                for i in json.loads((DATA / "irs-niche-2025-pdf-sha256.json").read_text())["files"]}
        for module in (extension_forms, form990_schedule_b):
            for name, digest in module.SOURCES.items():
                self.assertEqual(pins[name], digest, name)


def gift(name, value, noncash=False):
    return {"contributor": name, "amount": value, "noncash": noncash}


class ScheduleBTests(unittest.TestCase):
    def test_general_rule_disregards_small_gifts(self):
        rows = [gift("A", "4000"), gift("A", "999"), gift("A", "999"), gift("B", "5000", True)]
        out = form990_schedule_b.contributors_to_list(organization="other", filer="990", contributions=rows,
                                                      reviewed=True)
        self.assertEqual(out["listed"], [{"number": 1, "name": "N/A", "total": D("5000.00"), "part_II": True}])

    def test_instructions_two_percent_example(self):
        out = form990_schedule_b.contributors_to_list(
            organization="501c3", filer="990", meets_third_support_test=True, line_1h="700000",
            contributions=[gift("Eleven", "11000"), gift("Fifteen", "15000"), gift("Edge", "14000")],
            reviewed=True)
        self.assertEqual(out["two_percent"], D("14000.00"))
        self.assertEqual([r["name"] for r in out["listed"]], ["Fifteen"])

    def test_refusals(self):
        for kw in ({"organization": "501c7"}, {"organization": "x"}, {"filer": "1120"},
                   {"meets_third_support_test": True}, {"organization": "other", "meets_third_support_test": True,
                                                        "line_1h": "1"},
                   {"contributions": [gift("", "1")]}):
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                form990_schedule_b.contributors_to_list(**{"organization": "501c3", "filer": "990",
                                                           "contributions": [], "reviewed": True, **kw})


class ExtensionTests(unittest.TestCase):
    def test_8868(self):
        out = extension_forms.form8868(return_type="990-PF", tentative_tax="900", payments="250", reviewed=True)
        self.assertEqual((out["code"], out["3c"]), ("04", D("650.00")))
        self.assertEqual(extension_forms.form8868(return_type="990", reviewed=True)["code"], "01")
        for kw in ({"return_type": "1120"}, {"return_type": "990", "tentative_tax": "1"}):
            with self.assertRaises(DiagnosticError):
                extension_forms.form8868(reviewed=True, **kw)

    def test_8892_and_4768(self):
        out = extension_forms.form8892_payment(gift_tax_709="10", gst_709="5", reviewed=True)
        self.assertEqual(out["total_payment"], D("15.00"))
        out = extension_forms.form4768_payment(form="706", estimated_tax="100", cash_shortage="30", reviewed=True)
        self.assertEqual((out["3"], out["part_III_required"]), (D("70.00"), True))
        with self.assertRaises(DiagnosticError):
            extension_forms.form4768_payment(form="709", estimated_tax="1", reviewed=True)


if __name__ == "__main__":
    unittest.main()
