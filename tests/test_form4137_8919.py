import unittest
from decimal import Decimal as D

from taxora.form4137_unreported_tips import unreported_tips
from taxora.form8919_uncollected import uncollected_tax


def tips(**kw):
    base = dict(employers=[dict(received="12000", reported="9000"), dict(received="5000", reported="5000")],
                tips_under_20="200", social_security_wages="30000", reviewed=True)
    base.update(kw)
    return unreported_tips(**base)


def wages(**kw):
    base = dict(firms=[dict(reason_code="G", wages="40000")], other_ss_wages="150000", reviewed=True)
    base.update(kw)
    return uncollected_tax(**base)


class Form4137Tests(unittest.TestCase):
    def test_lines(self):
        r = tips()
        self.assertEqual((r["line2"], r["line3"], r["line4"]), (D("17000.00"), D("14000.00"), D("3000.00")))
        self.assertEqual(r["line6"], D("2800.00"))
        self.assertEqual(r["line9"], D("146100.00"))
        self.assertEqual(r["line10"], D("2800.00"))
        self.assertEqual(r["line11"], D("173.60"))
        self.assertEqual(r["line12"], D("40.60"))
        self.assertEqual(r["line13"], D("214.20"))

    def test_wage_base_limits_line10(self):
        r = tips(social_security_wages="175000")
        self.assertEqual(r["line9"], D("1100.00"))
        self.assertEqual(r["line10"], D("1100.00"))
        self.assertEqual(r["line11"], D("68.20"))
        self.assertEqual(tips(social_security_wages="200000")["line10"], D("0.00"))

    def test_government_tips_reduce_comparison_only(self):
        r = tips(social_security_wages="175000", government_tips_145_only="1800")
        self.assertEqual(r["line6"], D("2800.00"))
        self.assertEqual(r["line10"], D("1000.00"))
        self.assertEqual(r["line12"], D("40.60"))

    def test_refusals(self):
        for kw in (dict(employers=[dict(received="1", reported="2")]), dict(employers=[dict(received="1", reported="0")] * 6),
                   dict(tips_under_20="99999"), dict(reviewed=False), dict(government_tips_145_only="99999")):
            with self.assertRaises(ValueError):
                tips(**kw)


class Form8919Tests(unittest.TestCase):
    def test_lines(self):
        r = wages()
        self.assertEqual(r["line9"], D("26100.00"))
        self.assertEqual(r["line10"], D("26100.00"))
        self.assertEqual(r["line11"], D("1618.20"))
        self.assertEqual(r["line12"], D("580.00"))
        self.assertEqual(r["line13"], D("2198.20"))

    def test_form4137_feeds_line8(self):
        r = wages(other_ss_wages="100000", form4137_line10="2800")
        self.assertEqual(r["line8"], D("102800.00"))

    def test_refusals(self):
        for kw in (dict(firms=[dict(reason_code="X", wages="1")]), dict(firms=[dict(reason_code="A", wages="1")]),
                   dict(firms=[dict(reason_code="H", wages="1")]), dict(firms=[dict(reason_code="G", wages="1")] * 6),
                   dict(reviewed=False)):
            with self.assertRaises(ValueError):
                wages(**kw)
        wages(firms=[dict(reason_code="A", wages="1", determination_date="03/01/2025")])
        wages(firms=[dict(reason_code="H", wages="1", form_1099_received=True)])


if __name__ == "__main__":
    unittest.main()
