"""Final 2026 Schedule 2 and Schedule 3 forms: pins, line arithmetic, data-path wiring and print.

Sources checked on irs.gov on 2026-12-25:
- https://www.irs.gov/pub/irs-pdf/f1040s2.pdf -> f1040s2--2026.pdf
  sha256 f77ecdf5d4cd5096e544e4f93c3263bbb0bd444f4dc20b08c627b6d01190ae88 (printed 2026)
- https://www.irs.gov/pub/irs-pdf/f1040s3.pdf -> f1040s3--2026.pdf
  sha256 86c6d0c15c80a287c61cbc01fa9c15690aaa4bec6f4d5a918eef2c3b1703f92c (printed 2026)
The 2026 Form 1040 instructions (i1040gi.pdf) are still the 2025 revision plus an early-release
draft, so every 2026 amount below is hand-worked from the final form faces and the built 2026
calculators. Synthetic figures only.
"""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora import field_map_generated as maps, form1040_print_2026 as p26, print_2026, year_rules
from taxora.form1040_from_data import form1040_from_data
from taxora.form2441_dependent_care import credit as care_credit
from taxora.form4137_unreported_tips import unreported_tips
from taxora.form5329 import part1, part3, part10, part11, schedule2_lines_2026
from taxora.form5695_residential_energy import carryforward_2026
from taxora.form8396_mortgage_interest_credit import mortgage_interest_credit
from taxora.form8801_prior_year_minimum_tax import credit as amt_credit
from taxora.form8839_adoption import adoption_credit
from taxora.form8859_dc_homebuyer import dc_homebuyer_credit
from taxora.form8880_savers_credit import savers_credit
from taxora.form8919_uncollected import uncollected_tax
from taxora.form8959 import form8959
from taxora.individual_schedules_2_3 import (
    S2_LEAVES_2026, S3_LEAVES_2026, ScheduleError, schedule2, schedule3,
)
from taxora.niit_8960 import form8960
from taxora.print_set import PrintSetError
from tests.test_year_2026_from_data import ATTEST, STUDENT, ZERO

ROOT = Path(__file__).resolve().parents[1]
PIN_S2 = "f77ecdf5d4cd5096e544e4f93c3263bbb0bd444f4dc20b08c627b6d01190ae88"
PIN_S3 = "86c6d0c15c80a287c61cbc01fa9c15690aaa4bec6f4d5a918eef2c3b1703f92c"
ASK = {"receive_benefit": True, "citizen_national_or_qualified_alien": True, "reviewed": True}
CHILD = {"age_at_year_end": 10, "qualifying_child": True,
         "us_citizen_national_or_resident": True, "tin": "valid_ssn"}


def one(**kw):
    data = dict(filing_status="single", itemized=False, tax_year=2026,
                lines=dict(ZERO, **{"1z": "50000", "12e": "16100", "25d": "4000"}))
    data.update(kw)
    return form1040_from_data(**data)


class Pins(unittest.TestCase):
    def test_final_2026_schedule_2_and_3_pins(self):
        data = json.loads((ROOT / "data" / "irs-2026-pdf-sha256.json").read_text(encoding="utf-8"))
        pins = {f["file"]: f for f in data["files"]}
        for name, sha in (("f1040s2--2026.pdf", PIN_S2), ("f1040s3--2026.pdf", PIN_S3)):
            self.assertEqual(pins[name]["sha256"], sha, name)
            self.assertEqual(pins[name]["revision_year"], 2026, name)
            self.assertEqual(year_rules.SOURCES[2026]["pdf_sha256"][name], sha, name)
        self.assertTrue(year_rules.SOURCES[2026]["form_1040_s2"].endswith("/f1040s2.pdf"))
        self.assertTrue(year_rules.SOURCES[2026]["form_1040_s3"].endswith("/f1040s3.pdf"))

    def test_2026_maps_match_the_final_pins(self):
        self.assertEqual(maps.pdf_sha256("1040s2", 2026), PIN_S2)
        self.assertEqual(maps.pdf_sha256("1040s3", 2026), PIN_S3)
        self.assertEqual(print_2026.map_state("1040s2"), "visually_checked")
        self.assertEqual(print_2026.map_state("1040s3"), "visually_checked")


