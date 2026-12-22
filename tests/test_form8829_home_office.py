import unittest
from decimal import Decimal as D

from taxora.form8829_home_office import depreciation_percentage, home_office


def run(**kw):
    base = dict(area_business="300", area_total="2000", line8="20000", reviewed=True,
                direct={"18": "100"}, indirect={"10": "9000", "11": "3000", "18": "1200", "21": "3000"},
                home_basis="300000", land_value="60000")
    base.update(kw)
    return home_office(**base)


class Form8829Tests(unittest.TestCase):
    def test_full_return(self):
        r = run()
        self.assertEqual(r["line3"], D("15.00"))
        self.assertEqual(r["line12b"], D("12000.00"))
        self.assertEqual(r["line13"], D("1800.00"))
        self.assertEqual(r["line14"], D("1800.00"))
        self.assertEqual(r["line15"], D("18200.00"))
        self.assertEqual(r["line23a"], D("100.00"))
        self.assertEqual(r["line23b"], D("4200.00"))
        self.assertEqual(r["line24"], D("630.00"))
        self.assertEqual(r["line26"], D("730.00"))
        self.assertEqual(r["line27"], D("730.00"))
        self.assertEqual(r["line28"], D("17470.00"))
        self.assertEqual(r["line39"], D("240000.00"))
        self.assertEqual(r["line40"], D("36000.00"))
        self.assertEqual(r["line42"], D("923"))
        self.assertEqual(r["line33"], D("923"))
        self.assertEqual(r["line34"], D("3453"))
        self.assertEqual(r["schedule_c_line30"], D("3453"))
        self.assertEqual(r["line43"], D("0.00"))
        self.assertEqual(r["line44"], D("0.00"))

    def test_income_limit_and_carryovers(self):
        r = run(line8="2000", carryover_operating="500")
        self.assertEqual(r["line15"], D("200.00"))
        self.assertEqual(r["line26"], D("1230.00"))
        self.assertEqual(r["line27"], D("200.00"))
        self.assertEqual(r["line43"], D("1030.00"))
        self.assertEqual(r["line28"], D("0.00"))
        self.assertEqual(r["line33"], D("0.00"))
        self.assertEqual(r["line44"], D("923"))
        self.assertEqual(r["line36"], D("1800.00") + D("200.00"))

    def test_negative_line8_floors_line15(self):
        self.assertEqual(run(line8="-50")["line15"], D("0.00"))

    def test_daycare(self):
        r = run(daycare_hours="3400", daycare_hours_available="6000")
        self.assertEqual(r["line6"], D("0.567"))
        self.assertEqual(r["line7"], D("8.51"))

    def test_first_use_month(self):
        self.assertEqual(depreciation_percentage(3), D("2.033"))
        r = run(first_used=7)
        self.assertEqual(r["line42"], D("424"))
        self.assertTrue(r["depreciation_on_form_4562_line_19j"])

    def test_whole_dollar_amounts_on_every_dollar_line(self):
        r = run()
        for key in ("line8", "line12a", "line12b", "line13", "line14", "line15", "line23a", "line23b", "line24",
                    "line25", "line26", "line27", "line28", "line29", "line30", "line31", "line32", "line33",
                    "line34", "line35", "line36", "line37", "line38", "line39", "line40", "line42", "line43", "line44"):
            self.assertEqual(r[key] % 1, 0, key)

    def test_half_dollar_rounds_up_line_13(self):
        # line 3 = 15.00% (300 / 2,000), so line 13 = 3,330 x 0.15 = 499.50, which rounds half up to 500.
        r = run(direct={}, indirect={"10": "3330"})
        self.assertEqual(r["line13"], D("500"))
        self.assertEqual(r["line14"], D("500"))
        self.assertEqual(r["line15"], D("19500"))

    def test_below_half_dollar_rounds_down_line_13(self):
        # 3,323 x 0.15 = 498.45, which rounds to 498.
        r = run(direct={}, indirect={"10": "3323"})
        self.assertEqual(r["line13"], D("498"))
        self.assertEqual(r["line15"], D("19502"))

    def test_half_dollar_rounds_up_line_24(self):
        # 3,330 x 0.15 = 499.50 on line 23b, so line 24 is 500 and it carries into lines 26 and 27.
        r = run(direct={}, indirect={"18": "3330"})
        self.assertEqual(r["line24"], D("500"))
        self.assertEqual(r["line26"], D("500"))
        self.assertEqual(r["line27"], D("500"))
        self.assertEqual(r["line28"], D("19500"))

    def test_half_dollar_rounds_up_line_40(self):
        # Line 39 = 10 (basis) - 0 (land); 10 x 0.15 = 1.50, which rounds to 2.
        r = run(direct={}, indirect={}, home_basis="10", land_value="0")
        self.assertEqual(r["line40"], D("2"))

    def test_entered_cents_round_to_whole_dollars(self):
        # Entered line 8 of 2,000.50 rounds half up to 2,001 before it is used.
        r = run(direct={}, indirect={}, line8="2000.50")
        self.assertEqual(r["line8"], D("2001"))
        self.assertEqual(r["line15"], D("2001"))

    def test_refusals(self):
        for kw in (dict(area_business="2001"), dict(area_total="0"), dict(land_value="400000"),
                   dict(first_used="1990"), dict(daycare_hours="9000"), dict(casualty_portion="999999"),
                   dict(more_than_one=True), dict(direct={"5": "1"}), dict(reviewed=False)):
            with self.assertRaises(ValueError, msg=kw):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
