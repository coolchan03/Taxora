import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora.state_ar_return import compute_ar1000f, compute_ar1000nr, low_income_tax
from taxora.state_ar_schedules import additional_credit, form_2441, form_3, form_adj, form_d, form_oi, form_tc

A = lambda v: {"amount": v}
a = lambda v: {"a": v}
TAX_65060 = 2117                                         # printed row 65,000-65,100


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn in (lambda: compute_ar1000f(filing_status=1, reviewed=True), lambda: compute_ar1000nr(filing_status=1, reviewed=True),
                       lambda: low_income_tax(filing_status=1, dependents=0, income=D(1)), lambda: additional_credit(1, [D(1)]), lambda: form_2441({}, 1),
                       lambda: form_adj({}, "a"), lambda: form_oi({}, "a"), lambda: form_d({}, "a", 1), lambda: form_3({}, status=1, agi_a=D(0), agi_b=D(0)),
                       lambda: form_tc({}, status=1, total_tax=D(0), incomes=[], nonresident=False)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ArkansasReturnTests(unittest.TestCase):
    def test_joint_resident(self):
        r = compute_ar1000f(
            filing_status=2, dependents=2, taxpayer={"age_65": True, "pension_gross": "20000", "pension_taxable": "18000"}, income={"8": a("60000"), "10": a("1000")},
            ar1000d={"1": a("4000")}, ar1000adj={"3": a("5000")}, payments={"39a": A("2500"), "48": A("50")}, reviewed=True,
            ar2441={"persons": 1, "expenses": "4000", "earned": "40000", "spouse_earned": "20000", "federal_agi": "80000"}, ar1000tc={"political": "150"})
        # 60,000 + 1,000 + (18,000 - 6,000) + 4,000 / 2 - 5,000 = 70,000; less 4,940; credits 5 x 29, 3,000 x .20 x .20 = 120, 100
        self.assertEqual([r[k] for k in ("18aa", "14a", "23a", "24a", "25a", "27a", "28a")], [D(v) for v in (12000, 2000, 75000, 5000, 70000, 4940, 65060)])
        self.assertEqual((r["29a"], r["7acount"], r["34"], r["35"], r["36"], r["38"]), (D(TAX_65060), D(3), D(145), D(120), D(100), D(TAX_65060 - 365)))
        self.assertEqual((r["47"], r["50"]), (D(2500 - TAX_65060 + 365), D(2450 - TAX_65060 + 365)))
        self.assertEqual([p["title"].split()[0] for p in print_states.needed("AR AR1000F", r) if p.get("title")], ["AR1000D", "AR1000ADJ", "AR2441", "AR1000TC"])

    def test_separate_on_same_return_itemized(self):
        r = compute_ar1000f(filing_status=4, itemize=True, income={"8": {"a": "40000", "b": "20000"}}, reviewed=True,
                            ar3={"1": A("7000"), "5": A("3000"), "8": A("4000"), "21": A("1500")})
        # medical 1,000 + taxes 3,000 + interest 4,000 + misc 300 = 8,300; 67% -> 5,561 and 2,739
        self.assertEqual((r["ar3"]["30"], r["ar3"]["33"], r["27a"], r["27b"], r["28a"], r["28b"]), (D(8300), D(67), D(5561), D(2739), D(34439), D(17261)))
        self.assertEqual((r["30"], r["36"]), (r["29a"] + r["29b"], D(60)))                       # line 28B is within the $26,500 band

    def test_low_income_table(self):
        self.assertEqual(low_income_tax(filing_status=3, dependents=2, income=D(28950)), D(603))
        self.assertEqual(low_income_tax(filing_status=2, dependents=1, income=D(24696)), D(77))
        self.assertIsNone(low_income_tax(filing_status=1, dependents=0, income=D(17501)))
        r = compute_ar1000f(filing_status=1, income={"8": a("15250")}, use_low_income_table=True, reviewed=True)
        self.assertEqual((r["27a"], r["29a"], r["38"]), (D(0), D(68), D(0)))                    # 68 less 29 and 60

    def test_nonresident(self):
        r = compute_ar1000nr(filing_status=1, income={"8": {"a": "40000", "c": "10000"}, "19": {"a": "20000", "c": "10000"}}, federal_5329_tax="100", reviewed=True)
        # 20,000 / 60,000 = .333333; line 28 57,530
        self.assertEqual((r["38a"], r["38b"], r["38c"], r["32"], r["28a"]), (D(20000), D(60000), D("0.333333"), D(10), D(57530)))
        self.assertEqual(r["38d"], ((r["29a"] + 10 - 29) * D("0.333333")).quantize(D(1)))
        self.assertEqual(r["52c"], r["38d"])

    def test_schedules(self):
        d = form_d({"1": a("-9000"), "4": a("1000")}, "a", 1)
        self.assertEqual((d["7aa"], d["8a"], d["12a"]), (D(-10000), D(-10000), D(-3000)))
        d = form_d({"1": a("20500000"), "9": a("300")}, "a", 1)
        self.assertEqual((d["7ba"], d["8a"], d["12a"]), (D(10000000), D(5000000), D(5000300)))
        self.assertEqual([additional_credit(1, [D(v)]) for v in (26500, 26501, 26600, 26601, 27600, 27601)], [D(v) for v in (60, 55, 55, 50, 5, 0)])
        self.assertEqual(additional_credit(2, [D(27550)]), D(10))
        self.assertEqual([form_2441({"federal_agi": v}, 1)["8"] for v in ("15000", "15001", "29000", "29001", "43000", "43001")],
                         [D(v) for v in ("0.35", "0.34", "0.28", "0.27", "0.21", "0.20")])
        t = form_tc({"other_state_tax": "900", "tax_without_other_state": "1500", "stillborn": 1, "federal_adoption": "1000",
                     "business": [{"code": "48", "amount": "25"}]}, status=1, total_tax=D(2000), incomes=[D(50000)], nonresident=False)
        self.assertEqual((t["2"], t["3"], t["5"], t["6"], t["8acode"], t["9"]), (D(500), D(200), D(500), D(0), "code:0048", D(1225)))

    def test_refusals(self):
        base = dict(filing_status=1, reviewed=True)
        for bad in (dict(reviewed=False), dict(filing_status=7), dict(income={"8": {"b": "1"}}), dict(income={"8": {"c": "1"}}), dict(income={"9": a("1")}),
                    dict(spouse={"military_pay": "1"}), dict(income={"14": a("5")}, ar1000d={"1": a("1")}), dict(itemize=True), dict(ar3={"1": A("1")}),
                    dict(dependent_filer=True), dict(use_low_income_table=True, income={"8": a("17501")}), dict(payments={"42": A("1")}),
                    dict(use_low_income_table=True, taxpayer={"military_pay": "1"}), dict(payments={"48": A("1")}), dict(payments={"99": A("1")}),
                    dict(taxpayer={"pension_taxable": "1"}), dict(ar1000d={"4": a("1"), "9": a("1")}), dict(filing_status=5, ar2441={"persons": 1})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_ar1000f(**{**base, **bad})
        with self.assertRaises(ValueError):
            compute_ar1000nr(**base, ar1000tc={"other_state_tax": "5"})


if __name__ == "__main__":
    unittest.main()
