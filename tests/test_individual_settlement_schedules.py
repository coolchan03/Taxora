"""Schedule C and Schedule SE joined into the 2025 1040 settlement route (digest-bound).

Same wiring as taxora/form1040_from_data.py: Schedule C line 31 is Schedule SE line 2; the
Schedule SE result supplies Schedule 2 line 4 (line 12) and Schedule 1 line 15 (line 13);
Schedule C line 31 is Schedule 1 line 3. The payroll workpaper takes the SE tax and Form 8959
SE income from the result, and its own activity rows for that person are refused (double entry).

Hand check, Case 1 (single, W-2 Social Security wages 50,000, Schedule C line 31 8,550.00):
Schedule SE line 4a = 7,895.93; line 10 = 979.10; line 11 = 228.98; line 12 = 1,208.08;
line 13 = 604.04. The joined route must reproduce the activity-row route to the cent.
"""
import unittest

from taxora.individual_payroll import WorkpaperError, calculate as payroll, digest
from taxora.individual_settlement import calculate
from taxora.individual_workpapers import run, SCHEMA
from taxora.schedule_c import schedule_c
from taxora.schedule_se import schedule_se

from test_individual_payroll import req, w, a
from test_individual_settlement import fixture, pins


def se_for(line2="8550.00", line8a="50000.00"):
    return schedule_se(line_1a="0", line_1b="0", line_2=line2, line_5a="0", line_8a=line8a,
                       line_8b="0", line_8c="0", optional_method=False, year=2025)


def sc_for(line31="8550.00"):
    # Schedule C with net profit line 31 = line 7 less line 28 (gross 10,000 less 1,450 is 8,550).
    return schedule_c(gross_receipts="10000.00", returns="0.00", other_income="0.00", cogs="0.00",
                      expenses={"8": "500.00", "18": "200.00"}, line27a="0.00",
                      other_expenses=[("Bank fees", "750.00")], home_office="0.00")


WS = [w("w2", "p1", "e1", "50000.00", "50000.00")]


def activity_path():
    return fixture(p=req(ws=WS, aa=[a("act", "p1", "8550.00")]))


def joined_path():
    c, inv, _ = activity_path()
    p = req(ws=WS, aa=[])  # payroll sources carry no SE activity rows for the joined person
    return c, inv, p


