"""Schedule K-2/K-3 (Form 1065) Part VII Section 2 PFIC amounts (synthetic; 2025 i1065s23 pages 28-30)."""
from decimal import Decimal as D
from fractions import Fraction
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k2_part7 import build, schedules_k3


def row(**over):
    out = {"pfic": "Example Fund Ltd", "ein": "REF-001", "c": "1200.00", "d": "300.00", "e": "50000.00",
           "f": "56000.00", "h": "0.00", "j": "0.00", "k": "0.00", "m": "20000.00", "n": "15000.00"}
    out.update(over)
    return out


class PartVII(unittest.TestCase):
    def test_column_o_is_m_less_n(self):
        self.assertEqual(build([row()])["rows"][0]["o"], D("5000.00"))

    def test_partner_share_with_a_743b_adjustment(self):
        # A's half: m 10,000, n 7,500 plus a 1,000 section 743(b) adjustment -> o 1,500.
        r = schedules_k3([row()], {"A": Fraction(1, 2), "B": Fraction(1, 2)}, {"A": {0: "1000.00"}})
        a, b = r["k3"]["A"][0], r["k3"]["B"][0]
        self.assertEqual((a["n"], a["o"]), (D("8500.00"), D("1500.00")))
        self.assertEqual((b["c"], b["o"]), (D("600.00"), D("2500.00")))

    def test_refusals(self):
        for bad in (row(e="-1.00"), row(m="0.00", n="10.00"), row(pfic="")):
            with self.assertRaises(WorkpaperError):
                build([bad])


if __name__ == "__main__":
    unittest.main()
