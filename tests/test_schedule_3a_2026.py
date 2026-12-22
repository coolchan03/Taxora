"""Schedule 3-A (2026), UNVERIFIED draft-based calculation. Synthetic inputs, hand-checked."""
import unittest

from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.form1040_print_2026 import form1040_lines
from taxora.individual_payroll import WorkpaperError
from taxora.schedule_3a_2026 import schedule_3a_2026

ASK = {"receive_benefit": True, "citizen_national_or_qualified_alien": False, "reviewed": True}
CHILD = {"age_at_year_end": 8, "qualifying_child": True, "us_citizen_national_or_resident": True,
         "tin": "valid_ssn"}


def calc(**answers):
    # Hand check: line 2 = 5,000 - 0; line 5 = 1,000 - 0; line 6 = 4,000.
    return schedule_3a_2026(line32a="5000", line31="0", line24a="1000", schedule2_line20="0",
                            answers=dict(ASK, **answers))


class Lines(unittest.TestCase):
    def test_answers(self):
        self.assertEqual(calc()["form1040_line32b"], "4000.00")
        self.assertEqual(calc(citizen_national_or_qualified_alien=True)["form1040_line32b"], "0.00")
        self.assertEqual(calc(receive_benefit=False, citizen_national_or_qualified_alien=True)["form1040_line32b"],
                         "4000.00")
        self.assertTrue(calc()["unverified"])

    def test_tax_covers_credit(self):
        r = schedule_3a_2026(line32a="900", line31="100", line24a="2000", schedule2_line20="0", answers=ASK)
        self.assertEqual(r["form1040_line32b"], "0.00")
        self.assertNotIn("8", r["lines"])

    def test_answers_required(self):
        with self.assertRaises(WorkpaperError):
            schedule_3a_2026(line32a="1", line31="0", line24a="0", schedule2_line20="0", answers={})


class OnReturn(unittest.TestCase):
    def one(self, **kw):
        zero = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "26", "30")}
        zero.update({"1z": "30000", "12e": "24150", "25d": "0"})
        return form1040_from_data(filing_status="hoh", itemized=False, tax_year=2026, lines=zero,
                                  child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]}, **kw)

    def test_figured_reduces_payments(self):
        plain = self.one()
        self.assertFalse(plain["schedule3a"]["figured"])
        r = self.one(schedule3a=ASK)
        f, p = r["form1040"], plain["form1040"]
        b = float(f["32b"])
        self.assertGreater(b, 0)
        self.assertEqual(b, float(f["32"]) - float(f["31"]) - float(f["24"]))
        self.assertEqual(float(f["33"]), float(p["33"]) - b)
        lines = form1040_lines(f, {})
        self.assertEqual(lines["32b"], f["32b"])
        self.assertEqual(float(lines["32c"]), float(f["32"]) - b)

    def test_not_used_without_refundable_credit(self):
        with self.assertRaises(FromDataError):
            form1040_from_data(filing_status="single", itemized=False, tax_year=2025, lines={}, schedule3a=ASK)


if __name__ == "__main__":
    unittest.main()
