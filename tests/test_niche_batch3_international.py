"""Hand-checked synthetic tests for Forms 8840, 8854 (covered test) and 8282."""
import datetime
import json
import unittest
from pathlib import Path

from taxora import form8282, form8840, form8854_covered
from taxora.diagnostics import DiagnosticError

DATA = Path(__file__).resolve().parents[1] / "data"


class PinTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"]
                for i in json.loads((DATA / "irs-niche-2025-pdf-sha256.json").read_text())["files"]}
        for module in (form8282, form8840, form8854_covered):
            for name, digest in module.SOURCES.items():
                self.assertEqual(pins[name], digest, name)


class PresenceTests(unittest.TestCase):
    def run_it(self, a, b, c, **kw):
        args = {"green_card_or_application": False, "foreign_tax_home": True,
                "closer_connection_reviewed": True, "reviewed": True, **kw}
        return form8840.closer_connection(days_2025=a, days_2024=b, days_2023=c, **args)

    def test_thresholds(self):
        self.assertTrue(self.run_it(122, 120, 126)["substantial_presence"])   # 122 + 40 + 21 = 183
        self.assertFalse(self.run_it(121, 120, 126)["substantial_presence"])
        self.assertFalse(self.run_it(30, 366, 365)["substantial_presence"])

    def test_exception(self):
        self.assertTrue(self.run_it(150, 150, 0)["file_form_8840"])
        self.assertTrue(self.run_it(183, 0, 0)["resident_by_presence"])
        self.assertTrue(self.run_it(150, 150, 0, green_card_or_application=True)["resident_by_presence"])
        with self.assertRaises(DiagnosticError):
            self.run_it(400, 0, 0)


class CoveredTests(unittest.TestCase):
    def run_it(self, taxes, worth, certified=True, **kw):
        return form8854_covered.covered_expatriate(expatriation_date="2025-05-01", net_tax_5_years=taxes,
                                                   net_worth=worth, certifies_compliance=certified,
                                                   reviewed=True, **kw)["covered_expatriate"]

    def test_tests(self):
        self.assertFalse(self.run_it(["206000"] * 5, "1999999.99"))
        self.assertTrue(self.run_it(["206000.01"] * 5, "0"))
        self.assertTrue(self.run_it(["0"] * 5, "2000000"))
        self.assertTrue(self.run_it(["0"] * 5, "0", certified=False))
        self.assertFalse(self.run_it(["0"] * 5, "3000000", dual_citizen_or_minor_exception=True))
        self.assertTrue(self.run_it(["0"] * 5, "0", certified=False, dual_citizen_or_minor_exception=True))
        with self.assertRaises(DiagnosticError):
            self.run_it(["0"] * 4, "0")


class DoneeTests(unittest.TestCase):
    def run_it(self, disposed, **kw):
        args = {"charitable_deduction_property": True, "value_stated_500_or_less": False,
                "consumed_for_exempt_purpose": False, "reviewed": True, **kw}
        return form8282.filing_requirement(original_received="2022-03-01", disposed=disposed, **args)

    def test_window_and_due_date(self):
        out = self.run_it("2025-03-01")
        self.assertEqual((out["required"], out["due"]), (True, datetime.date(2025, 7, 4)))
        self.assertFalse(self.run_it("2025-03-02")["required"])
        self.assertFalse(self.run_it("2023-01-01", value_stated_500_or_less=True)["required"])
        with self.assertRaises(DiagnosticError):
            self.run_it("2021-01-01")


if __name__ == "__main__":
    unittest.main()
