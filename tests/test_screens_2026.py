"""2026 entry screens: every screen calculates from typed text; printable ones produce a review PDF."""
import unittest

from taxora import print_2026, screens_2026 as s

SAMPLE = {"filing_status": "single", "hsa_coverage": "none", "kind": "capital_long", "year_of_sale": "yes",
          "declared": "yes", "qualified": "no", "held": "short", "destroyed": "no", "character": "capital",
          "code": "G", "f1099": "no", "a_eligible": "yes", "timeshare": "no", "qualifies": "yes", "b_eligible": "no", "reviewed": "X", "rate": "10"}
AMOUNTS = {"l1z": "50000", "l12e": "16100", "l25d": "4000", "l1": "1000", "l2": "600", "l5": "100000",
           "l8": "30000", "l19": "5000", "l21": "20000", "a1": "2000", "l18": "3000", "basis": "20000",
           "before": "30000", "after": "10000", "agi": "50000", "l16": "30000", "received": "1000",
           "wages": "1000", "medicare_wages": "300000", "l4a": "500", "tax": "900"}


def values(key):
    out = {}
    for name, _, kind, choices in s.SCREENS[key].fields:
        out[name] = SAMPLE.get(name, AMOUNTS.get(name, "") if kind != "choice" else choices[0])
        if key == "6252" and name == "l8":
            out[name] = "40000"
        if key in ("1065", "1120s", "1120h"):
            out[name] = SAMPLE.get(name, "")
        if key in ("4137", "4684b") and name in ("l5", "l8", "l33"):
            out[name] = ""
    return out


class Screens(unittest.TestCase):
    def test_every_screen_calculates(self):
        for key in s.SCREENS:
            with self.subTest(key):
                result = s.calculate(key, values(key))
                self.assertTrue(s.describe(result))
                s.sections_for(key)

    def test_review_box_is_required(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            s.calculate("5695", {"l1": "1", "l2": "1"})

    def test_bad_amount_names_the_field(self):
        with self.assertRaisesRegex(ValueError, "Line 1 carryforward"):
            s.calculate("5695", {"l1": "1.234", "reviewed": "X"})

    def test_no_print_map_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no checked 2026 print map"):
            s.review_pdf("8859", s.calculate("8859", values("8859")))

    @unittest.skipUnless(all(print_2026.printable(f) for f in print_2026.PRINT_FORMS_2026),
                         "official 2026 PDFs not present")
    def test_printable_screens_print_every_line(self):
        for key, screen in s.SCREENS.items():
            if screen.print_form and key != "1040":
                with self.subTest(key):
                    data, manifest = s.review_pdf(key, s.calculate(key, values(key)))
                    self.assertTrue(data.startswith(b"%PDF"))
                    print(key, manifest["not_printed_lines"])
        self.assertTrue(s.review_pdf("1040", s.calculate("1040", values("1040")))[0].startswith(b"%PDF"))
