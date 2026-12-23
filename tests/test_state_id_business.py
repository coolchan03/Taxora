"""Hand-worked cases for Idaho Forms 41, 41S and 65 with Form 42 (synthetic amounts)."""
import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_id_business import compute_id41, compute_id41s, compute_id65

get = lambda r, *k: [r[x] for x in k]
T = lambda total=0, idaho=0: {"total": str(total), "idaho": str(idaho)}
FACTORS = {"2": T(100000, 20000), "4": T(100000, 30000), "10": T(900000), "11": T(0, 250000), "12": T(0, 50000), "18": T(50000, 5000)}


class SwitchOffTests(unittest.TestCase):
    def test_refused(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for f in (compute_id41, compute_id41s, compute_id65):
                with self.assertRaisesRegex(ValueError, "not active"):
                    f(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class BusinessTests(unittest.TestCase):
    def test_41(self):
        lines = {"11": "500000", "13": "10000", "16": "5000", "20": "1000", "21": "2000", "22": "500", "25": "12000", "26": "2000", "35": "10000", "36a": "4458", "47": "20", "53": "5000", "63b": "100"}
        r = compute_id41(lines_41=lines, factors_42=FACTORS, three_factor=True, education_donations="2000", youth_donations="200", form_44={"1": {"allowed": "1000"}}, reviewed=True)
        self.assertEqual(get(r["form_42"], "9", "16", "19", "20", "21"), [D(v) for v in ("25", "33.3333", "10", "68.3333", "22.7778")])
        # 502,500 x 22.7778% = 114,458 + 10,000 - 4,458 = 120,000 x 5.3% = 6,360
        self.assertEqual(get(r, "18", "30", "31", "34", "37", "38"), [D(v) for v in (515000, 12500, 502500, 114458, 120000, 6360)])
        self.assertEqual(get(r, "39", "40", "42", "43", "49", "62", "63a"), [D(v) for v in (636, 100, 1736, 4624, 4654, 346, 246)])

    def test_41_minimum_election_combined_amended(self):
        r = compute_id41(lines_41={"11": "-900", "59a": "10", "65": "5", "66": "40"}, corporations=2, minimum_tax_corporations=2, youth_abe="50", reviewed=True)
        self.assertEqual(get(r, "33", "37", "38", "40", "44", "52", "61", "64", "67"), [D(v) for v in (100, -900, 40, 4, 20, 56, 66, 66, 31)])
        self.assertEqual(compute_id41(idaho_gross_sales="90000", reviewed=True)["38"], 900)
        r = compute_id41(lines_41={"11": "1000"}, combined_42={"2": "500", "8a": "1000", "9": "50"}, filing_method="waters_edge", reviewed=True)
        self.assertEqual(get(r, "17", "29", "31"), [D(500), D(850), D(650)])
        r = compute_id41(lines_41={"11": "1000"}, factors_42={"13": T(3, 1)}, combined_42={"1": "-500"}, filing_method="worldwide", reviewed=True)
        self.assertEqual(get(r, "17", "33", "34"), [D(-500), D("33.3333"), D(167)])

    def test_41s(self):
        r = compute_id41s(lines_41s={"13": "10000", "60": "50"}, reviewed=True)
        self.assertEqual(get(r, "35", "38", "44", "50", "51", "56", "69"), [D(v) for v in (10000, 10000, 0, 20, 0, 20, 30)])
        r = compute_id41s(passive_income="5000", taxable_income="4000", built_in_gain="1000", c_corporation_credits="65", reviewed=True)        # 212 + 53 - 65 + 10
        self.assertEqual(get(r, "50", "51", "56", "65", "68"), [D(200), D(10), D(210), D(210), D(210)])
        r = compute_id41s(return_type="composite", lines_41s={"13": "90000", "42": "50000", "45": "100"}, nonresident_members=3, reviewed=True)
        self.assertEqual(get(r, "44", "49", "51", "56"), [D(2650), D(2550), D(30), D(2600)])

    def test_65(self):
        r = compute_id65(return_type="abe", lines_65={"11": "100000", "15": "-10000", "17": "1000", "31": "1000", "37": "5000", "38": "5000", "43": "200", "56": "3000"}, factors_42={"13": T(4, 2)}, nonresident_members=2,
                         exempt_income="5000", exempt_credits="50", form_44={"4": {"allowed": "100"}}, recapture_44={"1": {"amount": "30"}}, exempt_recapture="10", reviewed=True)
        # 90,000 x 50% = 45,000 + 5,000 - 5,000 - 5,000 = 40,000 x 5.3% = 2,120 - 250 = 1,870 + 20 + 30 - 10
        self.assertEqual(get(r, "33", "36", "41", "42", "46", "47", "48", "53", "55", "60", "65"), [D(v) for v in (90000, 45000, 40000, 2120, 250, 1870, 20, 1910, 1910, 3000, 1090)])
        self.assertNotIn("57a", r)

    def test_refusals(self):
        for f, bad in ((compute_id41, dict(reviewed=False)), (compute_id41, dict(three_factor=True)), (compute_id41, dict(factors_42={"1": T(5, 1)})), (compute_id41, dict(factors_42={"10": T(5, 1)})),
                       (compute_id41, dict(factors_42={"13": T(1, 2)})), (compute_id41, dict(combined_42={"2": "1"})), (compute_id41, dict(combined_42={"1": "1"}, filing_method="waters_edge")),
                       (compute_id41, dict(combined_42={"8a": "1"}, filing_method="worldwide")), (compute_id41, dict(idaho_gross_sales="100001")), (compute_id41, dict(lines_41={"36a": "1"})), (compute_id41, dict(lines_41={"63b": "1"})),
                       (compute_id41, dict(lines_41={"17": "1"}, combined_42={"2": "1"}, filing_method="worldwide")), (compute_id41s, dict(c_corporation_credits="1")), (compute_id41s, dict(lines_41s={"40": "1"})),
                       (compute_id41s, dict(lines_41s={"42": "1"})), (compute_id41s, dict(lines_41s={"45": "1"})), (compute_id41s, dict(nonresident_members=1)), (compute_id41s, dict(return_type="composite")),
                       (compute_id41s, dict(return_type="x")), (compute_id65, dict(return_type="composite", nonresident_members=1, form_44={"1": {"allowed": "1"}})), (compute_id65, dict(return_type="abe", exempt_credits="1")),
                       (compute_id65, dict(return_type="abe", lines_65={"38": "1"})), (compute_id65, dict(lines_65={"57a": "1"}))):
            with self.assertRaises(ValueError, msg=str(bad)):
                f(**{**dict(reviewed=True), **bad})


if __name__ == "__main__":
    unittest.main()
