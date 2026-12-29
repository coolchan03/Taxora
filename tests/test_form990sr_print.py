"""Official-form printing tests for Schedule R (Form 990), Parts I-VI (pinned f990sr.pdf)."""
import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora import field_map_generated as maps
from taxora.form990sr_print import schedule_r_pdf, schedule_r_values

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "references" / "federal" / "irs" / "2025" / "f990sr.pdf"
MAP = ROOT / "data" / "pdf_field_maps" / "990sr-2025.json"
LETTERS = tuple("abcdefghijklmnopqrs")


def synthetic():
    """A result that fills every printed cell: all rows, all text columns, one box per Yes/No pair."""
    p1 = [{"a": f"DE Name {n}", "a2": f"DE Addr {n}", "b": f"DE Act {n}", "c": f"DE Dom {n}",
           "d": D(f"{1100 + n}.00"), "e": D(f"{2100 + n}.00"), "f": f"DE Ctrl {n}"}
          for n in range(1, 7)]
    p2 = [{"a": f"EO Name {n}", "a2": f"EO Addr {n}", "b": f"EO Act {n}", "c": f"EO Dom {n}",
           "d": f"501(c)({n + 2})", "e": f"EO Status {n}", "f": f"EO Ctrl {n}", "g": n % 2 == 1}
          for n in range(1, 8)]
    p3 = [{"a": f"TP Name {n}", "a2": f"TP Addr {n}", "b": f"TP Act {n}", "c": f"TP Dom {n}",
           "d": f"TP Ctrl {n}", "e": ("related", "unrelated", "excluded")[n % 3],
           "f": D(f"{3100 + n}.00"), "g": D(f"{4100 + n}.00"), "h": n % 2 == 0,
           "i": "N/A" if n % 2 == 0 else D(f"{50 + n}.00"), "j": n % 2 == 1,
           "k": D(f"{60 + n}.00")} for n in range(1, 8)]
    p4 = [{"a": f"CT Name {n}", "a2": f"CT Addr {n}", "b": f"CT Act {n}", "c": f"CT Dom {n}",
           "d": f"CT Ctrl {n}", "e": ("C", "S", "T")[n % 3],
           "f": D(f"{5100 + n}.00"), "g": D(f"{6100 + n}.00"), "h": D(f"{70 + n}.00"),
           "i": n % 2 == 0} for n in range(1, 8)]
    part5 = {
        "1": {letter: i % 2 == 0 for i, letter in enumerate(LETTERS)},
        "2": [{"a": f"Trans Org {n}", "b": letter, "c": D(f"{7100 + n}.00"), "d": f"Method {n}"}
              for n, letter in enumerate(LETTERS[:6], 1)],
    }
    p6 = [{"a": f"UP Name {n}", "a2": f"UP Addr {n}", "b": f"UP Act {n}", "c": f"UP Dom {n}",
           "d": ("related", "unrelated", "excluded")[n % 3], "e": n % 2 == 0,
           "f": D(f"{8100 + n}.00"), "g": D(f"{9100 + n}.00"), "h": n % 2 == 1,
           "i": "N/A" if n % 2 == 1 else D(f"{80 + n}.00"), "j": n % 2 == 0,
           "k": D(f"{90 + n}.00")} for n in range(1, 17)]
    return {"name": "Synthetic Organization", "ein": "12-3456789", "part1": p1, "part2": p2,
            "part3": p3, "part4": p4, "part5": part5, "part6": {"rows": p6},
            "part7": "Part VII synthetic line one.\nLine two."}


