"""Hand-checked tests for Minnesota 2025 Form M2 (taxora/state_mn_m2.py).

Sources (data/mn-2025-sources-sha256.json): m2-25.pdf and m2-inst-25.pdf (2025 Tax Table rows quoted below, the schedule
for $90,000 and over, Allocation of Adjustments).
"""
import unittest

from taxora import release_scope
from taxora.state_mn_m2 import compute_m2, tax


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class M2Tests(unittest.TestCase):
    def test_tax_table_rows_and_schedule(self):
        # Printed rows: 0-20 -> 0; 20-100 -> 3; 6,200-6,300 -> 334; 13,000-13,100 -> 698; 89,900-90,000 -> 5,771.
        # Schedule: 100,000 -> 6,086.88 + 7.85% x 5,410 = 6,511.57 -> 6,512; 200,000 -> 11,630.16 + 9.85% x 34,795
        # = 15,057.47 -> 15,057.
        self.assertEqual((tax(10), tax(50), tax(6250), tax(13000), tax(89999), tax(100000), tax(200000), tax(-5)),
                         (0, 3, 334, 698, 5771, 6512, 15057, 0))

    def test_trust_with_allocation(self):
        # Additions 1,000 and subtractions 2,000 shared 40% / 60% by DNI (20,000 / 30,000): the fiduciary keeps 600 and
        # 1,200. 5 = 30,600; 9 = 29,400; table row 29,400-29,500 -> 1,273.84 + 6.8% x 5,640 = 1,657.36 -> 1,657.
        # Estimated payments 2,000 -> 343 overpaid; 43 to 2026, 300 refunded.
        r = compute_m2(federal_taxable_income="30000", additions={"44": "1000"}, subtractions={"59": "2000"},
                       beneficiary_dni=["20000"], fiduciary_dni="30000", lines={"29": "2000", "41": "43"},
                       reviewed=True)
        self.assertEqual((r["76E_add_1"], r["76E_sub_1"], r["4"], r["6"], r["9"], r["10"], r["40"], r["42"]),
                         (400, 800, 600, 1200, 29400, 1657, 343, 300))

    def test_retained_income_and_amount_due(self):
        # No DNI: the fiduciary takes all the adjustments. 9 = 5,000 + 300 = 5,300 -> row 5,300-5,400: 5,350 x 5.35%
        # = 286.23 -> 286; credit 50; 236 tax plus 10 penalty, nothing paid -> 246 due.
        r = compute_m2(federal_taxable_income="5000", additions={"45": "300"}, lines={"16": "50", "36": "10"},
                       reviewed=True)
        self.assertEqual((r["4"], r["9"], r["10"], r["26"], r["35"], r["39"]), (300, 5300, 286, 236, 236, 246))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(beneficiary_dni=["-1"]), dict(lines={"41": "1"}),
                   dict(additions={"54": "1"}), dict(lines={"15": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_m2(**dict(dict(federal_taxable_income="1000", reviewed=True), **kw))
