"""Hand-checked synthetic tests for Form 8621."""
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import form8621
from taxora.diagnostics import DiagnosticError


class Test8621(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, form8621)

    def test_qef_and_mtm(self):
        q = form8621.qef(ordinary="100", ordinary_951="10", capital_gain="50", distributions="200",
                         reviewed=True)["lines"]
        self.assertEqual((q["6c"], q["8e"]), (D("90"), D("-60")))
        m = form8621.mark_to_market(value="70", basis="100", unreversed_inclusions="20", reviewed=True,
                                    disposed=True)["lines"]
        self.assertEqual((m["14b"], m["14c"]), (D("20"), D("10")))

    def test_excess_distribution(self):
        # Held 2024-01-01 to 2025-12-31 (366 + 365 days); 15d = 125; excess 731 -> 366 to 2024, 365 to 2025.
        out = form8621.section_1291(holding_start="2024-01-01", event_date="2025-12-31", first_pfic_year=2024,
                                    distributions="856", prior_distributions=["100"], interest={2024: "7"},
                                    reviewed=True)["lines"]
        self.assertEqual((out["15d"], out["15e2"], out["16b"]), (D("125"), D("731"), D("365")))
        self.assertEqual((out["16c"], out["16e"], out["16f"]), (D("135.42"), D("135.42"), D("7")))

    def test_first_year_and_missing_interest(self):
        out = form8621.section_1291(holding_start="2025-02-01", event_date="2025-03-01", first_pfic_year=2025,
                                    distributions="500", reviewed=True)["lines"]
        self.assertEqual((out["15e2"], out["16c"]), (D("0"), D("0")))
        with self.assertRaises(DiagnosticError):
            form8621.section_1291(holding_start="2023-01-01", event_date="2025-01-01", first_pfic_year=2023,
                                  gain="1000", reviewed=True)
