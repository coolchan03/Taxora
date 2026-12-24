"""2026 individual federal tax year tests.

Every 2026 number is checked against the official source named in
taxora/year_rules.py: Rev. Proc. 2025-32, Publication 1040 (2026) tax and EIC
tables, the 2026 Schedule SE instructions, 2026 Form 8960 and 2026 Form 8863.
"""
import hashlib
import json
import unittest
from fractions import Fraction
from pathlib import Path

from taxora import year_rules
from taxora.eic_2026 import EICError, earned_income_credit, earned_income_worksheet_b, table_credit
from taxora.eic_table_2026 import FOOTNOTES as EIC_NOTES, TABLE as EIC_TABLE, TABLE_SHA256 as EIC_SHA
from taxora.form8863 import form8863
from taxora.individual_deductions import WorkpaperError, calculate as deductions, digest as ded_digest
from taxora.individual_payroll import digest, usd
from taxora.individual_regular_tax import (
    calculate as regular_calculate, capital_amounts, ordinary_tax, preferential_tax, qbi_workpaper,
    validate_table,
)
from taxora.niit_8960 import NiitError, form8960, net_investment_income_tax
from taxora.schedule8812_limits import lines_1_to_11
from taxora.schedule_se import ScheduleSEError, schedule_se
from taxora.section179 import limit as section179_limit, suv_cap
from taxora.tax_table_2026 import PDF_SHA256 as TAX_PDF_SHA, TABLE as TAX_TABLE, TABLE_SHA256 as TAX_SHA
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
    def test_pinned_2026_pdfs_if_present(self):
        folder = ROOT / "references" / "federal" / "irs" / "2026"
        if not folder.is_dir():
            self.skipTest("2026 reference PDFs not present")
        for name, expected in year_rules.SOURCES[2026]["pdf_sha256"].items():
            path = folder / name
            if not path.is_file():
                self.skipTest(f"{name} not present")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected, name)

    def test_unknown_year_refused(self):
        for year in (2023, 2027, 2026.0, True, "2026"):
            with self.assertRaises(ValueError):
                year_rules.rules_for(year)

    def test_2026_values(self):
        r = year_rules.rules_for(2026)
        self.assertEqual([r["standard_deduction"][s] for s in ("single", "mfs", "mfj", "qss", "hoh")],
                         [16100, 16100, 32200, 32200, 24150])
        self.assertEqual([r["additional_age_blind"][s] for s in ("single", "hoh", "mfj", "mfs")],
                         [2050, 2050, 1650, 1650])
        self.assertEqual(r["age_blind_birth_before"].isoformat(), "1962-01-02")
        self.assertEqual([r["zero_rate_top"][s] for s in ("single", "mfs", "mfj", "hoh")],
                         [49450, 49450, 98900, 66200])
        self.assertEqual([r["fifteen_rate_top"][s] for s in ("single", "mfs", "mfj", "hoh")],
                         [545500, 306850, 613700, 579600])
        self.assertEqual(r["qbi_threshold"], {"mfj": 403500, "qss": 201750, "single": 201750,
                                               "hoh": 201750, "mfs": 201775})
        self.assertEqual(r["se"]["wage_base"], 184500)
        self.assertEqual(r["se"]["optional_max"], 7560)
        self.assertEqual([r["amt"]["exemption"][s] for s in ("single", "hoh", "mfj", "qss", "mfs")],
                         [90100, 90100, 140200, 140200, 70100])
        self.assertEqual([r["amt"]["phase_start"][s] for s in ("single", "hoh", "mfj", "qss", "mfs")],
                         [500000, 500000, 1000000, 1000000, 500000])
        self.assertEqual([r["amt"]["bracket"][s] for s in ("single", "hoh", "mfj", "qss", "mfs")],
                         [244500, 244500, 244500, 244500, 122250])
        self.assertEqual([r["amt"]["subtract"][s] for s in ("single", "hoh", "mfj", "qss", "mfs")],
                         [4890, 4890, 4890, 4890, 2445])
        self.assertEqual([r["amt"]["zero_rate_top"][s] for s in ("single", "hoh", "mfj", "qss", "mfs")],
                         [49450, 66200, 98900, 98900, 49450])
        self.assertEqual([r["amt"]["fifteen_rate_top"][s] for s in ("single", "hoh", "mfj", "qss", "mfs")],
                         [545500, 579600, 613700, 613700, 306850])
        self.assertEqual(r["amt"]["mfs_extra_start"], 640200)


