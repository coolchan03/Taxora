"""2025 fiduciary gaps: PA-41 Schedule N/RK-1/NRK-1, MO-NRF (+ the MO-1041 link), OK Form 513-NR and WI Form 2 Schedule NR/2K-1.

Hand-worked examples come from the pinned official 2025 forms and instructions: PA-41 N 06-25, PA-41 RK-1/NRK-1 MOD 06-25,
MO-NRF (Revised 12-2025), the Oklahoma 513-NR packet pages 20-24 and the 2025 trusts and estates tax table, and the
Wisconsin 2025 I-052, I-021 and I-022 instructions from revenue.wi.gov. The Wisconsin schedule PDFs time out from this
host, so those two forms are read from the official web pages and are not pinned here; they have no print map yet.
"""
import inspect
import io
import json
import os
import re
import unittest
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states
from taxora import state_mo_fiduciary as mo
from taxora import state_pa_fiduciary as pa
from taxora.reference_files import reference_path
from taxora.state_mo_fiduciary import compute_mo_nrf
from taxora.state_ok_fiduciary import compute as compute_513_resident
from taxora.state_ok_fiduciary import compute_513_nr, fiduciary_tax
from taxora.state_pa_fiduciary import compute_nrk1, compute_rk1, compute_schedule_n
from taxora.state_wi_form2 import compute_wi_2k1, compute_wi_form2, compute_wi_schedule_nr
from test_state_mo_schedules import keys as run

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})

_OK_NAMES = {}
for _name in inspect.signature(compute_513_nr).parameters:
    _match = re.match(r"line_(\d+[a-z]*\d?)_", _name)
    if _match:
        _OK_NAMES[_match.group(1)] = _name


def ok513(reviewed=True, **lines):
    """Call Form 513-NR with short line names (1a, 26b, 44b, ...)."""
    return compute_513_nr(reviewed=reviewed, **{_OK_NAMES[k]: v for k, v in lines.items()})


def schedule_n_example():
    # PA-41 Schedule N, Section I: 1 = 500; 2a x 2b = 100,000 x 40% = 40,000; 2e = 45,000;
    # 3c = 30,000; 4c = 5,000; 6 = 84,500; 7 = lesser of 3b (20,000) and DD 14b (50,000) = 20,000;
    # 8 = lesser of 6 and 7 = 20,000. Section II: 30% and 20% -> 1C = 6,000, 2C = 4,000, 10A = 50%.
    # Section III: 3 = 20,000 x 50% = 10,000; 4 = 10,000 x 3.07% = 307.
    # Section IV: 30/50 x 307 = 184.2 -> 184; 20/50 x 307 = 122.8 -> 123 (sum 307).
    return compute_schedule_n(
        line_1="500", line_2a="100000", line_2b_percent="40", line_2d="5000",
        line_3a="10000", line_3b="20000", line_4a="3000", line_4b="2000", line_5="4000",
        dd_line_14b="50000", beneficiaries=[{"name": "A", "percent": "30"}, {"name": "B", "percent": "20"}],
        reviewed=True)


def mo_nrf_example():
    # MO-NRF Part 1 federal column: 9 = 4,500; 16 = 450; 17 = 4,050; 23 = 4,050 + 0 + 0 + 0 + 1,000 - 500 = 4,550.
    # Missouri column: 9 = 2,250; 16 = 225; 17 = 2,025; 24 = 2,025 + 500 - 250 = 2,275.
    # Part 2: 100 - 40 = 60. Part 3: line 2 = 2,275 / 4,550 = 50%; line 3 = 800 x 50% = 400.
    # Part 4 (25%, 25%, charity 10%, estate 40%): adjustment shares 15, 15, 6, 24; DNI shares of 2,275 are
    # 568.75, 568.75, 227.50, 910 -> largest remainders give 569, 569, 227, 910.
    # Part 5: 1 = 910; 2 = 24; 3 = 300; 4 = 20; 5 = 1,254; 6 = 400; 7 = 50; 8 = 600 x 50% = 300; 9 = 504.
    part1 = {
        "1": {"f": 1000, "m": 500}, "2a": {"f": 500, "m": 250}, "4s": {"f": 1000, "m": 500},
        "4l": {"f": 2000, "m": 1000}, "10": {"f": 100, "m": 50}, "11": {"f": 50, "m": 25},
        "12": {"f": 200, "m": 100}, "14": {"f": 100, "m": 50}, "21": {"f": 1000, "m": 500},
        "22": {"f": -500, "m": -250},
    }
    return compute_mo_nrf(
        part1=part1, additions=100, subtractions=-40, federal_tax_deduction=800, federal_exemption=600,
        charitable_percent=10, estate_percent=40, principal_gain=300, principal_mods=20, other_deductions=50,
        beneficiaries=[{"name": "Alice", "percent": 25}, {"name": "Bob", "percent": 25}], reviewed=True)


