"""Synthetic 2026 return calculations and print translations."""
from decimal import Decimal
import unittest
from taxora.form1040_from_data import form1040_from_data
from taxora.form1040_print_2026 import form1040_lines, _page_values
from taxora.print_set import PrintSetError
from taxora.individual_regular_tax import qbi_workpaper


def gift(value, key="g1", **change):
    return dict({"id": key, "amount": value, "category":"eligible_cash_170p",
                 "reviewed": True, "year":2026}, **change)


def trade(value, active=True, **kw):
    return dict(qbi=value, materially_participates=active, **kw)


def run_case(*trades, wages="50000", status="single", gifts=None, addon="0", year=2026,
             itemize=False, more=None):
    lines = dict.fromkeys("2b 3a 3b 4b 5b 6b 25d 26 30".split(), "0")
    lines.update({"1z": wages, "12e":"32200" if status=="mfj" else "16100", "13b":addon})
    qbi = {"trades": list(trades), **(more or {})} if trades or more else None
    return form1040_from_data(filing_status=status, lines=lines, tax_year=year,
                              itemized=itemize, schedule_a_line7="0" if itemize else None,
                              qbi=qbi, nonitemizer_gifts=gifts, amt={"schedule1a_line43":"0"} if addon!="0" else None)


class FederalExtensions(unittest.TestCase):
    def test_a_loss_carried_over_lowers_active_income_for_the_400_minimum(self):
        # 2026 Instructions for Form 8995, line 16: the carryforward from an active business counts in the $1,000 test.
        def qbi(value, **more):
            return run_case(trade(value), more=more)["trace"]["qbi"]
        gone = qbi("1500", qbi_loss_carryforward="5000", qbi_loss_carryforward_active="5000")
        self.assertEqual((gone["line_candidates"]["16"], gone["deduction"]), ("0.00", "0.00"))
        passive = qbi("1500", qbi_loss_carryforward="5000", qbi_loss_carryforward_active="0")
        self.assertEqual(passive["deduction"], "400.00")
        unsaid = qbi("1500", qbi_loss_carryforward="5000")
        self.assertTrue(unsaid["minimum_2026"]["needs_review"])
        self.assertEqual(qbi("1500", qbi_loss_carryforward="500")["deduction"], "400.00")   # 1,000 either way
        self.assertEqual(qbi("900", qbi_loss_carryforward="500")["line_candidates"]["16"], "0.00")
        for more in ({"qbi_loss_carryforward": "5", "qbi_loss_carryforward_active": "6"},):
            with self.assertRaisesRegex(Exception, "more than the whole"):
                qbi("1500", **more)

    def test_nonitemizer_return_and_print(self):
        r = run_case(trade("1000"), gifts=[gift("610"), gift("500","g2")], addon="100")
        data = r["form1040"]
        printed = form1040_lines(data,{})
        self.assertEqual([printed[k] for k in ("12e","12f","13a","13b","14","15")],
                         ["16100.00","1000.00","100.00","400.00","17600.00","32400.00"])
        self.assertEqual(_page_values("1040",printed)[2,"12f"],"1000.00")
        self.assertEqual(r["trace"]["qbi"]["line_candidates"]["11"],"32800.00")
        self.assertFalse(r["can_file"] or r["can_efile"])
        with self.assertRaises(PrintSetError):
            form1040_lines({**data,"12f":"250"},{})
        self.assertLess(Decimal(data["16"]),Decimal(run_case(trade("1000"),addon="100")["form1040"]["16"]))

    def test_caps(self):
        for status in ("single","mfs","qss","hoh","mfj"):
            with self.subTest(status=status):
                self.assertEqual(run_case(status=status,gifts=[gift("3000")])["form1040"]["12f"],
                                 "2000.00" if status=="mfj" else "1000.00")

    def test_no_duplicate_or_ineligible_gifts(self):
        for gifts in ([gift("100"),gift("400")], [gift("-1")], [gift("1",year=2025)],
                      [gift("200",category="donor_advised")], [gift("2",reviewed=False)],
                      [gift("2",category="property")], [gift("1",category="carryover")]):
            with self.assertRaises(ValueError):
                run_case(gifts=gifts)
        for options in ({"itemize":True},{"year":2025},{"wages":"100"}):
            with self.assertRaises(ValueError):
                run_case(gifts=[gift("300")],**options)

    def test_material_participation(self):
        for value,active,expected in (("999.99",True,"199.99"),("1000",True,"400.00"),
                                      ("1000",False,"200.00"),("2500",True,"500.00")):
            r = run_case(trade(value,active))
            self.assertEqual(r["form1040"]["13a"],expected)
            self.assertEqual(r["trace"]["qbi"]["line_candidates"]["17"],expected)
        with self.assertRaises(ValueError):
            run_case(trade("1000","no"))

    def test_signed_aggregation(self):
        for loss,expected in (("-200","400.00"),("-201","199.80")):
            self.assertEqual(run_case(trade("1200"),trade(loss))["form1040"]["13a"],expected)
        r = run_case(trade("950"),trade("100",False))
        self.assertEqual(r["form1040"]["13a"],"210.00")
        self.assertEqual(run_case(more={"reit_ptp":"1000"})["form1040"]["13a"],"200.00")

    def test_advanced_and_carryovers(self):
        r = run_case(trade("1500"),wages="350000",more={"reit_ptp":"-100"})
        q = r["trace"]["qbi"]
        self.assertEqual(q["form"],"8995-A")
        self.assertEqual([q["lines"][k] for k in ("39","40","41","42")],
                         ["0.00","400.00","400.00","-100.00"])
        self.assertEqual(r["form1040"]["13a"],"400.00")
        self.assertEqual(run_case(trade("1500",sstb=True),wages="350000")["form1040"]["13a"],"0.00")

    def test_simplified_loss(self):
        r = run_case(trade("-500"),more={"reit_ptp":"-10"})
        q = r["trace"]["qbi"]
        self.assertEqual(q["line_candidates"]["18"],"-500.00")
        self.assertEqual(q["line_candidates"]["19"],"-10.00")
        self.assertEqual(q["next_year_candidate"]["business_loss"],"500.00")

    def test_legacy_year(self):
        q=qbi_workpaper(1000000,0,0,100000,0,0,0,"single",True,year=2025)
        self.assertEqual(q["deduction"],"200.00")
        self.assertNotIn("minimum_2026",q)
        self.assertNotIn("18",q["line_candidates"])

    def test_unreviewed(self):
        r=run_case({"qbi":"1200"})
        self.assertIn("participation",r["calculation_blockers"][0])
        self.assertIsNone(r["trace"]["qbi"]["minimum_2026"]["minimum"])

    def test_zero_patron_does_not_select_advanced(self):
        r=run_case(trade("1500",patron_w2="0.00",patron_qbi="0"))
        self.assertEqual(r["trace"]["qbi"]["form"],"8995")

    def test_deduction_changes_route(self):
        t=trade("1000",w2="2000")
        self.assertEqual(run_case(t,wages="218000")["trace"]["qbi"]["form"],"8995-A")
        self.assertEqual(run_case(t,wages="218000",gifts=[gift("150")])["trace"]["qbi"]["form"],"8995")