class TaxTable2026(unittest.TestCase):
    def test_integrity(self):
        self.assertTrue(validate_table(TAX_TABLE, TAX_SHA))
        self.assertEqual(len(TAX_TABLE), 2062)
        self.assertEqual(TAX_PDF_SHA, "c2d2ddd8a3f7a6b4cf7d77b468ff69931e3ef134d855335580e61095b78fe0e9")
        with self.assertRaises(WorkpaperError):
            validate_table(((0, 5, 1, 1, 1, 1),) + TAX_TABLE[1:], TAX_SHA)

    def test_all_published_boundaries_and_independent_formula(self):
        brackets = year_rules.rules_for(2026)["brackets"]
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
                self.assertEqual(ordinary_tax(lo * 100, status, 2026)[0], value * 100)
                self.assertEqual(ordinary_tax(hi * 100 - 1, status, 2026)[0], value * 100)

    def test_printed_rows_and_worksheet(self):
        # 2026 Publication 1040 p. 3: 50,000-50,050 single 5,755, MFJ 5,507, MFS 5,755, HOH 5,649.
        self.assertEqual(ordinary_tax(5000000, "single", 2026)[0], 575500)
        self.assertEqual(ordinary_tax(5000000, "mfj", 2026)[0], 550700)
        self.assertEqual(ordinary_tax(5000000, "hoh", 2026)[0], 564900)
        # Last table row 99,950-100,000 single 16,707.
        self.assertEqual(ordinary_tax(9999999, "single", 2026)[0], 1670700)
        # Tax Computation Worksheet over $100,000:
        # 200,000 single = 24% x 200,000 - 7,402 = 40,598.
        self.assertEqual(ordinary_tax(20000000, "single", 2026)[0], 4059800)
        # 300,000 single = 35% x 300,000 - 31,230.75 = 73,769.25.
        self.assertEqual(ordinary_tax(30000000, "single", 2026)[0], 7376925)
        # 300,000 MFJ = 24% x 300,000 - 14,804 = 57,196.
        self.assertEqual(ordinary_tax(30000000, "mfj", 2026)[0], 5719600)
        # 300,000 HOH = 35% x 300,000 - 33,039 = 71,961 (35% bracket starts at 256,200).
        self.assertEqual(ordinary_tax(30000000, "hoh", 2026)[0], 7196100)

    def test_preferential_2026_thresholds(self):
        due, w = preferential_tax(10000000, 2000000, 2000000, "single", 2026)
        self.assertEqual(w["rate_buckets"], {"zero": "0.00", "fifteen": "40000.00", "twenty": "0.00"})
        self.assertEqual(due, ordinary_tax(6000000, "single", 2026)[0] + 600000)
        due, w = preferential_tax(4000000, 1000000, 3900000, "single", 2026)
        self.assertEqual(due, 0)
        self.assertEqual(w["rate_buckets"]["zero"], "40000.00")
        # 15% runs from 49,450 to 545,500; taxable 700,000 with 200,000 preferential income
        # leaves 500,000 of ordinary income, so 45,500 is at 15% and 154,500 at 20%.
        due, w = preferential_tax(70000000, 10000000, 10000000, "single", 2026)
        self.assertEqual(w["rate_buckets"], {"zero": "0.00", "fifteen": "45500.00", "twenty": "154500.00"})
        self.assertEqual(due, ordinary_tax(50000000, "single", 2026)[0] + 45500 * 15 + 154500 * 20)


