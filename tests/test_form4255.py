"""Form 4255 (Rev. December 2025) Part II and Part III (i4255 Rev. 12-2025 Examples 1-4; synthetic dates).

The examples give months only (January 2023 to June 2025; July 2023 to February 1, 2025), so the tests use the
15th (and February 1). Each example's property A credit is 100,000; the tests use a 10% rate on a 1,000,000
credit base so line 5 is the original 100,000.
"""
import unittest
from datetime import date
from decimal import Decimal as D

from taxora.diagnostics import DiagnosticError
from taxora.form4255 import full_years, part_ii, part_iii


def prop(taken, unused, placed, ceased, carryforward=None, **extra):
    p = {"property_id": "A", "description": "Energy property (section 48)", "original_rate": "0.10",
         "credit_base": "1000000", "financing_change": "0", "credit_limit": None, "credit_taken": taken,
         "worksheet1_unused_credits": "0", "carryforward": carryforward,
         "disposition": {"placed_in_service": placed, "ceased": ceased, "worksheet2_unused_credits": unused,
                         "zero_years_rule": False, "section_50a3a_expansion": False}}
    p.update(extra)
    return p


class Examples(unittest.TestCase):
    def test_example_1(self):
        r = part_ii([prop("36000", "0", "2023-01-15", "2025-06-15", carryforward="64000")])
        a = r["properties"][0]
        self.assertEqual((a["12"], a["15"], a["16"]), (2, 60, D("21600.00")))
        self.assertEqual(a["carryforward"]["remaining"], D("25600.00"))
        self.assertEqual(a["carryforward"]["reduction"], D("38400.00"))
        self.assertEqual(r["20"], D("21600.00"))

    def test_example_2(self):
        a = part_ii([prop("36000", "12000", "2023-01-15", "2025-06-15", carryforward="64000")])["properties"][0]
        self.assertEqual((a["14"], a["16"]), (D("24000.00"), D("14400.00")))

    def test_example_3(self):
        self.assertEqual(part_ii([prop("100000", "75000", "2023-01-15", "2025-06-15")])["19"], D("15000.00"))

    def test_example_4(self):
        a = part_ii([prop("100000", "75000", "2023-07-15", "2025-02-01")])["properties"][0]
        self.assertEqual((a["12"], a["15"], a["16"]), (1, 80, D("20000.00")))


class Examples2024(unittest.TestCase):
    # i4255 (Rev. 12-2024) Examples 1-3: the same figures one year earlier (January 2022 to June 2024).
    def test_examples_1_to_3_for_2024(self):
        r = part_ii([prop("36000", "0", "2022-01-15", "2024-06-15", carryforward="64000")], tax_year=2024)
        a = r["properties"][0]
        self.assertEqual((a["12"], a["15"], a["16"]), (2, 60, D("21600.00")))
        self.assertEqual(a["carryforward"]["remaining"], D("25600.00"))
        self.assertFalse(r["totals_printed"])
        self.assertEqual(part_ii([prop("36000", "12000", "2022-01-15", "2024-06-15")], tax_year=2024)
                         ["properties"][0]["16"], D("14400.00"))
        self.assertEqual(part_ii([prop("100000", "75000", "2022-01-15", "2024-06-15")], tax_year=2024)["19"],
                         D("15000.00"))
        with self.assertRaises(DiagnosticError):      # ceased in 2025 on a 2024 form
            part_ii([prop("36000", "0", "2022-01-15", "2025-06-15")], tax_year=2024)


class Rules(unittest.TestCase):
    def test_full_years(self):
        self.assertEqual(full_years(date(2020, 2, 29), date(2025, 2, 28)), 5)
        self.assertEqual(full_years(date(2024, 6, 2), date(2025, 6, 1)), 0)

    def test_financing_increase(self):
        # Section C: base 1,000,000 less a 200,000 increase in nonqualified nonrecourse financing refigures the
        # credit to 80,000; 100,000 taken gives 20,000, less 5,000 from Worksheet 1.
        r = part_ii([prop("100000", "0", "2023-01-15", "2025-06-15", financing_change="200000",
                          worksheet1_unused_credits="5000", disposition=None)])
        a = r["properties"][0]
        self.assertEqual((a["4"], a["5"], a["7"], a["9"]), (D("800000.00"), D("80000.00"), D("20000.00"),
                                                           D("15000.00")))
        self.assertEqual(r["18"], D("15000.00"))

    def test_expansion_and_refusals(self):
        p = prop("1000", "0", "2019-01-01", "2025-03-01")
        self.assertEqual(part_ii([p])["19"], D("0.00"))
        p["disposition"]["section_50a3a_expansion"] = True
        self.assertEqual(part_ii([p])["19"], D("1000.00"))
        with self.assertRaises(DiagnosticError):
            part_ii([prop("1000", "2000", "2023-01-15", "2025-06-15")])
        with self.assertRaises(DiagnosticError):
            part_ii([prop("1000", "0", "2023-01-15", "2024-06-15")])
        with self.assertRaises(DiagnosticError):
            part_ii([prop("1000", "0", "2023-01-15", "2025-06-15", carryforward="10", disposition=None)])


class Pins(unittest.TestCase):
    def test_sources_match_the_niche_manifest(self):
        import json
        from pathlib import Path
        from taxora import form4255
        data = Path(__file__).resolve().parents[1] / "data" / "irs-niche-2025-pdf-sha256.json"
        pins = {i["file"]: i["sha256"] for i in json.loads(data.read_text())["files"]}
        for name, digest in form4255.SOURCES.items():
            self.assertEqual(pins[name], digest, name)


class PartIII(unittest.TestCase):
    def test_emissions_tier(self):
        r = part_iii(line1_emissions="0.45 kg CO2e/kg H2", line2_basis="1000000", line3_energy_percentage="0.30",
                     line5_emissions="2.0 kg CO2e/kg H2", line6_energy_percentage="0.10")
        self.assertEqual((r["4"], r["7"], r["8"], r["9"]), (D("300000.00"), D("100000.00"), D("200000.00"),
                                                           D("40000.00")))
        with self.assertRaises(DiagnosticError):
            part_iii(line1_emissions="x", line2_basis="100", line3_energy_percentage="0.10", line5_emissions="y",
                     line6_energy_percentage="0.30")


if __name__ == "__main__":
    unittest.main()
