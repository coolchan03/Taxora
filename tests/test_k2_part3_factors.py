"""Schedule K-2 (Form 1065) 2025 Part III Sections 1, 2, 3 and 5 with K-3 shares.
Synthetic values, checked by hand. Source: f1065sk2--2025.pdf pages 5-8; i1065sk23 2025."""
import unittest
from decimal import Decimal as D

from taxora.individual_payroll import WorkpaperError
from taxora.k2_part3_factors import (section1, section2, section3, section5, schedules_k3)

Z2 = {k: "0" for k in ("1", "2", "3", "4", "5", "6b", "6c", "6d", "7", "8")}
Z3 = {k: "0" for k in ("1", "2", "3", "4")}
Z5 = {c: "0" for c in "abcdefg"}


def row(sic, **kw):
    cols = {c: "0" for c in "abcdef"}
    cols.update(kw)
    return {"sic": sic, "columns": cols}


def s2(**cols):
    columns = {c: dict(Z2) for c in "abcdef"}
    for c, vals in cols.items():
        columns[c].update(vals)
    return columns


def s3(**cols):
    columns = {c: dict(Z3) for c in "abcde"}
    for c, vals in cols.items():
        columns[c].update(vals)
    return columns


class Section1Tests(unittest.TestCase):
    def test_hand_case_and_part2_tie(self):
        # Receipts: 3571 a 500,000 c 100,000; 7372 a 50,000 -> total 650,000.
        # R&E in US: 3571 a 40,000 d 10,000; outside: 3571 b 5,000 -> line 2 = 55,000.
        r = section1(gross_receipts=[row("3571", a="500000.00", c="100000.00"),
                                     row("7372", a="50000.00")],
                     rd_us=[row("3571", a="40000.00", d="10000.00")],
                     rd_foreign=[row("3571", b="5000.00")], part2_line32_total="55000.00",
                     reviewed=True)
        self.assertEqual(r["line1_by_column"]["a"], D("550000.00"))
        self.assertEqual(r["line1_by_column"]["g"], D("650000.00"))
        self.assertEqual(r["line2A_by_column"]["d"], D("10000.00"))
        self.assertEqual(r["line2A_by_column"]["g"], D("50000.00"))
        self.assertEqual(r["line2B_by_column"]["g"], D("5000.00"))
        self.assertEqual(r["line2_total"], D("55000.00"))

    def test_refusals(self):
        ok = dict(gross_receipts=[], rd_us=[], rd_foreign=[], part2_line32_total="0",
                  reviewed=True)
        with self.assertRaisesRegex(WorkpaperError, "line 32"):
            section1(**{**ok, "rd_us": [row("3571", a="1.00")]})
        with self.assertRaisesRegex(WorkpaperError, "four digits"):
            section1(**{**ok, "gross_receipts": [row("35")]})
        with self.assertRaisesRegex(WorkpaperError, "twice"):
            section1(**{**ok, "gross_receipts": [row("3571"), row("3571")]})
        with self.assertRaisesRegex(WorkpaperError, "at most 3"):
            section1(**{**ok, "rd_us": [row(str(1000 + i)) for i in range(4)]})
        with self.assertRaisesRegex(WorkpaperError, "at most 6"):
            section1(**{**ok, "gross_receipts": [row(str(1000 + i)) for i in range(7)]})
        with self.assertRaises(WorkpaperError):
            section1(**{**ok, "gross_receipts": [{"sic": "3571", "columns": {"a": "0"}}]})
        with self.assertRaises(WorkpaperError):
            section1(**{**ok, "rd_us": [row("3571", a="-1.00")]})
        with self.assertRaisesRegex(WorkpaperError, "reviewed"):
            section1(**{**ok, "reviewed": False})


