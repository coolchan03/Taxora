"""Form 709 and Form 709-NA tax year 2024: values from the pinned 2024 instructions only.

Sources (references/federal/irs/2024/, pinned in data/irs-2024-pdf-sha256.json):
  - i709--2024.pdf page 1: annual gift exclusion $18,000; noncitizen spouse annual exclusion
    $185,000 (additional $167,000); basic exclusion amount $13,610,000; basic credit $5,389,800.
  - i709--2024.pdf page 4: Annual Exclusion $18,000; noncitizen spouse $185,000.
  - i709--2024.pdf page 19: Table of Basic Exclusion and Credit Amounts ($13,610,000 /
    $5,389,800 for 2024).
  - i709--2024.pdf page 21: 2024 lifetime GST exemption is $13,610,000.
  - i709--2024.pdf page 22: Table for Computing Gift Tax (same bands as 2025).
  - i709na--2024.pdf page 1 and page 4: annual exclusion $18,000; noncitizen spouse $185,000;
    GST exemption $13,610,000 (page 13). f709--2024.pdf and f709na--2024.pdf Part II lines 1-19/15a.
Synthetic amounts only. No filing-readiness claim.
"""
import unittest
from decimal import Decimal as D

from taxora.form709_annual_exclusion import excluded_by_donee
from taxora.form709_return import build_form709
from taxora.form709_schedule_a_deductions import schedule_a_part4_deductions
from taxora.form709_schedule_a_part4 import schedule_a_part4
from taxora.form709_schedule_d import schedule_d
from taxora.form709_schedules_b_c import schedule_c
from taxora.form709_split_gifts import FACTS, split_schedule_a_part4
from taxora.form709_tax import gift_tax, tentative_tax
from taxora.form709na import gift_tax_return


def gift(donee="Child", amount="1018000.00", kind="other", **kw):
    return {"donee": donee, "amount": amount, "interest": "present", "kind": kind, **kw}


class GiftTax2024ValueTests(unittest.TestCase):
    def test_table_same_bands_and_2024_basic_credit(self):
        self.assertEqual(tentative_tax(D("1000000"), tax_year=2024), D("345800.00"))
        self.assertEqual(tentative_tax(D("1500000"), tax_year=2024), D("545800"))
        out = gift_tax(sched_a_line11_current_taxable="1000000", tax_year=2024)
        # 2024 basic credit amount is 5,389,800 (i709--2024 page 1 and page 19).
        self.assertEqual(out["7"], D("5389800.00"))
        self.assertEqual(out["12"], D("345800.00"))
        self.assertEqual(out["19"], D("0.00"))

    def test_2024_tax_above_credit(self):
        # Taxable gifts 15,000,000: 345,800 + 40% x 14,000,000 = 5,945,800;
        # credit 5,389,800 leaves 556,000 due. 2025 credit would leave less.
        out = gift_tax(sched_a_line11_current_taxable="15000000", tax_year=2024)
        self.assertEqual(out["6"], D("5945800.00"))
        self.assertEqual(out["15"], D("556000.00"))
        self.assertEqual(out["19"], D("556000.00"))

    def test_2025_credit_is_not_used_for_2024(self):
        out_2024 = gift_tax(sched_a_line11_current_taxable="15000000", tax_year=2024)
        out_2025 = gift_tax(sched_a_line11_current_taxable="15000000", tax_year=2025)
        self.assertEqual(out_2024["7"], D("5389800.00"))
        self.assertEqual(out_2025["7"], D("5541800.00"))
        self.assertNotEqual(out_2024["19"], out_2025["19"])

    def test_other_years_refused(self):
        for year in (2023, 2026):
            with self.assertRaisesRegex(ValueError, "2024 and 2025"):
                gift_tax(sched_a_line11_current_taxable="1", tax_year=year)
            with self.assertRaisesRegex(ValueError, "2024 and 2025"):
                tentative_tax(D("1"), tax_year=year)
            with self.assertRaisesRegex(ValueError, "2024 and 2025"):
                excluded_by_donee([{"donee": "A", "amount": "1", "interest": "present"}],
                                  tax_year=year)


