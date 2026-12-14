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

    def test_line_11_route_with_reason(self):
        m = run(q(short_term_route="11", long_term_route="11", route_reason="Reviewed: section 1045 rollover",
                  amounts=dict(ZERO, **{"5": "100.00", "12": "50.00"})))
        self.assertEqual(m["schedule_k"], {"11 short-term capital gain (loss)": "100.00",
                                           "11 long-term capital gain (loss)": "50.00"})


if __name__ == "__main__":
    unittest.main()
