"""Hand-checked synthetic tests for Form 1120-REIT (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form1120reit
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"
QUALIFIED = {"1a": "1000000", "3": "1000000", "6": "1000000"}


def ret(**kw):
    base = dict(income={"3": "1000000"}, source_of_income=QUALIFIED, reviewed=True)
    base.update(kw)
    return form1120reit.reit_return(**base)


class ReitTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"] for i in json.loads((DATA / "irs-2025-pdf-sha256.json").read_text())["files"]}
        for name, digest in form1120reit.SOURCES.items():
            self.assertEqual(pins[name], digest, name)

    def test_dividends_and_nol(self):
        # 21 = 600,000; less dividends 500,000 = 100,000; NOL = 80% x 100,000; 23 = 20,000; tax 4,200.
        out = ret(deductions={"16": "400000"}, dividends={"1": "450000", "2": "50000"},
                  nol_post_2017="900000", payments={"25b": "5000"})
        self.assertEqual([out["part_i"][k] for k in ("22a", "22b", "23", "24a", "29")],
                         [D(v) for v in ("80000", "500000", "20000", "4200", "800")])

    def test_source_of_income_tax(self):
        # 95% x 1,000,000 - 900,000 = 50,000; 75% - 800,000 = 0; 11 = 600,000 - 100,000 = 500,000;
        # 14 = 1,000,000 - 0; 15 = 0.50000; tax 25,000, deducted on line 22c.
        out = ret(deductions={"16": "400000"},
                  source_of_income={"1a": "1000000", "3": "900000", "6": "800000", "10": "100000"})
        self.assertEqual((out["part_iii"]["16"], out["part_i"]["22c"], out["part_i"]["23"]),
                         (D("25000.00"), D("25000.00"), D("575000.00")))
        self.assertEqual(out["schedule_j"]["9"], D("145750.00"))

    def test_foreclosure_and_prohibited(self):
        out = ret(foreclosure={"2": "1000", "4": "400"}, prohibited={"1": "500", "2": "100"},
                  dividends={"1": "100"}, limited_dividend_deduction="90")
        self.assertEqual((out["schedule_j"]["1b"], out["schedule_j"]["1d"], out["part_i"]["22b"]),
                         (D("126.00"), D("400.00"), D("90.00")))

    def test_refusals(self):
        for kw in ({"foreclosure": {"2": "1"}}, {"source_of_income": {}}, {"limited_dividend_deduction": "1"},
                   {"income": {"8": "1"}}, {"reviewed": False}, {"credits": {"3c": "9999999"}}):
            with self.assertRaises(DiagnosticError):
                ret(**kw)


if __name__ == "__main__":
    unittest.main()
