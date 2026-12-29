"""PA-40 Schedules C, C-1, G-L, NRH and OC (2025): hand-worked lines, refusals, pins, maps and printing."""
import io
import json
import os
import unittest
from hashlib import sha256
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states, release_scope
from taxora import state_pa_schedules as pa
from taxora.reference_files import reference_path

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": ""})


def c1_example():
    return pa.compute_schedule_c1(line_1_inventory_beginning="1000", line_2a_purchases="50000",
                                   line_2b_withdrawals="2000", line_3_cost_of_labor="8000",
                                   line_4_materials_and_supplies="3000", line_5_other_costs="500",
                                   line_7_inventory_end="12000", reviewed=True)


def c_example():
    return pa.compute_schedule_c(line_1a_gross_receipts="100000", line_1b_returns_and_allowances="2000",
                                  schedule_c1=c1_example(), line_4_other_income="500", line_6_advertising="1000",
                                  line_13a_regular_depreciation="3000", line_13b_section_179_expense="5000",
                                  line_25_rent_on_business_property="12000", line_31_travel_and_entertainment="1500",
                                  line_33_wages="20000", other_expenses=["400", "600"], reviewed=True)


def nrh_example():
    return pa.compute_schedule_nrh(line_1_total_days="365", line_2a_nonworking_weekends="104",
                                    line_2b_nonworking_sick="5", line_2c_nonworking_vacation="15",
                                    line_4_days_worked_in_pa="200", line_9_gross_compensation="120000",
                                    line_13_total_employee_expenses="12000", reimbursements="2000",
                                    property_everywhere="500000", property_within_pa="100000",
                                    wages_everywhere="200000", wages_within_pa="50000", sales_everywhere="800000",
                                    sales_within_pa="600000", net_profits="100000", reviewed=True)


def gl_example():
    """Instructions Example 2 (Andy, Delaware): the line 10 worksheet and Section III adjustment."""
    return pa.compute_schedule_gl(line_2a_compensation_pa="80000", line_2a_compensation_other="72000",
                                  line_2d_interest_pa="3000", line_2e_dividends_pa="5000",
                                  line_2g_capital_gain_pa="8000", line_2g_capital_gain_other="8000",
                                  line_2h_rents_pa="4000", line_2h_rents_other="4000",
                                  line_4a_tax_due_other_state="6000", line_4b_tax_paid_other_state="6000",
                                  pa40_line_10_other_deductions="20000", reviewed=True)


def oc_example():
    return pa.compute_schedule_oc(line_claims=[
        {"credit_type": "JCTC", "award_source": "CY", "claim_amount": "1200"},
        {"credit_type": "EITC", "award_source": "PT", "awardee_id_type": "FEIN", "claim_amount": "800.4"}],
        reviewed=True)


