"""Hand-checked synthetic tests for Form 3468."""
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import form3468
from taxora.diagnostics import DiagnosticError


class Test3468(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, form3468)

    def test_parts(self):
        self.assertEqual(form3468.part_ii({"1a": "1000", "5a": "500", "6": "3"}, reviewed=True)["lines"]["7"],
                         D("303"))
        m = form3468.manufacturing(advanced_energy="1000", chips="800", reviewed=True)
        self.assertEqual((m["III-3"], m["IV-3"]), (D("60"), D("200")))
        r = form3468.rehabilitation(expenditures="10000", certified_historic=True, reviewed=True)
        self.assertEqual(r["3"], D("400"))

    def test_facility_bonuses_and_caps(self):
        # 30% + 10% + 2% of 100,000, plus 10% on half the capacity.
        out = form3468.facility(basis="100000", base_rate="0.30", domestic_rate="0.10", community_rate="0.02",
                                low_income_rate="0.10", capacity_kw="100", allocated_kw="50", reviewed=True)
        self.assertEqual(out["credit"], D("47000"))
        capped = form3468.facility(basis="10000", base_rate="0.10", cap_kw="4", cap_per_kw="200", reviewed=True)
        self.assertEqual(capped["credit"], D("800"))
        t = form3468.totals(["47000", "800"], bond_fraction="0.5", elective_factor="0.85", reviewed=True)
        self.assertEqual((t["reduction"], t["credit"]), (D("7170"), D("34535.50")))
        with self.assertRaises(DiagnosticError):
            form3468.facility(basis="1", base_rate="0.5", reviewed=True)