class PennsylvaniaFiduciaryTests(unittest.TestCase):
    def test_schedule_n_sections_i_to_iv(self):
        with ON:
            r = schedule_n_example()
        self.assertEqual([r[k] for k in ("2c", "2e", "3c", "4c", "6", "7", "8")],
                         [40000, 45000, 30000, 5000, 84500, 20000, 20000])
        self.assertEqual((str(r["s2_1a"]), r["s2_1b"], r["s2_1c"], str(r["s2_2a"]), r["s2_2b"], r["s2_2c"], str(r["s2_10a"])),
                         ("30.0000", 20000, 6000, "20.0000", 20000, 4000, "50.0000"))
        self.assertEqual((r["s1"], str(r["s2"]), r["s3"], r["s4"]), (20000, "50.0000", 10000, 307))
        self.assertEqual((str(r["r1a"]), str(r["r1b"]), r["r1c"], r["r1d"]), ("30.0000", "50.0000", 307, 184))
        self.assertEqual((str(r["r2a"]), str(r["r2b"]), r["r2c"], r["r2d"]), ("20.0000", "50.0000", 307, 123))
        self.assertNotIn("r9a", r)

    def test_schedule_n_other_sheets_and_loss_floors(self):
        with ON:
            r = compute_schedule_n(
                line_1="500", line_2a="100000", line_2b_percent="40", line_2d="5000", line_3a="10000",
                line_3b="20000", line_4a="3000", line_4b="2000", line_5="4000", dd_line_14b="50000",
                beneficiaries=[{"name": "A", "percent": "30"}], other_sheets_percent="20", reviewed=True)
            zeros = compute_schedule_n(line_2a="10000", line_2b_percent="50", line_2d="-6000",
                                       line_3a="-5000", line_3b="-1000", reviewed=True)
        self.assertEqual((str(r["s2_9a"]), str(r["s2_10a"]), str(r["r9a"]), str(r["r9b"]), r["r9c"], r["r9d"]),
                         ("20.0000", "50.0000", "20.0000", "50.0000", 307, 123))
        self.assertEqual(r["r1d"] + r["r9d"], r["s4"])
        # Losses are never distributed: 2e and 3c floor at zero; 7 = lesser of 3b and DD 14b cannot be negative.
        self.assertEqual((zeros["2c"], zeros["2e"], zeros["3c"], zeros["7"], zeros["8"], zeros["s4"]),
                         (5000, 0, 0, 0, 0, 0))

    def test_schedule_n_one_dollar_rule_and_scalar_beneficiary(self):
        with ON:
            # 8 = 100; 30% -> 30 x 3.07% = 0.921 -> 1.  When PA-41 line 10 is zero, line 4 is zero and Section IV is blank.
            zero = compute_schedule_n(line_3b="100", dd_line_14b="100", beneficiaries=["30"], reviewed=True)
            one = compute_schedule_n(line_3b="100", dd_line_14b="100", beneficiaries=["30"], pa41_line_10="5", reviewed=True)
        self.assertEqual((zero["7"], zero["8"], zero["s3"], zero["s4"], str(zero["s2_1a"])),
                         (100, 100, 30, 0, "30.0000"))
        self.assertNotIn("r1a", zero)
        self.assertEqual((one["s4"], one["r1d"]), (1, 1))

    def test_schedule_n_refusals(self):
        for kw, words in (
            ({"reviewed": False}, "reviewed"),
            ({"line_2a": "100", "line_2b_percent": "101"}, "0 to 100"),
            ({"line_2b_percent": "-1"}, "0 to 100"),
            ({"beneficiaries": [{"percent": "60"}, {"percent": "50"}]}, "line 10A"),
            ({"beneficiaries": [{"name": "A"}]}, "has no percent"),
            ({"beneficiaries": [{"percent": "1"}] * 9}, "at most eight"),
            ({"beneficiaries": [{"percent": "10"}], "other_sheets_percent": "95"}, "line 10A"),
            ({"line_1": "oops"}, "dollar amount"),
            ({"line_1": "-1"}, "cannot be negative"),
        ):
            with self.subTest(words=words), ON, self.assertRaisesRegex(ValueError, words):
                compute_schedule_n(**{"reviewed": True, **kw})

    def test_pa41_nested_schedule_n_and_conflicts(self):
        with ON:
            r = run(pa.compute, line_1=0,
                    schedule_n={"line_2d": 20000, "line_3b": 20000, "dd_line_14b": 50000},
                    beneficiaries=[{"percent": 30}, {"percent": 20}])
            self.assertEqual((r["7"], r["9"], r["10"], r["11"], r["12"]), (0, 0, 0, 307, 307))
            self.assertEqual((r["schedule_n"]["6"], r["schedule_n"]["8"], r["schedule_n"]["s4"]), (40000, 20000, 307))
            with self.assertRaisesRegex(ValueError, "line 11 cannot be entered by hand"):
                run(pa.compute, line_11=30, schedule_n={"line_2d": 100, "line_3b": 100, "dd_line_14b": 100},
                    beneficiaries=["50"])
            with self.assertRaisesRegex(ValueError, "has no box"):
                run(pa.compute, schedule_n={"bogus": 1})

    def test_rk1_and_nrk1(self):
        with ON:
            self.assertEqual(compute_rk1(line_1_income="12345", line_2_credits="250", reviewed=True), {"1": 12345, "2": 250})
            self.assertEqual(compute_rk1(line_1_income="-500", reviewed=True), {"1": -500, "2": 0})
            self.assertEqual(compute_nrk1(line_1_income="8000", line_2_withheld="246", line_3_credits="15", reviewed=True),
                             {"1": 8000, "2": 246, "3": 15})
            self.assertEqual(compute_nrk1(line_1_income="-40", reviewed=True), {"1": -40, "2": 0, "3": 0})
        for function, kw, words in (
            (compute_rk1, {"reviewed": False}, "reviewed"),
            (compute_rk1, {"line_2_credits": "-1"}, "cannot be negative"),
            (compute_rk1, {"line_1_income": "x"}, "dollar amount"),
            (compute_nrk1, {"reviewed": False}, "reviewed"),
            (compute_nrk1, {"line_2_withheld": "-1"}, "cannot be negative"),
            (compute_nrk1, {"line_3_credits": "-1"}, "cannot be negative"),
        ):
            with self.subTest(words=words), ON, self.assertRaisesRegex(ValueError, words):
                function(**{"reviewed": True, **kw})

    def test_switch_off(self):
        with OFF:
            for call in (lambda: compute_schedule_n(reviewed=True), lambda: compute_rk1(reviewed=True),
                         lambda: compute_nrk1(reviewed=True), lambda: pa.compute(reviewed=True)):
                with self.subTest(call=call), self.assertRaisesRegex(ValueError, "not active"):
                    call()