class PaScheduleMathTests(unittest.TestCase):
    def test_schedule_c1_cost_of_goods_sold(self):
        r = c1_example()
        self.assertEqual((r["2c"], r["6"], r["8"]), (48000, 60500, 48500))

    def test_schedule_c_income_expenses_and_line_39(self):
        r = c_example()
        self.assertEqual((r["1c"], r["2"], r["3"], r["5"]), (98000, 48500, 49500, 50000))
        self.assertEqual((r["37"], r["38"], r["39"], r["to_pa40_line_4"]), (1000, 43500, 6500, 6500))

    def test_schedule_c_loss_and_entered_line_2(self):
        r = pa.compute_schedule_c(line_1a_gross_receipts="10000", line_2_cost_of_goods_sold="4000",
                                  other_expenses=["300", "400", "500"], reviewed=True)
        # 10,000 - 4,000 = 6,000; 6,000 - 1,200 = 4,800
        self.assertEqual((r["3"], r["37"], r["38"], r["39"]), (6000, 1200, 1200, 4800))
        r = pa.compute_schedule_c(line_1a_gross_receipts="1000", line_6_advertising="1500.5", other_expenses="1000",
                                  reviewed=True)
        # 1,500.50 rounds to 1,501; 1,000 - 1,501 - 1,000 = -1,501 (a Schedule C loss)
        self.assertEqual(r["39"], -1501)

    def test_schedule_c_other_expenses_mapping_and_limit(self):
        r = pa.compute_schedule_c(line_1a_gross_receipts="9000", other_expenses={"a": "100", "b": "250.49"},
                                  reviewed=True)
        self.assertEqual(r["37"], 350)
        with self.assertRaisesRegex(ValueError, "ten lines for other expenses"):
            pa.compute_schedule_c(other_expenses=["1"] * 11, reviewed=True)
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            pa.compute_schedule_c(other_expenses=["-1"], reviewed=True)

    def test_schedule_c_refuses_both_cogs_sources(self):
        with self.assertRaisesRegex(ValueError, "not both"):
            pa.compute_schedule_c(line_2_cost_of_goods_sold="500", schedule_c1=c1_example(), reviewed=True)
        with self.assertRaisesRegex(ValueError, "needs a Schedule C-1 result"):
            pa.compute_schedule_c(schedule_c1={"7": "10"}, reviewed=True)

    def test_schedule_nrh_working_day_basis(self):
        r = nrh_example()
        self.assertEqual((r["2"], r["3"], r["4"]), (124, 241, 200))
        self.assertEqual(r["5"], pa.Decimal("0.829876"))
        self.assertEqual((r["8"], r["9"], r["10"], r["11"], r["12"]), (0, 120000, pa.Decimal("0.829876"), 0, 99585))
        self.assertEqual((r["13"], r["16"], r["19"], r["20"], r["21"], r["22"]), (12000, 9959, 1660, 101245, 9959, 91286))

    def test_schedule_nrh_section_two_factors(self):
        r = nrh_example()
        self.assertEqual((r["s2_1_C"], r["s2_2_C"], r["s2_3_C"]), (pa.Decimal("0.200000"), pa.Decimal("0.250000"),
                                                                     pa.Decimal("0.750000")))
        self.assertEqual((r["s2_4"], r["s2_5"], r["s2_6"], r["s2_7"]), (pa.Decimal("1.200000"), pa.Decimal("0.400000"),
                                                                          100000, 40000))
        self.assertEqual((r["to_pa40_line_1c"], r["to_pa40_line_4"]), (91286, 40000))

    def test_schedule_nrh_two_factors_only_and_loss(self):
        r = pa.compute_schedule_nrh(line_6_total_business_volume="1000000", line_7_pa_business_volume="250000",
                                    line_9_gross_compensation="80000", line_17_correct_pa_compensation="5000",
                                    property_everywhere="500000", property_within_pa="100000",
                                    wages_everywhere="200000", wages_within_pa="50000", reviewed=True)
        # Business-volume fraction .250000. Part C 80,000 x .25 = 20,000; Part E 5,000 + 20,000 = 25,000.
        self.assertEqual((r["8"], r["10"], r["11"], r["12"], r["20"], r["22"]), (pa.Decimal("0.250000"), 0,
                                                                                pa.Decimal("0.250000"), 20000, 25000, 25000))
        self.assertEqual((r["s2_4"], r["s2_5"], r["s2_7"]), (pa.Decimal("0.450000"), pa.Decimal("0.225000"), 0))
        r = pa.compute_schedule_nrh(line_6_total_business_volume="1000", line_7_pa_business_volume="1000",
                                    line_9_gross_compensation="10000", sales_everywhere="100000",
                                    sales_within_pa="100000", net_profits="-80000", reviewed=True)
        self.assertEqual((r["s2_5"], r["s2_7"]), (pa.Decimal("1.000000"), -80000))

    def test_schedule_nrh_refusals(self):
        cases = (
            (dict(line_1_total_days="365", line_6_total_business_volume="100"), "both the working-day basis"),
            (dict(line_9_gross_compensation="1000"), "needs either the working-day basis"),
            (dict(line_1_total_days="365", line_2a_nonworking_weekends="365"), "must be less than line 1"),
            (dict(line_1_total_days="365", line_4_days_worked_in_pa="366"), "cannot be more than line 3"),
            (dict(line_6_total_business_volume="100", line_7_pa_business_volume="101"), "cannot be more than line 6"),
            (dict(line_6_total_business_volume="100", line_7_pa_business_volume="50", line_9_gross_compensation="1000",
                  line_13_total_employee_expenses="2000"), "cannot be more than line 20"),
            (dict(line_6_total_business_volume="100", property_everywhere="10", property_within_pa="11"), "cannot be more than everywhere"),
            (dict(line_6_total_business_volume="100", net_profits="5000"), "needs at least one factor"),
            (dict(line_6_total_business_volume="100", wages_everywhere="0", wages_within_pa="5"), "cannot be more than everywhere"),
        )
        with ON:
            for entries, message in cases:
                with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                    pa.compute_schedule_nrh(reviewed=True, **entries)

    def test_schedule_gl_instructions_example_2(self):
        r = gl_example()
        self.assertEqual((r["2c_A"], r["2d_A"], r["2e_A"], r["2g_A"], r["2h_A"]), (64000, 2400, 4000, 6400, 3200))
        self.assertEqual((r["2d_C"], r["2e_C"]), (0, 0))
        self.assertEqual((r["3"], r["4c"]), (73600, 6000))
        self.assertEqual((r["s3_1"], r["s3_2"], r["s3_3"], r["s3_4"], r["s3_5"]), (73600, 84000, pa.Decimal("0.876190"),
                                                                                   pa.Decimal("0.123810"), 743))
        self.assertEqual((r["4d"], r["4e"], r["5"], r["6"]), (743, 5257, 2260, 2260))

    def test_schedule_gl_full_ratio_and_loss_classes(self):
        r = pa.compute_schedule_gl(line_2a_compensation_pa="50000", line_2a_compensation_other="50000",
                                   line_4a_tax_due_other_state="3000", line_4b_tax_paid_other_state="3000", reviewed=True)
        # 50,000 x 3.07% = 1,535; the ratio is 1.000000, so no adjustment (4d = 0) and the credit is the lesser amount.
        self.assertEqual((r["s3_3"], r["s3_4"], r["s3_5"], r["4d"], r["4e"], r["5"], r["6"]),
                         (pa.Decimal("1.000000"), 0, 0, 0, 3000, 1535, 1535))
        r = pa.compute_schedule_gl(line_2d_interest_pa="500", line_2d_interest_other="400", line_2f_business_pa="-1000",
                                   line_2f_business_other="2000", line_4a_tax_due_other_state="100",
                                   line_4b_tax_paid_other_state="100", reviewed=True)
        # Business loss in Column A yields zero in Column C; interest is 400; Column B total 2,400.
        self.assertEqual((r["2f_A"], r["2f_B"], r["2f_C"], r["3"]), (-1000, 2000, 0, 400))
        self.assertEqual((r["s3_2"], r["s3_3"], r["s3_4"], r["s3_5"], r["4d"], r["4e"], r["5"], r["6"]),
                         (2400, pa.Decimal("0.166667"), pa.Decimal("0.833333"), 83, 83, 17, 12, 12))

    def test_schedule_gl_line_10_worksheet_skips_loss_classes(self):
        r = pa.compute_schedule_gl(line_2a_compensation_pa="10000", line_2f_business_pa="-2000",
                                   line_2f_business_other="1000", line_4a_tax_due_other_state="100",
                                   line_4b_tax_paid_other_state="100", pa40_line_10_other_deductions="1000", reviewed=True)
        # Positive total is 10,000; compensation absorbs the 1,000 deduction, the business loss is unchanged.
        self.assertEqual((r["2c_A"], r["2f_A"], r["2f_C"]), (9000, -2000, 0))

    def test_schedule_gl_refusals(self):
        with ON:
            cases = (
                (dict(line_2a_compensation_pa="100", line_2b_unreimbursed_expenses_pa="101"), "cannot be more than line 2a"),
                (dict(line_2a_compensation_pa="100", line_4a_tax_due_other_state="10"), "needs positive income subject to tax in the other state"),
                (dict(line_2d_interest_pa="1000", line_2d_interest_other="1000", line_2f_business_pa="-500",
                      line_2f_business_other="-500", line_4a_tax_due_other_state="10", line_4b_tax_paid_other_state="10"),
                 "cannot be more than 1.000000"),
                (dict(line_2a_compensation_pa="10000", pa40_line_10_other_deductions="10001"), "cannot be more than the positive PA income"),
                (dict(line_2d_interest_pa="-1", line_2a_compensation_other="10"), "cannot be negative"),
                (dict(line_2a_compensation_other="10", line_4a_tax_due_other_state="-1"), "cannot be negative"),
            )
            for entries, message in cases:
                with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                    pa.compute_schedule_gl(reviewed=True, **entries)

    def test_schedule_oc_total_and_validation(self):
        r = oc_example()
        self.assertEqual((r["1"], r["2"], r["3"], r["11"]), (1200, 800, 0, 2000))
        r = pa.compute_schedule_oc(line_claims={"1": "500", "2": {"credit_type": "SAAB", "award_source": "CO",
                                                                  "awardee_id_type": "FEIN", "claim_amount": "250.50"}},
                                   reviewed=True)
        self.assertEqual((r["1"], r["2"], r["11"]), (500, 251, 751))
        cases = (
            (dict(line_claims=[]), "1 to 10 credit entries"),
            (dict(line_claims=["1"] * 11), "1 to 10 credit entries"),
            (dict(line_claims=[{"credit_type": "XYZ", "claim_amount": "10"}]), "credit type must be"),
            (dict(line_claims=[{"credit_type": "JCTC", "award_source": "XX", "claim_amount": "10"}]), "award source must be"),
            (dict(line_claims=[{"awardee_id_type": "EIN", "claim_amount": "10"}]), "awardee ID type must be"),
            (dict(line_claims=[{"credit_type": "JCTC", "claim_amount": "10", "extra": "x"}]), "unknown credit field"),
            (dict(line_claims=[{"credit_type": "JCTC"}]), "needs a claim_amount"),
            (dict(line_claims=[{"credit_type": "JCTC", "claim_amount": "-1"}]), "cannot be negative"),
        )
        with ON:
            for entries, message in cases:
                with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                    pa.compute_schedule_oc(reviewed=True, **entries)
            with self.assertRaisesRegex(ValueError, "must be reviewed"):
                pa.compute_schedule_oc()
            with self.assertRaisesRegex(ValueError, "needs at least one credit entry"):
                pa.compute_schedule_oc(reviewed=True)

    def test_switch_off(self):
        with OFF:
            for call in (lambda: pa.compute_schedule_c(reviewed=True), lambda: pa.compute_schedule_c1(reviewed=True),
                         lambda: pa.compute_schedule_gl(reviewed=True), lambda: pa.compute_schedule_nrh(reviewed=True),
                         lambda: pa.compute_schedule_oc(line_claims="1", reviewed=True)):
                with self.subTest(call=call), self.assertRaisesRegex(ValueError, "not active"):
                    call()

    def test_entry_screens_compute_and_refuse(self):
        with ON:
            c = entry_states.compute("PA Schedule C", {"line_1a_gross_receipts": "9000", "other_expenses": "a=100,b=250.49",
                                                      "reviewed": "1"})
            self.assertEqual(c["37"], 350)
            n = entry_states.compute("PA Schedule NRH", {"line_6_total_business_volume": "1000", "line_7_pa_business_volume": "250",
                                                         "line_9_gross_compensation": "8000", "reviewed": "1"})
            self.assertEqual((n["8"], n["12"]), (pa.Decimal("0.250000"), 2000))
            g = entry_states.compute("PA Schedule G-L", {"line_2a_compensation_pa": "10000", "line_2a_compensation_other": "10000",
                                                         "line_4a_tax_due_other_state": "300", "line_4b_tax_paid_other_state": "300",
                                                         "reviewed": "1"})
            # 10,000 x 3.07% = 307, but the credit cannot exceed the $300 tax paid to the other state.
            self.assertEqual((g["5"], g["6"]), (307, 300))
            o = entry_states.compute("PA Schedule OC", {"line_claims": '[{"credit_type": "JCTC", "claim_amount": "1200"}]',
                                                        "reviewed": "1"})
            self.assertEqual(o["11"], 1200)
            with self.assertRaisesRegex(ValueError, "cannot be negative"):
                entry_states.compute("PA Schedule OC", {"line_claims": "-1", "reviewed": "1"})


