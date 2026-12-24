import unittest
from decimal import Decimal as D

from taxora.form8801_prior_year_minimum_tax import credit


def run(**kw):
    base = dict(status_2024="single", line1="0", line2="0", line3="0", line12="0", line14="0", line16="5000",
                line19="0", line20="0", line22="20000", line23="12000", reviewed=True)
    base.update(kw)
    return credit(**base)


class Form8801Tests(unittest.TestCase):
    def test_no_exclusion_items_uses_prior_deferral_credit(self):
        r = run()
        self.assertEqual(r["line15"], D("0.00"))
        self.assertEqual(r["line21"], D("5000.00"))
        self.assertEqual(r["line24"], D("8000.00"))
        self.assertEqual(r["line25"], D("5000.00"))
        self.assertEqual(r["line26"], D("0.00"))

    def test_limit_by_regular_tax_over_tentative_minimum(self):
        r = run(line22="14000", line23="12000")
        self.assertEqual(r["line24"], D("2000.00"))
        self.assertEqual(r["line25"], D("2000.00"))
        self.assertEqual(r["line26"], D("3000.00"))

    def test_exclusion_items_reduce_credit(self):
        # line 4 = 100,000; single: line 5 85,700, line 7 = 0, line 9 = 85,700, line 10 = 14,300, line 11 = 3,718
        r = run(line1="100000", line14="1000")
        self.assertEqual(r["line10"], D("14300.00"))
        self.assertEqual(r["line11"], D("3718.00"))
        self.assertEqual(r["line15"], D("2718.00"))
        self.assertEqual(r["line18"], D("2282.00"))

    def test_high_rate_branch(self):
        # single, line 1 = 1,000,000: line 7 = 390,650; line 8 = 97,662.50; line 9 = 0 (5 - 8 negative);
        # line 10 = 1,000,000; 28% x 1,000,000 - 4,652 = 275,348
        r = run(line1="1000000", line16="400000", line22="900000", line23="0")
        self.assertEqual(r["line9"], D("0.00"))
        self.assertEqual(r["line11"], D("275348.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part3_required=True), dict(form2555_prior=True), dict(status_2024="x"), dict(form_1040nr=True),
                   dict(status_2024="mfs", line1="900000"), dict(line16="0"), dict(line3="-1")):
            with self.assertRaises(ValueError):
                run(**kw)



class PartIII(unittest.TestCase):
    """Form 8801 (2025) Part III, lines 27-55, single for 2024; line 10 = 200,000 - 85,700 = 114,300."""

    def test_qualified_dividends_worksheet(self):
        # 28 = 30,000, 30 = 30,000, 32 = 84,300, 33 = 21,918; 36 = 47,025 - 40,000 = 7,025, 38 = 7,025, 39 = 22,975,
        # 44 = 518,900 - 47,025 = 471,875, 45 = 22,975, 46 = 3,446.25, 47 = 30,000; 53 = 25,364.25; 54 = 29,718.
        r = run(line1="200000", line16="40000", part3_required=True,
                part3={"line28": "30000", "used_qdcgt_worksheet": True, "line35": "40000", "line42": "40000"})
        p = r["part3"]
        self.assertEqual((p["27"], p["33"], p["46"], p["53"], p["54"]),
                         (D("114300.00"), D("21918.00"), D("3446.25"), D("25364.25"), D("29718.00")))
        self.assertEqual(r["line11"], D("25364.25"))

    def test_schedule_d_tax_worksheet_with_line_29(self):
        # 30 = smaller of 35,000 or 32,000; 32 = 82,300, 33 = 21,398; 50 = 82,300 + 30,000 + 0, 51 = 2,000, 52 = 500;
        # 53 = 25,344.25.
        r = run(line1="200000", line16="40000", part3_required=True,
                part3={"line28": "30000", "used_qdcgt_worksheet": False, "line29": "5000", "sdtw_line10": "32000",
                       "line35": "40000", "line42": "40000"})
        p = r["part3"]
        self.assertEqual((p["30"], p["33"], p["51"], p["52"], p["55"]),
                         (D("32000.00"), D("21398.00"), D("2000.00"), D("500.00"), D("25344.25")))
        with self.assertRaises(ValueError):
            run(line1="200000", part3={"line28": "1", "used_qdcgt_worksheet": False, "line35": "0", "line42": "0"})


if __name__ == "__main__":
    unittest.main()
