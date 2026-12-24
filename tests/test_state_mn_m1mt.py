"""Hand-checked tests for Minnesota 2025 Schedule M1MT (taxora/state_mn_m1mt.py).

Source (data/mn-2025-sources-sha256.json): m1mt-25.pdf (exemptions $95,300 / $47,660 / $71,470, phase-out from
$150,000 / $75,000 / $112,500 at 25%, rate 6.75%).
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_mn_m1mt import compute_m1mt


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class M1MTTests(unittest.TestCase):
    def test_single_with_amt(self):
        # AGI 300,000 + 40,000 preferences + non-Minnesota bond interest 5,000 (6,000 on M1M less 1,000 in 6251 2g)
        # - 20,000 charitable = 325,000. Exemption 71,470 - 25% x (325,000 - 112,500) = 71,470 - 53,125 = 18,345;
        # 26 = 306,655; 27 = 6.75% = 20,699.21 -> 20,699; regular tax 19,000 -> AMT 1,699.
        r = compute_m1mt(filing_status="single", lines={"1": "300000", "2": "40000", "11": "20000"},
                         m1m_line1="6000", form6251_2g_non_mn="1000", m1_line10="19000", reviewed=True)
        self.assertEqual((r["5"], r["20"], r["24"], r["25"], r["26"], r["27"], r["29"]),
                         (5000, 325000, 53125, 18345, 306655, 20699, 1699))

    def test_joint_no_amt(self):
        # 120,000: under the 150,000 phase-out; 120,000 - 95,300 = 24,700 x 6.75% = 1,667.25 -> 1,667 < 5,000 tax.
        r = compute_m1mt(filing_status="mfj", lines={"1": "120000"}, m1_line10="5000", reviewed=True)
        self.assertEqual((r["25"], r["26"], r["27"], r["29"]), (95300, 24700, 1667, 0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(filing_status="x"), dict(lines={"5": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_m1mt(**dict(dict(filing_status="single", reviewed=True), **kw))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class M1MTCTests(unittest.TestCase):
    def test_credit_used_and_carried(self):
        from taxora.state_mn_m1mt import compute_m1mtc
        # 2024: AGI 250,000, charitable 10,000, line 25 exemption 20,000 -> 16 = 220,000; 17 = 14,850.
        # 2024 AMT 18,000, regular 15,000: 20 = 3,000, 21 = 3,150 -> 22 = 3,000; plus 500 carried -> 24 = 3,500.
        # 2025: M1MT 27 = 9,000, 28 = 11,000, no AMT; M1C credits 500: 25 = 10,500, 26 = 8,500, 27 = 2,000;
        # 28 = 2,000 used; 29 = 1,500 carried to 2026.
        r = compute_m1mtc(prior={"1": "250000", "8": "10000", "14": "20000", "18": "18000", "19": "15000", "23": "500"},
                          m1mt_2025={"27": D(9000), "28": D(11000), "29": D(0)}, m1c_1_16d="500", reviewed=True)
        self.assertEqual((r["16"], r["17"], r["22"], r["24"], r["25"], r["26"], r["27"], r["28"], r["29"]),
                         (220000, 14850, 3000, 3500, 10500, 8500, 2000, 2000, 1500))

    def test_amt_due_in_2025(self):
        from taxora.state_mn_m1mt import compute_m1mtc
        # 16 = 230,000; 17 = 15,525; 21 = 2,475 is smaller than 20 = 3,000. A nonresident at 40%: 22 = 990;
        # 2025 AMT is due, so all 990 carries forward.
        r = compute_m1mtc(prior={"1": "250000", "14": "20000", "18": "18000", "19": "15000"}, prior_nr_percent="0.4",
                          m1mt_2025={"27": D(20000), "28": D(15000), "29": D(5000)}, reviewed=True)
        self.assertEqual((r["21"], r["22"], r["24"], r["28"], r["29"]), (2475, 990, 990, 0, 990))
