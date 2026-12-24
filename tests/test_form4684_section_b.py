import unittest
from decimal import Decimal as D
from taxora.form4684_section_b import casualty, part2


def prop(**kw):
    p = dict(basis="0", reimbursement="0", fmv_before="0", fmv_after="0", held="short", kind="business", reviewed=True)
    p.update(kw)
    return p


class SectionBTests(unittest.TestCase):
    def test_short_term_losses_and_gain(self):
        c = casualty([prop(basis="10000", reimbursement="2000", fmv_before="9000", fmv_after="3000"),     # 6000 decline -> 4000
                      prop(basis="5000", totally_destroyed=True, kind="income_producing"),                # 5000
                      prop(basis="1000", reimbursement="1500")])                                           # gain 500
        self.assertEqual(c["line28"], D("9000.00"))
        self.assertEqual(c["properties"][2]["22"], D("500.00"))
        r = part2([c])
        L = r["lines"]
        self.assertEqual((L["30b_i"], L["30b_ii"], L["30c"], L["31"], L["32"]),
                         (D("4000"), D("5000"), D("500"), D("-3500"), D("5000")))
        self.assertEqual((r["to_form_4797_line_14"], r["to_schedule_a_line_16"]), (D("-3500"), D("5000")))

    def test_long_term_loss_within_gain_goes_to_line_39(self):
        c = casualty([prop(basis="3000", totally_destroyed=True, held="long")])      # 3000 loss, business
        r = part2([c], line33="4000")
        self.assertEqual((r["lines"]["36"], r["lines"]["37"], r["lines"]["39"], r["lines"]["38a"]),
                         (D("4000"), D("3000"), D("1000"), D("0")))
        self.assertEqual(r["to_form_4797_line_3"], D("1000"))

    def test_long_term_loss_over_gain_splits_38a_and_38b(self):
        c = casualty([prop(basis="1500", totally_destroyed=True, held="long"),
                      prop(basis="700", totally_destroyed=True, held="long", kind="income_producing"),
                      prop(basis="800", reimbursement="1000", held="long")])        # gain 200
        r = part2([c])
        self.assertEqual((r["lines"]["36"], r["lines"]["37"], r["lines"]["38a"], r["lines"]["38b"], r["lines"]["39"]),
                         (D("200"), D("2200"), D("-1300"), D("700"), D("0")))

    def test_refusals(self):
        bad = ({"reviewed": False}, {"held": "x"}, {"recapture_may_apply": True, "held": "long"}, {"basis": "-1"})
        for kw in bad:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                casualty([prop(**kw)])
        with self.assertRaises(ValueError):
            casualty([prop()] * 5)
        with self.assertRaises(ValueError):
            part2([casualty([prop()])], filer="s_corporation")


if __name__ == "__main__":
    unittest.main()
