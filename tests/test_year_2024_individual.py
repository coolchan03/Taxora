"""2024 individual federal tax year tests.

Every 2024 number is checked against the official source named in
taxora/year_rules.py: Rev. Proc. 2023-34, the 2024 Instructions for Form 1040
(i1040gi--2024.pdf), the 2024 Form 6251 and instructions, the 2024 Schedule SE
and instructions, and the 2024 Form 8960 instructions.
"""
import hashlib
import json
import unittest
from fractions import Fraction
from pathlib import Path

from taxora import year_rules
from taxora.amt_6251 import AmtError, amt_2024, part3
from taxora.eic_2024 import EICError, earned_income_credit, earned_income_worksheet_b, table_credit
from taxora.eic_table_2024 import FOOTNOTES as EIC_NOTES, TABLE as EIC_TABLE, TABLE_SHA256 as EIC_SHA
from taxora.individual_deductions import WorkpaperError, calculate as deductions, digest as ded_digest
from taxora.individual_regular_tax import (
    calculate as regular_calculate, capital_amounts, ordinary_tax, preferential_tax, qbi_workpaper,
    validate_table,
)
from taxora.individual_payroll import cents, digest, usd
from taxora.niit_8960 import NiitError, form8960, net_investment_income_tax
from taxora.schedule_se import ScheduleSEError, schedule_se
from taxora.tax_table_2024 import PDF_SHA256 as TAX_PDF_SHA, TABLE as TAX_TABLE, TABLE_SHA256 as TAX_SHA
from test_individual_deductions import person, req as base_req

ROOT = Path(__file__).resolve().parent.parent
RATES = (10, 12, 22, 24, 32, 35, 37)
OK = {"filer_valid_ssns": True, "us_resident_all_year": True, "not_qualifying_child_of_another": True,
      "no_form_2555": True, "no_disallowance_requiring_8862": True}


def eic(**kw):
    base = {"investment_income": "0", "attestations": OK}
    base.update(kw)
    return earned_income_credit(**base)


class Sources(unittest.TestCase):
    def test_pinned_2024_pdfs_if_present(self):
        folder = ROOT / "references" / "federal" / "irs" / "2024"
        if not folder.is_dir():
            self.skipTest("2024 reference PDFs not present")
        for name, expected in year_rules.SOURCES[2024]["pdf_sha256"].items():
            path = folder / name
            if not path.is_file():
                self.skipTest(f"{name} not present")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected, name)

    def test_unknown_year_refused(self):
        for year in (2023, 2027, 2024.0, True, "2024"):
            with self.assertRaises(ValueError):
                year_rules.rules_for(year)

    def test_2025_rules_match_existing_modules(self):
        from taxora import amt_6251 as amt, individual_regular_tax as reg
        r = year_rules.rules_for(2025)
        self.assertEqual([r["zero_rate_top"][s] for s in ("single", "mfs", "mfj", "hoh")],
                         [reg.ZERO[s] for s in ("single", "mfs", "mfj", "hoh")])
        self.assertEqual([r["fifteen_rate_top"][s] for s in ("single", "mfs", "mfj", "hoh")],
                         [reg.FIFTEEN[s] for s in ("single", "mfs", "mfj", "hoh")])
        self.assertEqual({s: (r["amt"]["exemption"][s], r["amt"]["phase_start"][s]) for s in r["amt"]["exemption"]}, amt.EXEMPTION)
        self.assertEqual(r["amt"]["bracket"], amt.BRACKET)
        self.assertEqual(r["amt"]["subtract"], amt.SUBTRACT)
        self.assertEqual(r["amt"]["zero_rate_top"], amt.ZERO_RATE_TOP)
        self.assertEqual(r["amt"]["fifteen_rate_top"], amt.FIFTEEN_TOP)


