"""Hand-checked synthetic tests for Form 1120-C (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form1120c
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


def ret(**kw):
    base = dict(income={"1a": "100000"}, total_assets="50000", reviewed=True)
    base.update(kw)
    return form1120c.cooperative_return(**base)


class F1120CTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"] for i in json.loads((DATA / "irs-2025-pdf-sha256.json").read_text())["files"]}
        for name, digest in form1120c.SOURCES.items():
            self.assertEqual(pins[name], digest, name)

    def test_small_cooperative(self):
        # 25a = 100,000 - 40,000 = 60,000; H5 = 20,000 - 1,000 = 19,000; 25c = 41,000.
        # NOL = 5,000 + min(50,000, 80% x 36,000 = 28,800) = 33,800; 27 = 7,200; tax 1,512.
        out = ret(deductions={"12": "40000"}, schedule_h={"3a": "20000", "4": "1000"},
                  nol_pre_2018="5000", nol_post_2017="50000",
                  payments={"30b": "2000", "30c": "100"})
        p = out["page1"]
        self.assertEqual([p[k] for k in ("25c", "26a", "27", "28", "31", "34")],
                         [D(v) for v in ("41000", "33800", "7200", "1512", "1900", "388")])

    def test_schedule_g_floor(self):
        # Patronage loss 100,000 - 350,000 = -250,000; nonpatronage 100,000. Line 27 is not below 100,000.
        g = {"patronage": {"1": "100000", "6b": "350000"}, "nonpatronage": {"1": "100000"}}
        out = ret(income={"1a": "200000"}, total_assets="900000", deductions={"23": "350000"},
                  schedule_g=g, camt="10", credits={"5c": "1010"})
        self.assertEqual(out["page1"]["27"], D("100000"))
        self.assertEqual((out["schedule_g"]["11"], out["schedule_g"]["12"]), (D("-150000"), D("250000")))
        self.assertEqual(out["page1"]["28"], D("20000.00"))

    def test_dividend_deduction(self):
        row = {"line": "1", "amount": "10000", "ownership_percent": "5", "holding_period_met": True,
               "source_id": "d1", "qualification": None, "consolidated_return_member": False, "reviewed": True}
        work = {"dividends": [row], "section1059_addback": "0", "capital_loss_carryback_addback": "0",
                "reviewed": True}
        out = ret(schedule_c=work)
        self.assertEqual((out["page1"]["4"], out["page1"]["26b"], out["page1"]["27"]),
                         (D("10000"), D("5000.00"), D("105000.00")))

    def test_refusals(self):
        for kw in ({"total_assets": "250000"}, {"schedule_h": {"1": "1"}}, {"reviewed": False},
                   {"credits": {"5c": "99999"}}, {"deductions": {"24": "1"}},
                   {"schedule_g": {"patronage": {"1": "1"}, "nonpatronage": {}}}):
            with self.assertRaises(DiagnosticError):
                ret(**kw)


if __name__ == "__main__":
    unittest.main()
