"""2025 fiduciary nonresident / part-year schedules: KS K-41 Parts II-IV, WV Schedule NR,
DE Schedule C and FID-BEN, NM FID-B Schedule 1-2, FID-CR and FID-D.

Hand-worked examples come from the pinned 2025 official forms and instructions under references/state-local/.
"""
import io
import json
import os
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states
from taxora.reference_files import reference_path
from taxora.state_de_fid_ben import compute_fid_ben
from taxora.state_de_fiduciary import compute_de_schedule_c, compute_fid_tax
from taxora.state_ks_fiduciary import compute_k41, compute_k41_part2, compute_k41_part3, compute_k41_part4
from taxora.state_nm_fiduciary import (compute_fid1, compute_fid_b, compute_fid_b_schedule1,
                                       compute_fid_b_schedule2, compute_fid_cr, compute_fid_d)
from taxora.state_wv_fiduciary import compute_it141, compute_schedule_nr

ROOT = Path(__file__).resolve().parents[1]
D = Decimal
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})


def _ks_example():
    p2 = compute_k41_part2(1000, [{"resident": True, "percent": "20"}, {"resident": False, "percent": "30"}], "10", reviewed=True)
    p3 = compute_k41_part3(rows={"28": {"b": 10000, "c": 4000}, "31": {"b": 20000, "c": 10000},
                                 "37": {"b": 1000, "c": 400}, "45": {"b": 15000, "c": 6000}},
                           fiduciary_percent="40", federal_exemption="600", nonresident_beneficiary_percent="30",
                           undistributed_capital_gain="500", reviewed=True)
    p4 = compute_k41_part4([{"percent": "10"}, {"percent": "15"}], kansas_income=p3["49c"], reviewed=True)
    return p2, p3, p4


def _wv_example():
    income = {"3": {"federal": "50000", "wv": "20000"}, "4": {"federal": "10000", "wv": "10000"}}
    deductions = {"11": {"federal": "2000", "wv": "800"}}
    return compute_schedule_nr(income=income, deductions=deductions, distributions="3000",
                               federal_exemption="600", wv_taxable_income="58000", reviewed=True), income, deductions