class IndividualTax2026(unittest.TestCase):
    def test_qbi_threshold_2026(self):
        self.assertEqual(qbi_workpaper(40350000, 0, 0, 100, 0, 0, 0, "mfj", True, 2026)["deduction"], "0.20")
        with self.assertRaises(WorkpaperError):
            qbi_workpaper(40350001, 0, 0, 100, 0, 0, 0, "mfj", True, 2026)
        self.assertEqual(qbi_workpaper(20175000, 0, 0, 100, 0, 0, 0, "single", True, 2026)["deduction"], "0.20")
        with self.assertRaises(WorkpaperError):
            qbi_workpaper(20175001, 0, 0, 100, 0, 0, 0, "single", True, 2026)
        self.assertEqual(qbi_workpaper(20177500, 0, 0, 100, 0, 0, 0, "mfs", True, 2026)["deduction"], "0.20")
        with self.assertRaises(WorkpaperError):
            qbi_workpaper(20177501, 0, 0, 100, 0, 0, 0, "mfs", True, 2026)
        q = qbi_workpaper(0, 0, 0, 100, 0, 0, 0, "single", True, 2026)
        self.assertEqual(q["next_year_candidate"]["tax_year"], 2027)
        self.assertTrue(q["version"].startswith("2026."))

    def test_capital_loss_limit_2026(self):
        c = dict(mode="schedule_d", source_document_id="c", ordinary_dividends="0", qualified_dividends="0",
                 schedule_d_7="-5000", schedule_d_15="-4000", schedule_d_16="-9000", **{"1040_7a": "-3000"},
                 schedule_d_18="0", schedule_d_19="0", reviewed=True)
        self.assertEqual(capital_amounts(c, "single", 2026)[-1], 0)
        c["schedule_d_7"] = "-2500"; c["schedule_d_16"] = "-6500"; c["1040_7a"] = "-1500"
        self.assertEqual(capital_amounts(c, "mfs", 2026)[-1], 0)

    def test_calculate_2026(self):
        prior = dict(schema="taxora/reviewed-qbi-opening/1", tax_year=2025, client_id="demo", revision_id="r0",
                     filing_status="single", source_document_id="qbi:opening", business_loss="0",
                     reit_ptp_loss="0", reviewed=True)
        capital = dict(mode="none", source_document_id="capital:review", ordinary_dividends="0",
                       qualified_dividends="0", schedule_d_7="0", schedule_d_15="0", schedule_d_16="0",
                       **{"1040_7a": "0"}, schedule_d_18="0", schedule_d_19="0", reviewed=True)
        tax = dict(schema="taxora/reviewed-regular-tax/1", tax_year=2026, client_id="demo", revision_id="r1",
                   filing_status="single", source_document_id="tax:review", prior_revision_id="r0",
                   agi="50000", selected_deduction="16100", schedule1a="0", capital=capital, qbi_items=[],
                   scope_reviewed=True, ordinary_tax_method_reviewed=True, qbi_complete_reviewed=True,
                   controls=dict(source_document_id="tax:control", business_total="0.00", reit_ptp_total="0.00",
                                 income_before_qbi="33900.00", reviewed=True, **{"13a": "0", "15": "33900.00",
                                 "16": "3823.00"}))
        trusted = {"tax": digest(tax), "qbi_prior": digest(prior)}
        out = regular_calculate(tax, prior, trusted)
        self.assertEqual(out["tax_year"], 2026)
        self.assertEqual(out["1040_line_candidates"]["16"], "3823.00")
        self.assertEqual(out["table_sha256"], TAX_SHA)
        self.assertEqual(out["version"], "2026.US.1040.regular-tax.1")
        # The 2025 table is never used for 2026: a 2025-table control must fail.
        tax["controls"]["16"] = usd(ordinary_tax(4425000, "single", 2025)[0])
        with self.assertRaises(WorkpaperError):
            regular_calculate(tax, prior, {"tax": digest(tax), "qbi_prior": digest(prior)})


