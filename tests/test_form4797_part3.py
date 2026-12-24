"""Form 4797 Part III and Part IV (synthetic)."""
import unittest

from taxora.form4797 import form4797
from taxora.form4797_part3 import calculate, render_text
from taxora.individual_payroll import WorkpaperError, digest


def prop(pid, section, detail, **kw):
    p = {"property_id": pid, "description": f"Synthetic {pid}", "date_acquired": "2020-03-01",
         "date_sold": "2025-06-30", "section": section, "casualty_or_theft": False,
         "line_20": "10000.00", "line_21": "8000.00", "line_22": "3000.00", "detail": detail}
    p.update(kw)
    return p


def q(props, filer="partnership", part_iv=()):
    x = {"tax_year": 2025, "filer": filer, "properties": list(props), "part_iv": list(part_iv),
         "source_id": "src-4797", "reviewed": True}
    return x


def run(x):
    return calculate(x, digest(x))


B1250 = {"straight_line": False, "residential_rental": False, "line_26a": "1000.00",
         "applicable_percentage": "100", "line_26d": "0"}


class Part3(unittest.TestCase):
    def test_1245_and_summary(self):
        m = run(q([prop("EQ", "1245", {}),
                   prop("TRUCK", "1245", {}, line_20="2500.00", line_21="6000.00", line_22="4000.00",
                        casualty_or_theft=True)]))
        eq = m["properties"][0]["lines"]
        self.assertEqual((eq["23"], eq["24"], eq["25b"]), ("5000.00", "5000.00", "3000.00"))
        self.assertEqual(m["properties"][1]["lines"]["25b"], "500.00")
        self.assertEqual(m["summary"], {"30": "5500.00", "31": "3500.00", "32": "2000.00"})
        self.assertEqual(m["form_4797_line_6"], "2000.00")
        self.assertEqual(m["form_4684_line_33"], "0.00")
        self.assertIn("Total gain. Subtract line 23 from line 20", render_text(m))

    def test_1250_and_section_291(self):
        m = run(q([prop("BLDG", "1250", B1250)]))
        b = m["properties"][0]["lines"]
        self.assertEqual((b["26b"], b["26c"], b["26f"], b["26g"]), ("1000.00", "4000.00", "0.00", "1000.00"))
        m = run(q([prop("BLDG", "1250", B1250)], filer="corporation"))
        # 20% of (smaller of gain 5,000 or depreciation 3,000, less 1,000) = 400
        self.assertEqual(m["properties"][0]["lines"]["26f"], "400.00")
        self.assertEqual(m["form_4797_line_13"], "1400.00")
        sl = dict(B1250, straight_line=True, line_26a="0")
        m = run(q([prop("BLDG", "1250", sl)], filer="corporation"))
        self.assertEqual(m["properties"][0]["lines"]["26g"], "600.00")
        res = dict(B1250, residential_rental=True, line_26d="500.00")
        self.assertIsNone(run(q([prop("APT", "1250", res)]))["properties"][0]["lines"]["26e"])

    def test_s_corp_section_291_with_c_corp_history(self):
        x = q([prop("BLDG", "1250", B1250)], filer="s_corporation")
        m = run(x)
        self.assertEqual(m["properties"][0]["lines"]["26f"], "0.00")
        self.assertTrue(any("section 291" in r for r in m["review"]))
        x["s_corp_c_corp_3_years"] = True
        m = run(x)
        self.assertEqual(m["properties"][0]["lines"]["26f"], "400.00")   # same 20% of (3,000 - 1,000)
        self.assertEqual(m["form_4797_line_13"], "1400.00")
        self.assertFalse(any("section 291" in r for r in m["review"]))
        with self.assertRaises(WorkpaperError):
            run(dict(q([prop("BLDG", "1250", B1250)], filer="individual"), s_corp_c_corp_3_years=True))
        with self.assertRaises(WorkpaperError):
            run(dict(x, s_corp_c_corp_3_years="yes"))

    def test_1252_years_and_part_iv(self):
        m = run(q([prop("FARM", "1252", {"line_27a": "1000.00"}, date_acquired="2019-07-01")], filer="individual"))
        self.assertEqual(m["properties"][0]["lines"]["27b"], "800.00")  # sold in the 6th year after acquisition: 80%
        m = run(q([prop("FARM", "1252", {"line_27a": "1000.00"}, date_acquired="2015-01-01")], filer="individual"))
        self.assertEqual(m["properties"][0]["lines"]["27c"], "0.00")
        m = run(q([], part_iv=[{"property_id": "CAR", "column": "section_280f_b_2", "line_33": "9000.00",
                                "line_34": "6500.00"}], filer="individual"))
        self.assertEqual(m["part_iv"][0]["35"], "2500.00")

    def test_refusals(self):
        for x in (q([prop("FARM", "1252", {"line_27a": "1.00"})]),
                  q([prop("NEW", "1245", {}, date_acquired="2024-12-01")]),
                  q([prop("LOSS", "1245", {}, line_20="1000.00")]),
                  q([prop("BAD", "1245", {}, line_22="9000.00")]),
                  q([prop("SL", "1250", dict(B1250, straight_line=True))]),
                  q([prop("A", "1254", {"line_28a": "1.00"}), prop("A", "1255", {"line_29a": "1.00"})]),
                  q([])):
            with self.assertRaises(WorkpaperError):
                run(x)

    def test_feeds_main_form(self):
        m = run(q([prop("BLDG", "1250", B1250)], filer="corporation"))
        f = form4797(part1=[], line6=m["form_4797_line_6"], line13=m["form_4797_line_13"])
        self.assertEqual(f["lines"]["6"], "3600.00")
        self.assertEqual(f["lines"]["7"], "3600.00")
        self.assertEqual(f["lines"]["17"], "1400.00")


if __name__ == "__main__":
    unittest.main()


class UnrecapturedSection1250(unittest.TestCase):
    def test_business_asset_amount(self):
        # Smaller of line 22 (3,000) or line 24 (5,000), less line 26g.
        self.assertEqual(run(q([prop("BLDG", "1250", B1250)]))["unrecaptured_1250_business_assets"], "2000.00")
        self.assertEqual(run(q([prop("BLDG", "1250", B1250)], filer="corporation"))
                         ["unrecaptured_1250_business_assets"], "1600.00")     # 26g includes 26f of 400
        self.assertEqual(run(q([prop("BLDG", "1250", B1250, casualty_or_theft=True),
                                prop("EQ", "1245", {})]))["unrecaptured_1250_business_assets"], "0.00")

    def test_form_1120s_line_8c_check(self):
        from decimal import Decimal
        from taxora.form1120s_return import check_line_8c
        m = run(q([prop("BLDG", "1250", B1250)], filer="s_corporation"))
        check_line_8c(Decimal("2500"), m)
        with self.assertRaisesRegex(WorkpaperError, "line 8c"):
            check_line_8c(Decimal("1999.99"), m)


class Form1065Line9c(unittest.TestCase):
    def test_check_and_workpaper_filer(self):
        from decimal import Decimal
        from taxora.form1065_return import build, check_line_9c
        m = run(q([prop("BLDG", "1250", B1250)]))
        check_line_9c(Decimal("2000.00"), m)
        with self.assertRaisesRegex(WorkpaperError, "9c"):
            check_line_9c(Decimal("0"), m)

        from test_form1065_return import return_input
        r = return_input()
        w = q([prop("BLDG", "1250", B1250)], filer="s_corporation")
        r["form4797_part3"] = {"workpaper": w, "digest": digest(w)}
        with self.assertRaisesRegex(WorkpaperError, "filer partnership"):
            build(r)
