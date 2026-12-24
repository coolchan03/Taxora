"""Schedule M (Form 990) (taxora/form990_schedule_m.py). Synthetic values, hand-checked.
Source: f990sm--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form990_part8 import part8
from taxora.form990_schedule_m import schedule_m


def row(amount, count=1, method="Appraisal", checked=True, **kw):
    return {"checked": checked, "count": count, "amount": amount, "method": method, **kw}


def run(**kw):
    a = dict(rows={"9": row("40000.00", method="Sales price"), "5": row("12500.00", 300)},
             part8_line_1g="52500.00", line29=0, line30a=False, line30b_described=False,
             line31=True, line32a=False, line32b_described=False, line33_described=False,
             reviewed=True)
    a.update(kw)
    return schedule_m(**a)


class ScheduleMTests(unittest.TestCase):
    def test_total_ties_to_part_viii_line_1g(self):
        r = run()
        self.assertEqual(r["column_c_total"], D("52500.00"))
        # The same figure feeds Part VIII line 1g and can't exceed line 1h.
        z = {k: "0" for k in ("1a", "1b", "1c", "1d", "1e", "1f", "2a", "2b", "2c", "2d", "2e", "2f",
                              "3", "4", "5", "6d", "7d", "8c", "9c", "10c", "11a", "11b", "11c",
                              "11d")}
        cols = {c: dict(z) for c in "ABCD"}
        cols["A"]["1f"] = "60000.00"
        p8 = part8(columns=cols, line1g=str(r["column_c_total"]), reviewed=True)
        self.assertEqual(p8["line_1g"], D("52500.00"))

    def test_other_line_and_line_33(self):
        r = run(rows={"25": row("100.00", other="Mineral samples"),
                      "3": {"checked": True, "count": 0, "amount": "0"}},
                part8_line_1g="100.00", line33_described=True)
        self.assertEqual(r["rows"]["25"]["amount"], D("100.00"))
        with self.assertRaisesRegex(ValueError, "line 33"):
            run(rows={"3": {"checked": True, "count": 0, "amount": "0"}}, part8_line_1g="0")

    def test_yes_answers_need_part_ii(self):
        with self.assertRaisesRegex(ValueError, "30b"):
            run(line30a=True)
        with self.assertRaisesRegex(ValueError, "32b"):
            run(line32a=True)
        r = run(line30a=True, line30b_described=True, line32a=True, line32b_described=True)
        self.assertTrue(r["line30a"] and r["line32a"])

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 1g"):
            run(part8_line_1g="52500.01")
        with self.assertRaisesRegex(ValueError, "isn't checked"):
            run(rows={"9": row("1.00", checked=False)}, part8_line_1g="1.00")
        with self.assertRaisesRegex(ValueError, "method"):
            run(rows={"9": row("1.00", method="")}, part8_line_1g="1.00")
        with self.assertRaisesRegex(ValueError, "Other"):
            run(rows={"26": row("1.00")}, part8_line_1g="1.00")
        with self.assertRaisesRegex(ValueError, "no line"):
            run(rows={"30": row("1.00")}, part8_line_1g="1.00")
        with self.assertRaises(ValueError):
            run(line31=None)
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()
