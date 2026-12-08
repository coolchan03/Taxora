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

    def test_form990ez_route_preserves_balance_sheet(self):
        out = io.StringIO()
        with patch.object(cli, "_json_file", return_value={
            "tax_year": 2025, "revenue": REV, "expenses": EXP,
            "beginning_net_assets": "800", "balance_sheet": {
                "cash": "1000", "land_buildings_equipment": "0",
                "other_assets": "0", "liabilities": "200", "net_assets": "800"}
        }), redirect_stdout(out):
            self.assertEqual(cli.main(["--form990ez", "review.json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["balance_sheet"]["total_assets"], "1000.00")

    def test_form990ez_print_route(self):
        out = io.StringIO()
        result = {"total_revenue": "100.00", "total_expenses": "40.00",
                  "excess_or_deficit": "60.00", "beginning_net_assets": "10.00",
                  "other_changes": "0.00",
                  "ending_net_assets": "70.00"}
        with patch.object(cli, "_json_file", return_value={"result": result}), redirect_stdout(out):
            self.assertEqual(cli.main(["--form990ez-print", "review.json"]), 0)
        self.assertIn("Form 990-EZ (2025)", out.getvalue())
