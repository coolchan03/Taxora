"""Regression tests for print-map line-key case.

print_states.line_values() lower-cases result keys before it checks the map's line keys, so a map key with an
upper-case letter ("5_A", "1_B") can never match and its line silently never prints. The maps and the build
configs must use lower-case line keys.
"""
import io
import json
import os
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import print_states
from taxora.reference_files import reference_path
from taxora.state_al_form40nr import compute_40nr
from taxora.state_mn_schedules import schedule_m1lti, schedule_m1ma

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
MAPS = ROOT / "data" / "state_print_maps"
CONFIGS = [ROOT / "data" / "state_print_maps.config.json",
           *sorted((ROOT / "data" / "state_print_maps.config.d").glob("*.json"))]
MN = reference_path("state-local", "US-MN", "2025")
AL = reference_path("state-local", "US-AL", "2025")
NEEDED = (MN / "m1ma-25.pdf", MN / "m1lti-25.pdf", AL / "25f40nr.pdf")


def _text(pdf):
    reader = PdfReader(io.BytesIO(pdf))
    return len(reader.pages), "\n".join(page.extract_text() or "" for page in reader.pages)


class MapKeyCaseTests(unittest.TestCase):
    def test_every_map_line_key_is_lower_case(self):
        bad, paths = {}, sorted(MAPS.glob("*-2025.json"))
        for path in paths:
            data = json.loads(path.read_text(encoding="utf-8"))
            wrong = [key for key in data.get("lines", {}) if key != key.lower()]
            wrong += [key for key in data.get("parens", ()) if isinstance(key, str) and key != key.lower()]
            for name in ("decimals", "repeat"):
                wrong += [key for key in data.get(name, {}) if key != key.lower()]
            if wrong:
                bad[path.name] = wrong[:5]
        self.assertTrue(paths)
        self.assertEqual(bad, {})

    def test_every_config_at_key_is_lower_case(self):
        bad = {}
        for path in CONFIGS:
            data = json.loads(path.read_text(encoding="utf-8"))
            for code, cfg in data.items():
                if not isinstance(cfg, dict):
                    continue
                wrong = [key for key in cfg.get("at", {}) if key != key.lower()]
                if wrong:
                    bad[f"{path.name}:{code}"] = wrong[:5]
        self.assertEqual(bad, {})

    def test_fixed_maps_match_their_result_keys(self):
        mn_ma, mn_lti = set(), set()
        for amounts, taxable, line_10, ratio in (
                ({"1": {"a": "40000", "b": "52000"}}, 60000, 2500, None),
                ({"1": {"a": "130000", "b": "150000"}}, 270100, 20000, Decimal("0.5")),
                ({"1": {"a": "130000", "b": "150000"}}, 270100, 20000, None)):
            lines, _credit = schedule_m1ma(amounts, taxable_income=taxable, tax_line_10=line_10, ratio=ratio)
            mn_ma |= {str(key).lower() for key in lines}
        for ratio in (None, Decimal("0.5")):
            lines, _credit = schedule_m1lti({"a": {"premiums": "1000", "itemized": "1000"}, "b": {"premiums": "200"}},
                                            medical_deduction="1400", ratio=ratio)
            mn_lti |= {str(key).lower() for key in lines}
        ma_map = json.loads((MAPS / "MN-MA-2025.json").read_text(encoding="utf-8"))
        self.assertEqual(set(ma_map["lines"]), mn_ma)
        self.assertEqual(ma_map["keep"], [1])
        self.assertEqual(set(json.loads((MAPS / "MN-LTI-2025.json").read_text(encoding="utf-8"))["lines"]), mn_lti)
        al_lines = set(json.loads((MAPS / "AL-40NR-2025.json").read_text(encoding="utf-8"))["lines"])
        result = compute_40nr(status="single", wages_b="60000", wages_c="30000", withholding="1500", reviewed=True)
        self.assertTrue(set(print_states.line_values(result)) <= al_lines)
        # lines IV1-IV3 and IV5 are blank except on a separate return after a joint federal return
        self.assertEqual(al_lines - set(print_states.line_values(result)), {"iv1", "iv2", "iv3", "iv5"})
        separate = compute_40nr(status="mfs", wages_b="60000", wages_c="30000", withholding="1500",
                                joint_federal_agi="100000", own_federal_agi="50000", reviewed=True)
        self.assertEqual(al_lines - set(print_states.line_values(separate)), set())


class FixedMapPrintTests(unittest.TestCase):
    def setUp(self):
        if not all(path.exists() for path in NEEDED):
            self.skipTest("official MN/AL PDFs are not in this checkout (references/ is gitignored)")

    def test_minnesota_marriage_credit_prints(self):
        with ON:
            lines, credit = schedule_m1ma({"1": {"a": "40000", "b": "52000"}}, taxable_income=60000, tax_line_10=2500)
            pdf, printed, missing = print_states.fill_set("MN Form M1", [NEEDED[0]], {"schedule_m1ma": lines})
        self.assertEqual((missing, credit), ([], 145))
        self.assertEqual(set(printed), {"Schedule M1MA"})
        self.assertEqual(printed["Schedule M1MA"], sorted(key.lower() for key in lines))
        pages, text = _text(pdf)
        self.assertEqual(pages, 1)                       # only the schedule page, not the instruction table page 2
        for value in ("40000", "52000", "145"):
            self.assertIn(value, text)
        self.assertNotIn("and line 7 is at least", text)

    def test_minnesota_long_term_care_prints(self):
        with ON:
            lines, credit = schedule_m1lti({"a": {"premiums": "1000", "itemized": "1000"}, "b": {"premiums": "200"}},
                                           medical_deduction="1400")
            pdf, printed, missing = print_states.fill_set("MN Form M1", [NEEDED[1]], {"schedule_m1lti": lines})
        self.assertEqual((missing, credit), ([], 125))
        self.assertEqual(set(printed), {"Schedule M1LTI"})
        self.assertEqual(printed["Schedule M1LTI"], sorted(key.lower() for key in lines))
        pages, text = _text(pdf)
        self.assertEqual(pages, 1)
        for value in ("1000", "200", "75", "125"):
            self.assertIn(value, text)

    def test_alabama_nonresident_prints_columns(self):
        with ON:
            result = compute_40nr(status="single", wages_b="60000", wages_c="30000", withholding="1500", reviewed=True)
            pdf, printed, missing = print_states.fill_set("AL Form 40NR", [NEEDED[2]], result)
        self.assertEqual(missing, [])
        self.assertEqual(set(printed), {"25f40nr.pdf"})
        self.assertEqual(printed["25f40nr.pdf"], sorted(print_states.line_values(result)))
        pages, text = _text(pdf)
        self.assertEqual(pages, 2)                       # pages 1-2 only, not the 40-page booklet
        self.assertIn("1500 60000 30000", text)          # line 5A, 5B and 5C on one row
        for value in ("1363", "137"):
            self.assertIn(value, text)


if __name__ == "__main__":
    unittest.main()