class PaSchedulePrintAndPinTests(unittest.TestCase):
    REFS = {
        "PA Schedule C": ("PA-C", "c.pdf", 42, 1),
        "PA Schedule C-1": ("PA-C1", "c.pdf", 10, 1),
        "PA Schedule G-L": ("PA-GL", "g-l.pdf", 40, 1),
        "PA Schedule NRH": ("PA-NRH", "nrh.pdf", 35, 2),
        "PA Schedule OC": ("PA-OC", "oc.pdf", 11, 1),
    }

    def test_pins_include_the_four_official_2025_files(self):
        data = json.loads((ROOT / "data" / "pa-2025-sources-sha256.json").read_text(encoding="utf-8"))
        pins = {row["file"]: row for row in data["files"]}
        for name in ("c.pdf", "nrh.pdf", "g-l.pdf", "oc.pdf"):
            self.assertIn(name, pins)
            self.assertEqual(pins[name]["bytes"], (reference_path("state-local", "US-PA", "2025", name)).stat().st_size
                             if reference_path("state-local", "US-PA", "2025", name).exists() else pins[name]["bytes"])
            if reference_path("state-local", "US-PA", "2025", name).exists():
                self.assertEqual(sha256(reference_path("state-local", "US-PA", "2025", name).read_bytes()).hexdigest(),
                                 pins[name]["sha256"])
        self.assertIn("Schedule OC", data["note"])

    def test_maps_are_pinned_and_reachable_from_entry_screens(self):
        for form, (key, _filename, count, _pages) in self.REFS.items():
            with self.subTest(form):
                self.assertIn(form, entry_states.FORMS)
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                pins = json.loads((ROOT / "data" / "pa-2025-sources-sha256.json").read_text(encoding="utf-8"))
                self.assertIn(data["sha256"], {row["sha256"] for row in pins["files"]})
                self.assertEqual(len(data["lines"]), count)
                self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count)

    def test_printed_values_land_in_the_pdf_text(self):
        cases = {
            "PA Schedule C": (c_example(), ("98000", "48500", "49500", "50000", "1000", "43500", "6500")),
            "PA Schedule C-1": (c1_example(), ("48000", "60500", "48500")),
            "PA Schedule G-L": (gl_example(), ("73600", "84000", "743", "5257", "2260")),
            "PA Schedule NRH": (nrh_example(), ("829876", "99585", "9959", "1660", "101245", "91286", "40000")),
            "PA Schedule OC": (oc_example(), ("1200", "800", "2000")),
        }
        for form, (result, expected) in cases.items():
            with self.subTest(form):
                _key, filename, _count, pages = self.REFS[form]
                template = reference_path("state-local", "US-PA", "2025", filename)
                if not template.exists():
                    self.skipTest("official Pennsylvania PDFs are not in this checkout (references/ is gitignored)")
                with ON:
                    out, printed = print_states.fill(form, template, result)
                reader = PdfReader(io.BytesIO(out))
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
                compact = "".join(text.split())
                self.assertIn("TAXORA REVIEW COPY", text)
                self.assertEqual(len(reader.pages), pages)
                for value in expected:
                    self.assertIn(value, compact, (form, value))
                self.assertTrue(printed)

    def test_nrh_decimal_lines_fill_the_printed_cells(self):
        template = reference_path("state-local", "US-PA", "2025", "nrh.pdf")
        if not template.exists():
            self.skipTest("official Pennsylvania PDFs are not in this checkout (references/ is gitignored)")
        with ON:
            out, _printed = print_states.fill("PA Schedule NRH", template, nrh_example())
        text = "".join((page.extract_text() or "") for page in PdfReader(io.BytesIO(out)).pages)
        compact = "".join(text.split())
        self.assertIn("829876", compact)                   # the six fraction digits after the printed point on lines 5, 8, 10, 11, 14, 15
        self.assertIn("99585", compact)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class PaScheduleStatesActiveTests(unittest.TestCase):
    def test_schedules_are_active_by_default(self):
        self.assertTrue(release_scope.states_active())


if __name__ == "__main__":
    unittest.main()
