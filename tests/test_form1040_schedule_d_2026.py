"""2026 Form 1040 capital wiring: Schedule D lines 1a-16 and 21 flow to line 7a; the rest refuses (synthetic inputs).

Hand checks:
- Single, wages $52,500, loss -1,000 (1b) and -1,500 (8b) = -2,500, under the $3,000 limit, so line 7a = -2,500.
  Line 9 = 52,500 - 2,500 = 50,000; line 11a = 50,000; standard deduction $16,100; line 15 = $33,900.
  The 2026 Tax Table row $33,900-33,950 = $3,823 (the same row used in test_year_2026_from_data.py).
- Gains (line 16 > 0) need the line 22 tax, which is not pinned: refused.
- Losses above the line 21 limit need the 2026 carryover worksheet: refused.
"""
import unittest

from taxora.form1040_from_data import (CARRYOVER_2026_REFUSAL, LINE22_2026_REFUSAL, FromDataError,
                                       form1040_from_data)
from taxora.schedule_d_2026 import SCHEDULE_D_2026_REFUSAL

ZERO = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}


def one(wages="52500", filing_status="single", **kw):
    data = dict(filing_status=filing_status, itemized=False, tax_year=2026,
                lines=dict(ZERO, **{"1z": wages, "12e": "16100", "25d": "0"}))
    data.update(kw)
    return form1040_from_data(**data)


class Capital2026Flows(unittest.TestCase):
    def test_short_and_long_term_loss_flows_to_line_7(self):
        r = one(capital={"schedule_d": {"line1b": "-1000", "line8b": "-1500"}})
        f = r["form1040"]
        self.assertEqual(f["7a"], "-2500.00")          # line 21, under the $3,000 limit
        self.assertEqual(f["9"], "50000.00")
        self.assertEqual(f["11a"], "50000.00")
        self.assertEqual(f["15"], "33900.00")
        self.assertEqual(f["16"], "3823.00")           # Tax Table row $33,900-33,950
        self.assertEqual(r["trace"]["schedule_d"]["form1040_line7a"], "-2500.00")
        self.assertEqual(r["trace"]["line16_method"], "tax_table_or_tax_computation_worksheet")

    def test_zero_net_result_has_zero_line_7(self):
        # Hand check: 1,000 - 1,000 = 0 on line 16; no line 22 tax needed for zero.
        r = one(wages="53500", capital={"schedule_d": {"line1b": "1000", "line8b": "-1000"}})
        self.assertEqual(r["form1040"]["7a"], "0.00")
        self.assertEqual(r["form1040"]["15"], "37400.00")

    def test_mfs_loss_limit_is_1500(self):
        # Hand check: -2,000 total is over the MFS $1,500 limit, so the carryover worksheet is needed: refused.
        with self.assertRaisesRegex(FromDataError, "Capital Loss Carryover Worksheet"):
            one(filing_status="mfs", capital={"schedule_d": {"line1b": "-1000", "line8b": "-1000"}})


class Capital2026Refusals(unittest.TestCase):
    def test_loss_over_limit_refuses_carryover_worksheet(self):
        # Hand check: -2,000 - 4,000 = -6,000, over $3,000: carryover to 2027 is not pinned.
        with self.assertRaises(FromDataError) as cm:
            one(capital={"schedule_d": {"line1b": "-2000", "line8b": "-4000"}})
        self.assertEqual(str(cm.exception), CARRYOVER_2026_REFUSAL)

    def test_both_gains_refuses_line_17_worksheet(self):
        # Hand check: 1b -1,000, 8b 5,000: lines 15 and 16 both gains -> line 17 Yes.
        with self.assertRaisesRegex(FromDataError, "line 17 is Yes"):
            one(capital={"schedule_d": {"line1b": "-1000", "line8b": "5000"}})

    def test_gain_refuses_line_22_tax(self):
        # Hand check: 1b 2,000, 8b -500: line 16 = 1,500 gain, line 17 No, so line 22 tax applies: refused.
        with self.assertRaises(FromDataError) as cm:
            one(capital={"schedule_d": {"line1b": "2000", "line8b": "-500"}})
        self.assertEqual(str(cm.exception), LINE22_2026_REFUSAL)

    def test_8949_rows_refused(self):
        with self.assertRaises(FromDataError) as cm:
            one(capital={"schedule_d": {"rows": [{"box": "A", "proceeds": "1000", "basis": "500"}]}})
        self.assertIn("['rows'] for 2026 are not built", str(cm.exception))
        self.assertIn(SCHEDULE_D_2026_REFUSAL, str(cm.exception))

    def test_prior_year_carryover_worksheet_refused(self):
        with self.assertRaisesRegex(FromDataError, "\\['prior_year'\\] for 2026 are not built"):
            one(capital={"schedule_d": {"line1b": "-1000", "prior_year": {"line6": "0"}}})

    def test_form_6252_and_4797_refused(self):
        with self.assertRaisesRegex(FromDataError, "for 2026 are not built"):
            one(capital={"schedule_d": {"line1b": "0"}, "form6252": [{"sale_price": "1000"}]})

    def test_line_7a_entered_with_schedule_d_refused(self):
        with self.assertRaisesRegex(FromDataError, "Line 7a comes from Schedule D"):
            one(lines=dict(ZERO, **{"1z": "52500", "12e": "16100", "25d": "0", "7a": "-100"}),
                capital={"schedule_d": {"line1b": "-1000"}})


if __name__ == "__main__":
    unittest.main()
