"""Hand-checked synthetic tests for Form 4720 (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form4720
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


class F4720Tests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"]
                for i in json.loads((DATA / "irs-niche-2025-pdf-sha256.json").read_text())["files"]}
        for name, digest in form4720.SOURCES.items():
            self.assertEqual(pins[name], digest, name)

    def test_organization(self):
        # B: 30% x 10,000; C: 10% x 40,000; E: 20% x 300,000 = 60,000; F: 10% x 1,000; G: 25% x 8,000;
        # M: 2 x 50,000; N: 21% x 100,000; O: 1.4% x 1,000,000. Total 204,100.
        out = form4720.excise_return(filer="organization", reviewed=True, payments="200000", schedules={
            "B": {"1": "4000", "2": "6000"}, "C": [{"3": "50000", "4": "10000"}],
            "E": [{"amount": "300000", "managers": True}], "F": [{"amount": "1000", "managers": False}],
            "G": {"1": "5000", "2": "8000"}, "M": 2, "N": {"c": "100000"}, "O": {"6f": "1000000"}})
        self.assertEqual((out["part_i"]["15"], out["part_iii"]["3"]), (D("204100.00"), D("4100.00")))
        self.assertEqual(out["schedules"]["E"]["manager_tax"], D("10000"))

    def test_person_and_caps(self):
        # Self-dealer 10% x 500,000 = 50,000; manager 5% = 25,000 capped at 20,000.
        work = {"A": [{"amount": "500000", "managers": True}]}
        out = form4720.excise_return(filer="person", reviewed=True, schedules=work, person_shares={"1": "20000"})
        self.assertEqual((out["schedules"]["A"]["tax"], out["schedules"]["A"]["manager_tax"],
                          out["part_iii"]["1"]), (D("50000.00"), D("20000"), D("20000.00")))
        with self.assertRaises(DiagnosticError):
            form4720.excise_return(filer="person", reviewed=True, schedules=work, person_shares={"1": "70001"})

    def test_refusals(self):
        for kw in ({"filer": "x"}, {"filer": "organization", "schedules": {"Z": {}}},
                   {"filer": "organization", "schedules": {"A": [{"amount": "1"}]}},
                   {"filer": "organization", "schedules": {"C": [{"3": "1", "4": "2"}]}},
                   {"filer": "organization", "person_shares": {}}):
            with self.assertRaises(DiagnosticError):
                form4720.excise_return(reviewed=True, **kw)


if __name__ == "__main__":
    unittest.main()
