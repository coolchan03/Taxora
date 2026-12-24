import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_ma_form1 import compute_ma1, no_tax_status_and_limit, tax_on_5_percent_income


class SourceTests(unittest.TestCase):
    def test_pins(self):
        data = json.loads((Path(__file__).resolve().parent.parent / "data" / "ma-2025-sources-sha256.json").read_text())
        self.assertGreaterEqual(len(data["files"]), 2)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, args, kw in ((tax_on_5_percent_income, ("1",), {}),
                                 (no_tax_status_and_limit, (), dict(filing_status="single", ma_agi="0")),
                                 (compute_ma1, (), dict(filing_status="single", ma_agi="0"))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(*args, **kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MaTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status="single", ma_agi="50000", wages="50000", reviewed=True)
        base.update(kw)
        return compute_ma1(**base)

    def test_printed_table_rows(self):
        for income, tax in (("9", 0), ("50", 1), ("100", 4), ("150", 6), ("4050", 201), ("4100", 204),
                            ("12050", 601), ("23950", 1196), ("30000", 1500)):
            self.assertEqual(tax_on_5_percent_income(income), D(tax), income)

    def test_return(self):
        r = self.run_(retirement_paid="3825", rent_paid="12000", withholding="2500", federal_eic="100",
                      child_family_persons=1, dependents=1)
        # 50,000 - 2,000 - 4,000 = 44,000; less 5,400 = 38,600; 5% = 1,930
        self.assertEqual((r["19"], r["28"], r["43"], r["46"], r["52"]), (D(38600), D(1930), D(40), D(440), D(1050)))

    def test_no_tax_and_limited_income(self):
        self.assertEqual(self.run_(ma_agi="8000", wages="8000")["32"], D(0))
        r = self.run_(ma_agi="10000", wages="10000")
        # tax on 5,600 = 281 (row 5,550-5,600 = 279); credit = tax less 10% of 2,000
        self.assertEqual((r["22"], r["29"], r["32"]), (D(279), D(79), D(200)))

    def test_surtax(self):
        r = self.run_(ma_agi="1200000", wages="1183150")
        self.assertEqual((r["21"], r["28b"]), (D(1178750), D(3824)))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_year_or_nonresident=True), dict(filing_status="x"),
                   dict(filing_status="mfs", child_family_persons=1), dict(filing_status="mfs", federal_eic="1"),
                   dict(wages="3000", interest_dividends="10"), dict(apply_to_estimates="1"),
                   dict(spouse_retirement_paid="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
