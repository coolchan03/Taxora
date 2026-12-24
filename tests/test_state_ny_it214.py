"""Hand-checked tests for New York Form IT-214 (2025), taxora/state_ny_it214.py, from the pinned form and IT-214-I."""
import unittest
from decimal import Decimal as D

from taxora import release_scope

YES = dict(full_year_resident=True, same_residence_six_months=True, property_over_85000=False,
           claimed_as_dependent=False, exempt_residence=False, reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IT214(unittest.TestCase):
    def test_renter_65(self):
        # FAGI 8,000: Table 1 rate 0.050, line 10 400. Rent 4,800 with heat: 85% = 4,080; 340 a month;
        # 25% = 1,020 > 400, so Table A for 7,001-9,000: $260.
        from taxora.state_ny_it214 import compute_it214
        r = compute_it214(federal_agi="8000", age_65_or_older=True, rent_paid="4800",
                          rent_includes="heat_or_heat_and_gas", months_rented=12, **YES)
        self.assertEqual((r["9"], r["10"], r["12"], r["13"], r["14"], r["18"], r["20"]),
                         (D("0.050"), D("400"), D("4080"), D("340"), D("1020"), D("1020"), D("260")))

    def test_owner_under_65_and_stops(self):
        # FAGI 12,500: rate 0.060, line 10 750. Taxes 700 + 80 assessments = 780 > 750: Table B 9,001-14,000 $60.
        from taxora.state_ny_it214 import compute_it214
        r = compute_it214(federal_agi="12500", property_taxes="700", special_assessments="80", **YES)
        self.assertEqual((r["10"], r["17"], r["18"], r["20"]), (D("750"), D("780"), D("780"), D("60")))
        r = compute_it214(federal_agi="12500", property_taxes="750", **YES)
        self.assertEqual((r["20"], r["no_credit"]), (D("0"), ["line 19 not less than line 18"]))
        r = compute_it214(federal_agi="18001", property_taxes="5000", **YES)
        self.assertEqual(r["20"], D("0"))
        r = compute_it214(federal_agi="5000", rent_paid="6000", months_rented=12, **YES)   # 500 a month
        self.assertEqual((r["13"], r["20"]), (D("500"), D("0")))
        r = compute_it214(federal_agi="-300", property_taxes="10", **dict(YES, exempt_residence=True))
        self.assertEqual((r["8"], r["20"]), (D("0"), D("0")))
        with self.assertRaisesRegex(ValueError, "nursing home"):
            compute_it214(federal_agi="5000", nursing_home=True, **YES)

    def test_it201_line_67(self):
        from taxora.state_ny_it201 import compute_it201
        r = compute_it201(filing_status="single", federal_agi="8000", reviewed=True,
                          it214={"same_residence_six_months": True, "property_over_85000": False,
                                 "exempt_residence": False, "age_65_or_older": True, "rent_paid": "4800",
                                 "rent_includes": "heat_or_heat_and_gas", "months_rented": 12})
        self.assertEqual((r["67"], r["it214"]["20"]), (D("260"), D("260")))
        with self.assertRaisesRegex(ValueError, "Form IT-214"):
            compute_it201(filing_status="single", federal_agi="8000", reviewed=True, refundable_credits="5",
                          it214={"same_residence_six_months": True, "property_over_85000": False,
                                 "exempt_residence": False})


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WithIT209(unittest.TestCase):
    def test_both_refundable_forms(self):
        from taxora.state_ny_it201 import compute_it201
        it214 = {"same_residence_six_months": True, "property_over_85000": False, "exempt_residence": False,
                 "property_taxes": "900"}
        plain = compute_it201(filing_status="single", federal_agi="5000", reviewed=True, it214=it214)
        self.assertEqual(plain["67"], D("75"))     # 5,000 x 0.040 = 200 < 900: Table B up to 5,000
        r = compute_it201(filing_status="single", federal_agi="5000", reviewed=True, it214=it214,
                          it209={"earned_income": "5000"})
        self.assertEqual(r["67"], D("75"))
        self.assertEqual(r["63-68"], plain["63-68"] + sum((r.get(k, 0) for k in ("65", "66")), D("0")))
