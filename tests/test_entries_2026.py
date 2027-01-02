"""2026 entries are kept in the client file, apart from the 2025 return, and feed the 2026 Form 1040 header."""
import tempfile
import unittest
from pathlib import Path

from taxora import encrypted_storage as enc
from taxora import screens_2026 as s
from taxora.workspace import Workspace

NAMES = {"first": "Ana", "last": "Sample", "ssn": "900-11-2222", "street": "1 Test St", "city": "Austin", "state": "TX",
         "zip": "78701", "digital_assets": "no", "d1_first": "Bo", "d1_last": "Sample", "d1_ssn": "900113333",
         "d1_relationship": "Son"}


class SavedEntries(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Workspace(tmp.name, preparer="AB")
        self.addCleanup(self.ws.close)
        self.path = self.ws.create_client(number="7", code="T", name="Test", entity="1040")
        self.ws.open_client(self.path)

    def test_entries_survive_reopening_the_client(self):
        self.ws.save_entries_2026("1040", {"1040:l1z": " 50000 ", "filing_status": "single", "l2b": ""})
        self.ws.open_client(self.path)
        self.assertEqual(self.ws.entries_2026("1040"), {"l1z": "50000", "filing_status": "single"})
        self.assertEqual(self.ws.entries_2026("8889"), {})

    def test_saving_one_screen_keeps_the_other(self):
        self.ws.save_entries_2026("1040", {"l1z": "1"})
        self.ws.save_entries_2026("8606", {"l1": "2"})
        self.assertEqual(self.ws.entries_2026("1040"), {"l1z": "1"})
        self.ws.save_entries_2026("1040", {"l1z": ""})
        self.assertEqual(self.ws.entries_2026("1040"), {})
        self.assertEqual(self.ws.entries_2026("8606"), {"l1": "2"})

    def test_the_2025_return_is_untouched(self):
        self.ws.set_value("1040", "1040:p1:1a", "10")
        revision = self.ws.save()
        before = self.ws.store.get_draft(2025)
        self.ws.save_entries_2026("1040", {"l1z": "1"})
        self.assertEqual(self.ws.store.get_draft(2025), before)
        self.assertEqual(self.ws._revision, revision)
        self.assertFalse(self.ws.dirty)

    def test_same_entries_make_no_new_revision(self):
        first = self.ws.save_entries_2026("1040", {"l1z": "1"})
        self.assertEqual(self.ws.save_entries_2026("1040", {"l1z": "1"}), first)

    def test_unknown_screen_or_box_is_refused(self):
        for key, entries in (("nope", {}), ("1040", {"zzz": "1"}), ("1040", {"l1z": 5})):
            with self.assertRaises(ValueError):
                self.ws.save_entries_2026(key, entries)
        self.assertIsNone(self.ws.store.get_draft(2026))

    def test_encrypted_client_is_written_to_disk(self):
        self.ws.close()
        self.ws.encrypt_client(self.path, "long synthetic pass")
        self.ws.open_client(self.path, "long synthetic pass")
        self.ws.save_entries_2026("1040", {"l1z": "77"})
        with enc.EncryptedClientStore.open_with_password(Path(self.path), "long synthetic pass") as other:
            self.assertEqual(other.get_draft(2026)["data"]["screens_2026"]["1040"]["l1z"], "77")


class Names(unittest.TestCase):
    def test_names_become_the_form_1040_taxpayer(self):
        made = s.calculate("1040names", NAMES)["taxpayer"]
        self.assertEqual((made["first"], made["digital_assets"]), ("Ana", False))
        self.assertEqual(made["dependents"], [{"first": "Bo", "last": "Sample", "ssn": "900113333", "relationship": "Son"}])
        self.assertNotIn("spouse_first", made)

    def test_bad_number_and_nameless_dependent_are_refused(self):
        for change in ({"ssn": "12"}, {"d1_first": ""}, {"digital_assets": ""}, {"first": ""}):
            with self.assertRaises(ValueError):
                s.calculate("1040names", {**NAMES, **change})

    def test_no_saved_names_gives_none(self):
        self.assertIsNone(s.taxpayer_from({}))
        self.assertEqual(s.taxpayer_from(NAMES)["last"], "Sample")

    def test_spouse_on_an_unmarried_return_is_refused_before_printing(self):
        taxpayer = s.taxpayer_from({**NAMES, "spouse_first": "Cy"})
        for status in ("single", "hoh", "qss"):
            with self.assertRaisesRegex(ValueError, "spouse"):
                s.review_pdf("1040", {"filing_status": status}, taxpayer=taxpayer)


if __name__ == "__main__":
    unittest.main()