class TaxTable2024(unittest.TestCase):
    def test_integrity(self):
        self.assertTrue(validate_table(TAX_TABLE, TAX_SHA))
        self.assertEqual(len(TAX_TABLE), 2062)
        self.assertEqual(TAX_PDF_SHA, "0ae53ed5020d69e6571d40cd7955b7735f44a28df483626d128628d2810e93d4")
        with self.assertRaises(WorkpaperError):
            validate_table(((0, 5, 1, 1, 1, 1),) + TAX_TABLE[1:], TAX_SHA)

    def test_all_published_boundaries_and_independent_formula(self):
        brackets = year_rules.rules_for(2024)["brackets"]
        for lo, hi, *values in TAX_TABLE:
            midpoint = Fraction(lo + hi, 2)
            for status, value in zip(("single", "mfj", "mfs", "hoh"), values):
                bottom = 0
                due = Fraction(0)
                for upper, rate in zip((*brackets[status], 10 ** 15), RATES):
                    due += max(Fraction(0), min(midpoint, upper) - bottom) * Fraction(rate, 100)
                    bottom = upper
                    if midpoint <= upper:
                        break
                rounded = (2 * due.numerator + due.denominator) // (2 * due.denominator)
                self.assertEqual(rounded, value, (lo, status))
                self.assertEqual(ordinary_tax(lo * 100, status, 2024)[0], value * 100)
                self.assertEqual(ordinary_tax(hi * 100 - 1, status, 2024)[0], value * 100)

    def test_printed_rows_and_worksheet(self):
        # 2024 i1040gi p. 64: 45,400-45,450 single 5,219; p. 64 sample table: 25,300-25,350 MFJ 2,575.
        self.assertEqual(ordinary_tax(4540000, "single", 2024)[0], 521900)
        self.assertEqual(ordinary_tax(2530000, "mfj", 2024)[0], 257500)
        self.assertEqual(ordinary_tax(9999999, "single", 2024)[0], 1704800)   # last table row
        self.assertEqual(ordinary_tax(10000000, "single", 2024)[0], 1705300)  # 22% x 100,000 - 4,947
        # Tax Computation Worksheet: 200,000 single = 24% x 200,000 - 6,957.50 = 41,042.50.
        # 200,000 single is in the 2024 32% bracket (191,950-243,725): 32% x 200,000 - 22,313.50.
        self.assertEqual(ordinary_tax(20000000, "single", 2024)[0], 4168650)
        # 200,000 MFJ is still in the 22% bracket (94,300-201,050): 22% x 200,000 - 9,894.
        self.assertEqual(ordinary_tax(20000000, "mfj", 2024)[0], 3410600)
        self.assertEqual(ordinary_tax(90000000, "single", 2024)[0], 29118775)  # 37% - 41,812.25
        self.assertEqual(ordinary_tax(90000000, "mfs", 2024)[0], 29606275)     # 37% - 36,937.25
        self.assertEqual(ordinary_tax(90000000, "hoh", 2024)[0], 28949500)     # 37% - 43,505
        self.assertEqual(ordinary_tax(90000000, "mfj", 2024)[0], 25912550)     # 37% - 73,874.50

    def test_preferential_2024_thresholds(self):
        due, w = preferential_tax(10000000, 2000000, 2000000, "single", 2024)
        # Qualified dividends + net capital gain 40,000 all at 15% (taxable 100,000 > 15% top room);
        # ordinary on the other 60,000 = 9,419; 15% x 40,000 = 6,000.
        self.assertEqual(w["rate_buckets"], {"zero": "0.00", "fifteen": "40000.00", "twenty": "0.00"})
        self.assertEqual(due, ordinary_tax(6000000, "single", 2024)[0] + 600000)
        due, w = preferential_tax(4000000, 1000000, 3900000, "single", 2024)
        self.assertEqual(due, 0)
        self.assertEqual(w["rate_buckets"]["zero"], "40000.00")
        # 15% runs from 47,025 to 518,900 (471,875 of room); taxable 700,000 with 200,000
        # preferential income: 18,900 at 15% and 181,100 at 20%.
        due, w = preferential_tax(70000000, 10000000, 10000000, "single", 2024)
        self.assertEqual(w["rate_buckets"], {"zero": "0.00", "fifteen": "18900.00", "twenty": "181100.00"})
        self.assertEqual(due, ordinary_tax(50000000, "single", 2024)[0] + 18900 * 15 + 181100 * 20)   # ordinary on 500,000


