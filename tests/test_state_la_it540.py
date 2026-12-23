import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import print_states, release_scope
from taxora.state_la_it540 import compute_it540, compute_it540b

A = lambda v: {"amount": v}


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for fn in (compute_it540, compute_it540b):
                with self.assertRaisesRegex(ValueError, "not active"):
                    fn(filing_status=1, reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class LouisianaTests(unittest.TestCase):
    def test_resident_return(self):
        r = compute_it540(
            filing_status=2, federal_agi="90000", addbacks={"2a": A("1000")}, exempt_income=[{"code": "1E", "amount": "500"}, {"code": "06E", "amount": "5500"}],
            federal_itemized="40000", federal_medical="33000", other_states=[{"state": "MS", "net_tax_paid": "900", "la_income": "20000"}],
            schedule_c=[{"code": "190", "amount": "100"}], schedule_f=[{"code": "76F", "amount": "200"}], child_care={"federal_credit": "600", "star5": 1},
            payments={"withholding": "1500"}, amounts_due={"credit_to_2026": "100"}, use_tax_purchases="1000", reviewed=True)
        # 85,000 - 25,000 - (33,000 - 31,500) = 58,500 x 3% = 1,755; other state 1,755 x 20/85 = 412.94; child 25 (cap) + school 25 x 2.0
        want = {"7": 85000, "9d": 1500, "10": 58500, "11": 1755, "12": 513, "13": 1242, "18": 200, "19": 1042, "21": 75, "22": 967, "23a": 90,
                "24": 1057, "31": 1500, "32": 443, "36": 443, "37": 100, "38": 343, "39": 0, "47": 0}
        self.assertEqual({k: r[k] for k in want}, {k: D(v) for k, v in want.items()})
        self.assertEqual((r["schedule_e"]["4acode"], r["schedule_e"]["4h"], r["schedule_c"]["1b"]), ("code:01", D(6000), D(413)))
        self.assertEqual([p["title"] for p in print_states.needed("LA Form IT-540", r) if p.get("title")],
                         ["Schedule C", "Schedule D", "Schedule E", "Schedule F", "Schedule J"])
        self.assertEqual(print_states.line_values(r["schedule_e"])["4acode"], "01")

    def test_low_income_refundable_credits(self):
        r = compute_it540(filing_status=1, federal_agi="18000", federal_eic="1000", reviewed=True,
                          child_care={"expense1": "2000", "earned": "18000", "star4": 1})
        # 2,000 x .33 x 50% = 330; x 1.5 = 495; EIC 50; tax 5,500 x 3% = 165
        self.assertEqual([r[k] for k in ("11", "14", "14a", "14b", "15", "16", "18", "20", "38")], [D(v) for v in (165, 330, 2000, 2000, 495, 50, 875, 710, 710)])

    def test_nonresident_return(self):
        r = compute_it540b(filing_status=1, npr={"1": {"federal": "60000", "louisiana": "20000"}, "2": {"federal": "1234"}, "8": {"federal": "2000"}},
                           federal_itemized="25000", federal_medical="20000", payments={"withholding": "50", "composite": "100"}, reviewed=True)
        # 20,000 / 63,234 = 31.628% cut to 31.62%; (20,000 - 15,750) x .3162 = 1,343.85; (20,000 - 12,500 - 1,344) x 3% = 184.68
        want = {"7": 63234, "8": 20000, "9": "31.62", "11d": 4250, "11e": 1344, "12": 6156, "13": 185, "23": 185, "25": 185, "28": 50, "30": 100,
                "33": 150, "34": 0, "41": 35, "49": 35}
        self.assertEqual({k: r[k] for k in want}, {k: D(v) for k, v in want.items()})
        self.assertEqual([p["title"] for p in print_states.needed("LA Form IT-540B", r) if p.get("title")], ["NPR Worksheet"])

    def test_nonresident_penalty_and_carry(self):
        r = compute_it540b(filing_status=1, npr={"1": {"federal": "20000", "louisiana": "20000"}}, reviewed=True, payments={"estimated": "300", "extension": "25"},
                           amounts_due={"underpayment_penalty": "20", "credit_to_2026": "30"}, donations={"2": A("10")}, schedule_i=[{"code": "50F", "amount": "5"}])
        # tax 225; payments 330; 105 - 20 - 10 - 30 = 45
        self.assertEqual([r[k] for k in ("9", "13", "27", "31", "32", "33", "34", "35", "36", "37", "38", "39", "40")],
                         [D(v) for v in (100, 225, 5, 300, 25, 330, 105, 20, 85, 10, 75, 30, 45)])

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(filing_status=6), dict(schedule_c=[{"code": "202", "amount": "1"}]), dict(payments={"composite": "5"}),
                    dict(exempt_income=[{"code": "01E", "amount": "1"}]), dict(federal_agi="50", exempt_income=[{"code": "01E", "amount": "1"}] * 2),
                    dict(federal_itemized="1", federal_medical="2"), dict(federal_agi="26000", child_care={"expense1": "5", "earned": "5"}),
                    dict(child_care={"federal_credit": "100"}), dict(addbacks={"9": A("1")}), dict(donations={"2": A("1")}), dict(donations={"99": A("1")})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_it540(**{**dict(filing_status=1, reviewed=True), **bad})
        for bad in (dict(npr={"8": {"louisiana": "1"}}), dict(npr={"10": {"federal": "1"}}), dict(exempt_income=[{"code": "07E", "amount": "0"}]),
                    dict(exempt_income=[{"code": "01E", "amount": "1"}])):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_it540b(**{**dict(filing_status=1, reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
