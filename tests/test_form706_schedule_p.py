"""Schedule P (Form 706) Credit for Certain Foreign Taxes, Part III lines 10-11.

Sources: f706scp--2025.pdf; i706--2025.pdf pages 44-45. Synthetic values, hand-checked.
"""
import unittest
from decimal import Decimal as D
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from taxora import form_screens
from taxora.form706_schedule_p import schedule_p
from taxora.pdf_fill import fill_form
from taxora.print_from_calc import entry_values
from taxora.print_set import build_print_set, order_forms

PDF = Path("references/federal/irs/2025/f706scp--2025.pdf")


def identity(**kw):
    base = {"decedent_name": "Synthetic Decedent", "decedent_ssn": "000-00-0000"}
    base.update(kw)
    return base


def run(**kw):
    args = {
        "identity": identity(),
        "countries": ["Kanada"],
        "tax_name": "Inheritance tax",
        "country_name": "Kanada",
        "authority": "Treaty",
        "citizenship": "United States",
        "line6": "400000.00",
        "line7": "2000000.00",
        "line8": "1000000.00",
        "line9": "1000000.00",
        "reviewed": True,
    }
    args.update(kw)
    return schedule_p(**args)


class SchedulePTests(unittest.TestCase):
    def test_hand_case_credit_limited_by_foreign_tax(self):
        # line 10 = 1,000,000 / 2,000,000 * 1,000,000 = 500,000;
        # line 11 = smaller of line 6 (400,000) or line 10 (500,000) = 400,000.
        r = run()
        self.assertEqual((r["6"], r["7"], r["8"], r["9"], r["10"], r["11"]),
                         (D("400000.00"), D("2000000.00"), D("1000000.00"),
                          D("1000000.00"), D("500000.00"), D("400000.00")))
        self.assertEqual(r["lines"]["10"], D("500000.00"))
        self.assertEqual(r["lines"]["11"], D("400000.00"))

    def test_credit_limited_by_attributable_federal_tax(self):
        r = run(line6="600000.00")
        self.assertEqual(r["10"], D("500000.00"))
        self.assertEqual(r["11"], D("500000.00"))

    def test_rounding_half_up_to_cents(self):
        # 1,000,000 * 100 / 3,000,000 = 33.333... -> 33.33;
        # 100 * 101 / 300 = 33.666... -> 33.67.
        self.assertEqual(run(line7="3000000.00", line6="999999.00", line8="1000000.00",
                             line9="100.00")["10"], D("33.33"))
        self.assertEqual(run(line7="300.00", line6="999999.00", line8="100.00",
                             line9="101.00")["10"], D("33.67"))

    def test_country_boxes_and_text_lines_are_recorded(self):
        countries = [f"Country {i}" for i in range(1, 15)]
        r = run(countries=countries)
        self.assertEqual(r["countries"], countries)
        self.assertEqual((r["2"], r["3"], r["4"], r["5"]),
                         ("Inheritance tax", "Kanada", "Treaty", "United States"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            run(reviewed=False)
        with self.assertRaisesRegex(ValueError, "decedent's name"):
            run(identity=identity(decedent_name=""))
        with self.assertRaisesRegex(ValueError, "nine digits"):
            run(identity=identity(decedent_ssn="123"))
        with self.assertRaisesRegex(ValueError, "Unknown Schedule P identity"):
            run(identity={**identity(), "extra": "x"})
        with self.assertRaisesRegex(ValueError, "at least one foreign country"):
            run(countries=[])
        with self.assertRaisesRegex(ValueError, "14 printed country boxes"):
            run(countries=[f"Country {i}" for i in range(1, 16)])
        with self.assertRaisesRegex(ValueError, "blank or not text"):
            run(countries=["Kanada", ""])
        with self.assertRaisesRegex(ValueError, "line 2 death tax"):
            run(tax_name=" ")
        with self.assertRaisesRegex(ValueError, "line 5 citizenship"):
            run(citizenship=None)
        with self.assertRaisesRegex(ValueError, "can't be negative"):
            run(line6="-1.00")
        with self.assertRaisesRegex(ValueError, "line 7 must be more than zero"):
            run(line7="0")
        with self.assertRaisesRegex(ValueError, "line 8 can't be more than line 7"):
            run(line8="2000000.01")
        with self.assertRaisesRegex(ValueError, "Missing Schedule P line 9"):
            run(line9=None)


class SchedulePPrintTests(unittest.TestCase):
    def test_screen_map_and_calculate_roundtrip(self):
        self.assertIn("706sp", form_screens.available_forms())
        fields = {f.line: f for s in form_screens.sections_for("706sp") for f in s.fields}
        self.assertEqual(len(fields), 26)
        self.assertEqual(fields["name"].kind, "text")
        self.assertEqual(fields["1.1"].kind, "text")
        self.assertEqual(fields["2"].kind, "text")
        self.assertEqual(fields["6"].kind, "money")
        self.assertEqual(fields["11"].kind, "money")
        result = run()
        values, _ = entry_values("706sp", result)
        self.assertEqual(values["706sp:p1:2"], "Inheritance tax")
        self.assertEqual(values["706sp:p1:6"], "400000.00")
        self.assertEqual(values["706sp:p1:10"], "500000.00")
        self.assertEqual(values["706sp:p1:11"], "400000.00")

    def test_adapter_reads_screen_entries(self):
        from taxora import niche_calcs_estate as nc
        entries = {"name": "Synthetic Decedent", "ssn": "000-00-0000",
                   "1.1": "Kanada", "2": "Inheritance tax", "3": "Kanada",
                   "4": "Treaty", "5": "United States", "6": "400000.00",
                   "7": "2000000.00", "8": "1000000.00", "9": "1000000.00"}
        result = nc.form706sp(entries, {})
        self.assertEqual(result["10"], D("500000.00"))
        self.assertEqual(result["11"], D("400000.00"))

    @unittest.skipUnless(PDF.is_file(), "pinned f706scp--2025.pdf reference is not present")
    def test_fills_official_pdf_and_splits_printed_set(self):
        countries = [f"Country {i}" for i in range(1, 15)]
        result = run(countries=countries)
        values, _ = entry_values("706sp", result)
        self.assertEqual(values["706sp:p1:1.1"], "Country 1")
        self.assertEqual(values["706sp:p1:1.14"], "Country 14")
        filled_values = form_screens.print_values("706sp", {
            **values, "706sp:p1:name": "Synthetic Decedent", "706sp:p1:ssn": "000000000",
        })
        pdf = fill_form("706sp", 2025, PDF, filled_values)
        reader = PdfReader(BytesIO(pdf))
        self.assertEqual(len(reader.pages), 1)
        text = reader.pages[0].extract_text() or ""
        for value in ["Synthetic Decedent", *countries, "Inheritance tax", "Kanada",
                      "Treaty", "United States", "400000.00", "2000000.00",
                      "1000000.00", "500000.00"]:
            self.assertIn(value, text)
        self.assertEqual(order_forms("706", ["706sp"], 2025), ["706", "706sp"])
        combined, manifest = build_print_set(
            "706", {"706": {(1, "1"): "20000000.00"}, "706sp": filled_values},
            "references/federal/irs/2025", copy="client", year=2025)
        self.assertEqual([part["form"] for part in manifest["forms"]], ["706", "706sp"])
        self.assertEqual(len(PdfReader(BytesIO(combined)).pages), 6)


if __name__ == "__main__":
    unittest.main()
