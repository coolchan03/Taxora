"""Hand-checked tests for North Dakota 2025 Form 38 (taxora/state_nd_38.py).

Sources (data/nd-2025-sources-sha256.json): 28707-form-38-2025.pdf (rate schedule, Schedules BI and CR) and the 2025
fiduciary income tax instructions (line 4b worksheet, line 4c, the $5 rule).
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_nd_38 import compute_form38, tax


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form38Tests(unittest.TestCase):
    def test_rate_schedule(self):
        # 5,000: 1.95% x 1,750 = 34.13 -> 34; 11,650 -> 163.80 -> 164; 20,000: 163.80 + 2.5% x 8,350 = 372.55 -> 373.
        self.assertEqual((tax(3250), tax(5000), tax(11650), tax(20000), tax(-10)), (0, 34, 164, 373, 0))

    def test_resident_with_credit_and_withholding(self):
        # 4b: smaller of 10,000 and 8,000 x 40% = 3,200; 4c: 5,000 x 40% = 2,000; 4e = 6,200 with 1,000 U.S. interest;
        # 5 = 33,800; tax 163.80 + 2.5% x 22,150 = 717.55 -> 718. Schedule CR: 3,000 / 30,000 = 0.1000 -> 71.80 -> 72,
        # less than 100 paid. 4 = 646; withholding for a nonresident beneficiary 4,000 x 2.5% = 100; 7 = 746;
        # 800 paid -> 54 refunded.
        r = compute_form38(federal_taxable_income="40000", lines={"4a": "1000", "9": "800"},
                           ltcg={"d18a": "10000", "d19": "8000"}, qualified_dividends="5000",
                           part2_a={"1": "20000", "4": "10000"}, schedule_cr={"2": "3000", "6": "100"},
                           beneficiaries=[{"nd_share": "4000", "method": "withholding"},
                                          {"nd_share": "9000", "method": "pwa"}], reviewed=True)
        self.assertEqual((r["T4b"], r["T4c"], r["T5"], r["1"], r["CR3"], r["2"], r["4"], r["5"], r["7"], r["13"]),
                         (3200, 2000, 33800, 718, D("0.1000"), 72, 646, 100, 746, 54))

    def test_nonresident_ratio_and_five_dollar_rule(self):
        # 5 = 20,000, tax 373. Part 2: 11A = 25,000 - 5,000 = 20,000; 11B = 15,000 - 3,000 = 12,000; 7c = 0.6000;
        # 8 = 223.80 -> 224. 221 paid -> 3 due, under $5 -> 0. Composite tax for a beneficiary: 1,000 x 2.5% = 25.
        r = compute_form38(residency="nonresident", federal_taxable_income="20000",
                           part2_a={"1": "10000", "5": "15000", "10": "5000"}, part2_b={"5": "15000", "10": "3000"},
                           lines={"9": "246"}, beneficiaries=[{"nd_share": "1000", "method": "composite"}],
                           reviewed=True)
        self.assertEqual((r["P11A"], r["P11B"], r["P11C"], r["T7c"], r["1"], r["6"], r["7"], r["14"], r["11"]),
                         (20000, 12000, 8000, D("0.6000"), 224, 25, 249, 0, 0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(residency="nonresident"), dict(part2_b={"1": "1"}),
                   dict(residency="nonresident", part2_b={}, schedule_cr={"2": "1"}),
                   dict(lines={"12": "1"}), dict(beneficiaries=[{"nd_share": "1"}]), dict(lines={"5": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_form38(**dict(dict(federal_taxable_income="1000", reviewed=True), **kw))
