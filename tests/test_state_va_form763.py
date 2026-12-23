import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_va_form763 import compute_763


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_763(filing_status_code=1, federal_agi="0", all_source_income="1", virginia_source_income="1")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Va763Tests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(filing_status_code=1, federal_agi="60000", all_source_income="60000",
                    virginia_source_income="18978", reviewed=True)
        base.update(kw)
        return compute_763(**base)

    def test_return(self):
        r = self.run_(withholding="1000")
        # 60,000 - 8,750 - 930 = 50,320; 31.6% = 15,901; 120 + 5% of 10,901 = 665
        self.assertEqual((r["15"], r["16"], r["17"], r["18"], r["36"]),
                         (D(50320), D("31.6"), D(15901), D(665), D(335)))
        self.assertEqual(self.run_(virginia_source_income="90000")["16"], D("100.0"))
        self.assertEqual(self.run_(virginia_source_income="-5")["18"], D(0))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(filing_status_code=5), dict(dependent_filer=True),
                   dict(all_source_income="0"), dict(spouse_withholding="1"), dict(credit_next_year="1")):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)