class ScheduleAExtensions(unittest.TestCase):
    def work(self, agi, gifts, status="single"):
        from test_individual_schedule_a import fixture, expense, run
        a,p=fixture(agi=str(agi),status=status,expenses=[expense("cash_charity60",str(gifts))])
        a["tax_year"],p["tax_year"]=2026,2025
        return run((a,p))

    def test_floor(self):
        for gifts,allowed in ((499,0),(500,0),(501,1),(60000,59500)):
            r=self.work(100000,gifts)
            self.assertEqual(Decimal(r["line_candidates"]["15"]),allowed)
            self.assertEqual(r["charity"]["floor_added_to_current_excess"],"0.00")
        r=self.work(100000,61000)
        self.assertEqual(r["charity"]["next_year_if_itemized_unreviewed"][0]["amount"],"1500.00")
        self.assertEqual(r["line_candidates"]["18"],"59500.00")

    def test_qbi_before_section_68(self):
        s=self.work(650000,23250)
        self.assertIsNone(s["return_line_candidate_if_itemized"])
        lines=dict.fromkeys("2b 3a 3b 4b 5b 6b 25d 26 30 13b".split(),"0")
        lines["1z"]="650000"
        r=form1040_from_data(filing_status="single",tax_year=2026,itemized=True,
                            lines=lines,schedule_a=s,qbi={"trades":[trade("10000",w2="10000")]})
        self.assertEqual(r["trace"]["qbi"]["lines"]["33"],"630000.00")
        self.assertEqual(r["trace"]["section_68"]["base"],"7400.00")
        self.assertEqual(r["trace"]["section_68"]["reduction"],"400.00")
        self.assertEqual(r["trace"]["section_68"]["draft_reduction"],"399.60")
        self.assertTrue(r["calculation_blockers"])
        self.assertEqual(r["form1040"]["12e"],"19600.00")
        self.assertEqual(r["form1040"]["15"],"628400.00")
        self.assertNotIn("18",s["line_candidates"])
        for wrong in ({**s,"agi":"600000"},{**s,"filing_status":"hoh"},{**s,"before_section_68":"1"}):
            with self.assertRaises(ValueError):
                form1040_from_data(filing_status="single",tax_year=2026,itemized=True,lines=lines,schedule_a=wrong)

    def test_threshold_and_maximum(self):
        from taxora.deductions_2026 import itemized_limit
        for status,limit in (("single",640600),("hoh",640600),("mfj",768700),("mfs",384350),("qss",768700)):
            r=itemized_limit(status,limit*100,370000,0,0)
            self.assertEqual(r["18"],"3700.00")
            self.assertEqual(itemized_limit(status,(limit+5000)*100,370000,0,0)["18"],"3500.00")
