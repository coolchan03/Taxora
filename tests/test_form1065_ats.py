"""IRS 2025 Form 1065 MeF assurance testing (ATS) scenario 2, Jennings Boats LLC.

Figures come from the IRS test return TY25-F1065-ats-scenario02.pdf (irs.gov/pub/irs-wi). It is IRS
test data, not a real taxpayer. The scenario's own Schedule M-2 does not agree with its Schedule L
and K-1 item L (see KNOWN_ISSUES.md), so this test uses the item L amounts, which do tie to
Schedule L line 21 at year end, and checks that the gates flag the scenario's other mismatches.
"""
import copy
import unittest
from decimal import ROUND_HALF_UP, Decimal

from taxora.form1065_pdf import whole_dollar_k1s
from taxora.form1065_return import build
from taxora.form1065_schedules import SCHEDULE_L_ASSET_LINES, SCHEDULE_L_LIABILITY_LINES
from taxora.individual_payroll import digest
from tests.test_form1065_return import m, return_input

UNITS = {"JS": 30, "DJ": 40, "GS": 30}
DISTRIBUTIONS = {"JS": "360420", "DJ": "480560", "GS": "360420"}
ITEM_L = {"JS": ("741958", "125187", "42300", "824845"), "DJ": ("1189277", "-87834", "1650", "1099793"),
          "GS": ("741958", "125187", "42300", "824845")}
OTHER = [("Legal and Accounting", "26124657.00"), ("Bank Fees", "6022367.00"),
         ("Professional Fees", "10421080.00"), ("Insurance", "9554447.00")]
# Expected figures as printed on the IRS scenario.
BOX_1 = {"JS": 114953351, "DJ": 153271134, "GS": 114953351}


def _period(cash, other, capital):
    assets = dict.fromkeys(SCHEDULE_L_ASSET_LINES, "0")
    assets.update({"1": cash, "6": other})
    lc = dict.fromkeys(SCHEDULE_L_LIABILITY_LINES, "0")
    lc["21"] = capital
    return {"assets": assets, "liabilities_capital": lc}


def scenario2():
    q = return_input(general=True)
    w = q["allocation"]["workpaper"]
    for name in w["ordinary"]:
        w["ordinary"][name] = m(0, "ledger-" + name)
    w["ordinary"]["gross_receipts"] = m(435300387, "ats2-1a")
    w["ordinary"]["other_deductible_expenses"] = m(52122551, "ats2-21")
    w["page1_line23"] = m(383177836, "ats2-23")
    for line in w["schedule_k"]:
        w["schedule_k"][line] = m(0, "ats2-k" + line)
    w["schedule_k"]["1"] = m(383177836, "ats2-k1")
    w["schedule_k"]["19A"] = m(1201400, "ats2-k19a")
    template = w["owners"][0]
    w["owners"] = []
    for owner, units in UNITS.items():
        o = copy.deepcopy(template)
        o.update(owner_id=owner, allocation_units=units, agreement_source_id="ats2-agreement-" + owner)
        w["owners"].append(o)
    w["payments"] = [{"allocation_id": "ats2-" + o, "source_id": "ats2-bank-" + o, "date": "2025-12-31",
                      "owner_id": o, "line": "19A", "amount": a, "reviewed": True}
                     for o, a in DISTRIBUTIONS.items()]
    q["allocation"]["digest"] = digest(w)
    q["header"].update(A="BOAT SALES", B="BOAT SALES", C="441222", D="00-2000002", F="2749483",
                       partners_during_year=list(UNITS))
    q["page1"].update(gross_receipts="435300387.00", salaries="0.00", other_deductions="52122551.00")
    q["other_deductions"] = [{"description": d, "source_reference": f"ats2-21-{i}", "amount": a,
                              "allowable_trade_or_business": True, "reported_elsewhere": False}
                             for i, (d, a) in enumerate(OTHER)]
    for group in q["net_income_analysis"].values():
        for col in group:
            group[col] = "0"
    q["net_income_analysis"]["general"]["individual_active"] = "383177836"
    q["schedule_l"] = {"beginning": _period("431052", "42140", "473192"),
                       "end": _period("523808", "2225675", "2749483")}
    q["schedule_m1"]["net_income_per_books"] = "383177836"
    q["schedule_m2"].update(beginning="2673193", net_income="162540", distributions_cash="86250")
    q["item_l"] = {o: {"beginning": b, "contributions": "0", "current_year_income_loss": i,
                       "other_increase_decrease": "0", "withdrawals_distributions": d, "ending": e}
                   for o, (b, i, d, e) in ITEM_L.items()}
    q.pop("investment_income", None)
    return q


def _rows(print_set):
    return {r.line: r.amount for r in print_set.rows}


class AtsScenario2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = build(scenario2())
        cls.forms = cls.out["forms"]

    def test_page1(self):
        rows = _rows(self.forms["page1"])
        self.assertEqual(rows["1c"], Decimal("435300387.00"))
        self.assertEqual(rows["21"], Decimal("52122551.00"))
        self.assertEqual(rows["22"], Decimal("52122551.00"))
        self.assertEqual(rows["23"], Decimal("383177836.00"))

    def test_schedule_k_analysis_and_m1(self):
        values = self.forms["schedule_k"]["values"]
        self.assertEqual(Decimal(values["1"]), Decimal("383177836"))
        self.assertEqual(Decimal(values["19a"]), Decimal("1201400"))
        self.assertEqual(Decimal(self.forms["analysis"]["line1"]), Decimal("383177836"))
        m1 = self.forms["schedule_m1"]["lines"]
        for line in ("1", "5", "9"):
            self.assertEqual(Decimal(m1[line]), Decimal("383177836"), line)

    def test_k1_boxes(self):
        for owner, s in self.forms["k1s"].items():
            rows = _rows(s)
            # The scenario prints whole dollars; this return keeps cents (see KNOWN_ISSUES.md).
            self.assertEqual(rows["1"].quantize(Decimal("1"), ROUND_HALF_UP), BOX_1[owner], owner)
            self.assertEqual(rows["19A"], Decimal(DISTRIBUTIONS[owner]), owner)
            self.assertEqual(rows["L.ending"], Decimal(ITEM_L[owner][3]), owner)
        total = sum(_rows(s)["1"] for s in self.forms["k1s"].values())
        self.assertEqual(total, Decimal("383177836"))

    def test_whole_dollar_k1s_match_the_scenario(self):
        rounded = whole_dollar_k1s(self.forms["k1s"])
        for owner, k1 in rounded.items():
            self.assertEqual(_rows(k1)["1"], BOX_1[owner], owner)
        self.assertEqual(sum(_rows(k1)["1"] for k1 in rounded.values()), 383177836)
        # The exact K-1s are left as they were.
        self.assertEqual(_rows(self.forms["k1s"]["JS"])["1"], Decimal("114953350.80"))

    def test_gates_flag_the_scenarios_own_mismatches(self):
        items = self.out["open_items"]
        self.assertIn("Schedule M-2 line 1 does not equal Schedule L line 21, column (b).", items)
        self.assertIn("Schedule M-2 line 3 does not equal Schedule M-1 line 9.", items)
        self.assertFalse(self.out["can_file"])


if __name__ == "__main__":
    unittest.main()
