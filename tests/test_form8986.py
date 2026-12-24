"""Form 8986 Part II dates and Part V columns (synthetic)."""
import unittest

from taxora.form8986 import statements
from taxora.individual_payroll import WorkpaperError, digest


def line(line, code, d, f, g):
    return {"line": line, "code": code, "as_reported": d, "approved_modification": f, "share_of_adjustment": g}


def request(**kw):
    q = {"push_out": "section_6226_election", "reviewed_year_end": "2022-12-31",
         "adjustment_year_begins": "2025-01-01", "adjustment_year_end": "2025-12-31",
         "final_determination_date": "2025-10-01", "furnished_date": "2025-11-20",
         "adjustments": [{"line": "1", "title": "Ordinary business income (loss)", "code": None,
                          "total_adjustment": "1000.00"},
                         {"line": "13", "title": "Other deductions", "code": "W", "total_adjustment": "-200.00"}],
         "partners": [{"partner_id": "A", "lines": [line("1", None, "5000.00", "100.00", "500.00"),
                                                     line("13", "W", "-300.00", "0.00", "-100.00")]},
                      {"partner_id": "B", "lines": [line("1", None, "5000.00", "0.00", "400.00"),
                                                     line("13", "W", "-300.00", "0.00", "-100.00")]}],
         "source_id": "ws-8986", "reviewed": True}
    q.update(kw)
    return q


def run(q):
    return statements(q, digest(q))


class Form8986Tests(unittest.TestCase):
    def test_columns_and_dates(self):
        out = run(request())
        self.assertEqual(out["part_ii"], {"D_reviewed_year_end": "2022-12-31", "E_adjustment_year_end": "2025-12-31",
                                          "F_extended_due_date": "2026-09-15", "G_date_furnished": "2025-11-20"})
        a = out["partners"][0]["part_v"]
        self.assertEqual(a[0], {"a_line": "1", "b_title": "Ordinary business income (loss)", "c_code": None,
                                "d_as_reported": "5000.00", "f_approved_modifications": "100.00",
                                "g_adjustment_net_of_modifications": "500.00", "h_as_corrected": "5500.00"})
        self.assertEqual(a[1]["h_as_corrected"], "-400.00")
        self.assertIn("2025-11-30", out["review"][0])

    def test_aar(self):
        out = run(request(push_out="aar", final_determination_date=None, furnished_date="2026-03-15"))
        self.assertIn("with the AAR", out["review"][0])
        with self.assertRaisesRegex(WorkpaperError, "no final determination"):
            run(request(push_out="aar"))

    def test_refusals(self):
        q = request()
        q["partners"][1]["lines"][0]["share_of_adjustment"] = "399.99"
        cases = [
            (q, "add up to 999.99"),
            (request(furnished_date="2025-12-01"), "within 60 days"),
            (request(reviewed_year_end="2017-12-31"), "after 2017"),
            (request(adjustment_year_end="2022-12-31", adjustment_year_begins="2022-01-01"), "after the reviewed"),
            (request(push_out="other"), "push_out"),
            (request(furnished_date="2022-06-30"), "after the reviewed year"),
            (request(partners=[]), "each reviewed-year partner"),
        ]
        for q, msg in cases:
            with self.subTest(msg=msg), self.assertRaisesRegex(WorkpaperError, msg):
                run(q)
        q = request()
        q["partners"][0]["lines"].append(line("2", None, "0.00", "0.00", "1.00"))
        with self.assertRaisesRegex(WorkpaperError, "no partnership adjustment"):
            run(q)
        q = request()
        q["partners"][1]["partner_id"] = "A"
        with self.assertRaisesRegex(WorkpaperError, "Duplicate"):
            run(q)



class Form8985Tests(unittest.TestCase):
    def test_totals(self):
        from taxora.form8986 import form8985
        out = form8985(run(request()))
        self.assertEqual(out["part_i"], {"C_number_of_forms_8986": 2, "D_summary": True, "E_batch": "1 of 1"})
        self.assertEqual(out["part_iv"][0], {"a": "1", "b": "Ordinary business income (loss)", "c": "NA",
                                             "d": "10000.00", "f": "100.00", "g": "900.00", "h": "10900.00"})
        self.assertEqual(out["part_iv"][1]["c"], "W")
        self.assertEqual(out["part_iv"][1]["h"], "-800.00")
        self.assertEqual(out["part_iv_totals"], {"f": "100.00", "g": "700.00", "h": "10100.00"})
        self.assertEqual(out["part_ii"]["F_extended_due_date"], "2026-09-15")
        with self.assertRaises(WorkpaperError):
            form8985({})


    def test_batches(self):
        from taxora.form8986 import form8985_batches
        out = form8985_batches(run(request()), [["A"], ["B"]])
        self.assertEqual([o["part_i"] for o in out],
                         [{"C_number_of_forms_8986": 1, "D_summary": True, "E_batch": "1 of 2"},
                          {"C_number_of_forms_8986": 1, "D_summary": False, "E_batch": "2 of 2"}])
        # Partner A's line 1: (d) 5,000, (g) 500, (h) 5,500; partner B's: 5,000, 400, 5,400.
        self.assertEqual([o["part_iv"][0]["h"] for o in out], ["5500.00", "5400.00"])
        with self.assertRaises(WorkpaperError):
            form8985_batches(run(request()), [["A"], ["A", "B"]])
        with self.assertRaises(WorkpaperError):
            form8985_batches(run(request()), [["A", "B"]])

    def test_aar_tracking_number(self):
        from taxora.form8986 import aar_tracking_number
        # Instructions for Form 8985: YYMM of item G, last four of the EIN, dash, 000001.
        self.assertEqual(aar_tracking_number(furnished_date="2025-11-20", ein="12-3456789"), "25116789-000001")
        self.assertEqual(aar_tracking_number(furnished_date="2025-11-20", ein="12-3456789", sequence=2),
                         "25116789-000002")
        with self.assertRaises(WorkpaperError):
            aar_tracking_number(furnished_date="2025-11-20", ein="123456789")


if __name__ == "__main__":
    unittest.main()
