"""Kentucky official-PDF printing: pins, maps and the filled form text."""
import io
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import print_states, release_scope
from taxora.reference_files import reference_path
from taxora.state_ky_2210k import compute_2210k
from taxora.state_ky_741 import compute_741
from taxora.state_ky_740 import compute_ky740
from taxora.state_ky_schedules import (compute_740np, compute_schedule_a, compute_schedule_itc, compute_schedule_j,
                                       compute_schedule_m, compute_schedule_p)
from test_state_mo_schedules import keys

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
REF = reference_path("state-local", "US-KY", "2025")
NEEDED = ("740-2025.pdf", "740-NP-2025.pdf", "740-schedule-A-2025.pdf", "schedule-M-2025.pdf",
          "schedule-ITC-2025.pdf", "schedule-P-2025.pdf", "schedule-J-2025.pdf", "2210-K-2025.pdf", "741-2025.pdf")
MAPS = {"KY": ("KY Form 740", 42), "KY-M": ("KY Schedule M", 17), "KY-A": ("KY Schedule A", 13),
        "KY-P": ("KY Schedule P", 8), "KY-J": ("KY Schedule J", 22), "KY-NP": ("KY Form 740-NP", 54),
        "KY-ITC": ("KY Schedule ITC", 25), "KY-2210K": ("KY Form 2210-K", 54), "KY-741": ("KY Form 741", 34)}


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class KentuckyPrintTests(unittest.TestCase):
    def setUp(self):
        self.files = [REF / name for name in NEEDED]
        if not all(path.exists() for path in self.files):
            self.skipTest("official Kentucky PDFs are not in this checkout (references/ is gitignored)")

    def _pins(self):
        data = json.loads((ROOT / "data" / "ky-2025-sources-sha256.json").read_text(encoding="utf-8"))
        return {row["sha256"] for row in data["files"]}

    def _fill(self, key, result):
        pdf, printed, missing = print_states.fill_set(key, self.files, result)
        self.assertEqual(missing, [])
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("TAXORA REVIEW COPY", text)
        return text, printed

    def test_maps_are_pinned_and_printable(self):
        from taxora import entry_states
        pins = self._pins()
        for key, (form, count) in MAPS.items():
            with self.subTest(key=key):
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                self.assertIn(form, entry_states.FORMS)
                self.assertIn(data["sha256"], pins)
                self.assertEqual(len(data["lines"]), count)

    def test_form_740_prints(self):
        with ON:
            result = compute_ky740(filing_status="single", federal_agi="53270", use_tax="0", withholding="2500",
                                   federal_care_credit="600", reviewed=True)
            text, printed = self._fill("KY Form 740", result)
        self.assertEqual(list(printed), ["740-2025.pdf"])
        for value in ("50000", "2000", "620"):
            self.assertIn(value, text)

    def test_form_740_np_prints(self):
        with ON:
            result = keys(compute_740np, filing_status="single", use_tax_reviewed=True, line_b1a="45000", line_b1b="20000",
                          line_b10a="5000", line_b10b="5000", line_x10="5000", line_17="40", line_31a="700")
            text, printed = self._fill("KY Form 740-NP", result)
        self.assertEqual(list(printed), ["740-NP-2025.pdf"])
        for value in ("50000", "653", "47"):
            self.assertIn(value, text)

    def test_schedule_m_and_a_print(self):
        with ON:
            m = keys(compute_schedule_m, line_1="100", line_5="50", line_9="31110", line_10="5000", line_16="40")
            text, printed = self._fill("KY Schedule M", m)
            self.assertEqual(list(printed), ["schedule-M-2025.pdf"])
            self.assertIn("36150", text)
            a = keys(compute_schedule_a, line_1="8000", line_7="2000", line_12="500", line_g="700", line_k="100000",
                     line_i="40000", line_j="60000")
            text, printed = self._fill("KY Schedule A", a)
            self.assertEqual(list(printed), ["740-schedule-A-2025.pdf"])
            self.assertIn("10500", text)

    def test_schedule_p_j_itc_print(self):
        with ON:
            p = compute_schedule_p(pre_1998_pension_spouse="40000", post_1997_pension_you="20000", total_service_months_you=300,
                                   post_1997_months_you=120, other_retirement_spouse="35000", reviewed=True)
            text, printed = self._fill("KY Schedule P", p)
            self.assertEqual(list(printed), ["schedule-P-2025.pdf"])
            self.assertIn("71110", text)
            self.assertIn("20000", text)
            j = keys(compute_schedule_j, line_1="200000", line_2="90000", line_5="20000", line_9="30000", line_13="40000",
                     line_18="1000", line_19="1400", line_20="1800")
            text, printed = self._fill("KY Schedule J", j)
            self.assertEqual(list(printed), ["schedule-J-2025.pdf"])
            self.assertIn("12400", text)
            self.assertIn("8200", text)
            itc = keys(compute_schedule_itc, line_a="50000", line_b="5000", line_c="300", line_d="10000", line_e="450", line_7="100",
                       people_65_or_over_count=1, blind_people_count=1, national_guard_count=1)
            text, printed = self._fill("KY Schedule ITC", itc)
            self.assertEqual(list(printed), ["schedule-ITC-2025.pdf"])
            self.assertIn("700", text)

    def test_form_741_prints(self):
        with ON:
            result = compute_741(federal_adjusted_total_income="100000", income_distribution_deduction="20000",
                                 nonrefundable_credits="200", estimated_payments="1000", withholding="500",
                                 estimated_tax_penalty="50", interest="10", reviewed=True)
            text, printed = self._fill("KY Form 741", result)
        self.assertEqual(list(printed), ["741-2025.pdf"])
        for value in ("80000", "3200", "1560"):
            self.assertIn(value, text)

    def test_form_2210k_prints(self):
        with ON:
            result = compute_2210k(tax_liability="10000", prior_year_liability="9000", reviewed=True)
            text, printed = self._fill("KY Form 2210-K", result)
        self.assertEqual(list(printed), ["2210-K-2025.pdf"])
        for value in ("2250", "574", "38"):
            self.assertIn(value, text)


if __name__ == "__main__":
    unittest.main()
