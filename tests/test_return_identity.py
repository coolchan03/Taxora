"""Return identity behavior; storage validity never implies filing support."""
import copy
import importlib
import unittest
from uuid import uuid4


def full_identity(**changes):
    value = {
        "tax_year": 2024, "catalog_version": "synthetic/1",
        "jurisdiction": "US", "primary_form": "1120-S",
        "period_start": "2024-01-01", "period_end": "2024-12-31",
        "period_kind": "calendar", "filing_kind": "original",
        "confirmed": True,
    }
    value.update(changes)
    return value


class ReturnIdentityTests(unittest.TestCase):
    def setUp(self):
        try:
            self.api = importlib.import_module("taxora.return_identity")
        except ModuleNotFoundError as error:
            if error.name != "taxora.return_identity":
                raise
            self.fail("Explicit return identity implementation is missing.")

    def test_unknown_scope_is_not_inferred_from_year_or_form(self):
        value = self.api.normalize_identity({"tax_year": 2024})
        self.assertEqual(value["tax_year"], 2024)
        for key in ("catalog_version", "jurisdiction", "primary_form",
                    "period_start", "period_end", "related_return_id",
                    "related_revision"):
            self.assertIsNone(value[key], key)
        self.assertEqual(value["period_kind"], "unknown")
        self.assertEqual(value["filing_kind"], "unknown")
        self.assertIs(value["confirmed"], False)
        self.assertIn("period_start_unknown", self.api.identity_issues(value))
        self.assertIn("identity_unconfirmed", self.api.identity_issues(value))

    def test_tax_year_boundary_and_exact_integer_type(self):
        self.assertEqual(self.api.normalize_identity({"tax_year": 2010})["tax_year"], 2010)
        for year in (2009, True, 2024.0, "2024", None, 2**63):
            with self.subTest(year=year), self.assertRaises(ValueError):
                self.api.normalize_identity({"tax_year": year})

    def test_explicit_fiscal_period_does_not_rewrite_year_label(self):
        value = self.api.normalize_identity(full_identity(
            tax_year=2024, period_start="2023-07-01",
            period_end="2024-06-30", period_kind="fiscal"))
        self.assertEqual(value["tax_year"], 2024)
        self.assertEqual(value["period_start"], "2023-07-01")
        self.assertEqual(value["period_end"], "2024-06-30")
        self.assertEqual(self.api.identity_issues(value), [])

    def test_dates_are_valid_iso_dates_and_ordered(self):
        for start, end in (("2024-02-30", "2024-12-31"),
                           ("2024-1-01", "2024-12-31"),
                           ("2024-12-31", "2024-01-01"),
                           (20240101, "2024-12-31"),
                           ("2024-01-01T00:00:00", "2024-12-31")):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                self.api.normalize_identity(full_identity(
                    period_kind="other", period_start=start, period_end=end))

    def test_declared_calendar_period_requires_calendar_boundaries(self):
        with self.assertRaises(ValueError):
            self.api.normalize_identity(full_identity(period_start="2024-02-01"))
        with self.assertRaises(ValueError):
            self.api.normalize_identity(full_identity(period_end="2025-12-31"))

    def test_short_period_is_explicit_and_not_guessed(self):
        value = self.api.normalize_identity(full_identity(
            period_start="2024-05-15", period_end="2024-08-31", period_kind="short"))
        self.assertEqual(value["period_kind"], "short")
        self.assertEqual(value["period_start"], "2024-05-15")
        unresolved = self.api.normalize_identity({
            "tax_year": 2024, "period_start": "2024-05-15", "period_end": "2024-08-31"})
        self.assertEqual(unresolved["period_kind"], "unknown")

    def test_confirmation_requires_each_identity_component(self):
        for key in ("catalog_version", "jurisdiction", "primary_form",
                    "period_start", "period_end"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.api.normalize_identity(full_identity(**{key: None}))
        for key in ("period_kind", "filing_kind"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.api.normalize_identity(full_identity(**{key: "unknown"}))
        for flag in (1, 0, "true", None):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                self.api.normalize_identity(full_identity(confirmed=flag))

    def test_amendment_preserves_unanchored_relationship_for_review(self):
        identity = full_identity(filing_kind="amended", confirmed=False,
                                 related_return_id=str(uuid4()))
        value = self.api.normalize_identity(identity)
        self.assertIsNone(value["related_revision"])
        self.assertIn("related_revision_unknown", self.api.identity_issues(value))
        with self.assertRaises(ValueError):
            self.api.normalize_identity({**identity, "confirmed": True})

    def test_confirmed_amendment_requires_explicit_anchor(self):
        target = str(uuid4())
        value = self.api.normalize_identity(full_identity(
            filing_kind="amended", related_return_id=target, related_revision=3))
        self.assertEqual(value["related_return_id"], target)
        self.assertEqual(value["related_revision"], 3)

    def test_original_cannot_silently_become_related_amendment(self):
        with self.assertRaises(ValueError):
            self.api.normalize_identity(full_identity(
                related_return_id=str(uuid4()), related_revision=1))

    def test_invalid_anchor_and_revision_types_are_rejected(self):
        for target, revision in (("not-a-uuid", 1), (None, 1),
                                 (str(uuid4()), True), (str(uuid4()), 0),
                                 (str(uuid4()), 1.0), (str(uuid4()), 2**63)):
            with self.subTest(target=target, revision=revision), self.assertRaises(ValueError):
                self.api.normalize_identity(full_identity(
                    filing_kind="amended", confirmed=False,
                    related_return_id=target, related_revision=revision))

    def test_unknown_keys_and_identifier_whitespace_are_rejected(self):
        with self.assertRaises(ValueError):
            self.api.normalize_identity({**full_identity(), "period_strat": "2024-01-01"})
        for key in ("catalog_version", "jurisdiction", "primary_form"):
            for text in ("", " US", "US ", "US TX", "x\\x00"):
                with self.subTest(key=key, text=text), self.assertRaises(ValueError):
                    self.api.normalize_identity(full_identity(**{key: text}))

    def test_returned_identity_does_not_alias_or_mutate_input(self):
        original = full_identity(confirmed=False)
        before = copy.deepcopy(original)
        result = self.api.normalize_identity(original)
        result["primary_form"] = "1065"
        self.assertEqual(original, before)
        self.assertEqual(self.api.normalize_identity(original)["primary_form"], "1120-S")

    def test_known_relationship_scope_conflicts_remain_visible(self):
        current = self.api.normalize_identity(full_identity(
            filing_kind="amended", confirmed=False,
            related_return_id=str(uuid4()), related_revision=1))
        target = self.api.normalize_identity(full_identity(primary_form="1065"))
        self.assertIn("primary_form", self.api.relationship_mismatches(current, target))
        unknown = self.api.normalize_identity({"tax_year": 2024})
        self.assertEqual(self.api.relationship_mismatches(current, unknown), [])
        other = self.api.normalize_identity(full_identity(tax_year=2023))
        self.assertIn("tax_year", self.api.relationship_mismatches(current, other))


if __name__ == "__main__":
    unittest.main()
