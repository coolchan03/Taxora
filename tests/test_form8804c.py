"""Form 8804-C certificates and the state and local reduction (synthetic data)."""
import unittest

from taxora.form8804c import consider
from taxora.individual_payroll import WorkpaperError, digest

ZERO = {"ordinary": "0.00", "gain_28_rate": "0.00", "unrecaptured_1250": "0.00", "adjusted_net_capital_gain": "0.00"}


def cert(**kw):
    c = {"received_date": "2025-04-01", "first_certificate_for_year_and_not_revoked": True,
         "deductions_and_losses": "1000.00", "net_operating_loss": "20000.00", "amount_considered": None,
         "de_minimis": None}
    c.update(kw)
    return c


def partner(**kw):
    p = {"partner_id": "F1", "corporate": False, "ecti": dict(ZERO, ordinary="10000.00"),
         "state_local_tax_withheld": "500.00", "certificate": cert(), "reduction_split": None}
    p.update(kw)
    return p


def run(partners, due="2025-04-15"):
    q = {"tax_year": 2025, "filing": "installment_1", "filing_due_date": due, "nol_percentage": 90,
         "partners": partners, "source_id": "ws-8804c", "reviewed": True}
    return consider(q, digest(q))


class Form8804CTests(unittest.TestCase):
    def test_nol_limit_after_other_items_and_state_tax(self):
        row = run([partner()])["partners"][0]
        # State 90% x 500 = 450; NOL limit 90% x (10,000 - 1,000 - 450) = 7,695; allowed 1,000 + 7,695.
        self.assertEqual((row["state_local_reduction_total"], row["nol_limit"], row["allowed"]),
                         ("450.00", "7695.00", "8695.00"))
        self.assertEqual(row["certified_reduction"]["ordinary"], "8695.00")

    def test_partial_consideration_and_late_certificate(self):
        row = run([partner(certificate=cert(amount_considered="900.00"))])["partners"][0]
        self.assertEqual(row["certified_reduction_total"], "900.00")
        late = run([partner()], due="2025-03-31")
        self.assertFalse(late["partners"][0]["certificate_used"])
        self.assertEqual(late["partners"][0]["certified_reduction_total"], "0.00")
        self.assertEqual(late["partners"][0]["state_local_reduction_total"], "450.00")
        with self.assertRaises(WorkpaperError):
            run([partner(certificate=cert(amount_considered="8695.01"))])

    def test_de_minimis(self):
        dm = {"nonresident_alien_individual": True, "only_effectively_connected_activity_is_this_partnership": True}
        small = partner(ecti=dict(ZERO, ordinary="2700.00"), certificate=cert(de_minimis=dm))
        self.assertTrue(run([small])["partners"][0]["de_minimis_no_tax"])  # 37% of 2,700 = 999
        big = partner(ecti=dict(ZERO, ordinary="2703.00"), certificate=cert(de_minimis=dm))
        self.assertFalse(run([big])["partners"][0]["de_minimis_no_tax"])  # 1,000.11
        with self.assertRaises(WorkpaperError):
            run([partner(corporate=True, certificate=cert(de_minimis=dm))])

    def test_split_needed_across_rate_categories(self):
        two = dict(ZERO, ordinary="6000.00", adjusted_net_capital_gain="4000.00")
        with self.assertRaises(WorkpaperError):
            run([partner(ecti=two)])
        split = {"state_local": dict(ZERO, ordinary="450.00"),
                 "certified": dict(ZERO, ordinary="5000.00", adjusted_net_capital_gain="3695.00")}
        row = run([partner(ecti=two, reduction_split=split)])["partners"][0]
        self.assertEqual(row["certified_reduction"]["adjusted_net_capital_gain"], "3695.00")


    def test_section_1h_order(self):
        three = dict(ZERO, ordinary="1000.00", unrecaptured_1250="2000.00", gain_28_rate="3000.00",
                     adjusted_net_capital_gain="4000.00")
        order = {"method": "section_1h_order", "no_capital_losses_certified": True}
        p = partner(ecti=three, reduction_split=order, certificate=cert(net_operating_loss="0.00",
                                                                         deductions_and_losses="4000.00"))
        row = run([p])["partners"][0]
        # State 450 off ordinary; certified 4,000: 550 ordinary, 2,000 unrecaptured 1250, 1,450 of 28% gain.
        self.assertEqual(row["state_local_reduction"]["ordinary"], "450.00")
        self.assertEqual([row["certified_reduction"][k] for k in ("ordinary", "unrecaptured_1250", "gain_28_rate",
                                                                  "adjusted_net_capital_gain")],
                         ["550.00", "2000.00", "1450.00", "0.00"])
        with self.assertRaises(WorkpaperError):
            run([partner(ecti=three, reduction_split=dict(order, no_capital_losses_certified=False))])

    def test_feeds_form8804(self):
        from taxora.form8804 import calculate
        row = run([partner()])["partners"][0]
        q = {"tax_year": 2025, "publicly_traded_partnership": False,
             "partners": [{"partner_id": "F1", "corporate": False, "ecti": dict(ZERO, ordinary="10000.00"),
                           "state_local_reduction": row["state_local_reduction"],
                           "certified_reduction": row["certified_reduction"]}],
             "payments": dict.fromkeys(("6a", "6b", "6c", "6d", "6e", "6f", "6g"), "0.00"),
             "schedule_a_penalty": "0.00", "allocated_to_partners": "0.00", "source_id": "ws", "reviewed": True}
        # 37% x (10,000 - 450 - 8,695) = 37% x 855 = 316.35
        self.assertEqual(calculate(q, digest(q))["forms_8805"][0]["line_10"], "316.35")


if __name__ == "__main__":
    unittest.main()
