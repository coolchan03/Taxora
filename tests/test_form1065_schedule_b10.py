"""Form 1065 Schedule B question 10 (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.form1065_schedule_b10 import question_10


def r743(transferee, amount, trigger="section_754_election"):
    return {"trigger": trigger, "transferee": transferee, "computation": {"section_743b_adjustment": amount}}


def r734(assets, required=True, substantial=False):
    return {"adjustment_required": required, "substantial_basis_reduction": substantial,
            "asset_allocation": [{"asset_id": a, "adjustment": v} for a, v in assets]}


class Question10(unittest.TestCase):
    def test_optional_adjustments_netted(self):
        out = question_10(section_754_election=True, effective_date="2020-01-01",
                          section_743b_results=[r743("T1", "5000.00"), r743("T1", "-2000.00"), r743("T2", "-700.00")],
                          section_734b_results=[r734([("land", "300.00"), ("bldg", "-100.00")]),
                                                r734([("land", "-50.00")])])
        self.assertEqual(out["10b"], {"answer": True, "net_positive": "3000.00", "net_negative": "700.00",
                                      "statement_required": True})
        self.assertEqual(out["10c"], {"answer": True, "net_positive": "250.00", "net_negative": "100.00",
                                      "statement_required": True})
        self.assertFalse(out["10d"]["answer"])

    def test_mandatory_adjustments_go_to_10d(self):
        out = question_10(section_754_election=False, effective_date=None,
                          section_743b_results=[r743("T1", "-300000.00", trigger="substantial_built_in_loss")],
                          section_734b_results=[r734([("land", "-260000.00")], substantial=True),
                                                r734([], required=False)])
        self.assertEqual(out["10d"], {"answer": True, "total": "-560000.00", "statement_required": True})
        self.assertFalse(out["10b"]["answer"])
        self.assertFalse(out["10c"]["answer"])

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            question_10(section_754_election=True, effective_date=None)
        with self.assertRaises(WorkpaperError):
            question_10(section_754_election=False, effective_date="2020-01-01")
        with self.assertRaises(WorkpaperError):
            question_10(section_754_election=False, effective_date=None, section_743b_results=[r743("T", "1.00")])
        with self.assertRaises(WorkpaperError):
            question_10(section_754_election=False, effective_date=None, section_734b_results=[r734([("a", "1.00")])])


if __name__ == "__main__":
    unittest.main()
