import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from taxora import __main__ as cli


class PackageAssemblyCliTests(unittest.TestCase):
    def test_assembly_route(self):
        out = io.StringIO()
        payload = {"form": "Form 709", "tax_year": 2025,
                   "model": {"pages": [{"id": "return", "kind": "return"}],
                             "attachments": []}}
        with patch.object(cli, "_json_file", return_value=payload), redirect_stdout(out):
            self.assertEqual(cli.main(["--assemble-package", "package.json"]), 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["form"], "Form 709")
        self.assertEqual(result["copies"]["client"]["pages"], ["return"])
