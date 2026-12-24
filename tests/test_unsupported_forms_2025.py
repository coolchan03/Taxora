"""Forms 8867, 5472, 8858 and 8938 for tax year 2025: the continuous-use revisions in force for 2025.

Changed 2026-12-24 (earlier these tests checked the "2026 form revision used for tax year 2025 -
unverified" warning, from the owner's decision while no 2025 revision was known). The IRS used earlier
continuous-use revisions for 2025 returns: Form 8867 (Rev. November 2024) with instructions (Rev.
November 2025), Form 5472 (Rev. December 2023) with instructions (Rev. December 2024, "Use with December
2023 revision"), Form 8858 and instructions (Rev. December 2024, "Use with the December 2024 revision"),
and Form 8938 and instructions (Rev. November 2021). The returns now carry no warning for them; the
registry stays partial (nothing inside these forms is computed). Synthetic inputs only.
"""
import hashlib
import json
import unittest
from pathlib import Path

from taxora import unsupported_forms
from taxora.coverage import coverage
from taxora.form1040_from_data import form1040_from_data
from taxora.form1065_schedule_b import KEYS, YES_NO, render_text, schedule_b
from taxora.form1065_schedule_b10 import question_10

Q10 = question_10(section_754_election=False, effective_date=None)
HEADER = "2026 FORM REVISION USED FOR TAX YEAR 2025 - UNVERIFIED"
REF = "/home/user/Taxora/references/federal/irs/2026-reference"
IRS_2025 = Path(__file__).resolve().parents[1] / "references" / "federal" / "irs" / "2025"
PINS = Path(__file__).resolve().parents[1] / "data" / "irs-continuous-use-2025-pdf-sha256.json"


def _b_answers():
    a = {k: False for k in YES_NO}
    a.update({"1": "c", "1_other": None, "16b": None, "11": False, "32": False,
              "13a": 0, "15": 0, "17": 0, "18": 0, "26": 0, "3a_rows": [], "3b_rows": [], "8_country": None,
              "14_forms_8805": None, "22_amount": None, "25_amount": None, "28_percent": None,
              "33_schedule_b2_total": None})
    assert set(a) == set(KEYS)
    return a


FILER = {"birth_date": "1990-06-01", "valid_ssn_by_due_date": True, "nonresident_alien_part_of_2025": False,
         "files_form_2555": False, "main_home_in_us_over_half_2025": True,
         "could_be_qualifying_child_of_another": False, "can_be_claimed_as_dependent": False}
CHILD = {"age_at_year_end": 10, "qualifying_child": True, "us_citizen_national_or_resident": True,
         "tin": "valid_ssn"}
KID = {"relationship": "son", "birth_date": "2015-05-01", "days_lived_with_you_in_us": 365, "valid_ssn": True}
ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}


class RegistryTests(unittest.TestCase):
    def test_each_form_names_its_2025_revision(self):
        expected = {"8867": ("(Rev. November 2024)", "(Rev. November 2025)"),
                    "5472": ("(Rev. December 2023)", "(Rev. December 2024)"),
                    "8858": ("(Rev. December 2024)", "(Rev. December 2024)"),
                    "8938": ("(Rev. November 2021)", "(Rev. November 2021)")}
        for number, (form_rev, instr_rev) in expected.items():
            with self.subTest(form=number):
                entry = coverage(2025, "US", number, item_type="schedule")
                self.assertEqual(entry["calculation"], "partial")
                self.assertFalse(entry["return_complete"])
                self.assertIn(form_rev, entry["note"])
                self.assertIn(instr_rev, entry["note"])
                self.assertNotIn("unverified", entry["package"])
                self.assertFalse(unsupported_forms.is_unverified_2025(2025, number))

    def test_2026_has_no_note(self):
        for number in ("8867", "5472", "8858", "8938"):
            self.assertIsNone(coverage(2026, "US", number, item_type="schedule")["note"])

    def test_revisions_match_the_pins_and_any_local_copies(self):
        pins = {f["file"]: f for f in json.loads(PINS.read_text())["files"]}
        for number, r in unsupported_forms.REVISIONS_2025.items():
            for name, revision, digest in (r["form"], r["instructions"]):
                with self.subTest(file=name):
                    self.assertEqual((pins[name]["revision"], pins[name]["sha256"]), (revision, digest))
                    path = IRS_2025 / name
                    if path.is_file():
                        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)


class Form8938Tests(unittest.TestCase):
    """Form 1065 Schedule B line 20."""

    def test_yes_has_no_warning(self):
        a = _b_answers()
        a["20"] = True
        model = schedule_b(a, Q10, tax_year=2025)
        self.assertNotIn("unverified_forms", model)
        self.assertNotIn(HEADER, render_text(model).upper())


class Form8858Tests(unittest.TestCase):
    """Form 1065 Schedule B line 13a."""

    def test_count_has_no_warning(self):
        a = _b_answers()
        a["13a"] = 2
        model = schedule_b(a, Q10, tax_year=2025)
        self.assertNotIn("unverified_forms", model)
        self.assertNotIn(HEADER, render_text(model).upper())


class Form5472Tests(unittest.TestCase):
    """Form 1120 Schedule K question 7 (full return build, same synthetic fixture as test_form1120_schedule_k)."""

    def test_count_above_zero_is_attached_without_a_warning(self):
        from tests.test_form1120_return import build
        from tests.test_form1120_schedule_k import with_k
        q = with_k(**{"4b": True, "15a": True, "15b": True, "28": True,
                      "5b": [{"name": "Synthetic Partners LP", "ein": "00-0000123", "country": "US", "percent": "25"}],
                      "7": {"percent": "30", "country": "CA", "forms_5472": 1}, "9": "150", "12": "0"})
        out = build(q)
        self.assertNotIn("unverified_forms", out["schedule_k"])
        self.assertIn("Form 5472 (1)", out["schedule_k"]["attachments"])


class Form8867Tests(unittest.TestCase):
    """Form 1040 earned income credit."""

    def test_2025_eic_has_no_warning(self):
        r = form1040_from_data(
            filing_status="hoh", itemized=False,
            lines=dict(ZERO, **{"1z": "25000", "12e": "23625", "25d": "1000"}),
            eic={"filer": FILER, "children": [KID], "earned_income": "25000", "investment_income": "0",
                 "no_disallowance_requiring_8862": True},
            child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]})
        self.assertEqual(r["form1040"]["27a"], "4060.00")
        self.assertNotIn("unverified_forms", r["trace"])


if __name__ == "__main__":
    unittest.main()
