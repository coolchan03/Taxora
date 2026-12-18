"""Partnership ECTI allocable to foreign partners (26 CFR 1.1446-2(b)(5) examples)."""
import unittest

from taxora.form8804_ecti import SCOPE, calculate
from taxora.individual_payroll import WorkpaperError, digest


def partner(pid, ordinary="0.00", ancg="0.00", loss="0.00", ded="0.00", corporate=False, documented=True,
            g28="0.00", u1250="0.00", split=None):
    return {"partner_id": pid, "corporate": corporate, "status_documented": documented, "ordinary_income": ordinary,
            "gain_28_rate": g28, "unrecaptured_1250": u1250, "adjusted_net_capital_gain": ancg,
            "capital_loss": loss, "deductions": ded, "reviewed_reduction_split": split}


def run(partners, ptp=False):
    q = {"tax_year": 2025, "publicly_traded_partnership": ptp, "partners": partners,
         "scope": dict.fromkeys(SCOPE, True), "source_id": "ws-ecti", "reviewed": True}
    return calculate(q, digest(q))


class EctiTests(unittest.TestCase):
    def test_example_1_capital_loss_limited_to_gain(self):
        out = run([partner("A", ordinary="150.00", ancg="50.00", loss="200.00", ded="50.00")])
        row = out["partners"][0]
        self.assertEqual(row["total_ecti"], "100.00")
        self.assertEqual((row["capital_loss_allowed"], row["capital_loss_disallowed"]), ("50.00", "150.00"))
        self.assertEqual(row["ecti"]["ordinary"], "100.00")

    def test_example_2_special_allocations(self):
        out = run([partner("A", ordinary="200.00", ancg="200.00"), partner("B", ordinary="200.00", loss="200.00")])
        self.assertEqual([r["total_ecti"] for r in out["partners"]], ["400.00", "200.00"])
        self.assertEqual(out["partnership_ecti"], "600.00")

    def test_example_3_corporate_partner_no_nol(self):
        out = run([partner("FC", ordinary="100.00", corporate=True)])
        self.assertEqual(out["partners"][0]["ecti"]["ordinary"], "100.00")

    def test_split_ptp_and_undocumented(self):
        two = dict(ordinary="100.00", ancg="300.00", g28="200.00", loss="250.00")
        with self.assertRaisesRegex(WorkpaperError, "reviewed split"):
            run([partner("A", **two)])
        out = run([partner("A", **two, split={"gain_28_rate": "200.00", "unrecaptured_1250": "0.00",
                                             "adjusted_net_capital_gain": "50.00"})])
        self.assertEqual(out["partners"][0]["ecti"], {"ordinary": "100.00", "gain_28_rate": "0.00",
                                                      "unrecaptured_1250": "0.00",
                                                      "adjusted_net_capital_gain": "250.00"})
        # Deductions beyond ordinary income also come off a gain.
        out = run([partner("A", ordinary="100.00", ancg="300.00", ded="150.00")])
        self.assertEqual(out["partners"][0]["ecti"]["adjusted_net_capital_gain"], "250.00")
        # A PTP or an undocumented partner puts everything at the ordinary rate.
        for kw, ptp in (({}, True), ({"documented": False}, False)):
            out = run([partner("A", **dict(two, **kw))], ptp=ptp)
            self.assertEqual(out["partners"][0]["ecti"]["ordinary"], "350.00")
        with self.assertRaises(WorkpaperError):
            run([partner("A", **two, split={"gain_28_rate": "250.00", "unrecaptured_1250": "0.00",
                                           "adjusted_net_capital_gain": "0.00"})])


if __name__ == "__main__":
    unittest.main()
