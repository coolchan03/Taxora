"""2024 Schedule F and Schedule E Part I entry screens (review-only)."""
import unittest
from decimal import Decimal

from taxora import field_map_generated as maps
from taxora.screens_2024 import SCREENS, calculate, describe, review_pdf, sections_for


def blank(key):
    return {name: "" for name, _caption, _kind, _choices in SCREENS[key].fields}


def sf(**changes):
    v = blank("1040sf")
    v.update({"method": "cash", "inventory_method": "general", "reviewed": "X"})
    v.update(changes)
    return v


def se(**changes):
    v = blank("1040se")
    v.update({"rents": "12000", "royalties": "0", "l22": "0", "reviewed": "X"})
    v.update(changes)
    return v


class Screens2024(unittest.TestCase):
    def test_screens_exist_and_use_printed_2024_lines(self):
        self.assertEqual(set(SCREENS), {"1040sf", "1040se"})
        sf_fields = {f.name: f for f in sections_for("1040sf")[0].fields}
        se_fields = {f.name: f for f in sections_for("1040se")[0].fields}
        self.assertIn("Line 24a rent or lease: vehicles, machinery, equipment", sf_fields["1040sf:e24a"].caption)
        self.assertIn("Line 24b rent or lease: other (land, animals, etc.)", sf_fields["1040sf:e24b"].caption)
        self.assertIn("Line 32f other expenses", sf_fields["1040sf:e32f"].caption)
        self.assertTrue(sf_fields["1040sf:e32f"].allow_negative)
        self.assertIn("Line 22 deductible rental real estate loss after limitation",
                      se_fields["1040se:l22"].caption)
        self.assertEqual(sf_fields["1040sf:reviewed"].choices, ("X",))
        for key in SCREENS:
            self.assertTrue(SCREENS[key].print_form)

    def test_review_box_is_required(self):
        for key, v in (("1040sf", sf()), ("1040se", se())):
            v.pop("reviewed")
            with self.subTest(key), self.assertRaisesRegex(ValueError, "reviewed"):
                calculate(key, v)

    def test_bad_amount_and_choice_name_the_field(self):
        with self.assertRaisesRegex(ValueError, "Line 32f other expenses"):
            calculate("1040sf", sf(e32f="1.234"))
        with self.assertRaisesRegex(ValueError, "unknown field"):
            calculate("1040se", se(extra="1"))

    def test_cash_schedule_f_adds_printed_lines_24a_and_24b(self):
        r = calculate("1040sf", sf(i1a="1000", i3a="500", i3b="500", e10="200", e24a="300", e24b="50"))
        self.assertEqual(r["tax_year"], 2024)
        self.assertEqual(r["method"], "cash")
        lines = {k: Decimal(str(v)) for k, v in r["lines"].items()}
        self.assertEqual((lines["24a"], lines["24b"]), (Decimal("300"), Decimal("50")))
        self.assertEqual(lines["9"], Decimal("1500"))
        self.assertEqual(lines["33"], Decimal("550"))
        self.assertEqual(lines["34"], Decimal("950"))
        self.assertTrue(r["reviewed"])
        self.assertTrue(describe(r))

    def test_accrual_schedule_f(self):
        r = calculate("1040sf", sf(method="accrual", a37="50000", a45="10000", a46="2000", a48="12000",
                                    e14="10000"))
        # Inventory: 10,000 + 2,000 - 12,000 = 0, so line 50 = 50,000 and line 34 = 40,000.
        self.assertEqual(r["method"], "accrual")
        self.assertEqual((r["lines"]["49"], r["lines"]["50"], r["lines"]["34"]),
                         (0.0, 50000.00, 40000.00))

    def test_cash_schedule_f_loss_is_marked_for_partner_level_review(self):
        r = calculate("1040sf", sf(e32a="100"))
        self.assertEqual(r["lines"]["34"], -100.00)
        self.assertTrue(r["partner_level_loss_review_required"])

    def test_schedule_e_profit_loss_and_line_22(self):
        good = calculate("1040se", se(name="A", rents="12000", e14="2000", e16="1000"))
        self.assertEqual((good["line26"], good["summary"]["line41"], good["tax_year"]),
                         ("9000.00", "9000.00", 2024))
        loss = calculate("1040se", se(name="B", rents="1000", e18="5000", l22="3000"))
        self.assertEqual((loss["line25"], loss["line26"], loss["summary"]["line41"]),
                         ("3000.00", "-3000.00", "-3000.00"))
        self.assertTrue(loss["reviewed"])
        with self.assertRaisesRegex(ValueError, "line 22"):
            calculate("1040se", se(name="B", rents="1000", e18="5000", l22="9000"))

    @unittest.skipUnless(maps._load("1040se", 2024)["review"]["status"] == "visually_checked",
                         "2024 Schedule E map is not visually checked yet")
    def test_schedule_e_review_pdf_uses_pinned_map(self):
        data, manifest = review_pdf("1040se", calculate("1040se", se(name="A", rents="12000")))
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertEqual((manifest["year"], manifest["form"], manifest["review_copy"]), (2024, "1040se", True))

    @unittest.skipUnless(maps._load("1040sf", 2024)["review"]["status"] == "visually_checked",
                         "2024 Schedule F map is not visually checked yet")
    def test_schedule_f_review_pdf_uses_pinned_map(self):
        data, manifest = review_pdf("1040sf", calculate("1040sf", sf(i1a="1000", e10="200")))
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertEqual((manifest["year"], manifest["form"], manifest["review_copy"]), (2024, "1040sf", True))


if __name__ == "__main__":
    unittest.main()
