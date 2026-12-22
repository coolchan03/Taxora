import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_wv_it140_worksheets as s


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn, kw in ((s.low_income_exclusion, dict(filing_status=1, federal_agi=0, earned_income=0)),
                           (s.family_credit_percent, dict(filing_status=1, modified_agi=0, family_size=1)),
                           (s.family_tax_credit, dict(filing_status=1, federal_agi=0, tax_line8=0, family_size=1))):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(**kw)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WorksheetTests(unittest.TestCase):
    def pct(self, agi, size, status=1):
        return s.family_credit_percent(filing_status=status, modified_agi=agi, family_size=size)

    def test_printed_rows(self):
        for agi, size, status, want in (("15650", 1, 1, 100), ("15651", 1, 1, 90), ("18350", 1, 1, 10),
                                        ("18350.01", 1, 1, 0), ("32150", 4, 3, 100), ("56850", 8, 3, 10),
                                        ("56850", 12, 3, 10), ("7825", 1, 4, 100), ("25675", 7, 4, 10), ("25675.01", 7, 4, 0),
                                        ("19425", 5, 4, 60)):
            self.assertEqual(self.pct(agi, size, status), want, (agi, size, status))

    def test_credit(self):
        r = s.family_tax_credit(filing_status=3, federal_agi="32000", additions="200", tax_exempt_interest="100",
                                tax_line8="1001", family_size=4, reviewed=True)
        self.assertEqual((r["line4"], r["line6"], r["line8"]), (D("32300"), 90, D(901)))

    def test_exclusion(self):
        f = lambda st, agi, earned: s.low_income_exclusion(filing_status=st, federal_agi=agi, earned_income=earned,
                                                           reviewed=True)
        self.assertEqual(f(1, "8000", "9000"), D(8000))
        self.assertEqual(f(1, "10001", "9000"), D(0))
        self.assertEqual(f(4, "5000", "1200"), D(1200))
        self.assertEqual(f(4, "5001", "1200"), D(0))
        self.assertEqual(f(1, "-5", "100"), D(0))

    def test_refusals(self):
        for kw in (dict(family_size=0), dict(federal_amt=True), dict(filing_status=6), dict(reviewed=False)):
            base = dict(filing_status=1, federal_agi="1", tax_line8="1", family_size=1, reviewed=True)
            base.update(kw)
            with self.assertRaises(ValueError):
                s.family_tax_credit(**base)
