"""Attachment catalog completeness for the 2025 Form 1040 print: every catalog source PDF exists in the
references, every catalog key has a title, and the newly drafted forms can be named as attachments."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import taxora.form1040_print as p

REFS = "D:/AI Projects/Taxora/references/federal/irs/2025"


class AttachmentCatalog(unittest.TestCase):
    def test_titles_and_sources_have_same_keys(self):
        self.assertEqual(set(p.ATTACHMENT_TITLES), set(p.ATTACHMENT_SOURCES))

    def test_source_pdfs_present_in_references(self):
        if not os.path.isdir(REFS):
            self.skipTest("federal references folder not present on this machine")
        missing = [f for f in p.ATTACHMENT_SOURCES.values() if not os.path.exists(os.path.join(REFS, f))]
        self.assertEqual(missing, [])

    def test_new_forms_can_be_named_as_attachments(self):
        names = ["Schedule F", "Schedule H", "Form 8959", "Form 8962", "Form 8889"]
        out = p.required_attachments({}, extra=names)
        for n in names:
            self.assertIn(n, out)

    def test_unknown_attachment_still_refused(self):
        with self.assertRaises(p.UnknownAttachmentError):
            p.required_attachments({}, extra=("Form 9999",))


if __name__ == "__main__":
    unittest.main()
