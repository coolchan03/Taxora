"""Hand-checked tests for Idaho 2025 Form 66 (taxora/state_id_66.py).

Source (data/id-2025-sources-sha256.json): EFO00036, the 2025 Form 66 and its instructions (Schedule A line 17
rounding, line 9 exemption, line 17 PBF tax, the Fiduciary Tax Computation Schedule: 5.3% over $4,811).
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_id_66 import compute_form66, tax


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form66Tests(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual((tax(4811), tax(5811), tax(-1)), (0, 53, 0))

    def test_resident_trust_with_other_state_credit(self):
        # Schedule A: 40,000 less 2,000 exempt U.S. interest = 38,000 in both columns; 100%; 3,000 deductions;
        # line 4 = 35,000. 7 = 25,000 after a 10,000 distribution; exemption 100; 10 = 24,900;
        # 11 = 5.3% x 20,089 = 1,064.72 -> 1,065. Other state: 4,000 / 40,000 = 0.1000 -> 106.50 -> 107, limited to
        # 90 paid. 14 = 975; PBF 10; 23 = 985; 1,200 paid -> 215 overpaid, 15 applied to 2026, 200 refunded.
        r = compute_form66(schedule_a={"1": "30000", "3": "10000"}, federal_total_income="40000",
                           columns={"12": ("2000", "2000")}, federal_deductions="3000", federal_exemption="100",
                           lines={"5": "10000", "24": "1200", "35_apply": "15"},
                           other_state={"2b": "40000", "2c": "4000", "2f": "90"}, reviewed=True)
        self.assertEqual((r["A17"], r["4"], r["10"], r["11"], r["B2e"], r["13"], r["14"], r["17"], r["23"],
                          r["34"], r["35_refund"]),
                         (D("1.0000"), 35000, 24900, 1065, 107, 90, 975, 10, 985, 215, 200))

    def test_nonresident_composite(self):
        # 20,000 Idaho of 50,000 federal: 0.4000; deductions 5,000 x 0.4 = 2,000; line 4 = 18,000; exemption 300 x 0.4
        # = 120; 10 = 17,880; 11 = 5.3% x 13,069 = 692.66 -> 693. Composite: 8,000 x 5.3% = 424; PBF for the trust and
        # two nonresident beneficiaries = 30. 23 = 1,147, all due.
        r = compute_form66(residency="nonresident", schedule_a={"4": "20000"}, federal_total_income="50000",
                           federal_deductions="5000", federal_exemption="300", composite_beneficiaries=2,
                           lines={"15": "8000"}, reviewed=True)
        self.assertEqual((r["A17"], r["A18"], r["4"], r["9"], r["10"], r["11"], r["16"], r["17"], r["23"], r["33"]),
                         (D("0.4000"), 2000, 18000, 120, 17880, 693, 424, 30, 1147, 1147))

    def test_percentage_rules(self):
        # Line 15 column A negative and column B positive: 100%.
        r = compute_form66(schedule_a={"2": "1000"}, federal_total_income="-500", reviewed=True)
        self.assertEqual(r["A17"], 1)

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(special="qft"), dict(residency="nonresident", other_state={"2b": "1"}),
                   dict(lines={"35_apply": "1"}), dict(columns={"15": (1, 1)}), dict(composite_beneficiaries=-1)):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_form66(**dict(dict(federal_total_income="1000", reviewed=True), **kw))
