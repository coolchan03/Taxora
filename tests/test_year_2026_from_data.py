"""Form 1040 (2026) built from entered data, hand-checked end to end. Synthetic figures only.

Hand checks (all from the 2026 sources pinned by the 2026 pass):
- Single, wages $50,000, standard deduction $16,100 (Rev. Proc. 2025-32 .14): line 15 $33,900;
  2026 Publication 1040 Tax Table single row $33,900-33,950 = $3,823; line 24 $3,823;
  withheld $4,000 -> refund $177.
- HOH, wages $25,000, one child age 10, standard deduction $24,150: line 15 $850; Tax Table HOH
  row $850-875 = $86; 2026 Schedule 8812 line 5 $2,200, line 14 $86, line 16b $1,700, line 19
  $22,500, line 20 15% x $22,500 = $3,375, so line 28 $1,700; 2026 EIC Table HOH one child at
  $25,000 (phase-out from $23,890 at 15.98% on the $25,025 midpoint) = $4,246; refund
  $1,000 + $4,246 + $1,700 = $6,946.
- Single, wages $30,000 plus $10,000 qualified dividends, standard deduction $16,100:
  line 15 $23,900; the 0% capital gains rate applies up to $49,450, so all $10,000 is at 0%;
  ordinary component $13,900 at the 2026 Tax Table = $1,423.
- Single, $10,000 QBI: simplified Form 8995 deduction $2,000; line 15 $31,900; table tax $3,583.
- Single, $50,000 wages and a $4,000 AOC student: Form 8863 line 7 $2,500, refundable 40%
  $1,000 (line 29), nonrefundable $1,500 (line 20); tax before credits $3,823, after credits
  $2,323; withholding $4,000 + $1,000 = $5,000 -> overpayment $2,677.
"""
import unittest

from taxora.amt_6251 import AmtError
from taxora.form1040_from_data import FromDataError, form1040_from_data

ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}
ATTEST = {"filer_valid_ssns": True, "us_resident_all_year": True,
          "not_qualifying_child_of_another": True, "no_form_2555": True,
          "no_disallowance_requiring_8862": True}
CHILD = {"age_at_year_end": 10, "qualifying_child": True,
         "us_citizen_national_or_resident": True, "tin": "valid_ssn"}
FILER = {"birth_date": "1990-06-01", "valid_ssn_by_due_date": True, "files_form_2555": False,
         "could_be_qualifying_child_of_another": False, "can_be_claimed_as_dependent": False}
CHILD_KID = {"relationship": "son", "days_lived_with_you_in_us": 365, "valid_ssn": True}
STUDENT = {"credit": "aoc", "expenses": "4000",
           "answers": {"line23_aoc_claimed_4_prior_years": False, "line24_half_time_degree_program": True,
                       "line25_completed_first_4_years": False, "line26_drug_felony": False}}


def one(**kw):
    data = dict(filing_status="single", itemized=False, tax_year=2026,
                lines=dict(ZERO, **{"1z": "50000", "12e": "16100", "25d": "4000"}))
    data.update(kw)
    return form1040_from_data(**data)


