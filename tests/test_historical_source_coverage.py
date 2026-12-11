"""Item 4 (1.6) draft: for each historical year 2010-2024, the key official sources are pinned in the
local reference manifest (Form 1040, Form 1040 instructions, Form 6251, Form 6251 instructions).
Gate NOT passed: there are no calculation packages for these years to verify against the forms, and
the pins are local-only (no official URL, no fresh download)."""
import json
import pathlib
import unittest

MANIFEST = pathlib.Path(__file__).resolve().parents[1] / "taxora" / "reference_pdf_manifest.json"
KEY_FORMS = ("f1040--{y}.pdf", "i1040gi--{y}.pdf", "f6251--{y}.pdf")


class HistoricalSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]

    def test_each_year_2010_to_2024_has_key_forms_pinned(self):
        missing = []
        for year in range(2010, 2025):
            for pattern in KEY_FORMS:
                name = f"federal/irs/{year}/" + pattern.format(y=year)
                if name not in self.files:
                    missing.append(name)
        self.assertEqual(missing, [], "Historical key sources missing from the manifest.")

    def test_no_calculation_package_claimed_for_historical_years(self):
        # Packages exist only for 2024 (1120-H) and 2025; historical 1040 verification is not built.
        from taxora.coverage import coverage
        for year in range(2010, 2024):
            self.assertEqual(coverage(year, "US", "1040")["calculation"], "unsupported", year)


if __name__ == "__main__":
    unittest.main()
