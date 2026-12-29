"""Hand-worked checks of the Ohio 2025 additions: RITA Schedule P and Worksheet R, CAT workpaper and the CCA loss worksheet.

Every figure is worked by hand from the pinned official sources: RITA Form 37 (2025) page 5 and the 2025 Form 37
instructions pages 5-6; the tax.ohio.gov CAT 12 eForms guide, CAT 1 instructions (2025 $6,000,000 threshold) and the
Ohio Department of Taxation FY 2025 Annual Report (0.26% rate, exclusion and due dates); and the 2025 CCA Form
120-17-BR page 2 Schedule Y Part B.
"""
import io
import json
import os
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states, release_scope
from taxora import state_oh_cat as cat
from taxora import state_oh_cca_loss as cca_loss
from taxora import state_oh_rita_schedules as rita
from taxora.reference_files import reference_path

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})
REF = reference_path("state-local", "US-OH", "2025")


class RitaSchedulePTests(unittest.TestCase):
    def base(self):
        # Aurora (RITA) resident. Column 3 Cleveland (non-RITA, 2.5% entered): 26d = 12,000, potential 300,
        # paid 250 < 300 -> line 4 = 250 / .025 = 10,000, line 5 = 2,000.
        # Column 4 Bexley (RITA table 2.5%): loss -3,000 -> line 2 zero, line 4 = -3,000, line 5 zero.
        # Column 5 Avon Lake (RITA table 1.5%): 26d = 4,000, potential 60, paid 60 -> line 4 = 4,000, line 5 zero.
        return rita.compute_rita_schedule_p(
            residence_municipality="Aurora", reviewed=True,
            location_3="Cleveland", rate_3="2.5", partnership_3="10000", s_corp_3="2000", trust_3="0", tax_paid_3="250",
            location_4="Bexley", partnership_4="-3000", tax_paid_4="0",
            location_5="Avon Lake", trust_5="4000", tax_paid_5="60")

    def test_columns_and_totals(self):
        r = self.base()
        self.assertEqual([r[k] for k in ("p_26a_3", "p_26b_3", "p_26c_3", "p_26d_3", "p_1_3", "p_2_3", "p_3_3", "p_4_3", "p_5_3")],
                         [D("10000.00"), D("2000.00"), D("0.00"), D("12000.00"), D("2.5"), D("300.00"), D("250.00"),
                          D("10000.00"), D("2000.00")])
        self.assertEqual([r[k] for k in ("p_26d_4", "p_1_4", "p_2_4", "p_3_4", "p_4_4", "p_5_4")],
                         [D("-3000.00"), D("2.50"), D("0.00"), D("0.00"), D("-3000.00"), D("0.00")])
        self.assertEqual([r[k] for k in ("p_26d_5", "p_1_5", "p_2_5", "p_3_5", "p_4_5", "p_5_5")],
                         [D("4000.00"), D("1.50"), D("60.00"), D("60.00"), D("4000.00"), D("0.00")])
        self.assertEqual([r[k] for k in ("p_26a_7", "p_26b_7", "p_26c_7", "p_26d_7", "p_5_7")],
                         [D("7000.00"), D("2000.00"), D("4000.00"), D("13000.00"), D("2000.00")])
        # Worksheet L Row P: gain from line 4 or loss from line 26d in columns 3-6; line 5 column 7 to column 2.
        self.assertEqual(r["worksheet_l_row_p"], {"3": D("10000.00"), "4": D("-3000.00"), "5": D("4000.00")})
        self.assertEqual(r["worksheet_l_row_p_col2"], D("2000.00"))

    def test_refusals_and_switch_off(self):
        base = dict(residence_municipality="Aurora", reviewed=True)
        for kw, words in (
            (dict(residence_municipality="Cleveland"), "not a RITA"),
            (dict(residence_municipality="Aurora"), "at least one"),
            (dict(location_3="Aurora", partnership_3="100"), "residence municipality"),
            (dict(location_3="Columbus", partnership_3="100", rate_3=""), "enter the line 1 tax rate"),
            (dict(partnership_3="100"), "name the municipality in column 3"),
            (dict(location_3="Cleveland", rate_3="2.5", partnership_3="100", tax_paid_3="-1"), "cannot be negative"),
            (dict(location_3="Cleveland", rate_3="2.5", partnership_3="100", rate_4="x"), "name the municipality in column 4"),
            (dict(location_3="Bexley", partnership_3="-500", tax_paid_3="10"), "loss or zero"),
            (dict(location_3="Cleveland", rate_3="abc", partnership_3="100"), "not a percentage"),
            (dict(location_3="Cleveland", rate_3="101", partnership_3="100"), "between 0 and 100"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                rita.compute_rita_schedule_p(**{**base, **kw})
        with self.assertRaisesRegex(ValueError, "reviewed"):
            rita.compute_rita_schedule_p(residence_municipality="Aurora", location_3="Cleveland", rate_3="2.5",
                                         partnership_3="100", reviewed=False)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            rita.compute_rita_schedule_p(residence_municipality="Aurora", location_3="Cleveland", rate_3="2.5",
                                         partnership_3="100", reviewed=True)


class RitaWorksheetRTests(unittest.TestCase):
    def test_gain_percentage_and_credit(self):
        # Schedule J column 1 gains: line 23 6,000, line 24 0, line 25 0, line 26 4,000 -> row 5 10,000;
        # percentages 60.0000%, 0%, 0%, 40.0000%. Row 6 = 8,000 -> row 7 column 1 = 8,000 x 40% = 3,200.
        # Aurora rate 2.00% -> column 3 = 64.00; payments 100 -> column 5 = lesser of 64 and 100 = 64.00.
        r = rita.compute_rita_worksheet_r(residence_municipality="Aurora", schedule_j_line_23_gain="6000",
                                          schedule_j_line_24_gain="0", schedule_j_line_25_gain="0",
                                          schedule_j_line_26_gain="4000", worksheet_l_row7_col1="8000",
                                          resident_pass_through_payments="100", reviewed=True)
        self.assertEqual([r[k] for k in ("r_1_1", "r_2_1", "r_3_1", "r_4_1", "r_5_1", "r_6_1")],
                         [D("6000.00"), D("0.00"), D("0.00"), D("4000.00"), D("10000.00"), D("8000.00")])
        self.assertEqual([r[k] for k in ("r_1_2", "r_2_2", "r_3_2", "r_4_2")],
                         [D("60.0000"), D("0.0000"), D("0.0000"), D("40.0000")])
        self.assertEqual([r[k] for k in ("r_7_1", "r_7_2", "r_7_3", "r_7_4", "r_7_5", "line_7b")],
                         [D("3200.00"), D("2.00"), D("64.00"), D("100.00"), D("64.00"), D("64.00")])
        # Payments below the calculated credit limit the Worksheet R credit.
        low = rita.compute_rita_worksheet_r(residence_municipality="Aurora", schedule_j_line_26_gain="4000",
                                            worksheet_l_row7_col1="8000", resident_pass_through_payments="50", reviewed=True)
        self.assertEqual((low["r_7_1"], low["r_7_3"], low["r_7_5"]), (D("8000.00"), D("160.00"), D("50.00")))
        # A loss in Schedule J column 1 is entered as zero ("gain only"); row 5 zero with row 6 zero gives zero.
        zero = rita.compute_rita_worksheet_r(residence_municipality="Aurora", reviewed=True)
        self.assertEqual((zero["r_5_1"], zero["r_7_1"], zero["r_7_5"]), (D("0.00"), D("0.00"), D("0.00")))

    def test_refusals_and_switch_off(self):
        base = dict(residence_municipality="Aurora", reviewed=True)
        for kw, words in (
            (dict(residence_municipality="Cleveland"), "not a RITA"),
            (dict(schedule_j_line_26_gain="-1"), "cannot be negative"),
            (dict(worksheet_l_row7_col1="100"), "gain percentage"),
            (dict(resident_pass_through_payments="-1"), "cannot be negative"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                rita.compute_rita_worksheet_r(**{**base, **kw})
        with self.assertRaisesRegex(ValueError, "reviewed"):
            rita.compute_rita_worksheet_r(residence_municipality="Aurora", reviewed=False)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            rita.compute_rita_worksheet_r(residence_municipality="Aurora", reviewed=True)


class CcaLossWorksheetTests(unittest.TestCase):
    def test_columns_and_totals(self):
        r = cca_loss.compute_cca_loss_worksheet(members=[
            {"municipality": "Cleveland", "income_2025": "100000.00", "prior_nol": "-30000.00"},
            {"municipality": "west milton", "income_2025": "20000.00", "prior_nol": "0"},
            {"municipality": "Oakwood (Paulding Cnty)", "income_2025": "10000.00", "prior_nol": "-25000.00"},
        ], reviewed=True)
        self.assertEqual([r[k] for k in ("cleveland_a", "cleveland_b", "cleveland_sum", "west_milton_sum",
                                         "oakwood_paulding_county_sum", "total_a", "total_b", "total_sum")],
                         [D("100000.00"), D("-30000.00"), D("70000.00"), D("20000.00"), D("-15000.00"),
                          D("130000.00"), D("-55000.00"), D("75000.00")])
        self.assertEqual([row["unused_loss"] for row in r["rows"]], [D("0.00"), D("0.00"), D("15000.00")])

    def test_refusals_and_switch_off(self):
        good = [{"municipality": "Cleveland", "income_2025": "100", "prior_nol": "0"}]
        for members, words in (
            ([], "at least one"),
            ("x", "list of rows"),
            ([{"municipality": "Columbus", "income_2025": "100"}], "not a CCA member"),
            ([{"municipality": "Cleveland", "income_2025": "100"}, {"municipality": "Cleveland"}], "more than once"),
            ([{"municipality": "Cleveland", "income_2025": "100", "prior_nol": "500"}], "negative amount"),
            ([{"municipality": "Cleveland", "income_2025": "oops"}], "not a dollar amount"),
            ([{"municipality": "Cleveland", "income_2025": "1", "other": "1"}], "row 1 must have"),
            ([{"municipality": "Cleveland"}] * 37, "36 CCA member rows"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                cca_loss.compute_cca_loss_worksheet(members=members, reviewed=True)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            cca_loss.compute_cca_loss_worksheet(members=good, reviewed=False)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            cca_loss.compute_cca_loss_worksheet(members=good, reviewed=True)


class OhioCatTests(unittest.TestCase):
    def test_exclusion_carryforward_and_quarterly_tax(self):
        # 2025 exclusion $6,000,000 applied on the first quarter return and carried forward; 0.26% on the rest.
        r = cat.compute_oh_cat(q1="2000000", q2="3000000", q3="2000000", q4="1000000", reviewed=True)
        self.assertEqual([r["q1"][k] for k in ("exclusion_applied", "net_taxable_gross_receipts", "tax", "exclusion_carried_forward")],
                         [D("2000000.00"), D("0.00"), D("0.00"), D("4000000.00")])
        self.assertEqual([r["q2"][k] for k in ("exclusion_applied", "tax", "exclusion_carried_forward")],
                         [D("3000000.00"), D("0.00"), D("1000000.00")])
        self.assertEqual([r["q3"][k] for k in ("exclusion_applied", "net_taxable_gross_receipts", "tax", "exclusion_carried_forward")],
                         [D("1000000.00"), D("1000000.00"), D("2600.00"), D("0.00")])
        self.assertEqual([r["q4"][k] for k in ("exclusion_applied", "net_taxable_gross_receipts", "tax")],
                         [D("0.00"), D("1000000.00"), D("2600.00")])
        self.assertEqual((r["q1"]["due"], r["q2"]["due"], r["q3"]["due"], r["q4"]["due"]),
                         ("May 10, 2025", "August 10, 2025", "November 10, 2025", "February 10, 2026"))
        self.assertEqual((r["annual_taxable_gross_receipts"], r["annual_net_taxable_gross_receipts"], r["annual_tax"],
                          r["filing_required"], r["electronic_only"]),
                         (D("8000000.00"), D("2000000.00"), D("5200.00"), True, True))

    def test_small_taxpayer_not_required_to_file(self):
        r = cat.compute_oh_cat(q1="6000000", reviewed=True)
        self.assertEqual((r["annual_tax"], r["filing_required"]), (D("0.00"), False))
        over = cat.compute_oh_cat(q1="7000000", reviewed=True)
        self.assertEqual((over["annual_tax"], over["filing_required"]), (D("2600.00"), True))

    def test_refusals_and_switch_off(self):
        for kw, words in ((dict(q2="-1"), "cannot be negative"), (dict(q3="oops"), "not a dollar amount")):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                cat.compute_oh_cat(reviewed=True, **kw)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            cat.compute_oh_cat(q1="7000000", reviewed=False)
        with OFF, self.assertRaisesRegex(ValueError, "not active"):
            cat.compute_oh_cat(q1="7000000", reviewed=True)


class OhioCatRitaEntryTests(unittest.TestCase):
    def test_screens_and_entry_compute(self):
        with ON:
            for key in ("OH RITA Schedule P", "OH RITA Worksheet R", "OH CAT quarterly", "OH CCA loss worksheet"):
                self.assertTrue(entry_states.fields(key), key)
            r = entry_states.compute("OH RITA Worksheet R", {
                "residence_municipality": "Aurora", "schedule_j_line_23_gain": "6000",
                "schedule_j_line_26_gain": "4000", "worksheet_l_row7_col1": "8000",
                "resident_pass_through_payments": "100", "reviewed": "1"})
            self.assertEqual(r["line_7b"], D("64.00"))
            c = entry_states.compute("OH CAT quarterly", {"q1": "7000000", "reviewed": "1"})
            self.assertEqual(c["annual_tax"], D("2600.00"))
            names = {field.name for field in entry_states.fields("OH CCA loss worksheet")}
            self.assertIn("members", names)
            cca = entry_states.compute("OH CCA loss worksheet", {
                "members.1.municipality": "Cleveland", "members.1.income_2025": "100000",
                "members.1.prior_nol": "-30000", "reviewed": "1"})
            self.assertEqual((cca["cleveland_a"], cca["cleveland_b"], cca["cleveland_sum"]),
                             (D("100000.00"), D("-30000.00"), D("70000.00")))
            sp = entry_states.compute("OH RITA Schedule P", {
                "residence_municipality": "Aurora", "location_3": "Cleveland", "rate_3": "2.5",
                "partnership_3": "10000", "tax_paid_3": "250", "reviewed": "1"})
            self.assertEqual((sp["p_26d_3"], sp["p_4_3"], sp["p_5_3"]),
                             (D("10000.00"), D("10000.00"), D("0.00")))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OhioCatRitaPrintTests(unittest.TestCase):
    FILES = ("rita37.pdf", "cca-br.pdf")

    def setUp(self):
        self.files = [REF / name for name in self.FILES]
        if not all(path.exists() for path in self.files):
            self.skipTest("official Ohio PDFs are not in this checkout (references/ is gitignored)")

    def test_maps_are_pinned_and_complete(self):
        pins = {row["sha256"] for row in json.loads((ROOT / "data" / "oh-2025-sources-sha256.json").read_text())["files"]}
        for key, count in (("OH-RITASP", 38), ("OH-RITAR", 15), ("OH-CCALOSS", 108)):
            data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
            self.assertIn(data["sha256"], pins, key)
            self.assertEqual(len(data["lines"]), count, key)
            self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count, key)

    def _fill(self, form, key, result, *values):
        with ON:
            pdf, printed, missing = print_states.fill_set(form, self.files, result)
        self.assertEqual(missing, [], form)
        self.assertTrue(printed, form)
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text, form)
        compact = "".join(text.split())
        for value in values:
            self.assertIn(value.replace(" ", ""), compact, (form, value))
        return printed

    def test_rita_schedule_p_prints(self):
        r = rita.compute_rita_schedule_p(
            residence_municipality="Aurora", reviewed=True,
            location_3="Cleveland", rate_3="2.5", partnership_3="10000", s_corp_3="2000", tax_paid_3="250",
            location_4="Bexley", partnership_4="-3000", location_5="Avon Lake", trust_5="4000", tax_paid_5="60")
        printed = self._fill("OH RITA Schedule P", "OH-RITASP", r, "13000", "2000", "300", "250", "10000", "2.5",
                             "4000", "-3000", "60")
        self.assertEqual(len(printed["rita37.pdf"]), 29)

    def test_rita_worksheet_r_prints(self):
        r = rita.compute_rita_worksheet_r(residence_municipality="Aurora", schedule_j_line_23_gain="6000",
                                          schedule_j_line_26_gain="4000", worksheet_l_row7_col1="8000",
                                          resident_pass_through_payments="100", reviewed=True)
        printed = self._fill("OH RITA Worksheet R", "OH-RITAR", r, "60.0000", "40.0000", "10000", "8000", "3200", "64")
        self.assertEqual(len(printed["rita37.pdf"]), 15)

    def test_cca_loss_worksheet_prints(self):
        r = cca_loss.compute_cca_loss_worksheet(members=[
            {"municipality": "Cleveland", "income_2025": "100000.00", "prior_nol": "-30000.00"},
            {"municipality": "West Milton", "income_2025": "20000.00", "prior_nol": "0"},
        ], reviewed=True)
        printed = self._fill("OH CCA loss worksheet", "OH-CCALOSS", r, "100000", "70000", "-30000", "20000")
        self.assertEqual(len(printed["cca-br.pdf"]), 6)


if __name__ == "__main__":
    unittest.main()
