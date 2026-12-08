import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from taxora import __main__ as cli
from test_form990ez import REV, EXP


class Form990EZCliTests(unittest.TestCase):
    def test_form990ez_route(self):
        out = io.StringIO()
        with patch.object(cli, "_json_file", return_value={
            "tax_year": 2025, "revenue": dict(REV, contributions="100"),
            "expenses": EXP, "beginning_net_assets": "0"
        }), redirect_stdout(out):
            self.assertEqual(cli.main(["--form990ez", "review.json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["total_revenue"], "100.00")