class MissouriNRFTests(unittest.TestCase):
    def test_mo_nrf_parts_1_to_5(self):
        with ON:
            r = mo_nrf_example()
        self.assertEqual([r[k] for k in ("1f", "1m", "2af", "2am", "4f", "4m", "17f", "17m", "23f", "24m")],
                         [1000, 500, 500, 250, 3000, 1500, 4050, 2025, 4550, 2275])
        self.assertEqual([r[k] for k in ("p2_3", "p3_1", "p3_2", "p3_3")], [60, 800, 50, 400])
        self.assertEqual([r[k] for k in ("b1_pct", "b1_adj", "b1_dni", "b2_pct", "b2_adj", "b2_dni")],
                         [25, 15, 569, 25, 15, 569])
        self.assertEqual([r[k] for k in ("char_pct", "char_adj", "char_dni", "est_pct", "est_adj", "est_dni")],
                         [10, 6, 227, 40, 24, 910])
        self.assertEqual([r[k] for k in ("tot_pct", "tot_adj", "tot_dni")], [100, 60, 2275])
        self.assertEqual([r["p5_%d" % n] for n in range(1, 10)], [910, 24, 300, 20, 1254, 400, 50, 300, 504])

    def test_mo_nrf_rounding_and_negative_adjustment(self):
        with ON:
            # 200 / 300 = 66.67% -> whole percent 67; 100 x 67% = 67.
            r = compute_mo_nrf(part1={"1": {"f": 300, "m": 200}}, federal_tax_deduction=100,
                               charitable_percent=100, reviewed=True)
            self.assertEqual((r["23f"], r["24m"], r["p3_2"], r["p3_3"]), (300, 200, 67, 67))
            # A subtraction is entered as a negative number and keeps the sign in every Part 4 share.
            n = compute_mo_nrf(subtractions=-120, charitable_percent=100, reviewed=True)
            self.assertEqual((n["p2_3"], n["char_adj"], n["tot_adj"]), (-120, -120, -120))

    def test_mo_nrf_refusals(self):
        for kw, words in (
            ({"reviewed": False}, "reviewed"),
            ({"part1": {"99": {"f": 1}}}, "has no line 99"),
            ({"part1": {"1": "10"}}, "needs a federal and a Missouri amount"),
            ({"part1": {"1": {"f": 100, "m": -50}}}, "cannot be negative"),
            ({"charitable_percent": "101"}, "0 to 100"),
            ({"beneficiaries": [{"percent": "10"}]}, "total 100"),
            ({"beneficiaries": [{"percent": "1"}] * 5}, "at most four"),
            ({"beneficiaries": ["x"]}, "needs a percent"),
            ({"federal_tax_deduction": "-1"}, "cannot be negative"),
            ({"federal_exemption": "-1"}, "cannot be negative"),
            ({"other_deductions": "-1"}, "cannot be negative"),
            ({"part1": {"3": {"f": -100, "m": 50}}}, "line 23 must be positive"),
            ({"part1": {"1": {"f": "x"}}}, "dollar amount"),
        ):
            with self.subTest(words=words), ON, self.assertRaisesRegex(ValueError, words):
                compute_mo_nrf(**{"charitable_percent": "100", "reviewed": True, **kw})

    def test_mo1041_uses_mo_nrf_result(self):
        with ON:
            # MO-NRF line 9 of 19,720 on MO-1041 line 10: tax 751 (256 + 4.7% x (19,720 - 9,191) = 750.86);
            # payments 600 -> 151 due.
            r = run(mo.compute, nonresident=True, mo_nrf={"p5_9": 19720}, line_17=600)
            self.assertEqual((r["10"], r["11"], r["13"], r["15"], r["18"], r["20"], r["23"]),
                             (19720, 751, 751, 751, 600, 151, 151))
            with self.assertRaisesRegex(ValueError, "not both"):
                run(mo.compute, nonresident=True, mo_nrf={"p5_9": 19720}, line_m10=100)
            with self.assertRaisesRegex(ValueError, "nonresident estate or trust"):
                run(mo.compute, mo_nrf={"p5_9": 100})
            with self.assertRaisesRegex(ValueError, "no Missouri taxable income"):
                run(mo.compute, nonresident=True, mo_nrf={})
            with self.assertRaisesRegex(ValueError, "must be a dollar amount"):
                run(mo.compute, nonresident=True, mo_nrf={"p5_9": "oops"})

    def test_switch_off(self):
        with OFF:
            for call in (lambda: compute_mo_nrf(reviewed=True), lambda: mo.compute(reviewed=True)):
                with self.subTest(call=call), self.assertRaisesRegex(ValueError, "not active"):
                    call()


