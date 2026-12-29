"""Mississippi 2025 Forms 80-107, 80-108, 80-401 and the 80-105 wiring.

Hand-worked cases from the pinned official 2025 forms and the 2025 Form 80-100
instructions pages 15-17 and 22.
"""
import os
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import entry_states
from taxora.state_ms_form80_105 import compute_80_105
from taxora.state_ms_form80_107 import compute_80_107
from taxora.state_ms_form80_108 import (
    checkoffs_108, compute_80_108, schedule_iv_108, schedule_n_108,
)
from taxora.state_ms_form80_401 import compute_80_401
from taxora.state_ms_individual_credits import other_state_credit_2025

ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": ""})
AB = lambda v: {"taxpayer": str(v), "spouse": "0"}


class Form80107Tests(unittest.TestCase):
    def test_statement_rows_and_printed_values(self):
        with ON:
            out = compute_80_107(statements=[
                {"statement_id": "W-2 Acme", "kind": "W-2", "wages": "30000", "ms_withholding": "1500"},
                {"statement_id": "1099-R Pine", "kind": "1099-R", "wages": "5000", "ms_withholding": "0",
                 "other_state_income": "2000"},
            ], control="1500", reviewed=True)
        self.assertEqual(out["total_wages"], D(35000))
        self.assertEqual(out["total_ms_withholding"], D(1500))
        self.assertEqual(out["total_other_state_income"], D(2000))
        self.assertEqual(out["statement_count"], 2)
        self.assertEqual((out["s1_wages"], out["s1_ms"], out["s1_other"]), (D(30000), D(1500), D(0)))
        self.assertEqual((out["s2_wages"], out["s2_ms"], out["s2_other"]), (D(5000), D(0), D(2000)))
        self.assertEqual(out["statements"][0]["wages"], "30000.00")
        self.assertEqual(out["verification_status"], "verified")

    def test_withholding_control_mismatch_refused(self):
        with ON:
            with self.assertRaisesRegex(ValueError, "differs from the control"):
                compute_80_107(statements=[{"statement_id": "W-2", "kind": "W-2", "ms_withholding": "1500"}],
                               control="1400", reviewed=True)

    def test_w2g_duplicate_kind_and_five_statements_refused(self):
        with ON:
            base = {"statement_id": "S", "kind": "W-2", "ms_withholding": "1"}
            with self.assertRaisesRegex(ValueError, "W-2G"):
                compute_80_107(statements=[{"statement_id": "G", "kind": "W-2G", "ms_withholding": "1"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "Unknown statement kind"):
                compute_80_107(statements=[{"statement_id": "S", "kind": "K-1", "ms_withholding": "1"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "repeated"):
                compute_80_107(statements=[base, base], reviewed=True)
            with self.assertRaisesRegex(ValueError, "four statement blocks"):
                compute_80_107(statements=[{**base, "statement_id": f"S{i}"} for i in range(5)], reviewed=True)
            with self.assertRaisesRegex(ValueError, "cannot be negative"):
                compute_80_107(statements=[{**base, "ms_withholding": "-1"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "reviewed"):
                compute_80_107(statements=[base], reviewed=False)

    def test_existing_80_105_statements_still_reconcile(self):
        with ON:
            out = compute_80_105(filing_status="single", income={"38": AB(40000)}, reviewed=True,
                                 statements_107=[{"statement_id": "W-2", "kind": "W-2", "ms_withholding": "500"}],
                                 withholding="500")
        self.assertEqual(out["24"], D(500))

    def test_switch_off_refuses(self):
        with OFF:
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_80_107(statements=[], reviewed=True)


class Form80108Tests(unittest.TestCase):
    def test_checkoffs_total_and_minimum(self):
        with ON:
            out = checkoffs_108({"military_family": "100", "education_trust": "50"})
            self.assertEqual(out["total"], D(150))
            self.assertEqual(out["military_family"], D(100))
            with self.assertRaisesRegex(ValueError, "at least \\$1"):
                checkoffs_108({"burn_care": "0.50"})
            with self.assertRaisesRegex(ValueError, "cannot be negative"):
                checkoffs_108({"burn_care": "-1"})
            with self.assertRaisesRegex(ValueError, "Unknown"):
                checkoffs_108({"other": "5"})

    def test_schedule_iv_and_schedule_n(self):
        with ON:
            iv = schedule_iv_108({"rental_royalties": "10000", "depletion": "500", "partnership_income": "-1000"})
            self.assertEqual((iv["a3"], iv["c"]), (D(10500), D(9500)))
            n = schedule_n_108({"1": "-500", "2": "300", "4": "1200", "6": "-200"})
            self.assertEqual(n["10"], D(800))
            with self.assertRaisesRegex(ValueError, "Unknown"):
                schedule_iv_108({"rent": "1"})
            with self.assertRaisesRegex(ValueError, "Unknown"):
                schedule_n_108({"11": "1"})

    def test_compute_80_108_sections_and_schedule_b_totals(self):
        with ON:
            out = compute_80_108(
                itemized={"federal_agi": "100000", "medical": "9000", "taxes": "8000",
                          "state_income_tax": "3000", "interest": "4000", "other": "500", "gaming": "200"},
                schedule_b={"1": {"taxpayer": "1000", "spouse": "500"}, "2": {"taxpayer": "100", "spouse": "0"},
                            "4": {"taxpayer": "200", "spouse": "100"}, "5": {"taxpayer": "0", "spouse": "50"}},
                checkoffs={"military_family": "25"}, schedule_iv={"rental_royalties": "500"},
                schedule_n={"4": "125"}, reviewed=True)
        self.assertEqual(out["schedule_a"]["8"], D(10800))
        self.assertEqual(out["schedule_b"], {"1": D(1500), "2": D(100), "3": D(1400),
                                             "4": D(300), "5": D(50), "6": D(250)})
        self.assertEqual(out["checkoffs"]["total"], D(25))
        self.assertEqual(out["schedule_iv"]["c"], D(500))
        self.assertEqual(out["schedule_n"]["10"], D(125))
        self.assertEqual(out["verification_status"], "verified")

    def test_compute_80_108_refusals(self):
        with ON:
            with self.assertRaisesRegex(ValueError, "exclusion is larger"):
                compute_80_108(schedule_b={"1": {"taxpayer": "100"}, "2": {"taxpayer": "200"}}, reviewed=True)
            with self.assertRaisesRegex(ValueError, "reviewed"):
                compute_80_108(checkoffs={"military_family": "10"}, reviewed=False)
            with self.assertRaisesRegex(ValueError, "Unknown Schedule B line"):
                compute_80_108(schedule_b={"3": {"taxpayer": "1"}}, reviewed=True)
        with OFF:
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_80_108(reviewed=True)


class Form80401Tests(unittest.TestCase):
    def test_rows_carryover_and_totals(self):
        with ON:
            out = compute_80_401([
                {"code": "05", "earned": "1000", "carryover": "200", "used": "800", "expired": "100"},
                {"code": "34", "received": "300", "used": "300"},
            ], reviewed=True)
        self.assertEqual(out["line1"], "1100.00")
        self.assertEqual(out["line2"], "300.00")
        self.assertEqual(out["1"], D("1100.00"))
        self.assertEqual(out["2"], D("300.00"))
        self.assertEqual(out["r1_code"], "code:05")
        self.assertEqual(out["r1_available"], D("300.00"))
        self.assertEqual(out["r2_used"], D("300.00"))
        self.assertEqual(out["credit_summary"]["1"], D("1100.00"))
        self.assertEqual(out["rows"][0]["code"], 5)

    def test_no_carryover_codes_and_refusals(self):
        with ON:
            with self.assertRaisesRegex(ValueError, "no carryover"):
                compute_80_401([{"code": "02", "earned": "100", "carryover": "50"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "no carryover"):
                compute_80_401([{"code": "50", "earned": "100", "used": "40"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "no carryover"):
                compute_80_401([{"code": "60", "earned": "100", "carryover": "50"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "no carryover"):
                compute_80_401([{"code": "60", "earned": "100", "used": "40"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "used plus expired"):
                compute_80_401([{"code": "05", "earned": "100", "used": "80", "expired": "30"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "not on the form"):
                compute_80_401([{"code": "99", "earned": "1"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "repeated"):
                compute_80_401([{"code": "05", "earned": "1"}, {"code": "5", "earned": "2"}], reviewed=True)
            with self.assertRaisesRegex(ValueError, "four credit rows"):
                compute_80_401([{"code": c, "earned": "1"} for c in ("05", "06", "07", "08", "09")], reviewed=True)
            with self.assertRaisesRegex(ValueError, "reviewed"):
                compute_80_401([{"code": "05", "earned": "1"}], reviewed=False)
        with OFF:
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_80_401([], reviewed=True)


class Form80105WiringTests(unittest.TestCase):
    def test_schedule_iv_and_n_feed_page_2(self):
        with ON:
            iv = compute_80_105(filing_status="single", income={"38": AB(30000)}, reviewed=True,
                                schedule_iv_108={"rental_royalties": "10000", "depletion": "500",
                                                 "partnership_income": "-1000"})
            self.assertEqual(iv["41A"], D(9500))
            self.assertEqual(iv["66A"], D(39500))
            self.assertEqual(iv["17"], D(933))          # (39,500 - 2,300 - 6,000 - 10,000) x 4.4%
            self.assertEqual(iv["schedule_iv"]["c"], D(9500))
            sn = compute_80_105(filing_status="single", income={"38": AB(30000)}, reviewed=True,
                                schedule_n_108={"4": "1200", "6": "-200"})
            self.assertEqual(sn["48A"], D(1000))
            self.assertEqual(sn["66A"], D(31000))
            self.assertEqual(sn["schedule_n"]["10"], D(1000))
            with self.assertRaisesRegex(ValueError, "does not match"):
                compute_80_105(filing_status="single", income={"38": AB(30000), "41": AB(999)}, reviewed=True,
                               schedule_iv_108={"rental_royalties": "500"})

    def test_checkoffs_feed_line_33(self):
        with ON:
            out = compute_80_105(filing_status="single", income={"38": AB(40000)}, withholding="2000", reviewed=True,
                                 checkoffs_108={"military_family": "100", "education_trust": "50"})
        self.assertEqual(out["33"], D(150))
        self.assertEqual(out["34"], D(895))      # overpayment 1,045 less check-offs 150
        with ON:
            with self.assertRaisesRegex(ValueError, "differs from the Form 80-108"):
                compute_80_105(filing_status="single", income={"38": AB(40000)}, withholding="2000",
                               contributions="50", checkoffs_108={"military_family": "100"}, reviewed=True)

    def test_credit_summary_feeds_line_19(self):
        with ON:
            cs = compute_80_401([{"code": "05", "earned": "1000", "used": "500"}], reviewed=True)
            out = compute_80_105(filing_status="single", income={"38": AB(40000)}, reviewed=True, credit_summary=cs)
        self.assertEqual(out["19"], D(500))
        self.assertEqual(out["20"], D(455))      # tax 955 less credits 500
        self.assertEqual(out["credit_summary"]["1"], D(500))
        with ON:
            with self.assertRaisesRegex(ValueError, "differs from the Form 80-401"):
                compute_80_105(filing_status="single", income={"38": AB(40000)}, other_credits="100",
                               credit_summary=cs, reviewed=True)

    def test_pinned_80_160_and_80_161_wire_into_80_105(self):
        with ON:
            state = {"name": "TN", "income": "30000", "deduction": "2300", "exemption": "6000", "tax_paid": "1000"}
            out = compute_80_105(filing_status="single", income={"38": AB(40000)}, withholding="500", reviewed=True,
                                 other_states=[state])
            self.assertEqual(out["18"], D(515))          # 514.80 rounded to whole dollars
            self.assertEqual(out["20"], D(440))
            self.assertEqual(out["form_80_160"]["l12"], D("514.80"))
            pte = compute_80_105(filing_status="single", income={"38": AB(40000)}, withholding="500", reviewed=True,
                                 pass_through_entities=[{"name": "A", "fein": "12-3456789",
                                                         "ms_taxable_income": "50000", "tax_paid": "2000"}])
            self.assertEqual(pte["26"], D(2000))
            self.assertEqual(pte["29"], D(1545))
            self.assertEqual(pte["form_80_161"]["4"], D("955.00"))
            self.assertEqual(pte["form_80_161"]["5"], D("955.00"))
            self.assertEqual(pte["form_80_161"]["6"], D("1045.00"))

    def test_80_205_credit_summary_and_pte(self):
        from taxora.state_ms_form80_205 import compute_80_205
        with ON:
            cs = compute_80_401([{"code": "05", "earned": "1000", "used": "100"}], reviewed=True)
            out = compute_80_205(filing_status="single", income={"39": {"all": "50000", "ms": "20000"}},
                                 credit_summary=cs, reviewed=True)
        self.assertEqual(out["21"], D(100))
        self.assertEqual(out["22"], D(194))          # tax 294 less credits 100
        self.assertEqual(out["68t"], D(20000))
        self.assertEqual(out["68s"], D(0))


class EntryScreenTests(unittest.TestCase):
    def test_new_screens_build_fields_and_compute(self):
        with ON:
            for key in ("MS Form 80-107", "MS Form 80-108", "MS Form 80-160", "MS Form 80-161", "MS Form 80-401"):
                self.assertTrue(entry_states.fields(key), key)
            r107 = entry_states.compute("MS Form 80-107", {
                "statements.1.statement_id": "W-2 Acme", "statements.1.kind": "W-2",
                "statements.1.ms_withholding": "125", "reviewed": "1"})
            self.assertEqual(r107["total_ms_withholding"], D(125))
            r108 = entry_states.compute("MS Form 80-108", {
                "checkoffs.military_family": "10", "schedule_n.4": "75", "reviewed": "1"})
            self.assertEqual(r108["checkoffs"]["total"], D(10))
            self.assertEqual(r108["schedule_n"]["10"], D(75))
            r160 = entry_states.compute("MS Form 80-160", {
                "ms_tax_due": "1000", "states.1.name": "TN", "states.1.income": "30000",
                "states.1.deduction": "2300", "states.1.exemption": "6000", "states.1.tax_paid": "600",
                "reviewed": "1"})
            self.assertEqual(D(r160["credit"]), D("514.80"))
            r161 = entry_states.compute("MS Form 80-161", {
                "entities.1.name": "A", "entities.1.fein": "12-3456789",
                "entities.1.ms_taxable_income": "50000", "entities.1.tax_paid": "1500", "reviewed": "1"})
            self.assertEqual(D(r161["credit"]), D("1500.00"))
            r401 = entry_states.compute("MS Form 80-401", {
                "rows.1.code": "05", "rows.1.earned": "1000", "rows.1.used": "500", "reviewed": "1"})
            self.assertEqual(r401["1"], D("500.00"))


if __name__ == "__main__":
    unittest.main()
