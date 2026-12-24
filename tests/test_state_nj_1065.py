"""Hand-checked tests for New Jersey 2025 NJ-1065 and NJ-CBT-1065 (taxora/state_nj_1065.py).

Sources (data/nj-2025-sources-sha256.json): 1065part-2025.pdf (NJ-1065, Partners Directory, NJK-1,
Schedules A, O, B and NJ-NR-A), 1065i-2025.pdf, schedl-2025.pdf (Schedule L), cbt1065-2025.pdf.
"""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_nj_1065 import compute_nj1065, compute_njcbt1065

BASE = dict(income={"1": 100000, "4": 20000, "5": 5000}, receipts={"1": 600000, "7": 1000000},
            partners=[{"code": "RI", "percent": 50, "guaranteed": 20000}, {"code": "NR", "percent": 30},
                      {"code": "FC", "percent": 20}],
            fee_partners={"1a": 1, "1c": 2}, reviewed=True)


def run(**kw):
    return compute_nj1065(**dict(BASE, **kw))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NJ1065Tests(unittest.TestCase):
    def test_three_partners(self):
        # Line 12 = 100,000 + 20,000 + 5,000 = 125,000; 15a = line 4 = 20,000; 16 = 105,000 = 19a.
        # NJ-NR-A line 8 = 600,000 / 1,000,000 = 0.600000; 19b = 63,000; 22 = 105,000, 22b = 63,000.
        # 23c = 20,000, column B 12,000. NJK-1s: 50% / 30% / 20% of line 22.
        # NR: column H = 18,900, I = 6.37% = 1,203.93 -> 1,204. FC: H = 12,600, J = 9% = 1,134.
        # Fee: 1a 150, 1c 2 x 150 x 0.600000 = 180, 1d 330, installment 50% = 165, line 6 495.
        r = run()
        self.assertEqual((r["12"], r["16"], r["19b"], r["22"], r["22b"], r["23cb"]),
                         (125000, 105000, 63000, 105000, 63000, 12000))
        self.assertEqual(r["r8"], D("0.600000"))
        k1 = r["schedule_k1"]
        self.assertEqual((k1["1a"], k1["1b"], k1["2a"], k1["2b"], k1["4a"], k1["4b"], k1["p1"]),
                         (52500, 31500, 20000, 12000, 72500, 43500, 0))
        self.assertEqual((r["schedule_k1_2"]["p1"], r["d2h"], r["schedule_k1_3"]["p1"], r["d3h"]),
                         (1204, 18900, 1134, 12600))
        self.assertEqual((r["25"], r["26"], r["f1c"], r["f1d"], r["f2"], r["f6"]),
                         (1204, 1134, 180, 330, 165, 495))
        # NJ-CBT-1065: line 4 = 1,204 + 1,134 = 2,338; 2,000 estimated (line 9) leaves 338 due.
        c = compute_njcbt1065(all_income="125000", noncorporate_tax=str(r["25"]),
                              corporate_tax=str(r["26"]), payments={"9": "2000"}, reviewed=True)
        self.assertEqual((c["4"], c["6"], c["11"], c["12"]), (2338, 2338, 338, 0))

    def test_complete_liquidation(self):
        # Schedule L: 10,000 of line 8 from the liquidation; D = 10,000, E = 6,000 (x 0.600000);
        # the front line 8 is column F = A - B; line 24 = 10,000 and 6,000. The NR partner's
        # column H = 30% of (63,000 + 6,000) = 20,700 -> 6.37% = 1,318.59 -> 1,319.
        r = run(income={"1": 100000, "4": 20000, "5": 5000, "8": 10000}, liquidation={"8": {"b": 10000}})
        self.assertEqual((r["8"], r["24"], r["24b"]), (0, 10000, 6000))
        self.assertEqual((r["d2h"], r["schedule_k1_2"]["p1"]), (20700, 1319))

    def test_hedge_fund_and_listed(self):
        # i1065: no column H for NR, NT, NE partners when the partnership meets hedge fund status
        # or is an investment club; none for anyone when it is a qualified investment partnership
        # or listed on a U.S. national stock exchange.
        r = run(partnership_type="hedge fund")
        self.assertEqual((r["25"], r["26"]), (0, 1134))
        r = run(partnership_type="qualified investment or listed")
        self.assertEqual((r["25"], r["26"]), (0, 0))

    def test_filing_fee(self):
        self.assertEqual(run(final_return=True)["f2"], 0)        # final return: no installment
        self.assertNotIn("f1d", run(partnership_type="investment club"))
        two = run(partners=[{"code": "RI", "percent": 50, "guaranteed": 20000}, {"code": "NR", "percent": 50}],
                  fee_partners={"1a": 1, "1c": 1})
        self.assertNotIn("f1d", two)                              # not more than two owners

    def test_sheltered_workshop_credit(self):
        # Schedule B column D: lesser of 20% of wages or $1,000: 3,000 -> 600; 10,000 -> 1,000.
        r = run(workshop_wages=("3000", "10000"))
        self.assertEqual(r["w8"], 1600)
        self.assertEqual(r["schedule_k1"]["p3"], 800)

    def test_refusals(self):
        for kw in (dict(reviewed=False),
                   dict(partners=[{"code": "RI", "percent": 60}, {"code": "NR", "percent": 30}]),
                   dict(partners=[{"code": "XX", "percent": 100}]),
                   dict(tiered=[{"tax": "0", "credit": "500"}], credit_applied_to="partners")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                run(**kw)

    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaises(Exception):
                run()
