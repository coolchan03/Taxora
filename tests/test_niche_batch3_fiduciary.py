"""Hand-checked synthetic tests for Forms 1041-ES and 709-NA (2025)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import form1041es, form709na
from taxora.diagnostics import DiagnosticError

D = Decimal
DATA = Path(__file__).resolve().parents[1] / "data"


class PinTests(unittest.TestCase):
    def test_sources_match_pins(self):
        pins = {i["file"]: i["sha256"] for i in json.loads((DATA / "irs-2025-pdf-sha256.json").read_text())["files"]}
        for module in (form1041es, form709na):
            for name, digest in module.SOURCES.items():
                self.assertEqual(pins[name], digest, name)


class EstimatedTaxTests(unittest.TestCase):
    def test_rate_schedule_breaks(self):
        for taxable, tax in (("3150", "315.00"), ("11450", "2307.00"), ("15650", "3777.00"), ("20000", "5386.50")):
            self.assertEqual(form1041es.rate_schedule(D(taxable)), D(tax))

    def test_worksheet(self):
        # 6 = 30,100 - 100 = 30,000; tax 3,777 + 37% x 14,350 = 9,086.50; 90% = 8,177.85.
        out = form1041es.estimated_tax(entity="trust", entries={"1": "30100", "15": "177.85"},
                                       prior_year_tax="10000", reviewed=True)
        self.assertEqual((out["7"], out["14a"], out["14c"], out["16"], out["17"]),
                         (D("9086.50"), D("8177.85"), D("8177.85"), D("8000.00"), D("2000.00")))
        high = form1041es.estimated_tax(entity="trust", entries={"1": "30100"}, prior_year_tax="5000",
                                        prior_year_agi="200000", reviewed=True)
        self.assertEqual(high["14b"], D("5500.00"))

    def test_small_tax_and_refusals(self):
        out = form1041es.estimated_tax(entity="estate", entries={"1": "4000"}, reviewed=True)
        self.assertFalse(out["payments_required"])
        for kw in ({"entity": "x"}, {"has_capital_gain": True}, {"capital_gain_tax": "1"}):
            with self.assertRaises(DiagnosticError):
                form1041es.estimated_tax(**{"entity": "trust", "entries": {"1": "5000"}, "reviewed": True, **kw})


def gift(donee, value, relation="other", present=True):
    return {"donee": donee, "value": value, "relation": relation, "present_interest": present}


class NonresidentGiftTests(unittest.TestCase):
    def test_tax(self):
        # A: 119,000 - 19,000 = 100,000; spouse 200,000 - 190,000 = 10,000; taxable 110,000.
        # Table A at 110,000: 23,800 + 30% x 10,000 = 26,800.
        out = form709na.gift_tax_return(gifts=[gift("A", "119000"), gift("S", "200000", "noncitizen_spouse")],
                                        reviewed=True)
        self.assertEqual((out["schedule_a_part4"]["2"], out["1"], out["12"]),
                         (D("209000.00"), D("110000.00"), D("26800.00")))

    def test_prior_gifts_marital_and_charity(self):
        out = form709na.gift_tax_return(
            gifts=[gift("S", "50000", "us_citizen_spouse"), gift("C", "30000", "charity"), gift("B", "29000")],
            prior_taxable_gifts="10000", reviewed=True)
        self.assertEqual((out["schedule_a_part4"]["8"], out["1"]), (D("42000.00"), D("10000.00")))
        self.assertEqual(out["6"], out["4"] - out["5"])
        self.assertEqual(out["5"], D("1800.00"))
        self.assertEqual(out["4"], D("3800.00"))

    def test_refusals(self):
        for gifts in ([gift("", "1")], [gift("A", "1", "friend")], [gift("A", "1"), gift("A", "1", "charity")]):
            with self.assertRaises(DiagnosticError):
                form709na.gift_tax_return(gifts=gifts, reviewed=True)


if __name__ == "__main__":
    unittest.main()