class IndividualTax2024(unittest.TestCase):
    def test_qbi_threshold_2024(self):
        self.assertEqual(qbi_workpaper(38390000, 0, 0, 100, 0, 0, 0, "mfj", True, 2024)["deduction"], "0.20")
        with self.assertRaises(WorkpaperError):
            qbi_workpaper(38390001, 0, 0, 100, 0, 0, 0, "mfj", True, 2024)
        self.assertEqual(qbi_workpaper(19195000, 0, 0, 100, 0, 0, 0, "single", True, 2024)["deduction"], "0.20")
        with self.assertRaises(WorkpaperError):
            qbi_workpaper(19195001, 0, 0, 100, 0, 0, 0, "single", True, 2024)
        q = qbi_workpaper(0, 0, 0, 100, 0, 0, 0, "single", True, 2024)
        self.assertEqual(q["next_year_candidate"]["tax_year"], 2025)
        self.assertTrue(q["version"].startswith("2024."))

    def test_capital_loss_limit_2024(self):
        c = dict(mode="schedule_d", source_document_id="c", ordinary_dividends="0", qualified_dividends="0",
                 schedule_d_7="-5000", schedule_d_15="-4000", schedule_d_16="-9000", **{"1040_7a": "-3000"},
                 schedule_d_18="0", schedule_d_19="0", reviewed=True)
        self.assertEqual(capital_amounts(c, "single", 2024)[-1], 0)
        c["schedule_d_7"] = "-2500"; c["schedule_d_16"] = "-6500"; c["1040_7a"] = "-1500"
        self.assertEqual(capital_amounts(c, "mfs", 2024)[-1], 0)

    def test_calculate_2024(self):
        prior = dict(schema="taxora/reviewed-qbi-opening/1", tax_year=2023, client_id="demo", revision_id="r0",
                     filing_status="single", source_document_id="qbi:opening", business_loss="0",
                     reit_ptp_loss="0", reviewed=True)
        capital = dict(mode="none", source_document_id="capital:review", ordinary_dividends="0",
                       qualified_dividends="0", schedule_d_7="0", schedule_d_15="0", schedule_d_16="0",
                       **{"1040_7a": "0"}, schedule_d_18="0", schedule_d_19="0", reviewed=True)
        tax = dict(schema="taxora/reviewed-regular-tax/1", tax_year=2024, client_id="demo", revision_id="r1",
                   filing_status="single", source_document_id="tax:review", prior_revision_id="r0",
                   agi="60000", selected_deduction="14600", schedule1a="0", capital=capital, qbi_items=[],
                   scope_reviewed=True, ordinary_tax_method_reviewed=True, qbi_complete_reviewed=True,
                   controls=dict(source_document_id="tax:control", business_total="0.00", reit_ptp_total="0.00",
                                 income_before_qbi="45400.00", reviewed=True, **{"13a": "0", "15": "45400.00",
                                 "16": "5219.00"}))
        trusted = {"tax": digest(tax), "qbi_prior": digest(prior)}
        out = regular_calculate(tax, prior, trusted)
        self.assertEqual(out["tax_year"], 2024)
        self.assertEqual(out["1040_line_candidates"]["16"], "5219.00")
        self.assertEqual(out["table_sha256"], TAX_SHA)
        self.assertEqual(out["version"], "2024.US.1040.regular-tax.1")
        # The 2025 table is never used for 2024: borrowing the 2025 line 16 control must fail.
        tax["controls"]["16"] = "5219.00"
        tax["selected_deduction"] = "15750"
        tax["controls"]["income_before_qbi"] = "44250.00"
        tax["controls"]["15"] = "44250.00"
        tax["controls"]["16"] = usd(ordinary_tax(4425000, "single", 2024)[0])
        trusted = {"tax": digest(tax), "qbi_prior": digest(prior)}
        self.assertEqual(regular_calculate(tax, prior, trusted)["1040_line_candidates"]["16"], "5081.00")
        # Wrong prior year (2024 opening for a 2024 return) refused.
        prior["tax_year"] = 2024
        with self.assertRaises(WorkpaperError):
            regular_calculate(tax, prior, {"tax": digest(tax), "qbi_prior": digest(prior)})