class Deductions2026(unittest.TestCase):
    def req2026(self, status="single", agi="50000", people=None):
        r = base_req(status, agi, people)
        r["tax_year"] = 2026
        return r

    def test_standard_deduction_bases(self):
        for status, expected in (("single", "16100.00"), ("mfs", "16100.00"), ("mfj", "32200.00"),
                                 ("qss", "32200.00"), ("hoh", "24150.00")):
            with self.subTest(status=status):
                r = self.req2026(status)
                out = deductions(r, ded_digest(r))
                self.assertEqual(out["standard"]["standard_allowed"], expected)
                self.assertEqual(out["tax_year"], 2026)

    def test_age_cutoff_and_additional(self):
        r = self.req2026(people=[person(birth="1962-01-01")])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "18150.00")
        r = self.req2026(people=[person(birth="1962-01-02")])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "16100.00")
        r = self.req2026("mfj", people=[person(birth="1961-12-31", blind=True),
                                        person("p2", "spouse", "1955-01-01", True)])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "38800.00")
        r = self.req2026("hoh", people=[person(blind=True)])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "26200.00")
        r = self.req2026("qss", people=[person(birth="1950-01-01", blind=True)])
        self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], "35500.00")

    def test_dependent_floor(self):
        for earned, expected in (("-400", "1350.00"), ("0", "1350.00"), ("900", "1350.00"),
                                 ("900.01", "1350.01"), ("950", "1400.00"), ("3000", "3450.00")):
            r = self.req2026(people=[person(dependent=True)])
            r["standard"]["dependent_earned_income"] = earned
            self.assertEqual(deductions(r, ded_digest(r))["standard"]["standard_allowed"], expected)

    def test_schedule_1a_single_phase_outs(self):
        # Hand check (f1040s1a--2026): MAGI 170,000. Tips min(30,000, 25,000) - 20 x 100 = 23,000. Overtime
        # min(14,000, 12,500) - 2,000 = 10,500. Car: min(11,000, 10,000) - 70 x 200 -> 0. Senior 6,000 - 6% of
        # 95,000 = 300. Line 44 = 33,800.
        r = self.req2026(people=[person(birth="1962-01-01")])
        r["agi"] = r["magi"] = "170000"
        r["employee_tips"] = [dict(owner_id="p1", source_document_id="w2", qualified_w2_tp="30000",
                                   qualified_4137_col_c="0", reviewed=True)]
        r["overtime"] = [dict(owner_id="p1", source_document_id="w2o", kind="w2", qualified_premium="14000",
                              reviewed=True)]
        r["vehicles"] = [dict(owner_id="p1", source_document_id="vli", vehicle_id="vin1",
                              qualified_interest="11000", deducted_elsewhere="0", reviewed=True)]
        out = deductions(r, ded_digest(r))
        l = out["schedule1a"]["line_candidates"]
        self.assertEqual((l["15"], l["27"], l["36"], l["43"], l["44"]),
                         ("23000.00", "10500.00", "0.00", "300.00", "33800.00"))
        self.assertEqual(out["return_line_candidates"]["1040.13b"], "33800.00")

    def test_schedule_1a_joint_business_tips_and_round_up(self):
        # Hand check: MAGI 200,500 MFJ. Business tips min(10,000 - 2,000, 9,000) = 8,000 (under 300,000).
        # Overtime 1,000. Car 3,000 less ceil(500/1,000) x 200 = 2,800. Each senior 6,000 - 3,030 = 2,970.
        r = self.req2026("mfj", people=[person(birth="1950-05-05"), person("p2", "spouse", birth="1950-05-05")])
        r["agi"] = r["magi"] = "200500"
        r["business_tips"] = [dict(owner_id="p1", source_document_id="nec", qualified_tips_1099="9000",
                                   net_profit="10000", allocable_deductions="2000", reviewed=True)]
        r["overtime"] = [dict(owner_id="p2", source_document_id="m", kind="1099", qualified_premium="1000",
                              reviewed=True)]
        r["vehicles"] = [dict(owner_id="p1", source_document_id="vli", vehicle_id="vin1",
                              qualified_interest="3000", deducted_elsewhere="0", reviewed=True)]
        l = deductions(r, ded_digest(r))["schedule1a"]["line_candidates"]
        self.assertEqual((l["15"], l["27"], l["36"], l["43"], l["44"]),
                         ("8000.00", "1000.00", "2800.00", "5940.00", "17740.00"))

    def test_schedule_1a_senior_needs_birth_before_1962_01_02_and_mfs_refused(self):
        r = self.req2026(people=[person(birth="1962-01-02")])
        out = deductions(r, ded_digest(r))
        self.assertEqual(out["schedule1a"]["line_candidates"]["43"], "0.00")
        r = self.req2026("mfs")
        r["overtime"] = [dict(owner_id="p1", source_document_id="w", kind="w2", qualified_premium="1",
                              reviewed=True)]
        with self.assertRaises(WorkpaperError):
            deductions(r, ded_digest(r))

    def test_unknown_year_refused(self):
        r = base_req()
        r["tax_year"] = 2027
        with self.assertRaises(WorkpaperError):
            deductions(r, ded_digest(r))


