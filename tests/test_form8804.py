"""Form 8804 / 8805 section 1446 tax (synthetic)."""
import unittest

from taxora.form8804 import calculate
from taxora.individual_payroll import WorkpaperError, digest

ZERO = {"ordinary": "0", "gain_28_rate": "0", "unrecaptured_1250": "0", "adjusted_net_capital_gain": "0"}


def partner(pid, corporate, **ecti):
    return {"partner_id": pid, "corporate": corporate, "ecti": dict(ZERO, **ecti),
            "state_local_reduction": dict(ZERO), "certified_reduction": dict(ZERO)}


def q(partners, ptp=False, **kw):
    x = {"tax_year": 2025, "publicly_traded_partnership": ptp, "partners": partners,
         "payments": {k: "0" for k in ("6a", "6b", "6c", "6d", "6e", "6f", "6g")}, "schedule_a_penalty": "0",
         "allocated_to_partners": "0", "source_id": "src-8804", "reviewed": True}
    x.update(kw)
    return x


def run(x):
    return calculate(x, digest(x))


class Form8804(unittest.TestCase):
    def test_rates_by_partner_and_income_type(self):
        p2 = partner("NC", False, ordinary="10000.00", gain_28_rate="1000.00", unrecaptured_1250="2000.00",
                     adjusted_net_capital_gain="5000.00")
        p2["certified_reduction"] = dict(ZERO, ordinary="1000.00")
        m = run(q([partner("CORP", True, ordinary="50000.00", adjusted_net_capital_gain="10000.00"), p2],
                  payments={"6a": "20000.00", "6b": "0", "6c": "0", "6d": "0", "6e": "0", "6f": "0", "6g": "0"}))
        L = m["lines"]
        self.assertEqual((L["4a"], L["4d"], L["5a"]), ("60000.00", "60000.00", "12600.00"))
        self.assertEqual((L["4e"], L["4g"], L["4h"], L["5b"]), ("10000.00", "-1000.00", "9000.00", "3330.00"))
        self.assertEqual((L["5c"], L["5d"], L["5e"]), ("280.00", "500.00", "1000.00"))
        self.assertEqual(L["5f"], "17710.00")
        self.assertEqual((L["7"], L["9"], L["10"], L["11"]), ("20000.00", "17710.00", "0.00", "2290.00"))
        self.assertEqual([p["line_10"] for p in m["forms_8805"]], ["12600.00", "5110.00"])
        self.assertEqual(m["review"][-1][:28], "Attach the Forms 8804-C reli")

    def test_ptp_uses_37_percent_without_preferential_rates(self):
        m = run(q([partner("NC", False, ordinary="100.00", adjusted_net_capital_gain="100.00")], ptp=True))
        self.assertEqual((m["lines"]["4e"], m["lines"]["5b"], m["lines"]["5e"]), ("200.00", "74.00", "0.00"))

    def test_rounding_difference_reported_and_refusals(self):
        m = run(q([partner("A", False, ordinary="0.04"), partner("B", False, ordinary="0.04")]))
        self.assertEqual(m["lines"]["5b"], "0.03")  # 0.08 x 37% = 0.0296
        self.assertEqual([p["line_10"] for p in m["forms_8805"]], ["0.01", "0.01"])  # 0.0148 each
        self.assertTrue(any("rounding" in r for r in m["review"]))
        bad = partner("A", False, ordinary="100.00")
        bad["state_local_reduction"] = dict(ZERO, ordinary="101.00")
        for x in (q([bad]), q([]), q([partner("A", False), partner("A", True)]),
                  q([partner("A", False, ordinary="10.00")], allocated_to_partners="1.00")):
            with self.assertRaises(WorkpaperError):
                run(x)




class Form8804Line14(unittest.TestCase):
    def test_counts_refund_and_credit_forward(self):
        # 10,000.00 corporate ECTI x 21% = 2,100.00; paid 3,000.00; 100.00 to partners; 800.00 net
        x = q([partner("CORP", True, ordinary="10000.00")], allocated_to_partners="100.00",
              payments={"6a": "3000.00", "6b": "0", "6c": "0", "6d": "0", "6e": "0", "6f": "0", "6g": "0"},
              refund="300.00")
        m = run(x)
        L = m["lines"]
        self.assertEqual((L["13"], L["14a"], L["15"]), ("800.00", "300.00", "500.00"))
        self.assertEqual(m["part3_line3"], {"3a": 1, "3b": 1})
        x["refund"] = "800.01"
        with self.assertRaises(ValueError):
            run(x)



if __name__ == "__main__":
    unittest.main()
