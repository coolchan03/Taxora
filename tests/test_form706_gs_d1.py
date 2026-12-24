"""Hand-checked synthetic tests for Form 706-GS(D-1) (2025)."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form706_gs_d1 import inclusion_ratio_from_fraction, notification

D = Decimal


def item(**kw):
    base = {"description": "Synthetic cash", "date": "2025-03-01", "value": "10000.00",
            "inclusion_ratio": "0.250"}
    base.update(kw)
    return base


class D1Tests(unittest.TestCase):
    def test_columns_and_totals(self):
        out = notification(items=[item(), item(value="20000.00", inclusion_ratio="0.330")],
                           reviewed=True)
        self.assertEqual([r["a"] for r in out["items"]], [1, 2])
        self.assertEqual(out["items"][0]["f"], D("2500.00"))
        self.assertEqual(out["items"][1]["f"], D("6600.00"))
        self.assertEqual(out["total_tentative_transfer"], D("9100.00"))
        self.assertEqual(out["total_value"], D("30000.00"))
        self.assertEqual(out["attachments"], [])

    def test_fraction(self):
        # 1,000,000 / (3,100,000 - 100,000) = 0.3333 -> 0.333; ratio 0.667
        ratio = inclusion_ratio_from_fraction(exemption_allocated="1000000",
                                              value_transferred="3100000",
                                              death_taxes_recovered="100000")
        self.assertEqual(ratio, D("0.667"))
        it = item(value="1000.01")
        del it["inclusion_ratio"]
        it["fraction"] = {"exemption_allocated": "1000000", "value_transferred": "3000000"}
        out = notification(items=[it], reviewed=True)
        self.assertEqual(out["items"][0]["f"], D("667.01"))  # 1000.01 x 0.667 = 667.00667

    def test_zero_ratio_still_reported_and_attachments(self):
        out = notification(items=[item(inclusion_ratio="0.000")], reviewed=True,
                           nonexplicit_trust=True, contributions_not_included=True,
                           deemed_allocation=True)
        self.assertEqual(out["items"][0]["f"], D("0.00"))
        self.assertEqual(len(out["attachments"]), 2)
        self.assertTrue(out["answers"]["7"])

    def test_refusals(self):
        for kw in ({"items": []}, {"items": [item(date="2024-12-31")]},
                   {"items": [item(inclusion_ratio="0.25")]}, {"items": [item(value="-1")]},
                   {"items": [item(description=" ")]}, {"items": [item()], "reviewed": False}):
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                notification(**{"reviewed": True, **kw})
        with self.assertRaises(DiagnosticError):
            inclusion_ratio_from_fraction(exemption_allocated="2", value_transferred="1")
        it = item()
        del it["inclusion_ratio"]
        it["fraction"] = {"exemption_allocated": "1", "value_transferred": "2"}
        with self.assertRaises(DiagnosticError):
            notification(items=[it], reviewed=True, contributed_since_last=True)


if __name__ == "__main__":
    unittest.main()


class RedeterminedFractionTests(unittest.TestCase):
    def test_addition_refigures_the_fraction(self):
        from taxora.form706_gs_d1 import redetermined_ratio
        # First transfer 1,000,000 with 500,000 exemption: fraction 0.500. The trust grows to 1,200,000; 300,000
        # is added (after 1,500,000) with 100,000 exemption: (100,000 + 600,000) / 1,500,000 = 0.467;
        # inclusion ratio 0.533.
        ratio, steps = redetermined_ratio(
            initial={"exemption_allocated": "500000", "value_transferred": "1000000"},
            events=[{"value_before": "1200000", "exemption_allocated": "100000", "value_after": "1500000",
                     "death_taxes_recovered": "0", "charitable_deduction": "0"}])
        self.assertEqual((steps[0]["nontax_portion"], ratio), (D("600000.00"), D("0.533")))


class ClatTests(unittest.TestCase):
    def test_adjusted_exemption(self):
        from taxora.form706_gs_d1 import clat_ratio
        # 400,000 at 5% for 10 years = 651,557.85; trust worth 1,000,000 after the lead: 0.652 -> ratio 0.348.
        ratio, adjusted = clat_ratio(exemption_allocated="400000", rate="0.05", years=10, value_after_lead="1000000")
        self.assertEqual((adjusted, ratio), (D("651557.85"), D("0.348")))
        # The regulation's example: a numerator above the denominator gives an inclusion ratio of zero.
        self.assertEqual(clat_ratio(exemption_allocated="400000", rate="0.05", years=10,
                                    value_after_lead="500000")[0], D("0.000"))


class ConsolidationTests(unittest.TestCase):
    def test_consolidated_ratio(self):
        from taxora.form706_gs_d1 import consolidated_ratio
        # 600,000 at ratio 0.000 and 400,000 at 1.000 merged into 1,000,000: fraction 0.600, ratio 0.400.
        self.assertEqual(consolidated_ratio(trusts=[{"value": "600000", "inclusion_ratio": "0.000"},
                                                    {"value": "400000", "inclusion_ratio": "1.000"}],
                                            value_after="1000000"), D("0.400"))


class RatioAuditTests(unittest.TestCase):
    EV = {"value_before": "500000", "exemption_allocated": "100000", "value_after": "500000",
          "death_taxes_recovered": "0", "charitable_deduction": "0"}

    def test_reg_example_late_allocation_without_line_5(self):
        from taxora.form706_gs_d1 import redetermined_ratio
        # 26.2642-4 example style: a late 100,000 allocation to a 500,000 trust at fraction .400 gives
        # (100,000 + 200,000) / 500,000 = .600, with no property added, so line 5 can stay No.
        initial = {"exemption_allocated": "200000", "value_transferred": "500000"}
        self.assertEqual(redetermined_ratio(initial=initial, events=[dict(self.EV)])[0], D("0.400"))
        out = notification(reviewed=True, items=[{"description": "Cash", "date": "2025-06-01", "value": "1000",
                                                  "redetermined": {"initial": initial, "events": [dict(self.EV)]}}])
        self.assertEqual(str(out["items"][0]["d"]), "0.400")

    def test_reductions_only_for_property_added(self):
        from taxora.form706_gs_d1 import redetermined_ratio
        ev = dict(self.EV, death_taxes_recovered="100000")
        with self.assertRaises(DiagnosticError):
            redetermined_ratio(initial={"exemption_allocated": "200000", "value_transferred": "500000"}, events=[ev])

    def test_clamped_ratio_keeps_three_decimals(self):
        from taxora.form706_gs_d1 import clat_ratio
        self.assertEqual(str(clat_ratio(exemption_allocated="400000", rate="0.05", years=10,
                                        value_after_lead="500000")[0]), "0.000")

    def test_clat_refused_with_line_5_and_bad_inputs(self):
        item = {"description": "Stock", "date": "2025-06-01", "value": "1000",
                "clat": {"exemption_allocated": "1", "rate": "0.05", "years": 10, "value_after_lead": "10"}}
        with self.assertRaises(DiagnosticError):
            notification(reviewed=True, items=[item], contributed_since_last=True)
        for bad in (None, {"rate": "0.05"}):
            with self.assertRaises(DiagnosticError):
                notification(reviewed=True, items=[dict(item, clat=bad)])
        with self.assertRaises(DiagnosticError):
            notification(reviewed=True, items=[dict(item, clat=dict(item["clat"], years=10 ** 6))])

    def test_zero_denominator_gives_zero_ratio(self):
        self.assertEqual(str(inclusion_ratio_from_fraction(exemption_allocated="0", value_transferred="1000",
                                                           charitable_deduction="1000")), "0.000")
