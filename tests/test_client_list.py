"""Headless tests for the client list model (item 14.2)."""
import tempfile
import unittest
from pathlib import Path

from taxora import storage
from taxora.client_list import (
    ClientListModel,
    filter_clients,
    load_clients,
    natural_key,
    sort_clients,
)


def client(number, name, code="C"):
    return {"client_number": number, "display_name": name, "client_code": code}


class NaturalSortTests(unittest.TestCase):
    def test_numbers_sort_by_value_not_text(self):
        records = [client("10", "A"), client("2", "B"), client("1", "C")]
        self.assertEqual([r["client_number"] for r in sort_clients(records, "client_number")],
                         ["1", "2", "10"])

    def test_embedded_numbers_sort_by_value(self):
        records = [client("C-10", "A"), client("C-9", "B"), client("B-99", "C")]
        self.assertEqual([r["client_number"] for r in sort_clients(records, "client_number")],
                         ["B-99", "C-9", "C-10"])

    def test_equal_numeric_value_keeps_input_order(self):
        records = [client("7", "first"), client("007", "second"), client("7", "third")]
        self.assertEqual([r["display_name"] for r in sort_clients(records, "client_number")],
                         ["first", "second", "third"])

    def test_descending_reverses_by_value_and_keeps_ties_in_input_order(self):
        records = [client("2", "a"), client("10", "b"), client("2", "c")]
        self.assertEqual([r["display_name"] for r in sort_clients(records, "client_number", descending=True)],
                         ["b", "a", "c"])

    def test_natural_key_splits_digits_and_text(self):
        self.assertEqual(natural_key("A10b"), natural_key("A10b"))
        self.assertLess(natural_key("A9"), natural_key("A10"))

    def test_sort_by_name_is_case_insensitive(self):
        records = [client("1", "beta"), client("2", "Alpha")]
        self.assertEqual([r["display_name"] for r in sort_clients(records, "display_name")],
                         ["Alpha", "beta"])

    def test_sort_does_not_mutate_input(self):
        records = [client("3", "x"), client("1", "y")]
        sort_clients(records, "client_number")
        self.assertEqual([r["client_number"] for r in records], ["3", "1"])

    def test_unknown_sort_column_is_rejected(self):
        with self.assertRaises(ValueError):
            sort_clients([client("1", "x")], "tax_year")


class FilterTests(unittest.TestCase):
    def setUp(self):
        self.records = [client("1", "Harbor Farms", "HF"),
                        client("2", "Maple Clinic", "MC"),
                        client("3", "harbor Dental", "HD")]

    def test_empty_query_returns_everything(self):
        self.assertEqual(len(filter_clients(self.records, "")), 3)
        self.assertEqual(len(filter_clients(self.records, "   ")), 3)

    def test_name_filter_is_case_insensitive_substring(self):
        self.assertEqual([r["client_number"] for r in filter_clients(self.records, "HARBOR")], ["1", "3"])

    def test_filter_matches_client_number(self):
        self.assertEqual([r["client_number"] for r in filter_clients(self.records, "2")], ["2"])

    def test_filter_matches_client_code(self):
        self.assertEqual([r["client_number"] for r in filter_clients(self.records, "MC")], ["2"])

    def test_no_match_returns_empty_list(self):
        self.assertEqual(filter_clients(self.records, "zzz"), [])


class ClientListModelTests(unittest.TestCase):
    def setUp(self):
        self.model = ClientListModel([
            client("10", "Maple"), client("2", "Harbor"), client("1", "Birch"),
        ])

    def test_default_order_is_client_number_ascending(self):
        self.assertEqual([r["client_number"] for r in self.model.rows()], ["1", "2", "10"])

    def test_choosing_same_column_again_reverses_direction(self):
        self.model.set_sort("client_number")
        self.assertEqual([r["client_number"] for r in self.model.rows()], ["10", "2", "1"])
        self.assertTrue(self.model.descending)

    def test_choosing_new_column_starts_ascending(self):
        self.model.set_sort("display_name")
        self.assertEqual(self.model.sort_column, "display_name")
        self.assertFalse(self.model.descending)
        self.assertEqual([r["display_name"] for r in self.model.rows()], ["Birch", "Harbor", "Maple"])

    def test_client_code_column_is_sortable_like_the_view(self):
        self.model = ClientListModel([client("1", "One", "Z9"), client("2", "Two", "A10")])
        self.model.set_sort("client_code")
        self.assertEqual([r["client_code"] for r in self.model.rows()], ["A10", "Z9"])

    def test_sort_state_survives_filter_changes(self):
        self.model.set_sort("client_number")
        self.model.set_filter("a")
        self.assertEqual((self.model.sort_column, self.model.descending), ("client_number", True))
        self.assertEqual([r["client_number"] for r in self.model.rows()], ["10", "2"])

    def test_filter_then_clear_restores_all_rows(self):
        self.model.set_filter("harbor")
        self.assertEqual(len(self.model.rows()), 1)
        self.model.set_filter("")
        self.assertEqual(len(self.model.rows()), 3)


class LoadClientsTests(unittest.TestCase):
    def test_loads_client_identity_from_store_files(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for number, name in (("10", "Maple"), ("2", "Harbor")):
                path = Path(folder) / f"{number}.taxora"
                with storage.ClientStore.create(path, client_number=number, client_code=f"C{number}",
                                                display_name=name, entity_type="individual"):
                    pass
                paths.append(path)
            records = load_clients(paths)
            model = ClientListModel(records)
            self.assertEqual([r["display_name"] for r in model.rows()], ["Harbor", "Maple"])
            self.assertEqual(records[0]["path"], str(paths[0]))


if __name__ == "__main__":
    unittest.main()
