"""Synthetic tests for validated prior-year rollover (no real client data)."""
import copy
import unittest

from taxora.engagements import build_organizer
from taxora.prior_year_rollover import OPENING_SCHEMA, PRIOR_SCHEMA, RolloverError, organizer_prior_year, roll_forward

CLIENT = "client-synthetic-0001"
YEAR = 2024


def prior():
    return {
        "schema": PRIOR_SCHEMA,
        "client_id": CLIENT,
        "tax_year": YEAR,
        "source": {"return_id": "return-0001", "revision_id": "rev-0001",
                   "source_kind": "taxora-draft", "prepared_by": "synthetic"},
        "carryforwards": [
            {"kind": "capital_loss", "jurisdiction": "US", "origin_year": 2023,
             "key": "", "amount": "1500.00"},
            {"kind": "charitable", "jurisdiction": "US", "origin_year": 2022,
             "key": "cash", "amount": "250"},
        ],
        "dependents": [{"name": "Synthetic Child"}],
        "owners": [{"owner_id": "owner-1", "ownership_pct": "100"}],
        "prior_year_amounts": {"1040": {"11": "50000.00", "16": "6000.5"}},
    }


def run(data=None):
    return roll_forward(prior() if data is None else data, expected_client_id=CLIENT,
                        expected_prior_year=YEAR)


class PriorYearRolloverTests(unittest.TestCase):
    def test_opening_package_is_next_year_and_unposted(self):
        data = prior()
        before = copy.deepcopy(data)
        out = run(data)
        self.assertEqual(data, before)
        self.assertEqual(out["schema"], OPENING_SCHEMA)
        self.assertEqual((out["client_id"], out["prior_tax_year"], out["tax_year"]), (CLIENT, 2024, 2025))
        self.assertEqual(out["source"]["input_digest"], out["source"]["input_digest"].lower())
        self.assertEqual(len(out["source"]["input_digest"]), 64)
        self.assertFalse(out["posted"])
        self.assertTrue(out["review_required"])
        self.assertEqual([c["kind"] for c in out["carryforwards"]], ["capital_loss", "charitable"])
        self.assertEqual([c["amount"] for c in out["carryforwards"]], ["1500.00", "250.00"])
        self.assertEqual(out["prior_year_amounts"], {"1040": {"11": "50000.00", "16": "6000.50"}})
        self.assertEqual(out["dependents"], [{"name": "Synthetic Child"}])

    def test_digest_changes_when_prior_data_changes(self):
        first = run()
        changed = prior()
        changed["prior_year_amounts"]["1040"]["11"] = "50001.00"
        second = run(changed)
        self.assertNotEqual(first["source"]["input_digest"], second["source"]["input_digest"])

    def test_organizer_prior_year_feeds_existing_organizer(self):
        package = run()
        records = organizer_prior_year(package)
        organizer = build_organizer(CLIENT, 2025, prior_year=records)
        ids = [item.item_id for item in organizer.items]
        self.assertIn("carry-capital_loss/US/2023", ids)
        self.assertIn("dep-Synthetic Child", ids)
        self.assertIn("ownership", ids)

    def test_refuses_wrong_identity_and_year(self):
        with self.assertRaises(RolloverError):
            roll_forward(prior(), expected_client_id="client-other", expected_prior_year=YEAR)
        with self.assertRaises(RolloverError):
            roll_forward(prior(), expected_client_id=CLIENT, expected_prior_year=2023)
        for year, client in ((2024, "client-other"), (2023, CLIENT)):
            data = prior()
            data.update(tax_year=year, client_id=client)
            with self.subTest(year=year, client=client), self.assertRaises(RolloverError):
                run(data)

    def test_refuses_malformed_amounts_and_future_origins(self):
        bad_amounts = ["1500.005", "1,500.00", " 1500.00", "1500.00 ", 1500.0, 1500, "-1.00", "", "abc"]
        for value in bad_amounts:
            data = prior()
            data["carryforwards"][0]["amount"] = value
            with self.subTest(value=value), self.assertRaises(RolloverError):
                run(data)
        for value in bad_amounts[:-3]:
            data = prior()
            data["prior_year_amounts"]["1040"]["11"] = value
            with self.subTest(line_value=value), self.assertRaises(RolloverError):
                run(data)
        data = prior()
        data["carryforwards"][0]["origin_year"] = 2025
        with self.assertRaises(RolloverError):
            run(data)

    def test_refuses_duplicates_unknown_keys_and_bad_percentages(self):
        data = prior()
        data["carryforwards"].append(dict(data["carryforwards"][0]))
        with self.assertRaises(RolloverError):
            run(data)
        data = prior()
        data["dependents"].append({"name": "synthetic child"})
        with self.assertRaises(RolloverError):
            run(data)
        data = prior()
        data["owners"][0]["ownership_pct"] = "101"
        with self.assertRaises(RolloverError):
            run(data)
        data = prior()
        data["owners"].append({"owner_id": "owner-2", "ownership_pct": "1"})
        with self.assertRaises(RolloverError):
            run(data)
        data = prior()
        data["future_year_amount"] = "100.00"
        with self.assertRaises(RolloverError):
            run(data)
        data = prior()
        data["source"]["digest"] = "x"
        with self.assertRaises(RolloverError):
            run(data)

    def test_organizer_inputs_must_come_from_valid_package(self):
        package = run()
        tampered = dict(package, posted=True)
        with self.assertRaises(RolloverError):
            organizer_prior_year(tampered)
        with self.assertRaises(RolloverError):
            organizer_prior_year({"schema": OPENING_SCHEMA})


if __name__ == "__main__":
    unittest.main()
