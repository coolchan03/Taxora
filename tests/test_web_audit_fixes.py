"""Audit Phase A (1.0.10): the web grid's server-side revision guard (BUG-003)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "web" / "api"))
import taxora_web  # noqa: E402,F401  (registers @method on import)
import web_grids  # noqa: E402


class _Store:
    path = "/tmp/fake-client.taxora"


class _WS:
    store = _Store()


class GridRevisionTests(unittest.TestCase):
    def setUp(self):
        web_grids._OPEN.clear()
        patcher = mock.patch.object(web_grids, "ws", lambda: _WS())
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_newer_and_equal_revisions_are_accepted(self):
        web_grids._accept_rev("w2", "open-a", 0)
        web_grids._accept_rev("w2", "open-a", 1)
        web_grids._accept_rev("w2", "open-a", 1)          # preview and save of the same revision
        web_grids._accept_rev("w2", "open-a", 2)
        self.assertEqual(web_grids._OPEN[("/tmp/fake-client.taxora", "w2")], ("open-a", 2))

    def test_an_older_revision_is_refused(self):
        web_grids._accept_rev("w2", "open-a", 5)
        with self.assertRaises(ValueError) as caught:
            web_grids._accept_rev("w2", "open-a", 4)
        self.assertIn("newer edit", str(caught.exception))
        self.assertEqual(web_grids._OPEN[("/tmp/fake-client.taxora", "w2")], ("open-a", 5))

    def test_a_write_from_a_closed_form_is_refused(self):
        web_grids._accept_rev("w2", "open-a", 3)
        # grid_open replaces the tracked open id with a fresh one for the same grid:
        web_grids._OPEN[("/tmp/fake-client.taxora", "w2")] = ("open-b", 0)
        with self.assertRaises(ValueError) as caught:
            web_grids._accept_rev("w2", "open-a", 9)
        self.assertIn("reopened", str(caught.exception))
        self.assertEqual(web_grids._OPEN[("/tmp/fake-client.taxora", "w2")], ("open-b", 0))
        web_grids._accept_rev("w2", "open-b", 1)
        self.assertEqual(web_grids._OPEN[("/tmp/fake-client.taxora", "w2")], ("open-b", 1))

    def test_grids_keep_separate_revisions(self):
        web_grids._accept_rev("w2", "open-a", 4)
        web_grids._OPEN[("/tmp/fake-client.taxora", "8949")] = ("open-b", 0)
        web_grids._accept_rev("8949", "open-b", 5)
        self.assertEqual(web_grids._OPEN[("/tmp/fake-client.taxora", "w2")], ("open-a", 4))
        self.assertEqual(web_grids._OPEN[("/tmp/fake-client.taxora", "8949")], ("open-b", 5))

    def test_no_revision_is_unchecked_and_a_bad_one_is_refused(self):
        web_grids._accept_rev("w2", None, None)
        self.assertEqual(web_grids._OPEN, {})
        for bad in (-1, True, "3", 1.5):
            with self.assertRaises(ValueError):
                web_grids._accept_rev("w2", "open-a", bad)

    def test_grid_put_accepts_revision_and_open_id_keywords(self):
        import inspect
        params = inspect.signature(web_grids.grid_put).parameters
        for name in ("key", "rows", "save", "rev", "open_id"):
            self.assertIn(name, params)


if __name__ == "__main__":
    unittest.main()
