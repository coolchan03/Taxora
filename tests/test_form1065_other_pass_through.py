import unittest
import hashlib
from decimal import Decimal
from pathlib import Path

from taxora.form1065_other_pass_through import compute_line4
from taxora.reference_files import reference_path

IRS_ROOT = reference_path("federal", "irs", "2025")

def source(**overrides):
    row = {"name": "Synthetic Partnership", "address": "1 Main St, Austin, TX 78701",
           "ein": "12-3456789", "entity_kind": "partnership", "period_end": "2025-12-31",
           "ordinary_income_loss": "1000.00", "portfolio_income_loss": "0.00",
           "rental_activity_income_loss": "0.00", "is_ptp": False,
           "basis_limit_reviewed": True}
    row.update(overrides)
    return row


class Form1065OtherPassThroughTests(unittest.TestCase):
    def test_form_and_instructions_hashes_match_canonical_references(self):
        self.assertEqual(hashlib.sha256((IRS_ROOT / "f1065--2025.pdf").read_bytes()).hexdigest(),
                         "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f")
        self.assertEqual(hashlib.sha256((IRS_ROOT / "i1065--2025.pdf").read_bytes()).hexdigest(),
                         "f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786")

    def test_ordinary_income_from_multiple_entities_sums_and_builds_statement(self):
        result = compute_line4(return_period_start="2025-01-01", return_period_end="2025-12-31",
                               sources=[source(), source(name="Synthetic Trust", entity_kind="trust",
                                                         ein="98-7654321", ordinary_income_loss="-250.00")])
        self.assertEqual(result["line4"], Decimal("750.00"))
        self.assertEqual(result["statement"][1]["ordinary_income_loss"], Decimal("-250.00"))

    def test_basis_review_required_for_partnership_loss(self):
        with self.assertRaisesRegex(ValueError, "basis limitation review"):
            compute_line4(return_period_start="2025-01-01", return_period_end="2025-12-31",
                          sources=[source(ordinary_income_loss="-100.00", basis_limit_reviewed=False)])

    def test_other_entity_period_must_end_within_return_period(self):
        with self.assertRaisesRegex(ValueError, "period-end date"):
            compute_line4(return_period_start="2025-01-01", return_period_end="2025-12-31",
                          sources=[source(period_end="2024-12-31")])

    def test_rental_and_portfolio_without_routing_refused(self):
        # 2025 i1065 line 4: portfolio and rental activity income (loss) are reported on
        # Schedules K and K-1 (rental real estate on Form 8825 line 22a), so each needs a route.
        for changes, message in ((dict(rental_activity_income_loss="12.00"), "needs rental_kind"),
                                 (dict(portfolio_income_loss="12.00"), "needs portfolio_lines"),
                                 (dict(portfolio_income_loss="12.00", portfolio_lines={"5": "10.00"}),
                                  "don't add up"),
                                 (dict(portfolio_income_loss="12.00", portfolio_lines={"3a": "12.00"}),
                                  "needs portfolio_lines"),
                                 (dict(rental_kind="other"), "only for a nonzero rental"),
                                 (dict(rental_activity_income_loss="-12.00", rental_kind="other",
                                       basis_limit_reviewed=False), "basis limitation")):
            with self.subTest(changes=changes):
                with self.assertRaisesRegex(ValueError, message):
                    compute_line4(return_period_start="2025-01-01", return_period_end="2025-12-31",
                                  sources=[source(**changes)])

    def test_ptp_rental_and_portfolio_routed_off_line4(self):
        # 2025 i1065 line 4: "Ordinary income (loss) from another partnership that is a PTP isn't
        # reported on this line. Instead, report the amount separately on Schedule K, line 11, and
        # in box 11 of Schedule K-1 using code ZZ." Rental real estate goes to Form 8825 line 22a;
        # other rental and portfolio amounts go on Schedules K and K-1.
        # Hand check: line 4 = 1,000.00 (second source only); PTP 400.00 -> 11 ZZ;
        # rental real estate -250.00 -> 8825 22a; other rental 75.00 -> K 3a;
        # portfolio 130.00 = interest 30.00 (5) + dividends 100.00 (6a).
        result = compute_line4(
            return_period_start="2025-01-01", return_period_end="2025-12-31",
            sources=[source(name="Listed Fund LP", ein="98-7654321", is_ptp=True,
                            ordinary_income_loss="400.00", portfolio_income_loss="130.00",
                            portfolio_lines={"5": "30.00", "6a": "100.00"},
                            rental_activity_income_loss="-250.00", rental_kind="real_estate"),
                     source(rental_activity_income_loss="75.00", rental_kind="other")])
        self.assertEqual(result["line4"], Decimal("1000.00"))
        routed = result["routed"]
        self.assertEqual(routed["schedule_k_11_zz"],
                         [{"name": "Listed Fund LP", "ein": "98-7654321", "amount": Decimal("400.00")}])
        self.assertEqual(routed["form8825_22a"],
                         [{"name": "Listed Fund LP", "ein": "98-7654321", "amount": Decimal("-250.00")}])
        self.assertEqual(routed["schedule_k_3a"],
                         [{"name": "Synthetic Partnership", "ein": "12-3456789", "amount": Decimal("75.00")}])
        self.assertEqual([(r["line"], r["amount"]) for r in routed["schedule_k_portfolio"]],
                         [("5", Decimal("30.00")), ("6a", Decimal("100.00"))])
        self.assertEqual([row["ein"] for row in result["statement"]], ["12-3456789"])

    def test_duplicate_ein_period_source_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compute_line4(return_period_start="2025-01-01", return_period_end="2025-12-31",
                          sources=[source(), source()])

    def test_unknown_or_missing_fields_refused(self):
        with self.assertRaisesRegex(ValueError, "Unknown"):
            compute_line4(return_period_start="2025-01-01", return_period_end="2025-12-31",
                          sources=[source(unreviewed="1")])
        row = source()
        del row["basis_limit_reviewed"]
        with self.assertRaisesRegex(ValueError, "Missing"):
            compute_line4(return_period_start="2025-01-01", return_period_end="2025-12-31", sources=[row])

    def test_malformed_entity_kind_refused_as_input_error(self):
        with self.assertRaisesRegex(ValueError, "Unsupported Form 1065 line 4 entity type"):
            compute_line4(return_period_start="2025-01-01", return_period_end="2025-12-31",
                          sources=[source(entity_kind=[])])


if __name__ == "__main__":
    unittest.main()