class KansasPartsTests(unittest.TestCase):
    def test_part2_allocates_modification_and_remainder(self):
        # Line 27 = 1,000; 20% resident = 200, 30% nonresident = 300, charitable 10% = 100; fiduciary remainder 40% = 400.
        with ON:
            p2 = compute_k41_part2(1000, [{"resident": True, "percent": "20"}, {"resident": False, "percent": "30"}],
                                   "10", reviewed=True)
        self.assertEqual((p2["fiduciary_percent"], p2["fiduciary_amount"], p2["nonresident_percent"]),
                         (D(40), D(400), D(30)))
        self.assertEqual([(r["resident"], r["percent"], r["amount"]) for r in p2["rows"]],
                         [(True, D(20), D(200)), (False, D(30), D(300))])
        self.assertEqual((p2["charitable_amount"], p2["total_percent"], p2["total_amount"]), (D(100), D(100), D(1000)))
        # Negative modification: -1,000 -> -200, -300, -100 and fiduciary -400.
        neg = compute_k41_part2(-1000, [{"resident": True, "percent": "20"}, {"resident": False, "percent": "30"}],
                                "10", reviewed=True)
        self.assertEqual((neg["fiduciary_amount"], [r["amount"] for r in neg["rows"]]), (D(-400), [D(-200), D(-300)]))

    def test_part3_columns_and_exemption_formula(self):
        # 28: B 10,000 / C 4,000 -> D 1,600; 31: B 20,000 / C 10,000 -> D 4,000 + 500 undistributed = 4,500;
        # 37: B 1,000 / C 400 -> D 160; 45: B 15,000 / C 6,000 -> D 2,400.
        # 36: 30,000 / 14,000 / 6,100; 43: 1,000 / 400 / 160; 44: 29,000 / 13,600 / 5,940.
        # 47 B exemption 600; D = 600 x 5,940 / 29,000 = 122.9 -> 123.
        # 48: B 15,600 / C 6,000 / D 2,523; 49: 13,400 / 7,600 / 3,417; 51 = 7,600 x 30% = 2,280.
        _p2, p3, _p4 = _ks_example()
        got = {k: p3[k] for k in ("36b", "36c", "36d", "43d", "44b", "44c", "44d", "47b", "47c", "47d",
                                  "48d", "49b", "49c", "49d", "50c", "51c")}
        self.assertEqual(got, {"36b": 30000, "36c": 14000, "36d": 6100, "43d": 160, "44b": 29000, "44c": 13600,
                               "44d": 5940, "47b": 600, "47c": 0, "47d": 123, "48d": 2523, "49b": 13400,
                               "49c": 7600, "49d": 3417, "50c": D(30), "51c": 2280})
        # Zero/negative federal income in column B: the exemption allocates 0 to column D.
        zero = compute_k41_part3(rows={"37": {"b": 1000, "c": 400}}, fiduciary_percent="40",
                                 federal_exemption="600", reviewed=True)
        self.assertEqual((zero["47b"], zero["47d"]), (600, 0))

    def test_part4_withholding_and_return_wiring(self):
        p2, p3, p4 = _ks_example()
        # Part IV: 10% x 7,600 = 760 -> 19; 15% x 7,600 = 1,140 -> 28.5 -> 29; total 48.
        self.assertEqual([(r["income"], r["tax"]) for r in p4["rows"]], [(760, 19), (1140, 29)])
        self.assertEqual((p4["total_tax"], p4["6"]), (48, 48))
        # Nonresident K-41: line 1 = 3,417; line 2 = 0; line 3 = 3,417; tax 5.2% = 177.68 -> 178;
        # line 6 = 48; line 7 = 226; line 20 = 226.
        r = compute_k41(residency="nonresident", part3=p3, part4=p4, reviewed=True)
        self.assertEqual([r[k] for k in ("1", "2", "3", "4", "6", "7", "20", "23")],
                         [3417, 0, 3417, 178, 48, 226, 226, 226])
        # Resident estate or trust with nonresident beneficiaries: line 1 = 50,000; tax 2,703; line 6 = 48.
        res = compute_k41(federal_taxable_income=50000, part3=p3, part4=p4, reviewed=True)
        self.assertEqual([res[k] for k in ("1", "2", "4", "6", "7")], [50000, 0, 2703, 48, 2751])
        # Resident with Part II: line 2 = fiduciary share 400; 50,400 -> 1,196 + 27,400 x 5.58% = 2,724.92 -> 2,725.
        r2 = compute_k41(federal_taxable_income=50000, part2=p2, reviewed=True)
        self.assertEqual((r2["2"], r2["3"], r2["4"]), (400, 50400, 2725))

    def test_refusals(self):
        _p2, p3, p4 = _ks_example()
        for error, kw in (
            ("nonresident", {"residency": "nonresident"}),
            ("do not enter federal_taxable_income", {"residency": "nonresident", "federal_taxable_income": 50000, "part3": p3}),
            ("no modification", {"residency": "nonresident", "part3": p3, "modifications": 100}),
            ("may not claim", {"residency": "nonresident", "part3": p3, "other_state_credit": 10}),
            ("resident estates", {"residency": "nonresident", "part3": p3, "lump_sum_tax": 10}),
            ("not both", {"federal_taxable_income": 50000, "part4": p4, "nonresident_beneficiary_tax": 10}),
            ("part3 with part4", {"residency": "resident", "federal_taxable_income": 50000, "part4": p4}),
            ("does not match", {"federal_taxable_income": 50000, "part3": p3,
                                "part4": compute_k41_part4([{"percent": "10"}], kansas_income=1000, reviewed=True)}),
            ("not both", {"federal_taxable_income": 50000, "part2": compute_k41_part2(1000, reviewed=True), "modifications": 5}),
            ("compute_k41_part3", {"residency": "nonresident", "part3": {"49d": 1}}),
            ("compute_k41_part4", {"federal_taxable_income": 50000, "part3": p3, "part4": {"total_tax": 1}}),
            ("compute_k41_part2", {"federal_taxable_income": 50000, "part2": {"fiduciary_amount": 1}}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_k41(reviewed=True, **kw)
        for error, call in (
            ("reviewed", lambda: compute_k41_part2(100, reviewed=False)),
            ("true or false", lambda: compute_k41_part2(100, [{"resident": "yes", "percent": "10"}], reviewed=True)),
            ("as a number", lambda: compute_k41_part2(100, [{"resident": True, "percent": "x"}], reviewed=True)),
            ("four of each", lambda: compute_k41_part2(100, [{"resident": True, "percent": "1"}] * 5, reviewed=True)),
            ("more than 100%", lambda: compute_k41_part2(100, [{"resident": True, "percent": "60"}], "50", reviewed=True)),
            ("between 0 and 100", lambda: compute_k41_part2(100, [{"resident": True, "percent": "101"}], reviewed=True)),
            ("no entry line 99", lambda: compute_k41_part3(rows={"99": {"b": 1}}, reviewed=True)),
            ("between 0 and 100", lambda: compute_k41_part3(fiduciary_percent="101", reviewed=True)),
            ("cannot be negative", lambda: compute_k41_part3(rows={"37": {"b": "-5"}}, reviewed=True)),
            ("b and c only", lambda: compute_k41_part3(rows={"28": {"x": 1}}, reviewed=True)),
            ("four", lambda: compute_k41_part4([{"percent": "10"}] * 5, kansas_income=100, reviewed=True)),
            ("more than 100%", lambda: compute_k41_part4([{"percent": "60"}, {"percent": "50"}], kansas_income=100, reviewed=True)),
            ("give percent only", lambda: compute_k41_part4([{"percent": "10", "x": 1}], kansas_income=100, reviewed=True)),
            ("reviewed", lambda: compute_k41_part3(reviewed=False)),
            ("reviewed", lambda: compute_k41_part4([], kansas_income=1, reviewed=False)),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                call()


class WestVirginiaScheduleNrTests(unittest.TestCase):
    def test_schedule_nr_lines_and_percentage(self):
        # 9: 60,000 / 30,000; 16: 2,000 / 800; 17: 58,000 / 29,200.
        # 18 II = 3,000 x 29,200 / 58,000 = 1,510.34 -> 1,510; 21 = 600 both; 22: 3,600 / 2,110;
        # 23: 54,400 / 27,090. 25 = tax on 58,000 = 1,165.50 + 18,000 x 4.44% = 1,964.70 -> 1,965.
        # 26 = 27,090 / 54,400 = 0.497977 -> 0.4980; 27 = 1,965 x 0.4980 = 978.57 -> 979.
        nr, _income, _deductions = _wv_example()
        self.assertEqual({k: nr[k] for k in ("9i", "9ii", "17i", "17ii", "18i", "18ii", "21i", "21ii",
                                             "22i", "22ii", "23i", "23ii", "24", "25", "26", "27")},
                         {"9i": 60000, "9ii": 30000, "17i": 58000, "17ii": 29200, "18i": 3000, "18ii": 1510,
                          "21i": 600, "21ii": 600, "22i": 3600, "22ii": 2110, "23i": 54400, "23ii": 27090,
                          "24": 58000, "25": 1965, "26": D("0.4980"), "27": 979})

    def test_nonresident_return_uses_schedule_nr(self):
        nr, income, deductions = _wv_example()
        # Page 1 line 4 = 60,000 - 2,000 = 58,000; line 5 = Schedule NR line 27 = 979.
        r = compute_it141(federal_taxable_income="60000", residency="nonresident", subtractions="2000",
                          nr_income=income, nr_deductions=deductions, nr_distributions="3000",
                          nr_federal_exemption="600", reviewed=True)
        self.assertEqual([r[k] for k in ("1", "2", "3", "4", "5", "7", "10")], [60000, 0, 2000, 58000, 979, 979, 979])
        r2 = compute_it141(federal_taxable_income="60000", residency="nonresident", subtractions="2000",
                           schedule_nr=nr, reviewed=True)
        self.assertEqual(r2["5"], 979)
        # Withholding: Schedule SB line 8 = 10,000 -> line 9 = 482; combined line 10 = 979 + 482 = 1,461.
        r3 = compute_it141(federal_taxable_income="60000", residency="nonresident", subtractions="2000",
                           nr_income=income, nr_deductions=deductions, nr_distributions="3000",
                           nr_federal_exemption="600", nonresident_beneficiary_income="10000", reviewed=True)
        self.assertEqual((r3["9"], r3["10"]), (482, 1461))
        # Column I zero or less: the invoice percentage is 0.0000 per the instructions.
        z = compute_schedule_nr(income={"3": {"federal": "0", "wv": "0"}}, wv_taxable_income="10000", reviewed=True)
        self.assertEqual((z["26"], z["27"]), (D("0.0000"), 0))

    def test_refusals(self):
        nr, income, deductions = _wv_example()
        for error, call in (
            ("Schedule NR", lambda: compute_it141(federal_taxable_income=1000, residency="nonresident", reviewed=True)),
            ("must equal", lambda: compute_it141(federal_taxable_income=50000, residency="nonresident", schedule_nr=nr, reviewed=True)),
            ("compute_schedule_nr", lambda: compute_it141(federal_taxable_income=58000, residency="nonresident",
                                                         subtractions=2000, schedule_nr={"27": 1}, reviewed=True)),
            ("reviewed", lambda: compute_schedule_nr(income=income, wv_taxable_income=1, reviewed=False)),
            ("no income line 9", lambda: compute_schedule_nr(income={"9": {"federal": "1"}}, wv_taxable_income=1, reviewed=True)),
            ("no deduction line 9", lambda: compute_schedule_nr(deductions={"9": {"federal": "1"}}, wv_taxable_income=1, reviewed=True)),
            ("column I must be greater than zero", lambda: compute_schedule_nr(income={"3": {"federal": "0", "wv": "100"}}, wv_taxable_income=1, reviewed=True)),
            ("column II cannot exceed column I", lambda: compute_schedule_nr(income={"3": {"federal": "100", "wv": "200"}}, wv_taxable_income=1, reviewed=True)),
            ("give columns federal and wv", lambda: compute_schedule_nr(income={"1": {"wv": "1", "x": "2"}}, wv_taxable_income=1, reviewed=True)),
            ("cannot be negative", lambda: compute_schedule_nr(deductions={"10": {"federal": "-5"}}, wv_taxable_income=1, reviewed=True)),
            ("mappings", lambda: compute_schedule_nr(income=[], wv_taxable_income=1, reviewed=True)),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                call()


class NewMexicoFidBTests(unittest.TestCase):
    def test_schedule2_three_factors_and_single_factor(self):
        # Property 25,000 / 100,000 = 25.0000%; payroll 10,000 / 50,000 = 20.0000%;
        # sales 30,000 / 200,000 = 15.0000%; total 60.0000%, count 3, average 20.0000%.
        s2 = compute_fid_b_schedule2(property_everywhere="100000", property_new_mexico="25000",
                                     payroll_everywhere="50000", payroll_new_mexico="10000",
                                     sales_everywhere="200000", sales_new_mexico="30000", reviewed=True)
        self.assertEqual({k: s2[k] for k in ("1", "2", "3", "4", "4a", "5")},
                         {"1": D("25.0000"), "2": D("20.0000"), "3": D("15.0000"), "4": D("60.0000"),
                          "4a": 3, "5": D("20.0000")})
        # Single sales factor election: line 4 = 15.0000, count 1, average 15.0000.
        one = compute_fid_b_schedule2(sales_everywhere="200000", sales_new_mexico="30000",
                                      factors=("sales",), election=True, reviewed=True)
        self.assertEqual((one["4"], one["4a"], one["5"]), (D("15.0000"), 1, D("15.0000")))
        # 30,001 / 100,000 = 30.0010%.
        edge = compute_fid_b_schedule2(property_everywhere="100000", property_new_mexico="30001", reviewed=True)
        self.assertEqual(edge["1"], D("30.0010"))

    def test_schedule1_example_and_fid1_wiring(self):
        # Domiciled in NM: line 1 dividends 5,000 -> 5,000; line 4 rents 30,000 - 10,000 = 20,000 -> 20,000;
        # line 6 business 80,000 - 30,000 = 50,000 x Schedule 2 20% = 10,000.
        # 8: 115,000 / 40,000 / 75,000 / 35,000; 8a = 46.6667%.
        # 9 exemption 600 -> 280; 11 other 1,500 -> 700; 12: 2,100 / 980; 13: 72,900 / 34,020;
        # 16 = 34,020 / 72,900 = 46.6667%.
        s2 = compute_fid_b_schedule2(property_everywhere="100000", property_new_mexico="25000",
                                     payroll_everywhere="50000", payroll_new_mexico="10000",
                                     sales_everywhere="200000", sales_new_mexico="30000", reviewed=True)
        s1 = compute_fid_b_schedule1({"1": {"gross": "5000"},
                                      "4": {"gross": "30000", "expenses": "10000", "nm": "20000"},
                                      "6": {"gross": "80000", "expenses": "30000"}},
                                     deductions={"9": "600", "11": "1500"}, schedule2=s2, domiciled=True, reviewed=True)
        self.assertEqual({k: s1[k] for k in ("8_1", "8_2", "8_3", "8_4", "8a", "12_3", "12_4", "13_3", "13_4",
                                             "15_3", "15_4", "16")},
                         {"8_1": 115000, "8_2": 40000, "8_3": 75000, "8_4": 35000, "8a": D("46.6667"),
                          "12_3": 2100, "12_4": 980, "13_3": 72900, "13_4": 34020, "15_3": 72900, "15_4": 34020,
                          "16": D("46.6667")})
        pct = s1["16"]
        self.assertEqual(pct, D("46.6667"))
        # Wire line 16 to FID-1 line 6: tax on 75,000 = 2,716.50 + 8,500 x 4.9% = 3,133; x 46.6667% = 1,462.07 -> 1,462.
        f = compute_fid1(federal_taxable_income="75000", nm_percentage=pct, reviewed=True)
        self.assertEqual((f["5"], f["6"], f["7"]), (3133, D("46.6667"), 1462))

    def test_schedule1_other_cases(self):
        # Non-domiciled: dividends 5,000 allocate 0; rents 20,000 -> 12,000; business 50,000 -> 25,000.
        # 8: 75,000 / 37,000 -> 49.3333%.
        s1b = compute_fid_b_schedule1({"1": {"gross": "5000"}, "4": {"gross": "20000", "nm": "12000"},
                                       "6": {"gross": "50000", "nm": "25000"}}, domiciled=False, reviewed=True)
        self.assertEqual((s1b["8_3"], s1b["8_4"], s1b["16"]), (75000, 37000, D("49.3333")))
        # Loss allocated out of NM: rents 10,000 -> 5,000, business loss -40,000 -> -40,000;
        # 15: -30,000 / -35,000 = 116.6667%, capped at 100% because a loss was allocated out of NM.
        s1c = compute_fid_b_schedule1({"4": {"gross": "10000", "nm": "5000"},
                                       "6": {"gross": "0", "expenses": "40000", "nm": "-40000"}}, reviewed=True)
        self.assertEqual((s1c["15_3"], s1c["15_4"], s1c["16"]), (-30000, -35000, D("100.0000")))
        # Loss allocated out of NM: income 40,000 / 40,000, loss -20,000 / 0; 15: 20,000 / 40,000 = 200%,
        # capped at 100% because part of the loss was allocated outside NM.
        s1e = compute_fid_b_schedule1({"4": {"gross": "40000", "nm": "40000"},
                                       "6": {"gross": "0", "expenses": "20000", "nm": "0"}}, reviewed=True)
        self.assertEqual((s1e["15_3"], s1e["15_4"], s1e["16"]), (20000, 40000, D("100.0000")))
        # Lump sum: line 13 20,000 / 10,000 plus line 14 30,000 / 30,000 = 50,000 / 40,000 -> 80.0000%.
        s1d = compute_fid_b_schedule1({"4": {"gross": "20000", "nm": "10000"}},
                                      lump_sum={"gross": "30000", "taxable": "30000", "nm": "30000"}, reviewed=True)
        self.assertEqual((s1d["15_3"], s1d["15_4"], s1d["16"]), (50000, 40000, D("80.0000")))
        # compute_fid_b with schedule2_inputs: line 6 50,000 x 15% = 7,500; 50,000 / 50,000 = 15.0000%.
        b = compute_fid_b(income_rows={"6": {"gross": "80000", "expenses": "30000"}},
                          schedule2_inputs={"sales_everywhere": "200000", "sales_new_mexico": "30000",
                                            "factors": ("sales",), "election": True}, domiciled=True, reviewed=True)
        self.assertEqual((b["percentage"], b["schedule_2"]["5"], b["schedule_1"]["8_4"]),
                         (D("15.0000"), D("15.0000"), 7500))

    def test_schedule1_and_2_refusals(self):
        s2 = compute_fid_b_schedule2(sales_everywhere="200000", sales_new_mexico="30000", reviewed=True)
        for error, call in (
            ("reviewed", lambda: compute_fid_b_schedule2(reviewed=False)),
            ("cannot exceed everywhere", lambda: compute_fid_b_schedule2(sales_everywhere="10", sales_new_mexico="11", reviewed=True)),
            ("non-empty subset", lambda: compute_fid_b_schedule2(factors=("other",), reviewed=True)),
            ("greater than zero", lambda: compute_fid_b_schedule2(sales_everywhere="0", factors=("sales",), reviewed=True)),
            ("election=True", lambda: compute_fid_b_schedule2(property_everywhere="100000", property_new_mexico="1000",
                                                                sales_everywhere="200000", sales_new_mexico="30000",
                                                                factors=("sales",), reviewed=True)),
            ("positive everywhere", lambda: compute_fid_b_schedule2(reviewed=True)),
            ("reviewed", lambda: compute_fid_b_schedule1(reviewed=False)),
            ("cannot be negative or exceed", lambda: compute_fid_b_schedule1({"4": {"gross": "100", "nm": "101"}}, reviewed=True)),
            ("cannot be negative or exceed", lambda: compute_fid_b_schedule1({"4": {"gross": "100", "nm": "-1"}}, reviewed=True)),
            ("positive allocation", lambda: compute_fid_b_schedule1({"4": {"gross": "0", "expenses": "100", "nm": "1"}}, reviewed=True)),
            ("enter the allocation", lambda: compute_fid_b_schedule1({"4": {"gross": "100"}}, reviewed=True)),
            ("domiciled", lambda: compute_fid_b_schedule1({"1": {"gross": "100"}}, reviewed=True)),
            ("not both", lambda: compute_fid_b_schedule1({"6": {"gross": "100", "nm": "50"}}, schedule2=s2, reviewed=True)),
            ("compute_fid_b_schedule2", lambda: compute_fid_b_schedule1(schedule2={"5": 10}, reviewed=True)),
            ("greater than zero", lambda: compute_fid_b_schedule1({"4": {"gross": "0", "nm": "0"}}, deductions={"9": "100"}, domiciled=True, reviewed=True)),
            ("no income line 8", lambda: compute_fid_b_schedule1({"8": {"gross": "1"}}, reviewed=True)),
            ("no deduction line 8", lambda: compute_fid_b_schedule1(deductions={"8": "1"}, reviewed=True)),
            ("greater than zero", lambda: compute_fid_b_schedule1(deductions={"9": "100"}, reviewed=True)),
            ("domiciled must be true or false", lambda: compute_fid_b_schedule1(domiciled="yes", reviewed=True)),
            ("not both", lambda: compute_fid_b(schedule2=s2, schedule2_inputs={}, reviewed=True)),
            ("reviewed", lambda: compute_fid_b(reviewed=False)),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                call()


class NewMexicoCreditsAndWithholdingTests(unittest.TestCase):
    def test_fid_cr_totals_and_supplemental(self):
        # A01 non-refundable applied 300; F01 refundable applied 150 and refunded 50; C04 supplemental applied 100, refunded 25.
        # Line A = 550, line B = 75. Tax on 20,000 = 585, so line A (550) fits under the tax available.
        cr = compute_fid_cr([{"code": "A01", "approval": "V-1", "applied": "300"},
                             {"code": "F01", "applied": "150", "refundable": "50"}],
                            tax_available="585",
                            supplemental=[{"code": "C04", "applied": "100", "refundable": "25"}], reviewed=True)
        self.assertEqual((cr["A"], cr["B"], cr["rows_on_form"], cr["supplemental_rows"]), (550, 75, 2, 1))
        self.assertEqual([r["code"] for r in cr["rows"]], ["A01", "F01", "C04"])
        # Wiring: FID-1 line 11 = line A, line 12 = 585 - 550 = 35, line 34 = line B.
        f = compute_fid1(federal_taxable_income="20000", credits=cr["A"], refundable_credits=cr["B"], reviewed=True)
        self.assertEqual((f["11"], f["12"], f["34"]), (550, 35, 75))

    def test_fid_cr_refusals(self):
        for error, call in (
            ("reviewed", lambda: compute_fid_cr([], tax_available=100, reviewed=False)),
            ("not on the 2025 list", lambda: compute_fid_cr([{"code": "Z99", "applied": "1"}], tax_available=100, reviewed=True)),
            ("non-refundable", lambda: compute_fid_cr([{"code": "A01", "applied": "1", "refundable": "1"}], tax_available=100, reviewed=True)),
            ("five rows", lambda: compute_fid_cr([{"code": "A01", "applied": "1"}] * 6, tax_available=100, reviewed=True)),
            ("exceed the income tax available", lambda: compute_fid_cr([{"code": "A01", "applied": "101"}], tax_available=100, reviewed=True)),
            ("enter an amount applied", lambda: compute_fid_cr([{"code": "A01"}], tax_available=100, reviewed=True)),
            ("40 characters", lambda: compute_fid_cr([{"code": "A01", "approval": "x" * 41, "applied": "1"}], tax_available=100, reviewed=True)),
            ("give code", lambda: compute_fid_cr([{"applied": "1"}], tax_available=100, reviewed=True)),
            ("lists of credit rows", lambda: compute_fid_cr({"code": "A01"}, tax_available=100, reviewed=True)),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                call()

    def test_fid_d_totals_and_ties(self):
        # Nonresident withheld: 10,000 income, 590 withholding (5.9%); resident with reason code 1: 5,000.
        fd = compute_fid_d([{"resident": "N", "withholding_required": "Y", "net_income": "10000", "withholding": "590"},
                            {"resident": "R", "withholding_required": "N", "reason_code": 1, "net_income": "5000"}],
                           allocable_net_income="15000", composite_tax="0", reviewed=True)
        self.assertEqual((fd["line7_total"], fd["line8_total"], fd["line9_total"]), (15000, 590, 0))
        self.assertEqual([(r["resident"], r["reason_code"]) for r in fd["rows"]], [("N", None), ("R", 1)])
        # Composite: nonresident electing composite 1,000 x 5.9% = 59; ties to FID-1 line 21.
        fd2 = compute_fid_d([{"resident": "N", "withholding_required": "N", "reason_code": 11,
                              "net_income": "1000", "composite": "59"}], allocable_net_income="1000",
                            composite_tax="59", reviewed=True)
        self.assertEqual((fd2["line7_total"], fd2["line9_total"]), (1000, 59))

    def test_fid_d_refusals(self):
        base = {"resident": "N", "withholding_required": "Y", "net_income": "1000"}
        for error, call in (
            ("reviewed", lambda: compute_fid_d([], reviewed=False)),
            ("require electronic filing", lambda: compute_fid_d([base] * 51, reviewed=True)),
            ("resident must be N or R", lambda: compute_fid_d([{**base, "resident": "X"}], reviewed=True)),
            ("withholding_required must be Y or N", lambda: compute_fid_d([{**base, "withholding_required": "X"}], reviewed=True)),
            ("reason code from 1 to 11", lambda: compute_fid_d([{**base, "withholding_required": "N"}], reviewed=True)),
            ("reason code from 1 to 11", lambda: compute_fid_d([{**base, "withholding_required": "N", "reason_code": 12}], reviewed=True)),
            ("omit reason_code", lambda: compute_fid_d([{**base, "reason_code": 1}], reviewed=True)),
            ("non-resident beneficiaries", lambda: compute_fid_d([{**base, "resident": "R"}], reviewed=True)),
            ("composite tax applies to non-resident", lambda: compute_fid_d([{**base, "resident": "R", "withholding_required": "N", "reason_code": 1, "composite": "10"}], reviewed=True)),
            ("must equal FID-1 line 13", lambda: compute_fid_d([base], allocable_net_income="999", reviewed=True)),
            ("must equal FID-1 line 21", lambda: compute_fid_d([{**base, "composite": "5"}], composite_tax="0", reviewed=True)),
            ("give a list", lambda: compute_fid_d({}, reviewed=True)),
            ("resident, withholding_required and net_income", lambda: compute_fid_d([{"resident": "N"}], reviewed=True)),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                call()


class DelawareFiduciaryTests(unittest.TestCase):
    def test_fid_ben_lines_and_source_total(self):
        # FID-BEN lines 1-16; lines 4-11 are signed (capital gain -500).
        b = compute_fid_ben(federal_dni="10000", additions="500", subtractions="200", net_business_income="4000",
                            capital_gain="-500", other_gain="100", partnership_income="300", estate_trust_income="0",
                            rent_royalty_income="200", s_corp_income="0", farm_income="0",
                            nonrefundable_credits="10", refundable_credits="20", estimated_payments="30",
                            other_payments="5", previous_refunds="0", reviewed=True)
        self.assertEqual((b["1"], b["2"], b["3"], b["5"], b["11"], b["12"], b["16"]),
                         (10000, 500, 200, -500, 0, 10, 0))
        # Delaware-source helper: 4,000 - 500 + 100 + 300 + 0 + 200 = 4,100.
        self.assertEqual(b["delaware_source_total"], 4100)
        for error, kw in (
            ("reviewed", {"reviewed": False}),
            ("line 2 cannot be negative", {"additions": -1}),
            ("enter a dollar amount", {"federal_dni": "oops"}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_fid_ben(**{"federal_dni": 1000, "reviewed": True, **kw})

    def test_schedule_c_deduction_and_fid_tax_wiring(self):
        # Column 1: (10,000 + 1,000) x 183/365 = 11,000 x 50.1370% = 5,515.07 -> 5,515.
        # Column 2: (5,000 - 1,000) x 73/365 = 4,000 x 20.0000% = 800. Line 9 = 6,315 -> FID-TAX line 6.
        sc = compute_de_schedule_c([{"dni_share": "10000", "delaware_source": "0", "modification": "1000", "days_outside": 183},
                                    {"dni_share": "5000", "delaware_source": "0", "modification": "-1000", "days_outside": 73}],
                                   reviewed=True)
        self.assertEqual([(r["line_5"], r["percent"], r["deduction"]) for r in sc["rows"]],
                         [(11000, D("50.1370"), 5515), (4000, D("20.0000"), 800)])
        self.assertEqual(sc["9"], 6315)
        t = compute_fid_tax(federal_taxable_income="20000", schedule_c=sc, reviewed=True)
        # line 7 = 20,000 - 6,315 = 13,685; tax = 261 + 3,685 x 4.8% = 437.88 -> 438.
        self.assertEqual((t["6"], t["7"], t["8"]), (6315, 13685, 438))

    def test_schedule_c_refusals(self):
        row = {"dni_share": "10000", "delaware_source": "0", "modification": "1000", "days_outside": 183}
        for error, call in (
            ("reviewed", lambda: compute_de_schedule_c([row], reviewed=False)),
            ("three beneficiary columns", lambda: compute_de_schedule_c([row] * 4, reviewed=True)),
            ("line 5 cannot be negative", lambda: compute_de_schedule_c([{**row, "modification": "-20000"}], reviewed=True)),
            ("whole days from 0 to 365", lambda: compute_de_schedule_c([{**row, "days_outside": 366}], reviewed=True)),
            ("whole days from 0 to 365", lambda: compute_de_schedule_c([{**row, "days_outside": "x"}], reviewed=True)),
            ("give dni_share", lambda: compute_de_schedule_c([{"dni_share": "1"}], reviewed=True)),
            ("give a list", lambda: compute_de_schedule_c({"dni_share": "1"}, reviewed=True)),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                call()
        sc = compute_de_schedule_c([row], reviewed=True)
        for error, kw in (
            ("not both", {"income_nonresident_beneficiaries": 10, "schedule_c": sc}),
            ("compute_de_schedule_c", {"schedule_c": {"9": 1}}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_fid_tax(federal_taxable_income=20000, reviewed=True, **kw)


class FiduciaryNrPrintEntryAndPinTests(unittest.TestCase):
    def test_pins_and_maps(self):
        pins = json.loads((ROOT / "data" / "de-2025-sources-sha256.json").read_text(encoding="utf-8"))
        row = next(r for r in pins["files"] if r["file"] == "FID-BEN_2025.pdf")
        self.assertEqual(row["bytes"], 1342874)
        self.assertEqual(row["sha256"], "bda4fcfb0eecb75522345e4a5de8518f465575fad4c1b11abc9f6545a01b14ba")
        data = json.loads((ROOT / "data" / "state_print_maps" / "DE-FIDBEN-2025.json").read_text(encoding="utf-8"))
        self.assertEqual((data["form"], data["file"], data["sha256"]), ("DE FID-BEN", "FID-BEN_2025.pdf", row["sha256"]))
        self.assertEqual(len(data["lines"]), 16)
        self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), 16)
        self.assertEqual(sorted(data["lines"], key=int), [str(n) for n in range(1, 17)])
        self.assertIn("DE FID-BEN", entry_states.FORMS)
        nm = json.loads((ROOT / "data" / "nm-2025-sources-sha256.json").read_text(encoding="utf-8"))
        cr = next(r for r in nm["files"] if r["file"] == "2025fid-cr.pdf")
        self.assertEqual((cr["bytes"], cr["sha256"]),
                         (161905, "3bf34150888a3b21b8d7a024e994a4a6ef732b47c6f447a83f32071f503ca91b"))

    def test_printed_values_land_in_fid_ben_pdf(self):
        template = reference_path("state-local", "US-DE", "2025", "FID-BEN_2025.pdf")
        if not template.exists():
            self.skipTest("official FID-BEN PDF is not in this checkout (references/ is gitignored)")
        result = compute_fid_ben(federal_dni="12345", net_business_income="2345", capital_gain="-345",
                                 farm_income="678", refundable_credits="789", previous_refunds="16", reviewed=True)
        with ON:
            pdf, printed = print_states.fill("DE FID-BEN", template, result)
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        for value in ("12345", "2345", "345", "678", "789", "16"):
            self.assertIn(value, text)
        self.assertEqual(len(PdfReader(io.BytesIO(pdf)).pages), 1)

    def test_entry_screen_compute(self):
        with ON:
            self.assertEqual(entry_states.compute("DE FID-BEN", {"federal_dni": "10000", "refundable_credits": "25",
                                                                 "reviewed": "1"})["1"], 10000)
            self.assertEqual(entry_states.compute("DE FID-BEN", {"federal_dni": "10000", "refundable_credits": "25",
                                                                 "reviewed": "1"})["delaware_source_total"], 0)

    def test_switch_off_refuses_all_public_functions(self):
        calls = (
            lambda: compute_k41_part2(1, reviewed=True),
            lambda: compute_k41_part3(reviewed=True),
            lambda: compute_k41_part4([], kansas_income=1, reviewed=True),
            lambda: compute_schedule_nr(wv_taxable_income=1, reviewed=True),
            lambda: compute_de_schedule_c(reviewed=True),
            lambda: compute_fid_ben(reviewed=True),
            lambda: compute_fid_b_schedule2(reviewed=True),
            lambda: compute_fid_b_schedule1(reviewed=True),
            lambda: compute_fid_b(reviewed=True),
            lambda: compute_fid_cr(tax_available=1, reviewed=True),
            lambda: compute_fid_d(reviewed=True),
            lambda: compute_fid_tax(federal_taxable_income=1, schedule_c={"kind": "de_schedule_c", "9": 1}, reviewed=True),
        )
        with OFF:
            for call in calls:
                with self.subTest(call=call), self.assertRaisesRegex(ValueError, "not active"):
                    call()


if __name__ == "__main__":
    unittest.main()
