"""Form 8805 statements from a Form 8804 result (synthetic)."""
import unittest

from taxora.form8804 import calculate
from taxora.form8805_print import statements
from taxora.individual_payroll import WorkpaperError, digest

ZERO = {"ordinary": "0.00", "gain_28_rate": "0.00", "unrecaptured_1250": "0.00", "adjusted_net_capital_gain": "0.00"}


def form8804():
    p = {"partner_id": "F1", "corporate": False, "ecti": dict(ZERO, ordinary="10000.00", adjusted_net_capital_gain="5000.00"),
         "state_local_reduction": dict(ZERO, ordinary="1000.00"), "certified_reduction": ZERO}
    q = {"tax_year": 2025, "publicly_traded_partnership": False, "partners": [p],
         "payments": dict.fromkeys(("6a", "6b", "6c", "6d", "6e", "6f", "6g"), "0.00"), "schedule_a_penalty": "0.00",
         "allocated_to_partners": "0.00", "source_id": "ws-8804", "reviewed": True}
    return calculate(q, digest(q))


PARTNERSHIP = {"name": "Example Partners LP", "ein": "00-0000001", "address": "1 Example Way, Austin, TX",
               "withholding_agent_name": "SAME", "withholding_agent_ein": None, "owns_partnership_interests": False}


def partner(**kw):
    p = {"partner_id": "F1", "name": "Foreign Partner One", "us_identifying_number": "000-00-0001",
         "address": "1 Sample Road, Sample City", "account_number": None, "partner_type": "individual",
         "country_code": "XX", "ecti_exempt_in_part": False, "beneficiaries": None}
    p.update(kw)
    return p


class Form8805Tests(unittest.TestCase):
    def test_de_minimis_partner_left_out_of_line_4(self):
        q = {"tax_year": 2025, "publicly_traded_partnership": False,
             "partners": [{"partner_id": "F1", "corporate": False, "ecti": dict(ZERO, ordinary="2000.00"),
                           "state_local_reduction": ZERO, "certified_reduction": ZERO, "de_minimis_certificate": True},
                          {"partner_id": "F2", "corporate": True, "ecti": dict(ZERO, ordinary="1000.00"),
                           "state_local_reduction": ZERO, "certified_reduction": ZERO}],
             "payments": dict.fromkeys(("6a", "6b", "6c", "6d", "6e", "6f", "6g"), "0.00"),
             "schedule_a_penalty": "0.00", "allocated_to_partners": "0.00", "source_id": "ws", "reviewed": True}
        r = calculate(q, digest(q))
        self.assertEqual((r["lines"]["4e"], r["lines"]["4a"], r["lines"]["5f"]), ("0.00", "1000.00", "210.00"))
        self.assertEqual(r["forms_8805"][0]["line_10"], "0.00")
        self.assertTrue(any("8804-C" in x for x in r["review"]))
        out = statements(r, PARTNERSHIP, [partner(), partner(partner_id="F2", partner_type="corporation")])
        self.assertEqual((out["forms"][0]["lines"]["9"], out["forms"][0]["lines"]["10"]), ("2000.00", "0.00"))
        q["partners"][1]["de_minimis_certificate"] = True
        with self.assertRaises(WorkpaperError):
            calculate(q, digest(q))

    def test_lines_9_and_10(self):
        out = statements(form8804(), PARTNERSHIP, [partner()])
        lines = out["forms"][0]["lines"]
        # Line 9 is before reductions; line 10 is (10,000 - 1,000) x 37% + 5,000 x 20% = 4,330.
        self.assertEqual((lines["9"], lines["10"], lines["6"], lines["7"]), ("15000.00", "4330.00", "SAME", ""))
        self.assertIn("Partnership's ECTI allocable to partner", out["forms"][0]["text"])

    def test_schedule_t_and_refusals(self):
        ben = {"name": "Beneficiary", "us_identifying_number": "000-00-0002", "address": "2 Sample Road",
               "ecti": "15000.00", "credit": "4330.00"}
        out = statements(form8804(), PARTNERSHIP, [partner(partner_type="trust", beneficiaries=[ben])])
        self.assertEqual(out["forms"][0]["schedule_t"][0]["13"], "4330.00")
        bad = [(PARTNERSHIP, [partner(partner_type="individual", beneficiaries=[ben])]),
               (PARTNERSHIP, [partner(partner_type="trust", beneficiaries=[dict(ben, credit="4330.01")])]),
               (PARTNERSHIP, [partner(country_code="xx")]),
               (dict(PARTNERSHIP, withholding_agent_ein="00-0000002"), [partner()]),
               (PARTNERSHIP, [partner(partner_id="F2")])]
        for pship, partners in bad:
            with self.assertRaises(WorkpaperError):
                statements(form8804(), pship, partners)


if __name__ == "__main__":
    unittest.main()
