import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_mt_form2 import compute_mt2, ordinary_tax, tax_worksheet


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "mt-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((ordinary_tax, dict(filing_status="single", ordinary_income="0")),
                           (tax_worksheet, dict(filing_status="single", taxable_income="0")),
                           (compute_mt2, dict(filing_status="single", federal_agi="0", deductions_12e_13b="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MtTests(unittest.TestCase):
    def test_brackets(self):
        f = lambda st, v: ordinary_tax(filing_status=st, ordinary_income=v)
        self.assertEqual((f("single", "21099"), f("single", "30000"), f("mfj", "50000"), f("hoh", "40000")),
                         (D(992), D(1517), D(2444), D(1980)))

    def test_capital_gain_split(self):
        w = tax_worksheet(filing_status="single", taxable_income="30000", net_long_term_gain="15000")
        # ordinary 15,000; 6,100 of gain at 3%, 8,900 at 4.1%
        self.assertEqual((w["8"], w["10"], w["12"], w["13"]), (D(183), D(365), D(705), D(1253)))

    def test_return(self):
        r = compute_mt2(filing_status="mfj", federal_agi="90000", deductions_12e_13b="31500", age_65_count=1,
                        federal_eic="1000", w2_withholding="3000", apply_to_estimates="100", reviewed=True)
        # 58,500 - 5,660 = 52,840; 5.9% - 506 = 2,612
        self.assertEqual((r["7"], r["8"], r["21"], r["23"], r["26"]), (D(52840), D(2612), D(3100), D(488), D(388)))

    def test_refusals(self):
        base = dict(filing_status="single", federal_agi="50000", deductions_12e_13b="15750", reviewed=True)
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(age_65_count=2), dict(deposit_529="1"), dict(additions="-1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_mt2(**{**base, **kw})