class WageEarner2026(unittest.TestCase):
    def test_tax_table_2026(self):
        r = one()
        f = r["form1040"]
        self.assertEqual(r["tax_year"], 2026)
        self.assertEqual(f["11a"], "50000.00")
        self.assertEqual(f["15"], "33900.00")
        self.assertEqual(f["16"], "3823.00")
        self.assertEqual(f["18"], "3823.00")
        self.assertEqual(f["24"], "3823.00")
        self.assertEqual(f["33"], "4000.00")
        self.assertEqual(f["34"], "177.00")
        self.assertEqual(f["37"], "0.00")
        self.assertEqual(r["trace"]["line16_method"], "tax_table_or_tax_computation_worksheet")

    def test_qualified_dividends_zero_rate_2026(self):
        r = one(lines=dict(ZERO, **{"1z": "30000", "3a": "10000", "3b": "10000", "12e": "16100",
                                    "25d": "2000"}))
        f = r["form1040"]
        self.assertEqual(f["15"], "23900.00")
        self.assertEqual(f["16"], "1423.00")
        self.assertEqual(r["trace"]["qdcgt"]["rate_buckets"],
                         {"zero": "10000.00", "fifteen": "0.00", "twenty": "0.00"})

    def test_2026_qbi_simplified(self):
        r = one(qbi={"trades": [{"qbi": "10000", "w2": "0", "ubia": "0", "sstb": False}]})
        self.assertEqual(r["form1040"]["13a"], "2000.00")
        self.assertEqual(r["form1040"]["15"], "31900.00")
        self.assertEqual(r["form1040"]["16"], "3583.00")
        self.assertEqual(r["trace"]["qbi"]["form"], "8995")
        self.assertEqual(r["trace"]["qbi"]["version"], "2026.US.8995.reviewed.1")

    def test_2026_qss_uses_the_single_qbi_threshold(self):
        # Rev. Proc. 2025-32 .26: $403,500 MFJ, $201,750 QSS. Before QBI = 250,000 - 32,200.
        # Above the simplified limit, the 2026 thresholds and provisional form mechanics now run and are marked.
        r = one(filing_status="qss", lines=dict(ZERO, **{"1z": "250000", "12e": "32200", "25d": "0"}),
                qbi={"trades": [{"qbi": "50000", "w2": "0", "ubia": "0", "sstb": False}]})
        # $10,000 less $10,000 x ($217,800 - $201,750) / $75,000.
        self.assertEqual(r["form1040"]["13a"], "7860.00")
        self.assertTrue(r["provisional_2026"])
        self.assertIn("f8995a", r["provisional_sources"])
        self.assertIn("PROVISIONAL 2026", r["unverified"])


class Credits2026(unittest.TestCase):
    def test_ctc_actc_eic_2026(self):
        r = form1040_from_data(
            filing_status="hoh", itemized=False, tax_year=2026,
            lines=dict(ZERO, **{"1z": "25000", "12e": "24150", "25d": "1000"}),
            eic={"qualifying_children": 1, "earned_income": "25000", "investment_income": "0",
                 "attestations": ATTEST},
            child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]})
        f = r["form1040"]
        self.assertEqual(f["15"], "850.00")
        self.assertEqual(f["16"], "86.00")
        self.assertEqual(f["19"], "86.00")
        self.assertEqual(f["27a"], "4246.00")
        self.assertEqual(f["28"], "1700.00")
        self.assertEqual(f["33"], "6946.00")
        self.assertEqual(f["34"], "6946.00")
        s = r["trace"]["schedule8812"]["lines"]
        self.assertEqual(s["5"], "2200.00")      # 2026 CTC per child
        self.assertEqual(s["16b"], "1700.00")
        self.assertEqual(s["20"], "3375.00")
        self.assertEqual(r["trace"]["eic"]["worksheet"], "EIC Worksheet A")

    def test_education_credit_2026(self):
        r = one(education={"students": [STUDENT]})
        self.assertEqual(r["form1040"]["29"], "1000.00")
        self.assertEqual(r["form1040"]["20"], "1500.00")
        self.assertEqual(r["form1040"]["34"], "2677.00")
        self.assertEqual(r["trace"]["form8863"]["tax_year"], 2026)


