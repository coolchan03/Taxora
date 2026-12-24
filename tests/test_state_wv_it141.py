"""Hand-checked tests for West Virginia 2025 Form IT-141 (taxora/state_wv_it141.py).

Sources (data/wv-2025-sources-sha256.json): it141.2025.pdf and it141.instructions.2025.pdf (rate schedule, page 7).
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_wv_it141 import compute_it141, tax


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IT141Tests(unittest.TestCase):
    def test_rate_schedule(self):
        # The printed bases follow from the rates: 10,000 x 2.22% = 222; + 15,000 x 2.96% = 666; + 15,000 x 3.33% =
        # 1,165.50; + 20,000 x 4.44% = 2,053.50; 100,000 -> 2,053.50 + 1,928 = 3,981.50 -> 3,982.
        self.assertEqual((tax(10000), tax(25000), tax(40000), tax(60000), tax(100000), tax(-1)),
                         (222, 666, 1166, 2054, 3982, 0))

    def test_resident(self):
        # Line 2 = federal exemption 600 added back; line 3 = 2,000 U.S. interest + 600 WV exemption;
        # line 4 = 48,000; tax 1,165.50 + 4.44% x 8,000 = 1,520.70 -> 1,521. One nonresident beneficiary
        # without an NRW-4: 10,000 x 4.82% = 482 (line 9); line 10 = 2,003; 1,000 estimated -> 1,003 due.
        r = compute_it141(federal_taxable_income="50000", schedule_b={"3": "600", "7": "2000"},
                          beneficiaries=[{"income": "10000"}, {"resident": True, "income": "5000"},
                                         {"nrw4": True, "income": "7000"}],
                          payments={"13": "1000"}, reviewed=True)
        self.assertEqual((r["2"], r["3"], r["4"], r["5"], r["8"], r["9"], r["10"], r["17"]),
                         (600, 2600, 48000, 1521, 10000, 482, 2003, 1003))

    def test_nonresident_schedule_nr(self):
        # Column I 45,000, column II 27,000 (60%); distribution 10,000 -> 6,000 in column II; exemption 600 both.
        # Line 23: 34,400 and 20,400; percentage 0.5930; tax on line 4 (34,400) = 666 + 3.33% x 9,400 = 979.02 -> 979;
        # x 0.5930 = 580.55 -> 581.
        r = compute_it141(residency="nonresident", federal_taxable_income="34400", schedule_b={"3": "600"},
                          schedule_nr={"1": (20000, 0), "5": (30000, 30000), "12": (5000, 3000), "18": (10000,),
                                       "21": (600,)}, reviewed=True)
        self.assertEqual((r["NR18_II"], r["NR23_I"], r["NR23_II"], r["NR26"], r["NR25"], r["5"]),
                         (6000, 34400, 20400, D("0.5930"), 979, 581))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(residency="nonresident"), dict(schedule_nr={"1": (1, 1)}),
                   dict(payments={"19": "5"}), dict(schedule_b={"6": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_it141(**dict(dict(federal_taxable_income="1000", reviewed=True), **kw))
