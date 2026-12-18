import sys
import unittest
from pathlib import Path
from unittest import mock

from taxora import __main__ as entry


class DefaultLaunchTests(unittest.TestCase):
    def test_frozen_app_keeps_clients_outside_its_temporary_folder(self):
        with mock.patch.object(sys, "platform", "linux"), mock.patch.object(sys, "frozen", True, create=True):
            self.assertEqual(entry._default_workspace(), Path.home() / "Taxora")

    def test_windows_default_is_the_p_drive(self):
        with mock.patch.object(sys, "platform", "win32"):
            self.assertEqual(entry._default_workspace(), Path("P:/Taxora"))

    def test_no_flags_opens_the_preparer_workspace(self):
        import types
        opened = mock.Mock()
        fake_ui, fake_ws = types.ModuleType("taxora.ui"), types.ModuleType("taxora.ui.workspace")
        fake_ws.main = opened
        fake_ui.workspace = fake_ws
        with mock.patch.dict(sys.modules, {"taxora.ui": fake_ui, "taxora.ui.workspace": fake_ws}):   # no Tk needed
            code = entry.main(["--workspace", "/tmp/taxora-launch-test"])
        self.assertEqual(code, 0)
        opened.assert_called_once()
        self.assertEqual(opened.call_args[0][0], str(Path("/tmp/taxora-launch-test").resolve()))


if __name__ == "__main__":
    unittest.main()
