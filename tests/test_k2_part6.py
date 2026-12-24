"""Schedule K-2 (Form 1065) Part VI and the partners' Schedule K-3 Part VI shares (synthetic)."""
import unittest
from datetime import date
from decimal import Decimal as D

from taxora.individual_payroll import WorkpaperError
from taxora.k2_part6 import COLUMNS, build, schedules_k3


def cfc(name="Alpha Ltd", ident="98-0000001", **kw):
    cols = {c: "0.00" for c in COLUMNS}
    cols.update(kw)
    return {"name": name, "id": ident, "tax_year_end": "20251231", "columns": cols}


class K2Part6Tests(unittest.TestCase):
    def test_line_1_sums_all_columns(self):
        # A: subpart F 1,000, tested income 4,000, tested loss 300
        # B: subpart F 250, tested income 1,500, tested loss 200
        r = build(separate_category="GENERAL", us_source=False,
                  cfcs=[cfc(e="1000.00", g="4000.00", h="300.00"),
                        cfc("Beta Ltd", "98-0000002", e="250.00", g="1500.00", h="200.00")],
                  reviewed=True)
        t = r["line1_total"]
        self.assertEqual((t["e"], t["g"], t["h"], t["n"]),
                         (D("1250.00"), D("5500.00"), D("500.00"), D("0.00")))
        self.assertEqual([x["row"] for x in r["cfcs"]], ["A", "B"])
        self.assertEqual((r["separate_category"], r["us_source"]), ("GENERAL", False))

    def test_refusals(self):
        for kw in (dict(separate_category=""), dict(us_source=None), dict(reviewed=False)):
            with self.subTest(kw=kw), self.assertRaises(WorkpaperError):
                args = dict(separate_category="GENERAL", us_source=False, cfcs=[cfc()], reviewed=True)
                args.update(kw)
                build(**args)
        with self.assertRaisesRegex(WorkpaperError, "at most 11"):
            build(separate_category="GENERAL", us_source=False,
                  cfcs=[cfc(f"C{i}", str(i)) for i in range(12)], reviewed=True)
        with self.assertRaisesRegex(WorkpaperError, "listed twice"):
            build(separate_category="GENERAL", us_source=False, cfcs=[cfc(), cfc()], reviewed=True)
        with self.assertRaisesRegex(WorkpaperError, "negative"):
            build(separate_category="GENERAL", us_source=False, cfcs=[cfc(e="-1.00")], reviewed=True)
        with self.assertRaisesRegex(WorkpaperError, "columns"):
            bad = cfc()
            bad["columns"] = {"e": "0.00"}
            build(separate_category="GENERAL", us_source=False, cfcs=[bad], reviewed=True)
        with self.assertRaisesRegex(WorkpaperError, "YYYYMMDD"):
            build(separate_category="GENERAL", us_source=False,
                  cfcs=[{**cfc(), "tax_year_end": "2025-12-31"}], reviewed=True)
        with self.assertRaisesRegex(WorkpaperError, "reference ID"):
            build(separate_category="GENERAL", us_source=False,
                  cfcs=[{**cfc(), "id": "FOREIGNUS"}], reviewed=True)
        with self.assertRaisesRegex(WorkpaperError, "line a"):
            build(separate_category=" ", us_source=False, cfcs=[cfc()], reviewed=True)

    def test_date_object_accepted(self):
        r = build(separate_category="GENERAL", us_source=False,
                  cfcs=[{**cfc(), "tax_year_end": date(2025, 12, 31)}], reviewed=True)
        self.assertEqual(r["cfcs"][0]["tax_year_end"], date(2025, 12, 31))


class K3Part6ShareTests(unittest.TestCase):
    def test_shares_add_to_k2(self):
        third = {"numerator": 1, "denominator": 3}
        out = schedules_k3(separate_category="GENERAL", us_source=False,
                           cfcs=[cfc(e="1000.00", g="100.00")], shares={"A": third, "B": third, "C": third},
                           reviewed=True)
        k2, k3 = out["k2"], out["k3"]
        self.assertEqual(sum(k3[p]["line1_total"]["e"] for p in "ABC"), k2["line1_total"]["e"])
        self.assertEqual([k3[p]["line1_total"]["e"] for p in "ABC"],
                         [D("333.34"), D("333.33"), D("333.33")])
        self.assertEqual([k3[p]["cfcs"][0]["g"] for p in "ABC"],
                         [D("33.34"), D("33.33"), D("33.33")])
        self.assertEqual((k3["A"]["separate_category"], k3["A"]["us_source"]), ("GENERAL", False))


if __name__ == "__main__":
    unittest.main()
