"""2025 part-year/nonresident returns: Connecticut CT-1040NR/PY, Oklahoma Form 511-NR (with Schedule 511-NR-1 and
Schedules 511-NR-A/B/C) and Virginia Form 760PY (with the Schedule of Income, Schedule 760PY ADJ and Schedule OSC).

Pins and maps are checked from the repository files. The rendered-PDF checks need the gitignored official PDFs.
"""
import inspect
import io
import json
import os
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states, release_scope
from taxora.reference_files import reference_path
from taxora.state_ct_1040nrpy import compute_ct1040nrpy
from taxora.state_ok_511 import compute_511nr, compute_511nr_1, compute_511nr_schedules
from taxora.state_va_760py import compute_760py

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
MAPS = {
    "CT-NRPY": ("ct", "CT CT-1040NR/PY", 89),
    "CT-SI": ("ct", "CT CT-1040NR/PY", 30),
    "CT-AW": ("ct", "CT CT-1040NR/PY", 120),
    "OK-NR": ("ok", "OK Form 511-NR", 78),
    "OK-NR1": ("ok", "OK Schedule 511-NR-1", 36),
    "OK-NRABC": ("ok", "OK Schedules 511-NR-A, B and C", 62),
    "VA-760PY": ("va", "VA Form 760PY", 55),
    "VA-760PYSI": ("va", "VA Form 760PY", 76),
    "VA-760PYADJ": ("va", "VA Form 760PY", 45),
}
REF = {code: reference_path("state-local", "US-" + code.upper(), "2025") for code in ("ct", "ok", "va")}


def _keys(function, **lines):
    """Short names (line_1a) for the keyword names on the entry screen."""
    names = list(inspect.signature(function).parameters)
    out = {}
    for k, v in lines.items():
        found = [n for n in names if n == k or n.startswith(k + "_")]
        out[found[0] if found else k] = v
    return function(reviewed=True, **out)


def _pins(code):
    data = json.loads((ROOT / "data" / f"{code}-2025-sources-sha256.json").read_text(encoding="utf-8"))
    return {row["sha256"] for row in data["files"]}


def _text(pdf):
    return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages)


class PinAndMapTests(unittest.TestCase):
    def test_maps_are_pinned_to_official_files(self):
        for key, (code, form, count) in MAPS.items():
            data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
            self.assertEqual(data["form"], form, key)
            self.assertIn(data["sha256"], _pins(code), key)
            self.assertEqual(len(data["lines"]), count, key)
            for line, box in data["lines"].items():
                self.assertIsInstance(box, list, f"{key} {line}")
                self.assertGreaterEqual(len(box), 5, f"{key} {line}")

    def test_entry_screens_exist(self):
        for key in ("CT CT-1040NR/PY", "OK Form 511-NR", "OK Schedule 511-NR-1", "OK Schedules 511-NR-A, B and C",
                    "VA Form 760PY"):
            self.assertIn(key, entry_states.FORMS)
            self.assertFalse(entry_states.FORMS[key].label.startswith("UNVERIFIED"), key)