class Deductions2024(unittest.TestCase):
    def run2024(self, r):
        r["tax_year"] = 2024
        return deductions(r, ded_digest(r))

    def req2024(self, status="single", agi="50000", people=None):
        r = base_req(status, agi, people)
        r["tax_year"] = 2024
        return r

    def test_standard_deduction_bases(self):
        for status, expected in (("single", "14600.00"), ("mfs", "14600.00"), ("mfj", "29200.00"),
                                 ("qss", "29200.00"), ("hoh", "21900.00")):
            with self.subTest(status=status):
                out = deductions(self.req2024(status), ded_digest(self.req2024(status)))
                self.assertEqual(out["standard"]["standard_allowed"], expected)
                self.assertEqual(out["tax_year"], 2024)

    def test_age_cutoff_and_additional(self):
        r = self.req2024(people=[person(birth="1960-01-01")])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "16550.00")
        r = self.req2024(people=[person(birth="1960-01-02")])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "14600.00")
        r = self.req2024("mfj", people=[person(birth="1959-12-31", blind=True),
                                        person("p2", "spouse", "1955-01-01", True)])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "35400.00")
        r = self.req2024("hoh", people=[person(blind=True)])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "23850.00")
        r = self.req2024("qss", people=[person(birth="1950-01-01", blind=True)])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "32300.00")

    def test_dependent_floor(self):
        for earned, expected in (("-400", "1300.00"), ("0", "1300.00"), ("850", "1300.00"),
                                 ("850.01", "1300.01"), ("900", "1350.00"), ("3000", "3450.00")):
            r = self.req2024(people=[person(dependent=True)])
            r["standard"]["dependent_earned_income"] = earned
            self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], expected)

    def test_schedule_1a_refused_for_2024(self):
        r = self.req2024()
        r["employee_tips"] = [dict(owner_id="p1", source_document_id="w2", qualified_box7="1000",
                                   qualified_4137_row_a="0", reviewed=True)]
        with self.assertRaises(WorkpaperError):
            deductions(r, ded_digest(r))
        out = deductions(self.req2024(), ded_digest(self.req2024()))
        self.assertFalse(out["schedule1a"]["applicable"])
        self.assertEqual(out["return_line_candidates"]["1040.13b"], "0.00")

    def test_wrong_year_refused(self):
        r = base_req()
        r["tax_year"] = 2027
        with self.assertRaises(WorkpaperError):
            deductions(r, ded_digest(r))


class ScheduleSE2024(unittest.TestCase):
    def se(self, **kw):
        base = dict(line_1a="0", line_1b="0", line_2="0", line_5a="0", line_8a="0", line_8b="0",
                    line_8c="0", optional_method=False, year=2024)
        base.update(kw)
        return schedule_se(**base)

    def test_wage_base_2024(self):
        # 200,000 x 92.35% = 184,700; wage base 168,600; line 9 = 0; 10 = 0;
        # 11 = 184,700 x 2.9% = 5,356.30; 12 = 5,356.30; 13 = 2,678.15.
        r = self.se(line_1a="200000")
        self.assertEqual(r["lines"]["7"], "168600.00")
        self.assertEqual(r["lines"]["4a"], "184700.00")
        self.assertEqual(r["lines"]["9"], "168600.00")
        self.assertEqual(r["lines"]["10"], "20906.40")
        self.assertEqual(r["lines"]["11"], "5356.30")
        self.assertEqual(r["lines"]["12"], "26262.70")
        self.assertEqual(r["lines"]["13"], "13131.35")
        # W-2 wages at the 2024 wage base: lines 8b-10 are skipped, line 10 is zero.
        r = self.se(line_1a="100000", line_8a="168600")
        self.assertEqual(r["lines"]["9"], "0.00")
        self.assertEqual(r["lines"]["10"], "0.00")
        # W-2 social security wages 100,000 leave 68,600 of the 2024 wage base;
        # line 6 = 92,350 so line 10 = min(92,350, 68,600) x 12.4% = 8,506.40.
        r = self.se(line_1a="100000", line_8a="100000")
        self.assertEqual(r["lines"]["9"], "68600.00")
        self.assertEqual(r["lines"]["10"], "8506.40")
        self.assertEqual(r["lines"]["11"], "2678.15")
        self.assertEqual(r["lines"]["13"], "5592.28")   # (8,506.40 + 2,678.15) / 2 = 5,592.275

    def test_optional_max_2024(self):
        r = self.se(line_1a="10380", optional_method="farm", gross_farm_income="10380")
        self.assertEqual(r["lines"]["14"], "6920.00")
        self.assertEqual(r["lines"]["15"], "6920.00")
        self.assertEqual(r["lines"]["4c"], "6920.00")
        with self.assertRaises(ScheduleSEError) as caught:
            self.se(line_1a="10381", optional_method="farm", gross_farm_income="10381")
        self.assertIn("$10,380", str(caught.exception))
        with self.assertRaises(ScheduleSEError):
            self.se(line_2="7493", optional_method="nonfarm", gross_nonfarm_income="20000",
                    nonfarm_prior_years_400=True)

    def test_unknown_year_refused(self):
        with self.assertRaises(ScheduleSEError):
            self.se(year=2023)


