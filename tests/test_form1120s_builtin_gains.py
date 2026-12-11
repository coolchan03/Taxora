"""Form 1120-S Schedule D Part III built-in gains tax draft tests (synthetic amounts)."""
import unittest
from decimal import Decimal

from taxora.form1120s_builtin_gains import built_in_gains_tax
from taxora.source_registry import require_verified


class BuiltInGainsTests(unittest.TestCase):
    def test_pinned_2025_sources_are_required_and_returned(self):
        form = require_verified("f1120ssd", 2025)
        self.assertEqual(form.sha256, "8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078")
        self.assertIn("Instructions for Form 1120-S",
                      built_in_gains_tax(line16="1", line17="1", schedule_b_line8="1", line19="0", line22="0")["sources"])

    def test_smallest_of_three_drives_line18(self):
        r = built_in_gains_tax(line16="100000.00", line17="80000.00", schedule_b_line8="90000.00", line19="0.00", line22="0.00")
        self.assertEqual(r["18"], Decimal("80000.00"))
        self.assertEqual(r["23"], Decimal("16800.00"))

    def test_deduction_and_credit_carryforward_reduce_tax(self):
        r = built_in_gains_tax(line16="100000.00", line17="100000.00", schedule_b_line8="100000.00",
                               line19="20000.00", line22="5000.00")
        self.assertEqual(r["20"], Decimal("80000.00"))
        self.assertEqual(r["23"], Decimal("11800.00"))

    def test_zero_when_deduction_exceeds_base(self):
        r = built_in_gains_tax(line16="10.00", line17="10.00", schedule_b_line8="10.00", line19="50.00", line22="0.00")
        self.assertEqual(r["23"], Decimal("0.00"))

    def test_blank_refused(self):
        with self.assertRaises(ValueError):
            built_in_gains_tax(line16=None, line17="1.00", schedule_b_line8="1.00", line19="0.00", line22="0.00")

    def test_missing_deduction_or_credit_carryforward_refused(self):
        with self.assertRaises(TypeError):
            built_in_gains_tax(line16="1", line17="1", schedule_b_line8="1", line19="0")

    def test_negative_credit_or_deduction_refused(self):
        for field in ("line19", "line22"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "zero or positive"):
                inputs = {"line16": "1", "line17": "1", "schedule_b_line8": "1",
                          "line19": "0", "line22": "0"}
                inputs[field] = "-1"
                built_in_gains_tax(**inputs)
