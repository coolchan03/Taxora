"""Entry-grid remaining-gap tests: estate/trust K-1 passive losses and unsupported state/local destinations."""
import tempfile
import unittest

from taxora.workspace import Workspace


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ws = Workspace(self.tmp.name)
        self.path = self.ws.create_client(number="1", code="S", name="Pat Sample", entity="1040")
        self.ws.open_client(self.path)
        self.addCleanup(self.ws.close)
        self.ws.set_value("1040", "1040:p1:cb8", "X")  # single
        self.ws.set_value("1040", "1040:p1:11a", "100000")

    def value(self, form, line):
        return self.ws.values(form).get(self.ws._grid_field(form, line), "")

    def notes(self, result, key, kind):
        return [n for n in result.notes[key] if n.kind == kind]


class EstateTrustK1PassiveLoss(Case):
    def test_passive_trust_loss_is_limited_by_passive_income_and_suspended(self):
        r = self.ws.set_grid("k1t", [
            {"payer": "Trust Income", "ein": "11-1111111", "treat": "Passive", "6": "10000"},
            {"payer": "Trust Loss", "ein": "22-2222222", "treat": "Passive", "6": "-30000"},
        ])
        # Line 35 is passive income from Schedule K-1s; line 36 is the allowed passive loss;
        # line 37 combines them.  Form 8582 limits the loss to the 10,000 of passive income.
        self.assertEqual(self.value("1040se", "35"), "10000.00")
        self.assertEqual(self.value("1040se", "36"), "-10000.00")
        self.assertEqual(self.value("1040se", "37"), "")  # zero totals are not routed
        self.assertEqual(self.value("1040s1", "5"), "")
        limit = r.limitations["form8582"]
        self.assertEqual(limit["activities"][0]["allowed"], "10000.00")
        self.assertEqual(limit["activities"][0]["suspended"], "20000.00")
        self.assertTrue(any("Form 8582 limited" in n.text for n in self.notes(r, "k1t", "check")))

    def test_manual_allowed_amount_for_a_trust_loss_without_limit_facts(self):
        self.ws.set_value("1040", "1040:p1:11a", "")
        r = self.ws.set_grid("k1t", [{"payer": "Trust", "treat": "Passive", "7": "-900", "allowed": "400"}])
        self.assertEqual(self.value("1040se", "36"), "-400.00")
        self.assertEqual(self.value("1040s1", "5"), "-400.00")
        self.assertNotIn("form8582", r.limitations)

    def test_trust_loss_without_allowed_amount_still_waits(self):
        self.ws.set_value("1040", "1040:p1:11a", "")
        r = self.ws.set_grid("k1t", [{"payer": "Trust", "treat": "Passive", "7": "-900"}])
        self.assertEqual(self.value("1040s1", "5"), "")
        self.assertTrue(any("loss of 900.00" in n.text for n in self.notes(r, "k1t", "check")))

    def test_nonpassive_trust_loss_goes_to_line_36_with_other_income_on_line_35(self):
        self.ws.set_grid("k1t", [{"payer": "Trust", "treat": "Nonpassive", "5": "50", "6": "-60", "allowed": "40"}])
        self.assertEqual(self.value("1040se", "35"), "50.00")
        self.assertEqual(self.value("1040se", "36"), "-40.00")
        self.assertEqual(self.value("1040se", "37"), "10.00")


class UnsupportedStateLocalDestinations(Case):
    def test_unsupported_state_destination_is_listed_and_kept_in_totals(self):
        r = self.ws.set_grid("w2", [{
            "employer": "A", "ein": "11-1111111", "1": "100", "2": "5",
            "states": [{"state": "NY", "wages": "100", "tax": "7", "return": "NY IT-203"}],
        }])
        check = self.notes(r, "w2", "check")
        self.assertTrue(any("NY IT-203" in n.text and "not a supported state withholding destination" in n.text
                            for n in check))
        self.assertEqual(r.state_wages["entries"], {})
        self.assertEqual(r.state_wages["by_state"]["NY"]["box17"], "7.00")
        self.assertEqual(r.state_wages["unsupported"], [{
            "row": 1, "box15": "NY", "kind": "state", "destination": "NY IT-203",
            "locality": None, "amount": "7.00"}])

    def test_unsupported_local_withholding_is_listed_and_kept_in_totals(self):
        r = self.ws.set_grid("w2", [{
            "employer": "A", "ein": "11-1111111", "1": "100", "2": "5",
            "states": [{"state": "OH", "wages": "100", "tax": "7", "local_wages": "100",
                        "local_tax": "3", "locality": "Columbus", "return": "OH IT 1040"}],
        }])
        check = self.notes(r, "w2", "check")
        self.assertTrue(any("Columbus" in n.text and "not a supported local withholding destination" in n.text
                            for n in check))
        # The state withholding still links; only the local amount stays manual.
        self.assertEqual(r.state_wages["entries"], {"OH IT 1040": {"withholding": "7.00"}})
        self.assertEqual(r.state_wages["by_state"]["OH"]["box19"], "3.00")
        self.assertEqual(r.state_wages["unsupported"], [{
            "row": 1, "box15": "OH", "kind": "local", "destination": "OH IT 1040",
            "locality": "Columbus", "amount": "3.00"}])


if __name__ == "__main__":
    unittest.main()