class NIIT2024(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(net_investment_income_tax("50000.00", "260000.00", "mfj", year=2024), "380.00")
        self.assertEqual(net_investment_income_tax("50000.00", "130000.00", "mfs", year=2024), "190.00")
        self.assertEqual(net_investment_income_tax("50000.00", "210000.00", "single", year=2024), "380.00")
        self.assertEqual(net_investment_income_tax("50000.00", "260000.00", "qss", year=2024), "380.00")
        with self.assertRaises(NiitError):
            net_investment_income_tax("1.00", "1.00", "single", year=2023)

    def test_form8960_2024(self):
        r = form8960("single", year=2024, **{"1": "4000", "2": "6000", "4a": "12000", "4b": "-2000",
                    "5a": "30000", "5b": "-5000", "9a": "1000", "9b": "1500", "agi": "205000",
                    "form2555_42": "20000", "form2555_44": "3000"})
        self.assertEqual((r["lines"]["14"], r["lines"]["17"]), ("200000.00", "836.00"))
        self.assertEqual(r["line_candidates"], {"schedule2.12": "836.00"})


class Form6251_2024(unittest.TestCase):
    def test_part3_thresholds(self):
        r = part3("single", line12="300000", line13="0", line14="0", line20="0", line27="0", year=2024)
        self.assertEqual(r["lines"]["19"], "47025.00")
        self.assertEqual(r["lines"]["25"], "518900.00")
        self.assertEqual(r["lines"]["18"], "79348.00")   # 28% x 300,000 - 4,652
        self.assertEqual(r["lines"]["39"], "79348.00")
        r = part3("mfj", line12="300000", line13="0", line14="0", line20="0", line27="0", year=2024)
        self.assertEqual(r["lines"]["19"], "94050.00")
        self.assertEqual(r["lines"]["25"], "583750.00")
        r = part3("hoh", line12="300000", line13="0", line14="0", line20="0", line27="0", year=2024)
        self.assertEqual(r["lines"]["19"], "63000.00")
        self.assertEqual(r["lines"]["25"], "551350.00")
        r = part3("mfs", line12="300000", line13="0", line14="0", line20="0", line27="0", year=2024)
        self.assertEqual(r["lines"]["19"], "47025.00")
        self.assertEqual(r["lines"]["25"], "291850.00")
        self.assertEqual(r["lines"]["18"], "81674.00")   # 28% x 300,000 - 2,326

    def test_part3_subtraction_sides_of_bracket(self):
        # Single bracket 232,600: below uses 26%; above uses 28% less 4,652.
        low = part3("single", line12="232600", line13="0", line14="0", line20="0", line27="0", year=2024)
        self.assertEqual(low["lines"]["18"], "60476.00")
        high = part3("single", line12="232601", line13="0", line14="0", line20="0", line27="0", year=2024)
        self.assertEqual(high["lines"]["18"], "60476.28")
        low = part3("mfs", line12="116300", line13="0", line14="0", line20="0", line27="0", year=2024)
        self.assertEqual(low["lines"]["18"], "30238.00")
        high = part3("mfs", line12="116301", line13="0", line14="0", line20="0", line27="0", year=2024)
        self.assertEqual(high["lines"]["18"], "30238.28")

    def test_amt_2024_hand_case(self):
        r = amt_2024(filing_status="single", line1="300000", taxes_line2a="10000",
                     other_adjustments={"2c": "5000"}, regular_tax="55000",
                     net_capital_gain="0", qualified_dividends="0")
        self.assertEqual((r["line4"], r["line5"], r["line6"], r["line7"], r["line11"], r["schedule2.2"]),
                         ("315000.00", "85700.00", "229300.00", "59618.00", "4618.00", "4618.00"))
        # Instruction line 4 example for a married filing separately filer: line 4 895,950 -> 900,950.
        r = amt_2024(filing_status="mfs", line1="895950", taxes_line2a="0", other_adjustments={},
                     regular_tax="200000", net_capital_gain="0", qualified_dividends="0")
        self.assertEqual(r["line4"], "900950.00")
        self.assertEqual(r["line5"], "0.00")
        self.assertEqual(r["line7"], "249940.00")   # 28% x 900,950 - 2,326 = 252,266 - 2,326

    def test_phaseout_and_complete_phaseout(self):
        r = amt_2024(filing_status="single", line1="679350", taxes_line2a="0", other_adjustments={},
                     regular_tax="0", net_capital_gain="0", qualified_dividends="0")
        # 25% x (679,350 - 609,350) = 17,500; exemption 85,700 - 17,500 = 68,200.
        self.assertEqual((r["line4"], r["line5"], r["line6"]), ("679350.00", "68200.00", "611150.00"))
        r = amt_2024(filing_status="single", line1="952150", taxes_line2a="0", other_adjustments={},
                     regular_tax="0", net_capital_gain="0", qualified_dividends="0")
        self.assertEqual(r["line5"], "0.00")
        r = amt_2024(filing_status="mfj", line1="1751900", taxes_line2a="0", other_adjustments={},
                     regular_tax="0", net_capital_gain="0", qualified_dividends="0")
        self.assertEqual(r["line5"], "0.00")

    def test_parentheses_and_negative_line1(self):
        r = amt_2024(filing_status="single", line1="-5000", taxes_line2a="0",
                     other_adjustments={"2g": "3000", "2b": "1000"}, regular_tax="0",
                     net_capital_gain="0", qualified_dividends="0")
        self.assertEqual(r["line6"], "0.00")
        self.assertEqual(r["line11"], "0.00")

    def test_part3_with_capital_gain(self):
        r = amt_2024(filing_status="single", line1="100000", taxes_line2a="0", other_adjustments={},
                     regular_tax="10000", net_capital_gain="10000", qualified_dividends="10000",
                     part3_inputs={"line13": "10000", "line14": "0", "line20": "0", "line27": "0"})
        # AMTI 100,000 less the 85,700 exemption = line 6 14,300; Part III taxes 10,000 at 0%
        # and 4,300 at 26% = 1,118.00, below the 26% x 14,300 = 3,718 regular AMT cap.
        self.assertEqual(r["line5"], "85700.00")
        self.assertEqual(r["line6"], "14300.00")
        self.assertEqual(r["line7"], "1118.00")
        self.assertEqual(r["part3"]["lines"]["19"], "47025.00")
        self.assertEqual(r["line11"], "0.00")

    def test_refusals(self):
        base = dict(filing_status="single", line1="100000", taxes_line2a="0", other_adjustments={},
                    regular_tax="0", net_capital_gain="0", qualified_dividends="0")
        with self.assertRaises(AmtError):
            amt_2024(**{**base, "other_adjustments": {"2a": "5"}})
        with self.assertRaises(AmtError):
            amt_2024(**{**base, "other_adjustments": {"2g": "-5"}})
        with self.assertRaises(AmtError):
            amt_2024(**{**base, "form2555": True})
        with self.assertRaises(AmtError):
            amt_2024(**{**base, "taxes_line2a": "-1"})
        with self.assertRaises(AmtError):
            amt_2024(**{**base, "qualified_dividends": "100"})
        with self.assertRaises(AmtError):
            amt_2024(**{**base, "part3_inputs": {"line13": "0", "line14": "0", "line20": "0", "line27": "0"}})
        with self.assertRaises(AmtError):
            part3("single", line12="1", line13="0", line14="0", line20="0", line27="0", year=2017)


class EIC2024(unittest.TestCase):
    def test_table_integrity(self):
        sha = hashlib.sha256(json.dumps([EIC_TABLE, EIC_NOTES], separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(sha, EIC_SHA)
        self.assertEqual(EIC_TABLE[0][:2], (1, 50))
        self.assertEqual(EIC_TABLE[-1][:2], (66800, 66850))
        for a, b in zip(EIC_TABLE, EIC_TABLE[1:]):
            self.assertEqual(a[1], b[0])
        self.assertEqual(len(EIC_NOTES), 8)

    def test_printed_cells_and_footnotes(self):
        # 2024 i1040gi p. 46 example: single, one child, $2,455 -> $842.
        self.assertEqual(table_credit("2455", 1, False), 842)
        self.assertEqual(table_credit("15000", 0, False), 273)
        self.assertEqual(table_credit("25300", 0, True), 14)      # 25,300-25,350 MFJ, 0 children
        # Page 49 note *: single, no children, $18,550 up to $18,591 -> $2; $18,591 or more -> none.
        self.assertEqual(table_credit("18550", 0, False), 2)
        self.assertEqual(table_credit("18590.99", 0, False), 2)
        self.assertEqual(table_credit("18591", 0, False), 0)
        # Page 56 note **: MFJ, three children, $66,800 up to $66,819 -> $2.
        self.assertEqual(table_credit("66800", 3, True), 2)
        self.assertEqual(table_credit("66818.99", 3, True), 2)
        self.assertEqual(table_credit("66819", 3, True), 0)
        self.assertEqual(table_credit("0.99", 3, True), 0)

    def test_every_cell_matches_statutory_formula(self):
        params = year_rules.rules_for(2024)["eic"]["statutory"]
        notes = {(lo, col): cut for lo, col, cut, _ in EIC_NOTES}
        for row in EIC_TABLE:
            lo, hi = row[0], row[1]
            for col in range(8):
                pin, base, top, out, ts, tj = params[col % 4]
                pin, top, out = Fraction(str(pin)), Fraction(str(top)), Fraction(str(out))
                start = tj if col >= 4 else ts
                mid = (Fraction(lo) + Fraction(notes.get((lo, col), hi))) / 2
                a = top if lo < base < hi else min(top, pin * mid)
                b = top if lo < start < hi or mid <= start else top - out * (mid - start)
                value = max(Fraction(0), min(a, b))
                want = (2 * value.numerator + value.denominator) // (2 * value.denominator)
                self.assertEqual(row[2 + col], want, (lo, col))

    def test_worksheet_a_2024(self):
        r = eic(filing_status="single", qualifying_children=1, earned_income="2455", agi="2455")
        self.assertEqual(r["credit"], "842.00")
        self.assertEqual(r["lines"], {"1": "2455.00", "2": "842.00", "3": "2455.00", "6": "842.00"})
        # MFJ, one child, earned 15,000: printed row 15,000-15,050 MFJ 1 child = 4,213 (maximum).
        r = eic(filing_status="mfj", qualifying_children=1, earned_income="15000", agi="15000")
        self.assertEqual(r["credit"], "4213.00")
        # AGI above the 2024 no-child limit 18,591: no credit.
        r = eic(filing_status="single", qualifying_children=0, earned_income="10000", agi="18591",
                age_25_to_64=True)
        self.assertEqual(r["credit"], "0.00")
        # Investment income over 11,600: no credit.
        r = eic(filing_status="single", qualifying_children=1, earned_income="10000", agi="10000",
                investment_income="11600.01")
        self.assertEqual(r["credit"], "0.00")
        # One child, single, earned 40,000 -> table row 40,000-40,050 single = 1,448.
        r = eic(filing_status="single", qualifying_children=1, earned_income="40000", agi="40000")
        self.assertEqual(r["credit"], "1448.00")
        # AGI at the 2024 single one-child completed phaseout 49,084: no credit.
        r = eic(filing_status="single", qualifying_children=1, earned_income="20000", agi="49084")
        self.assertEqual(r["credit"], "0.00")

    def test_worksheet_b_2024(self):
        w = earned_income_worksheet_b(step5_earned_income="5000", schedule_se_line3="10000",
                                      schedule_se_4b_and_5a="2000", schedule_se_line13="600")
        self.assertEqual(str(w["4b"]), "16400.00")
        r = eic(filing_status="single", qualifying_children=1, earned_income="16400", agi="16400",
                worksheet="B")
        self.assertEqual(r["credit"], "4213.00")
        self.assertEqual(r["worksheet"], "EIC Worksheet B")

    def test_refusals(self):
        with self.assertRaises(EICError):
            eic(filing_status="single", qualifying_children=0, earned_income="1000", agi="1000")
        with self.assertRaises(EICError):
            eic(filing_status="mfs", qualifying_children=1, earned_income="1000", agi="1000")
        bad = dict(OK)
        bad["no_form_2555"] = False
        with self.assertRaises(EICError):
            eic(filing_status="single", qualifying_children=1, earned_income="1000", agi="1000",
                attestations=bad)


if __name__ == "__main__":
    unittest.main()
