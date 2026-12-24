"""Schedule K-3 (Form 1065) Part XIII deemed sale items for a foreign transferor (synthetic, hand-checked;
2025 i1065s23 pages 44-45)."""
from decimal import Decimal as D
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k3_part13 import build


def asset(name, s751, share, eci, coll="0.00", u1250="0.00"):
    return {"name": name, "section_751": s751, "share": share, "eci_share": eci, "collectible": coll,
            "unrecaptured_1250": u1250}


ASSETS = [asset("Receivables", True, "4000.00", "3000.00"),
          asset("Building", False, "25000.00", "25000.00", u1250="6000.00"),
          asset("Foreign stock", False, "-2000.00", "0.00")]


class PartXIII(unittest.TestCase):
    def test_lines(self):
        r = build(transfer_date="2025-08-01", percent="25", interest_type="capital", corporate_transferor=False,
                  subject_to_864c8=True, assets=ASSETS)
        l = r["lines"]
        self.assertEqual((l["1"], l["2"], l["3"], l["5"]), (D("4000.00"), D("3000.00"), D("25000.00"), D("6000.00")))
        self.assertIsNone(l["7"])

    def test_refusals(self):
        base = dict(transfer_date="2025-08-01", percent="25", interest_type="capital", corporate_transferor=False,
                    subject_to_864c8=True, assets=ASSETS)
        for change in ({"corporate_transferor": True}, {"units": 10}, {"section_897g": "100.00"},
                       {"assets": [asset("Land", False, "100.00", "200.00")]}):
            with self.assertRaises(WorkpaperError):
                build(**dict(base, **change))

    def test_line7_without_864c8(self):
        r = build(transfer_date="2025-08-01", units=0, interest_type="other", corporate_transferor=True,
                  subject_to_864c8=False, assets=[], section_897g="12500.00")
        self.assertEqual(r["lines"]["7"], D("12500.00"))
        self.assertEqual(r["lines"]["1"], D("0.00"))


if __name__ == "__main__":
    unittest.main()
