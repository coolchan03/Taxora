import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_hi_n11 import compute_n11, tax


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "hi-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: tax("1", "0"), lambda: compute_n11(filing_status="1", federal_agi="0", exemptions=1)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class HiTests(unittest.TestCase):
    def test_printed_rows(self):
        self.assertEqual([tax(s, "20000") for s in ("1", "2", "4")], [D(605), D(295), D(382)])
        self.assertEqual([tax(s, "99900") for s in ("1", "2", "4")], [D(6485), D(5376), D(5931)])
        self.assertEqual(tax("1", "49"), D(0))
        self.assertEqual(tax("1", "125000"), D(8391))  # 2539 + 77000 x .076
        self.assertEqual(tax("2", "700000"), D(57432))  # 51932 + 50000 x .11

    def test_return(self):
        r = compute_n11(filing_status="1", federal_agi="30000", exemptions=1, withholding="1000", reviewed=True)
        # 30000 - 4400 - 1144 = 24456; row 24450-24500 mid 24475: 859 + 475 x .068 = 891.3
        self.assertEqual((r["26"], r["27"], r["47a"], r["48"]), (D(24456), D(891), D(109), D(0)))

    def test_credits(self):
        r = compute_n11(filing_status="1", federal_agi="30000", exemptions=1, refundable_credits="1000",
                        nonrefundable_credits="50", reviewed=True)
        self.assertEqual((r["34"], r["36"], r["42"]), (D(-109), D(-109), D(109)))

    def test_refusals(self):
        base = dict(filing_status="1", federal_agi="1000", exemptions=1, reviewed=True)
        for kw in (dict(reviewed=False), dict(filing_status="6"), dict(part_year_or_nonresident=True),
                   dict(claimed_as_dependent=True, n311={"persons": 1}), dict(disabled_people=2), dict(contributions="1"),
                   dict(carry_to_estimated="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_n11(**dict(base, **kw))
