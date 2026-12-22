"""Form 1040 (2024) built from entered data, hand-checked end to end. Synthetic figures only.

The 2024 path uses the 2024 rules pinned by the prior 2024 pass:
- 2024 standard deduction $14,600 single (2024 Instructions for Form 1040 p. 34, Rev. Proc. 2023-34 .15);
- 2024 tax table (taxora/tax_table_2024.py from i1040gi--2024.pdf pp. 64-75);
- 2024 EIC table and Worksheet A (taxora/eic_2024.py, i1040gi--2024.pdf pp. 46-56);
- Schedule 8812 2024 CTC $2,000 per child, ACTC $1,700 (i1040s8--2024.pdf);
- Form 6251 2024 exemption $85,700 single, phase-out start $609,350 and 26%/28% rates
  (f6251--2024.pdf; year_rules.py 2024 entries).

Hand checks:
- Single, wages $50,000, standard deduction $14,600: line 15 $35,400; Tax Table single
  $35,400-35,450 column = $4,019; line 24 $4,019; withheld $4,000 -> owed $19.
- HOH, wages $25,000, one child age 10, standard deduction $21,900: line 15 $3,100; Tax
  Table HOH = $313; Schedule 8812 line 5 $2,000 (2024), line 14 $313, line 16b $1,700,
  line 20 15% x (25,000 - 2,500) = $3,375, so line 28 $1,687; 2024 EIC Table HOH one
  child at $25,000 = $3,845; refund $1,000 + $3,845 + $1,687 = $6,532.
- Single, wages $300,000, standard deduction $14,600, Form 6251 line 2i $150,000:
  line 15 $285,400; 2024 Tax Computation Worksheet 35% x 285,400 - 29,625.25 = $70,264.75;
  AMT line 4 = 285,400 + 14,600 + 150,000 = $450,000; exemption $85,700 (no phase-out);
  line 6 $364,300; 26% x 232,600 + 28% x 131,700 = $97,352; AMT = $27,087.25.
- Single, wages $30,000 plus $10,000 qualified dividends, standard deduction $14,600:
  line 15 $25,400; 0% capital gains rate applies up to $47,025, so tax is the ordinary
  component $15,400 at Tax Table = $1,619.
"""
import unittest

from taxora.form1040_from_data import FromDataError, form1040_from_data

ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}
ATTEST = {"filer_valid_ssns": True, "us_resident_all_year": True,
          "not_qualifying_child_of_another": True, "no_form_2555": True,
          "no_disallowance_requiring_8862": True}
CHILD = {"age_at_year_end": 10, "qualifying_child": True,
         "us_citizen_national_or_resident": True, "tin": "valid_ssn"}
STUDENT = {"credit": "aoc", "expenses": "4000",
           "answers": {"line23_aoc_claimed_4_prior_years": False, "line24_half_time_degree_program": True,
                       "line25_completed_first_4_years": False, "line26_drug_felony": False}}


def one(**kw):
    data = dict(filing_status="single", itemized=False, tax_year=2024,
                lines=dict(ZERO, **{"1z": "50000", "12e": "14600", "25d": "4000"}))
    data.update(kw)
    return form1040_from_data(**data)


class WageEarner2024(unittest.TestCase):
    def test_tax_table_2024(self):
        r = one()
        f = r["form1040"]
        self.assertEqual(r["tax_year"], 2024)
        self.assertEqual(f["11a"], "50000.00")
        self.assertEqual(f["15"], "35400.00")
        self.assertEqual(f["16"], "4019.00")
        self.assertEqual(f["18"], "4019.00")
        self.assertEqual(f["24"], "4019.00")
        self.assertEqual(f["33"], "4000.00")
        self.assertEqual(f["37"], "19.00")
        self.assertEqual(r["trace"]["line16_method"], "tax_table_or_tax_computation_worksheet")

    def test_qualified_dividends_zero_rate_2024(self):
        r = one(lines=dict(ZERO, **{"1z": "30000", "3a": "10000", "3b": "10000", "12e": "14600",
                                    "25d": "2000"}))
        f = r["form1040"]
        self.assertEqual(f["15"], "25400.00")
        self.assertEqual(f["16"], "1619.00")
        self.assertEqual(r["trace"]["qdcgt"]["rate_buckets"], {"zero": "10000.00", "fifteen": "0.00", "twenty": "0.00"})

    def test_2024_qbi_simplified(self):
        r = one(qbi={"trades": [{"qbi": "10000", "w2": "0", "ubia": "0", "sstb": False}]})
        self.assertEqual(r["form1040"]["13a"], "2000.00")
        self.assertEqual(r["trace"]["qbi"]["form"], "8995")
        self.assertEqual(r["trace"]["qbi"]["version"], "2024.US.8995.reviewed.1")

    def test_2024_qss_uses_the_single_qbi_threshold(self):
        # 2024 Form 8995 line 11: $383,900 MFJ only; QSS uses $191,950. Before QBI = 250,000 - 29,200.
        with self.assertRaisesRegex(FromDataError, "Form 8995-A for 2024 is not built"):
            one(filing_status="qss", lines=dict(ZERO, **{"1z": "250000", "12e": "29200", "25d": "0"}),
                qbi={"trades": [{"qbi": "50000", "w2": "0", "ubia": "0", "sstb": False}]})


