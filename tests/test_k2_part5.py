"""Schedule K-2 (Form 1065) Part V and the partners' Schedule K-3 Part V shares (synthetic)."""
import unittest
from decimal import Decimal as D

from taxora.individual_payroll import WorkpaperError
from taxora.k2_part5 import build, schedules_k3


def row(**kw):
    r = dict(name="Foreign Co", id="98-1234567", date="20250630", currency="EUR",
             e="10000.00", f="8000.00", g="1.25", j_qualified=True)
    r.update(kw)
    return r


class K2Part5Tests(unittest.TestCase):
    def test_columns_h_and_i_and_totals(self):
        # Row A: 10,000 x 1.25 = 12,500; 8,000 x 1.25 = 10,000
        # Row B: 500 x 0.0071 = 3.55 both columns
        r = build([row(), row(name="Other Co", id="REF-2", date="20251231", currency="GBP",
                              e="500.00", f="500.00", g="0.0071", j_qualified=False)], reviewed=True)
        self.assertEqual([(x["row"], x["name"], x["h"], x["i"]) for x in r["rows"]],
                         [("A", "Foreign Co", D("12500.00"), D("10000.00")),
                          ("B", "Other Co", D("3.55"), D("3.55"))])
        self.assertEqual((r["total_h"], r["total_i"], r["column_k"]), (D("12503.55"), D("10003.55"), D("0.00")))

    def test_half_up_rounding(self):
        r = build([row(e="1.00", f="1.00", g="0.005")], reviewed=True)
        self.assertEqual((r["rows"][0]["h"], r["rows"][0]["i"]), (D("0.01"), D("0.01")))

    def test_refusals(self):
        bad_rows = [
            row(date="2025-06-30"), row(date="20250230"), row(currency="eur"), row(currency="EURO"),
            row(id="FOREIGNUS"), row(id="APPLIED FOR"), row(id=""), row(name="  "),
            row(e="-1.00"), row(f="-1.00"), row(f="10000.01"), row(g="0"), row(g="1.123456789"),
            row(j_qualified=None), {**row(), "extra": "x"},
        ]
        for bad in bad_rows:
            with self.subTest(bad=bad), self.assertRaises(WorkpaperError):
                build([bad], reviewed=True)
        with self.assertRaises(WorkpaperError):
            build([], reviewed=True)
        with self.assertRaises(WorkpaperError):
            build([row()] * 16, reviewed=True)
        with self.assertRaises(WorkpaperError):
            build([row()], reviewed=False)


class K3Part5ShareTests(unittest.TestCase):
    def test_shares_add_to_k2_and_split_qualified_and_ordinary(self):
        third = {"numerator": 1, "denominator": 3}
        rows = [row(), row(name="Other Co", id="REF-2", e="500.00", f="500.00", g="1.00", j_qualified=False)]
        out = schedules_k3(rows, {"A": third, "B": third, "C": third}, reviewed=True,
                           pfic_as_to_partner={"A": False, "B": False, "C": False})
        k2 = out["k2"]
        self.assertEqual(sum(p["total_h"] for p in out["k3"].values()), k2["total_h"])
        self.assertEqual(sum(p["total_i"] for p in out["k3"].values()), k2["total_i"])
        # Row A i = 10,000 (qualified) and row B i = 500 (ordinary).
        self.assertEqual([out["k3"][p]["qualified_dividends"] for p in "ABC"],
                         [D("3333.34"), D("3333.33"), D("3333.33")])
        self.assertEqual([out["k3"][p]["ordinary_dividends"] for p in "ABC"],
                         [D("166.67"), D("166.67"), D("166.66")])
        self.assertEqual([out["k3"][p]["total_i"] for p in "ABC"],
                         [D("3500.01"), D("3500.00"), D("3499.99")])

    def test_pfic_as_to_partner_moves_qualified_amount_to_ordinary(self):
        half = {"numerator": 1, "denominator": 2}
        out = schedules_k3([row()], {"A": half, "B": half}, reviewed=True,
                           pfic_as_to_partner={"A": True, "B": False})
        self.assertEqual((out["k3"]["A"]["qualified_dividends"], out["k3"]["A"]["ordinary_dividends"]),
                         (D("0.00"), D("5000.00")))
        self.assertEqual((out["k3"]["B"]["qualified_dividends"], out["k3"]["B"]["ordinary_dividends"]),
                         (D("5000.00"), D("0.00")))
        self.assertFalse(out["k3"]["A"]["rows"][0]["treated_as_qualified"])
        self.assertTrue(out["k3"]["B"]["rows"][0]["treated_as_qualified"])

    def test_share_refusals(self):
        half = {"numerator": 1, "denominator": 2}
        with self.assertRaises(WorkpaperError):
            schedules_k3([row()], {"A": half, "B": half}, reviewed=True, pfic_as_to_partner={"A": False})
        with self.assertRaises(WorkpaperError):
            schedules_k3([row()], {"A": half, "B": half}, reviewed=True,
                         pfic_as_to_partner={"A": False, "B": "no"})
        with self.assertRaises(WorkpaperError):
            schedules_k3([row()], {"A": half, "B": {"numerator": 1, "denominator": 3}}, reviewed=True,
                         pfic_as_to_partner={"A": False, "B": False})


if __name__ == "__main__":
    unittest.main()