class AnnualExclusion2024Tests(unittest.TestCase):
    def test_18000_per_donee(self):
        out = excluded_by_donee([
            {"donee": "A", "amount": "15000", "interest": "present"},
            {"donee": "A", "amount": "10000", "interest": "present"},
            {"donee": "B", "amount": "5000", "interest": "present"},
        ], tax_year=2024)
        self.assertEqual(out["A"]["excluded"], D("18000.00"))
        self.assertEqual(out["A"]["taxable_gifts"], D("7000.00"))
        self.assertEqual(out["B"]["taxable_gifts"], D("0.00"))

    def test_schedule_a_part4_uses_18000(self):
        r = schedule_a_part4(gifts=[{"donee": "Child", "amount": "118000.00",
                                     "interest": "present"}], reviewed=True, tax_year=2024)
        self.assertEqual((r["1"], r["2"], r["11"]), (D("118000.00"), D("18000.00"), D("100000.00")))
        r25 = schedule_a_part4(gifts=[{"donee": "Child", "amount": "118000.00",
                                       "interest": "present"}], reviewed=True)
        self.assertEqual(r25["2"], D("19000.00"))

    def test_split_gifts_use_2024_exclusion(self):
        elig = {fact: True for fact in FACTS}
        r = split_schedule_a_part4(
            gifts=[{"by": "self", "donee": "Child", "amount": "36000.00", "interest": "present"}],
            eligibility=elig, reviewed=True, tax_year=2024)
        # 36,000 split: 18,000 each, fully excluded on each 2024 return.
        self.assertEqual((r["1"], r["2"], r["11"]), (D("18000.00"), D("18000.00"), D("0.00")))


class ScheduleBAndC2024Tests(unittest.TestCase):
    def test_schedule_c_limit_is_13610000(self):
        r = schedule_c(line1="13610000.00", dsue_spouses=[], restored_exclusion="0",
                       reviewed=True, tax_year=2024)
        # 4 = 13,610,000 -> tentative tax 345,800 + 40% x 12,610,000 = 5,389,800.
        self.assertEqual(r["5"], D("5389800.00"))
        with self.assertRaisesRegex(ValueError, "13,610,000"):
            schedule_c(line1="13610000.01", dsue_spouses=[], restored_exclusion="0",
                       reviewed=True, tax_year=2024)
        # 2025 keeps its own cap.
        with self.assertRaisesRegex(ValueError, "13,990,000"):
            schedule_c(line1="13990000.01", dsue_spouses=[], restored_exclusion="0", reviewed=True)


class ScheduleD2024Tests(unittest.TestCase):
    def test_2024_gst_exemption_and_annual_exclusion(self):
        r = schedule_d(line1="13610000.00", line2="0", line5="0", line6="0",
                       items=[{"item": 1, "donee": "Grandchild", "value": "118000.00",
                               "nontaxable": "18000.00", "exemption": "0"}],
                       reviewed=True, tax_year=2024)
        self.assertEqual(r["rows"][0]["b"], D("100000.00"))
        self.assertEqual(r["total_gst_tax"], D("40000.00"))
        with self.assertRaisesRegex(ValueError, "13,610,000"):
            schedule_d(line1="13610000.01", line2="0", line5="0", line6="0", items=[],
                       reviewed=True, tax_year=2024)
        with self.assertRaisesRegex(ValueError, "18,000"):
            schedule_d(line1="13610000.00", line2="0", line5="0", line6="0",
                       items=[{"item": 1, "donee": "G", "value": "100000.00",
                               "nontaxable": "18000.00", "exemption": "0"},
                              {"item": 2, "donee": "G", "value": "100000.00",
                               "nontaxable": "0.01", "exemption": "0"}],
                       reviewed=True, tax_year=2024)