class ScheduleSE2026(unittest.TestCase):
    def se(self, **kw):
        base = dict(line_1a="0", line_1b="0", line_2="0", line_5a="0", line_8a="0", line_8b="0",
                    line_8c="0", optional_method=False, year=2026)
        base.update(kw)
        return schedule_se(**base)

    def test_wage_base_2026(self):
        # 200,000 x 92.35% = 184,700; wage base 184,500; line 10 = 184,500 x 12.4% = 22,878;
        # line 11 = 184,700 x 2.9% = 5,356.30; line 12 = 28,234.30; line 13 = 14,117.15.
        r = self.se(line_1a="200000")
        self.assertEqual(r["lines"]["7"], "184500.00")
        self.assertEqual(r["lines"]["4a"], "184700.00")
        self.assertEqual(r["lines"]["9"], "184500.00")
        self.assertEqual(r["lines"]["10"], "22878.00")
        self.assertEqual(r["lines"]["11"], "5356.30")
        self.assertEqual(r["lines"]["12"], "28234.30")
        self.assertEqual(r["lines"]["13"], "14117.15")
        # W-2 wages at the 2026 wage base: lines 8b-10 are skipped, line 10 is zero.
        r = self.se(line_1a="100000", line_8a="184500")
        self.assertEqual(r["lines"]["9"], "0.00")
        self.assertEqual(r["lines"]["10"], "0.00")
        # W-2 social security wages 100,000 leave 84,500 of the 2026 wage base;
        # line 6 = 92,350 so line 10 = min(92,350, 84,500) x 12.4% = 10,478.00.
        r = self.se(line_1a="100000", line_8a="100000")
        self.assertEqual(r["lines"]["9"], "84500.00")
        self.assertEqual(r["lines"]["10"], "10478.00")
        self.assertEqual(r["lines"]["11"], "2678.15")
        self.assertEqual(r["lines"]["13"], "6578.08")   # (10,478.00 + 2,678.15) / 2 = 6,578.075

    def test_optional_max_2026(self):
        r = self.se(line_1a="11340", optional_method="farm", gross_farm_income="11340")
        self.assertEqual(r["lines"]["14"], "7560.00")
        self.assertEqual(r["lines"]["15"], "7560.00")
        self.assertEqual(r["lines"]["4c"], "7560.00")
        with self.assertRaises(ScheduleSEError) as caught:
            self.se(line_1a="11341", optional_method="farm", gross_farm_income="11341")
        self.assertIn("$11,340", str(caught.exception))
        with self.assertRaises(ScheduleSEError):
            self.se(line_2="8186", optional_method="nonfarm", gross_nonfarm_income="20000",
                    nonfarm_prior_years_400=True)

    def test_unknown_year_refused(self):
        with self.assertRaises(ScheduleSEError):
            self.se(year=2027)


