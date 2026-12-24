"""Hand-checked synthetic tests for Form 8288 and the Form 56 and 8979 records."""
import datetime
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import disclosure_forms, form8288


class Test8288(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, form8288)
        assert_pinned(self, disclosure_forms)

    def test_rates_and_due_date(self):
        def run(kind, value, **kw):
            return form8288.withholding(kind=kind, amount_realized=value, transfer_date="2025-03-03",
                                        reviewed=True, **kw)
        self.assertEqual(run("1445a", "300000", residence_by_individuals=True)["tax"], D("0"))
        self.assertEqual(run("1445a", "1000000", residence_by_individuals=True)["tax"], D("100000"))
        self.assertEqual(run("1445a", "1000001", residence_by_individuals=True)["tax"], D("150000.15"))
        self.assertEqual(run("1446f", "500")["tax"], D("50"))
        self.assertEqual(run("1445e", "100", entity_rate="0.21")["tax"], D("21"))
        # 20 days after 3 March 2025 is Sunday 23 March.
        self.assertEqual(run("1446f", "1")["due"], datetime.date(2025, 3, 24))

    def test_records(self):
        entries = {k: "x" for k in disclosure_forms.REQUIRED["Form 56"]}
        self.assertEqual(disclosure_forms.record("Form 56", entries, reviewed=True)["form"], "Form 56")
