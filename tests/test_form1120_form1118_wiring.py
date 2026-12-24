import os
import unittest
from decimal import Decimal as D

from taxora.form1118 import compute as compute1118
from taxora.form1120_chain import schedule_j
from taxora.form1120_return import build, ReturnError
from taxora.form1120_print import build_calculated_form1120
from tests.test_form1118 import request


NEEDS_REFS = unittest.skipUnless(os.path.isdir(os.path.join(os.path.dirname(__file__), '..', 'references')),
                                 'needs the gitignored references PDFs for Form 1118')


class Form1118ScheduleJTests(unittest.TestCase):
    @NEEDS_REFS
    def test_line_5a_is_part_iii_line_10(self):
        data = request(tax="21000")
        expected = compute1118(data)["part_iii_line10"]
        r = schedule_j(taxable_income="100000.00", form_1118=data)
        self.assertEqual(r["form_1118"]["part_iii_line10"], expected)
        self.assertEqual(r["6"], expected)
        self.assertEqual(r["7"], D("21000.00") - expected)

    def test_double_entry_refused(self):
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", form_1118=request(), credit_lines={"5a": "1.00"})

    @NEEDS_REFS
    def test_us_tax_above_line_4_refused(self):
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", form_1118=request(tax="99999"))


class Form1120Return1118Tests(unittest.TestCase):
    @NEEDS_REFS
    def test_return_uses_form1118_for_line_5a_and_print_cites_it(self):
        from tests.test_form1120_return import small
        data = request(tax="21000")
        expected = compute1118(data)["part_iii_line10"]
        q = small()
        q["page1"]["schedule_j_inputs"] = {"form_1118": data}
        r = build(q)
        self.assertEqual(r["schedule_j"]["5a"], expected)
        self.assertEqual(r["form_1118"]["part_iii_line10"], expected)
        self.assertNotIn("form_1118", r["page1"])
        flat = dict(r["page1"], schedule_j=r["schedule_j"], form_1118=r["form_1118"])
        doc = build_calculated_form1120(flat, schedule_l={}, m1={}, m2={}, attachments=[])
        self.assertIn({"form": "Form 1118", "cited_on": "Schedule J, line 5a"}, doc["attachments"])

    def test_return_refuses_manual_line_5a_with_form1118(self):
        from tests.test_form1120_return import small
        q = small()
        q["page1"]["schedule_j_inputs"] = {"form_1118": request(), "credit_lines": {"5a": "1.00"}}
        with self.assertRaises(ReturnError):
            build(q)


if __name__ == "__main__":
    unittest.main()


class Form1118TiesToReturnTests(unittest.TestCase):
    """Form 1118 line 8a = page 1 line 30 and line 10 = section 26(b) regular tax (f1118--2025
    Schedule B Part II lines 8a and 10), filled from Schedule J when left out."""

    def _capture(self, data, **kw):
        from unittest import mock
        seen = {}

        def fake(d):
            seen.update(d)
            return {"part_iii_line10": D("0.00")}
        with mock.patch("taxora.form1118.compute", fake):
            schedule_j(taxable_income="100000.00", form_1118=data, **kw)
        return seen

    def test_left_out_lines_are_filled(self):
        data = request()
        data["us_tax_liability"] = None
        data["categories"][0]["worldwide_taxable_income"] = None
        # Line 2 = 21,000 (100,000 x 21%) + 1b 500 + 1f 300 = 21,800. Line 1f (base erosion tax)
        # is not section 26(b) regular tax, so line 10 = 21,800 - 300 = 21,500.
        seen = self._capture(data, tax_lines={"1b": "500.00", "1f": "300.00"})
        self.assertEqual(seen["us_tax_liability"], "21500.00")
        self.assertEqual(seen["categories"][0]["worldwide_taxable_income"], "100000.00")

    def test_disagreeing_entries_refused(self):
        with self.assertRaisesRegex(ValueError, "line 10"):
            self._capture(request(tax="20000"))
        data = request()
        data["categories"][0]["worldwide_taxable_income"] = "90000"
        with self.assertRaisesRegex(ValueError, "line 8a"):
            self._capture(data)