class Oklahoma513NRTests(unittest.TestCase):
    def test_513_nr_lines_and_tax(self):
        # Federal column: 9a = 4,500; 12a = 4,600; 18a = 600; 19a = 4,000.
        # Oklahoma column: 9b = 2,250; 12b = 2,300; 18b = 300; 19b = 2,000.  Line 20 = 2,000 / 4,000 = 50%.
        # 24a = 300 + 100 + 50 = 450; 26b = 19a - 24a = 3,550; 27b = 33 (table, 3,550 to 3,600);
        # 29b = 33 x 50% = 16.5 -> 17; payments 10 + 5 = 15; 38 = 15; 39 = 0; 42 = 2; 45 = 2.
        with ON:
            r = ok513(**{"1a": "1000", "2a": "500", "3a": "2000", "4a": "1000", "1b": "500", "2b": "250",
                         "3b": "1000", "4b": "500", "10a": "100", "10b": "50", "13a": "100", "13b": "50",
                         "17a": "500", "17b": "250", "21a": "300", "22a": "100", "23a": "50",
                         "32b": "10", "33b": "5"})
        self.assertEqual([r[k] for k in ("9a", "9b", "12a", "12b", "18a", "18b", "19a", "19b")],
                         [4500, 2250, 4600, 2300, 600, 300, 4000, 2000])
        self.assertEqual((str(r["20"]), r["24a"], r["26b"], r["27b"], str(r["28"]), r["29b"], r["31"]),
                         ("50.0000", 450, 3550, 33, "50.0000", 17, 17))
        self.assertEqual((r["38"], r["39"], r["40b"], r["41"], r["42"], r["45"]), (15, 0, 0, 0, 2, 2))

    def test_513_nr_bonus_depreciation_refund_and_cap(self):
        with ON:
            # 19a = 10,000; 19b = 5,000 -> 50%.  24a = 1,500; 25a = 200; 25b = 50:
            # 26b = 10,000 - 1,500 - 50 + 200 = 8,650; 27b = 224 (table, 8,650 to 8,700);
            # 29b = 224 x 50% = 112; credits 5 -> 31 = 107.  Paid 200 + 10 = 210 less 20 (line 37) = 190;
            # overpayment 190 - 107 = 83; 30 credited to 2026 -> refund 53.
            r = ok513(**{"1a": "10000", "1b": "5000", "21a": "1000", "22a": "500", "25a": "200", "25b": "50",
                         "30b": "5", "32b": "200", "35b": "10", "37b": "20", "40b": "30"})
            self.assertEqual((r["24a"], r["26b"], r["27b"], r["29b"], r["31"]), (1500, 8650, 224, 112, 107))
            self.assertEqual((r["38"], r["39"], r["41"], r["42"]), (190, 83, 53, 0))
            # Oklahoma-source income above all-source income is capped at 100%.  Tax on 1,000 = 3.
            cap = ok513(**{"1a": "1000", "1b": "1500"})
            self.assertEqual((str(cap["20"]), cap["26b"], cap["27b"], cap["29b"]), ("100.0000", 1000, 3, 3))
            # Line 45 adds lines 42 through 44b.
            due = ok513(**{"1a": "1000", "1b": "1000", "43b": "5", "44a": "10", "44b": "3"})
            self.assertEqual((due["31"], due["38"], due["42"], due["45"]), (3, 0, 3, 21))
            # A loss is allowed on a line marked (or loss).
            loss = ok513(**{"1a": "1000", "3a": "-400"})
            self.assertEqual((loss["3a"], loss["9a"], loss["19a"]), (-400, 600, 600))

    def test_513_nr_zero_base_refusals_and_table(self):
        with ON:
            zero = ok513()
            self.assertEqual((zero["20"], zero["26b"], zero["27b"], zero["29b"]), (0, 0, 0, 0))
            self.assertEqual([fiduciary_tax(v) for v in (0, 3550, 19550, 81000, 83000, 100000)],
                             [0, 33, 741, 3660, 3755, 4563])
        for kw, words in (
            ({"reviewed": False}, "reviewed"),
            ({"1a": "-5"}, "line 1a cannot be negative"),
            ({"1a": "oops"}, "finite decimal"),
            ({"1a": "10000", "1b": "10000", "30b": "99999"}, "line 30b"),
            ({"1a": "10000", "1b": "10000", "32b": "5000", "40b": "99999"}, "line 40b"),
            ({"1a": "1000", "1b": "1000", "43b": "-1"}, "line 43b cannot be negative"),
            ({"1b": "50"}, "line 19a"),
        ):
            with self.subTest(words=words), ON, self.assertRaisesRegex(ValueError, words):
                ok513(**kw)

    def test_513_still_refuses_nonresidents_with_a_pointer(self):
        with ON, self.assertRaisesRegex(ValueError, "513-NR"):
            run(compute_513_resident, nonresident=True)

    def test_switch_off(self):
        with OFF:
            for call in (lambda: ok513(), lambda: fiduciary_tax(1000)):
                with self.subTest(call=call), self.assertRaisesRegex(ValueError, "not active"):
                    call()


