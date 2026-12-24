"""Hand-checked tests for Oklahoma 2025 Form 513-NR (taxora/state_ok_513nr.py).

Source (data/ok-2025-sources-sha256.json): 513-NR-Pkt-2025.pdf, with its Trusts and Estates Income Tax Table (all 1,612
printed $50 rows were read and equal `state_ok_fiduciary.fiduciary_tax`; rows quoted below).
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form513NRTests(unittest.TestCase):
    def test_apportioned_tax_and_refund(self):
        from taxora.state_ok_513nr import compute_513nr
        # Interest 60,000 (not Oklahoma) and Oklahoma rents 40,000: 19 = 40,000, 19a = 100,000, 20 = 40%. Fees 5,000 and
        # exemption 100: 24 = 5,100; 26 = 94,900; 27 = 3,660 + 4.75% x 13,900 = 4,320.25 -> 4,320; 29 = 40% = 1,728.
        # Withholding 2,000: 39 = 272; 72 to 2026; 41 = 200.
        r = compute_513nr(columns={"1": {"a": "60000"}, "5": {"a": "40000", "b": "40000"}},
                          lines={"21": "5000", "23": "100", "34": "2000", "40": "72"}, reviewed=True)
        self.assertEqual((r["12a"], r["19"], r["19a"], r["20"], r["24"], r["26"], r["27"], r["29"]),
                         (100000, 40000, 100000, D("0.4000"), 5100, 94900, 4320, 1728))
        self.assertEqual((r["38"], r["39"], r["41"], r["42"], r["45"]), (2000, 272, 200, 0, 0))

    def test_table_and_percentage_rounding(self):
        from taxora.state_ok_513nr import compute_513nr
        # 19 = 16,667 of 19a = 50,000: 0.33334 -> 33.33%. 26 = 50,000: table row 50,000-50,050 = 2,188;
        # 29 = 2,188 x 0.3333 = 729.26 -> 729; credits 29; 31 = 700; underpayment interest 10 -> 45 = 710.
        r = compute_513nr(columns={"2": {"a": "50000", "b": "16667"}}, lines={"30": "29", "43": "10"}, reviewed=True)
        self.assertEqual((r["20"], r["27"], r["29"], r["31"], r["42"], r["45"]), (D("0.3333"), 2188, 729, 700, 700, 710))

    def test_refusals(self):
        from taxora.state_ok_513nr import compute_513nr
        for kw in (dict(columns={"14": {"a": "5"}}), dict(lines={"30": "5"}), dict(columns={"9": {"a": "1"}}),
                   dict(special_trust=True), dict(lines={"39": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_513nr(reviewed=True, **kw)
        # Oklahoma subtractions only in column B: the net operating loss on line 14.
        r = compute_513nr(columns={"5": {"a": "10000", "b": "10000"}, "14": {"b": "4000"}}, reviewed=True)
        self.assertEqual((r["19"], r["19a"], r["20"]), (6000, 10000, D("0.6000")))
