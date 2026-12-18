"""Form 990-T Parts I-III (taxora/form990t_core.py). Synthetic values, hand-checked.
Source: f990t--2025.pdf; i990t--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form990t_core import form990t, trust_tax

Z = {"1a": "0", "1b": "0", "1c": "0", "1d": "0"}
Z3 = {k: "0" for k in ("3a", "3b", "3c", "3d", "3e")}
ZP = {k: "0" for k in ("6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i", "6j", "6k")}


def run(**kw):
    a = dict(org_type="corporation", line1="50000.00", line4="0", line6="0", credits=Z,
             line3_amounts=Z3, payments=ZP, limits_applied=True, reviewed=True)
    a.update(kw)
    return form990t(**a)


class TrustTaxTests(unittest.TestCase):
    def test_brackets(self):
        self.assertEqual(trust_tax(D("3150")), D("315.00"))        # 10% x 3,150
        self.assertEqual(trust_tax(D("11450")), D("2307.00"))
        self.assertEqual(trust_tax(D("15650")), D("3777.00"))
        self.assertEqual(trust_tax(D("20000")), D("5386.50"))      # 3,777 + 37% x 4,350
        self.assertEqual(trust_tax(D("0")), D("0.00"))


class Form990TTests(unittest.TestCase):
    def test_corporation_hand_case(self):
        # 50,000 less contributions 4,000 = 46,000; NOL 6,000 -> 40,000; specific 1,000 -> 39,000;
        # tax 21% = 8,190. Credits 190 -> 8,000; payments 5,000 + 1,000 -> due 2,000.
        r = run(line4="4000.00", line6="6000.00", credits={**Z, "1a": "190.00"},
                payments={**ZP, "6b": "5000.00", "6c": "1000.00"})
        self.assertEqual((r["part1"]["5"], r["part1"]["7"], r["part1"]["11"]),
                         (D("46000.00"), D("40000.00"), D("39000.00")))
        self.assertEqual((r["part2"]["1_or_2"], r["part2"]["7"]), (D("8190.00"), D("8190.00")))
        self.assertEqual((r["part3"]["2"], r["part3"]["4"], r["part3"]["9"], r["part3"]["10"]),
                         (D("8000.00"), D("8000.00"), D("2000.00"), D("0.00")))

    def test_trust_199a_and_overpayment(self):
        # 20,000 - 1,000 - 500 (199A) = 18,500 -> tax 3,777 + 37% x 2,850 = 4,831.50.
        r = run(org_type="trust", line1="20000.00", line9_199a="500.00",
                payments={**ZP, "6a": "5000.00"})
        self.assertEqual((r["part1"]["11"], r["part2"]["7"]), (D("18500.00"), D("4831.50")))
        self.assertEqual((r["part3"]["9"], r["part3"]["10"]), (D("0.00"), D("168.50")))

    def test_specific_deduction_cannot_make_ubti_negative(self):
        r = run(line1="400.00")
        self.assertEqual((r["part1"]["11"], r["part2"]["7"]), (D("0.00"), D("0.00")))

    def test_proxy_tax_and_other_amounts_flow_through(self):
        r = run(line1="10000.00", proxy_tax="100.00", line3_amounts={**Z3, "3e": "50.00"})
        # 21% x 9,000 = 1,890; + 100 proxy = 1,990; 3f = 50 -> line 4 = 2,040.
        self.assertEqual((r["part2"]["7"], r["part3"]["3f"], r["part3"]["4"]),
                         (D("1990.00"), D("50.00"), D("2040.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "limits"):
            run(limits_applied=False)
        with self.assertRaisesRegex(ValueError, "line 4"):
            run(line4="50000.01")
        with self.assertRaisesRegex(ValueError, "line 6"):
            run(line6="50000.01")
        with self.assertRaisesRegex(ValueError, "trusts only"):
            run(line9_199a="1.00")
        with self.assertRaisesRegex(ValueError, "Schedule D"):
            run(org_type="trust", uses_schedule_d=True)
        with self.assertRaisesRegex(ValueError, "line 1e"):
            run(line1="1000.00", credits={**Z, "1a": "1.00"})
        with self.assertRaisesRegex(ValueError, "org_type"):
            run(org_type="llc")
        with self.assertRaises(ValueError):
            run(payments={"6a": "0"})
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()