class SwitchOffTests(unittest.TestCase):
    def test_nonresident_functions_refuse_when_off(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": ""}):
            calls = (
                lambda: compute_ct1040nrpy(filing_status="single", residency="nonresident", federal_agi="1", reviewed=True),
                lambda: compute_511nr(filing_status="single", residency="nonresident", reviewed=True),
                lambda: compute_511nr_1(reviewed=True),
                lambda: compute_511nr_schedules(reviewed=True),
                lambda: compute_760py(filing_status_code="1", days=184, reviewed=True),
            )
            for call in calls:
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


class VirginiaTests(unittest.TestCase):
    @unittest.skipUnless(release_scope.states_active(), "state packages off")
    def test_joint_return_needs_spouse_days(self):
        with ON:
            with self.assertRaisesRegex(ValueError, "spouse_days"):
                compute_760py(filing_status_code="2", income_as_resident={"1": "30000"}, days=365, reviewed=True)
            with self.assertRaisesRegex(ValueError, "spouse_days"):
                compute_760py(filing_status_code="4", days=184, spouse_days=0, reviewed=True)
            r = compute_760py(filing_status_code="2", income_as_resident={"1": "30000"}, days=365, spouse_days=365, reviewed=True)
        # 30,000 - 17,500 standard deduction (2 x $8,750) - 1,860 exemptions (2 x $930) = 10,640; 60 + 60 + 5% of 5,640 = 402.
        self.assertEqual((r["12a"], r["13a"], r["16a"], r["17a"], r["18"]), (17500, 1860, 10640, 402, 402))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class PrintTests(unittest.TestCase):
    def _files(self, code, names):
        files = [REF[code] / name for name in names]
        if not all(path.exists() for path in files):
            self.skipTest("official state PDFs are not in this checkout (references/ is gitignored)")
        return files

    def test_ct_nonresident_prints_main_and_ct_si(self):
        files = self._files("ct", ("ct-1040nrpy_1225.pdf", "schedule-ct-si_1225.pdf", "schedule-ct-1040aw_1225.pdf"))
        with ON:
            r = compute_ct1040nrpy(filing_status="single", residency="nonresident", federal_agi="30000",
                                   connecticut_income={"1": "20000"}, withholding="1500", reviewed=True)
            self.assertEqual((r["5"], r["6"], r["8"], r["9"], r["10"], r["16"]), (30000, 20000, 361, D("0.6667"), 241, 241))
            pdf, printed, missing = print_states.fill_set("CT CT-1040NR/PY", files, r)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"ct-1040nrpy_1225.pdf", "Schedule CT-SI"})
        self.assertEqual(len(printed["ct-1040nrpy_1225.pdf"]), 40)
        self.assertEqual(len(printed["Schedule CT-SI"]), 4)
        text = _text(pdf)
        self.assertIn("TAXORA REVIEW COPY", text)
        for value in ("30000", "20000", "1500"):
            self.assertIn(value, text)

    def test_ct_part_year_prints_aw_and_si(self):
        files = self._files("ct", ("ct-1040nrpy_1225.pdf", "schedule-ct-si_1225.pdf", "schedule-ct-1040aw_1225.pdf"))
        with ON:
            r = compute_ct1040nrpy(filing_status="single", residency="part-year", federal_agi="60000",
                                   modified_income={"1": "58000", "2": "2000"}, resident_period={"1": "30000", "2": "2000"},
                                   nonresident_connecticut={"1": "8000"}, other_jurisdictions=[dict(name="RI", income="16000", tax="900")],
                                   withholding="500", reviewed=True)
            self.assertEqual((r["5"], r["6"], r["9"], r["10"], r["11"], r["12"]), (60000, 40000, D("0.6667"), 1545, 618, 927))
            pdf, printed, missing = print_states.fill_set("CT CT-1040NR/PY", files, r)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"ct-1040nrpy_1225.pdf", "Schedule CT-SI", "Schedule CT-1040AW"})
        self.assertEqual(len(printed["Schedule CT-1040AW"]), 18)
        text = _text(pdf)
        self.assertIn("TAXORA REVIEW COPY", text)
        for value in ("60000", "58000", "32000", "38000", "1545", "927"):
            self.assertIn(value, text)

    def test_ok_nonresident_prints(self):
        files = self._files("ok", ("511-NR-Pkt-2025.pdf",))
        with ON:
            r = _keys(compute_511nr, filing_status="single", line_1="20000", line_2="50000", line_24="1000")
            self.assertEqual((r["13"], r["16"], r["17"], r["18"], r["24"]), (42650, 1839, D("40.0000"), 736, 1000))
            pdf, printed, missing = print_states.fill_set("OK Form 511-NR", files, r)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"511-NR-Pkt-2025.pdf"})
        self.assertEqual(len(printed["511-NR-Pkt-2025.pdf"]), 73)
        text = _text(pdf)
        self.assertIn("TAXORA REVIEW COPY", text)
        for value in ("20000", "50000", "1000", "42650"):
            self.assertIn(value, text)

    def test_ok_nr_schedules_print(self):
        files = self._files("ok", ("511-NR-Pkt-2025.pdf",))
        with ON:
            one = _keys(compute_511nr_1, line_1a="50000", line_1b="20000", line_2a="1000", line_17a="400", line_17b="100")
            self.assertEqual((one["18"], one["19"]), (19900, 50600))
            pdf, printed, missing = print_states.fill_set("OK Schedule 511-NR-1", files, one)
        self.assertEqual(missing, [])
        self.assertEqual(len(printed["511-NR-Pkt-2025.pdf"]), 36)
        text = _text(pdf)
        self.assertIn("TAXORA REVIEW COPY", text)
        self.assertIn("50600", text)
        with ON:
            abc = _keys(compute_511nr_schedules, line_1aa="10", line_1ab="4", line_2sa="700", line_2sb="7", line_12sa="3", line_c1="9")
            self.assertEqual((abc["9aa"], abc["9ab"], abc["19sa"], abc["19sb"], abc["c7"]), (10, 4, 703, 7, 9))
            pdf, printed, missing = print_states.fill_set("OK Schedules 511-NR-A, B and C", files, abc)
        self.assertEqual(missing, [])
        self.assertEqual(len(printed["511-NR-Pkt-2025.pdf"]), 62)
        text = _text(pdf)
        self.assertIn("TAXORA REVIEW COPY", text)
        for value in ("700", "703"):
            self.assertIn(value, text)

    def test_va_part_year_prints_schedules(self):
        files = self._files("va", ("760py-2025.pdf", "760py-schedule-income-2025.pdf", "schedule-760py-adj-2025.pdf",
                                   "schedule-osc-2025.pdf"))
        with ON:
            r = compute_760py(filing_status_code="1", income_as_resident={"1": "15000"}, income_not_resident={"1": "5000"}, days=365,
                              family_income="20000", family_size=2, dependents=1, federal_eic="1000",
                              other_states=[dict(state="MD", income="5000", tax="100")], reviewed=True)
            # 15,000 - 6,562 (standard deduction for single, all income in Virginia) - 1,860 = 6,578: tax 199;
            # family credit 600 limited to 99, tax paid to Maryland 100.
            self.assertEqual((r["16a"], r["18"], r["23"], r["24"]), (6578, 199, 99, 100))
            pdf, printed, missing = print_states.fill_set("VA Form 760PY", files, r)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"760py-2025.pdf", "Schedule of Income", "Schedule 760PY ADJ", "Schedule OSC"})
        self.assertEqual(len(printed["760py-2025.pdf"]), 37)
        self.assertEqual(len(printed["Schedule of Income"]), 21)
        self.assertEqual(len(printed["Schedule 760PY ADJ"]), 11)
        self.assertEqual(len(printed["Schedule OSC"]), 8)
        text = _text(pdf)
        self.assertIn("TAXORA REVIEW COPY", text)
        for value in ("20000", "1000", "199", "600", "100"):
            self.assertIn(value, text)


if __name__ == "__main__":
    unittest.main()
