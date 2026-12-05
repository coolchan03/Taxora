"""Revision hash chain and atomic write tests using synthetic data only."""
from __future__ import annotations

import importlib
import os
from pathlib import Path
import tempfile
import unittest

try:
    chain = importlib.import_module("taxora.revision_chain")
except ModuleNotFoundError:
    chain = None


def _snap(year=2024, revision=1, digest="a" * 64, saved_at="2026-01-01T00:00:00.000000Z"):
    return {"tax_year": year, "revision": revision, "digest": digest, "saved_at": saved_at}


class RevisionChainTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(chain, "taxora.revision_chain is not implemented")

    def build(self, count=3):
        entries = []
        prev = chain.GENESIS
        for n in range(1, count + 1):
            entry = chain.append_entry(prev, _snap(revision=n, digest=format(n, "064x")))
            entries.append(entry)
            prev = entry["hash"]
        return entries

    def test_genesis_chain_verifies_and_links_each_revision(self):
        entries = self.build(3)
        self.assertEqual(entries[0]["prev_hash"], chain.GENESIS)
        self.assertEqual(entries[1]["prev_hash"], entries[0]["hash"])
        self.assertEqual(chain.verify_chain(entries), 3)

    def test_identical_inputs_give_identical_hashes(self):
        a = chain.append_entry(chain.GENESIS, _snap())
        b = chain.append_entry(chain.GENESIS, _snap())
        self.assertEqual(a, b)

    def test_edited_digest_is_detected(self):
        entries = self.build(3)
        entries[1]["digest"] = "f" * 64
        with self.assertRaises(chain.ChainError):
            chain.verify_chain(entries)

    def test_removed_middle_revision_is_detected(self):
        entries = self.build(3)
        with self.assertRaises(chain.ChainError):
            chain.verify_chain([entries[0], entries[2]])

    def test_reordered_revisions_are_detected(self):
        entries = self.build(3)
        with self.assertRaises(chain.ChainError):
            chain.verify_chain([entries[1], entries[0], entries[2]])

    def test_non_contiguous_revision_numbers_are_refused(self):
        with self.assertRaises(ValueError):
            chain.append_entry(chain.GENESIS, _snap(revision=0))
        with self.assertRaises(ValueError):
            chain.append_entry(chain.GENESIS, {"tax_year": 2024, "revision": 1})

    def test_entries_are_copies_not_aliases(self):
        entries = self.build(2)
        original = [dict(e) for e in entries]
        copied = chain.verify_chain(entries)
        self.assertEqual(copied, 2)
        self.assertEqual(entries, original)


class AtomicWriteTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(chain, "taxora.revision_chain is not implemented")
        self.temp = tempfile.TemporaryDirectory(prefix="atomic-")
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def test_atomic_write_replaces_file_and_leaves_no_temp(self):
        target = self.dir / "draft.json"
        target.write_bytes(b"old")
        chain.atomic_write_bytes(target, b"new")
        self.assertEqual(target.read_bytes(), b"new")
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["draft.json"])

    def test_failed_replace_keeps_previous_contents(self):
        target = self.dir / "draft.json"
        target.write_bytes(b"old")
        real_replace = os.replace

        def boom(src, dst):
            raise OSError("simulated replace failure")

        os.replace = boom
        try:
            with self.assertRaises(OSError):
                chain.atomic_write_bytes(target, b"new")
        finally:
            os.replace = real_replace
        self.assertEqual(target.read_bytes(), b"old")
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["draft.json"])

    def test_text_must_be_bytes(self):
        with self.assertRaises(TypeError):
            chain.atomic_write_bytes(self.dir / "x", "not bytes")


if __name__ == "__main__":
    unittest.main()
