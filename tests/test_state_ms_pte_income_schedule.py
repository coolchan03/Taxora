import unittest
from decimal import Decimal as D

from taxora.state_ms_pte_income_schedule import compute_84_122
from taxora.state_ms_pte_return import compute_84_105

BASE = dict(ordinary_income="100000", schedule_k_income="20000", schedule_k_deductions="5000",
            additions={"5": "3000", "6": "500", "8": "2000", "9": "1000"},
            deductions={"11": "700", "12": "1300", "15": "500", "16": "500"},
            is_100_percent_mississippi=False, nonbusiness_adjustment="8500", apportionment_ratio="0.25",
            nonbusiness_allocated="2000", mississippi_flow_through_income="1500", other_adjustments="-500",
            income_exemption="1000", reviewed=True)


def run(**kw):
    d = dict(BASE)
    d.update(kw)
    return compute_84_122(**d)


class Ms84122Tests(unittest.TestCase):
    def test_multistate_apportionment(self):
        r = run()
        self.assertEqual(r["line4"], D("115000"))
        self.assertEqual(r["line10"], D("6500"))
        self.assertEqual(r["line17"], D("3000"))
        self.assertEqual(r["line18"], D("118500"))
        self.assertEqual(r["line20"], D("110000"))
        self.assertEqual(r["line22"], D("27500"))
        self.assertEqual(r["line28"], D("29500"))   # 27,500+2,000+1,500-500-1,000

    def test_100_percent_mississippi_uses_line_18(self):
        r = run(is_100_percent_mississippi=True, nonbusiness_adjustment="0", apportionment_ratio=None)
        self.assertEqual(r["line22"], D("118500"))

    def test_electing_pte_feeds_84_105(self):
        r = run(filing="electing", electing_nol="4500")
        self.assertEqual(r["line35"], D("25000"))
        self.assertEqual(r["form_84_105_line_5"], D("25000"))
        ret = compute_84_105(entity="partnership", net_taxable_income=str(r["form_84_105_line_5"]), reviewed=True)
        self.assertEqual(ret["line6"], D("950"))   # 5,000 x 4% = 200 plus 15,000 x 5% = 750

    def test_composite(self):
        r = run(filing="composite", composite_net_income="12000", composite_filing_adjustment="2000", composite_nol="3000")
        self.assertEqual(r["line32"], D("7000"))
        self.assertEqual(r["form_84_105_line_5"], D("7000"))

    def test_negative_results_floor_at_zero(self):
        r = run(filing="electing", ordinary_income="-90000", schedule_k_income="0", schedule_k_deductions="0",
                additions={}, deductions={}, nonbusiness_adjustment="0", nonbusiness_allocated="0",
                mississippi_flow_through_income="0", other_adjustments="0", income_exemption="0")
        self.assertLess(r["line28"], 0)
        self.assertEqual(r["form_84_105_line_5"], D("0"))

    def test_refusals(self):
        cases = (dict(direct_accounting=True), dict(apportionment_ratio="1.5"), dict(apportionment_ratio=None),
                 dict(is_100_percent_mississippi=True), dict(filing="both"),
                 dict(filing="composite", composite_net_income="1000", composite_nol="2000"),
                 dict(filing="electing", electing_nol="999999"), dict(schedule_k_income="-1"),
                 dict(additions={"99": "1"}), dict(reviewed=False))
        for kw in cases:
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