class Arithmetic(unittest.TestCase):
    def test_schedule2_2026_totals(self):
        # 1z = 100 + 50 + 25 = 175; 3 = 175 + 300 = 475; 14 = 20 (13c);
        # 15 = 1,000 + 100 + 50 + 30 + 20 = 1,200; 16c = 12 + 8 = 20;
        # 17d = 10 + 5 = 15; 19c = 2 + 3 = 5; 20 = 20 + 15 + 15 + 5 = 55;
        # 21 = 1,200 + 55 = 1,255.
        r = schedule2({"1a": "100", "1b": "50", "1y": "25", "2": "300", "4": "1000", "5": "100",
                       "6": "50", "11": "30", "13c": "20", "16a": "12", "16b": "8", "17b": "10",
                       "17c": "5", "18": "15", "19a": "2", "19b": "3"}, year=2026)
        self.assertEqual((r["1z"], r["3"], r["14"], r["15"]),
                         ("175.00", "475.00", "20.00", "1200.00"))
        self.assertEqual((r["16c"], r["17d"], r["19c"], r["20"], r["21"]),
                         ("20.00", "15.00", "5.00", "55.00", "1255.00"))

    def test_schedule3_2026_totals(self):
        # 7 = 1 + 10 + 15 + 5 + 7 + 2 = 40; 8 = 10 + 100 + 200 + 50 + 25 + 40 = 425;
        # 14 = 1 + 9 + 10 = 20; 15 = 40 + 300 + 60 + 20 + 20 = 440.
        r = schedule3({"1": "10", "2": "100", "3": "200", "4": "50", "5a": "25", "6a": "1",
                       "6b": "10", "6c": "15", "6g": "5", "6h": "7", "6z": "2", "9": "40",
                       "10": "300", "11": "60", "12": "20", "13a": "1", "13e": "9", "13z": "10"},
                      year=2026)
        self.assertEqual((r["7"], r["8"], r["14"], r["15"]),
                         ("40.00", "425.00", "20.00", "440.00"))

    def test_2026_printed_lines_are_the_only_2026_inputs(self):
        for key in S2_LEAVES_2026:
            self.assertIn("3", schedule2({key: "1"}, year=2026), key)
        for key in S3_LEAVES_2026:
            self.assertIn("8", schedule3({key: "1"}, year=2026), key)
        for key in ("5b", "6e"):
            with self.assertRaisesRegex(ScheduleError, "reserved"):
                schedule3({key: "1"}, year=2026)
        for bad in ({"17p": "1"}, {"13p": "1"}, {"17": "1"}):     # 2025-only or computed keys
            with self.assertRaises(ScheduleError):
                schedule2(bad, year=2026)
        with self.assertRaisesRegex(ScheduleError, "Unknown"):
            schedule3({"13f": "1"}, year=2026)
        with self.assertRaisesRegex(ScheduleError, "negative"):
            schedule2({"4": "-1"}, year=2026)
        with self.assertRaisesRegex(ScheduleError, "Form 5329"):
            schedule2({"5": "1"}, form5329={}, year=2026)


