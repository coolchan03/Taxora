"""Form 8880 (taxora/form8880_savers_credit.py), hand-checked against the 2025 table."""
import unittest
from decimal import Decimal as D

from taxora.form8880_savers_credit import applicable_decimal, savers_credit


def person(iras="0", deferrals="0", eligible=True):
    return {"iras": iras, "deferrals": deferrals, "eligible": eligible}


def run(**kw):
    a = dict(filing_status="single", persons={"a": person("1500")}, line4={"a": "0"}, line8_agi="20000",
             form1040_line18="2000", schedule3_credits="0", reviewed=True)
    a.update(kw)
    return savers_credit(**a)


class SaversCreditTests(unittest.TestCase):
    def test_single_half(self):
        r = run()
        self.assertEqual((r["line7"], r["line9"], r["line10"], r["credit"]), (D("1500.00"), D("0.5"), D("750.00"),
                                                                              D("750.00")))

    def test_table_boundaries(self):
        self.assertEqual(applicable_decimal(D("23750"), "single"), D("0.5"))
        self.assertEqual(applicable_decimal(D("23750.01"), "single"), D("0.2"))
        self.assertEqual(applicable_decimal(D("39500"), "single"), D("0.1"))
        self.assertEqual(applicable_decimal(D("39500.01"), "single"), D("0.0"))
        self.assertEqual(applicable_decimal(D("39500"), "hoh"), D("0.1"))
        self.assertEqual(applicable_decimal(D("35625"), "hoh"), D("0.5"))
        self.assertEqual(applicable_decimal(D("35625.01"), "hoh"), D("0.2"))
        self.assertEqual(applicable_decimal(D("59250"), "hoh"), D("0.1"))
        self.assertEqual(applicable_decimal(D("59250.01"), "hoh"), D("0.0"))
        self.assertEqual(applicable_decimal(D("47500"), "mfj"), D("0.5"))
        self.assertEqual(applicable_decimal(D("47500.01"), "mfj"), D("0.2"))
        self.assertEqual(applicable_decimal(D("79000"), "mfj"), D("0.1"))
        self.assertEqual(applicable_decimal(D("79000.01"), "mfj"), D("0.0"))
        self.assertEqual(applicable_decimal(D("25000"), "mfs"), D("0.2"))

    def test_mfj_both_spouses_and_cap(self):
        r = run(filing_status="mfj", persons={"a": person("2500", "500"), "b": person("0", "1200")},
                line4={"a": "0", "b": "0"}, line8_agi="50000", form1040_line18="5000")
        # a: 3,000 -> 2,000; b: 1,200; line 7 = 3,200; x 0.2 = 640.
        self.assertEqual((r["line7"], r["line9"], r["credit"]), (D("3200.00"), D("0.2"), D("640.00")))

    def test_distributions_reduce(self):
        r = run(persons={"a": person("1000", "500")}, line4={"a": "1200"})
        self.assertEqual(r["line7"], D("300.00"))   # 1,500 - 1,200
        self.assertEqual(r["credit"], D("150.00"))

    def test_credit_limit(self):
        r = run(form1040_line18="900", schedule3_credits="600")  # line 11 = 300 < line 10 = 750
        self.assertEqual((r["line11"], r["credit"]), (D("300.00"), D("300.00")))
        r = run(form1040_line18="500", schedule3_credits="500")
        self.assertEqual(r["credit"], D("0.00"))

    def test_stop_cases(self):
        self.assertEqual(run(persons={"a": person()})["credit"], D("0.00"))
        self.assertEqual(run(line8_agi="39500.01")["credit"], D("0.00"))

    def test_refusals(self):
        for kw in (dict(persons={"a": person("100", eligible=False)}), dict(persons={"a": person(), "b": person()}),
                   dict(filing_status="mfx"), dict(persons={"a": person("-1")}),
                   dict(persons={"a": person(eligible=None)}), dict(reviewed=False)):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
