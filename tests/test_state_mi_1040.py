import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_mi_1040 import compute_mi1040
from taxora.state_registry import jurisdiction_status


class UnverifiedTests(unittest.TestCase):
    def test_not_pinned_and_registry_unsupported(self):
        # only the Grand Rapids city forms are official pins; no State of Michigan form may be listed
        text = (Path(__file__).resolve().parent.parent / "data" / "mi-2025-sources-sha256.json").read_text(encoding="utf-8")
        self.assertEqual({f["file"] for f in json.loads(text)["files"]}, {"gr-res.pdf", "gr-nr.pdf", "gr-py.pdf"})
        self.assertEqual(jurisdiction_status("MI", 2025)["status"], "unsupported")

    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_mi1040(federal_agi="0", exemptions=1)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MiTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(federal_agi="53000", exemptions=1, use_tax="0", reviewed=True)
        base.update(kw)
        return compute_mi1040(**base)

    def test_instruction_example_and_label(self):
        r = self.run_(withholding="2500", federal_eitc="100")
        self.assertEqual((r["16"], r["17"], r["28b"], r["37"], r["39"]), (D(47200), D(2006), D(30), D(524), D(524)))
        self.assertTrue(r["verification"].startswith("UNVERIFIED"))
        self.assertTrue(r["sources"])

    def test_dependent_and_floor(self):
        r = self.run_(federal_agi="1000", exemptions=0, claimed_as_dependent=True, use_tax="5")
        self.assertEqual((r["9f"], r["16"], r["17"], r["36"]), (D(1500), D(0), D(0), D(5)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(part_year_or_nonresident=True),
                   dict(amended=True), dict(exemptions=-1), dict(claimed_as_dependent=True),
                   dict(credit_forward="1"), dict(withholding="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