class CalculatorWiring(unittest.TestCase):
    def test_schedule2_calculators_feed_the_printed_2026_lines(self):
        parts = {**part1({"1": "10000", "2": "0"}),
                 **part3({"9": "0", "10": "0", "11": "0", "12": "0", "15": "1000", "ira_value": "5000"}),
                 **part10({"56": "0", "57": "2000", "59": "500", "trump_account_value": "9000"}),
                 **part11({"62": "40"})}
        self.assertEqual(schedule2_lines_2026(parts), {"5": "1040.00", "18": "150.00"})
        niit = form8960("single", year=2026, **{"1": "4000", "2": "6000", "4a": "12000", "4b": "-2000",
                                                "5a": "30000", "5b": "-5000", "9a": "1000", "9b": "1500",
                                                "agi": "205000", "form2555_42": "20000", "form2555_44": "3000"})
        self.assertEqual(niit["line_candidates"], {"schedule2.6": "836.00"})
        med = form8959("single", tax_year=2026, medicare_wages="150000", se_income="100000",
                       rrta_compensation="210000")
        self.assertEqual((med["line_candidates"]["schedule2.11"], med["line_candidates"]["schedule2.17b"]),
                         ("450.00", "90.00"))
        tips = unreported_tips([{"received": "1000", "reported": "0"}], reviewed=True, tax_year=2026)
        self.assertEqual(tips["schedule_2_line_16a"], Decimal("76.50"))
        uncollected = uncollected_tax([{"reason_code": "G", "wages": "10000"}], other_ss_wages="184500",
                                      reviewed=True, tax_year=2026)
        self.assertEqual(uncollected["schedule_2_line_16b"], Decimal("145.00"))
        # 15 = 5(1,040) + 6(836) + 11(450) = 2,326; 16c = 76.50 + 145 = 221.50;
        # 17d = 90; 20 = 221.50 + 90 + 150 = 461.50; 21 = 2,326 + 461.50 = 2,787.50.
        r = one(schedule2={"5": "1040", "6": "836", "11": "450", "17b": "90", "16a": "76.50",
                           "16b": "145", "18": "150"})
        s2 = r["schedule2"]
        self.assertEqual((s2["14"], s2["15"], s2["16c"], s2["17d"], s2["20"], s2["21"]),
                         ("0.00", "2326.00", "221.50", "90.00", "461.50", "2787.50"))
        self.assertEqual((r["form1040"]["17"], r["form1040"]["23"]), ("0.00", "2787.50"))
        self.assertEqual(r["form1040"]["24"], "6610.50")

    def test_schedule3_calculators_feed_the_printed_2026_lines(self):
        care = care_credit(expenses_by_person=["4000"], earned_income="50000", spouse_earned_income="0",
                           married_filing_jointly=False, agi="50000", qualifying_persons=1,
                           tax_liability_limit="9999", reviewed=True, tax_year=2026)
        self.assertEqual(care["line11"], Decimal("1050.00"))
        savers = savers_credit(filing_status="single",
                               persons={"a": {"iras": "3000", "deferrals": "0", "eligible": True}},
                               line4={"a": "0"}, line8_agi="26000", form1040_line18="900",
                               schedule3_credits="0", reviewed=True, tax_year=2026)
        self.assertEqual(savers["credit"], Decimal("400.00"))
        self.assertEqual(carryforward_2026(carryforward_from_2025="2500", limit_line2="1800",
                                           reviewed=True)["schedule3_line5a"], Decimal("1800.00"))
        amt = amt_credit(status_2024="single", line1="188100", line2="0", line3="0", line12="0",
                         line14="0", line16="50000", line19="0", line20="0", line22="99999",
                         line23="0", reviewed=True, tax_year=2026)
        self.assertEqual(amt["line25"], Decimal("24000.00"))
        adoption = adoption_credit([{"expenses": "20000"}], magi="285080", line18_1040="30000",
                                   reviewed=True, tax_year=2026)
        self.assertEqual(adoption["line18"], Decimal("3715.00"))
        mortgage = mortgage_interest_credit(interest_paid="1000", credit_rate_percent="20",
                                            credit_limit_line8="500", reviewed=True, tax_year=2026)
        self.assertEqual(mortgage["schedule3_line6g"], Decimal("200.00"))
        dc = dc_homebuyer_credit(carryforward_from_2025="500", tax_before_credits="300", reviewed=True,
                                 tax_year=2026)
        self.assertEqual(dc["schedule3_line6h"], Decimal("300.00"))
        # 7 = 24,000 + 3,715 + 200 + 300 = 28,215;
        # 8 = 1,050 + 400 + 1,800 + 28,215 = 31,465; 15 = 300.
        def text(value):
            return f"{Decimal(value):.2f}"
        r = one(schedule3={"2": text(care["line11"]), "4": text(savers["credit"]), "5a": "1800",
                           "6b": text(amt["line25"]), "6c": text(adoption["line18"]), "6g": "200",
                           "6h": "300", "10": "300"})
        s3 = r["schedule3"]
        self.assertEqual((s3["7"], s3["8"], s3["14"], s3["15"]),
                         ("28215.00", "31465.00", "0.00", "300.00"))
        self.assertEqual((r["form1040"]["20"], r["form1040"]["31"]), ("31465.00", "300.00"))

    def test_schedule_8812_part_ii_b_uses_schedule2_lines_16c_and_17c(self):
        # 2026 Schedule 8812 page 2 line 22: Schedule 1 line 15 + Schedule 2 line 16c + line 17c.
        # HOH wages 30,000 with three qualifying children puts the return in Part II-B with
        # line 16c = 12 + 8 = 20 and line 17c = 5, so line 22 = 25.
        r = form1040_from_data(
            filing_status="hoh", itemized=False, tax_year=2026,
            lines=dict(ZERO, **{"1z": "30000", "12e": "24150", "25d": "0"}),
            schedule2={"16a": "12", "16b": "8", "17c": "5"},
            child_credits={"filer_tins": ["valid_ssn"], "dependents": [dict(CHILD) for _ in range(3)],
                           "ss_medicare_withheld": "1000"},
            eic={"qualifying_children": 3, "earned_income": "30000", "investment_income": "0",
                 "attestations": ATTEST})
        sw = r["trace"]["schedule8812"]
        self.assertTrue(sw["part_ii_b_used"])
        self.assertEqual((r["schedule2"]["16c"], r["schedule2"]["17c"]), ("20.00", "5.00"))
        self.assertEqual((sw["lines"]["22"], sw["lines"]["23"]), ("25.00", "1025.00"))

    def test_schedule_3a_line_4_uses_schedule2_line_20(self):
        r = one(schedule2={"18": "100"}, education={"students": [STUDENT]}, schedule3a=ASK)
        self.assertEqual(r["schedule2"]["20"], "100.00")
        self.assertEqual(r["schedule3a"]["lines"]["4"], "100.00")
        self.assertEqual(r["form1040"]["29"], "1000.00")


