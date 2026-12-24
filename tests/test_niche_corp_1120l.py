"""Hand-checked synthetic tests for Form 1120-L (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form1120l
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


def ret(**kw):
    base = dict(income={"1": "1000000"}, reserves={"beginning": {}, "end": {}}, reviewed=True)
    base.update(kw)
    return form1120l.life_company_return(**base)


class LifeTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"] for i in json.loads((DATA / "irs-2025-pdf-sha256.json").read_text())["files"]}
        for name, digest in form1120l.SOURCES.items():
            self.assertEqual(pins[name], digest, name)

    def test_reserves_dividends_and_nol(self):
        # F: 8 = 300,000; 11 = 30% x 10,000; increase 297,000. Dividends 100,000 x 50% = 50,000; x 70% = 35,000.
        # 8 = 1,100,000; 20 = 803,000; room 768,000; NOL 80% = 614,400; 25 = 153,600; tax 32,256.
        out = ret(reserves={"beginning": {"1": "700000"}, "end": {"1": "1000000"}}, tax_exempt_interest="10000",
                  dividends={"1": "100000"}, nol_post_2017="999999")
        p = out["page1"]
        self.assertEqual([p[k] for k in ("8", "10", "20", "21a", "21b", "25", "26a")],
                         [D(v) for v in ("1100000", "297000", "803000", "35000", "614400", "153600", "32256")])

    def test_schedule_g(self):
        # Net premiums 100,000,000 x 0.092 = 9,200,000 specified; general deductions 12,000,000.
        # 10 = 9,200,000; 16 = 0; 17a = 5,000,000 -> 500,000; 18a = 4,200,000 x 3.34% = 140,280.
        g = ret(schedule_g={"columns": {"other": {"1": "100000000", "percentage": "0.092"}},
                            "9": "12000000"})["schedule_g"]
        self.assertEqual((g["11"], g["17b"], g["18b"], g["20"]),
                         (D("2800000.00"), D("500000.00"), D("140280.00"), D("640280.00")))

    def test_refusals(self):
        for kw in ({"reserves": None}, {"income": {"1": "100"}, "dividends": {"2": "1000"}},
                   {"schedule_g": {"columns": {"other": {"1": "1"}}}}, {"debt_financed_deduction": "1"}):
            with self.assertRaises(DiagnosticError):
                ret(**kw)


if __name__ == "__main__":
    unittest.main()
