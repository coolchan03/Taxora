"""IRS 2025 Form 1065 MeF assurance testing (ATS) scenarios 2 and 3.

Figures come from the IRS test returns TY25-F1065-ats-scenario02.pdf (Jennings Boats LLC) and
TY25-F1065-ats-scenario03.pdf (Eastland Quarries), irs.gov/pub/irs-wi. They are IRS test data, not
real taxpayers. The scenario's own Schedule M-2 does not agree with its Schedule L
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


# Scenario 3: a mid-year sale of a 45% interest from partner 2 to partner 3 leaves each with half
# of that 45% for the year, so whole-year units of 110/45/45 give the same shares.
UNITS3 = {"P1": 110, "P2": 45, "P3": 45}
PAGE1_3 = dict(gross_receipts="15200800", returns_allowances="115470", cost_of_goods_sold="7000032",
               net_gain_4797="37400", other_income="36522", salaries="550000", repairs="3120512",
               bad_debts="11411", rent="386634", taxes_licenses="262140", interest="38106",
               depreciation_16a="1552633", depreciation_1125a_16b="1552633", depletion="653121",
               retirement="53721", employee_benefits="287416", other_deductions="1459679")
OTHER3 = [("Amortization", "441634"), ("Insurance", "75606"), ("Professional Fees", "583204"),
          ("Miscellaneous", "359235")]
K3 = {"1": 1336480, "5": 14225, "8": 2300, "9a": -2500, "10": -56500, "13A": 3000, "18C": 12000,
      "19A": 1900000}
# K-1 amounts as printed on the scenario.
K1_3 = {"P1": {"1": 735064, "5": 7824, "8": 1265, "9a": -1375, "10": -31075, "13A": 1650, "18C": 6600,
               "14A": 739523, "14C": 739523, "20A": 3521},
        "P2": {"1": 300708, "5": 3201, "10": -12713, "18C": 2700, "20A": 1440},
        "P3": {"1": 300708, "5": 3200, "10": -12712, "18C": 2700, "20A": 1440}}


def scenario3():
    q = return_input(general=True)
    w = q["allocation"]["workpaper"]
    for name in w["ordinary"]:
        w["ordinary"][name] = m(0, "ats3-" + name)
    w["ordinary"].update(gross_receipts=m(15200800, "ats3-1a"), returns_allowances=m(115470, "ats3-1b"),
                         cogs=m(7000032, "ats3-2"), other_ordinary_income=m(73922, "ats3-6-7"),
                         wages=m(550000, "ats3-9"), other_deductible_expenses=m(6272740, "ats3-11-21"))
    w["page1_line23"] = m(1336480, "ats3-23")
    for line in w["schedule_k"]:
        w["schedule_k"][line] = m(K3.get(line, 0), "ats3-k" + line)
    template = w["owners"][0]
    w["owners"] = []
    for owner, units in UNITS3.items():
        o = copy.deepcopy(template)
        o.update(owner_id=owner, allocation_units=units, agreement_source_id="ats3-agreement-" + owner)
        w["owners"].append(o)
    w["payments"] = []
    q["allocation"]["digest"] = digest(w)
    q["header"].update(A="QUARRY", B="STONE", C="212310", D="00-2000003", F="0", H="2", J=True,
                       partners_during_year=list(UNITS3))
    q["page1"].update({k: v + ".00" for k, v in PAGE1_3.items()})
    q["page1"]["form1125a_inputs"] = dict(line1="1372320", line2="1512263", line3="2130412", line4="74212",
                                          line5="3118745", line7="1207920")
    q["page1"]["form4797_inputs"] = dict(part1=[dict(proceeds="162372", cost="260000", depreciation="37128")],
                                         line6="4000", line13="37400")
    q["page1"]["other_income_inputs"] = dict(items=[dict(
        description="Miscellaneous", income_type="Miscellaneous", source_reference="ats3-7", amount="36522",
        trade_or_business=True, included_lines_1_to_6=False)])
    q["other_deductions"] = [{"description": d, "source_reference": f"ats3-21-{i}", "amount": a,
                              "allowable_trade_or_business": True, "reported_elsewhere": False}
                             for i, (d, a) in enumerate(OTHER3)]
    for group in q["net_income_analysis"].values():
        for col in group:
            group[col] = "0"
    q["net_income_analysis"]["general"]["individual_active"] = "710053"
    q["net_income_analysis"]["limited"]["individual_active"] = "580952"
    zero = {"A": "0", "B": "0", "C": "0"}
    q["self_employment"] = {"entered_by": "preparer", "partners": {
        "P1": {"A": "739523", "B": "0", "C": "739523"}, "P2": dict(zero), "P3": dict(zero)}}
    q["investment_income"] = {"entered_by": "preparer", "partners": {
        o: {"20A": str(K1_3[o]["20A"]), "20B": "0"} for o in UNITS3}}
    q["amt_depreciation"] = {"entered_by": "preparer", "partners": {
        o: {"17A": v} for o, v in (("P1", "-109684"), ("P2", "-44871"), ("P3", "-44871"))}}
    q["amt_items"] = {"entered_by": "preparer", "other_items_type": "Other AMT items", "partners": {
        o: {"17B": b, "17C": c, "17D": "0", "17E": "0", "17F": f}
        for o, b, c, f in (("P1", "-8592", "340881", "-12156"), ("P2", "-3515", "139451", "-4973"),
                           ("P3", "-3515", "139451", "-4972"))}}
    for key in ("schedule_l", "schedule_m1", "schedule_m2", "item_l"):
        q.pop(key)  # the scenario files Schedule M-3, which this path does not cover
    return q


class AtsScenario3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = build(scenario3())
        cls.forms = cls.out["forms"]

    def test_page1(self):
        rows = _rows(self.forms["page1"])
        for line, value in {"1c": 15085330, "2": 7000032, "3": 8085298, "6": 37400, "7": 36522,
                            "8": 8159220, "16c": 0, "21": 1459679, "22": 6822740, "23": 1336480}.items():
            self.assertEqual(rows[line], value, line)

    def test_schedule_k_and_analysis(self):
        values = self.forms["schedule_k"]["values"]
        for line, value in {"1": 1336480, "5": 14225, "8": 2300, "9a": -2500, "10": -56500, "13a": 3000,
                            "14a": 739523, "14c": 739523, "17a": -199426, "17b": -15622, "17c": 619783,
                            "17f": -22101, "18c": 12000, "19a": 1900000, "20a": 6401}.items():
            self.assertEqual(Decimal(values[line]), value, line)
        self.assertEqual(Decimal(self.forms["analysis"]["line1"]), 1291005)

    def test_whole_dollar_k1s(self):
        rounded = {o: _rows(k1) for o, k1 in whole_dollar_k1s(self.forms["k1s"]).items()}
        for owner, boxes in K1_3.items():
            for box, value in boxes.items():
                # Partners 2 and 3 tie on box 10 (-12,712.50 each); the scenario gives partner 3
                # the extra dollar, this path gives it to partner 2. Each is within a dollar.
                self.assertLessEqual(abs(rounded[owner][box] - value), 1 if box == "10" else 0, (owner, box))
        for box in ("1", "5", "10"):
            self.assertEqual(sum(rounded[o][box] for o in UNITS3), K3[box], box)


if __name__ == "__main__":
    unittest.main()