class WisconsinScheduleTests(unittest.TestCase):
    def test_schedule_nr_columns_and_part_ii(self):
        # Part I: col (a) 9 = 1,000; 17 = 200; 18 = 800; 24 = 800.
        # col (b) 9 = 1,000; 17 = 50; 18 = 950; 24 = 950.
        # col (c) 9 = 0; 17 = 150; 18 = -150; 24 = -150.
        # Part II: line 1 = 2,000; line 2 = 950; line 1 > line 2 -> line 4 = 1,050; line 3 = 0.
        with ON:
            r = compute_wi_schedule_nr(federal={"1": "1000", "10": "200"}, wisconsin={"1": "1000", "10": "50"},
                                       non_wisconsin={"10": "150"}, form_2_line_1="2000", reviewed=True)
        self.assertEqual([r[k] for k in ("9a", "17a", "18a", "24a", "9b", "17b", "18b", "24b")],
                         [1000, 200, 800, 800, 1000, 50, 950, 950])
        self.assertEqual((r["9c"], r["17c"], r["18c"], r["24c"], r["p2_1"], r["p2_2"], r["p2_3"], r["p2_4"]),
                         (0, 150, -150, -150, 2000, 950, 0, 1050))

    def test_schedule_nr_negative_part_ii_rules_and_losses(self):
        with ON:
            both_negative = compute_wi_schedule_nr(wisconsin={"3": "-50"}, form_2_line_1="-100", reviewed=True)
            other_negative = compute_wi_schedule_nr(wisconsin={"3": "-100"}, form_2_line_1="-50", reviewed=True)
            positive_federal = compute_wi_schedule_nr(wisconsin={"3": "-50"}, form_2_line_1="100", reviewed=True)
            rent_loss = compute_wi_schedule_nr(federal={"5": "-30"}, reviewed=True)
        # Both negative: 100 > 50 -> 50 on line 3 (Form 2 line 2); the reverse gives 50 on line 4.
        self.assertEqual((both_negative["p2_3"], both_negative["p2_4"]), (50, 0))
        self.assertEqual((other_negative["p2_3"], other_negative["p2_4"]), (0, 50))
        self.assertEqual((positive_federal["p2_3"], positive_federal["p2_4"]), (0, 150))
        self.assertEqual((rent_loss["5a"], rent_loss["9a"], rent_loss["24a"]), (-30, -30, -30))

    def test_schedule_nr_refusals_and_form_2_link(self):
        with ON:
            nr = compute_wi_schedule_nr(federal={"1": "1000", "10": "200"}, wisconsin={"1": "1000", "10": "50"},
                                        non_wisconsin={"10": "150"}, form_2_line_1="9000", reviewed=True)
            r = compute_wi_form2(federal_taxable_income="9000", schedule_nr_result=nr, reviewed=True)
            self.assertEqual((r["2"], r["4"], r["5"], r["schedule_nr"]["p2_4"]), (0, 8050, 950, 8050))
            with self.assertRaisesRegex(ValueError, "not both"):
                compute_wi_form2(schedule_nr_result=nr, schedule_nr={"2": 1}, reviewed=True)
            with self.assertRaisesRegex(ValueError, "instead of Schedules A and B"):
                compute_wi_form2(schedule_nr_result=nr, schedule_a={"2": {"b": 1}}, reviewed=True)
            with self.assertRaisesRegex(ValueError, "no Part II line 3 or 4"):
                compute_wi_form2(schedule_nr_result={"p2_3": 1}, reviewed=True)
        for call, words in (
            (lambda: compute_wi_schedule_nr(reviewed=False), "reviewed"),
            (lambda: compute_wi_schedule_nr(federal={"1": "-1"}, reviewed=True), "line 1 cannot be negative"),
            (lambda: compute_wi_schedule_nr(federal={"10": "-1"}, reviewed=True), "line 10 cannot be negative"),
            (lambda: compute_wi_schedule_nr(federal=["x"], reviewed=True), "named line boxes"),
            (lambda: compute_wi_schedule_nr(federal={"9": "1"}, reviewed=True), "has no line 9"),
            (lambda: compute_wi_schedule_nr(form_2_line_1="oops", reviewed=True), "dollar amount"),
        ):
            with self.subTest(words=words), ON, self.assertRaisesRegex(ValueError, words):
                call()

    def test_2k1_columns_totals_and_line_16(self):
        # Columns: (b) federal, (c) adjustment, (d) = b + c, (e) Wisconsin source.
        # 9d = lines 9a + 9b + 9c = 100 + 20 + 0 = 120 (b), 10 (c), 130 (d), 50 (e).
        # 11e = lines 11a through 11d = 10 + 5 = 15.
        # Line 16 = lines 1 through 8 less line 9d:
        #   (d) 1,050 + 180 - 150 - 130 = 950;  (e) 800 + 100 - 50 = 850.
        # Line 13 income of 25 (d) and -10 (e) -> 975 and 840.
        with ON:
            r = compute_wi_2k1(
                lines_federal={"1": "1000", "2": "200", "3": "-150", "9a": "100", "9b": "20", "11a": "10", "11b": "5"},
                lines_adjustment={"1": "50", "2": "-20", "9a": "10"},
                lines_source={"1": "800", "2": "100", "9a": "50"}, reviewed=True)
            extra = compute_wi_2k1(
                lines_federal={"1": "1000", "2": "200", "3": "-150", "9a": "100", "9b": "20"},
                lines_adjustment={"1": "50", "2": "-20", "9a": "10"},
                lines_source={"1": "800", "2": "100", "9a": "50"}, line_13_income_d="25", line_13_income_e="-10",
                reviewed=True)
        self.assertEqual((r["b1"], r["c1"], r["d1"], r["e1"], r["b2"], r["c2"], r["d2"], r["e2"]),
                         (1000, 50, 1050, 800, 200, -20, 180, 100))
        self.assertEqual((r["b3"], r["d3"], r["b9a"], r["c9a"], r["d9a"], r["e9a"]),
                         (-150, -150, 100, 10, 110, 50))
        self.assertEqual([r[k] for k in ("b9d", "c9d", "d9d", "e9d", "b11e", "c11e", "d11e", "e11e")],
                         [120, 10, 130, 50, 15, 0, 15, 0])
        self.assertEqual((r["d16"], r["e16"]), (950, 850))
        self.assertEqual((extra["d16"], extra["e16"]), (975, 840))
        self.assertNotIn("b12a", r)

    def test_2k1_refusals(self):
        for call, words in (
            (lambda: compute_wi_2k1(reviewed=False), "reviewed"),
            (lambda: compute_wi_2k1(lines_federal={"12a": "100"}, reviewed=True), "has no line 12a"),
            (lambda: compute_wi_2k1(lines_source={"15a": "5"}, reviewed=True), "has no line 15a"),
            (lambda: compute_wi_2k1(lines_federal=["1"], reviewed=True), "named line boxes"),
            (lambda: compute_wi_2k1(lines_federal={"1": "oops"}, reviewed=True), "dollar amount"),
        ):
            with self.subTest(words=words), ON, self.assertRaisesRegex(ValueError, words):
                call()

    def test_switch_off(self):
        with OFF:
            for call in (lambda: compute_wi_schedule_nr(reviewed=True), lambda: compute_wi_2k1(reviewed=True),
                         lambda: compute_wi_form2(reviewed=True)):
                with self.subTest(call=call), self.assertRaisesRegex(ValueError, "not active"):
                    call()


