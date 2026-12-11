"""Items 26 and 28 draft: Social Security Worksheet 1 (and MFS lived-with-spouse) and Form 2441 Part II
exposed through --social-security and --form2441. Sources: p915--2025.pdf Worksheet 1; f2441--2025.pdf Part II."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from taxora.__main__ import main


def run_cli(flag, payload):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "in.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([flag, str(path)])
    return code, json.loads(out.getvalue())


class SocialSecurityCli(unittest.TestCase):
    def test_worksheet1_hand_trace(self):
        code, out = run_cli("--social-security", {"benefits": "10000.00", "status": "single",
                                                   "other_income": "30000.00"})
        self.assertEqual(code, 0)
        self.assertEqual(out["form1040_line6b"], "5350.00")

    def test_mfs_lived_with_mode(self):
        code, out = run_cli("--social-security", {"mode": "mfs_lived_with", "benefits": "10000.00",
                                                   "other_income": "30000.00"})
        self.assertEqual(out["form1040_line6b"], "8500.00")

    def test_unknown_mode_refused(self):
        with self.assertRaises(ValueError):
            run_cli("--social-security", {"mode": "bogus", "benefits": "1.00", "other_income": "0.00"})


class Form2441Cli(unittest.TestCase):
    def test_part2_line3_and_line11(self):
        # One qualifying person: line 3 = min(2,000 expenses, 3,000 cap) = 2,000.
        # AGI 50,000 is above 43,000, so the rate is 20%: line 11 = 400.00 (within tax limit 1,000).
        code, out = run_cli("--form2441", {"qualified_expenses": "2000.00", "qualifying_persons": 1,
                                           "earned_income": "50000.00", "agi": "50000.00",
                                           "tax_limit": "1000.00"})
        self.assertEqual(code, 0)
        self.assertEqual((out["3"], out["11"]), ("2000.00", "400.00"))


if __name__ == "__main__":
    unittest.main()