class JoinedScheduleSettlement(unittest.TestCase):
    def test_joined_route_matches_the_activity_route_to_the_cent(self):
        c, inv, p_act = activity_path()
        base = calculate(c, inv, p_act, pins((c, inv, p_act)))
        c2, inv2, p = joined_path()
        sc, se = sc_for(), se_for()
        self.assertEqual(sc["line31"], "8550.00")
        r = calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_c=sc, schedule_se=se, se_owner="p1")
        self.assertEqual(r["line_candidates"], base["line_candidates"])
        self.assertEqual(r["employment_tax"], base["employment_tax"])
        self.assertEqual(r["employment_tax"]["schedule2.4"], "1208.08")
        self.assertEqual(r["employment_tax"]["schedule1.15"], "604.04")
        self.assertEqual(r["joined_schedules"]["schedule1"], {"3": "8550.00", "15": "604.04"})
        self.assertEqual(r["joined_schedules"]["schedule2"], {"4": "1208.08"})
        self.assertEqual(r["line_candidates"]["23"], "1208.08")
        self.assertFalse(r["can_file"])

    def test_schedule_se_without_schedule_c_still_joins_schedule_2_and_1_line_15(self):
        c2, inv2, p = joined_path()
        r = calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_se=se_for(), se_owner="p1")
        self.assertEqual(r["joined_schedules"]["schedule1"], {"15": "604.04"})
        self.assertEqual(r["joined_schedules"]["schedule2"], {"4": "1208.08"})
        self.assertEqual(r["employment_tax"]["schedule2.4"], "1208.08")

    def test_unjoined_route_is_unchanged_and_reports_no_joined_schedules(self):
        c, inv, p = activity_path()
        r = calculate(c, inv, p, pins((c, inv, p)))
        self.assertIsNone(r["joined_schedules"])
        self.assertEqual(r["employment_tax"]["schedule2.4"], "1208.08")

    def test_double_entry_is_refused(self):
        c, inv, _ = activity_path()
        p = req(ws=WS, aa=[a("act", "p1", "8550.00")])  # activity rows plus a Schedule SE result
        with self.assertRaisesRegex(WorkpaperError, "Double entry"):
            calculate(c, inv, p, pins((c, inv, p)), schedule_c=sc_for(), schedule_se=se_for(), se_owner="p1")

    def test_schedule_c_line_31_must_equal_schedule_se_line_2(self):
        c2, inv2, p = joined_path()
        with self.assertRaisesRegex(WorkpaperError, "must equal Schedule C line 31"):
            calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_c=sc_for(), schedule_se=se_for("9000.00"),
                      se_owner="p1")

    def test_schedule_se_line_8a_must_equal_w2_social_security_wages(self):
        c2, inv2, p = joined_path()
        with self.assertRaisesRegex(WorkpaperError, "line 8a"):
            calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_se=se_for(line8a="40000.00"), se_owner="p1")

    def test_schedule_c_needs_schedule_se_and_an_owner(self):
        c2, inv2, p = joined_path()
        with self.assertRaisesRegex(WorkpaperError, "supplied together"):
            calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_c=sc_for())
        with self.assertRaisesRegex(WorkpaperError, "supplied together"):
            calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_se=se_for())

    def test_wrong_inputs_are_refused(self):
        c2, inv2, p = joined_path()
        with self.assertRaisesRegex(WorkpaperError, "Schedule SE input"):
            calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_se={"form": "Schedule C"}, se_owner="p1")
        with self.assertRaisesRegex(WorkpaperError, "Schedule C input"):
            calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_c="x",
                      schedule_se=se_for(), se_owner="p1")
        with self.assertRaisesRegex(WorkpaperError, "unknown return person"):
            calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_se=se_for(), se_owner="nobody")

    def test_schedule_se_below_threshold_produces_no_tax(self):
        # Payroll level: Schedule SE line 4c under $400 means no SE tax and no Schedule 1 line 15.
        _, _, p = joined_path()
        pay = payroll(p, digest(p), {"p1": se_for(line2="300.00", line8a="50000.00")})["return_line_candidates"]
        self.assertEqual((pay["schedule2.4"], pay["schedule1.15"]), ("0.00", "0.00"))
        # Settlement level: the reviewed line 23 control (from the 8,550 case) must still match.
        c2, inv2, p = joined_path()
        with self.assertRaisesRegex(WorkpaperError, "Independent 1040 totals"):
            calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_se=se_for(line2="300.00", line8a="50000.00"),
                      se_owner="p1")


class DispatcherSettlementWithSchedules(unittest.TestCase):
    def envelope(self, sc, se, trusted_sc=None, trusted_se=None):
        c2, inv2, p = joined_path()
        records = {"current": c2, "inventory": inv2, "payroll": p, "schedule_c": sc,
                   "schedule_se": {"owner_id": "p1", "result": se}}
        trusted = {**pins((c2, inv2, p)), "schedule_c": trusted_sc or digest(sc),
                   "schedule_se": trusted_se or digest(records["schedule_se"])}
        return {"schema": SCHEMA, "tax_year": 2025, "workpaper": "settlement-with-schedules",
                "records": records, "trusted": trusted}

    def test_dispatcher_matches_the_direct_route(self):
        sc, se = sc_for(), se_for()
        out = run(self.envelope(sc, se))
        c2, inv2, p = joined_path()
        direct = calculate(c2, inv2, p, pins((c2, inv2, p)), schedule_c=sc, schedule_se=se, se_owner="p1")
        self.assertEqual(out["line_candidates"], direct["line_candidates"])
        self.assertEqual(out["joined_schedules"], direct["joined_schedules"])
        self.assertFalse(out["can_file"])

    def test_dispatcher_refuses_a_stale_schedule_digest(self):
        sc, se = sc_for(), se_for()
        with self.assertRaisesRegex(WorkpaperError, "digest mismatch"):
            run(self.envelope(sc, se, trusted_sc="0" * 64))

    def test_dispatcher_keeps_the_schedule_key_inventory_exact(self):
        q = self.envelope(sc_for(), se_for())
        del q["records"]["schedule_c"]
        with self.assertRaises(WorkpaperError):
            run(q)


if __name__ == "__main__":
    unittest.main()
