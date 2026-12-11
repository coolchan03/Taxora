"""Texas franchise item mapping (state item 1 draft). Item captions: references/state-local/US-TX/2025/
05-914.pdf ("Item N." captions). Form 05-158-A (2 pages) carries no item captions in its text layer; it
only refers to item 35 for the tiered partnership note."""
import os
import pathlib
import re
import unittest
from taxora.state_tx_franchise import TX_ITEM_CAPTIONS, TX_BUILT_ITEMS

REFS = os.environ.get("TAXORA_REFERENCES")


class TxItems(unittest.TestCase):
    def test_built_items_have_captions(self):
        for n in TX_BUILT_ITEMS:
            self.assertIn(n, TX_ITEM_CAPTIONS)

    def test_unbuilt_items_are_listed(self):
        self.assertEqual(sorted(set(TX_ITEM_CAPTIONS) - set(TX_BUILT_ITEMS)), [28, 32, 33, 34, 35])

    @unittest.skipUnless(REFS, "set TAXORA_REFERENCES to check captions against 05-914.pdf")
    def test_captions_match_05914(self):
        from pypdf import PdfReader
        r = PdfReader(str(pathlib.Path(REFS) / "state-local" / "US-TX" / "2025" / "05-914.pdf"))
        t = "\n".join(p.extract_text() for p in r.pages).encode("ascii", "replace").decode()
        for n, cap in TX_ITEM_CAPTIONS.items():
            key = cap.split(" ")[0]
            self.assertRegex(t, rf"Item {n}\. {re.escape(key)}", n)


if __name__ == "__main__":
    unittest.main()
