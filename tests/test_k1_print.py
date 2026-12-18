"""Per-partner Schedule K-1 (Form 1065) print instances from an allocation workpaper (synthetic data, hand-checked)."""
import os
import tempfile
import unittest
from pathlib import Path

from taxora.k1_print import k1_instance, k1_instances
from taxora.workspace import Workspace

FM = Path(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm"))


def result():
    return {"schema": "taxora/partnership-allocation-workpaper/1", "owners": {
        "P1": {"box_candidates": {"1": "6000.00", "4a": "1000.00", "4b": "500.00", "4c": "1500.00", "13A": "200.00", "13B": "50.00", "19A": "300.00"}},
        "P2": {"box_candidates": {"1": "4000.00"}}}}


class K1PrintTests(unittest.TestCase):
    def test_plain_and_coded_boxes_land_on_their_rows(self):
        a, b = k1_instances(result())
        self.assertEqual(a[(1, "1")], "6000.00")
        self.assertEqual(a[(1, "4c")], "1500.00")
        self.assertEqual((a[(1, "13.1.code")], a[(1, "13.1.amount")]), ("A", "200.00"))
        self.assertEqual((a[(1, "13.2.code")], a[(1, "13.2.amount")]), ("B", "50.00"))
        self.assertEqual((a[(1, "19.1.code")], a[(1, "19.1.amount")]), ("A", "300.00"))
        self.assertEqual(b, {(1, "1"): "4000.00"})

    def test_partner_choice_headers_and_item_l(self):
        (only,) = k1_instances(result(), ["P2"], {"P2": {"E": "000-00-0001", "F": "Pat Example", "final": True}},
                               {"P2": {"beginning": "1000.00", "contributions": "0.00", "current_year_income_loss": "4000.00",
                                       "other_increase_decrease": "0.00", "withdrawals_distributions": "500.00", "ending": "4500.00"}})
        self.assertEqual(only[(1, "E")], "000-00-0001")
        self.assertEqual(only[(1, "final")], "X")
        self.assertEqual(only[(1, "L.ending")], "4500.00")
        self.assertEqual(only[(1, "L.contributed")], "0.00")

    def test_refusals(self):
        with self.assertRaises(ValueError):
            k1_instances({"schema": "other", "owners": {}})
        with self.assertRaises(ValueError):
            k1_instances(result(), ["nobody"])
        with self.assertRaises(ValueError):
            k1_instances(result(), ["P2"], {"P2": {"1": "999.00"}})          # an amount cannot come through a header
        with self.assertRaises(ValueError):
            k1_instances(result(), ["P2"], {"P2": {"final": "yes"}})
        with self.assertRaises(ValueError):                                 # box 13 holds three code rows
            k1_instance({"13A": "1.00", "13B": "1.00", "13C": "1.00", "13D": "1.00"})
        with self.assertRaises(ValueError):                                 # Item L must reconcile
            k1_instance({"1": "1.00"}, item_l={"beginning": "0.00", "contributions": "0.00", "current_year_income_loss": "1.00",
                                               "other_increase_decrease": "0.00", "withdrawals_distributions": "0.00", "ending": "9.00"})

    def test_workspace_stores_one_instance_per_partner(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w = Workspace(tmp.name, preparer="AB", backup_key=bytes(range(32)))
        self.addCleanup(w.close)
        path = w.create_client(number="2001", code="EXPART", name="Example Partnership", entity="1065")
        w.open_client(path)
        with self.assertRaises(ValueError):
            w.set_k1_from_allocation(result(), reviewed=False)
        self.assertEqual(w.set_k1_from_allocation(result(), reviewed=True), 2)
        self.assertEqual(len(w.print_instances("1065sk1")), 2)
        row = next(i for i in w.forms() if i["form"] == "1065sk1")
        self.assertGreater(row["entered"], 0)                               # instance-only forms appear on the Print screen
        w.set_print_instances("1065sk1", [])
        self.assertEqual(w.print_instances("1065sk1"), [])

    @unittest.skipUnless((FM / "f1065sk1--2025.pdf").is_file(), "blank 2025 K-1 not in the working folder")
    def test_instance_fills_the_pdf(self):
        from taxora.pdf_fill import fill_form
        (a, _b) = k1_instances(result())
        pdf = fill_form("1065sk1", 2025, FM / "f1065sk1--2025.pdf", a)
        self.assertTrue(pdf.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
