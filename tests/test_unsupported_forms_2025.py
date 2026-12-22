"""Forms 8867, 5472, 8858 and 8938: 2026 revision copies used for tax year 2025, marked unverified.

Owner decision: no 2025 revision is published; these forms are computed from the 2026 copies, every
output carries the "2026 form revision used for tax year 2025 - unverified" warning, and the
coverage registry records them as partial. Synthetic inputs only.
"""
import unittest

from taxora import unsupported_forms
from taxora.coverage import coverage
from taxora.form1040_from_data import form1040_from_data
from taxora.form1065_schedule_b import KEYS, YES_NO, render_text, schedule_b
from taxora.form1065_schedule_b10 import question_10

Q10 = question_10(section_754_election=False, effective_date=None)
HEADER = "2026 FORM REVISION USED FOR TAX YEAR 2025 - UNVERIFIED"
REF = "/home/user/Taxora/references/federal/irs/2026-reference"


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
    def test_each_form_is_partial_for_2025_with_the_unverified_note(self):
        for number in ("8867", "5472", "8858", "8938"):
            with self.subTest(form=number):
                entry = coverage(2025, "US", number, item_type="schedule")
                self.assertEqual(entry["calculation"], "partial")
                self.assertFalse(entry["return_complete"])
                self.assertIn(HEADER.lower().replace("-", "-"), entry["note"].lower())
                self.assertIn(number, entry["package"])

    def test_2026_is_not_marked_unverified(self):
        for number in ("8867", "5472", "8858", "8938"):
            self.assertIsNone(coverage(2026, "US", number, item_type="schedule")["note"])

    def test_hashes_match_the_pinned_2026_reference_copies(self):
        self.assertEqual(set(unsupported_forms.REFERENCE_SHA256), {"8867", "5472", "8858", "8938"})
        import hashlib, os
        for number, digest in unsupported_forms.REFERENCE_SHA256.items():
            path = os.path.join(REF, f"f{number}.pdf")
            if not os.path.exists(path):
                self.skipTest("2026 reference copies are not present in this checkout")
            with open(path, "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), digest)


class Form8938Tests(unittest.TestCase):
    """Form 1065 Schedule B line 20."""

    def test_yes_is_computed_with_the_header_warning(self):
        a = _b_answers()
        a["20"] = True
        model = schedule_b(a, Q10, tax_year=2025)
        self.assertEqual(model["unverified_forms"][0]["form"], "8938")
        self.assertIn(HEADER, render_text(model).upper())

    def test_no_has_no_warning(self):
        model = schedule_b(_b_answers(), Q10, tax_year=2025)
        self.assertNotIn("unverified_forms", model)


class Form8858Tests(unittest.TestCase):
    """Form 1065 Schedule B line 13a."""

    def test_count_is_computed_with_the_warning(self):
        a = _b_answers()
        a["13a"] = 2
        model = schedule_b(a, Q10, tax_year=2025)
        self.assertEqual(model["unverified_forms"][0]["form"], "8858")
        self.assertIn(HEADER, render_text(model).upper())

    def test_zero_has_no_warning(self):
        self.assertNotIn("unverified_forms", schedule_b(_b_answers(), Q10, tax_year=2025))

    def test_2024_has_no_warning(self):
        a = _b_answers()
        a["13a"] = 1
        self.assertNotIn("unverified_forms", schedule_b(a, Q10, tax_year=2024))


class Form5472Tests(unittest.TestCase):
    """Form 1120 Schedule K question 7 (full return build, same synthetic fixture as test_form1120_schedule_k)."""

    def _build(self, count):
        from tests.test_form1120_return import build, tiny
        from tests.test_form1120_schedule_k import with_k
        q = with_k(**{"4b": True, "15a": True, "15b": True, "28": True,
                      "5b": [{"name": "Synthetic Partners LP", "ein": "00-0000123", "country": "US", "percent": "25"}],
                      "7": {"percent": "30", "country": "CA", "forms_5472": count}, "9": "150", "12": "0"})
        return build(q)

    def test_count_above_zero_is_flagged_and_still_attached(self):
        out = self._build(1)
        self.assertEqual(out["schedule_k"]["unverified_forms"][0]["form"], "5472")
        self.assertIn("Form 5472 (1)", out["schedule_k"]["attachments"])

    def test_zero_is_not_flagged(self):
        self.assertNotIn("unverified_forms", self._build(0)["schedule_k"])


class Form8867Tests(unittest.TestCase):
    """Form 1040 earned income credit."""

    def test_2025_eic_is_computed_with_the_warning(self):
        r = form1040_from_data(
            filing_status="hoh", itemized=False,
            lines=dict(ZERO, **{"1z": "25000", "12e": "23625", "25d": "1000"}),
            eic={"filer": FILER, "children": [KID], "earned_income": "25000", "investment_income": "0",
                 "no_disallowance_requiring_8862": True},
            child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]})
        self.assertEqual(r["form1040"]["27a"], "4060.00")
        self.assertEqual(r["trace"]["unverified_forms"][0]["form"], "8867")
        self.assertIn(HEADER, unsupported_forms.HEADER_WARNING.upper())


if __name__ == "__main__":
    unittest.main()
