"""Routing of a reviewed 2025 settlement workpaper into the Form 1040 result (checklist 4.1a).

Captions: 2025 Form 1040 page 2 (references/federal/irs/2025/f1040--2025.pdf), lines 24, 32, 33,
34, 35a, 36, 37, 38. Synthetic values only."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from taxora.form1040_chain import chain
from taxora.form1040_wiring import route_settlement, WiringError

LINES = {"1z": "60000.00", "2b": "0.00", "3b": "0.00", "4b": "0.00", "5b": "0.00", "6b": "0.00",
         "7a": "0.00", "8": "0.00", "10": "0.00", "12e": "0.00", "13a": "0.00", "13b": "0.00",
         "16": "6000.00", "17": "0.00", "19": "0.00", "20": "0.00", "25d": "0.00", "26": "2000.00",
         "27a": "0.00", "28": "0.00", "29": "0.00", "30": "0.00", "31": "0.00"}


def _chain(**over):
    lines = {**LINES, **over}
    return chain(lines, schedule2={"21": "0.00"})


def _settlement(c, **over):
    lc = {"24": c["24"], "32": c["32"], "33": c["33"], "34": c["34"], "37": c["37"],
          "35a": "0.00", "36": "0.00", "38": "0.00"}
    lc.update(over)
    return {"schema": "taxora/1040-settlement-workpaper/1", "tax_year": 2025,
            "line_candidates": lc}


class SettlementRouting(unittest.TestCase):
    def test_amount_owed_routes_with_zero_penalty(self):
        c = _chain()
        out = route_settlement(_settlement(c), c)
        self.assertEqual(out["amount_owed_37"], c["37"])
        self.assertEqual(out["total_payments_33"], c["33"])
        self.assertEqual(out["amount_due_with_penalty"], out["amount_owed_37"])
        self.assertFalse(out["penalty_unresolved"])

    def test_overpayment_refund_and_application_route(self):
        c = _chain(**{"26": "9000.00"})            # payments 9000 > tax 6000
        self.assertEqual(c["34"], "3000.00")
        s = _settlement(c, **{"35a": "2000.00", "36": "1000.00", "37": "0.00"})
        out = route_settlement(s, c)
        self.assertEqual(out["overpayment_34"], "3000.00")
        self.assertEqual(out["refund_35a"], "2000.00")
        self.assertEqual(out["applied_to_2026_36"], "1000.00")
        self.assertEqual(out["amount_due_with_penalty"], "0.00")

    def test_penalty_on_line_38_adds_to_amount_owed(self):
        c = _chain()                               # owes 4000
        s = _settlement(c, **{"38": "150.00", "37": "4150.00"})
        out = route_settlement(s, c)
        self.assertEqual(out["estimated_penalty_38"], "150.00")
        self.assertEqual(out["amount_due_with_penalty"], "4150.00")

    def test_penalty_absorbed_by_overpayment(self):
        c = _chain(**{"26": "6100.00"})            # overpaid 100
        s = _settlement(c, **{"38": "150.00", "37": "50.00"})
        out = route_settlement(s, c)
        self.assertEqual(out["amount_due_with_penalty"], "50.00")

    def test_irs_calculated_penalty_is_unresolved_not_zero(self):
        c = _chain()
        out = route_settlement(_settlement(c, **{"38": None}), c)
        self.assertTrue(out["penalty_unresolved"])
        self.assertIsNone(out["amount_due_with_penalty"])

    def test_refund_refused_while_penalty_unresolved(self):
        c = _chain(**{"26": "9000.00"})
        s = _settlement(c, **{"38": None, "35a": "3000.00", "36": "0.00"})
        with self.assertRaises(WiringError):
            route_settlement(s, c)

    def test_line_mismatch_with_chain_refused(self):
        c = _chain()
        s = _settlement(c, **{"33": "2500.00"})
        with self.assertRaises(WiringError):
            route_settlement(s, c)

    def test_wrong_schema_refused(self):
        c = _chain()
        s = copy.deepcopy(_settlement(c))
        s["schema"] = "taxora/other/1"
        with self.assertRaises(WiringError):
            route_settlement(s, c)

    def test_wrong_year_refused(self):
        c = _chain()
        s = copy.deepcopy(_settlement(c))
        s["tax_year"] = 2024
        with self.assertRaises(WiringError):
            route_settlement(s, c)

    def test_amount_owed_mismatch_with_penalty_refused(self):
        c = _chain()
        s = _settlement(c, **{"38": "150.00", "37": "4000.00"})
        with self.assertRaises(WiringError):
            route_settlement(s, c)


if __name__ == "__main__":
    unittest.main()
