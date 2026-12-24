"""Schedule G Parts II and III (taxora/form990_schedule_g.py), hand-checked."""
import unittest
from decimal import Decimal as D

from taxora.form990_schedule_g import part2, part3


def p2col(**kw):
    c = {"line" + k: "0" for k in ("1", "2", "4", "5", "6", "7", "8", "9")}
    c.update({"line" + k: v for k, v in kw.items()})
    return c


class GTests(unittest.TestCase):
    def test_part2(self):
        cols = {"a": p2col(**{"1": "100000", "2": "30000", "4": "5000", "6": "10000", "7": "8000"}),
                "b": p2col(**{"1": "20000", "2": "0", "9": "2000"}), "c": p2col(**{"1": "6000", "2": "1000"})}
        r = part2(columns=cols, reviewed=True)
        self.assertEqual(r["line3_total"], D("95000.00"))   # 70,000 + 20,000 + 5,000
        self.assertEqual(r["line10"], D("25000.00"))        # 5,000 + 10,000 + 8,000 + 2,000
        self.assertEqual(r["line11"], D("70000.00"))

    def test_part2_loss(self):
        cols = {"a": p2col(**{"1": "1000", "7": "5000"}), "b": p2col(), "c": p2col()}
        self.assertEqual(part2(columns=cols, reviewed=True)["line11"], D("-4000.00"))

    def test_part3(self):
        def c(**kw):
            d = {"line" + k: "0" for k in ("1", "2", "3", "4", "5")}
            d.update({"line" + k: v for k, v in kw.items()})
            return d
        cols = {"a": c(**{"1": "50000", "2": "30000", "4": "2000"}), "b": c(**{"1": "10000", "3": "500"}),
                "c": c(**{"1": "5000", "5": "300"})}
        r = part3(columns=cols, reviewed=True)
        self.assertEqual((r["line1_total"], r["line7"], r["line8"]), (D("65000.00"), D("32800.00"), D("32200.00")))

    def test_refusals(self):
        cols = {"a": p2col(**{"1": "100", "2": "200"}), "b": p2col(), "c": p2col()}
        with self.assertRaisesRegex(ValueError, "contributions"):
            part2(columns=cols, reviewed=True)
        with self.assertRaises(ValueError):
            part2(columns={"a": p2col(**{"1": "-1"}), "b": p2col(), "c": p2col()}, reviewed=True)
        missing = p2col()
        missing["line9"] = None
        with self.assertRaises(ValueError):
            part2(columns={"a": missing, "b": p2col(), "c": p2col()}, reviewed=True)
        with self.assertRaises(ValueError):
            part3(columns={}, reviewed=False)


if __name__ == "__main__":
    unittest.main()