class Print2026(unittest.TestCase):
    def test_schedule_2_and_3_print_in_2026_boxes(self):
        r = one(schedule2={"5": "100", "6": "50", "11": "30", "13c": "20", "17b": "10", "17c": "5",
                           "16a": "12", "16b": "8", "18": "15"},
                schedule3={"2": "100", "4": "50", "5a": "25", "6b": "10", "6c": "15", "6g": "5",
                           "6h": "7", "10": "300"})
        s2 = p26._schedule2(r, r["form1040"])
        p26._page_values("1040s2", s2)
        self.assertNotIn("2", s2)
        self.assertEqual(s2.get("3", "0.00"), "0.00")
        self.assertEqual((s2["6"], s2["11"], s2["17b"], s2["13c"], s2["17c"], s2["21"]),
                         ("50.00", "30.00", "10.00", "20.00", "5.00", "250.00"))
        s3 = p26._schedule3(r, r["form1040"])
        p26._page_values("1040s3", s3)
        self.assertEqual((s3["7"], s3["8"], s3["15"]), ("37.00", "212.00", "300.00"))
        missing = p26.not_printed(r, r["form1040"])
        for name in ("Form 5329", "Form 8960", "Form 8959", "Form 4137", "Form 8919",
                     "Form 2441", "Form 8880", "Form 5695", "Form 8801", "Form 8839",
                     "Form 8396", "Form 8859"):
            self.assertIn(name, missing)

    def test_print_refuses_untied_or_unsupported_lines(self):
        r = one(schedule2={"5": "100"}, schedule3={"2": "100"})
        r["form1040"]["23"] = "0.01"
        with self.assertRaisesRegex(PrintSetError, "does not tie"):
            p26._schedule2(r, r["form1040"])
        r = one(schedule2={"5": "100"})
        r["schedule2"]["17p"] = "1.00"        # 2025-only line: no 2026 box
        with self.assertRaisesRegex(PrintSetError, "no checked 2026 line"):
            p26._schedule2(r, r["form1040"])
        r = one(schedule3={"2": "100"})
        r["form1040"]["31"] = "0.01"
        with self.assertRaisesRegex(PrintSetError, "does not tie"):
            p26._schedule3(r, r["form1040"])
        r = one(schedule3={"2": "100"})
        r["schedule3"]["5b"] = "1.00"
        with self.assertRaisesRegex(PrintSetError, "no checked 2026 line"):
            p26._schedule3(r, r["form1040"])

    def test_schedule2_and_3_require_2026_total_lines(self):
        r = one(schedule2={"5": "100"})
        del r["schedule2"]["21"]
        with self.assertRaisesRegex(PrintSetError, "missing its 2026 total"):
            p26._schedule2(r, r["form1040"])
        r = one(schedule3={"2": "100"})
        del r["schedule3"]["15"]
        with self.assertRaisesRegex(PrintSetError, "missing its 2026 total"):
            p26._schedule3(r, r["form1040"])


if __name__ == "__main__":
    unittest.main()
