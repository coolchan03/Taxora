import unittest
from decimal import Decimal as D

from taxora.form1120x_amended import amend

BASE = {"1": "1000000", "2": "800000", "4": "42000", "5a": "0", "5b": "40000", "5c": "0", "5e": "0", "5f": "0", "5g": "0"}


def run(**kw):
    corrected = dict(BASE, **kw.pop("c", {}))
    base = dict(original=dict(BASE), corrected=corrected, paid_with_original_line6="0", reviewed=True)
    base.update(kw)
    return amend(**base)


class Form1120XTests(unittest.TestCase):
    def test_tax_due_after_added_income(self):
        r = run(c={"1": "1100000", "4": "63000"}, paid_with_original_line6="2000")
        self.assertEqual(r["columns"]["3"]["c"], D("300000.00"))
        self.assertEqual(r["columns"]["3"]["b"], D("100000.00"))
        self.assertEqual(r["line7"], D("42000.00"))
        self.assertEqual(r["line10"], D("21000.00"))
        self.assertEqual(r["line11"], D("0.00"))

    def test_overpayment_must_be_allocated(self):
        r = run(c={"4": "30000"}, credited_to_estimated="4000", refunded="6000")
        self.assertEqual(r["line11"], D("10000.00"))
        with self.assertRaises(ValueError):
            run(c={"4": "30000"}, refunded="8000")

    def test_prior_overpayment_reduces_line9(self):
        r = run(c={"4": "30000"}, prior_overpayment_line8="2000", refunded="8000")
        self.assertEqual(r["line9"], D("38000.00"))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            run(reviewed=False)
        with self.assertRaises(ValueError):
            amend(original={"1": "1"}, corrected=BASE, reviewed=True)
        with self.assertRaises(ValueError):
            run(prior_overpayment_line8="99999999")
        with self.assertRaises(ValueError):
            run(c={"5b": "-1"})


if __name__ == "__main__":
    unittest.main()


class Form1120XReturnTests(unittest.TestCase):
    def test_column_c_from_corrected_form1120(self):
        from tests.test_form1120_chain import BASE as F1120
        from taxora.form1120_chain import compute
        ret = compute(**F1120)  # line 11 598,000; line 27 200,000; line 30 398,000; tax 21% = 83,580
        corrected = {k: v for k, v in BASE.items() if k not in ("1", "2", "4")}
        r = amend(original=dict(BASE), corrected=corrected, corrected_return=ret, reviewed=True,
                  explanations={"1": "Sales omitted", "2": "Salaries understated", "3": "Follows", "4": "Refigured"})
        self.assertEqual((r["columns"]["1"]["c"], r["columns"]["2"]["c"], r["columns"]["4"]["c"]),
                         (D("598000.00"), D("200000.00"), ret["31"]))
        self.assertEqual(r["changed_lines"], ["1", "2", "3", "4"])
        with self.assertRaises(ValueError):
            amend(original=dict(BASE), corrected=dict(corrected, **{"1": "1"}), corrected_return=ret, reviewed=True)

    def test_part2_and_carryback(self):
        r = run(c={"4": "30000"}, refunded="10000", carryback=True, election_a="Late section 179 election",
                explanations={"4": "NOL carryback from 2025"})
        self.assertEqual(len(r["attachments"]), 3)
        with self.assertRaises(ValueError):
            run(c={"4": "30000"}, refunded="10000", explanations={})
        with self.assertRaises(ValueError):
            run(election_b="  ")


class Form1120XAuditTests(unittest.TestCase):
    def test_election_must_be_text_and_line_5d_has_columns(self):
        with self.assertRaises(ValueError):
            run(election_a=False)
        r = run(c={"5b": "45000", "4": "45000"})
        self.assertEqual(r["columns"]["5d"], {"a": D("40000.00"), "c": D("45000.00"), "b": D("5000.00")})
        self.assertIn("5d", r["changed_lines"])
