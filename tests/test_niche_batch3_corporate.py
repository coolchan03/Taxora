"""Hand-checked synthetic tests for Forms 4952, 1120-POL, 1120-SF and 1120-ND (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form1120nd, form1120pol, form1120sf, form4952
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


class PinTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"] for i in json.loads((DATA / "irs-2025-pdf-sha256.json").read_text())["files"]}
        for module in (form4952, form1120pol, form1120sf, form1120nd):
            for name, digest in module.SOURCES.items():
                self.assertEqual(pins[name], digest, name)


class F4952Tests(unittest.TestCase):
    def test_limit_and_carryforward(self):
        # 4c = 5,000 - 1,000; 4e = min(3,000, 2,000); 4f = 1,000; 4h = 4,000 + 1,000 + 500 = 5,500; 6 = 5,200.
        out = form4952.investment_interest(entries={"1": "6000", "2": "1000", "4a": "5000", "4b": "1000",
                                                    "4d": "3000", "net_capital_gain": "2000", "4g": "500",
                                                    "5": "300"}, reviewed=True)
        self.assertEqual((out["3"], out["4e"], out["4h"], out["6"]), (D("7000.00"), D("2000.00"),
                                                                      D("5500.00"), D("5200.00")))
        self.assertEqual((out["7"], out["8"]), (D("1800.00"), D("5200.00")))

    def test_refusals(self):
        for entries in ({"4a": "1", "4b": "2"}, {"4a": "10", "4b": "1", "4g": "2"}, {"9": "1"}, {"1": "-1"}):
            with self.assertRaises(DiagnosticError):
                form4952.investment_interest(entries=entries, reviewed=True)
        with self.assertRaises(DiagnosticError):
            form4952.investment_interest(entries={}, reviewed=False)


class PoliticalTests(unittest.TestCase):
    def test_political_organization(self):
        out = form1120pol.political_return(kind="political", income={"2": "5000"}, deductions={"12": "900"},
                                           payments={"23a": "1000"}, reviewed=True)
        self.assertEqual((out["17c"], out["19"], out["20"]), (D("4100.00"), D("4000.00"), D("840.00")))
        self.assertEqual(out["25"], D("160.00"))

    def test_newsletter_and_501c(self):
        n = form1120pol.political_return(kind="newsletter", income={"2": "100"}, reviewed=True)
        self.assertEqual(n["20"], D("21.00"))
        c = form1120pol.political_return(kind="501c", net_investment_income="8000",
                                         exempt_function_spent="2100", reviewed=True)
        self.assertEqual((c["17c"], c["20"]), (D("2100.00"), D("420.00")))

    def test_not_required_and_refusals(self):
        self.assertFalse(form1120pol.political_return(kind="political", income={"2": "100"},
                                                      reviewed=True)["filing_required"])
        for kw in ({"kind": "501c"}, {"kind": "x"}, {"kind": "political", "tax_year": 2024},
                   {"kind": "political", "net_investment_income": "1"},
                   {"kind": "political", "credits": {"21a": "1"}}):
            with self.assertRaises(DiagnosticError):
                form1120pol.political_return(reviewed=True, **kw)


class SettlementFundTests(unittest.TestCase):
    def test_tax(self):
        out = form1120sf.settlement_fund_return(entries={"1": "10000", "2": "2000", "7": "1500", "12": "500",
                                                         "16b": "4000", "17": "10"}, reviewed=True)
        self.assertEqual((out["14"], out["15"]), (D("10000.00"), D("3700.00")))
        self.assertEqual(out["19"], D("290.00"))

    def test_loss_and_nol_refusal(self):
        self.assertEqual(form1120sf.settlement_fund_return(entries={"7": "1"}, reviewed=True)["15"], D("0.00"))
        with self.assertRaises(DiagnosticError):
            form1120sf.settlement_fund_return(entries={"1": "1", "12": "2"}, reviewed=True)


class DecommissioningTests(unittest.TestCase):
    def test_fund_tax(self):
        out = form1120nd.fund_return(entries={"1": "50000", "5": "5000", "11": "5000", "13b": "100",
                                              "14e": "9000"}, reviewed=True)
        self.assertEqual((out["12"], out["13a"], out["16"]), (D("40000.00"), D("8000.00"), D("0.00")))
        self.assertEqual(out["17"], D("900.00"))

    def test_self_dealing(self):
        out = form1120nd.self_dealing_tax(acts=[{"act": 1, "amount": "10000", "trustee_liable": True},
                                                {"act": 2, "amount": "1000", "trustee_liable": False}],
                                          paid_7004="100", reviewed=True)
        self.assertEqual((out["1"], out["2"], out["3"], out["5"]),
                         (D("1100.00"), D("250.00"), D("1350.00"), D("1250.00")))
        with self.assertRaises(DiagnosticError):
            form1120nd.self_dealing_tax(acts=[{"act": 1, "amount": "1"}], reviewed=True)


if __name__ == "__main__":
    unittest.main()
