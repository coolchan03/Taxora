"""Hand-checked synthetic tests for Forms 706-A, 706-QDT and 706-NA."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form706_qdt, form706a, form706na
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


class PinTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"] for i in json.loads((DATA / "irs-2025-pdf-sha256.json").read_text())["files"]}
        for module in (form706a, form706_qdt, form706na):
            for name, digest in module.SOURCES.items():
                self.assertEqual(pins[name], digest, name)


HEIR = {"1a": "400000", "1b": "200000", "2a": "1000000", "2b": "600000", "3a": "300000", "3b": "200000",
        "6": "100000", "12": "90000", "13": "40000"}


class F706ATests(unittest.TestCase):
    def test_recapture(self):
        # 5 = 100,000 x 200,000/400,000 = 50,000; 8 = 50,000 x 100,000/400,000 = 12,500; 14 = 50,000.
        out = form706a.additional_estate_tax(entries=HEIR, reviewed=True)
        self.assertEqual((out["5"], out["8"], out["11"], out["19"]),
                         (D("50000.00"), D("12500.00"), D("12500.00"), D("12500.00")))

    def test_replacement_and_prior(self):
        # 17 = 45,000 / 90,000 = 50%; 18 = 6,250; prior recapture 45,000 leaves 5,000.
        out = form706a.additional_estate_tax(entries=HEIR, replacement_cost="45000", reviewed=True)
        self.assertEqual(out["19"], D("6250.00"))
        out = form706a.additional_estate_tax(entries={**HEIR, "9": "45000"}, reviewed=True)
        self.assertEqual(out["15"], D("5000.00"))

    def test_refusals(self):
        for entries in ({**HEIR, "1b": "500000"}, {**HEIR, "13": "99999"}, {**HEIR, "6": "500000"}, {}):
            with self.assertRaises(DiagnosticError):
                form706a.additional_estate_tax(entries=entries, reviewed=True)


class QdotTests(unittest.TestCase):
    def test_lines(self):
        out = form706_qdt.qdot_return(entries={"1": "100", "2": "900", "4": "200", "6": "50", "7": "1000",
                                               "10": "700", "11": "300", "13": "500"}, reviewed=True)
        self.assertEqual((out["3"], out["5"], out["8"], out["9"], out["12"], out["14"], out["15a"]),
                         (D("1000.00"), D("800.00"), D("1050.00"), D("1850.00"), D("400.00"), D("0.00"), D("100.00")))

    def test_refusals(self):
        for entries in ({"7": "1", "10": "1"}, {"7": "1", "10": "1", "11": "2"},
                        {"4": "1", "7": "1", "10": "1", "11": "1"}):
            with self.assertRaises(DiagnosticError):
                form706_qdt.qdot_return(entries=entries, reviewed=True)


class NonresidentTests(unittest.TestCase):
    def test_tax(self):
        # Taxable = 500,000 - (100,000 x 500,000/2,000,000 = 25,000) = 475,000.
        # Table A: 70,800 + 34% of (475,000 - 250,000) = 147,300; credit 13,000.
        out = form706na.nonresident_estate_tax(date_of_death="2025-03-01", us_gross_estate="500000",
                                               outside_gross_estate="1500000", expenses="100000", reviewed=True)
        self.assertEqual((out["part4"]["10"], out["6"], out["8"]),
                         (D("475000.00"), D("147300.00"), D("134300.00")))
        self.assertTrue(out["filing_required"])

    def test_threshold_territory_and_refusals(self):
        out = form706na.nonresident_estate_tax(date_of_death="2025-03-01", us_gross_estate="60000", reviewed=True)
        self.assertFalse(out["filing_required"])
        self.assertEqual(out["8"], D("0.00"))
        t = form706na.nonresident_estate_tax(date_of_death="2025-03-01", us_gross_estate="500000",
                                             territory_citizen=True, reviewed=True)
        self.assertEqual(t["7"], D("46800.00"))
        for kw in ({"date_of_death": "2024-01-01"}, {"expenses": "9999999"}, {"part2": {"9": "999999"}}):
            with self.assertRaises(DiagnosticError):
                form706na.nonresident_estate_tax(**{"date_of_death": "2025-01-01", "us_gross_estate": "100",
                                                    "reviewed": True, **kw})


if __name__ == "__main__":
    unittest.main()
