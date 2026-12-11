"""Migration status (TAXORA_REMAINING item 2.2b). Modules confirmed on the validated
taxora.diagnostics contract: balance_check, hoa_payments, hoa_screen, import_validation,
personal_return_screen, schedule_se. Not yet migrated (open): individual Form 461 path,
Form 1040-NR, draft-print and corporate workpapers (no taxora.diagnostics import)."""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "taxora"
MIGRATED = ("balance_check", "hoa_payments", "hoa_screen", "import_validation",
            "personal_return_screen", "schedule_se")
OPEN = ("excess_business_loss", "form1040_print", "form1040_wiring")


class MigrationStatus(unittest.TestCase):
    def test_migrated_modules_use_validated_factory(self):
        for name in MIGRATED:
            text = (ROOT / f"{name}.py").read_text(encoding="utf-8")
            self.assertTrue("taxora.diagnostics" in text or "from .diagnostics" in text, name)

    def test_open_modules_still_listed_as_open(self):
        for name in OPEN:
            text = (ROOT / f"{name}.py").read_text(encoding="utf-8")
            self.assertFalse("from .diagnostics" in text or "taxora.diagnostics" in text,
                             f"{name} migrated; update the migration status.")


if __name__ == "__main__":
    unittest.main()