class FiduciaryCPrintAndEntryTests(unittest.TestCase):
    REFS = {
        "PA PA-41 Schedule N": ("PA-41N", "US-PA", "2025_pa-41n.pdf", 82, 2),
        "PA PA-41 Schedule RK-1": ("PA-41RK1", "US-PA", "2025_pa-41rk-1.pdf", 2, 1),
        "PA PA-41 Schedule NRK-1": ("PA-41NRK1", "US-PA", "2025_pa-41nrk-1.pdf", 3, 1),
        "MO Form MO-NRF": ("MO-NRF", "US-MO", "MO-NRF_2025.pdf", 85, 2),
        "OK Form 513-NR": ("OK-513NR", "US-OK", "513-NR-Pkt-2025.pdf", 65, 3),
    }

    def test_maps_are_pinned_and_reachable_from_entry_screens(self):
        for form, (key, _folder, _filename, count, _pages) in self.REFS.items():
            with self.subTest(form):
                self.assertIn(form, entry_states.FORMS)
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                pins = json.loads((ROOT / "data" / f"{form[:2].lower()}-2025-sources-sha256.json").read_text(encoding="utf-8"))
                self.assertIn(data["sha256"], {row["sha256"] for row in pins["files"]})
                self.assertEqual(len(data["lines"]), count)
                self.assertEqual(len({json.dumps(box) for box in data["lines"].values()}), count)

    def test_printed_values_land_in_the_pdf_text(self):
        with ON:
            ok_result = ok513(**{"1a": "20000", "1b": "10000", "21a": "300", "22a": "100", "23a": "50",
                                 "32b": "100", "33b": "50", "34b": "25", "35b": "10", "36b": "5", "37b": "20"})
            results = {
                "PA PA-41 Schedule N": schedule_n_example(),
                "PA PA-41 Schedule RK-1": compute_rk1(line_1_income="12345", line_2_credits="250", reviewed=True),
                "PA PA-41 Schedule NRK-1": compute_nrk1(line_1_income="8000", line_2_withheld="246", line_3_credits="15",
                                                       reviewed=True),
                "MO Form MO-NRF": mo_nrf_example(),
                "OK Form 513-NR": ok_result,
            }
        expected = {
            "PA PA-41 Schedule N": ("84500", "20000", "307", "184", "123", "6000"),
            "PA PA-41 Schedule RK-1": ("12345", "250"),
            "PA PA-41 Schedule NRK-1": ("8000", "246", "15"),
            "MO Form MO-NRF": ("4550", "2275", "400", "504", "1254"),
            "OK Form 513-NR": ("19550", "741", "371", "201", "170"),
        }
        for form, (_key, folder, filename, _count, pages) in self.REFS.items():
            with self.subTest(form):
                template = reference_path("state-local", folder, "2025", filename)
                if not template.exists():
                    self.skipTest("official fiduciary PDFs are not in this checkout (references/ is gitignored)")
                with ON:
                    out, printed = print_states.fill(form, template, results[form])
                reader = PdfReader(io.BytesIO(out))
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
                self.assertIn("TAXORA REVIEW COPY", text)
                self.assertEqual(len(reader.pages), pages)
                for value in expected[form]:
                    self.assertIn(value, text)
                if form == "PA PA-41 Schedule N":
                    self.assertIn("s4", printed)
                    self.assertIn("r1d", printed)
                if form == "OK Form 513-NR":
                    self.assertIn("44b", printed)

    def test_entry_screens_compute(self):
        with ON:
            self.assertEqual(entry_states.compute("PA PA-41 Schedule RK-1",
                                                  {"line_1_income": "12345", "line_2_credits": "250", "reviewed": "1"})["1"], 12345)
            self.assertEqual(entry_states.compute("PA PA-41 Schedule NRK-1",
                                                  {"line_1_income": "8000", "line_2_withheld": "246", "line_3_credits": "15",
                                                   "reviewed": "1"})["2"], 246)
            r = entry_states.compute("PA PA-41 Schedule N", {
                "line_1": "500", "line_2a": "100000", "line_2b_percent": "40", "line_2d": "5000", "line_3a": "10000",
                "line_3b": "20000", "line_4a": "3000", "line_4b": "2000", "line_5": "4000", "dd_line_14b": "50000",
                "reviewed": "1"})
            self.assertEqual((r["6"], r["7"], r["8"]), (84500, 20000, 20000))
            r = entry_states.compute("PA PA-41", {
                "line_1_interest_and_gambling": "0", "schedule_n.line_2d": "20000", "schedule_n.line_3b": "20000",
                "schedule_n.dd_line_14b": "50000", "beneficiaries.1.percent": "30", "beneficiaries.2.percent": "20",
                "reviewed": "1"})
            self.assertEqual((r["11"], r["12"], r["schedule_n"]["s4"]), (307, 307, 307))
            r = entry_states.compute("MO Form MO-NRF", {"additions": "100", "subtractions": "-40", "charitable_percent": "100",
                                                        "estate_percent": "0", "reviewed": "1"})
            self.assertEqual((r["p2_3"], r["char_adj"]), (60, 60))
            names = {field.name for field in entry_states.fields("OK Form 513-NR")}
            line_1a = next(name for name in names if name.startswith("line_1a_"))
            line_1b = next(name for name in names if name.startswith("line_1b_"))
            r = entry_states.compute("OK Form 513-NR", {line_1a: "20000", line_1b: "10000", "reviewed": "1"})
            self.assertEqual((r["26b"], str(r["20"])), (20000, "50.0000"))
            r = entry_states.compute("WI Form 2 Schedule NR", {
                "federal.1": "1000", "federal.10": "200", "wisconsin.1": "1000", "wisconsin.10": "50",
                "non_wisconsin.10": "150", "form_2_line_1": "2000", "reviewed": "1"})
            self.assertEqual((r["24a"], r["24b"], r["p2_4"]), (800, 950, 1050))
            r = entry_states.compute("WI Form 2 Schedule 2K-1", {
                "lines_federal.1": "1000", "lines_federal.9a": "100", "lines_adjustment.1": "50",
                "lines_source.1": "800", "reviewed": "1"})
            self.assertEqual((r["d1"], r["d16"], r["e16"]), (1050, 950, 800))

    def test_entry_forms_refuse_when_switched_off(self):
        for form in (*self.REFS, "WI Form 2 Schedule NR", "WI Form 2 Schedule 2K-1"):
            with self.subTest(form), OFF, self.assertRaisesRegex(ValueError, "not active"):
                entry_states.compute(form, {"reviewed": "1"})


if __name__ == "__main__":
    unittest.main()