class Refusals2026(unittest.TestCase):
    def test_year_bounds(self):
        for year in (2023, 2027, True, "2026"):
            with self.assertRaises(FromDataError):
                one(tax_year=year)

    def test_schedule_a_workpaper_needs_a_2026_result(self):
        with self.assertRaisesRegex(FromDataError, "schedule_a must be a 2026 Schedule A result"):
            one(itemized=True, schedule_a={"itemize": True})

    def test_capital_schedule_d_2026_accepted_and_hsa_wired(self):
        # Schedule D 2026 lines 1a-16 and 21 flow to line 7a (tests/test_form1040_schedule_d_2026.py).
        self.assertEqual(one(capital={"schedule_d": {"line5": "0"}})["form1040"]["7a"], "0.00")
        # Self-only full year: $4,400 limit; a $1,000 nonqualified distribution is taxed 20% on line 13c.
        r = one(hsa=[{"months": ["self"] * 12, "line2": "5000", "line14a": "1000"}])
        self.assertEqual(r["schedule1"]["13"], "4400.00")
        self.assertEqual(r["form1040"]["8"], "1000.00")
        self.assertEqual((r["schedule2"]["13c"], r["schedule2"]["14"], r["schedule2"]["21"]),
                         ("200.00", "200.00", "200.00"))
        self.assertNotIn("17c", r["schedule2"])
        self.assertEqual(r["form1040"]["23"], "200.00")
        # Eligible for the first six months only: 6 x 4,400 / 12 = 2,200.
        r = one(hsa=[{"months": ["self"] * 6 + ["none"] * 6, "line2": "5000"}])
        self.assertEqual(r["schedule1"]["13"], "2200.00")

    def test_schedule1_worksheets_refused(self):
        with self.assertRaisesRegex(FromDataError, "2026 Schedule 1 worksheets are not built"):
            one(schedule1={"part1": {}, "options": {"educators": {"you": "200"}}})
        r = one(schedule1={"part1": {}, "options": {"se_line13": "100"}})
        self.assertEqual(r["form1040"]["10"], "100.00")

    def test_form8995a_uses_2026_thresholds_on_provisional_form(self):
        r = one(lines=dict(ZERO, **{"1z": "250000", "12e": "16100", "25d": "0"}),
                qbi={"trades": [{"qbi": "10000", "w2": "0", "ubia": "0", "sstb": False}]})
        self.assertEqual(r["trace"]["qbi"]["form"], "8995-A")
        self.assertTrue(r["trace"]["qbi"]["provisional_2026"])
        # Deduction = 2,000 less 2,000 x (233,900 - 201,750) / 75,000.
        self.assertEqual(r["form1040"]["13a"], "1142.67")
        self.assertTrue(r["provisional_2026"])
        self.assertEqual(r["provisional_sources"], ["f8995a"])
        self.assertIn("PROVISIONAL 2026", r["unverified"])

    def test_eic_schedule_inputs_2026(self):
        r = one(lines=dict(ZERO, **{"1z": "25000", "12e": "24150", "25d": "1000"}),
                filing_status="hoh",
                eic={"filer": dict(FILER, main_home_in_us_over_half_2026=True,
                                   nonresident_alien_part_of_2026=False),
                     "children": [dict(CHILD_KID, birth_date="2016-05-01")],
                     "earned_income": "25000", "investment_income": "0",
                     "no_disallowance_requiring_8862": True})
        self.assertEqual(r["form1040"]["27a"], "4246.00")
        self.assertEqual(r["trace"]["eic"]["schedule_eic"]["qualifying_children"], 1)

    def test_amt_2026(self):
        # Wages $50,000; standard deduction $16,100; regular tax $3,823. A $600,000 ISO
        # adjustment makes Form 6251 line 4 $650,000: exemption $90,100 - 50% x $150,000 =
        # $15,100; line 6 $634,900; tentative minimum tax 28% x $634,900 - $4,890 = $172,882;
        # AMT = $172,882 - $3,823 = $169,059.
        r = one(amt={"other_adjustments": {"2i": "600000"}})
        f = r["form1040"]
        self.assertEqual(r["trace"]["form6251"]["line4"], "650000.00")
        self.assertEqual(r["trace"]["form6251"]["line5"], "15100.00")
        self.assertEqual(r["trace"]["form6251"]["line7"], "172882.00")
        self.assertEqual(f["17"], "169059.00")
        self.assertEqual(f["18"], "172882.00")
        self.assertEqual(r["schedule2"]["2"], "169059.00")

    def test_amt_2026_mfs_over_640200_adds_half_the_excess(self):
        # Line 4 = 700,000 + 50% x (700,000 - 640,200) = 729,900; the exemption is gone.
        r = one(filing_status="mfs", lines=dict(ZERO, **{"1z": "700000", "12e": "16100", "25d": "0"}), amt={})
        f = r["trace"]["form6251"]
        self.assertEqual((f["line4"], f["line5"], f["line6"]), ("729900.00", "0.00", "729900.00"))

    def test_schedule_2_and_3_supported_lines_wired(self):
        # 2026 Schedule 2 (final 2026 form face): line 14 = 13a-13z = 20 (13c);
        # line 15 = 4-11 + 14 = 1,000 + 100 + 50 + 30 + 20 = 1,200; line 16c = 12 + 8 = 20;
        # line 17d = 10 + 5 = 15; line 20 = 16c + 17d + 18 + 19c = 20 + 15 + 15 = 50;
        # line 21 = 15 + 20 = 1,250 -> Form 1040 line 23.
        r = one(schedule2={"4": "1000", "5": "100", "6": "50", "11": "30", "13c": "20",
                           "16a": "12", "16b": "8", "17b": "10", "17c": "5", "18": "15"},
                schedule3={"2": "100", "4": "50", "5a": "25", "6b": "10", "6c": "15", "6g": "5",
                           "6h": "7", "10": "300"})
        s2, f = r["schedule2"], r["form1040"]
        self.assertEqual((s2["1z"], s2["3"], s2["14"], s2["15"]),
                         ("0.00", "0.00", "20.00", "1200.00"))
        self.assertEqual((s2["16c"], s2["17d"], s2["19c"], s2["20"], s2["21"]),
                         ("20.00", "15.00", "0.00", "50.00", "1250.00"))
        self.assertEqual((f["17"], f["23"]), ("0.00", "1250.00"))
        s3 = r["schedule3"]
        self.assertEqual((s3["7"], s3["8"]), ("37.00", "212.00"))
        self.assertEqual((s3["14"], s3["15"]), ("0.00", "300.00"))
        self.assertEqual((f["20"], f["31"]), ("212.00", "300.00"))

    def test_schedule_2_and_3_unsupported_lines_refused(self):
        for key in ("1b", "9", "10", "12", "13e", "17a", "19b"):
            with self.assertRaisesRegex(FromDataError, f"Schedule 2 line {key} for 2026 is not built"):
                one(schedule2={key: "100"})
        with self.assertRaisesRegex(FromDataError, "Schedule 3 line 1 for 2026 is not built"):
            one(schedule3={"1": "300.01"})                   # over $300 needs Form 1116
        for key in ("5b", "6e", "11", "12", "13c"):
            with self.assertRaisesRegex(FromDataError, f"Schedule 3 line {key} for 2026 is not built"):
                one(schedule3={key: "100"})

    def test_a_small_foreign_tax_credit_needs_no_form_1116(self):
        plain, credited = one(), one(schedule3={"1": "250"})
        self.assertEqual(credited["form1040"]["20"], "250.00")
        line10 = lambda r: float(r["trace"]["form6251"]["line10"])
        self.assertEqual(line10(plain) - line10(credited), 250)

    def test_instruction_dependent_schedule_lines_use_2025_instructions_provisionally(self):
        r = one(schedule2={"7": "100", "13a": "20"}, schedule3={"13b": "30"})
        self.assertTrue(r["provisional_2026"])
        self.assertEqual(r["provisional_sources"], ["i1040gi"])
        self.assertIn("PROVISIONAL 2026", r["unverified"])
        self.assertIn("2026 Form 1040 instructions", r["unverified"])
        self.assertIn("CHANGE WHEN FINAL 2026 SOURCES POST", r["unverified"])
        self.assertEqual(r["schedule2"]["15"], "120.00")
        self.assertEqual(r["schedule2"]["21"], "120.00")
        self.assertEqual(r["form1040"]["23"], "120.00")
        self.assertEqual(r["schedule3"]["14"], "30.00")
        self.assertEqual(r["form1040"]["31"], "30.00")
        with self.assertRaisesRegex(FromDataError, "Unknown Schedule 2 line"):
            one(schedule2={"99": "1"})
        with self.assertRaisesRegex(FromDataError, "Schedule 2 line 3 is a total figured here"):
            one(schedule2={"3": "1"})
        with self.assertRaisesRegex(FromDataError, "Schedule 3 line 8 is a total figured here"):
            one(schedule3={"8": "1"})


if __name__ == "__main__":
    unittest.main()
