import unittest
from decimal import Decimal as D

from taxora.bonus_depreciation import special_allowance_rate as sar


class EligibilityTests(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(sar(kind="macrs_tangible", acquired="after_jan19_2025", recovery_period=7)["rate"], D("1.00"))
        self.assertEqual(sar(kind="macrs_tangible", acquired="after_jan19_2025", recovery_period=7, elect_40_percent=True)["rate"], D("0.40"))
        self.assertEqual(sar(kind="macrs_tangible", acquired="after_jan19_2025", recovery_period=7, elect_40_percent=True,
                             long_production_or_aircraft=True)["rate"], D("0.60"))
        self.assertEqual(sar(kind="software", acquired="before_jan20_2025")["rate"], D("0.40"))
        self.assertEqual(sar(kind="reuse_recycling", acquired="before_jan20_2025")["rate"], D("0.50"))
        self.assertEqual(sar(kind="specified_plant", acquired="x", planted_or_grafted="after_jan19_2025")["rate"], D("1.00"))
        self.assertEqual(sar(kind="specified_plant", acquired="x", planted_or_grafted="jan1_to_jan19_2025", elect_40_percent=True)["rate"], D("0.40"))

    def test_zero_with_reasons(self):
        r = sar(kind="macrs_tangible", acquired="after_jan19_2025", recovery_period=27)
        self.assertEqual((r["rate"], r["reasons"]), (D("0.00"), ["recovery period above 20 years"]))
        r = sar(kind="macrs_tangible", acquired="after_jan19_2025", recovery_period=5, listed_business_use_percent="50", ads_required=True)
        self.assertEqual(r["rate"], D("0.00"))
        self.assertEqual(len(r["reasons"]), 2)
        self.assertEqual(sar(kind="macrs_tangible", acquired="after_jan19_2025", recovery_period=5, elected_out=True)["rate"], D("0.00"))
        self.assertEqual(sar(kind="specified_plant", acquired="x", planted_or_grafted="jan1_to_jan19_2025")["rate"], D("0.00"))
        self.assertEqual(sar(kind="sound_recording", acquired="after_jan19_2025")["rate"], D("0.00"))
        self.assertEqual(sar(kind="sound_recording", acquired="after_jan19_2025", sound_recording_commenced_after_jul4_2025=True)["rate"], D("1.00"))

    def test_refusals(self):
        for kw in (dict(kind="macrs_tangible", acquired="after_jan19_2025"),
                   dict(kind="macrs_tangible", acquired="2024", recovery_period=5),
                   dict(kind="mystery", acquired="after_jan19_2025"),
                   dict(kind="software", acquired="after_jan19_2025", listed_business_use_percent="101"),
                   dict(kind="software", acquired="after_jan19_2025", ads_required="no"),
                   dict(kind="specified_plant", acquired="x", planted_or_grafted="")):
            with self.assertRaises(ValueError, msg=kw):
                sar(**kw)


if __name__ == "__main__":
    unittest.main()
