"""Schedule K-2/K-3 (Form 1065) Part VIII, section 960 (2025 i1065s23 Part VIII, Example 15)."""
from decimal import Decimal as D
from fractions import Fraction
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k2_part8 import build, schedules_k3


def sheet(**over):
    # Example 15: CFC 1234, passive grouping (i): AA income 100u, all the partnership's, $20 of taxes.
    out = {"cfc_id": "1234", "category": "PAS", "grouping": "(i) 1.904-4(c)(3)(i) item", "functional_currency": "EUR",
           "rows": [{"line": "1a", "unit": "CFC", "country": "AA", "ii": "100.00", "iii": "100.00", "iv": "20.00"}]}
    out.update(over)
    return out


class PartVIII(unittest.TestCase):
    def test_example_15_grouping(self):
        r = build(sheet())
        self.assertEqual(r["5"], {"ii": D("100.00"), "iii": D("100.00"), "iv": D("20.00")})
        self.assertFalse(r["E_us_source"])

    def test_k3_splits_column_ii_only(self):
        r = schedules_k3(sheet(), {"P1": Fraction(1, 2), "P2": Fraction(1, 2)})
        p1 = r["k3"]["P1"]["rows"][0]
        self.assertEqual((p1["ii"], p1["iii"], p1["iv"]), (D("50.00"), D("100.00"), D("20.00")))

    def test_units_and_refusals(self):
        r = build(sheet(rows=[{"line": "1a", "unit": "CFC", "country": "AA", "ii": "60.00", "iii": "60.00", "iv": "5"},
                              {"line": "1a", "unit": "FDE", "country": "XX".replace("XX", "BB"), "ii": "40.00",
                               "iii": "40.00", "iv": "0.00"},
                              {"line": "2", "unit": None, "country": "US", "ii": "10.00", "iii": "10.00", "iv": "0"}]))
        self.assertEqual(r["line_totals"]["1a"]["ii"], D("100.00"))
        self.assertTrue(r["E_us_source"])
        self.assertTrue(any("Line D" in n for n in r["review"]))
        bad = [dict(sheet(), rows=[{"line": "2", "unit": "CFC", "country": "AA", "ii": "1", "iii": "1", "iv": "0"}]),
               dict(sheet(), rows=[{"line": "1a", "unit": None, "country": "AA", "ii": "1", "iii": "1", "iv": "0"}]),
               dict(sheet(), rows=[{"line": "1a", "unit": "U", "country": "OC", "ii": "1", "iii": "1", "iv": "0"}]),
               sheet(category="GEN"), sheet(cfc_id="FOREIGNUS"), sheet(functional_currency="euro")]
        for b in bad:
            with self.assertRaises(WorkpaperError):
                build(b)


if __name__ == "__main__":
    unittest.main()