class Section2Tests(unittest.TestCase):
    def test_6a_and_totals(self):
        r = section2(columns=s2(a={"1": "1000.00", "2": "200.00", "3": "300.00", "4": "100.00",
                                   "5": "50.00", "6b": "400.00"}), reviewed=True)
        self.assertEqual(r["columns"]["a"]["6a"], D("750.00"))
        self.assertEqual(r["columns"]["g"]["6a"], D("750.00"))
        self.assertEqual(r["total"]["6a"], D("750.00"))
        self.assertEqual(r["columns"]["g"]["1"], D("1000.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "6b"):
            section2(columns=s2(a={"1": "100.00", "6b": "101.00"}), reviewed=True)
        with self.assertRaisesRegex(WorkpaperError, "6a"):
            section2(columns=s2(a={"3": "10.00"}), reviewed=True)
        cols = s2()
        del cols["a"]["7"]
        with self.assertRaisesRegex(WorkpaperError, "7"):
            section2(columns=cols, reviewed=True)
        cols = s2()
        del cols["f"]
        with self.assertRaisesRegex(WorkpaperError, "columns"):
            section2(columns=cols, reviewed=True)
        with self.assertRaises(WorkpaperError):
            section2(columns=s2(b={"1": "-1.00"}), reviewed=True)
        with self.assertRaises(WorkpaperError):
            section2(columns=s2(), reviewed=False)


class Section3Tests(unittest.TestCase):
    def test_total_column(self):
        r = section3(columns=s3(a={"1": "1000.00"}, c={"1": "250.00"}), reviewed=True)
        self.assertEqual(r["columns"]["f"]["1"], D("1250.00"))
        self.assertEqual(r["total"]["1"], D("1250.00"))

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            section3(columns=s3(b={"2": "-1.00"}), reviewed=True)
        cols = {c: dict(Z3) for c in "abcd"}
        with self.assertRaisesRegex(WorkpaperError, "columns"):
            section3(columns=cols, reviewed=True)
        with self.assertRaises(WorkpaperError):
            section3(columns=s3(), reviewed=False)


class Section5Tests(unittest.TestCase):
    def test_totals(self):
        r = section5(positive={**Z5, "a": "1000.00", "d": "250.00", "g": "50.00"},
                     negative={**Z5, "b": "300.00"}, reviewed=True)
        self.assertEqual(r["1"]["h"], D("1300.00"))
        self.assertEqual(r["2"]["h"], D("300.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "reserved"):
            section5(positive=Z5, negative=Z5, reserved_3="1.00", reviewed=True)
        with self.assertRaises(WorkpaperError):
            section5(positive={**Z5, "a": "-1.00"}, negative=Z5, reviewed=True)
        with self.assertRaisesRegex(WorkpaperError, "columns"):
            section5(positive={"a": "0"}, negative=Z5, reviewed=True)
        with self.assertRaises(WorkpaperError):
            section5(positive=Z5, negative=Z5, reviewed=False)


class K3ShareTests(unittest.TestCase):
    def shares(self):
        return {"A": {"numerator": 1, "denominator": 3}, "B": {"numerator": 2, "denominator": 3}}

    def config(self):
        return {"reviewed": True,
                "gross_receipts": [row("3571", a="100.00", c="0.01")],
                "rd_us": [row("3571", a="40.00")], "rd_foreign": [],
                "part2_line32_total": "40.00",
                "section2": s2(a={"1": "100.00", "6b": "0.01"}, b={"1": "50.00"}),
                "section3": s3(a={"1": "100.00"}, d={"2": "0.01"}),
                "section5": {"positive": {**Z5, "a": "100.00"}, "negative": Z5}}

    def test_partner_shares_add_to_k2(self):
        r = schedules_k3(self.config(), self.shares())
        k2, k3 = r["k2"], r["k3"]
        # 100.00 split one-third/two-thirds: A gets 33.33, B gets 66.67; the extra cent goes to B.
        self.assertEqual(k3["A"]["section1"]["line1_by_column"]["a"], D("33.33"))
        self.assertEqual(k3["B"]["section1"]["line1_by_column"]["a"], D("66.67"))
        for key in ("line1_by_column", "line2A_by_column", "line2B_by_column"):
            for c in "abcdefg":
                self.assertEqual(k3["A"]["section1"][key][c] + k3["B"]["section1"][key][c],
                                 k2["section1"][key][c])
        self.assertEqual(k3["A"]["section2"]["columns"]["a"]["1"], D("33.33"))
        self.assertEqual(k3["B"]["section2"]["columns"]["a"]["1"], D("66.67"))
        for c in "abcdefg":
            for line in ("1", "2", "3", "4", "5", "6a", "6b", "6c", "6d", "7", "8"):
                self.assertEqual(k3["A"]["section2"]["columns"][c][line]
                                 + k3["B"]["section2"]["columns"][c][line],
                                 k2["section2"]["columns"][c][line])
        for c in "abcdef":
            for line in "1234":
                self.assertEqual(k3["A"]["section3"]["columns"][c][line]
                                 + k3["B"]["section3"]["columns"][c][line],
                                 k2["section3"]["columns"][c][line])
        for line in "12":
            for c in "abcdefgh":
                self.assertEqual(k3["A"]["section5"][line][c] + k3["B"]["section5"][line][c],
                                 k2["section5"][line][c])
        # Line 6a recomputed from each partner's split inputs and tied to K-2.
        self.assertEqual(k3["A"]["section2"]["total"]["6a"] + k3["B"]["section2"]["total"]["6a"],
                         k2["section2"]["total"]["6a"])

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "reviewed"):
            schedules_k3({**self.config(), "reviewed": False}, self.shares())
        with self.assertRaises(WorkpaperError):
            schedules_k3({"reviewed": True}, self.shares())
        with self.assertRaisesRegex(WorkpaperError, "unknown"):
            schedules_k3({**self.config(), "extra": 1}, self.shares())
        with self.assertRaises(WorkpaperError):
            schedules_k3({"reviewed": True, "gross_receipts": []}, self.shares())
        with self.assertRaises(WorkpaperError):
            schedules_k3(self.config(), {"A": {"numerator": 1, "denominator": 0}})
        with self.assertRaises(WorkpaperError):
            schedules_k3(self.config(), {"A": {"numerator": 1, "denominator": 2}})


if __name__ == "__main__":
    unittest.main()
