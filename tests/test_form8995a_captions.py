"""Form 8995-A threshold and phase-in amounts and line 30/35/36/40 meanings (checklist 4.7).
Source: references/federal/irs/2025/f8995a--2025.pdf page 2, lines 21 and 23:
threshold $197,300 ($394,600 if married filing jointly); phase-in range $50,000 ($100,000 if MFJ).
Line 40 = carryforward combined from lines 28 and 29, non-positive. Line 38 (cooperative DPAD) is not built."""
import unittest
from decimal import Decimal
from taxora.form8995a import _thresholds, Form8995AError


class Form8995ACaptions(unittest.TestCase):
    def test_threshold_and_phase_in_by_status(self):
        self.assertEqual(_thresholds("mfj"), (Decimal("394600"), Decimal("100000")))
        for s in ("single", "hoh", "mfs"):
            self.assertEqual(_thresholds(s), (Decimal("197300"), Decimal("50000")))

    def test_unsupported_status_refused(self):
        with self.assertRaises(Form8995AError):
            _thresholds("qss")


if __name__ == "__main__":
    unittest.main()
