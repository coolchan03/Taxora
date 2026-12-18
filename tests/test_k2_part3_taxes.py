"""Schedule K-2 Part III Section 4 foreign taxes and the partners' K-3 shares (synthetic facts).

Hand checks follow the 2025 Partnership Instructions for Schedules K-2 and K-3 (Form 1065)
(i1065s23--2025.pdf), pages 18-19: Example 12 (cash method, $1,000 to AA and $3,000 to YY,
type OTHR, general category foreign) and the "multiple types of tax for the same country" table.
"""
from decimal import Decimal as D
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k2_part3_taxes import build, schedules_k3

EXAMPLE_12 = {"method": "paid", "line1": [
    {"country": "YY", "type": "OTHR", "amounts": {"e_foreign": "3000.00"}},
    {"country": "AA", "type": "OTHR", "amounts": {"e_foreign": "1000.00"}}]}


class Line1(unittest.TestCase):
    def test_example_12(self):
        r = build(EXAMPLE_12)
        self.assertEqual(r["method"], "paid")
        self.assertEqual([(x["country"], x["type"], x["e_foreign"]) for x in r["line1"]["rows"]],
                         [("AA", "OTHR", D("1000.00")), ("YY", "OTHR", D("3000.00"))])
        self.assertEqual(r["line1"]["total"]["g"], D("4000.00"))

    def test_two_types_same_country_two_rows(self):
        r = build({"method": "accrued", "line1": [
            {"country": "AA", "type": "WHTD", "amounts": {"d_foreign": "150.00"}},
            {"country": "AA", "type": "OTH", "amounts": {"e_foreign": "75.00", "e_us": "25.00"}}]})
        self.assertEqual([x["type"] for x in r["line1"]["rows"]], ["OTH", "WHTD"])
        self.assertEqual(r["line1"]["rows"][0]["g"], D("100.00"))
        self.assertEqual(r["line1"]["total"]["g"], D("250.00"))

    def test_line1_not_reduced_by_line2(self):
        q = dict(EXAMPLE_12, line2={"C": {"e_foreign": "-200.00"}})
        r = build(q)
        self.assertEqual(r["line1"]["total"]["g"], D("4000.00"))
        self.assertEqual(r["line2"]["total"]["g"], D("-200.00"))


class Lines2And3(unittest.TestCase):
    def test_redetermination_and_aar(self):
        q = dict(EXAMPLE_12, line3=[
            {"country": "AA", "related_year": "2023", "date_paid": "2025-06-30", "contested": False,
             "aar_filed": False, "amounts": {"e_foreign": "-120.00"}},
            {"country": "YY", "related_year": "2024", "date_paid": "2025-07-15", "contested": False,
             "aar_filed": True, "amounts": {"e_foreign": "300.00"}}])
        r = build(q)
        self.assertEqual(len(r["line3"]["rows"]), 1)
        self.assertEqual(r["line3"]["total"]["g"], D("-120.00"))
        self.assertTrue(any("AAR" in n for n in r["review"]))

    def test_refusals(self):
        def bad(q, text, **kw):
            with self.assertRaisesRegex(WorkpaperError, text):
                build(q, **kw)
        bad(dict(EXAMPLE_12, method="both"), "one box")
        bad({"method": "paid", "line1": []}, "at least one row")
        bad(dict(EXAMPLE_12, line2={"B": {"e_foreign": "-1.00"}}), "B is reserved")
        bad(dict(EXAMPLE_12, line2={"A": {"e_foreign": "10.00"}}), "negative")
        bad({"method": "paid", "line1": [{"country": "OC", "type": "OTH", "amounts": {"e_us": "1.00"}}]}, "OC")
        bad({"method": "paid", "line1": [{"country": "AA", "type": "XYZ", "amounts": {"e_us": "1.00"}}]}, "type of tax")
        bad({"method": "paid", "line1": [{"country": "AA", "type": "OTH", "amounts": {"b_partner": "1.00"}}]},
            "amounts under")
        bad({"method": "paid", "line1": [{"country": "AA", "type": "OTH", "amounts": {"e_us": "-1.00"}}]},
            "negative")
        bad({"method": "paid", "line1": [{"country": "IR", "type": "OTH", "amounts": {"f": "5.00"}}]},
            "category code")
        bad({"method": "paid", "line1": EXAMPLE_12["line1"] * 2}, "twice")


class K3(unittest.TestCase):
    def test_shares(self):
        third = {"numerator": 1, "denominator": 3}
        r = schedules_k3(dict(EXAMPLE_12, line2={"G": {"e_foreign": "-100.00"}}),
                         {"A": third, "B": third, "C": third})
        self.assertEqual([r["k3"][p]["line1"]["total"]["g"] for p in "ABC"],
                         [D("1333.34"), D("1333.33"), D("1333.33")])
        self.assertEqual(sum(r["k3"][p]["line2"]["total"]["g"] for p in "ABC"), D("-100.00"))


if __name__ == "__main__":
    unittest.main()
