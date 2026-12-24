import unittest
from decimal import Decimal as D

from taxora.form4684_section_a import event, summary

P = lambda b, r, fb, fa: {"basis": b, "reimbursement": r, "fmv_before": fb, "fmv_after": fa}


class Form4684Tests(unittest.TestCase):
    def test_single_property_loss(self):
        e = event(properties=[P("40000", "10000", "50000", "20000")], federally_declared=True)
        self.assertEqual(e["cols"][0]["line8"], D("30000.00"))   # smaller of basis 40,000 and decline 30,000
        self.assertEqual(e["line10"], D("20000.00"))             # 30,000 - 10,000
        self.assertEqual(e["line12"], D("19900.00"))
        s = summary([e], agi="100000", reviewed=True)
        self.assertEqual(s["line14"], D("19900.00"))
        self.assertEqual(s["line16"], D("19900.00"))
        self.assertEqual(s["line17"], D("10000.00"))
        self.assertEqual(s["line18"], D("9900.00"))

    def test_gain_when_reimbursement_exceeds_basis(self):
        e = event(properties=[P("5000", "8000", "0", "0")], federally_declared=True)
        self.assertEqual(e["line4"], D("3000.00"))
        self.assertEqual(e["line12"], D("0.00"))
        s = summary([e], agi="50000", reviewed=True)
        self.assertEqual(s["net_gain"], D("3000.00"))
        self.assertEqual(s["line18"], D("0.00"))

    def test_non_federal_loss_limited_to_gains_worksheet_1_1(self):
        gain = event(properties=[P("1000", "3000", "0", "0")], federally_declared=False)        # gain 2,000
        loss = event(properties=[P("9000", "0", "9000", "0")], federally_declared=False)        # loss 8,900
        s = summary([gain, loss], agi="40000", reviewed=True)
        self.assertEqual(s["line13"], D("2000.00"))
        self.assertEqual(s["line14"], D("2000.00"))   # W3 = smaller of 8,900 and 2,000; W2 = 0
        self.assertEqual(s["line16"], D("0.00"))

    def test_qualified_disaster_500_floor_and_line15(self):
        e = event(properties=[P("10000", "0", "10000", "0")], federally_declared=True, qualified_disaster=True)
        self.assertEqual(e["line12"], D("9500.00"))
        s = summary([e], agi="80000", reviewed=True)
        self.assertEqual(s["line15"], D("9500.00"))
        self.assertEqual(s["line16"], D("0.00"))
        self.assertEqual(s["line18"], D("0.00"))

    def test_refusals(self):
        for call in (lambda: event(properties=[], federally_declared=True),
                     lambda: event(properties=[P("1", "0", "1", "0")] * 5, federally_declared=True),
                     lambda: event(properties=[P("1", "0", "1", "0")], federally_declared=False, qualified_disaster=True),
                     lambda: event(properties=[P("-1", "0", "1", "0")], federally_declared=True),
                     lambda: summary([], agi="1", reviewed=False),
                     lambda: summary([], agi="1", estate_or_trust=True, reviewed=True)):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
