"""Schedule K-2/K-3 (Form 1065) Part IX, BEAT information (synthetic facts; 2025 i1065s23 pages 35-37)."""
from decimal import Decimal as D
from fractions import Fraction
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k2_part9 import build, worksheet_b

SHARES = {"C": Fraction(6, 10), "I": Fraction(3, 10), "R": Fraction(1, 10)}


def none(kind):
    return {"kind": kind, "section2": {}, "line17": "0.00", "worksheet_b": []}


def q(**over):
    out = {"section1": {"1": {"a": "1000000.00", "b": "200000.00"}, "2": {"a": "900000.00", "b": "0.00"},
                        "3": {"a": "800000.00", "b": "0.00"}, "4": {"a": "700000.00", "b": "0.00"},
                        "5": "50000.00"},
           "section2_a": {"9": "100000.00", "11": "40000.00"},
           "partners": {"C": {"kind": "corporation",
                              "section2": {"9": {"b": "30000.00", "c": "30000.00"},
                                           "11": {"b": "10000.00", "c": "8000.00"}},
                              "line17": "2000.00",
                              "worksheet_b": [{"benefit": "3000.00", "treaty_rate": "5"}]},
                        "I": none("individual"), "R": none("ric_reit")}}
    out.update(over)
    return out


class WorksheetB(unittest.TestCase):
    def test_round_d_to_four_places(self):
        # 5% / 30% = 0.1667 (rounded); 3,000 x 0.1667 = 500.10. 15% / 30% = 0.5000.
        r = worksheet_b([{"benefit": "3000.00", "treaty_rate": "5"}, {"benefit": "1000.00", "treaty_rate": "15"}])
        self.assertEqual([row["D"] for row in r["rows"]], [D("0.1667"), D("0.5000")])
        self.assertEqual(r["line18"], D("1000.10"))


class PartIX(unittest.TestCase):
    def test_k2_and_k3(self):
        r = build(q(), SHARES)
        self.assertEqual(r["k2"]["section1"]["1"]["c"], D("800000.00"))
        # line 19 = (30,000 + 8,000) - (2,000 + 500.10)
        self.assertEqual(r["k2"]["19"], D("35499.90"))
        c = r["k3"]["C"]
        self.assertEqual((c["section1"]["1"]["a"], c["section1"]["1"]["b"], c["section1"]["1"]["c"]),
                         (D("600000.00"), D("120000.00"), D("480000.00")))
        self.assertEqual(c["section2"]["9"]["a"], D("60000.00"))
        self.assertEqual(c["19"], D("35499.90"))
        self.assertEqual(set(r["k3"]["R"]), {"section1"})       # RICs and REITs: Section 1 only
        self.assertEqual(r["no_part_ix"], ["I"])                 # no K-3 Part IX for an individual

    def test_refusals(self):
        bad = q()
        bad["partners"]["I"] = dict(none("small_partner"), line17="1.00")
        with self.assertRaisesRegex(WorkpaperError, "small partner"):
            build(bad, SHARES)
        bad = q()
        bad["section1"]["1"] = {"a": "1.00", "b": "2.00"}
        with self.assertRaisesRegex(WorkpaperError, "more than the total"):
            build(bad, SHARES)
        with self.assertRaises(WorkpaperError):
            worksheet_b([{"benefit": "1.00", "treaty_rate": "30"}])


if __name__ == "__main__":
    unittest.main()


class WorksheetA(unittest.TestCase):
    def test_foreign_partner_line11_from_worksheet_a(self):
        # The foreign corporation F's Worksheet A: rows total (a) 12,000, (b) 5,000, (c) 4,000.
        shares = {"C": Fraction(6, 10), "F": Fraction(3, 10), "R": Fraction(1, 10)}
        ws = {"1": {"a": "7000.00", "b": "5000.00", "c": "4000.00"}, "2": {"a": "0.00", "b": "0.00", "c": "0.00"},
              "3": {"a": "5000.00", "b": "0.00", "c": "0.00"}}
        f = {"kind": "foreign_corporation", "section2": {}, "line17": "0.00", "worksheet_b": [], "worksheet_a": ws}
        base = q()
        base["partners"] = {"C": base["partners"]["C"], "F": f, "R": none("ric_reit")}
        r = build(base, shares)
        self.assertEqual(r["k3"]["F"]["section2"]["11"], {"a": D("12000.00"), "b": D("5000.00"), "c": D("4000.00")})
        self.assertEqual(r["k2"]["section2"]["11"]["c"], D("12000.00"))   # C's 8,000 + F's 4,000
        bad = dict(f, worksheet_a=dict(ws, **{"3": {"a": "1.00", "b": "2.00", "c": "0.00"}}))
        base["partners"]["F"] = bad
        with self.assertRaises(WorkpaperError):
            build(base, shares)