class Credits2024(unittest.TestCase):
    def test_ctc_actc_eic_2024(self):
        r = form1040_from_data(
            filing_status="hoh", itemized=False, tax_year=2024,
            lines=dict(ZERO, **{"1z": "25000", "12e": "21900", "25d": "1000"}),
            eic={"qualifying_children": 1, "earned_income": "25000", "investment_income": "0",
                 "attestations": ATTEST},
            child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]})
        f = r["form1040"]
        self.assertEqual(f["15"], "3100.00")
        self.assertEqual(f["16"], "313.00")
        self.assertEqual(f["19"], "313.00")
        self.assertEqual(f["27a"], "3845.00")
        self.assertEqual(f["28"], "1687.00")
        self.assertEqual(f["33"], "6532.00")
        self.assertEqual(f["34"], "6532.00")
        s = r["trace"]["schedule8812"]["lines"]
        self.assertEqual(s["5"], "2000.00")      # 2024 CTC per child (not the 2025 $2,200)
        self.assertEqual(s["16b"], "1700.00")
        self.assertEqual(s["20"], "3375.00")
        self.assertEqual(r["trace"]["eic"]["worksheet"], "EIC Worksheet A")

    def test_education_credit_2024(self):
        r = one(education={"students": [STUDENT]})
        self.assertEqual(r["form1040"]["29"], "1000.00")
        self.assertEqual(r["form1040"]["20"], "1500.00")
        self.assertEqual(r["trace"]["form8863"]["tax_year"], 2024)


class AmT2024(unittest.TestCase):
    def test_amt_2024(self):
        r = one(lines=dict(ZERO, **{"1z": "300000", "12e": "14600", "25d": "50000"}),
                amt={"other_adjustments": {"2i": "150000"}})
        f = r["form1040"]
        self.assertEqual(f["16"], "70264.75")
        self.assertEqual(f["17"], "27087.25")
        self.assertEqual(f["18"], "97352.00")
        self.assertEqual(f["24"], "97352.00")
        self.assertEqual(f["37"], "47352.00")
        a = r["trace"]["form6251"]
        self.assertEqual((a["line4"], a["line5"], a["line6"], a["line7"]),
                         ("450000.00", "85700.00", "364300.00", "97352.00"))


class Refusals2024(unittest.TestCase):
    def test_year_bounds(self):
        for year in (2023, 2027, True, "2024"):
            with self.assertRaises(FromDataError):
                one(tax_year=year)

    def test_schedule_a_from_another_year_refused(self):
        with self.assertRaisesRegex(FromDataError, "must be a 2024 Schedule A result"):
            one(itemized=True, schedule_a={"itemize": True})

    def test_2025_only_capital_leaves_and_hsa_refused(self):
        with self.assertRaisesRegex(FromDataError, "for 2024 are not built"):
            one(capital={"schedule_d": {"line5": "0"}, "form8824": [{}]})
        with self.assertRaisesRegex(FromDataError, "Form 8889 for 2024"):
            one(hsa=[{"months": ["self"] * 12}])

    def test_schedule1_2024_worksheets_accepted(self):
        r = one(schedule1={"part1": {}, "options": {"educators": ["450"]}})
        self.assertEqual(r["form1040"]["10"], "300.00")  # 2024 limit, i1040gi 2024 line 11
        # se_line13 is a reviewed entered adjustment and stays allowed.
        r = one(schedule1={"part1": {}, "options": {"se_line13": "100"}})
        self.assertEqual(r["form1040"]["10"], "100.00")

    def test_form8995a_refused(self):
        with self.assertRaisesRegex(FromDataError, "Form 8995-A for 2024 is not built"):
            one(lines=dict(ZERO, **{"1z": "250000", "12e": "14600", "25d": "0"}),
                qbi={"trades": [{"qbi": "10000", "w2": "0", "ubia": "0", "sstb": False}]})

    def test_eic_schedule_inputs_refused(self):
        with self.assertRaisesRegex(FromDataError, "2024 Schedule EIC child and filer tests are not built"):
            one(eic={"filer": {}, "earned_income": "50000", "investment_income": "0", "children": []})

    def test_amt_2025_keys_refused(self):
        with self.assertRaises(FromDataError):
            one(amt={"schedule1a_line37": "1000"})
        with self.assertRaisesRegex(FromDataError, "line 2a must equal"):
            one(amt={"taxes_line2a": "1000"})
        with self.assertRaisesRegex(FromDataError, "line 2b is figured"):
            one(amt={"other_adjustments": {"2b": "1000"}})


if __name__ == "__main__":
    unittest.main()