class Return7092024Tests(unittest.TestCase):
    def test_simple_2024_gift_covered_by_2024_credit(self):
        # 1,018,000 - 18,000 = 1,000,000 taxable; tax 345,800; 2024 credit 5,389,800.
        r = build_form709(gifts=[gift()], reviewed=True, tax_year=2024)
        self.assertEqual(r["tax_year"], 2024)
        self.assertEqual((r["schedule_a_part4"]["1"], r["schedule_a_part4"]["2"],
                          r["schedule_a_part4"]["11"]),
                         (D("1018000.00"), D("18000.00"), D("1000000.00")))
        p2 = r["part2"]
        self.assertEqual((p2["4"], p2["7"], p2["12"], p2["19"]),
                         (D("345800.00"), D("5389800.00"), D("345800.00"), D("0.00")))
        self.assertEqual(r["gift_tax_payable"], D("0.00"))
        self.assertEqual(r["schema"], "taxora/form709-return/2024/1")

    def test_2024_schedule_d_flows_to_lines_10_and_16(self):
        gst = {"line1": "13610000.00", "line2": "0", "line5": "0", "line6": "0",
               "items": [{"item": 1, "donee": "Grandchild", "value": "1000000.00",
                          "nontaxable": "0", "exemption": "0"}]}
        r = build_form709(gifts=[gift(donee="Grandchild")], gst=gst, reviewed=True, tax_year=2024)
        self.assertEqual((r["schedule_a_part4"]["10"], r["part2"]["16"], r["part2"]["19"]),
                         (D("400000.00"), D("400000.00"), D("400000.00")))

    def test_2024_marital_deduction_and_noncitizen_refusal(self):
        r = schedule_a_part4_deductions(
            gifts=[gift(kind="marital", spouse_us_citizen=True, treatment="nonterminable")],
            reviewed=True, tax_year=2024)
        self.assertEqual((r["1"], r["2"], r["4"], r["11"]),
                         (D("1018000.00"), D("18000.00"), D("1018000.00"), D("0.00")))
        with self.assertRaisesRegex(ValueError, "U.S. citizen"):
            schedule_a_part4_deductions(
                gifts=[{"donee": "Spouse", "amount": "100000", "interest": "present",
                        "kind": "marital", "spouse_us_citizen": False}],
                reviewed=True, tax_year=2024)


class Form709NA2024Tests(unittest.TestCase):
    def test_2024_annual_exclusion_and_no_credit(self):
        r = gift_tax_return(gifts=[
            {"donee": "Child", "value": "118000.00", "relation": "other", "present_interest": True},
        ], reviewed=True, tax_year=2024)
        self.assertEqual(r["tax_year"], 2024)
        self.assertEqual((r["schedule_a_part4"]["1"], r["schedule_a_part4"]["2"],
                          r["schedule_a_part4"]["3"]),
                         (D("118000.00"), D("18000.00"), D("100000.00")))
        # Tax on 100,000 = 23,800, no unified credit for a nonresident noncitizen.
        self.assertEqual((r["4"], r["10"]), (D("23800.00"), D("23800.00")))
        self.assertIn("f709na--2024.pdf", r["sources"])
        self.assertEqual(r["sources"]["f709na--2024.pdf"],
                         "44e92a88a6d54d3efaff44dfbe4a21b2df50c330d484633094309097ef62d6f3")

    def test_2024_noncitizen_spouse_exclusion_185000(self):
        # 200,000 gift to a noncitizen spouse: 185,000 excluded (i709na--2024 page 4), 15,000 taxable.
        r = gift_tax_return(gifts=[
            {"donee": "Spouse", "value": "200000.00", "relation": "noncitizen_spouse",
             "present_interest": True},
        ], reviewed=True, tax_year=2024)
        self.assertEqual((r["schedule_a_part4"]["2"], r["schedule_a_part4"]["3"]),
                         (D("185000.00"), D("15000.00")))
        # 2025 uses 190,000.
        r25 = gift_tax_return(gifts=[
            {"donee": "Spouse", "value": "200000.00", "relation": "noncitizen_spouse",
             "present_interest": True},
        ], reviewed=True)
        self.assertEqual(r25["schedule_a_part4"]["2"], D("190000.00"))
        self.assertIn("f709na--2025.pdf", r25["sources"])

    def test_other_years_refused(self):
        with self.assertRaisesRegex(ValueError, "2024 and 2025"):
            gift_tax_return(gifts=[], reviewed=True, tax_year=2023)


if __name__ == "__main__":
    unittest.main()
