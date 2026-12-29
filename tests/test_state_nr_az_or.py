"""Arizona 140PY/140NR and Oregon OR-40-N/OR-40-P: pins, maps, rendered print text and the release switch."""
import hashlib
import io
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import entry_states, print_states, release_scope
from taxora.diagnostics import DiagnosticError
from taxora.reference_files import reference_path
from taxora.state_az_140py import compute_140nr, compute_140py, income_ratio
from taxora.state_or_form40np import compute_or40n, compute_or40p, oregon_percentage
from test_state_mo_schedules import keys

ROOT = Path(__file__).resolve().parents[1]
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})
AZ = reference_path("state-local", "US-AZ", "2025")
OR = reference_path("state-local", "US-OR", "2025")
PINS = {
    "AZ": ("140py.pdf", "140nr.pdf", "140pyi.pdf", "140nri.pdf", "scha.pdf"),
    "OR": ("or-40-n.pdf", "or-40-p.pdf", "or40np-i.pdf"),
}
MAPS = {
    "AZ-140PY": ("AZ Form 140PY", "140py.pdf", AZ),
    "AZ-140NR": ("AZ Form 140NR", "140nr.pdf", AZ),
    "OR-40N": ("OR Form OR-40-N", "or-40-n.pdf", OR),
    "OR-40P": ("OR Form OR-40-P", "or-40-p.pdf", OR),
}


def _flat(pdf):
    return "".join("".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages).split())


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NonresidentAzOrTests(unittest.TestCase):
    def setUp(self):
        self.paths = [folder / name for _, name, folder in MAPS.values()]
        if not all(path.exists() for path in self.paths):
            self.skipTest("official Arizona/Oregon PDFs are not in this checkout (references/ is gitignored)")

    def test_pins_match_the_official_pdfs(self):
        for code, names in PINS.items():
            data = json.loads((ROOT / "data" / f"{code.lower()}-2025-sources-sha256.json").read_text(encoding="utf-8"))
            rows = {row["file"]: row for row in data["files"]}
            folder = AZ if code == "AZ" else OR
            for name in names:
                with self.subTest(code=code, file=name):
                    row = rows[name]
                    body = (folder / name).read_bytes()
                    self.assertEqual(len(body), row["bytes"])
                    self.assertEqual(hashlib.sha256(body).hexdigest(), row["sha256"])
                    self.assertIn("2025", name + row["url"])

    def test_maps_are_pinned_printable_and_screened(self):
        for key, (form, file, _) in MAPS.items():
            with self.subTest(key=key):
                data = json.loads((ROOT / "data" / "state_print_maps" / f"{key}-2025.json").read_text(encoding="utf-8"))
                self.assertEqual(data["form"], form)
                self.assertEqual(data["file"], file)
                self.assertEqual(entry_states.FORMS[form].code, key[:2])
                pins = json.loads((ROOT / "data" / f"{key[:2].lower()}-2025-sources-sha256.json").read_text(encoding="utf-8"))
                self.assertIn(data["sha256"], [row["sha256"] for row in pins["files"]])
                self.assertGreater(len(data["lines"]), 50)
        self.assertIn("27", json.loads((ROOT / "data" / "state_print_maps" / "AZ-140NR-2025.json").read_text())["lines"])
        self.assertIn("35a", json.loads((ROOT / "data" / "state_print_maps" / "OR-40N-2025.json").read_text())["lines"])
        self.assertIn("35b", json.loads((ROOT / "data" / "state_print_maps" / "OR-40N-2025.json").read_text())["lines"])

    def test_140py_and_140nr_print(self):
        with ON:
            part_year = compute_140py(
                filing_status="mfj", line_15a_wages_federal="80000", line_15b_wages_arizona="40000",
                line_20a_schedule_d_federal="20000", line_20b_schedule_d_arizona="10000",
                line_35_long_term_gain_or_loss="10000", line_36_long_term_gain_acquired_after_2011="8000",
                age_65_boxes=1, under_17_dependents=2, line_1c_gifts_by_cash_or_check="1000",
                line_5c_gifts_claimed_as_an_arizona_credit="400", line_63_withholding="500",
                line_73_voluntary_gift="20", reviewed=True)
            nonresident = compute_140nr(
                filing_status="single", line_15a_wages_federal="100000", line_15b_wages_arizona="25000",
                blind_boxes=1, under_17_dependents=1, line_1c_gifts_by_cash_or_check="1000",
                line_62_withholding="100", line_83_estimated_payment_penalty="5", reviewed=True)
            pdf, printed, missing = print_states.fill_set("AZ Form 140PY", [AZ / "140py.pdf"], part_year)
            text = _flat(pdf)
            self.assertEqual((missing, list(printed)), ([], ["140py.pdf"]))
            self.assertIn("TAXORA REVIEW COPY", " ".join((PdfReader(io.BytesIO(pdf)).pages[0].extract_text() or "").split()))
            for value in ("48000", "46950", "31500", "204", "15246", "381", "219", "199"):
                self.assertIn(value, text)
            pdf, printed, missing = print_states.fill_set("AZ Form 140NR", [AZ / "140nr.pdf"], nonresident)
            text = _flat(pdf)
            self.assertEqual((missing, list(printed)), ([], ["140nr.pdf"]))
            for value in ("375", "3938", "20602", "515", "390", "395"):
                self.assertIn(value, text)

    def test_or_40_p_and_or_40_n_print(self):
        with ON:
            part_year = keys(compute_or40p, filing_status="single", line_7f="43935", line_7s="28558",
                             line_57="2500", federal_earned_income_credit="1000")
            nonresident = keys(compute_or40n, filing_status="mfj", line_7f="141170", line_7s="84702",
                               line_40="9000", regular_exemptions=2, dependents=1, line_58="100", line_68="10")
            pdf, printed, missing = print_states.fill_set("OR Form OR-40-P", [OR / "or-40-p.pdf"], part_year)
            text = _flat(pdf)
            self.assertEqual((missing, list(printed)), ([], ["or-40-p.pdf"]))
            for value in ("41100", "3286", "2136", "1970", "2559", "589"):
                self.assertIn(value, text)
            pdf, printed, missing = print_states.fill_set("OR Form OR-40-N", [OR / "or-40-n.pdf"], nonresident)
            text = _flat(pdf)
            self.assertEqual((missing, list(printed)), ([], ["or-40-n.pdf"]))
            for value in ("8502", "76200", "6048", "5587", "5487", "5497"):
                self.assertIn(value, text)

    def test_switch_off_refuses_every_public_call(self):
        with ON:
            result = compute_140nr(filing_status="single", line_15a_wages_federal="100000", line_15b_wages_arizona="25000",
                                   reviewed=True)
        with OFF:
            self.assertFalse(release_scope.states_active())
            for call in (
                lambda: income_ratio(1, 2),
                lambda: oregon_percentage(1, 2),
                lambda: compute_140py(filing_status="single", reviewed=True),
                lambda: compute_140nr(filing_status="single", reviewed=True),
                lambda: compute_or40n(filing_status="single", reviewed=True),
                lambda: compute_or40p(filing_status="single", reviewed=True),
                lambda: print_states.fill_set("AZ Form 140NR", [AZ / "140nr.pdf"], result),
            ):
                with self.assertRaises(DiagnosticError):
                    call()


if __name__ == "__main__":
    unittest.main()
