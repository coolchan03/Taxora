"""K-3 Part VI (taxora/k3_part6.py). Synthetic values, hand-checked.
Source: f1065sk3--2025.pdf Part VI."""
import unittest
from datetime import date
from decimal import Decimal as D

from taxora.k3_part6 import COLUMNS, part6


def cfc(name, ein="98-0000001", **kw):
    cols = {c: "0" for c in COLUMNS}
    cols.update(kw)
    return {"name": name, "ein": ein, "tax_year_end": date(2025, 12, 31), "columns": cols}


class Part6Tests(unittest.TestCase):
    def test_line_1_totals(self):
        # CFC A: subpart F 1,000, tested income 4,000, tested loss 300; CFC B: subpart F 250,
        # tested income 1,500, tested loss 200 -> line 1: e 1,250, g 5,500, h 500.
        r = part6(separate_category="GENERAL",
                  cfcs=[cfc("A Ltd", e="1000.00", g="4000.00", h="300.00"),
                        cfc("B Ltd", ein="98-0000002", e="250.00", g="1500.00", h="200.00")],
                  reviewed=True)
        t = r["line1_total"]
        self.assertEqual((t["e"], t["g"], t["h"], t["n"]),
                         (D("1250.00"), D("5500.00"), D("500.00"), D("0.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "at most 11"):
            part6(separate_category="GENERAL",
                  cfcs=[cfc(f"C{i}", ein=str(i)) for i in range(12)], reviewed=True)
        with self.assertRaisesRegex(ValueError, "twice"):
            part6(separate_category="GENERAL", cfcs=[cfc("A"), cfc("A")], reviewed=True)
        with self.assertRaisesRegex(ValueError, "negative"):
            part6(separate_category="GENERAL", cfcs=[cfc("A", e="-1.00")], reviewed=True)
        with self.assertRaisesRegex(ValueError, "columns"):
            part6(separate_category="GENERAL",
                  cfcs=[{**cfc("A"), "columns": {"e": "0"}}], reviewed=True)
        with self.assertRaisesRegex(ValueError, "tax_year_end"):
            part6(separate_category="GENERAL",
                  cfcs=[{**cfc("A"), "tax_year_end": "2025-12-31"}], reviewed=True)
        with self.assertRaises(ValueError):
            part6(separate_category="", cfcs=[], reviewed=True)
        with self.assertRaises(ValueError):
            part6(separate_category="GENERAL", cfcs=[], reviewed=False)


if __name__ == "__main__":
    unittest.main()
