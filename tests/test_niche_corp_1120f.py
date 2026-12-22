"""Hand-checked synthetic tests for Form 1120-F (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form1120f
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


class F1120FTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"] for i in json.loads((DATA / "irs-2025-pdf-sha256.json").read_text())["files"]}
        for name, digest in form1120f.SOURCES.items():
            self.assertEqual(pins[name], digest, name)

    def test_withholding_only(self):
        # 30% x 1,000 + 15% x 2,000 + 4% x 500 = 620; withheld 900; overpayment 280, all from withholding.
        out = form1120f.foreign_corporation_return(
            trade_or_business=False, treaty_country="Canada", reviewed=True,
            section_i={"1": {"gross": "1000", "withheld": "900"}, "2a": {"gross": "2000", "rate": "0.15"},
                       "9": {"gross": "500"}})
        self.assertEqual([out["page1"][k] for k in ("1", "5z", "8a", "8b")], [D(v) for v in ("620", "900", "280", "280")])
        self.assertIsNone(out["section_ii"])

    def test_effectively_connected_and_branch_taxes(self):
        # 29 = 1,000,000 - 400,000 = 600,000; tax 126,000. ECEP = 600,000 - 126,000 = 474,000;
        # equity up 74,000 -> DEA 400,000 -> 120,000. Interest 100,000 - 60,000 = 40,000 -> 12,000.
        out = form1120f.foreign_corporation_return(
            trade_or_business=True, reviewed=True, income={"1a": "1000000"},
            deductions={"18": "100000", "27": "300000"},
            branch={"2": "-126000", "4a": "574000", "4b": "500000", "8": "60000"})
        self.assertEqual((out["schedule_j"]["1"], out["section_iii"]["6"], out["section_iii"]["10"],
                          out["page1"]["4a"]), (D("126000.00"), D("120000.00"), D("12000.00"), D("258000.00")))

    def test_equity_decrease(self):
        out = form1120f.foreign_corporation_return(
            trade_or_business=True, reviewed=True, branch={"2": "1000", "4a": "100", "4b": "900", "4e": "300"})
        self.assertEqual(out["section_iii"]["5"], D("1300"))

    def test_refusals(self):
        for kw in ({"trade_or_business": True},
                   {"trade_or_business": False, "income": {}},
                   {"trade_or_business": False, "section_i": {"1": {"gross": "1", "rate": "0.1"}}},
                   {"trade_or_business": False, "section_i": {"11": {}}}):
            with self.assertRaises(DiagnosticError):
                form1120f.foreign_corporation_return(reviewed=True, **kw)


if __name__ == "__main__":
    unittest.main()
