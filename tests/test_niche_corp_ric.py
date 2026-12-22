"""Hand-checked synthetic tests for Form 1120-RIC (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form1120ric
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


class RicTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"] for i in json.loads((DATA / "irs-2025-pdf-sha256.json").read_text())["files"]}
        for name, digest in form1120ric.SOURCES.items():
            self.assertEqual(pins[name], digest, name)

    def test_taxable_income_and_capital_gain(self):
        # 24 = 100,000 - 10,000; 26 = 90,000 - 85,000 - 200 = 4,800 -> 1,008; gain (30,000 - 20,000) -> 2,100.
        # Total tax = 1,008 + 2,100 + 200 = 3,308.
        out = form1120ric.ric_return(
            income={"1": "100000"}, deductions={"19": "10000"}, ordinary_dividends={"1": "80000", "6": "5000"},
            capital_gain_dividends={"2": "20000"}, net_capital_gain="30000", tax={"1c": "200"},
            payments={"28b": "4000", "28c": "500"}, reviewed=True)
        self.assertEqual((out["part_i"]["26"], out["schedule_j"]["1a"], out["part_ii"]["4"]),
                         (D("4800.00"), D("1008.00"), D("2100.00")))
        self.assertEqual((out["part_i"]["27"], out["part_i"]["31"]), (D("3308.00"), D("0.00")))
        self.assertEqual(out["part_i"]["32"], D("192.00"))

    def test_refusals(self):
        for kw in ({"exempt_interest": {"2": "10", "5": "11"}}, {"capital_gain_dividends": {"6": "1"}},
                   {"credits": {"3c": "1"}}, {"deferred": "1"}):
            with self.assertRaises(DiagnosticError):
                form1120ric.ric_return(income={}, reviewed=True, **kw)


if __name__ == "__main__":
    unittest.main()
