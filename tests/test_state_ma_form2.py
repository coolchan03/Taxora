"""Hand-checked tests for Massachusetts 2025 Form 2 (taxora/state_ma_form2.py).

Sources (data/ma-2025-sources-sha256.json): 2025 Form 2, its instructions (tax table rows quoted below, the line 30
worksheet) and 2025 Schedule 4% Surtax ($1,083,150 threshold).
"""
import unittest

from taxora import release_scope
from taxora.state_ma_form2 import compute_form2


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form2Tests(unittest.TestCase):
    def test_trust_all_parts(self):
        # 13 = 3,000 bank interest; Part A 10,000 less 4,000 distributed = 6,000; 21 = 9,000 -> printed row
        # 8,950-9,000 = 449. Part A gains 2,000 x 8.5% = 170. Part C 20,000 less 5,000 distributed = 15,000 x 5% = 750.
        # 41 = 1,369; 1,500 estimated -> 131 overpaid, refunded.
        r = compute_form2(lines={"5": "3000", "14": "10000", "17": "4000", "23": "2000", "31": "20000", "34": "5000",
                                 "52": "1500"}, reviewed=True)
        self.assertEqual((r["13"], r["20"], r["21"], r["22"], r["30"], r["37"], r["38"], r["41"], r["58"], r["60"]),
                         (3000, 6000, 9000, 449, 170, 15000, 750, 1369, 131, 131))

    def test_table_rows(self):
        # Printed rows: $9-50 -> 1; 100-150 -> 6; under $10 -> 0; above $24,000, 5%.
        got = [compute_form2(lines={"5": v}, reviewed=True)["22"] for v in ("30", "130", "5", "25000")]
        self.assertEqual(got, [1, 6, 0, 1250])

    def test_surtax_and_collectibles(self):
        # Part C 1,200,000: 5% = 60,000; surtax 4% x (1,200,000 - 1,083,150) = 4,674.
        r = compute_form2(lines={"31": "1200000"}, reviewed=True)
        self.assertEqual((r["38"], r["41b"], r["41"], r["61"]), (60000, 4674, 64674, 64674))
        # Line 30 worksheet: 4,000 of 10,000 at 12% = 480, 6,000 at 8.5% = 510 -> 990.
        r = compute_form2(lines={"23": "10000"}, part_a_12_percent_net="4000", reviewed=True)
        self.assertEqual(r["30"], 990)

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(optional_rate=True), dict(part_a_12_percent_net="1"),
                   dict(lines={"42": "1", "45": "2"}), dict(lines={"59": "1"}), dict(lines={"7": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_form2(**dict(dict(reviewed=True), **kw))
