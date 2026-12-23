import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora.state_ms_entity_returns import compute_corporation, compute_pass_through
from taxora.state_ms_form80_105 import compute_80_105, itemized_deductions, tax_by_column
from taxora.state_ms_form80_205 import compute_80_205

AB = lambda a, b="0": {"taxpayer": str(a), "spouse": str(b)}
TWO = lambda a, b="": {"all": str(a), "ms": str(b)}
titles = lambda form, r: [p["title"] for p in print_states.needed(form, r) if p.get("title")]


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn in (lambda: compute_80_105(filing_status="single", reviewed=True), lambda: compute_80_205(filing_status="single", reviewed=True), lambda: compute_corporation(reviewed=True),
                       lambda: compute_pass_through(entity="partnership", reviewed=True), lambda: itemized_deductions({}, False), lambda: tax_by_column((D(1), D(0)), D(0), D(0), False)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IndividualTests(unittest.TestCase):
    def test_single(self):
        r = compute_80_105(filing_status="single", income={"38": AB(40000), "39": AB(-1000)}, adjustments={"50": AB(2000)}, withholding="1500", applied_to_next_year="100", contributions="50", reviewed=True)
        # 37,000 - 2,300 - 6,000 = 28,700; 18,700 x .044 = 822.8
        self.assertEqual([r[k] for k in ("66A", "16A", "17", "29", "32", "33", "34")], [D(v) for v in (37000, 28700, 823, 677, 100, 50, 527)])

    def test_combined(self):
        r = compute_80_105(filing_status="married_combined", dependents=1, income={"38": AB(50000, 30000)}, reviewed=True)
        # both columns stay above 10,000: 80,000 - 4,600 - 13,500 - 20,000 = 41,900 x .044 = 1,843.6
        self.assertEqual((r["17"], r["16A"] + r["16B"]), (D(1844), D(61900)))
        typed = compute_80_105(filing_status="married_combined", income={"38": AB(50000, 12000)}, spouse_deduction="4600", spouse_exemption="12000", reviewed=True)
        self.assertEqual((typed["16B"], typed["17"]), (D(-4600), D(1558)))      # loss moves over: 45,400 - 10,000 = 35,400 x .044 = 1,557.6
        low = compute_80_105(filing_status="married_combined", income={"38": AB(50000, 12000)}, reviewed=True)
        self.assertEqual((low["16B"], low["16A"], low["17"]), (D(10000), D(35400), D(1118)))

    def test_itemized(self):
        l = itemized_deductions({"federal_agi": "100000", "medical": "9000", "taxes": "8000", "state_income_tax": "3000", "interest": "4000", "other": "500", "gaming": "200"}, False)
        self.assertEqual([l[k] for k in ("2c", "3c", "7c", "8")], [D(1500), D(5000), D(300), D(10800)])

    def test_nonresident(self):
        # the instructions' moving-expense example: 2,000 x 20,000 / 50,000 = 800
        r = compute_80_205(filing_status="married_joint", income={"39": TWO(50000, 20000)}, adjustments={"55": TWO(2000)}, reviewed=True)
        self.assertEqual([r[k] for k in ("55b", "13a", "13b", "13c", "14b", "15b", "19a", "20")],
                         [D(800), D(19200), D(48000), D("40.00"), D(1840), D(4800), D(12560), D(113)])         # 2,560 x .044 = 112.64

    def test_refusals(self):
        base = dict(filing_status="single", income={"38": AB(40000)}, reviewed=True)
        for bad in (dict(reviewed=False), dict(filing_status="x"), dict(filing_status="head_of_family"), dict(income={"38": AB(-5)}), dict(income={"38": AB(5, 5)}), dict(contributions="5"),
                    dict(spouse_deduction="5"), dict(other_credits="99999"), dict(adjustments={"60": AB(5)}), dict(withholding="9000", interest_and_penalty="5"),
                    dict(other_states=[{"name": "TN", "income": "5", "deduction": "0", "exemption": "0", "tax_paid": "1"}]), dict(itemized={"taxes": "5", "state_income_tax": "6"})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_80_105(**{**base, **bad})
        base = dict(filing_status="single", income={"39": TWO(50000, 20000)}, reviewed=True)
        for bad in (dict(reviewed=False), dict(income={"50": TWO(5)}), dict(adjustments={"55": TWO(5, 5)}), dict(adjustments={"53": TWO(5, 6)}), dict(spouse_agi="5"), dict(other_credits="9999")):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_80_205(**{**base, **bad})


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class EntityTests(unittest.TestCase):
    def test_corporation(self):
        r = compute_corporation(capital={"capital_stock": "100000", "surplus_retained_earnings": "250400"}, income={"federal_taxable_income": "60000", "federal_special_depreciation": "5000"},
                                net_operating_losses=[{"loss_year": 2020, "remaining_balance": "15000"}], estimated_payments="2500", reviewed=True)
        # capital 350,400 -> 351,000; (351 - 100) x .75 = 188.25; income 50,000: 5,000 x 4% + 40,000 x 5% = 2,200
        self.assertEqual([r[k] for k in ("1", "2", "5", "6", "9", "20")], [D(v) for v in (351000, 188, 50000, 2200, 2388, 112)])
        self.assertEqual(titles("MS Form 83-105", r), ["Form 83-110", "Form 83-122"])

    def test_multistate(self):
        r = compute_corporation(multistate=True, capital={"capital_stock": "400000", "mississippi_property": "100000", "everywhere_property": "300000", "mississippi_gross_receipts": "100000",
                                                          "everywhere_gross_receipts": "300000"}, income={"federal_taxable_income": "90000"}, apportionment_method="retail_wholesale",
                                factors={"property_begin": {"ms": "1", "everywhere": "2"}, "payroll": {"ms": "1", "everywhere": "2"}, "sales": {"ms": "100000", "everywhere": "300000"}}, reviewed=True)
        self.assertEqual((r["form_83_110"]["12w"], r["form_83_110"]["12f"], r["form_83_122"]["19f"]), (D(33), "code:3333", "code:3333"))
        self.assertEqual((r["form_83_122"]["20"], r["1"]), (D(30000), D(134000)))      # 90,000 x .333333; 400,000 / 3 = 133,333
        self.assertIn("Form 83-125", titles("MS Form 83-105", r))

    def test_pass_through(self):
        r = compute_pass_through(entity="s_corporation", filing="electing", capital={"capital_stock": "50000"}, income_84_122={"1": "40000", "5": "1000", "11": "500"},
                                 credit_rows=[{"code": 5, "earned": "300", "used": "300"}], entities=[{"name": "A", "fein": "1", "ms_taxable_income": "5000", "tax_paid": "200"}], reviewed=True)
        # 40,500: 200 + 30,500 x 5% = 1,725; less 300; minimum franchise 25; less 200
        self.assertEqual([r[k] for k in ("2", "5", "6", "7", "9", "12", "19")], [D(v) for v in (25, 40500, 1725, 300, 1450, 200, 1250)])
        self.assertEqual(titles("MS Form 84-105", r), ["Form 84-110", "Form 84-122"])

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(factors={"sales": {"ms": "1"}}), dict(multistate=True), dict(capital={"mississippi_property": "5"}), dict(income={"other_additions": "1"}, taxable_income_83_310="5"),
                    dict(pte_credit="5", entities=[{"name": "A", "fein": "1", "ms_taxable_income": "5", "tax_paid": "2"}]), dict(franchise_credit="5", credit_rows=[{"code": 5, "earned": "3", "used": "3"}])):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_corporation(**{**dict(reviewed=True), **bad})
        for bad in (dict(entity="x"), dict(reviewed=False), dict(capital={"capital_stock": "5"}), dict(factors={"sales": {"ms": "1"}}), dict(filing="x")):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_pass_through(**{**dict(entity="partnership", reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
