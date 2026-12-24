"""Schedule D (Form 1065) 2025 (synthetic)."""
import unittest

from taxora.form1065_schedule_d import calculate, render_text
from taxora.individual_payroll import WorkpaperError, digest

ZERO = {k: "0" for k in ("4", "5", "6", "11", "12", "13", "14")}


def q(**kw):
    x = {"tax_year": 2025, "qof_disposed": False, "line_1a": None, "line_8a": None, "form_8949_boxes": [],
         "amounts": dict(ZERO), "short_term_route": "8", "long_term_route": "9a", "route_reason": None,
         "source_id": "src-sd", "reviewed": True}
    x.update(kw)
    return x


def run(x):
    return calculate(x, digest(x))


class ScheduleD1065(unittest.TestCase):
    def test_lines_and_schedule_k(self):
        m = run(q(line_1a={"proceeds": "1000.00", "cost": "1500.00", "adjustments": "0"},
                  line_8a={"proceeds": "9000.00", "cost": "4000.00", "adjustments": "0"},
                  form_8949_boxes=[{"box": "A", "proceeds": "300.00", "cost": "100.00", "adjustments": "0"},
                                   {"box": "G", "proceeds": "50.00", "cost": "80.00", "adjustments": "10.00"},
                                   {"box": "F", "proceeds": "0", "cost": "0", "adjustments": "-200.00"}],
                  amounts=dict(ZERO, **{"6": "-75.00", "13": "400.00", "14": "125.00"})))
        self.assertEqual(m["lines"]["1b"], {"d": "350.00", "e": "180.00", "g": "10.00", "h": "180.00"})
        self.assertEqual(m["lines"]["7"], "-395.00")   # -500 + 180 - 75
        self.assertEqual(m["lines"]["15"], "5325.00")  # 5000 - 200 + 400 + 125
        self.assertEqual(m["schedule_k"], {"8": "-395.00", "9a": "5325.00"})
        text = render_text(m)
        self.assertIn("with Box A or Box G checked  350.00 | 180.00 | 10.00 | 180.00", text)
        self.assertIn("Schedule K: line 8 -395.00; line 9a 5325.00", text)

    def test_refusals(self):
        bad = [q(line_1a={"proceeds": "1.00", "cost": "1.00", "adjustments": "5.00"}),
               q(form_8949_boxes=[{"box": "M", "proceeds": "1", "cost": "1", "adjustments": "0"}]),
               q(form_8949_boxes=[{"box": "A", "proceeds": "1", "cost": "1", "adjustments": "0"}] * 2),
               q(qof_disposed=True),
               q(amounts=dict(ZERO, **{"14": "-1.00"})),
               q(amounts=dict(ZERO, **{"4": "-1.00"})),
               q(short_term_route="11"),
               q(long_term_route="9b"),
               q(route_reason="because")]
        for x in bad:
            with self.assertRaises(WorkpaperError):
                run(x)

    def test_tax_year_2024(self):
        # 2024 Schedule D (Form 1065): same lines, Form 8949 boxes A-F only (G-L are new for 2025).
        m = run(q(tax_year=2024, form_8949_boxes=[{"box": "A", "proceeds": "300.00", "cost": "100.00",
                                                   "adjustments": "0"}]))
        self.assertEqual(m["lines"]["7"], "200.00")
        text = render_text(m)
        self.assertIn("Schedule D (Form 1065) 2024", text)
        self.assertIn("with Box A checked  300.00", text)
        self.assertNotIn("1099-DA", text)
        with self.assertRaisesRegex(WorkpaperError, "boxes G through L"):
            run(q(tax_year=2024, form_8949_boxes=[{"box": "G", "proceeds": "1", "cost": "1", "adjustments": "0"}]))
        with self.assertRaises(WorkpaperError):
            run(q(tax_year=2023))

    def test_line_11_route_with_reason(self):
        m = run(q(short_term_route="11", long_term_route="11", route_reason="Reviewed: section 1045 rollover",
                  amounts=dict(ZERO, **{"5": "100.00", "12": "50.00"})))
        self.assertEqual(m["schedule_k"], {"11 short-term capital gain (loss)": "100.00",
                                           "11 long-term capital gain (loss)": "50.00"})



class Collectibles(unittest.TestCase):
    # 2025 i1065 line 9b: the collectibles part of Schedule D line 15, plus look-through gain
    # on the sale of a partnership interest (Regulations 1.1(h)-1).
    def base(self, **c):
        coll = {"transactions": [{"box": "D", "description": "Gold coins", "proceeds": "3000.00",
                                  "cost": "1200.00", "adjustments": "0"},
                                 {"box": "F", "description": "Painting", "proceeds": "500.00",
                                  "cost": "800.00", "adjustments": "0"}],
                "line_8a": "0", "line_13": "150.00", "line_14": "40.00", "lookthrough_gain": "60.00"}
        coll.update(c)
        return q(form_8949_boxes=[{"box": "D", "proceeds": "10000.00", "cost": "4000.00", "adjustments": "0"},
                                  {"box": "F", "proceeds": "500.00", "cost": "800.00", "adjustments": "0"}],
                 amounts=dict(ZERO, **{"13": "400.00", "14": "125.00"}), collectibles=coll)

    def test_line_9b_from_the_listed_collectibles(self):
        m = run(self.base())
        # 1,800.00 gain on the coins - 300.00 loss on the painting + 150.00 + 40.00 + 60.00.
        self.assertEqual(m["collectibles"]["line_9b"], "1750.00")
        self.assertEqual(m["collectibles"]["parts"]["transactions"], "1500.00")
        self.assertEqual(m["lines"]["15"], "6225.00")   # 6000 - 300 + 400 + 125
        self.assertTrue(any("1.1(h)-1(e)" in r for r in m["review"]))
        self.assertIsNone(run(q())["collectibles"])

    def test_collectibles_must_sit_inside_their_lines(self):
        bad = (self.base(transactions=[{"box": "A", "description": "Coin", "proceeds": "1", "cost": "0",
                                        "adjustments": "0"}]),                       # short-term box
               self.base(transactions=[{"box": "D", "description": "Coin", "proceeds": "10000.01", "cost": "0",
                                        "adjustments": "0"}]),                       # more than box D
               self.base(transactions=[{"box": "E", "description": "Coin", "proceeds": "1", "cost": "0",
                                        "adjustments": "0"}]),                       # box E not entered
               self.base(transactions=[{"box": "D", "description": " ", "proceeds": "1", "cost": "0",
                                        "adjustments": "0"}]),
               self.base(line_13="400.01"), self.base(line_13="-1.00"), self.base(line_14="125.01"),
               self.base(line_8a="1.00"), self.base(lookthrough_gain="-1.00"))
        for x in bad:
            with self.subTest(x=x["collectibles"]), self.assertRaises(WorkpaperError):
                run(x)


if __name__ == "__main__":
    unittest.main()