class MapTests(unittest.TestCase):
    def test_map_covers_every_official_widget_once(self):
        data = json.loads(MAP.read_text(encoding="utf-8"))
        self.assertEqual(data["sha256"], maps.pdf_sha256("990sr", 2025))
        self.assertEqual(data["review"]["status"], "visually_checked")
        self.assertEqual(data["review"]["pages"], [1, 2, 3, 4, 5])
        self.assertEqual(len(data["mapped"]), 585)
        self.assertEqual(len(data["inventory"]), 585)
        fields = set(data["mapped"].values())
        self.assertEqual(len(fields), 585)
        self.assertEqual(fields, {item["field"] for item in data["inventory"]})
        self.assertTrue(all(key.startswith(("p1:", "p2:", "p3:", "p4:", "p5:")) for key in data["mapped"]))

    def test_synthetic_result_maps_every_widget(self):
        data = json.loads(MAP.read_text(encoding="utf-8"))
        mapped = set(data["mapped"])
        values = schedule_r_values(synthetic())
        got = {f"p{page}:{line}" for page, line in values}
        self.assertTrue(got <= mapped)
        # Every text widget is filled and every Yes/No pair has exactly one box checked.
        text_keys = {key for key in mapped if not key.endswith((".yes", ".no"))}
        self.assertEqual(got & text_keys, text_keys)
        choices = [key for key in mapped if key.endswith((".yes", ".no"))]  # 190 boxes, 95 pairs
        self.assertEqual(len(choices), 190)
        stems = {key.rsplit(".", 1)[0] for key in choices}
        self.assertEqual(len(stems), 95)
        for stem in stems:
            self.assertEqual(int((f"{stem}.yes" in got) + (f"{stem}.no" in got)), 1)
        self.assertEqual(len(values), len(text_keys) + 95)
        self.assertEqual(values[(1, "name")], "Synthetic Organization")
        self.assertEqual(values[(1, "I.1.d")], "1101.00")
        self.assertEqual(values[(3, "V.1.a.yes")], "X")
        self.assertEqual(values[(3, "V.1.b.no")], "X")
        self.assertEqual(values[(5, "VII.text")], "Part VII synthetic line one.\nLine two.")


class PrintTests(unittest.TestCase):
    @unittest.skipUnless(PDF.is_file(), "pinned f990sr.pdf reference is not present")
    def test_fills_official_pdf_and_refuses_dropped_rows(self):
        import pymupdf

        pdf = schedule_r_pdf(synthetic(), PDF.parent)
        self.assertTrue(pdf.startswith(b"%PDF"))
        doc = pymupdf.open(stream=pdf, filetype="pdf")
        self.assertEqual(doc.page_count, 5)
        pages = [" ".join(page.get_text().split()) for page in doc]
        self.assertIn("Synthetic Organization", pages[0])
        self.assertIn("12-3456789", pages[0])
        self.assertIn("DE Name 1", pages[0])
        self.assertIn("1101.00", pages[0])
        self.assertIn("EO Name 7", pages[0])
        self.assertIn("TP Name 7", pages[1])
        self.assertIn("CT Name 7", pages[1])
        self.assertIn("Trans Org 6", pages[2])
        self.assertIn("7106.00", pages[2])
        self.assertIn("UP Name 16", pages[3])
        self.assertIn("9116.00", pages[3])
        self.assertIn("Part VII synthetic line one.", pages[4])

        bad = synthetic()
        bad["part1"] = bad["part1"] * 2
        with self.assertRaisesRegex(ValueError, "6 printed Part I rows"):
            schedule_r_values(bad)
        bad = synthetic()
        bad["part2"][0]["g"] = "Yes"
        with self.assertRaisesRegex(ValueError, "true or false"):
            schedule_r_values(bad)
        bad = synthetic()
        bad["part6"]["rows"][0]["f"] = "1.234"
        with self.assertRaisesRegex(ValueError, "more than two decimals"):
            schedule_r_values(bad)
        bad = synthetic()
        bad["part5"]["1"]["t"] = True
        with self.assertRaisesRegex(ValueError, "Unknown Part V line 1 letter"):
            schedule_r_values(bad)
        with self.assertRaisesRegex(ValueError, "organization name is blank"):
            schedule_r_values(synthetic(), name=" ")


if __name__ == "__main__":
    unittest.main()
