"""Hand-checked tests for California 2025 Form 541 (taxora/state_ca_541.py).

Sources (data/ca-2025-sources-sha256.json): 2025-541.pdf and 2025-541-booklet.html (2025 Tax Rate Schedule,
line 22 exemption credit, line 27 worksheet, Schedule G instructions and their worked example).
"""
import unittest

from taxora import release_scope
from taxora.state_ca_541 import compute_541, tax


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form541Tests(unittest.TestCase):
    def test_rate_schedule(self):
        # 11,079 x 1% = 110.79; 26,264 -> 110.79 + 2% x 15,185 = 414.49; 742,953 -> 72,219.84 (printed bases).
        self.assertEqual((tax(11079), tax(26264), tax(41452), tax(72724), tax(742953), tax(0)),
                         (111, 414, 1022, 3202, 72220, 0))

    def test_complex_trust(self):
        # 9 = 45,000; 16 = 3,000; 17 = 42,000. Schedule B: 6 = -10,000 (line 4 gain), 7 = 32,000; 15 = smaller of
        # 15,000 and 32,000. 20a = 27,000; tax 414.49 + 4% x 736 = 443.93 -> 444; less the $1 trust credit = 443.
        # 500 estimated paid -> 57 overpaid and refunded.
        r = compute_541(income={"1": "20000", "2": "15000", "4": "10000"}, deductions={"11": "1000", "12": "2000"},
                        schedule_b={"9": "15000"}, payments={"32": "500"}, reviewed=True)
        self.assertEqual((r["17"], r["B7"], r["18"], r["20a"], r["21a"], r["25"], r["28"], r["39"], r["43"], r["44"]),
                         (42000, 32000, 15000, 27000, 444, 443, 443, 57, 57, 0))

    def test_estate_behavioral_health_tax(self):
        # 20a 1,200,000: 72,219.84 + 12.3% x 457,047 = 128,436.62 -> 128,437; less $10 estate credit;
        # line 27 = 1% x 200,000 = 2,000; 28 = 130,427, all due.
        r = compute_541(entity="estate", income={"1": "1200000"}, reviewed=True)
        self.assertEqual((r["21a"], r["22"], r["27"], r["28"], r["38"], r["44"]),
                         (128437, 10, 2000, 130427, 130427, 130427))

    def test_final_distribution_and_charity(self):
        # Schedule A: 5,000 paid less 1,000 tax-exempt share = 4,000 (line 13). No credit on a final distribution.
        r = compute_541(income={"1": "30000"}, schedule_a={"1a": "5000", "2": "1000"}, final_distribution=True,
                        reviewed=True)
        self.assertEqual((r["13"], r["17"], r["20a"], r["22"], r["25"]), (4000, 26000, 26000, 0, 409))

    def test_schedule_g_booklet_example(self):
        # The booklet's example: $90,000 of non-California income, 1 of 3 trustees and 1 of 2 noncontingent
        # beneficiaries in California -> 30,000 + 30,000 = 60,000. Fees of 3,000 x 60,000 / 90,000 = 2,000.
        r = compute_541(schedule_g={"ca_trustees": 1, "trustees": 3, "ca_beneficiaries": 1, "beneficiaries": 2,
                                    "income": {"1": (0, 90000)}, "deductions": {"12": "3000"}}, reviewed=True)
        self.assertEqual((r["G1C"], r["G1D"], r["G1E"], r["G1F"], r["1"], r["12"], r["17"]),
                         (30000, 60000, 30000, 60000, 60000, 2000, 58000))

    def test_refusals(self):
        g = {"ca_trustees": 2, "trustees": 2, "ca_beneficiaries": 0, "beneficiaries": 1}
        for kw in (dict(reviewed=False), dict(special="qsf"), dict(entity="corp"), dict(schedule_g=g, income=None),
                   dict(payments={"40": "5"}), dict(income={"9": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_541(**dict(dict(income={"1": "1000"}, reviewed=True), **kw))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Schedule541DTests(unittest.TestCase):
    def test_gain_and_loss_limit(self):
        from taxora.state_ca_541 import schedule_d
        # 12,000 - 9,000 = 3,000 and 4,000 - 6,500 = -2,500; plus 700 distributions; less a 1,000 carryover: 200 gain.
        r = schedule_d(sales=[("12000", "9000"), ("4000", "6500")], distributions="700", carryover="1000",
                       beneficiaries_share="50")
        self.assertEqual((r["1f"], r["5"], r["8"], r["9b"], r["10"], r["to_541_line_4"]), (500, 1200, 200, 150, 0, 200))
        # A 7,000 net loss is limited to 3,000 on line 10 and Side 1 line 4.
        r = schedule_d(sales=[("1000", "8000")])
        self.assertEqual((r["9c"], r["10"], r["to_541_line_4"]), (-7000, 3000, -3000))
