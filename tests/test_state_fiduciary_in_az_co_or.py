"""2025 fiduciary returns: Indiana IT-41, Arizona 141AZ, Colorado DR 0105 and Oregon OR-41.

Rules and hand-worked examples are cited in each state's test class; official PDFs are pinned in
data/<state>-2025-sources-sha256.json and stored under the gitignored references/ folder.
"""
import io
import json
import os
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states, release_scope
from taxora.reference_files import reference_path
from taxora.state_az_fiduciary import compute_141az
from taxora.state_co_fiduciary import compute_dr0105
from taxora.state_in_fiduciary import compute_it41
from taxora.state_or_fiduciary import compute_or41

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})


class IndianaIt41Tests(unittest.TestCase):
    def test_main_return_balance_due(self):
        # 5 = 30,000 + 1,000; 9 = 31,000 - 500 - 2,500; 10 = 28,000 x 3% = 840; 12 = 840 + 25 = 865;
        # 15 = 300 + 100 = 400; 16 = 465; 19 = 465 + 47 + 12 = 524.
        r = compute_it41(federal_taxable_income=30000, additions=1000, us_obligation_interest=500,
                         non_indiana_income=2500, other_taxes=25, estimated_tax_paid=300, other_credits=100,
                         penalty=47, interest=12, reviewed=True)
        self.assertEqual((r["5"], r["9"], r["10"], r["12"], r["15"], r["16"], r["19"], r["20"]),
                         (31000, 28000, 840, 865, 400, 465, 524, 0))

    def test_refund_and_loss(self):
        r = compute_it41(federal_taxable_income=10000, estimated_tax_paid=500, reviewed=True)
        self.assertEqual((r["9"], r["10"], r["16"], r["20"]), (10000, 300, 0, 200))
        loss = compute_it41(federal_taxable_income=-5000, other_taxes=50, reviewed=True)
        self.assertEqual((loss["1"], loss["9"], loss["10"], loss["12"], loss["16"]), (-5000, -5000, 0, 50, 50))
        # 28,050 x 3% = 841.50 rounds half up to 842 (booklet p. 8 rounding rule).
        self.assertEqual(compute_it41(federal_taxable_income=28050, reviewed=True)["10"], 842)

    def test_refusals_and_switch(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            compute_it41(federal_taxable_income=1)
        with self.assertRaisesRegex(ValueError, "line 2 cannot be negative"):
            compute_it41(federal_taxable_income=1, additions=-1, reviewed=True)
        with self.assertRaisesRegex(ValueError, "enter a dollar amount"):
            compute_it41(federal_taxable_income="oops", reviewed=True)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_it41(federal_taxable_income=1, reviewed=True)


class Arizona141AZTests(unittest.TestCase):
    def test_printed_instruction_example_estate(self):
        # Instructions example (p. 17): federal taxable income 11,957; net adjustment -6,224 (2,476 non-AZ
        # bond interest less 8,700 U.S. interest); estate share -1,672 (26.86%), beneficiaries -4,552.
        # 11 = 11,957 - 1,672 = 10,285; 17 = 2.5% x 10,285 = 257.125 -> 257.
        r = compute_141az(federal_taxable_income=11957, fiduciary_adjustment=-6224,
                          beneficiary_adjustment_share=-4552, estimated_payments=200, arizona_withholding=50,
                          reviewed=True)
        self.assertEqual((r["8"], r["9"], r["10a"], r["10b"], r["11"], r["16"], r["17"]),
                         (-6224, -4552, 0, 1672, 10285, 10285, 257))
        self.assertEqual((r["20"], r["25"], r["27"], r["28"], r["29"], r["30"], r["31"]),
                         (257, 250, 250, 7, 0, 0, 0))

    def test_positive_adjustment_capital_gains_and_refund(self):
        # 10a positive split: adjustment 4,000 with 1,000 to beneficiaries -> 3,000 added to 10,000 = 13,000.
        # 15c = 10,000 - 3,000 = 7,000; 15d = 4,000 -> 15e = 1,000; 13 = 13,000; 16 = 12,000;
        # 17 = 300; payments 400 -> 25 = 400; refund 29 = 100; 30 = 40 -> 31 = 60.
        r = compute_141az(federal_taxable_income=10000, fiduciary_adjustment=4000,
                          beneficiary_adjustment_share=1000, legal_tender_loss=0, esbt_income=500,
                          total_net_capital_gain=10000, net_short_term_capital_gain=3000,
                          net_lt_gain_after_2011=4000, estimated_payments=400, apply_to_2026=40, reviewed=True)
        self.assertEqual((r["10a"], r["10b"], r["11"], r["13"]), (3000, 0, 13000, 13500))
        self.assertEqual((r["15c"], r["15e"], r["16"], r["17"]), (7000, 1000, 12500, 313))
        self.assertEqual((r["28"], r["29"], r["31"]), (0, 87, 47))

    def test_credit_floor_and_refusals(self):
        # Line 20 floors at zero when credits exceed the tax; a negative federal taxable income floors line 16.
        r = compute_141az(federal_taxable_income=-500, credit_other_states=10, credit_entity_tax=5, reviewed=True)
        self.assertEqual((r["16"], r["17"], r["20"]), (0, 0, 0))
        for error, kw in (
            ("reviewed", {"reviewed": False}),
            ("Schedule A", {"nonresident": True}),
            ("grantor trust", {"grantor_trust": True}),
            ("line 9", {"fiduciary_adjustment": 100, "beneficiary_adjustment_share": 150}),
            ("line 9", {"fiduciary_adjustment": -100, "beneficiary_adjustment_share": 10}),
            ("line 15d", {"total_net_capital_gain": 1000, "net_short_term_capital_gain": 500, "net_lt_gain_after_2011": 600}),
            ("line 26", {"estimated_payments": 100, "prior_refund_amended": 200}),
            ("line 30", {"estimated_payments": 100, "apply_to_2026": 200}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_141az(**{"federal_taxable_income": 1000, "reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_141az(federal_taxable_income=1, reviewed=True)


class ColoradoDR0105Tests(unittest.TestCase):
    def test_main_return_amount_owed(self):
        # 4 = 1,000 + 2,000 = 3,000; 7 = 1,500; 8 = 1,500; 10 = 1,500 - 500 = 1,000; 11 = 51,000;
        # 12 = 4.4% x 51,000 = 2,244; 19 = 100 + 50 = 150; 20 = 2,094; 22 = 2,094;
        # 43 = 1,000 + 500 + 100 = 1,600; 46 = 494 + 25 + 10 = 529; 47 = 0.
        r = compute_dr0105(federal_taxable_income=50000, business_meals_addback=1000, other_additions=2000,
                           other_subtractions=1500, modifications_to_beneficiaries=500, credits_schedule_g=100,
                           enterprise_zone_credit=50, estimated_payments=1000, colorado_withholding=500,
                           lottery_withholding=100, penalty=25, interest=10, reviewed=True)
        self.assertEqual((r["4"], r["7"], r["8"], r["10"], r["11"], r["12"], r["19"], r["22"]),
                         (3000, 1500, 1500, 1000, 51000, 2244, 150, 2094))
        self.assertEqual((r["43"], r["46"], r["47"], r["48"], r["49"]), (1600, 529, 0, 0, 0))

    def test_overpayment_and_negative_income(self):
        # 22 = 2,094; 43 = 3,000; 47 = 906; 48 = 200 -> 49 = 706.
        r = compute_dr0105(federal_taxable_income=50000, business_meals_addback=1000, other_additions=2000,
                           other_subtractions=1500, modifications_to_beneficiaries=500, credits_schedule_g=100,
                           enterprise_zone_credit=50, estimated_payments=3000, apply_to_2026=200, reviewed=True)
        self.assertEqual((r["22"], r["43"], r["46"], r["47"], r["49"]), (2094, 3000, 0, 906, 706))
        negative = compute_dr0105(federal_taxable_income=-1000, reviewed=True)
        self.assertEqual((negative["11"], negative["12"], negative["22"], negative["46"], negative["47"], negative["49"]),
                         (-1000, 0, 0, 0, 0, 0))
        # Negative modification shared with a beneficiary: 20,000 - 700 = 19,300 x 4.4% = 849.20 -> 849.
        shared = compute_dr0105(federal_taxable_income=20000, other_subtractions=1000,
                                modifications_to_beneficiaries=-300, reviewed=True)
        self.assertEqual((shared["8"], shared["10"], shared["11"], shared["12"]), (-1000, -700, 19300, 849))

    def test_refusals_and_switch(self):
        for error, kw in (
            ("reviewed", {"reviewed": False}),
            ("Schedule E", {"nonresident": True}),
            ("line 9", {"other_subtractions": 1000, "modifications_to_beneficiaries": 300}),
            ("line 9", {"other_subtractions": 1000, "modifications_to_beneficiaries": -1200}),
            ("line 19", {"federal_taxable_income": 10000, "credits_schedule_g": 500}),
            ("lines 44-45", {"federal_taxable_income": 10000, "estimated_payments": 1000, "penalty": 5}),
            ("line 48", {"federal_taxable_income": 10000, "estimated_payments": 1000, "apply_to_2026": 600}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_dr0105(**{"federal_taxable_income": 1000, "reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_dr0105(federal_taxable_income=1, reviewed=True)


class OregonOR41Tests(unittest.TestCase):
    def test_distribution_and_subtracted_adjustment(self):
        # OR-41 instructions: 2 = Sch B line 15 + Sch 1 line 6 = 8,000; 2b = 8,000; 3 = 8,000/20,000 = 40.0000%;
        # Sch 2 line 8 = lesser of 6,000 and the 8,500 cap = 6,000; subtractions 6,000+300+200 = 6,500;
        # additions 400+100+50 = 550; 19 = 5,950 subtracted; 5a = 5,950 x 40% = 2,380; 5b = 3,570;
        # 6 = 8,000 - 2,380 = 5,620; 7 = 12,000 - 3,570 = 8,430;
        # tax: 209 + 6.75% x (8,430 - 4,400) = 209 + 272.025 = 481.025 -> 481.
        r = compute_or41(distributable_net_income=20000, fiduciary_taxable_income=12000,
                         federal_distribution_deduction=8000, federal_income_tax_paid=6000,
                         us_obligation_interest=300, other_subtractions=200,
                         oregon_tax_deducted_federal=400, other_state_interest=100, other_additions=50,
                         standard_credits=100, oregon_withholding=200, prior_payments=100, penalty=10,
                         interest=5, reviewed=True)
        self.assertEqual((r["1"], r["2"], r["2b"], r["3"], r["4"]), (20000, 8000, 8000, Decimal("40.0000"), 12000))
        self.assertEqual((r["sch2_8"], r["sch2_12"], r["sch2_18"], r["sch2_19"], r["adjustment_added"]),
                         (6000, 6500, 550, 5950, False))
        self.assertEqual((r["5"], r["5a"], r["5b"], r["6"], r["7"], r["8"]), (5950, 2380, 3570, 5620, 8430, 481))
        self.assertEqual((r["11"], r["13"], r["15"], r["21"], r["22"], r["23"], r["26"], r["27"]),
                         (481, 381, 381, 300, 81, 0, 96, 0))

    def test_added_adjustment_and_federal_tax_subtraction_caps(self):
        # No federal tax paid; Oregon tax deducted on the federal return 1,000 -> addition 1,000.
        # 7 = 6,000 + 1,000 = 7,000; tax = 209 + 6.75% x 2,600 = 384.50 -> 385.
        r = compute_or41(distributable_net_income=6000, fiduciary_taxable_income=6000,
                         oregon_tax_deducted_federal=1000, reviewed=True)
        self.assertEqual((r["sch2_19"], r["adjustment_added"], r["5b"], r["7"], r["8"]), (1000, True, 1000, 7000, 385))
        # Cap table (OR-41 instructions, Schedule 2 line 8): 125,000 -> 6,800; 130,000 -> 5,100;
        # 135,000 -> 3,400; 140,000 -> 1,700; 145,000 -> 0; the lesser of the cap or federal tax paid.
        for income, cap in ((124999, 8500), (125000, 6800), (130000, 5100), (135000, 3400), (140000, 1700), (145000, 0)):
            with self.subTest(income):
                self.assertEqual(compute_or41(distributable_net_income=income, fiduciary_taxable_income=income,
                                              federal_income_tax_paid=9000, reviewed=True)["sch2_8"], cap)
        self.assertEqual(compute_or41(distributable_net_income=100000, fiduciary_taxable_income=100000,
                                      federal_income_tax_paid=2000, reviewed=True)["sch2_8"], 2000)

    def test_top_bracket_reduced_rate_and_kicker_donation(self):
        # 7 = 150,000: 10,627 + 9.9% x 25,000 = 13,102.
        r = compute_or41(distributable_net_income=150000, fiduciary_taxable_income=150000, reviewed=True)
        self.assertEqual(r["8"], 13102)
        # Reduced-rate tax 200 with the NLTCG box adds to line 8: 13,102 + 200 = 13,302.
        r = compute_or41(distributable_net_income=150000, fiduciary_taxable_income=150000,
                         reduced_rate_tax=200, nltcg=True, reviewed=True)
        self.assertEqual((r["9"], r["11"]), (200, 13302))
        # Kicker donation: line 19 must be 0 and line 29 carries the donated amount.
        r = compute_or41(distributable_net_income=10000, fiduciary_taxable_income=10000,
                         oregon_surplus_credit=0, donate_kicker=True, kicker_donated=150, reviewed=True)
        self.assertEqual((r["19"], r["29"]), (0, 150))

    def test_refusals_and_switch(self):
        for error, kw in (
            ("reviewed", {"reviewed": False}),
            ("Schedule OR-SCH-P", {"nonresident": True}),
            ("line 6", {"distributed_changes": 100}),
            ("line 5a", {"distributable_net_income": 1000, "fiduciary_taxable_income": 1000, "federal_distribution_deduction": 100,
                         "tax_exempt_income_deducted": 900, "us_obligation_interest": 900}),
            ("line 9: check", {"distributable_net_income": 1000, "fiduciary_taxable_income": 1000, "reduced_rate_tax": 50}),
            ("line 9: enter", {"distributable_net_income": 1000, "fiduciary_taxable_income": 1000, "nltcg": True}),
            ("line 19", {"oregon_surplus_credit": 100, "donate_kicker": True, "kicker_donated": 100}),
            ("line 29", {"kicker_donated": 100}),
            ("line 2 cannot be negative", {"federal_distribution_deduction": -1}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_or41(**{"distributable_net_income": 5000, "fiduciary_taxable_income": 5000, "reviewed": True, **kw})
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            compute_or41(distributable_net_income=1, fiduciary_taxable_income=1, reviewed=True)


class FiduciaryPrintAndEntryTests(unittest.TestCase):
    REFS = {
        "IN": ("US-IN", "IT41_2025.pdf", "IN IT-41"),
        "AZ": ("US-AZ", "141AZ_2025.pdf", "AZ Form 141AZ"),
        "CO": ("US-CO", "DR0105_2025.pdf", "CO DR 0105"),
        "OR": ("US-OR", "OR41_2025.pdf", "OR Form OR-41"),
    }
    KEYS = {"IN": "IN-IT41", "AZ": "AZ-141AZ", "CO": "CO-105", "OR": "OR-41"}

    def test_maps_are_pinned_unique_and_reachable_from_entry_screens(self):
        for code, (folder, filename, form) in self.REFS.items():
            with self.subTest(code):
                self.assertIn(form, entry_states.FORMS)
                pins = json.loads((ROOT / "data" / f"{code.lower()}-2025-sources-sha256.json").read_text(encoding="utf-8"))
                pins = {row["sha256"] for row in pins["files"]}
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{self.KEYS[code]}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                self.assertEqual(data["file"], filename)
                self.assertIn(data["sha256"], pins)
                boxes = [json.dumps(box) for box in data["lines"].values()]
                self.assertEqual(len(boxes), len(set(boxes)), "two lines share a box")
                self.assertGreaterEqual(len(boxes), 20)

    def test_rendered_forms_carry_the_amounts_and_review_stamp(self):
        results = {
            "IN": compute_it41(federal_taxable_income=30000, additions=1000, us_obligation_interest=500,
                               non_indiana_income=2500, other_taxes=25, estimated_tax_paid=300, other_credits=100,
                               penalty=47, interest=12, reviewed=True),
            "AZ": compute_141az(federal_taxable_income=11957, fiduciary_adjustment=-6224,
                                beneficiary_adjustment_share=-4552, estimated_payments=200, arizona_withholding=50,
                                reviewed=True),
            "CO": compute_dr0105(federal_taxable_income=50000, business_meals_addback=1000, other_additions=2000,
                                 other_subtractions=1500, modifications_to_beneficiaries=500, credits_schedule_g=100,
                                 enterprise_zone_credit=50, estimated_payments=1000, colorado_withholding=500,
                                 lottery_withholding=100, penalty=25, interest=10, reviewed=True),
            "OR": compute_or41(distributable_net_income=20000, fiduciary_taxable_income=12000,
                               federal_distribution_deduction=8000, federal_income_tax_paid=6000,
                               us_obligation_interest=300, other_subtractions=200,
                               oregon_tax_deducted_federal=400, other_state_interest=100, other_additions=50,
                               standard_credits=100, oregon_withholding=200, prior_payments=100, penalty=10,
                               interest=5, reviewed=True),
        }
        expected = {"IN": ("31000", "28000", "840", "524"), "AZ": ("11957", "1672", "10285", "257"),
                    "CO": ("51000", "2244", "2094", "529"), "OR": ("20000", "2380", "8430", "481", "96")}
        for code, (folder, filename, form) in self.REFS.items():
            with self.subTest(code):
                template = reference_path("state-local", folder, "2025", filename)
                if not template.exists():
                    self.skipTest("official fiduciary PDFs are not in this checkout (references/ is gitignored)")
                with ON:
                    pdf, printed = print_states.fill(form, template, results[code])
                text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
                self.assertIn("TAXORA REVIEW COPY", text)
                for value in expected[code]:
                    self.assertIn(value, text)
                if code == "OR":
                    self.assertIn("0000", text)                     # line 3 percentage 40.0000

    def test_entry_screens_compute(self):
        with ON:
            self.assertIn("IN IT-41", entry_states.FORMS)
            fields = entry_states.fields("IN IT-41")
            self.assertEqual(fields[0].name, "federal_taxable_income")
            out = entry_states.compute("IN IT-41", {"federal_taxable_income": "10000", "estimated_tax_paid": "500", "reviewed": "1"})
            self.assertEqual(out["20"], 200)
            out = entry_states.compute("CO DR 0105", {"federal_taxable_income": "10000", "reviewed": "1"})
            self.assertEqual(out["12"], 440)


if __name__ == "__main__":
    unittest.main()