class NIIT2026(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(net_investment_income_tax("50000.00", "260000.00", "mfj", year=2026), "380.00")
        self.assertEqual(net_investment_income_tax("50000.00", "130000.00", "mfs", year=2026), "190.00")
        self.assertEqual(net_investment_income_tax("50000.00", "210000.00", "single", year=2026), "380.00")
        self.assertEqual(net_investment_income_tax("50000.00", "260000.00", "qss", year=2026), "380.00")
        with self.assertRaises(NiitError):
            net_investment_income_tax("1.00", "1.00", "single", year=2027)

    def test_form8960_2026(self):
        r = form8960("single", year=2026, **{"1": "4000", "2": "6000", "4a": "12000", "4b": "-2000",
                    "5a": "30000", "5b": "-5000", "9a": "1000", "9b": "1500", "agi": "205000",
                    "form2555_42": "20000", "form2555_44": "3000"})
        self.assertEqual((r["lines"]["14"], r["lines"]["17"]), ("200000.00", "836.00"))
        self.assertEqual(r["line_candidates"], {"schedule2.12": "836.00"})


class EIC2026(unittest.TestCase):
    def test_table_integrity(self):
        sha = hashlib.sha256(json.dumps([EIC_TABLE, EIC_NOTES], separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(sha, EIC_SHA)
        self.assertEqual(EIC_TABLE[0][:2], (1, 50))
        self.assertEqual(EIC_TABLE[-1][:2], (70200, 70250))
        for a, b in zip(EIC_TABLE, EIC_TABLE[1:]):
            self.assertEqual(a[1], b[0])
        self.assertEqual(len(EIC_NOTES), 8)

    def test_printed_cells_and_footnotes(self):
        # 2026 Publication 1040 p. 16 example: single, one child, $2,455 -> $842.
        self.assertEqual(table_credit("2455", 1, False), 842)
        # p. 18 printed row: MFJ, three or more children, $18,250-18,300 -> $8,231.
        self.assertEqual(table_credit("18250", 3, True), 8231)
        self.assertEqual(table_credit("15000", 0, False), 345)
        # p. 27 footnote *: single, no children, $19,500 up to $19,540 -> $2; $19,540 or more -> none.
        self.assertEqual(table_credit("19500", 0, False), 2)
        self.assertEqual(table_credit("19539.99", 0, False), 2)
        self.assertEqual(table_credit("19540", 0, False), 0)
        # MFJ, no children, $26,800 up to $26,820 -> $1; $26,820 or more -> none.
        self.assertEqual(table_credit("26800", 0, True), 1)
        self.assertEqual(table_credit("26819.99", 0, True), 1)
        self.assertEqual(table_credit("26820", 0, True), 0)
        self.assertEqual(table_credit("0.99", 3, True), 0)

    def test_every_cell_matches_statutory_formula(self):
        params = year_rules.rules_for(2026)["eic"]["statutory"]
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

    def test_worksheet_a_2026(self):
        r = eic(filing_status="single", qualifying_children=1, earned_income="2455", agi="2455")
        self.assertEqual(r["credit"], "842.00")
        self.assertEqual(r["lines"], {"1": "2455.00", "2": "842.00", "3": "2455.00", "6": "842.00"})
        # MFJ, one child, earned 15,000: printed row 15,000-15,050 MFJ 1 child = 4,427 (maximum).
        r = eic(filing_status="mfj", qualifying_children=1, earned_income="15000", agi="15000")
        self.assertEqual(r["credit"], "4427.00")
        # AGI above the 2026 no-child limit 19,540: no credit.
        r = eic(filing_status="single", qualifying_children=0, earned_income="10000", agi="19540",
                age_25_to_64=True)
        self.assertEqual(r["credit"], "0.00")
        # Investment income over 12,200: no credit.
        r = eic(filing_status="single", qualifying_children=1, earned_income="10000", agi="10000",
                investment_income="12200.01")
        self.assertEqual(r["credit"], "0.00")
        # HOH, one child, earned 25,000: printed row 25,000-25,050 single/HOH one child = 4,246.
        r = eic(filing_status="hoh", qualifying_children=1, earned_income="25000", agi="25000")
        self.assertEqual(r["credit"], "4246.00")
        # AGI at the 2026 single one-child completed phaseout 51,593: no credit.
        r = eic(filing_status="single", qualifying_children=1, earned_income="20000", agi="51593")
        self.assertEqual(r["credit"], "0.00")

    def test_worksheet_b_2026(self):
        w = earned_income_worksheet_b(step5_earned_income="5000", schedule_se_line3="10000",
                                      schedule_se_4b_and_5a="2000", schedule_se_line13="600")
        self.assertEqual(str(w["4b"]), "16400.00")
        r = eic(filing_status="single", qualifying_children=1, earned_income="16400", agi="16400",
                worksheet="B")
        self.assertEqual(r["credit"], "4427.00")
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


class Credits2026(unittest.TestCase):
    def test_form8863_2026(self):
        student = {"credit": "aoc", "expenses": "4000",
                   "answers": {"line23_aoc_claimed_4_prior_years": False, "line24_half_time_degree_program": True,
                               "line25_completed_first_4_years": False, "line26_drug_felony": False}}
        r = form8863("single", magi="50000", students=[student], form1040_line18="3823", tax_year=2026)
        self.assertEqual(r["line_candidates"]["1040.29"], "1000.00")
        self.assertEqual(r["line_candidates"]["schedule3.3"], "1500.00")

    def test_schedule8812_lines_1_to_11_2026(self):
        l = lines_1_to_11(filing_status="mfj", form1040_line11="450000.00", ctc_children=2,
                          other_dependents=1, tax_year=2026)
        self.assertEqual(l["5"], 440000)   # 2 x $2,200
        self.assertEqual(l["7"], 50000)
        self.assertEqual(l["9"], 40000000)
        self.assertEqual(l["11"], 250000)  # 5% of $50,000 over $400,000 is rounded up to $50,000 x 5%

    def test_section179_2026(self):
        self.assertEqual(str(section179_limit(2026, "4000000")), "2560000.00")
        self.assertEqual(str(section179_limit(2026, "5090000")), "1560000.00")
        self.assertEqual(str(section179_limit(2026, "9000000")), "0.00")
        self.assertEqual(str(suv_cap(2026, "40000")), "32000.00")
        self.assertEqual(str(suv_cap(2026, "30000")), "30000.00")


if __name__ == "__main__":
    unittest.main()
