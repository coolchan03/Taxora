"""Hand-checked synthetic tests for Form 1120-PC (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form1120pc
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


def ret(**kw):
    base = dict(premiums={"1": "1000000"}, losses={}, reviewed=True)
    base.update(kw)
    return form1120pc.property_casualty_return(**base)


class PcTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"] for i in json.loads((DATA / "irs-2025-pdf-sha256.json").read_text())["files"]}
        for name, digest in form1120pc.SOURCES.items():
            self.assertEqual(pins[name], digest, name)

    def test_premiums_losses_and_dividends(self):
        # E: 1,000,000 + 80% x 500,000 - 80% x 600,000 = 920,000. F: 8 = 400,000 + 100,000 = 500,000;
        # 12 = tax-exempt 40,000 + DRD 5,000 = 45,000; 13 = 11,250; 14 = 488,750.
        # 14 (A) = 920,000 + 10,000 = 930,000; 33 = 441,250; less DRD 5,000 = 436,250; NOL 36,250 -> 400,000.
        out = ret(premiums={"1": "1000000", "2d": "500000", "4d": "600000"},
                  losses={"1": "400000", "2b": "100000"}, dividends={"1": "10000"},
                  dividends_subject={"1": "10000"}, interest={"received": "40000", "tax_exempt": "40000"},
                  nol_carryover="36250", payments={"16b": "90000"})
        self.assertEqual((out["schedule_e"]["7"], out["schedule_f"]["14"]), (D("920000.00"), D("488750.00")))
        self.assertEqual([out["page1"][k] for k in ("1", "3a", "15a", "20")],
                         [D(v) for v in ("400000", "84000", "84000", "6000")])

    def test_section_833(self):
        # 4 = 25% x (600,000 + 200,000) = 200,000; less surplus 50,000 = 150,000.
        out = ret(section833={"1": "600000", "2": "200000", "5": "50000", "mlr_met": True})
        self.assertEqual((out["schedule_h"]["6"], out["page1"]["1"]), (D("150000.00"), D("850000.00")))
        out = ret(section833={"1": "600000", "mlr_met": False})
        self.assertEqual(out["schedule_h"]["6"], D("0.00"))

    def test_831b(self):
        # Line 8 = 100,000 interest + 20,000 rents; assets mean 1,000,000: limit 2,500 + 25% x (120,000 - 37,500).
        base = dict(premiums=None, losses=None, election_831b=True, interest={"received": "100000"},
                    investment={"3": "20000"}, invested_assets={"31a": "1000000", "31b": "1000000"})
        out = ret(investment_deductions={"17": "20000"}, **base)
        self.assertEqual((out["schedule_b"]["39"], out["page1"]["2"], out["page1"]["3a"]),
                         (D("23125.00"), D("100000.00"), D("21000.00")))
        with self.assertRaises(DiagnosticError):
            ret(investment_deductions={"17": "23126"}, **base)

    def test_refusals(self):
        for kw in ({"losses": None}, {"investment": {}}, {"dividends_subject": {"1": "1"}},
                   {"election_831b": True}, {"premiums": {"1": "100"}, "dividends": {"2": "1000"}},
                   {"section833": {}}):
            with self.assertRaises(DiagnosticError):
                ret(**kw)


if __name__ == "__main__":
    unittest.main()
