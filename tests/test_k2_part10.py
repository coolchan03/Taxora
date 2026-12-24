"""Schedule K-2/K-3 (Form 1065) Part X for foreign partners (synthetic facts; 2025 i1065s23 pages 38-41)."""
from decimal import Decimal as D
from fractions import Fraction
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k2_part10 import build, schedules_k3

Z = "0.00"


def row(section, line, desc=None, **cols):
    out = {"section": section, "line": line, "description": desc, **{c: Z for c in "abcdefg"}}
    out.update(cols)
    if "a" not in cols:
        out["a"] = f"{sum(D(out[c]) for c in 'bcdefg'):.2f}"
    return out


ITEMS = [row("1", "1", c="9000.00"),                              # ordinary business income, U.S. ECI
         row("1", "2", e="1200.00"),                              # U.S. rental real estate, not ECI
         row("1", "6", e="300.00", f="100.00"),                   # FDAP interest and portfolio interest
         row("2", "1", c="4000.00"),
         row("2", "3", e="500.00")]


class K2(unittest.TestCase):
    def test_lines_21_24_25(self):
        r = build(ITEMS)
        self.assertEqual(r["21"]["c"], D("9000.00"))
        self.assertEqual(r["21"]["a"], D("10600.00"))
        self.assertEqual(r["24"]["a"], D("4500.00"))
        self.assertEqual((r["25"]["c"], r["25"]["e"], r["25"]["a"]), (D("5000.00"), D("1000.00"), D("6100.00")))

    def test_example_18_oid_reconciliation(self):
        # Year 2: $50 interest in column (e) and ($50) in column (f); column (a) is their total.
        r = build([row("1", "6", e="50.00", f="-50.00")])
        self.assertEqual(r["21"]["a"], D("0.00"))
        self.assertTrue(any("reconciliation" in n for n in r["review"]))

    def test_refusals_and_flags(self):
        for bad in (row("1", "17", c="1.00"), row("2", "19", c="1.00"), row("1", "1", c="-1.00"),
                    row("1", "19", c="5.00"), row("1", "1", c="1.00", desc="text")):
            with self.assertRaises(WorkpaperError):
                build([bad])
        r = build([row("1", "1", a="100.00", c="90.00")])
        self.assertTrue(any("column (a)" in n for n in r["review"]))


class K3(unittest.TestCase):
    def test_foreign_partner_with_rental_ecie_election(self):
        shares = {"F": Fraction(1, 3), "U": Fraction(2, 3)}
        r = schedules_k3(ITEMS, shares, {"F": {"rental_ecie_election": True}})
        f = r["k3"]["F"]
        # F's third of line 2 rental (400) and line 3 expenses (166.67) move from (e) to (c).
        self.assertEqual((f["section1"]["2"]["c"], f["section1"]["2"]["e"]), (D("400.00"), D("0.00")))
        self.assertEqual(f["section2"]["3"]["c"], D("166.67"))
        self.assertEqual(f["25"]["c"], D("3000.00") + D("400.00") - D("1333.33") - D("166.67"))
        self.assertEqual(r["no_part_x"], ["U"])
        self.assertNotIn("U", r["k3"])

    def test_without_the_election_rental_stays_fdap(self):
        r = schedules_k3(ITEMS, {"F": Fraction(1, 2), "G": Fraction(1, 2)},
                         {"F": {"rental_ecie_election": False}, "G": {"rental_ecie_election": False}})
        self.assertEqual(r["k3"]["F"]["section1"]["2"]["e"], D("600.00"))
        self.assertEqual(r["k3"]["F"]["25"]["a"] + r["k3"]["G"]["25"]["a"], r["k2"]["25"]["a"])


if __name__ == "__main__":
    unittest.main()
